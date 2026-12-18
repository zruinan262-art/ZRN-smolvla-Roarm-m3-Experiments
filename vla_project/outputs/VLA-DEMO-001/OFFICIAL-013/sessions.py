"""只启动和回收本轮可视化进程。"""
from contextlib import contextmanager, ExitStack
from pathlib import Path
import signal
import subprocess

from launch_local import child


@contextmanager
def rviz(path):
    with Path(path).open("w") as stream:
        proc = subprocess.Popen(["rviz2", "-d", "localization.rviz"], stdout=stream, stderr=subprocess.STDOUT)
        try:
            yield proc
        finally:
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    proc.wait(timeout=5)
            stream.write(f"child_exit={proc.returncode}\n")


@contextmanager
def participants(directory):
    with ExitStack() as stack:
        for role in ("detector", "localizer"):
            stack.enter_context(child(directory/(role+".log"), "node_main.py", role))
        monitor = stack.enter_context(child(directory/"monitor.log", "monitor.py"))
        viewer = stack.enter_context(rviz(directory/"rviz.log"))
        yield monitor, viewer


def monitor_session(directory):
    with participants(directory) as (monitor, _), child(directory/"camera.log", "node_main.py", "camera"):
        try:
            return monitor.wait()
        except KeyboardInterrupt:
            return 130
