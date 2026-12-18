import ctypes as c
import sys
from PIL import Image
x = c.CDLL('libX11.so.6')
x.XOpenDisplay.restype = c.c_void_p
display = x.XOpenDisplay(None)
class XImage(c.Structure):
    _fields_ = [(name, c.c_int) for name in ('width', 'height', 'xoffset', 'format')] + [('data', c.c_void_p)] + [(name, c.c_int) for name in ('byte_order', 'bitmap_unit', 'bitmap_bit_order', 'bitmap_pad', 'depth', 'bytes_per_line', 'bits_per_pixel')]
x.XGetImage.argtypes = [c.c_void_p, c.c_ulong, c.c_int, c.c_int, c.c_uint, c.c_uint, c.c_ulong, c.c_int]
x.XGetImage.restype = c.POINTER(XImage)
shot = x.XGetImage(display, int(sys.argv[1], 16), 0, 0, int(sys.argv[3]), int(sys.argv[4]), c.c_ulong(-1), 2).contents
Image.frombytes('RGB', (shot.width, shot.height), c.string_at(shot.data, shot.bytes_per_line * shot.height), 'raw', 'BGRX', shot.bytes_per_line).resize((1200,652)).save(sys.argv[2])
