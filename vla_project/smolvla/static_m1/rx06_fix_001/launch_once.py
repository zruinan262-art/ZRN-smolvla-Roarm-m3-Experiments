"""单次 RX06-FIX-001 桌面入口。仅固定脚本，无可配置参数或重试。"""
from pathlib import Path
import os,sys,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from experiment import HOME as HERE,CHECK,SITE,ID
from authfix import preflight
from joint import put,rx

def main():
    token=preflight()
    # 子进程重新执行完整核查，摄像头与终端任务分离。主进程不打开串口。
    os.environ["TEMP"]=os.environ["TMP"]=str(SITE/"tmp")
    with (CHECK/"launch.log").open("xb") as log:
        p=subprocess.Popen([sys.executable,"-I","-B","-X","utf8",str(HERE/"runfix.py")],
            cwd=SITE,stdin=subprocess.DEVNULL,stdout=log,stderr=log,close_fds=True,
            creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    put(CHECK/"launch.json",dict(id=ID,pid=p.pid,permit_sha256=token,utc=rx.utc()))
    print(ID,"PID",p.pid,flush=True)

if __name__=="__main__":
    main()
