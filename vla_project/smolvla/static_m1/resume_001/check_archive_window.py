"""对刚启动的 WIN-007 仅核对已解码首帧的本机窗口。关闭时再次核对程序和进程号。"""
import ctypes as c
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventory import environment, CHECK, rx


def close_verified():
    environment()
    u, k = c.windll.user32, c.windll.kernel32
    p, d, s = c.c_void_p, c.c_uint32, c.c_wchar_p
    u.FindWindowW.argtypes, u.FindWindowW.restype = (s,s), p
    u.GetWindowThreadProcessId.argtypes = (p,p)
    k.OpenProcess.argtypes, k.OpenProcess.restype = (d,d,d),p
    k.QueryFullProcessImageNameW.argtypes = (p,d,s,p)
    k.CloseHandle.argtypes = (p,)
    u.PostMessageW.argtypes = (p,d,p,p)
    title = 'M1 实拍回看  ·  第 2 轮  ·  20 Hz  ·  1 / 296     左右键翻帧  空格播放/暂停  Esc 关闭'
    for _ in range(120):
        h = u.FindWindowW('RoArmFixedDisplay003', title)
        if h:
            break
        time.sleep(.1)
    rx.require(h, 'NO_WIN007_FRAME')
    pid = d()
    u.GetWindowThreadProcessId(h, c.byref(pid))
    proc = k.OpenProcess(0x1000, 0, pid)
    rx.require(proc, 'PID_LOOKUP')
    try:
        path = c.create_unicode_buffer(512)
        size = d(len(path))
        rx.require(k.QueryFullProcessImageNameW(proc, 0, path, c.byref(size)) and
            path.value.lower() == r'C:\Users\localuser\AppData\Local\RoArmCodex\WSL-INTEROP-FIX-003\WIN-007.exe'.lower(),
            'APPLICATION_MISMATCH')
        time.sleep(.35)
        now = d()
        u.GetWindowThreadProcessId(h, c.byref(now))
        rx.require(now.value == pid.value and u.FindWindowW('RoArmFixedDisplay003', title) == h,
                   'WINDOW_CHANGED')
        rx.require(u.PostMessageW(h, 16, 0, 0), 'CLOSE')
        rx.store(CHECK / 'win007.json', dict(utc=rx.utc(), pid=pid.value, decoded=1, count=296,
                 scope='ARCHIVE_VIEWER_ONLY', close_requested=True))
    finally:
        k.CloseHandle(proc)


if __name__ == '__main__':
    close_verified()
