"""只核验本次 WIN-005 的显示刷新，再向它的主窗口发 WM_CLOSE。绝不接触确认对话框。"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventory import c, environment, CHECK, rx, time, hashlib

TITLE = 'WIN-005  CAM-001 预览  ·  最多 5 分钟  ·  Q / Esc 停止'
EXE = r'C:\Users\localuser\AppData\Local\RoArmCodex\WSL-INTEROP-FIX-003\WIN-005.exe'


def inspect():
    environment()
    u, k, g = c.windll.user32, c.windll.kernel32, c.windll.gdi32
    P, I, D, S = c.c_void_p, c.c_int, c.c_uint32, c.c_wchar_p
    for fn, out, args in [
        (u.FindWindowW, P, (S, S)), (u.GetWindowThreadProcessId, D, (P, P)),
        (k.OpenProcess, P, (D, I, D)), (k.QueryFullProcessImageNameW, I, (P, D, S, P)),
        (k.CloseHandle, I, (P,)), (u.GetClientRect, I, (P, P)), (u.GetDC, P, (P,)),
        (u.ReleaseDC, I, (P, P)), (g.GetPixel, D, (P, I, I)),
        (u.PostMessageW, I, (P, D, P, P))]:
        fn.restype, fn.argtypes = out, args
    end = time.monotonic() + 75
    h = u.FindWindowW('RoArmFixedDisplay003', TITLE)
    while not h and time.monotonic() < end:
        time.sleep(.25)
        h = u.FindWindowW('RoArmFixedDisplay003', TITLE)
    rx.require(h, 'NO_PREVIEW_WINDOW')
    pid = D()
    u.GetWindowThreadProcessId(h, c.byref(pid))
    proc = k.OpenProcess(0x1000, 0, pid)
    rx.require(proc, 'PID_LOOKUP')
    try:
        path = c.create_unicode_buffer(512)
        count = D(len(path))
        rx.require(k.QueryFullProcessImageNameW(proc, 0, path, c.byref(count))
                   and path.value.lower() == EXE.lower(), 'OTHER_EXE')
    finally:
        k.CloseHandle(proc)
    obs = dict(utc=rx.utc(), pid=pid.value, app='WIN-005', window_matched=True,
               serial_opens=0, bytes_to_arm=0, samples=[])
    for n in range(32):
        rx.require(u.FindWindowW('RoArmFixedDisplay003', TITLE) == h, 'CLOSED_BY_OPERATOR')
        area = (I * 4)()
        rx.require(u.GetClientRect(h, area), 'RECT')
        dc = u.GetDC(h)
        try:
            # 只散列窗口内部的稀疏像素，不保存桌面、不保留像素。
            pix = [g.GetPixel(dc, area[2]*x//18, area[3]*y//12)
                   for x in range(2, 17, 2) for y in range(2, 11, 2)]
        finally:
            u.ReleaseDC(h, dc)
        if len(set(pix)) >= 8 and 0xffffffff not in pix:
            obs['samples'].append([time.monotonic_ns(), hashlib.sha256(str(pix).encode()).hexdigest()])
        if len({s[1] for s in obs['samples']}) >= 4:
            break
        time.sleep(.24)
    obs['refresh'] = len({s[1] for s in obs['samples']}) >= 4
    print('WIN-005 DISPLAY_REFRESH', obs['refresh'], 'PID', pid.value, flush=True)
    current = D()
    u.GetWindowThreadProcessId(h, c.byref(current))
    rx.require(current.value == pid.value and u.FindWindowW('RoArmFixedDisplay003', TITLE) == h,
               'WINDOW_CHANGED')
    rx.require(u.PostMessageW(h, 16, 0, 0), 'CLOSE')
    for _ in range(80):
        if u.FindWindowW('RoArmFixedDisplay003', TITLE) != h:
            break
        time.sleep(.1)
    obs['closed'] = u.FindWindowW('RoArmFixedDisplay003', TITLE) != h
    obs['finished'] = rx.utc()
    rx.store(CHECK / 'win005.json', obs)
    rx.require(obs['closed'] and obs['refresh'], 'REFRESH_OR_CLOSE_UNVERIFIED')


if __name__ == '__main__':
    inspect()
