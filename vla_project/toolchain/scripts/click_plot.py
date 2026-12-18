"""Click a point inside the named test application's own X11 window."""
import ctypes as ct
import re
import subprocess
import sys

name,x,y=sys.argv[1:]
tree=subprocess.check_output(["xwininfo","-root","-tree"],text=True)
candidates=[line.split()[0] for line in tree.splitlines() if f'"{name}"' in line and "PlotJuggler" in line]
if len(candidates)!=1:
    raise RuntimeError("Ambiguous or missing PlotJuggler test window")
window=subprocess.check_output(["xwininfo","-id",candidates[0]],text=True)
ax,ay,w,h=[int(re.search(p,window).group(1)) for p in (
    r"Absolute upper-left X:\s*(-?\d+)",r"Absolute upper-left Y:\s*(-?\d+)",
    r"Width:\s*(\d+)",r"Height:\s*(\d+)")]
x,y=int(x),int(y)
assert 0<=x<w and 0<=y<h
x11=ct.CDLL("libX11.so.6")
xtst=ct.CDLL("libXtst.so.6")
x11.XOpenDisplay.restype=ct.c_void_p
x11.XOpenDisplay.argtypes=[ct.c_char_p]
x11.XFlush.argtypes=[ct.c_void_p]
x11.XCloseDisplay.argtypes=[ct.c_void_p]
xtst.XTestFakeMotionEvent.argtypes=[ct.c_void_p,ct.c_int,ct.c_int,ct.c_int,ct.c_ulong]
xtst.XTestFakeButtonEvent.argtypes=[ct.c_void_p,ct.c_uint,ct.c_int,ct.c_ulong]
display=x11.XOpenDisplay(None)
assert display
try:
    xtst.XTestFakeMotionEvent(display,-1,ax+x,ay+y,0)
    xtst.XTestFakeButtonEvent(display,1,1,0)
    xtst.XTestFakeButtonEvent(display,1,0,0)
    x11.XFlush(display)
finally:
    x11.XCloseDisplay(display)
