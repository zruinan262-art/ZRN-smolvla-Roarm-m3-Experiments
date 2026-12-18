"""仅启动 M2 的本地预览窗口，复用相机进程。"""
import sys,os,subprocess
from pathlib import Path
root=Path("F:/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs/M2-001")
if __name__=="__main__" and sys.flags.isolated and os.name=="nt" and len(sys.argv)==1:
    with (root/"preview.log").open("xb") as log:
        p=subprocess.Popen([sys.executable,"-I","-B","-X","utf8",str(Path(__file__).with_name("station_m2.py"))],
            cwd=root,stdin=subprocess.DEVNULL,stdout=log,stderr=log,close_fds=True,
            creationflags=subprocess.DETACHED_PROCESS|subprocess.CREATE_NEW_PROCESS_GROUP)
    print("M2 preview PID",p.pid)
