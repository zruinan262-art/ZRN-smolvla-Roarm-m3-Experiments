"""RX06-FIX-001 仅查询 PnP、驱动及占用线索，不创建串口句柄或摄像头。"""
from pathlib import Path
import os,sys,json,shutil
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent/"resume_001")]
from inventory import Metadata,rx,camera,CAM_SHA,roi

BASE=Path("F:/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z")
OLD=BASE.parent/"rx06-08-20261217T145958Z/one-connection"

def inspect_driver():
    # 仅列相关程序名。SERIALCOMM/PnP 和进程筛查都不能代替独占打开的最终结果。
    return camera.ps(r"""
$ids=@(Get-CimInstance -ClassName Win32_PnPEntity -Filter "PNPClass='Ports'" | Where-Object {$_.Present -and $_.Name -match '\(COM4\)' -and $_.PNPDeviceID -like 'USB\VID_10C4&PID_EA60*'} | Select-Object -ExpandProperty PNPDeviceID)
$d=@(Get-CimInstance -ClassName Win32_PnPSignedDriver -Filter "DeviceID LIKE '%VID_10C4%'" |
 Where-Object {$_.DeviceID -in $ids} | Select-Object DriverVersion,DriverProviderName,InfName,IsSigned)
$svc=Get-CimInstance -ClassName Win32_SystemDriver -Filter "Name='silabser'" | Select-Object Name,State,Started
$clients=@(Get-Process | Where-Object {$_.ProcessName -match '^(putty|ttermpro|MobaXterm|sscom.*|serialmonitor|XCOM|Arduino IDE|arduino-cli|roarm.*|CoolTerm|RealTerm|SerialPort.*|QCOM|SerialTool|picocom|minicom|lerobot.*)$'} | Select-Object -ExpandProperty ProcessName -Unique)
[pscustomobject]@{driver=$d; service=$svc; possible_clients=$clients; exact_occupancy='UNKNOWN_BEFORE_EXCLUSIVE_OPEN'} | ConvertTo-Json -Depth 5 -Compress
""")

def main():
    rx.require(os.name=="nt" and sys.flags.isolated and len(sys.argv)==1 and BASE.drive=="F:","FIXED")
    os.environ["TEMP"]=os.environ["TMP"]=str(BASE/"tmp")
    info=dict(utc=rx.utc(),port=rx.Win.inventory(Metadata()),status=inspect_driver(),roi=roi(),
              serial_opens=0,tx=0,free=shutil.disk_usage(BASE).free)
    idx,digest=camera.directshow()
    rx.require(digest==CAM_SHA,"VISION")
    info["camera"]=dict(index=idx,sha=digest)
    info["preview"]=json.loads((OLD/"current.json").read_bytes())
    info["finished"]=rx.utc()
    rx.store(BASE/"checks/metadata.json",info)
    print(json.dumps(info["status"]),flush=True)
if __name__=="__main__":
    main()
