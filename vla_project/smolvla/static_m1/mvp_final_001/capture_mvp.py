"""唯一采集进程。runfix.main 先执行本轮 preflight。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from session_mvp import runfix
if __name__=="__main__":runfix.main()
