"""本次 RX05 专用桌面启动器。摄像头窗口可在串口接收结束后保留，无重试或重连。"""
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from powered import preflight, SESSION, SITE, CHECK
from timeline import ID, need, put, sha
from windows_rx import utc


def main():
    need(len(sys.argv)==1 and sys.flags.isolated and sys.dont_write_bytecode and os.name=="nt",
         "FIXED_WINDOWS_ENTRY")
    ticket=preflight()
    need(not SESSION.exists(),"NO_REPEAT")
    # F 盘仅创建本次日志。父进程没有串口操作，子进程再独立校验现场凭据。
    with (CHECK/"launch.log").open("xb") as log:
        child=subprocess.Popen([sys.executable,"-I","-B","-X","utf8",str(HERE/"powered.py")],
               cwd=SITE,stdin=subprocess.DEVNULL,stdout=log,stderr=log,close_fds=True,
               creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    stamp=dict(id=ID,pid=child.pid,utc=utc(),launcher_sha256=sha(Path(__file__)),permit_sha256=ticket)
    put(CHECK/"launch.json",stamp)
    print("RX05 PID",child.pid,"launch once",flush=True)


if __name__=="__main__":
    main()
