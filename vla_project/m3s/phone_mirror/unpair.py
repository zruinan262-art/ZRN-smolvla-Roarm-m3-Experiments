"""只结束本机 M3S-PHONE-003 接收器。不会打开任何机械臂地址。"""
import hashlib
import http.client
from pathlib import Path
import os
import subprocess
import time

HOME=Path(__file__).resolve().parent
PAGE='c956f7e29013090517483aab335c9703e46ffc2119946a868bad78401e7869a0'


def ports():
    """用接收器的确切路径找出它在 Windows 本机的监听端口，兼容默认端口已占用的情况。"""
    if os.name!='nt':
        return []
    script=r"""
    $ErrorActionPreference='Stop'
    $owner=Get-CimInstance Win32_Process -Filter "Name='python.exe' AND CommandLine LIKE '%%M3S-PHONE-003%%receiver.py%%'" |
        Where-Object { $_.CommandLine -and $_.CommandLine.Contains($env:M3S_UNPAIR_RECEIVER) }
    foreach ($proc in $owner) {
        Get-NetTCPConnection -OwningProcess $proc.ProcessId -State Listen -LocalAddress '127.0.0.1' |
            Select-Object -ExpandProperty LocalPort
    }
    """.replace('%%','%')
    try:
        r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],
                         env=dict(os.environ,M3S_UNPAIR_RECEIVER=str(HOME/'receiver.py')),
                         stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=12,check=True)
        return [int(x) for x in r.stdout.split() if x.isdigit() and 0<int(x)<65536]
    except (OSError,subprocess.SubprocessError):
        return []


def request_close(port):
    address='127.0.0.1:'+str(port)
    conn=http.client.HTTPConnection('127.0.0.1',port,timeout=2)
    try:
        conn.request('GET','/',headers={'Accept-Encoding':'identity'})
        page=conn.getresponse()
        if page.status!=200 or hashlib.sha256(page.read(32768)).hexdigest()!=PAGE:
            return False
        conn.request('POST','/stop',body=b'',headers={'Origin':'http://'+address,'X-M3S-View':'close'})
        return conn.getresponse().status==200
    except (OSError,http.client.HTTPException):
        return False
    finally:
        conn.close()


def main():
    state=HOME/'current-view.json'
    if not state.is_file():
        print('没有运行中的手机配对会话。')
        return 0
    if not request_close(58397) and not any(request_close(p) for p in ports() if p!=58397):
        print('未找到匹配的控制台。请在 RoArm-Pair 的命令窗口按 Ctrl+C。')
        return 1
    for _ in range(35):
        if not state.exists() and not (HOME/'current-view.tmp').exists():
            print('手机接收端已关闭。')
            return 0
        time.sleep(.15)
    print('已请求关闭，尚未确认退出。')
    return 1


if __name__=='__main__':
    raise SystemExit(main())
