"""M3S-NVS-001 只读 Windows 已有端口列表。无串口打开、写入、配对或设备配置。"""
import json
import os
from datetime import datetime
from pathlib import Path
import re
import subprocess

# 仅输出端口和 USB 厂商、产品编号，避免在磁盘中记录完整 PNP 实例号。
PNP = r"""
$ErrorActionPreference = 'Stop'
Get-CimInstance -ClassName Win32_PnPEntity -Filter "PNPClass='Ports'" |
    ForEach-Object {
        if ($_.Name -match '\((COM[0-9]+)\)' -and $_.ConfigManagerErrorCode -eq 0) {
            $port = $Matches[1]
            if ($_.PNPDeviceID -match 'VID_([0-9a-f]{4}).*PID_([0-9a-f]{4})') {
                Write-Output ($port + ' ' + $Matches[1] + ' ' + $Matches[2])
            }
        }
    }
"""


def candidates(active, metadata):
    # 只将当前注册表声明为存在的 COM 口与即插即用信息关联，不据此直接选定设备。
    live={p.upper() for p in active if isinstance(p,str) and re.fullmatch(r'COM[1-9][0-9]*',p,re.I)}
    ids={}
    for line in metadata.splitlines():
        m=re.fullmatch(r'(COM[1-9][0-9]*) ([0-9A-F]{4}) ([0-9A-F]{4})',line.strip(),re.I)
        if m:
            ids[m[1].upper()]=m[2].upper()+':'+m[3].upper()
    return [{'port':p,'vid_pid':ids.get(p)} for p in sorted(live,key=lambda k:int(k[3:]))]


def main():
    if os.name!='nt':
        raise SystemExit('请在 Windows 运行，未打开任何串口。')
    import winreg
    active=[]
    result={'id':'M3S-NVS-001-PORTS','checked_at':datetime.now().astimezone().isoformat(timespec='seconds'),
            'registry':'ok','pnp':'ok','serial_opens':0,'bytes_sent':0}
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DEVICEMAP\SERIALCOMM',
                            0,winreg.KEY_READ) as reg:
            for index in range(winreg.QueryInfoKey(reg)[1]):
                active.append(winreg.EnumValue(reg,index)[1])
    except FileNotFoundError:
        result['registry']='no_serial_map'
    except OSError:
        result['registry']='unavailable'
    meta=''
    try:
        proc=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',PNP],
                            capture_output=True,timeout=12,check=True)
        meta=proc.stdout.decode('ascii','ignore')
    except (OSError,subprocess.SubprocessError):
        result['pnp']='unavailable'
    result['ports']=candidates(active,meta)
    dest=Path(__file__).resolve().with_name('windows-ports.json')
    tmp=dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(result,indent=2),encoding='utf-8')
    os.replace(tmp,dest)
    print('已列出当前端口，未打开串口，未发送指令。')
    for row in result['ports']:print(row['port'],row['vid_pid'] or '未识别 USB 型号')


if __name__=='__main__':
    main()
