"""单步离线 π0 Expert 加投影层微调。须显式 --run 才启动训练。"""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

from app.policy import verify_source
from app.checkpoint import verify_tokenizer_cache, TOKENIZER_REPO
from ._pi0 import adapter, load_config


def readiness(cfg: dict, output: Path) -> list[str]:
    import torch
    from huggingface_hub import try_to_load_from_cache
    from .check_tokenizer import FILES

    failures = []
    try:
        build_command(cfg, output)
    except (RuntimeError, ValueError, OSError, KeyError, TypeError) as exc:
        failures.append(str(exc))
    try:
        verify_tokenizer_cache()
        if any(not isinstance(try_to_load_from_cache(TOKENIZER_REPO, name), str) for name in FILES):
            raise ValueError("tokenizer 固定快照缺文件")
    except (OSError, ValueError) as exc:
        failures.append(str(exc))
    if cfg.get("device") != "cuda" or not torch.cuda.is_available():
        failures.append("正式训练要求独立 CUDA 环境")
    elif not torch.cuda.is_bf16_supported(including_emulation=False):
        failures.append("目标 GPU 缺少原生 BF16")
    else:
        free, _ = torch.cuda.mem_get_info()
        if free < 24 * 1024**3:
            failures.append("当前空闲 GPU 显存低于首轮预检下限 24 GiB")
    parent = next(path for path in output.absolute().parents if path.is_dir())
    if output.exists() or shutil.disk_usage(parent).free < 30 * 1024**3:
        failures.append("输出目录已存在或所在磁盘少于 30 GiB 空闲")
    return failures


def build_command(cfg: dict, output: Path) -> tuple[list[str], Path]:
    model = adapter(cfg)
    verify_source(model.source)
    if not model.checkpoint or not model.revision or not cfg["dataset_root"]:
        raise ValueError("需要固定 revision 的本地 checkpoint 和数据集")
    if cfg["stats_reviewed"] is not True or not cfg["camera_fields"]:
        raise ValueError("统计量与相机字段需要预先核对")
    data = Path(cfg["dataset_root"]).expanduser().resolve()
    if data.name.startswith("SYNTHETIC_TEST") or (data / "SYNTHETIC_TEST.json").exists():
        raise ValueError("项目训练入口拒绝 SYNTHETIC_TEST 验收数据")
    if any((data / "capture_diagnostics").glob("*.pending")):
        raise ValueError("数据集存在未完成 episode，须先验收恢复")
    meta = json.loads((data / "meta/info.json").read_text())
    if meta["codebase_version"] != "v2.1":
        raise ValueError("仅接受经核对的 LeRobot v2.1 数据")
    keys = {key for key in meta["features"] if key.startswith("observation.images.")}
    if keys != set(cfg["camera_fields"]):
        raise ValueError("训练集的图像字段与配置不符")
    if any(meta["features"][key]["shape"] != [model.width] for key in ("action", "observation.state")):
        raise ValueError("训练集状态或动作维度与配置不符")
    if any(meta["features"][key].get("names") != cfg.get("joint_names") for key in ("action", "observation.state")):
        raise ValueError("训练数据与部署关节顺序不符")
    if not (data / "meta/episodes_stats.jsonl").is_file():
        raise ValueError("缺少 episode 统计")
    origin = json.loads((data / "capture_manifest.json").read_text())
    if (origin.get("source") != "real_teleop" or not origin.get("calibration_id")
            or origin["calibration_id"] != cfg.get("calibration_id")
            or origin.get("dataset_version") != cfg.get("stats_source")):
        raise ValueError("训练数据来源或标定版本未核实")
    from app.checkpoint import verify_statistics
    verify_statistics(cfg, model.width)
    train, validation = cfg.get("train_episodes"), cfg.get("validation_episodes")
    accepted = origin.get("accepted_episodes", [])
    if (not isinstance(train, list) or not train or not isinstance(validation, list) or not validation
            or any(type(i) is not int or i not in accepted or not 0 <= i < meta["total_episodes"]
                   for i in train + validation)
            or len(set(train + validation)) != len(train + validation)):
        raise ValueError("训练与验证 episode 须非空、独立且通过质量验收")
    command = [sys.executable, "-B", "-m", "lerobot.scripts.train",
               f"--policy.path={model.checkpoint}", f"--policy.device={model.device}",
               "--policy.freeze_vision_encoder=true", "--policy.train_expert_only=true",
               "--policy.train_state_proj=true", "--policy.adapt_to_pi_aloha=false",
               "--policy.chunk_size=50", "--policy.n_action_steps=50",
               f"--dataset.episodes={json.dumps(train, separators=(',', ':'))}", "--seed=1000",
               f"--dataset.repo_id={cfg['dataset_repo_id']}", f"--dataset.root={data}",
               "--dataset.video_backend=pyav", "--local_files_only=true",
               f"--output_dir={output.resolve()}", "--job_name=pi0_expert_one_step",
               "--batch_size=1", "--num_workers=0", "--steps=1", "--eval_freq=0",
               "--save_checkpoint=false", "--wandb.enable=false"]
    return command, model.source


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config/cloud_pi0.json"))
    parser.add_argument("--output", type=Path, default=Path("outputs/pi0_expert_one_step"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--run", action="store_true")
    mode.add_argument("--preflight", action="store_true")
    args = parser.parse_args()
    try:
        cfg = load_config(args.config)
        if args.preflight or args.run:
            failures = readiness(cfg, args.output)
            if failures:
                raise ValueError("；".join(failures))
            if args.preflight:
                adapter(cfg).preflight()
                print("训练输入预检通过。模型尚未实例化。")
                return 0
        command, source = build_command(cfg, args.output)
        print(shlex.join(command), flush=True)
        if args.run:
            preflight = adapter(cfg)
            preflight.load()
            del preflight
            return subprocess.run(command, env={**os.environ, "PYTHONPATH": str(source)}, check=False).returncode
    except (RuntimeError, ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, f"训练预检失败：{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
