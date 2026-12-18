"""CAM-AUTO-START-001 · 固定 10 Hz × 10 s。仅启动一台 CAM-001，重启一次后保留预览。"""
import json
import os
import shutil
import sys
import tempfile
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inventory import BASE, CAM_SHA, CHECK, ROI_SHA, camera, environment, roi, rx
sys.path[:0] = [str(HERE.parents[2] / 'm3s/camera/fast_track_002'),
                r'F:\VLA_Resources\Camera\CAM-001\Software\tools']
import cv2
from capture_core import negotiated, read_frame
from jpeg_transport import publish
from preview import Panel

NS = 1_000_000_000
STEP = NS // 10
FLAGS = dict(camera.FLAGS, id='CAM-AUTO-START-001', action_targets=0, paired=0)
cv2.setNumThreads(2)


def event(folder, name, **fields):
    doc = dict(utc=rx.utc(), ns=time.monotonic_ns(), event=name, **fields)
    with (folder / 'events.jsonl').open('a', encoding='utf8') as f:
        f.write(json.dumps(doc, allow_nan=False) + '\n')
    print(json.dumps(doc), flush=True)


def heartbeat(folder, ui, **fields):
    doc = dict(**FLAGS, utc=rx.utc(), **ui.summary(), **fields)
    tmp = folder / 'current.writing'
    tmp.write_text(json.dumps(doc, allow_nan=False), encoding='utf8')
    try:
        tmp.replace(folder / 'current.json')
    except PermissionError:
        # WSL 正在读取时只延后状态更新，原始帧不走这个可替换文件。
        pass


@contextmanager
def opened(folder, number):
    # RX 和相机是两条独立路径。这里只枚举视频输入且仅绑定摘要通过的设备。
    index, digest = camera.directshow()
    rx.require(digest == CAM_SHA, 'CAM_IDENTITY')
    event(folder, 'OPEN_REQUEST', number=number, index=index, sha256=digest)
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    try:
        rx.require(cap.isOpened(), 'CAM_BUSY_OR_OFFLINE')
        for k, v in ((cv2.CAP_PROP_FRAME_WIDTH, 1920), (cv2.CAP_PROP_FRAME_HEIGHT, 1080),
                     (cv2.CAP_PROP_FPS, 30), (cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))):
            cap.set(k, v)
        mode = negotiated(cap)
        rx.require([mode[k] for k in ('width', 'height', 'backend', 'fourcc')] ==
                   [1920, 1080, 'DSHOW', 'MJPG'] and camera.directshow() == (index, digest),
                   'FORMAT_OR_IDENTITY_CHANGED')
        event(folder, 'OPEN_OK', number=number, driver=mode)
        rx.store(folder / ('camera%d.json' % number), dict(**FLAGS, utc=rx.utc(), driver=mode,
                 device='CAM-001', vid_pid='05A3:9230', index=index, identity_hash=digest,
                 roi_xywh=roi(), roi_sha256=ROI_SHA, clock='WINDOWS_MONOTONIC_READ_RETURN'))
        yield cap
    finally:
        cap.release()
        rx.require(not cap.isOpened(), 'RELEASE_FAILED')
        event(folder, 'RELEASED', number=number)


class Reader:
    def __init__(self, folder, ui):
        self.ui, self.folder = ui, folder
        self.seq = 0
        self.last_report = 0
        self.recent = deque(maxlen=61)

    def read(self, cap):
        if self.ui.stop.is_set():
            raise InterruptedError('PREVIEW_CLOSED')
        t0 = time.monotonic_ns()
        image, ts = read_frame(cap)
        wall = time.time_ns()
        rx.require(image.shape == (1080, 1920, 3), 'SHAPE')
        self.seq += 1
        self.recent.append(ts)
        hz = (len(self.recent)-1)*NS / (ts-self.recent[0]) if len(self.recent) > 1 else None
        self.ui.push(image, self.seq, ts, wall, hz)
        if ts-self.last_report >= NS*2:
            self.ui.free = shutil.disk_usage(self.folder).free
            rx.require(self.ui.free > 2**30, 'LOW_DISK')
            heartbeat(self.folder, self.ui, read_seq=self.seq)
            self.last_report = ts
        return image, (self.seq, t0, ts, wall)


def collect(reader, cap):
    # 每个 100 ms 区间仅选到中点最近的实际帧，延后至时段结束才写盘，不回填空槽。
    folder, ui = reader.folder, reader.ui
    out = folder / '10'
    out.mkdir()
    _, last = reader.read(cap)
    start = last[2] + NS // 60
    end = start + 10 * NS
    rows, pending, choice = [], deque(), None
    ui.set_stage('TEST')
    event(folder, 'TEST_BEGIN', start_ns=start, end_ns=end)
    with ThreadPoolExecutor(max_workers=2) as pool:
        def commit():
            if choice is None:
                return
            i, image, _ = choice
            seq, begin, ts, wall, slot, _ = rows[i]
            rows[i][-1] = True
            # 限制队列内存。若磁盘异常，保留中间件并停止，不牺牲时间戳。
            if len(pending) >= 6:
                pending.popleft().result(timeout=2)
            pending.append(pool.submit(publish, out / f'{slot:04d}.jpgbox', image,
                stream_id=folder.name, sequence=seq, monotonic_ns=ts, wall_ns=wall,
                sample_sequence=slot, read_start_ns=begin, hz=10, kind=FLAGS['kind']))
            ui.count += 1

        while True:
            image, stamp = reader.read(cap)
            ts = stamp[2]
            if ts < start:
                continue
            slot = (ts - start) // STEP
            if choice is not None and slot != rows[choice[0]][4]:
                commit()
                choice = None
            if ts >= end:
                break
            index = len(rows)
            rows.append([*stamp, slot, False])
            distance = abs(ts - (start + slot * STEP + STEP // 2))
            if choice is None or distance < choice[2]:
                choice = (index, image, distance)
        for job in pending:
            job.result(timeout=4)
    rx.store(out / 'reads.json', dict(**FLAGS, hz=10, duration_s=10, reads=rows, start_ns=start,
             end_ns=end, after_window_ns=ts, slots=ui.count, policy='NEAREST_IN_SLOT_NO_FILL'))
    event(folder, 'TEST_SAVED', slots=ui.count, reads=len(rows))


def main():
    environment()
    meta = json.loads((CHECK / 'inventory.json').read_bytes())
    port = meta['port'].get('com') if meta['port']['status'] == 'OK' else None
    folder = Path(tempfile.mkdtemp(dir=BASE, prefix='cam-'))
    ui = Panel(folder, roi(), port)
    reader = Reader(folder, ui)
    ui.start()
    try:
        event(folder, 'START', **ui.summary())
        heartbeat(folder, ui)
        with opened(folder, 1) as cap:
            ui.set_stage('WARM')
            for _ in range(12):
                reader.read(cap)
            os.startfile('http://' + ui.address + '/')
            deadline = time.monotonic() + 45
            while ui.acks < 5:
                rx.require(time.monotonic() < deadline, 'BROWSER_NOT_RENDERING')
                reader.read(cap)
            event(folder, 'PREVIEW_READY', **ui.summary())
            collect(reader, cap)
            ui.set_stage('RESTART')
        heartbeat(folder, ui)
        time.sleep(.45)
        if ui.stop.is_set():
            raise InterruptedError('USER_STOP')
        with opened(folder, 2) as cap:
            reader.recent.clear()
            ui.set_stage('LIVE')
            before = ui.acks
            first = reader.seq
            stamps = []
            deadline = time.monotonic() + 30
            while len(stamps) < 65 or ui.acks-before < 5 or ui.seen <= first:
                rx.require(time.monotonic() < deadline, 'NO_RESTART_ACK')
                _, row = reader.read(cap)
                stamps.append(row)
            rx.store(folder / 'restart.json', dict(**FLAGS, before_seq=first, reads=stamps,
                     new_display_acks=ui.acks-before, **ui.summary()))
            event(folder, 'RESTART_VERIFIED', **ui.summary())
            heartbeat(folder, ui, read_seq=reader.seq)
            # 只保持预览。无追加图像，无循环重连。退出页面后按无客户端超时释放。
            while not ui.stop.is_set():
                if time.monotonic() - ui.received > 125 or (folder / 'stop').exists():
                    break
                reader.read(cap)
    except InterruptedError:
        event(folder, 'CANCELLED')
    except Exception as exc:
        event(folder, 'FAULT', reason=rx.problem(exc))
        raise
    finally:
        ui.close()
        heartbeat(folder, ui)
        event(folder, 'END', **ui.summary())


if __name__ == '__main__':
    main()
