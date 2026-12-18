"""仅管理本工具启动的子进程。"""
from contextlib import ExitStack, contextmanager
from pathlib import Path
import signal
import subprocess
import sys


@contextmanager
def child(log, *args):
    with Path(log).open("w") as stream:
        proc = subprocess.Popen([sys.executable, *args], stdout=stream, stderr=subprocess.STDOUT)
        unwinding = False
        try:
            yield proc
        except BaseException:
            unwinding = True
            raise
        finally:
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
                try:
                    proc.wait(timeout=6)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=5)
            stream.write(f"child_exit={proc.returncode}\n")
            if proc.returncode and not unwinding:
                raise RuntimeError(f"Child {args[0]} exited with {proc.returncode}; see {log}")


def monitor_session(path, case):
    with ExitStack() as stack:
        stack.enter_context(child(path/"detector.log", "node_main.py", "detector"))
        stack.enter_context(child(path/"camera.log", "node_main.py", "camera", "--case", case))
        monitor = stack.enter_context(child(path/"monitor.log", "monitor.py"))
        try:
            return monitor.wait()
        except KeyboardInterrupt:
            return 130
