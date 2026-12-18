"""Send a test click to the explicitly identified RViz window on local X11."""
import ctypes as c
import re
import subprocess
import sys
import time

window = int(sys.argv[1], 16)
operation = sys.argv[2]
info = subprocess.check_output(["xwininfo", "-id", hex(window)], text=True)
if "/OFFICIAL-009-UI-001/control.rviz" not in info:
    prop = subprocess.check_output(["xprop", "-id", hex(window), "WM_TRANSIENT_FOR"], text=True)
    parent = re.search(r"0x[0-9a-f]+", prop)
    if not parent or "/OFFICIAL-009-UI-001/control.rviz" not in subprocess.check_output(
            ["xwininfo", "-id", parent.group(0)], text=True):
        raise SystemExit("Not the isolated UI test window")

def number(field):
    return int(re.search(re.escape(field) + r":\s+(-?[0-9]+)", info).group(1))

x = c.CDLL("libX11.so.6")
xt = c.CDLL("libXtst.so.6")
x.XOpenDisplay.restype = c.c_void_p
d = x.XOpenDisplay(None)
x.XSync.argtypes = [c.c_void_p, c.c_int]
if operation == "click":
    px, py = map(float, sys.argv[3:])
    # Stop button centre from the two observed WSL window sizes.
    if px == 1100 and py == 558 and number("Height") < 1050:
        py = 551
    absolute_x = number("Absolute upper-left X") + round(px * number("Width") / 1200)
    absolute_y = number("Absolute upper-left Y") + round(py * number("Height") / 652)
    if min(absolute_x, absolute_y) < 0:
        raise SystemExit("RViz not on the visible desktop")
    xt.XTestFakeMotionEvent.argtypes = [c.c_void_p, c.c_int, c.c_int, c.c_int, c.c_ulong]
    xt.XTestFakeButtonEvent.argtypes = [c.c_void_p, c.c_uint, c.c_int, c.c_ulong]
    xt.XTestFakeMotionEvent(d, -1, absolute_x, absolute_y, 0)
    for event in (1, 0):
        xt.XTestFakeButtonEvent(d, 1, event, 0)
        x.XSync(d, 0)
        time.sleep(0.06)
elif operation == "close":
    class ClientMessage(c.Structure):
        _fields_ = [("type", c.c_int), ("serial", c.c_ulong), ("send_event", c.c_int),
                    ("display", c.c_void_p), ("window", c.c_ulong), ("message_type", c.c_ulong),
                    ("format", c.c_int), ("data", c.c_long * 5)]
    class Event(c.Union):
        _fields_ = [("message", ClientMessage), ("padding", c.c_long * 24)]
    x.XInternAtom.argtypes = [c.c_void_p, c.c_char_p, c.c_int]
    x.XInternAtom.restype = c.c_ulong
    event = Event()
    event.message.type, event.message.display, event.message.window = 33, d, window
    event.message.message_type = x.XInternAtom(d, b"WM_PROTOCOLS", False)
    event.message.format = 32
    event.message.data[0] = x.XInternAtom(d, b"WM_DELETE_WINDOW", False)
    x.XSendEvent.argtypes = [c.c_void_p, c.c_ulong, c.c_int, c.c_long, c.POINTER(Event)]
    if x.XSendEvent(d, window, False, 0, c.byref(event)) == 0:
        raise SystemExit("Could not send window close event")
    x.XSync(d, 0)
else:
    raise SystemExit("Use click or close")
