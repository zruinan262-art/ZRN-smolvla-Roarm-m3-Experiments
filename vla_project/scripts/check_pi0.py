"""只做离线下载前验收。报告缓存、磁盘和 CUDA 状态，无权重下载。"""
import argparse
from importlib.metadata import version
import json
from pathlib import Path
import shutil
import sys

from app.checkpoint import (BASE_REVISION, BASE_SHA256, BASE_SIZE, TOKENIZER_REPO,
                            TOKENIZER_REVISION, verify_tokenizer_cache)
from app.policy import verify_source
from ._pi0 import offline

MIN_FREE = 30 * 1024**3


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--storage", type=Path, required=True, help="已存在的缓存或权重所在文件系统目录")
    parser.add_argument("--source", type=Path, default=Path.home() / "lerobot_waveshare")
    parser.add_argument("--require-ready", action="store_true", help="CUDA、空间或 tokenizer 缺失时返回 2")
    args = parser.parse_args()
    offline()
    try:
        verify_source(args.source)
        import torch
        from transformers import AutoTokenizer
        from lerobot.common.policies.pi0.configuration_pi0 import PI0Config
        from lerobot.common.policies.pi0.modeling_pi0 import PI0Policy
        from lerobot.configs.policies import PreTrainedConfig

        if sys.version_info[:2] != (3, 10) or version("transformers") != "4.48.1":
            raise ValueError("要求 Python 3.10 与 Transformers 4.48.1")
        if PI0Policy.config_class is not PI0Config or version("lerobot") != "0.1.0":
            raise ValueError("Waveshare π0 策略与配置注册不一致")
        config_path = Path(__file__).resolve().parents[1] / "config/pi0-pre-migration-config.json"
        import draccus
        config = draccus.parse(PreTrainedConfig, str(config_path), args=["--device=cpu"])
        if (not isinstance(config, PI0Config) or config.input_features or config.output_features
                or (config.max_state_dim, config.max_action_dim, config.chunk_size) != (32, 32, 50)):
            raise ValueError("归档上游 π0 配置与预期不符")
        tokenizer_ready = False
        try:
            verify_tokenizer_cache()
            tokenizer = AutoTokenizer.from_pretrained(TOKENIZER_REPO, local_files_only=True, token=False)
            tokenizer_ready = bool(tokenizer("Pick up the cube.")["input_ids"])
        except (OSError, ValueError, TypeError):
            pass
        cuda = torch.cuda.is_available()
        native_bf16 = cuda and torch.cuda.is_bf16_supported(including_emulation=False)
        free = shutil.disk_usage(args.storage).free
        report = {"config": "verified_unbound", "revision": BASE_REVISION, "weight_bytes": BASE_SIZE,
                  "weight_sha256": BASE_SHA256, "tokenizer_cache_ready": tokenizer_ready,
                  "tokenizer_revision": TOKENIZER_REVISION, "disk_free_bytes": free,
                  "disk_ready": free >= MIN_FREE, "cuda": cuda, "native_bf16": native_bf16,
                  "cuda_runtime": torch.version.cuda, "torch": version("torch"),
                  "torchvision": version("torchvision"), "pyav": version("av")}
        print(json.dumps(report))
        return 2 if args.require_ready and not (tokenizer_ready and native_bf16 and free >= MIN_FREE) else 0
    except (ImportError, OSError, RuntimeError, TypeError, ValueError) as exc:
        parser.exit(2, f"下载前检查失败：{exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
