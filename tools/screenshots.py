"""Generates the README screenshots: opens the app in its own window and grabs only that window's rectangle.

    set M3P_ROOT=<folder with Supermodel.exe, Config, Roms ...>   (optional, otherwise <repo>/Supermodel Data)
    python tools/screenshots.py

Needs: pip install pillow pywebview
"""
import ctypes
import sys
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))
import app  # noqa: E402
import webview  # noqa: E402
from PIL import ImageGrab  # noqa: E402

OUT = REPO / "docs" / "screenshots"
W, H = 1360, 860
SHOTS = [  # (file, javascript to run, seconds to wait)
    ("library-grid.png", "vmode='grid';view='installed';render()", 1.5),
    ("library-list.png", "vmode='list';view='installed';render()", 1.5),
    ("game-settings.png", "vmode='grid';view='installed';render();open(games.find(g=>g.hasRom).id)", 1.5),
    ("controls.png", "closeDrawer();view='controls';render()", 2.0),
    ("settings.png", "view='settings';render()", 1.5),
]


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


def grab(title):
    u = ctypes.windll.user32
    hwnd = u.FindWindowW(None, title)
    u.SetForegroundWindow(hwnd)
    time.sleep(0.4)
    r = RECT()
    # exact visible frame (GetWindowRect also includes Windows' invisible resize borders)
    if ctypes.windll.dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(r), ctypes.sizeof(r)) != 0:
        u.GetWindowRect(hwnd, ctypes.byref(r))
    return ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom))


def run(win):
    time.sleep(3)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, js, wait in SHOTS:
        win.evaluate_js(js.replace("closeDrawer()", "close()") + ";$('#rootpath').textContent=''")
        time.sleep(wait)
        grab(app.APP_NAME).save(OUT / name)
        print("saved", name, flush=True)
    win.destroy()


if __name__ == "__main__":
    app.bootstrap()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    win = webview.create_window(app.APP_NAME, f"http://127.0.0.1:{srv.server_port}/", width=W, height=H,
                                x=60, y=40, on_top=True, background_color="#0b0d14")
    webview.start(run, win)
