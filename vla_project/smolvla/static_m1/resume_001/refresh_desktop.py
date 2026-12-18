"""从上次只读预览切换到支持只读 ROI 重载的窗口，不写入照片。"""
import json
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from desktop import BASE, environment, main, render, roi, rx


def switch():
    environment()
    rx.require(roi()==[560,4,1328,1055] and b'560,4,1328,1055' in render(), 'ROI_NOT_READY')
    previous = BASE/'preview-lnatdj65'
    status = previous/'current.json'
    old = json.loads(status.read_bytes())
    rx.require(old['pid']==20104 and old['stage']=='PREVIEW' and old['saved']==0
               and old['roi']==[640,4,1248,1055], 'PREVIOUS_SESSION')
    with (previous/'stop').open('x') as f:
        f.write('CAM-AUTO-START-001 ROI 560 4 1328 1055')
    for _ in range(120):
        time.sleep(.1)
        if json.loads(status.read_bytes())['stage']=='STOPPED':
            break
    rx.require(json.loads(status.read_bytes())['stage']=='STOPPED', 'NO_RELEASE')
    return main(preview_only=True)


if __name__ == '__main__':
    sys.exit(switch())
