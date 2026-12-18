import ctypes as ct
import re
import subprocess
import sys
import time

from PIL import Image


class XImage(ct.Structure):
    _fields_ = [("width", ct.c_int), ("height", ct.c_int), ("xoffset", ct.c_int),
                ("format", ct.c_int), ("data", ct.c_void_p), ("byte_order", ct.c_int),
                ("bitmap_unit", ct.c_int), ("bitmap_bit_order", ct.c_int),
                ("bitmap_pad", ct.c_int), ("depth", ct.c_int), ("bytes_per_line", ct.c_int),
                ("bits_per_pixel", ct.c_int), ("red_mask", ct.c_ulong),
                ("green_mask", ct.c_ulong), ("blue_mask", ct.c_ulong)]


def capture(window, width, height, destination):
    x11=ct.CDLL("libX11.so.6")
    x11.XOpenDisplay.argtypes=[ct.c_char_p]
    x11.XOpenDisplay.restype=ct.c_void_p
    x11.XGetImage.argtypes=[ct.c_void_p,ct.c_ulong,ct.c_int,ct.c_int,ct.c_uint,
                           ct.c_uint,ct.c_ulong,ct.c_int]
    x11.XGetImage.restype=ct.POINTER(XImage)
    x11.XDestroyImage.argtypes=[ct.POINTER(XImage)]
    x11.XCloseDisplay.argtypes=[ct.c_void_p]
    display=x11.XOpenDisplay(None)
    if not display:
        raise RuntimeError("Cannot open WSLg X display")
    try:
        pointer=x11.XGetImage(display,int(window,16),0,0,width,height,ct.c_ulong(-1),2)
        if not pointer:
            raise RuntimeError("Cannot read application window")
        try:
            f=pointer.contents
            if (f.bits_per_pixel,f.byte_order,f.red_mask,f.green_mask,f.blue_mask)!=(32,0,0xFF0000,0xFF00,0xFF):
                raise RuntimeError("Unexpected WSLg pixel format")
            buffer=ct.string_at(f.data,f.bytes_per_line*height)
            Image.frombytes("RGB",(width,height),buffer,"raw","BGRX",f.bytes_per_line,1).save(destination)
        finally:
            x11.XDestroyImage(pointer)
    finally:
        x11.XCloseDisplay(display)


name, destination = sys.argv[1:]
for _ in range(30):
    tree = subprocess.run(["xwininfo", "-root", "-tree"], capture_output=True, text=True, check=True).stdout
    window = next((l.split()[0] for l in tree.splitlines() if name in l and l.strip().startswith("0x")), None)
    if window is None:
        time.sleep(0.3)
        continue
    p = subprocess.run(["xwininfo", "-id", window], capture_output=True, text=True)
    if p.returncode == 0:
        numbers = [int(re.search(pattern, p.stdout).group(1)) for pattern in
                   (r"Absolute upper-left X:\s*(-?\d+)", r"Absolute upper-left Y:\s*(-?\d+)",
                    r"Width:\s*(\d+)", r"Height:\s*(\d+)")]
        x,y,w,h = numbers
        if w >= 400 and h >= 300:
            time.sleep(1)
            capture(window,w,h,destination)
            print(p.stdout)
            break
    time.sleep(0.3)
else:
    raise RuntimeError(f"Application window unavailable: {name}")
