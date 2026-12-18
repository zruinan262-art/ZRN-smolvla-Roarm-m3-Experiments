"""只列举设备路径和未校准字段，不打开串口或摄像头。"""
import argparse
import json
import os
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config/single_arm.json"))
    args = parser.parse_args()
    try:
        cfg = json.loads(args.config.read_text())
        def unresolved(value, path: str = "") -> list[str]:
            if isinstance(value, dict):
                return [item for key, field in value.items()
                        for item in unresolved(field, f"{path}.{key}" if path else key)]
            return [path] if value is None else []

        pending = unresolved(cfg)
        stable = sorted(str(p) for p in Path("/dev/serial/by-id").glob("*"))
        visible = stable + [str(p) for g in ("ttyUSB*", "ttyACM*", "video*") for p in Path("/dev").glob(g)]
        print(json.dumps({"stable_serial": stable, "permissions": {p: {"read": os.access(p, os.R_OK),
                                 "write": os.access(p, os.W_OK)} for p in visible},"serial_paths": sorted(str(p) for pattern in ("ttyUSB*", "ttyACM*")
                                                 for p in Path("/dev").glob(pattern)),
                          "camera_paths": sorted(str(p) for p in Path("/dev").glob("video*")),
                          "pending": pending, "motion": "locked"}, ensure_ascii=False))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"设备配置检查失败：{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
