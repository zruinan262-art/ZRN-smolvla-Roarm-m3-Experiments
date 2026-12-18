"""显式启动本轮 CAM-001 工作台。Windows 独立桌面进程，浏览器可关闭相机。不注册后台任务。"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inventory import environment, BASE, rx, roi
from desk import render


def main(*, preview_only=False):
    environment()
    roi()
    render()
    done = {p.name for glob in ('cam-*','preview-*') for p in BASE.glob(glob)}
    for name in done:
        status = BASE / name / 'current.json'
        if status.is_file():
            rx.require(json.loads(status.read_bytes())['stage'] == 'STOPPED', 'KEEP_EXISTING_SESSION')
    with tempfile.NamedTemporaryFile(prefix='launch-', suffix='.log', dir=BASE / 'checks',
                                     delete=False, mode='wb') as log:
        entry = 'only_preview.py' if preview_only else 'camera_run.py'
        child = subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / entry)],
                cwd=BASE, stdin=subprocess.DEVNULL, stdout=log, stderr=log, close_fds=True,
                creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
        print('CAM-001', child.pid, log.name, flush=True)
    t0 = time.monotonic()
    notified = set()
    while time.monotonic() - t0 < 110:
        if child.poll() is not None:
            print(Path(log.name).read_text(encoding='utf8', errors='replace')[-1800:])
            return child.returncode or 2
        for d in BASE.glob('preview-*' if preview_only else 'cam-*'):
            if d.name in done or not (d/'events.jsonl').exists():
                continue
            for line in (d/'events.jsonl').read_text(encoding='utf8').splitlines():
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                key = row['event'], row.get('number')
                if key not in notified:
                    print(d.name, line, flush=True)
                    notified.add(key)
                if key[0] == ('ROI_LIVE_VERIFIED' if preview_only else 'RESTART_VERIFIED'):
                    return 0
        time.sleep(.35)
    print('请核验 current.json，禁止自动重复运行。')
    return 3


if __name__ == '__main__':
    sys.exit(main())
