"""项目推理服务，监听 127.0.0.1。默认使用模拟策略。"""
import argparse
from pathlib import Path

from app.policy import MockPolicy
from app.transport import PolicyServer
from ._pi0 import adapter, load_config


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("mock", "pi0"), default="mock")
    parser.add_argument("--config", type=Path, default=Path("config/cloud_pi0.json"))
    parser.add_argument("--port", type=int)
    parser.add_argument("--width", type=int, choices=(6, 12), default=6)
    args = parser.parse_args()
    try:
        if args.mode == "pi0":
            cfg = load_config(args.config)
            policy = adapter(cfg)
            policy.load()
            # 单进程单真实策略；每次服务会话结束后可重新使用该模型。
            factory, width, capacity = lambda: policy, policy.width, 1
            port = cfg["listen_port"] if args.port is None else args.port
        else:
            factory, width, capacity = lambda: MockPolicy(args.width), args.width, 16
            port = 8765 if args.port is None else args.port
        with PolicyServer(factory, width, port, max_sessions=capacity, require_real=args.mode == "pi0") as server:
            print(f"{args.mode} {server.server_address}", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
        parser.exit(2, f"服务预检失败：{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
