"""通过原厂 WebSocket 被动读取 RoArm-M3-S 遥测。"""

import argparse
import asyncio
from dataclasses import asdict, dataclass
from ipaddress import IPv4Address
import json
import math
import time

import aiohttp


# 固件线协议顺序。上层适配器可在本机标定后单独处理关节映射。
JOINT_FIELDS = ("b", "s", "e", "t", "r", "g")
JOINT_NAMES = ("base", "shoulder", "elbow", "wrist_pitch", "wrist_roll", "gripper")


@dataclass(frozen=True)
class ArmState:
    received_monotonic_ns: int
    positions_rad: tuple[float, ...]
    xyz_mm: tuple[float, float, float]
    tilt_rad: float
    overcurrent: bool
    overtemperature: bool
    voltage_alarm: int


@dataclass(frozen=True)
class NetworkStatus:
    ssid: str
    station_ipv4: str | None


@dataclass(frozen=True)
class Snapshot:
    network: NetworkStatus
    states: tuple[ArmState, ...]


def _number(frame: dict, field: str) -> float:
    value = frame.get(field)
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"invalid telemetry field: {field}")
    return float(value)


def _parse_state(frame: dict, received_ns: int) -> ArmState:
    # 固件上报布尔告警和电压枚举。全量校验必需字段，避免用 0 掩盖字段缺失。
    current = frame.get("Stalltor")
    temperature = frame.get("Stalltep")
    voltage = frame.get("Stallvol")
    if type(current) is not bool or type(temperature) is not bool:
        raise ValueError("invalid servo alarm fields")
    if type(voltage) is not int or voltage not in (0, 1, 2):
        raise ValueError("invalid voltage alarm field")
    x, y, z = (_number(frame, key) for key in ("x", "y", "z"))
    return ArmState(
        received_monotonic_ns=received_ns,
        positions_rad=tuple(_number(frame, key) for key in JOINT_FIELDS),
        xyz_mm=(x, y, z),
        tilt_rad=_number(frame, "tit"),
        overcurrent=current,
        overtemperature=temperature,
        voltage_alarm=voltage,
    )


def _parse_network(frame: dict) -> NetworkStatus:
    # 只提取原厂 T=50 的两个状态字段。断开 STA 时 sta 为空字符串。
    ssid, station = frame.get("ssid"), frame.get("sta")
    if not isinstance(ssid, str) or not isinstance(station, str):
        raise ValueError("invalid station status fields")
    if station and not station.startswith(" IP:"):
        raise ValueError("invalid station address field")
    return NetworkStatus(ssid, str(IPv4Address(station[4:])) if station else None)


async def _receive(address: IPv4Address, samples: int) -> Snapshot:
    network = None
    states = []
    async with aiohttp.ClientSession(trust_env=False) as session:
        async with session.ws_connect(f"http://{address}/ws", max_msg_size=16384) as ws:
            # 与原厂页面使用同一端点。应用层仅收取服务器推送。
            async for message in ws:
                received_ns = time.monotonic_ns()
                if message.type == aiohttp.WSMsgType.ERROR:
                    raise ConnectionError("WebSocket receive failed") from ws.exception()
                if message.type != aiohttp.WSMsgType.TEXT:
                    continue
                frame = json.loads(message.data)
                if not isinstance(frame, dict) or type(frame.get("T")) is not int:
                    continue
                if frame["T"] == 50:
                    network = _parse_network(frame)
                elif frame["T"] == -15 and len(states) < samples:
                    states.append(_parse_state(frame, received_ns))
                if network is not None and len(states) == samples:
                    return Snapshot(network, tuple(states))
    raise ConnectionError("WebSocket closed before a complete snapshot")


async def read_snapshot(host: str, *, samples: int = 1, timeout: float = 8.0) -> Snapshot:
    """读取有限数量的样本。时间戳来自本机单调时钟，表示接收时刻。"""
    address = IPv4Address(host)
    if type(samples) is not int or samples < 1:
        raise ValueError("samples must be a positive integer")
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be finite and positive")
    return await asyncio.wait_for(_receive(address, samples), timeout)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", help="机械臂 IPv4 地址")
    parser.add_argument("--samples", type=int, default=1, help="采集帧数")
    parser.add_argument("--timeout", type=float, default=8.0, help="总超时秒数")
    args = parser.parse_args()
    try:
        snapshot = asyncio.run(read_snapshot(args.host, samples=args.samples, timeout=args.timeout))
    except asyncio.TimeoutError:
        parser.exit(1, "读取超时：未收到完整的网络状态和关节遥测。\n")
    except (aiohttp.ClientError, OSError, ValueError) as error:
        parser.exit(1, f"读取失败（{type(error).__name__}）。\n")
    print(json.dumps({"joint_names": JOINT_NAMES, **asdict(snapshot)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
