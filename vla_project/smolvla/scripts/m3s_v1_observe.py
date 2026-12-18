"""保存单摄像头和真实被动关节反馈，用于本机 V1 观测验收。"""
import argparse
import asyncio
from dataclasses import asdict
import json
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path('/mnt/f/VLA_Resources')
CAM = ROOT/'Camera/CAM-001/Outputs/CAM-FAST-TRACK-003'
OUT = ROOT/'SmolVLA/outputs/SMOL-M3S-PREP-001'

repo = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(repo), str(repo/'vla_project/m3s/camera/fast_track_002')]
from jpeg_transport import decode_jpeg, read_packet
from vla_project.m3s.readonly_state import JOINT_NAMES, read_snapshot


def live_packet(path):
    jpeg, meta = read_packet(path)
    received = time.monotonic_ns()
    return jpeg, meta, received


async def observe(args):
    before = live_packet(args.mailbox)
    snapshot = await read_snapshot(args.host, samples=1, timeout=5)
    state = snapshot.states[0]
    end = time.monotonic()+1.0
    while True:
        jpeg, camera_meta, received = live_packet(args.mailbox)
        if (camera_meta['stream_id'] == before[1]['stream_id'] and
                camera_meta['sample_sequence'] > before[1]['sample_sequence']):
            break
        if time.monotonic() >= end:
            raise TimeoutError('camera mailbox did not advance')
        await asyncio.sleep(.05)

    frame = decode_jpeg(jpeg)
    if frame.shape != (1080, 1920, 3):
        raise ValueError('expected original 1920x1080 camera frame')
    if snapshot.network.station_ipv4 != args.host:
        raise ValueError('received feedback station address does not match requested host')
    if state.overcurrent or state.overtemperature or state.voltage_alarm:
        raise ValueError('device reported an alarm')

    OUT.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='v1-observation.', dir=OUT))
    descriptor = dict(
        task=args.task, image='raw.jpg', image_resolution=[1920, 1080], camera=camera_meta,
        joint_names=JOINT_NAMES, wire_state=asdict(state), wire_state_unit='rad',
        camera_mailbox_read_monotonic_ns=received,
        host_read_delta_ns=received-state.received_monotonic_ns,
        clock_status='HOST_RECEIVE_PROXIMITY_ONLY_CAPTURE_SYNC_UNVERIFIED',
        policy_status='BLOCKED_UNVERIFIED_STATE_AND_ACTION_MAPPING',
        model_forward_count=0, actuator_commands=0)
    (folder/'raw.jpg').write_bytes(jpeg)
    (folder/'observation.json').write_text(json.dumps(descriptor, indent=2, allow_nan=False)+'\n')
    print(folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mailbox', type=Path)
    # 屏幕 ST 可能随重启而变化。仅读取本地记录，不探测或尝试其他地址。
    parser.add_argument('--host', help='机械臂屏幕 ST 所示的 IPv4 地址，默认读 config/m3s_station.txt')
    parser.add_argument('--task', default='Put the red ball into the left basket.')
    args = parser.parse_args()
    args.mailbox = args.mailbox.resolve()
    if not args.mailbox.is_relative_to(CAM) or args.mailbox.name != 'latest-frame.jpgbox':
        parser.error('use the active CAM-001 F: mailbox')
    if not args.task.strip():
        parser.error('task must be nonempty')
    if args.host is None:
        args.host = (repo/'vla_project/config/m3s_station.txt').read_text(encoding='ascii').strip()
    asyncio.run(observe(args))


if __name__ == '__main__':
    main()
