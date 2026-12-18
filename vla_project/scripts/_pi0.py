"""检查点和训练输入共享预检，所有命令入口默认离线。"""
import json
import os
from pathlib import Path

from app.policy import PI0PolicyAdapter


def offline() -> None:
    for name, value in {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "HF_DATASETS_OFFLINE": "1",
                        "WANDB_MODE": "disabled", "HF_HUB_DISABLE_TELEMETRY": "1"}.items():
        os.environ[name] = value


def load_config(path: Path) -> dict:
    offline()
    return json.loads(path.read_text())


def adapter(cfg: dict) -> PI0PolicyAdapter:
    return PI0PolicyAdapter(Path(cfg["source"]).expanduser(),
                            Path(cfg["checkpoint"]).expanduser().resolve() if cfg["checkpoint"] else None,
                            cfg["action_dim"], cfg["checkpoint_revision"], cfg["device"],
                            cfg["action_ttl_seconds"], cfg["action_unit"], cfg["action_semantics"], cfg)
