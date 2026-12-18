"""固定迁移前 checkpoint。--plan 与 --verify-only 均不发起下载。"""
import argparse
from collections import Counter
import json
from math import prod
from pathlib import Path
import shutil
import time

from app.checkpoint import BASE_REVISION, BASE_SHA256, BASE_SIZE, read_tensor_header, sha256

REPO = "lerobot/pi0_old"
WEIGHT = "model.safetensors"


def verify_weight(path: Path) -> dict:
    size = path.stat().st_size
    if size != BASE_SIZE or sha256(path) != BASE_SHA256:
        raise ValueError("现有权重大小或 SHA256 不匹配，请先人工隔离该文件")
    tensors = read_tensor_header(path)
    dtype_counts = Counter()
    dtype_elements = Counter()
    for tensor in tensors.values():
        dtype_counts[tensor["dtype"]] += 1
        dtype_elements[tensor["dtype"]] += prod(tensor["shape"])
    return {"size": size, "sha256": BASE_SHA256, "tensor_count": len(tensors),
            "stored_elements": sum(dtype_elements.values()), "dtype_counts": dict(dtype_counts),
            "dtype_elements": dict(dtype_elements), "tensors": tensors}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true")
    mode.add_argument("--verify-only", action="store_true")
    mode.add_argument("--download-weights", action="store_true")
    args = parser.parse_args()
    try:
        output = args.output.resolve()
        weights = output / WEIGHT
        if args.plan:
            parent = next(path for path in (output, *output.parents) if path.is_dir())
            free = shutil.disk_usage(parent).free
            print(json.dumps({"destination": str(weights), "exists": weights.is_file(),
                              "partial_cache": (output / ".cache/huggingface/download").is_dir(),
                              "free_bytes": free, "expected_bytes": BASE_SIZE,
                              "space_ready": free >= BASE_SIZE + 2 * 1024**3,
                              "revision": BASE_REVISION, "sha256": BASE_SHA256,
                              "url": f"https://huggingface.co/{REPO}/resolve/{BASE_REVISION}/{WEIGHT}"},
                             ensure_ascii=False))
            return 0
        start = time.monotonic()
        if args.verify_only:
            print(json.dumps({"destination": str(weights), **verify_weight(weights)}))
            return 0

        from filelock import FileLock, Timeout
        from huggingface_hub import hf_hub_download

        output.mkdir(parents=True, exist_ok=True)
        try:
            with FileLock(output / ".pi0-acquire.lock", timeout=0):
                # 先验证已有权重。坏文件直接退出，避免无意重下或覆盖。
                reused = args.download_weights and weights.exists()
                report = verify_weight(weights) if reused else None
                if args.download_weights and not reused and shutil.disk_usage(output).free < BASE_SIZE + 2 * 1024**3:
                    raise ValueError("checkpoint 目标磁盘剩余空间不足")
                config = output / "config.json"
                if not config.exists():
                    hf_hub_download(REPO, config.name, revision=BASE_REVISION, local_dir=output, token=False)
                cfg = json.loads(config.read_text())
                if cfg["type"] != "pi0" or (cfg["max_state_dim"], cfg["max_action_dim"]) != (32, 32):
                    raise ValueError("配置与预期原始 π0 不同")
                if not args.download_weights:
                    print(json.dumps({"revision": BASE_REVISION, "config": str(config)}))
                    return 0
                if report is None:
                    started_download = time.monotonic()
                    # local_dir 下的 Hub 部分缓存随同一目录和 revision 保留，可继续传输。
                    hf_hub_download(REPO, WEIGHT, revision=BASE_REVISION, local_dir=output, token=False)
                    download_seconds = time.monotonic() - started_download
                    report = verify_weight(weights)
                else:
                    download_seconds = 0.0
                report.update(destination=str(weights), revision=BASE_REVISION, reused=reused,
                              download_seconds=download_seconds, elapsed_seconds=time.monotonic() - start)
                inventory = output / "weight-inventory.json"
                pending = inventory.with_suffix(".json.tmp")
                pending.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
                pending.replace(inventory)
                print(json.dumps({"inventory": str(inventory), "reused": reused,
                                  "tensors": len(report["tensors"]), "elapsed_seconds": report["elapsed_seconds"]}))
        except Timeout as exc:
            raise ValueError("目标目录已有下载任务") from exc
    except (ImportError, OSError, ValueError, KeyError, RuntimeError) as exc:
        parser.exit(2, f"checkpoint 准备失败：{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
