"""从此次短测的旧 ROI 窗口切换到新框。只关闭本次已核实的相机进程，不终止任意进程。"""
import json
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from desktop import BASE, environment, main, render, roi, rx


def switch():
    environment()
    xywh = roi()
    rx.require(xywh == [640,4,1248,1055] and b'640,4,1248,1055' in render(), 'ROI_NOT_READY')
    first = BASE / 'cam-q34zx31i'
    status = first / 'current.json'
    old = json.loads(status.read_bytes())
    rx.require(old['pid']==10744 and old['stage']=='LIVE' and old['saved']==100
               and json.loads((first/'readback.json').read_bytes())['valid']==100, 'ORIGINAL_SESSION')
    with (first/'stop').open('x') as f:
        f.write('CAM-AUTO-START-001 ROI 640 4 1248 1055')
    for _ in range(120):
        time.sleep(.1)
        if json.loads(status.read_bytes())['stage']=='STOPPED':
            break
    rx.require(json.loads(status.read_bytes())['stage']=='STOPPED', 'NO_RELEASE')
    return main(preview_only=True)


if __name__ == '__main__':
    sys.exit(switch())
