"""MOCK 策略和固定 Waveshare π0 的单步适配。"""
from abc import ABC, abstractmethod
import importlib.util
import os
import re
from pathlib import Path
import subprocess
import sys
import time

from .checkpoint import check_shapes, inspect_checkpoint, verify_statistics, verify_tokenizer_cache
from .control import Action, ActionChunk
from .observation import Observation, vector

WAVESHARE_HEAD = "39be85cdae8652aff83336e45f18e65693721f92"


class PolicyUnavailable(RuntimeError):
    """模型依赖、源码或检查点不可用。"""


def validate_pi0_task(task: str, tokenizer, max_length: int) -> int:
    """按固定 Waveshare 的换行和特殊 token 规则计算未填充长度。"""
    if not isinstance(task, str) or not task.strip():
        raise ValueError("π0 指令必须是非空文本")
    prompt = task if task.endswith("\n") else task + "\n"
    length = len(tokenizer(prompt, add_special_tokens=True, truncation=False)["input_ids"])
    if length > max_length:
        raise ValueError(f"π0 指令为 {length} token，超过上限 {max_length}（含特殊 token 和换行）")
    return length


class PolicyBase(ABC):
    @abstractmethod
    def reset(self, session: str) -> None: ...
    @abstractmethod
    def predict(self, obs: Observation) -> Action: ...


class MockPolicy(PolicyBase):
    def __init__(self, width: int, ttl: float = 0.5) -> None:
        self.width, self.ttl = width, ttl
        self.session: str | None = None
        self.last_task: str | None = None

    def reset(self, session: str) -> None:
        self.session = session
        self.last_task = None

    def predict(self, obs: Observation) -> Action:
        obs.validate(self.width)
        if self.session != obs.session:
            raise ValueError("MOCK 策略会话未初始化")
        self.last_task = obs.task
        values = tuple((1 if i < 6 else -1) * 0.01 * ((obs.seq % 3) + 1)
                       for i in range(self.width))
        return Action(values, "mock", "mock_unit", "absolute_joint", obs.session,
                      obs.seq, obs.timestamp, self.ttl)

    def predict_chunk(self, obs: Observation) -> ActionChunk:
        sample = self.predict(obs)
        rows = tuple(Action(tuple(value + (index * .002 if i < 6 else -index * .002)
                                  for i, value in enumerate(sample.values)),
                            sample.source, sample.unit, sample.semantics, sample.session,
                            sample.seq, sample.timestamp, sample.ttl) for index in range(3))
        return ActionChunk(f"{obs.session}:{obs.seq}", obs.task, time.time(), rows)


def verify_source(source: Path) -> None:
    result = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"],
                            capture_output=True, text=True, timeout=5)
    if result.returncode or result.stdout.strip() != WAVESHARE_HEAD:
        raise PolicyUnavailable("Waveshare 源码提交不匹配")
    state = subprocess.run(["git", "-C", str(source), "status", "--porcelain",
                            "--untracked-files=no"], capture_output=True, text=True, timeout=5)
    if state.returncode or state.stdout:
        raise PolicyUnavailable("Waveshare 跟踪文件状态不干净")


class PI0PolicyAdapter(PolicyBase):
    def __init__(self, source: Path, checkpoint: Path | None, width: int,
                 revision: str | None = None, device: str = "cpu", ttl: float = 0.5,
                 unit: str | None = None, semantics: str | None = None,
                 binding: dict | None = None) -> None:
        self.source, self.checkpoint = source.resolve(), checkpoint
        self.width, self.revision, self.device, self.ttl = width, revision, device, ttl
        self.unit, self.semantics = unit, semantics
        self.binding = binding or {}
        self.load_metrics: dict = {}
        self.session: str | None = None
        self.model = None
        self.torch = None

    def preflight(self) -> tuple[Path, dict]:
        missing = [name for name in ("torch", "transformers", "safetensors")
                   if importlib.util.find_spec(name) is None]
        if missing:
            raise PolicyUnavailable("真实 π0 不可用，缺少依赖：" + ", ".join(missing))
        if not self.checkpoint or not isinstance(self.revision, str) or not re.fullmatch(r"[0-9a-f]{40}", self.revision):
            raise PolicyUnavailable("真实 π0 需要本地检查点和已核实的来源 revision")
        if self.unit != "degree" or self.semantics != "absolute_joint":
            raise PolicyUnavailable("真实 π0 动作单位和语义待核实")
        if not all((self.checkpoint / name).is_file() for name in ("config.json", "model.safetensors")):
            raise PolicyUnavailable("本地检查点缺少 config.json 或 model.safetensors")
        try:
            ttl = vector([self.ttl], 1)[0]
        except ValueError as exc:
            raise PolicyUnavailable("π0 动作有效期待校准") from exc
        if ttl <= 0:
            raise PolicyUnavailable("π0 动作有效期必须为正")
        if os.environ.get("HF_HUB_OFFLINE") != "1":
            raise PolicyUnavailable("请在导入模型依赖前启用 HF_HUB_OFFLINE=1")
        verify_source(self.source)
        self.statistics = verify_statistics(self.binding, self.width)
        return inspect_checkpoint(self.checkpoint, self.revision, self.width, self.binding)

    def load(self) -> None:
        self.model = self.torch = None
        self.load_metrics = {}
        try:
            weights, shapes = self.preflight()
            sys.path.insert(0, str(self.source))
            try:
                import torch
                import lerobot
                if not Path(lerobot.__file__).resolve().is_relative_to(self.source):
                    raise ValueError("已加载的 lerobot 不来自固定 Waveshare 源码")
                from lerobot.common.policies.pi0.modeling_pi0 import PI0Policy
                from lerobot.configs.policies import PreTrainedConfig
            finally:
                sys.path.pop(0)
            if self.device not in ("cpu", "cuda"):
                raise ValueError("设备须为 CPU 或 CUDA")
            device = torch.device(self.device)
            if device.type == "cuda":
                if not torch.cuda.is_available():
                    raise ValueError("CUDA 不可用")
                with torch.cuda.device(device):
                    if not torch.cuda.is_bf16_supported(including_emulation=False):
                        raise ValueError("目标 GPU 不支持原生 BF16")
                torch.cuda.reset_peak_memory_stats(device)
                free, total = torch.cuda.mem_get_info(device)
                self.load_metrics = {"cuda_free_before": free, "cuda_total": total}
            config = PreTrainedConfig.from_pretrained(
                self.checkpoint, local_files_only=True, cli_overrides=[f"--device={device}"])
            if torch.device(config.device) != device:
                raise ValueError("官方配置回退到了其他设备")
            verify_tokenizer_cache()
            # 复用官方构造器和严格 safetensors 加载器，先验证文件声明的张量形状。
            model = PI0Policy(config)
            check_shapes(shapes, model.state_dict())
            model = PI0Policy._load_as_safetensor(model, str(weights), str(device), strict=True)
            model.to(device).eval()
            if device.type == "cuda":
                torch.cuda.synchronize(device)
                self.load_metrics.update(cuda_allocated=torch.cuda.memory_allocated(device),
                                         cuda_peak=torch.cuda.max_memory_allocated(device),
                                         cuda_reserved=torch.cuda.memory_reserved(device))
            for module in (model.normalize_inputs, model.normalize_targets, model.unnormalize_outputs):
                for name, value in module.named_parameters():
                    if not torch.isfinite(value).all().item() or (name.endswith(".std") and not (value > 0).all().item()):
                        raise ValueError(f"checkpoint 归一化统计无效：{name}")
            for feature, stats in self.statistics.items():
                module_keys = (("normalize_inputs",) if feature == "observation.state" else
                               ("normalize_targets", "unnormalize_outputs"))
                for key in module_keys:
                    buffer = getattr(getattr(model, key), "buffer_" + feature.replace(".", "_"))
                    for stat in ("mean", "std"):
                        actual = buffer[stat]
                        expected = torch.tensor(stats[stat], device=actual.device, dtype=actual.dtype)
                        if actual.shape != expected.shape or not torch.allclose(actual, expected):
                            raise ValueError(f"checkpoint 与训练统计不一致：{feature}.{stat}")
            self.image_keys = set(model.config.image_features)
            self.model, self.torch = model, torch
        except Exception as exc:
            raise PolicyUnavailable(f"真实 π0 加载失败：{exc}。加载时显存记录={self.load_metrics}") from exc

    def reset(self, session: str) -> None:
        self.session = session
        if self.model is not None:
            self.model.reset()

    def _actions(self, obs: Observation, count: int | None) -> tuple[Action, ...]:
        obs.validate(self.width)
        if obs.context is not None and (obs.context.source != "REAL_DATA" or obs.context.unit != "degree"):
            raise PolicyUnavailable("已绑定 π0 只接受 REAL_DATA degree 观测")
        if self.session != obs.session:
            raise ValueError("π0 会话尚未初始化")
        if self.model is None:
            self.load()
        if set(obs.images) != self.image_keys:
            raise ValueError("图像字段与 checkpoint 不一致")
        validate_pi0_task(obs.task, self.model.language_tokenizer,
                          self.model.config.tokenizer_max_length)
        batch = {k: v if k == "task" else v.to(self.device)
                 for k, v in obs.batch(self.torch).items()}
        # 官方 select_action 首次采样，其余调用顺序消费同一内部队列。
        count = self.model.config.n_action_steps if count is None else count
        if type(count) is not int or not 1 <= count <= 50:
            raise ValueError("π0 n_action_steps 超出项目契约")
        self.model.reset()
        actions = []
        for _ in range(count):
            output = self.model.select_action(batch.copy())
            if tuple(output.shape) != (1, self.width):
                raise ValueError("π0 动作形状不符合契约")
            values = vector(output[0].detach().cpu().tolist(), self.width)
            actions.append(Action(values, "pi0", self.unit, self.semantics, obs.session,
                                  obs.seq, obs.timestamp, self.ttl))
        return tuple(actions)

    def predict(self, obs: Observation) -> Action:
        return self._actions(obs, 1)[0]

    def predict_chunk(self, obs: Observation) -> ActionChunk:
        actions = self._actions(obs, None)
        return ActionChunk(f"{obs.session}:{obs.seq}", obs.task, time.time(), actions)
