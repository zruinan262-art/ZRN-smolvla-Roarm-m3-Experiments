"""M1-A 本次只读验收。只取设备元数据，禁止实例化串口后端、打开串口或运行 RX 入口。"""
import ctypes as c
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import windows_static as camera
import windows_rx as rx

BASE = Path(r'F:\VLA_Resources\SmolVLA\M3S-SMOL-TRAIN-002\static\resume-20261217T134916Z')
CHECK = BASE / 'checks'
ROI_FILE = Path(r'F:\VLA_Resources\Camera\CAM-001\Outputs\CAM-FAST-TRACK-003\roi.json')
CAM_SHA = '11f07053c12437278bc904e8070c43af8be0eb19a683aff728495607b54ff8d7'
ROI_SHA = '5556d30d5cf570ff7446f37473f566f009c7b7f637612ffa62b0b4465e3f580f'
ACTIVE_XYWH = (560, 4, 1328, 1055)


def read_preview_roi(raw):
    """仅预览支持重载左边界。右边、顶边、底边和原图尺寸固定，非法几何不能生效。"""
    r = json.loads(raw)
    xywh = r['roi']['xywh']
    rx.require(r['schema_version'] == 1 and r['camera'] == 'CAM-001'
               and r['roi']['pixel_space'] == 'raw' and r['roi']['source_resolution'] == [1920, 1080]
               and len(xywh) == 4 and all(type(n) is int for n in xywh)
               and 0 <= xywh[0] <= 800 and xywh[1:] == [4, 1888-xywh[0], 1055]
               and r['roi']['cropped_resolution'] == xywh[2:],
               'ROI_CHANGED')
    return xywh


def roi():
    raw = ROI_FILE.read_bytes()
    xywh = read_preview_roi(raw)
    rx.require(hashlib.sha256(raw).hexdigest()==ROI_SHA and tuple(xywh)==ACTIVE_XYWH, 'PROFILE_CHANGED')
    return xywh


def environment():
    rx.require(os.name == 'nt' and BASE.drive == 'F:' and len(sys.argv) == 1, 'WINDOWS_F_ONLY')
    rx.require(shutil.disk_usage(BASE).free > 2**31, 'LOW_SPACE')
    os.environ['TEMP'] = os.environ['TMP'] = str(BASE / 'tmp')


class Metadata:
    """仅向原 RX02 的身份核对函数提供 QueryDosDeviceW。这个对象没有打开或收发方法。"""
    check = staticmethod(rx.Win.check)

    def __init__(self):
        self.query = c.WinDLL('kernel32', use_last_error=True).QueryDosDeviceW
        self.query.argtypes = [c.c_wchar_p, c.c_wchar_p, c.c_uint32]
        self.query.restype = c.c_uint32


def inspect():
    environment()
    request = (CHECK / 'request.json').read_bytes()
    d = dict(utc=rx.utc(), wsl_request_sha256=hashlib.sha256(request).hexdigest(),
             serial_opens=0, bytes_to_arm=0, action_adapter='LOCKED', training_eligible=False,
             arm_power='UNKNOWN', disk_free=shutil.disk_usage(BASE).free)
    api = Metadata()
    try:
        d['port'] = rx.Win.inventory(api)
    except Exception as e:
        d['port'] = dict(status='UNVERIFIED', audit=getattr(api, 'audit', {}), reason=rx.problem(e))
    # 只按相关软件的进程名筛查。不会读取其他程序的命令行或复制进程句柄。
    d['device'] = camera.ps(r"""
$rows=@(Get-CimInstance -ClassName Win32_PnPEntity -Filter "PNPClass='Ports' OR PNPClass='Camera' OR PNPClass='Image' OR DeviceID LIKE '%VID_10C4%'" |
 Where-Object {$_.Present -and $_.PNPDeviceID -match 'VID_10C4&PID_EA60|VID_05A3&PID_9230'})
$drv=@(Get-CimInstance -ClassName Win32_PnPSignedDriver -Filter "DeviceID LIKE '%VID_10C4%'" |
 Where-Object {$_.DeviceID -in $rows.PNPDeviceID} |
 Select-Object DriverVersion,DriverProviderName,InfName,IsSigned)
$service=Get-CimInstance -ClassName Win32_SystemDriver -Filter "Name='silabser'" | Select-Object Name,State,Started
$proc=@(Get-Process | Where-Object {$_.ProcessName -match '^(putty|ttermpro|MobaXterm|sscom.*|serialmonitor|XCOM|Arduino IDE|arduino-cli|roarm.*|CoolTerm|RealTerm|SerialPort.*|QCOM|SerialTool|picocom|minicom|lerobot.*)$'} | Select-Object -ExpandProperty ProcessName -Unique)
[pscustomobject]@{devices=@($rows | Select-Object Name,Status,ConfigManagerErrorCode,Service,
 @{n='vid_pid';e={if($_.PNPDeviceID -match 'VID_10C4'){'10C4:EA60'}else{'05A3:9230'}}})
 driver=$drv; service=$service; possible_clients=$proc; occupancy='UNKNOWN_NO_EXCLUSIVE_PROBE'} | ConvertTo-Json -Depth 5 -Compress
""")
    index, identity = camera.directshow()
    rx.require(identity == CAM_SHA, 'CAMERA_IDENTITY_CHANGED')
    d['cam'] = dict(index=index, sha256=identity, vid_pid='05A3:9230', roi=roi(), roi_sha256=ROI_SHA)
    d['finished'] = rx.utc()
    rx.store(CHECK / 'inventory.json', d)
    print(json.dumps(d, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    inspect()
