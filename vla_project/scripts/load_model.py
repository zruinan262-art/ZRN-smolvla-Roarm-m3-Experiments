"""本地 π0 checkpoint 加载预检，不启动机械臂或通信。"""
import argparse
import json
from pathlib import Path
import time

from app.checkpoint import (BASE_REVISION, BASE_SHA256, BASE_SIZE, check_shapes,
                            read_tensor_header, sha256, verify_tokenizer_cache)
from app.observation import Frame, Observation
from app.policy import validate_pi0_task, verify_source
from ._pi0 import adapter, load_config, offline
from .fetch_pi0 import verify_weight

BASE_CONFIG_SHA256 = "88699a427debc8a23494b4e1ec787acaba9612fde1962e48aeb33fb5e5c517ff"


def base_fixture(policy, torch):
    from lerobot.common.policies.pi0.modeling_pi0 import OBS_ROBOT

    device = policy.config.device
    image = torch.full((1, 3, 224, 224), -1.0, device=device)
    image[:, 0, 96:128, 96:128] = 1.0  # 合成红色方块，像素已映射到 SigLIP 输入范围。
    state = torch.tensor([[0., 10., -10., 5., -5., 15.]], device=device)
    padded = policy.prepare_state({OBS_ROBOT: state})
    task = "Pick up the red block."
    validate_pi0_task(task, policy.language_tokenizer, policy.config.tokenizer_max_length)
    ids, mask = policy.prepare_language({OBS_ROBOT: padded, "task": [task]})
    image_mask = torch.ones(1, dtype=torch.bool, device=device)
    return [image], [image_mask], ids, mask, padded


def sample_base(policy, torch, fixture, seed):
    with torch.inference_mode():
        torch.manual_seed(seed)
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        start = time.monotonic()
        raw = policy.model.sample_actions(*fixture)
        torch.cuda.synchronize()
        elapsed = time.monotonic() - start
        if (tuple(raw.shape) != (1, 50, 32) or raw.dtype != torch.float32
                or not torch.isfinite(raw).all().item()):
            raise ValueError("基础模型原始 Action Chunk 的形状、dtype 或数值验证失败")
    return raw, {"seed": seed, "seconds": elapsed, "shape": list(raw.shape),
                 "dtype": str(raw.dtype), "cuda_peak": torch.cuda.max_memory_allocated(),
                 "cuda_reserved": torch.cuda.memory_reserved(),
                 "cuda_peak_reserved": torch.cuda.max_memory_reserved()}


def base_smoke(policy, torch, repeats: int) -> list[dict]:
    fixture = base_fixture(policy, torch)
    return [sample_base(policy, torch, fixture, seed)[1] for seed in range(repeats)]


# 只接受 FAST-003B 已回传并独立核对的记录。
FAST_003B_INVENTORY_SHA256 = "3d92aac67e581989851c503f2b46f2e8507a6bc2458fff7df0efc57d37071baf"


def base_shapes(weights, inventory):
    if inventory is None:
        tensors = verify_weight(weights)["tensors"]
    else:
        if sha256(inventory) != FAST_003B_INVENTORY_SHA256:
            raise ValueError("FAST-003B 历史权重清单 SHA256 不匹配")
        recorded = json.loads(inventory.read_text())
        if (recorded["revision"], recorded["sha256"], recorded["size"],
                recorded["destination"], weights.stat().st_size) != (
                BASE_REVISION, BASE_SHA256, BASE_SIZE, str(weights.resolve()), BASE_SIZE):
            raise ValueError("权重大小、路径或历史记录不匹配")
        tensors = read_tensor_header(weights)
        if tensors != recorded["tensors"]:
            raise ValueError("当前权重头与历史记录不同")
        print(json.dumps({"stage": "historical_weight_evidence", "full_hash_recomputed": False}), flush=True)
    return {key: tuple(entry["shape"]) for key, entry in tensors.items()}



def load_base(checkpoint: Path, source: Path, repeats: int, *, inventory: Path | None = None):
    offline()
    verify_source(source)
    verify_tokenizer_cache()
    import torch
    import lerobot
    if not Path(lerobot.__file__).resolve().is_relative_to(source):
        raise ValueError("请通过 PYTHONPATH 指定固定 Waveshare checkout")
    from lerobot.configs.policies import PreTrainedConfig
    from lerobot.common.policies.pi0.modeling_pi0 import PI0Policy

    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported(including_emulation=False):
        raise ValueError("基础模型加载仅允许原生 BF16 CUDA 环境")
    if sha256(checkpoint / "config.json") != BASE_CONFIG_SHA256:
        raise ValueError("基础模型 config.json SHA256 不匹配")
    weights = checkpoint / "model.safetensors"
    shapes = base_shapes(weights, inventory)
    config = PreTrainedConfig.from_pretrained(checkpoint, local_files_only=True)
    if config.device != "cuda" or config.input_features or config.output_features:
        raise ValueError("基础模型验收要求原始空特征 CUDA 配置")
    free, total = torch.cuda.mem_get_info()
    print(json.dumps({"stage": "base_constructor", "cuda_free": free, "cuda_total": total}), flush=True)
    torch.cuda.reset_peak_memory_stats()
    start = time.monotonic()
    policy = PI0Policy(config)
    state = policy.state_dict()
    print(json.dumps({"stage": "base_key_audit", "missing_before_alias_handling": sorted(state.keys() - shapes.keys()),
                      "extra": sorted(shapes.keys() - state.keys())}), flush=True)
    check_shapes(shapes, state)
    del state
    policy = PI0Policy._load_as_safetensor(policy, str(weights), "cuda", strict=True)
    policy.to("cuda").eval()
    torch.cuda.synchronize()
    print(json.dumps({"stage": "base_strict_load_pass", "missing_after_alias_handling": [],
                      "extra": [], "seconds": time.monotonic() - start,
                      "cuda_allocated": torch.cuda.memory_allocated(),
                      "cuda_reserved": torch.cuda.memory_reserved(),
                      "cuda_peak_reserved": torch.cuda.max_memory_reserved(),
                      "cuda_peak": torch.cuda.max_memory_allocated(),
                      "parameter_dtypes": sorted({str(p.dtype) for p in policy.parameters()})}), flush=True)
    if repeats:
        print(json.dumps({"stage": "base_raw_action_smoke", "fixture": "SYNTHETIC_TEST",
                          "repeats": base_smoke(policy, torch, repeats)}), flush=True)
    return policy


def smoke_observation(policy, session: str) -> Observation:
    # 用空白 RGB 帧走推理路径。该输入只用于离线验收。
    images = {}
    for key, feature in policy.model.config.image_features.items():
        channels, height, width = feature.shape
        images[key] = Frame(height, width, bytes(channels * height * width))
    return Observation((0.0,) * policy.width, images, "Pick up the cube.", time.time(), session, 0)


def smoke_predict(policy) -> int:
    session = "offline-smoke"
    policy.reset(session)
    try:
        return len(policy.predict(smoke_observation(policy, session)).values)
    finally:
        policy.reset(session)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config/cloud_pi0.json"))
    parser.add_argument("--device", choices=("cpu", "cuda"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preflight", action="store_true", help="只验证本地文件和权重头")
    mode.add_argument("--smoke", action="store_true", help="严格加载后用空白 RGB 做一步离线推理")
    mode.add_argument("--base-checkpoint", type=Path, help="仅在 CUDA 上验收原始 π0，不提供控制端口")
    parser.add_argument("--source", type=Path, help="基础模型验收用的固定 Waveshare checkout")
    parser.add_argument("--base-repeats", type=int, choices=range(6), default=0)
    args = parser.parse_args()
    try:
        if args.base_checkpoint is not None:
            if args.source is None or args.device is not None:
                raise ValueError("基础模型验收需要 --source，且固定使用 CUDA")
            load_base(args.base_checkpoint.resolve(), args.source.resolve(), args.base_repeats)
            return 0
        if args.source is not None or args.base_repeats:
            raise ValueError("--source 和 --base-repeats 仅适用于 --base-checkpoint")
        cfg = load_config(args.config)
        if args.device is not None:
            cfg["device"] = args.device
        model = adapter(cfg)
        if args.preflight:
            path, shapes = model.preflight()
            print(json.dumps({"status": "artifact_preflight", "bytes": path.stat().st_size,
                              "tensors": len(shapes)}))
            return 0
        model.load()
        report = {"status": "strict_load_pass", "action_dim": model.width, "device": model.device,
                  "cameras": sorted(model.image_keys), "memory_bytes": model.load_metrics}
        if args.smoke:
            start = time.monotonic()
            report["smoke_action_dim"] = smoke_predict(model)
            report["smoke_seconds"] = time.monotonic() - start
        print(json.dumps(report))
        return 0
    except (ImportError, RuntimeError, ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
