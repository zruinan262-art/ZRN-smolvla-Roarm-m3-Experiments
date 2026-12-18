import ctypes as c
import sys
import re
import subprocess
import time
from PIL import Image
x = c.CDLL('libX11.so.6')
x.XOpenDisplay.restype = c.c_void_p
display = x.XOpenDisplay(None)
class XImage(c.Structure):
    _fields_ = [(name, c.c_int) for name in ('width', 'height', 'xoffset', 'format')] + [('data', c.c_void_p)] + [(name, c.c_int) for name in ('byte_order', 'bitmap_unit', 'bitmap_bit_order', 'bitmap_pad', 'depth', 'bytes_per_line', 'bits_per_pixel')]
x.XGetImage.argtypes = [c.c_void_p, c.c_ulong, c.c_int, c.c_int, c.c_uint, c.c_uint, c.c_ulong, c.c_int]
x.XGetImage.restype = c.POINTER(XImage)
window = int(sys.argv[1], 16)
info = subprocess.check_output(["xwininfo", "-id", sys.argv[1]], text=True)
root = subprocess.check_output(["xwininfo", "-root"], text=True)
def field(text, name):
    return int(re.search(rf"^\s*{name}:\s*(-?\d+)", text, re.MULTILINE).group(1))

left = field(info, "Absolute upper-left X")
top = field(info, "Absolute upper-left Y")
crop_x, crop_y = max(0, -left), max(0, -top)
width = min(int(sys.argv[3]), field(root, "Width") - left) - crop_x
height = min(int(sys.argv[4]), field(root, "Height") - top) - crop_y
if min(width, height) <= 0:
    raise RuntimeError("Sphere RViz window is outside the X screen")
# Allow RViz to paint the state already received by the test subscriber.
time.sleep(0.5)
shot = x.XGetImage(display, window, crop_x, crop_y, width, height, c.c_ulong(-1), 2).contents
frame = Image.frombytes("RGB", (shot.width, shot.height),
                        c.string_at(shot.data, shot.bytes_per_line * shot.height),
                        "raw", "BGRX", shot.bytes_per_line)
frame.thumbnail((1600, 1000))
frame.save(sys.argv[2])
