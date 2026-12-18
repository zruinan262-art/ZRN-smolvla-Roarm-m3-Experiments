"""路线 C 的只读本地资源清点，不启动服务、不构造模型或设备。"""
import argparse
import json
from pathlib import Path

from app.checkpoint import BASE_REVISION, BASE_SHA256, BASE_SIZE, read_tensor_header, sha256
from app.policy import PolicyUnavailable, verify_source
from migration.__main__ import verify_tokenizer
from scripts._pi0 import adapter, load_config
from scripts.load_model import BASE_CONFIG_SHA256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config/cloud_pi0.json"))
    args = parser.parse_args()
    cfg = load_config(args.config)
    verify_source(Path(cfg["source"]).expanduser())
    verify_tokenizer(Path("models/tokenizer_cache/hub"))
    base = Path("models/pi0_old_8f50aac")
    record = Path("outputs/VLA-DEV-004.2/fast-003b/restored/outputs/fast-003b-weight-inventory.json")
    inventory = json.loads(record.read_text())
    weights = base / "model.safetensors"
    if ((inventory["revision"], inventory["sha256"], inventory["size"]) != (BASE_REVISION, BASE_SHA256, BASE_SIZE)
            or sha256(base / "config.json") != BASE_CONFIG_SHA256 or weights.stat().st_size != BASE_SIZE
            or read_tensor_header(weights) != inventory["tensors"]):
        raise ValueError("π0 基础模型与历史校验记录不符")
    status = {"local_base": "size_config_and_header_verified", "weight_sha256": "historical_verified",
              "tokenizer": "verified", "fixed_waveshare": "verified"}
    try:
        adapter(cfg).preflight()
    except PolicyUnavailable as exc:
        status.update(real_binding="PENDING_REAL_DATA", reason=str(exc))
        print(json.dumps(status, ensure_ascii=False))
        return 3
    print(json.dumps(status | {"real_binding": "artifact_preflight_only"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
