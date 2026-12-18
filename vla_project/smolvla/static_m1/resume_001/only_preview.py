"""独立实时预览入口。只在内存中保留最新帧，不启动短测、串口、控制或重连。"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from camera_run import environment, BASE, CHECK, Panel, Reader, opened, roi, rx, os, heartbeat, event
from inventory import ROI_FILE, read_preview_roi, hashlib


def preview():
    environment()
    meta = json.loads((CHECK/'inventory.json').read_bytes())
    port = meta['port'].get('com') if meta['port']['status'] == 'OK' else None
    folder = Path(tempfile.mkdtemp(dir=BASE, prefix='preview-'))
    ui = Panel(folder, roi(), port)
    reader = Reader(folder, ui)
    ui.start()
    try:
        event(folder, 'START', **ui.summary())
        heartbeat(folder, ui)
        with opened(folder, 1) as cap:
            ui.set_stage('PREVIEW')
            for _ in range(10):
                reader.read(cap)
            os.startfile('http://' + ui.address + '/')
            limit = time.monotonic()+60
            while ui.acks < 8:
                rx.require(time.monotonic() < limit, 'BROWSER_NOT_RENDERING')
                reader.read(cap)
            event(folder, 'ROI_LIVE_VERIFIED', **ui.summary())
            heartbeat(folder, ui, read_seq=reader.seq)
            next_check, failed = 0, False
            while not ui.stop.is_set():
                if (folder/'stop').exists() or time.monotonic()-ui.received > 125:
                    break
                if time.monotonic() > next_check:
                    next_check = time.monotonic()+1
                    try:
                        data = ROI_FILE.read_bytes()
                        xywh = read_preview_roi(data)
                        if ui.roi != xywh or failed:
                            ui.reload_preview(xywh)
                            event(folder, 'ROI_RELOADED', roi=xywh, sha256=hashlib.sha256(data).hexdigest())
                        failed = False
                    except (ValueError, RuntimeError, TypeError, KeyError, OSError):
                        if not failed:
                            event(folder, 'ROI_REJECTED_KEEP_LAST', roi=ui.roi)
                        failed = True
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
    preview()
