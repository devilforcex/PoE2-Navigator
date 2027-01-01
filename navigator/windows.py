"""Windows desktop integration. No keyboard hooks, input injection or game handles beyond HWND."""
import ctypes as c
from ctypes import wintypes as w

user = c.WinDLL("user32", use_last_error=True)
gdi = c.WinDLL("gdi32", use_last_error=True)
P = c.c_void_p
I = c.c_int


def bind(dll, name, result, *args):
    fn = getattr(dll, name)
    fn.restype = result
    fn.argtypes = args
    return fn


foreground = bind(user, "GetForegroundWindow", P)
title = bind(user, "GetWindowTextW", I, P, w.LPWSTR, I)
rect = bind(user, "GetClientRect", I, P, c.POINTER(w.RECT))
to_screen = bind(user, "ClientToScreen", I, P, c.POINTER(w.POINT))
monitor = bind(user, "MonitorFromWindow", P, P, w.DWORD)
info = bind(user, "GetMonitorInfoW", I, P, P)
get_dc = bind(user, "GetDC", P, P)
release = bind(user, "ReleaseDC", I, P, P)
memory = bind(gdi, "CreateCompatibleDC", P, P)
create = bind(gdi, "CreateCompatibleBitmap", P, P, I, I)
select = bind(gdi, "SelectObject", P, P, P)
copy = bind(gdi, "BitBlt", I, P, I, I, I, I, P, I, I, w.DWORD)
read = bind(gdi, "GetDIBits", I, P, P, w.UINT, w.UINT, P, P, w.UINT)
delete = bind(gdi, "DeleteObject", I, P)
free = bind(gdi, "DeleteDC", I, P)
register = bind(user, "RegisterHotKey", I, P, I, w.UINT, w.UINT)
unregister = bind(user, "UnregisterHotKey", I, P, I)
HOTKEY = 0x0312
KEYS = {1000+n: n for n in range(6, 11)}


class Monitor(c.Structure):
    _fields_ = [("size", w.DWORD), ("full", w.RECT), ("work", w.RECT),
                ("flags", w.DWORD), ("device", w.WCHAR*32)]


def game_window():
    hwnd = foreground()
    buf = c.create_unicode_buffer(256)
    title(hwnd, buf, len(buf))
    if buf.value.strip().casefold() not in ("path of exile 2", "path of exile 2 (64-bit)"):
        return None
    return hwnd


def monitor_name(hwnd):
    m = Monitor()
    m.size = c.sizeof(m)
    return m.device if info(monitor(hwnd, 2), c.byref(m)) else ""


def crop_size(width, height):
    x, y = round(width*.14), round(height*.10)
    return x, y, width-2*x, height-2*y


def snapshot(hwnd, *, journal=False):
    """One desktop BitBlt. Only explicit journal scans include client margins."""
    import numpy as np
    r, pt = w.RECT(), w.POINT()
    if not rect(hwnd, c.byref(r)) or not to_screen(hwnd, c.byref(pt)):
        raise OSError("Client area unavailable")
    x, y, width, height = (0, 0, r.right, r.bottom) if journal else crop_size(r.right, r.bottom)
    if min(width, height) < 220:
        raise OSError("Window too small")
    dc = get_dc(None)
    mem = memory(dc) if dc else None
    bmp = create(dc, width, height) if mem else None
    try:
        if not bmp:
            raise OSError("Bitmap unavailable")
        old = select(mem, bmp)
        try:
            if not old or game_window() != hwnd:
                raise OSError("Focus lost")
            if not copy(mem, 0, 0, width, height, dc, pt.x+x, pt.y+y, 0x00CC0020):
                raise OSError("BitBlt")
        finally:
            if old:
                select(mem, old)
        header = (c.c_int32 * 11)(40, width, -height, (32 << 16) | 1)
        bgra = np.empty((height, width, 4), dtype=np.uint8)
        if read(mem, bmp, 0, height, bgra.ctypes.data, header, 0) != height:
            raise OSError("GetDIBits")
        if bgra[:, :, :3].max() < 12:
            raise OSError("Black frame")
        return bgra
    finally:
        if bmp:
            delete(bmp)
        if mem:
            free(mem)
        if dc:
            release(None, dc)
