"""单次联合入口。无重试，子进程再次核验许可并独占创建目录。"""
import sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from session_mvp import *
token=preflight()
os.environ["TEMP"]=os.environ["TMP"]=str(SITE/"tmp")
if Path(sys.argv[0]).name=="start_mvp.py" and __name__=="__main__":
    with (CHECK/"launch.log").open("xb") as log:
        p=subprocess.Popen([sys.executable,"-I","-B","-X","utf8",str(ROOT/"capture_mvp.py")],
            cwd=SITE,stdin=subprocess.DEVNULL,stdout=log,stderr=log,close_fds=True,
            creationflags=subprocess.DETACHED_PROCESS|subprocess.CREATE_NEW_PROCESS_GROUP)
    put(CHECK/"launch.json",dict(id=ID,pid=p.pid,permit_sha256=token,utc=e.rx.utc()))
    print(ID,p.pid)
