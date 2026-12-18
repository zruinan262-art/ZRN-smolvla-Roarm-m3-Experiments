"""固定合成夹具的 π0 通信验收。服务只监听 IPv4 回环。"""
import argparse
import base64
import binascii
import hashlib
import json
import math
import os
from pathlib import Path
import re
import socket
import socketserver
import struct
import subprocess
import time
import uuid

from app.transport import _encode, _receive
from scripts.load_model import base_fixture, load_base, sample_base

REQUEST_LIMIT = 1024
RESPONSE_LIMIT = 16 * 1024
SHAPE = [1, 50, 32]
FLOATS = struct.Struct("<1600f")
KIND = "RAW_SYNTHETIC_ACTION"
MAX_SAMPLES = 5


def decode_action(reply):
    if reply.get("kind") != KIND or reply.get("dtype") != "float32-le" or reply.get("shape") != SHAPE:
        raise ValueError("原始动作元数据错误")
    data = base64.b64decode(reply["data"], validate=True)
    if len(data) != FLOATS.size or not all(map(math.isfinite, FLOATS.unpack(data))):
        raise ValueError("原始动作 NBytes 或有限性校验失败")
    seconds = reply["inference_seconds"]
    if type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds < 0:
        raise ValueError("推理计时无效")
    return data


def check_request(request, session, expected_seq):
    identifier = request.get("session")
    if (set(request) != {"version", "session", "seq", "op"}
            or not isinstance(identifier, str) or not re.fullmatch("[0-9a-f]{32}", identifier)
            or (session is not None and identifier != session)
            or type(request.get("seq")) is not int or request["seq"] != expected_seq
            or request["op"] != ("ping" if expected_seq == 0 else "sample")):
        raise ValueError("请求协议、会话、序号或操作无效")
    return identifier


class RawHandler(socketserver.BaseRequestHandler):
    def handle(self):
        session = None
        try:
            for seq in range(MAX_SAMPLES + 1):
                deadline = min(self.server.deadline, time.monotonic() + self.server.timeout_s)
                request = _receive(self.request, deadline, REQUEST_LIMIT)
                session = check_request(request, session, seq)
                response = dict(session=session, seq=seq, kind="PING")
                if seq:
                    try:
                        data, seconds, metrics = self.server.sample(seq - 1)
                    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError):
                        # GPU、采样或遥测出错时停止整个探针，保留实例供排查。
                        self.server.deadline = time.monotonic()
                        raise
                    encoding = time.monotonic()
                    encoded = base64.b64encode(data).decode("ascii")
                    response.update(kind=KIND, dtype="float32-le", shape=SHAPE,
                                    inference_seconds=seconds, data=encoded, metrics=metrics,
                                    base64_encode_seconds=time.monotonic() - encoding)
                    decode_action(response)
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return
                self.request.settimeout(remaining)
                self.request.sendall(_encode(response, RESPONSE_LIMIT))
        except (OSError, EOFError, ValueError, KeyError, TypeError, RuntimeError,
                subprocess.SubprocessError) as error:
            # 关闭失败会话。服务器只报告错误类别，避免回显请求内容。
            print(json.dumps({"stage": "session_closed", "reason": type(error).__name__}), flush=True)


class RawServer(socketserver.TCPServer):
    allow_reuse_address = True

    def __init__(self, port, sample, timeout_s=10.0, lifetime=180.0):
        self.sample = sample
        self.timeout_s = timeout_s
        self.deadline = time.monotonic() + lifetime
        super().__init__(("127.0.0.1", port), RawHandler)

    def run(self):
        while (remaining := self.deadline - time.monotonic()) > 0:
            self.timeout = min(remaining, 1.0)
            self.handle_request()


def client(port, samples, timeout):
    session = uuid.uuid4().hex
    started = time.monotonic()
    report = []
    with socket.create_connection(("127.0.0.1", port), timeout=timeout) as connection:
        connection_seconds = time.monotonic() - started
        for seq in range(samples + 1):
            sent = time.monotonic()
            connection.settimeout(timeout)
            request = _encode({"session": session, "seq": seq,
                               "op": "sample" if seq else "ping"}, REQUEST_LIMIT)
            connection.sendall(request)
            reply = _receive(connection, sent + timeout, RESPONSE_LIMIT)
            received = time.monotonic()
            if reply.get("session") != session or type(reply.get("seq")) is not int or reply["seq"] != seq:
                raise ValueError("响应会话或序号错误")
            if not seq:
                if reply.get("kind") != "PING":
                    raise ValueError("PING 响应无效")
                ping_seconds = received - sent
                continue
            decode_started = time.monotonic()
            data = decode_action(reply)
            decode_seconds = time.monotonic() - decode_started
            inference = reply["inference_seconds"]
            values = FLOATS.unpack(data)
            report.append({"kind": KIND, "seq": seq, "shape": SHAPE, "dtype": "float32-le",
                           "payload_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                           "rtt_seconds": received - sent, "inference_seconds": inference,
                           "request_wire_bytes": len(request), "response_wire_bytes": len(_encode(reply)),
                           "min": min(values), "max": max(values), "mean": math.fsum(values) / len(values),
                           "all_finite": True, "base64_encode_seconds": reply["base64_encode_seconds"],
                           "payload_decode_verify_seconds": decode_seconds, "gpu": reply["metrics"],
                           "end_to_end_seconds": time.monotonic() - sent})
    return dict(session=session, connection_seconds=connection_seconds, ping_rtt_seconds=ping_seconds,
                session_end_to_end_seconds=time.monotonic() - started, samples=report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    serve = commands.add_parser("serve")
    serve.add_argument("--checkpoint", type=Path, required=True)
    serve.add_argument("--source", type=Path, required=True)
    serve.add_argument("--inventory", type=Path, required=True)
    serve.add_argument("--lifetime", type=int, choices=range(1, 301), default=180, metavar="1..300")
    probe = commands.add_parser("client")
    probe.add_argument("--samples", type=int, choices=range(1, MAX_SAMPLES + 1), default=5)
    for command in (serve, probe):
        command.add_argument("--port", type=int, required=True)
        command.add_argument("--timeout", type=float, default=10.0)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535 or not 0 < args.timeout <= 30:
        parser.error("端口或超时无效")
    try:
        if args.action == "client":
            print(json.dumps(client(args.port, args.samples, args.timeout)))
            return 0
        # 先占有回环端口。端口冲突时直接退出，避免消耗 GPU 进行无用的加载。
        started = time.monotonic()
        with RawServer(args.port, None, args.timeout, args.lifetime) as server:
            policy = load_base(args.checkpoint.resolve(), args.source.resolve(), 0, inventory=args.inventory)
            import torch

            fixture = base_fixture(policy, torch)

            def sample(seed):
                raw, metrics = sample_base(policy, torch, fixture, seed)
                copy_started = time.monotonic()
                data = raw.detach().cpu().numpy().astype("<f4", copy=False).tobytes()
                metrics["host_copy_seconds"] = time.monotonic() - copy_started
                telemetry = subprocess.run(
                    ["nvidia-smi", "--query-gpu=memory.used,utilization.gpu,temperature.gpu",
                     "--format=csv,noheader,nounits"], capture_output=True, text=True, check=True, timeout=2)
                memory, utilization, temperature = map(int, telemetry.stdout.splitlines()[torch.cuda.current_device()].split(","))
                metrics.update(device_memory_mib=memory, utilization_percent=utilization, temperature_c=temperature)
                if temperature >= 85:
                    raise RuntimeError("GPU 温度达到探针停止阈值")
                return data, metrics.pop("seconds"), metrics

            server.sample = sample
            server.deadline = time.monotonic() + args.lifetime
            images, masks, ids, language_mask, state = fixture
            inputs = {name: {"shape": list(tensor.shape), "dtype": str(tensor.dtype)}
                      for name, tensor in zip(("image", "image_mask", "tokens", "language_mask", "state"),
                                              (images[0], masks[0], ids, language_mask, state))}
            print(json.dumps({"stage": "RAW_SYNTHETIC_READY", "listener": server.server_address,
                              "pid": os.getpid(), "ready_seconds": time.monotonic() - started,
                              "inputs": inputs, "device": torch.cuda.get_device_name()}), flush=True)
            server.run()
        return 0
    except (OSError, EOFError, RuntimeError, ValueError, KeyError, ImportError, binascii.Error) as error:
        parser.exit(2, f"RAW_SYNTHETIC 探针失败：{error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
