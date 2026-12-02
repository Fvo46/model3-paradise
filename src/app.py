"""Model3 Paradise - a modern GUI for the Supermodel arcade emulator (Sega Model 3).

Copyright (C) 2026 Fvo46 - licensed under the GNU GPL v3 (see LICENSE). Written by Fvo46 with the assistance of Claude (Anthropic).
Not affiliated with the Supermodel Team. Supermodel is (c) The Supermodel Team, GPLv3 - https://github.com/trzy/Supermodel

Run with:  pythonw app.py      |  headless (for Playnite & co.):  "Model3 Paradise.exe" --play <romset|rom.zip>
Backend = tiny local HTTP server (stdlib). Frontend = ui/index.html shown in a
native WebView2 window (pywebview) or, as a fallback, the default browser.
"""
import json
import os
import re
import subprocess
import urllib.parse
import sys
import threading
import webbrowser
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

FROZEN = getattr(sys, "frozen", False)
APP_NAME = "Model3 Paradise"
APP_VERSION = "0.9.12"
OPEN_URLS = {
    "https://github.com/trzy/Supermodel",
    "https://www.gnu.org/licenses/gpl-3.0.html",
}
HERE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))   # bundled resources (ui, icon, runtime)
# Where things live:
#  * source/dev run:  <repo>/Supermodel Data  (override with the M3P_ROOT environment variable)
#  * exe placed inside (or one level below) an existing Supermodel folder: that folder is used as-is (in-place mode)
#  * exe anywhere else (portable mode): everything is created in "<exe folder>/Supermodel Data"
if FROZEN:
    BASE = Path(sys.executable).resolve().parent
    _found = next((d for d in (BASE, BASE.parent)
                   if (d / "Supermodel.exe").exists() and (d / "Config" / "Games.xml").exists()), None)
    if _found:
        ROOT = _found
        PROJ = ROOT / "Launcher" / "Proyecto"
        PORTABLE = False
    else:
        ROOT = BASE / "Supermodel Data"
        PROJ = ROOT / "Launcher"
        PORTABLE = True
else:
    # Development run from the repo: data lives in <repo>/Supermodel Data (or $M3P_ROOT, e.g. an existing Supermodel folder)
    ROOT = Path(os.environ["M3P_ROOT"]) if os.environ.get("M3P_ROOT") else Path(__file__).resolve().parent.parent / "Supermodel Data"
    PROJ = ROOT / "Launcher"
    PORTABLE = not (ROOT / "Supermodel.exe").exists()
RUNTIME = (HERE / "runtime") if FROZEN else (Path(__file__).resolve().parent.parent / "runtime")
COVERS = PROJ / "covers"            # custom covers (take priority over Snaps/)
ICON = HERE / "icon.ico"
EXE = ROOT / "Supermodel.exe"
SNAPS = ROOT / "Snaps"
GAMES_XML = ROOT / "Config" / "Games.xml"
FAV_FILE = ROOT / "favorite.txt"          # same format as the old UI (one romset per line)
SETTINGS_FILE = PROJ / "launcher_settings.json"
LOG_FILE = ROOT / "Supermodel.log"
INI_FILE = ROOT / "Config" / "Supermodel.ini"
INI_BACKUP = ROOT / "Config" / "Supermodel.ini.original-backup"
INPUT_KEY = re.compile(r"^(Input[A-Za-z0-9]+)\s*=\s*(.*?)\s*$")
NON_BINDING = re.compile(r"^Input(System|Digital|Key|Mouse|AutoTrigger)")


_engine = {}


def engine_info():
    """Version string and capabilities of the bundled Supermodel binary (cached)."""
    if _engine:
        return _engine
    out = ""
    try:
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        out = subprocess.run([str(EXE), "-help"], capture_output=True, text=True, timeout=15,
                             cwd=str(ROOT), creationflags=flags).stdout or ""
    except Exception:
        pass
    m = re.search(r"\(Version ([^)]+)\)", out)
    _engine.update(version=m.group(1) if m else "?", noQuad="-no-quad-rendering" in out)
    return _engine


def bootstrap():
    """Portable mode: unpack the bundled Supermodel runtime next to the exe (first run / after an update)."""
    PROJ.mkdir(parents=True, exist_ok=True)
    if not PORTABLE:
        return
    rt = RUNTIME
    if not rt.is_dir():
        raise SystemExit("runtime/ not found - run build.ps1 first (it fetches the Supermodel engine).")
    ROOT.mkdir(parents=True, exist_ok=True)
    for d in ("Roms", "NVRAM", "Saves", "Snaps", "Config", "Assets"):
        (ROOT / d).mkdir(exist_ok=True)
    always_refresh = {"Supermodel.exe", "Config/Games.xml", "Config/Music.xml", "LICENSE.txt"}
    for src in rt.rglob("*"):
        if not src.is_file():
            continue
        rel = src.relative_to(rt).as_posix()
        dst = ROOT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists() or (rel in always_refresh and dst.stat().st_size != src.stat().st_size):
            dst.write_bytes(src.read_bytes())
    if INI_FILE.exists() and not INI_BACKUP.exists():
        INI_BACKUP.write_bytes(INI_FILE.read_bytes())


def roms_dir():
    d = load_json(SETTINGS_FILE, {}).get("romsDir")
    return Path(d) if d else ROOT / "Roms"


def read_inputs():
    out = {}
    try:
        in_global = False
        for line in INI_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
            t = line.strip()
            if t.startswith("["):
                in_global = t.replace(" ", "").lower() == "[global]"
            m = INPUT_KEY.match(t) if in_global else None
            if m and not NON_BINDING.match(m.group(1)):
                out[m.group(1)] = m.group(2)
    except Exception:
        pass
    return out


def write_inputs(values):
    clean = {}
    for k, v in values.items():
        if re.match(r"^Input[A-Za-z0-9]+$", k) and not NON_BINDING.match(k) and re.match(r"^[A-Za-z0-9_,]*$", v):
            clean[k] = v.strip(",") or "NONE"
    raw = INI_FILE.read_bytes()
    if not INI_BACKUP.exists():
        INI_BACKUP.write_bytes(raw)
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8", errors="replace").splitlines()
    in_global = False
    done = set()
    for i, line in enumerate(lines):
        t = line.strip()
        if t.startswith("["):
            in_global = t.replace(" ", "").lower() == "[global]"
            continue
        m = INPUT_KEY.match(t) if in_global else None
        if m and m.group(1) in clean:
            lines[i] = f"{m.group(1)} = {clean[m.group(1)]}"
            done.add(m.group(1))
    INI_FILE.write_bytes((nl.join(lines) + nl).encode("utf-8"))
    return {"ok": True, "saved": len(done)}


def restore_inputs():
    if not INI_BACKUP.exists():
        return {"ok": False, "error": "No hay copia original"}
    INI_FILE.write_bytes(INI_BACKUP.read_bytes())
    return {"ok": True}

DEFAULTS = {
    "resolution": "1280x960", "fullscreen": True, "borderless": False, "vsync": True,
    "throttle": True, "showFps": False, "wideScreen": False, "wideBg": False,
    "stretch": False, "supersampling": 1, "upscaleMode": 2, "crtColors": 0,
    "new3d": True, "quadRendering": False, "trueHz": False,
    "sound": True, "dsb": True, "soundVolume": 100, "musicVolume": 100,
    "balance": 0, "channels": 2, "flipStereo": False,
    "forceFeedback": False, "crosshairs": 0, "noWhiteFlash": False,
    "multiThreaded": True, "gpuThread": True, "ppcFrequency": 0,
    "net": True,
    "extraArgs": "",
}

lock = threading.Lock()
running = {"proc": None, "game": None}


def load_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return default


def save_settings(data):
    SETTINGS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def read_favs():
    try:
        return [l.strip() for l in FAV_FILE.read_text(encoding="utf-8").splitlines() if l.strip()]
    except Exception:
        return []


def write_favs(favs):
    FAV_FILE.write_text("\n".join(favs), encoding="utf-8")


def parse_games():
    games = []
    try:
        tree = ET.parse(GAMES_XML)
    except Exception:
        return games
    for g in tree.getroot().findall("game"):
        ident = g.find("identity")
        txt = lambda t: (ident.findtext(t) or "").strip() if ident is not None else ""
        hw = g.find("hardware")
        inputs = [i.get("type") for i in hw.iter("input")] if hw is not None else []
        name = g.get("name")
        games.append({
            "id": name, "parent": g.get("parent"), "title": txt("title"), "version": txt("version"),
            "year": txt("year"), "maker": txt("manufacturer"),
            "stepping": (hw.findtext("stepping") or "").strip() if hw is not None else "",
            "platform": (hw.findtext("platform") or "").strip() if hw is not None else "",
            "inputs": [i for i in inputs if i != "common"],
        })
    return games


def library():
    gm = parse_games()
    favs = set(read_favs())
    cfg = load_json(SETTINGS_FILE, {})
    per_game = cfg.get("games", {})
    out = []
    for g in gm:
        g["hasRom"] = (roms_dir() / f"{g['id']}.zip").exists()
        cv = find_cover(g["id"])
        g["hasSnap"] = cv is not None
        g["snapV"] = int(cv.stat().st_mtime) if cv else 0
        g["fav"] = g["id"] in favs
        g["custom"] = g["id"] in per_game
        out.append(g)
    return out


def find_cover(gid):
    for d in (COVERS, SNAPS):
        for ext in (".jpg", ".png", ".webp", ".jpeg"):
            p = d / f"{gid}{ext}"
            if p.exists():
                return p
    return None


def sniff(data):
    if data[:3] == bytes([0xFF, 0xD8, 0xFF]):
        return ".jpg"
    if data[:4] == bytes([0x89, 0x50, 0x4E, 0x47]):
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


def set_cover(gid, source):
    """source = http(s) URL or local file path chosen by the user."""
    import urllib.request
    source = source.strip().strip('"')
    if not re.match(r"^[A-Za-z0-9_\-]+$", gid):
        return {"ok": False, "error": "ID de juego inválido"}
    try:
        if re.match(r"^https?://", source, re.I):
            req = urllib.request.Request(source, headers={"User-Agent": "Mozilla/5.0"})
            data = urllib.request.urlopen(req, timeout=20).read(15_000_000)
        else:
            data = Path(source).read_bytes()
    except Exception as e:
        return {"ok": False, "error": f"No se pudo obtener la imagen: {e}"}
    ext = sniff(data)
    if not ext:
        return {"ok": False, "error": "El archivo no es una imagen JPG/PNG/WEBP"}
    COVERS.mkdir(exist_ok=True)
    for old in COVERS.glob(f"{gid}.*"):
        old.unlink()
    (COVERS / f"{gid}{ext}").write_bytes(data)
    return {"ok": True}


def remove_cover(gid):
    for old in COVERS.glob(f"{gid}.*"):
        old.unlink()
    return {"ok": True}


def build_args(game_id, opts):
    o = {**DEFAULTS, **opts}
    a = [str(EXE), str(roms_dir() / f"{game_id}.zip")]
    m = re.match(r"^\s*(\d+)\s*[x,]\s*(\d+)\s*$", str(o["resolution"]))
    if m:
        a.append(f"-res={m.group(1)},{m.group(2)}")
    a.append("-fullscreen" if o["fullscreen"] else ("-borderless" if o["borderless"] else "-window"))
    if o["borderless"] and not o["fullscreen"]:
        pass
    a.append("-vsync" if o["vsync"] else "-no-vsync")
    if not o["throttle"]:
        a.append("-no-throttle")
    if o["showFps"]:
        a.append("-show-fps")
    if o["trueHz"]:
        a.append("-true-hz")
    if o["wideScreen"]:
        a.append("-wide-screen")
        if o["wideBg"]:
            a.append("-wide-bg")
    if o["stretch"]:
        a.append("-stretch")
    a.append(f"-ss={int(o['supersampling'])}")
    a.append(f"-upscalemode={int(o['upscaleMode'])}")
    a.append(f"-crtcolors={int(o['crtColors'])}")
    a.append("-new3d" if o["new3d"] else "-legacy3d")
    if o["quadRendering"]:
        a.append("-quad-rendering")
    elif engine_info()["noQuad"]:
        a.append("-no-quad-rendering")      # newer engines enable quad rendering by default
    if o["noWhiteFlash"]:
        a.append("-no-white-flash")
    if not o["sound"]:
        a.append("-no-sound")
    if not o["dsb"]:
        a.append("-no-dsb")
    a += [f"-sound-volume={int(o['soundVolume'])}", f"-music-volume={int(o['musicVolume'])}",
          f"-balance={int(o['balance'])}"]
    a.append(f"-channels={int(o['channels'])}")
    if o["flipStereo"]:
        a.append("-flip-stereo")
    if o["forceFeedback"]:
        a.append("-force-feedback")
    if int(o["crosshairs"]):
        a.append(f"-crosshairs={int(o['crosshairs'])}")
    if o["net"]:
        a.append("-net")
    if not o["multiThreaded"]:
        a.append("-no-threads")
    elif not o["gpuThread"]:
        a.append("-no-gpu-thread")
    if int(o["ppcFrequency"]):
        a.append(f"-ppc-frequency={int(o['ppcFrequency'])}")
    if o["extraArgs"].strip():
        a += o["extraArgs"].split()
    return a


def launch(game_id, opts, extra=None, console=False):
    with lock:
        p = running["proc"]
        if p and p.poll() is None:
            return {"ok": False, "error": "Ya hay un juego en ejecución"}
        if not EXE.exists():
            return {"ok": False, "error": "No se encuentra Supermodel.exe"}
        if extra is None and not (roms_dir() / f"{game_id}.zip").exists():
            return {"ok": False, "error": f"Falta Roms/{game_id}.zip"}
        args = extra if extra is not None else build_args(game_id, opts)
        flags = (subprocess.CREATE_NEW_CONSOLE if console else subprocess.CREATE_NO_WINDOW) if os.name == "nt" else 0
        running["proc"] = subprocess.Popen(args, cwd=str(ROOT), creationflags=flags)
        running["game"] = game_id
        return {"ok": True, "cmd": " ".join(f'"{x}"' if " " in x else x for x in args)}


def status():
    p = running["proc"]
    alive = bool(p and p.poll() is None)
    return {"running": alive, "game": running["game"] if alive else None}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path, ctype):
        try:
            self._send(200, Path(path).read_bytes(), ctype)
        except Exception:
            self._send(404, {"error": "not found"})

    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        if path in ("/", "/index.html"):
            return self._file(HERE / "ui" / "index.html", "text/html; charset=utf-8")
        if path == "/icon.png":
            return self._file(HERE / "icon.png", "image/png")
        if path.startswith("/snap/"):
            cv = find_cover(Path(path[6:]).stem)
            if not cv:
                return self._send(404, {"error": "no cover"})
            ct = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}[cv.suffix]
            return self._file(cv, ct)
        if path == "/api/library":
            return self._send(200, library())
        if path == "/api/settings":
            cfg = load_json(SETTINGS_FILE, {})
            return self._send(200, {"defaults": DEFAULTS, "global": cfg.get("global", {}),
                                    "games": cfg.get("games", {}),
                                    "resolutions": resolutions(), "root": str(ROOT),
                                    "romsDir": str(roms_dir()), "appName": APP_NAME, "appVersion": APP_VERSION, "engine": engine_info()["version"], "romsCount": len(list(roms_dir().glob("*.zip"))) if roms_dir().is_dir() else -1})
        if path == "/api/inputs":
            return self._send(200, {"values": read_inputs(), "hasBackup": INI_BACKUP.exists()})
        if path == "/api/status":
            return self._send(200, status())
        if path == "/api/log":
            try:
                txt = LOG_FILE.read_text(encoding="utf-8", errors="replace")[-12000:]
            except Exception:
                txt = ""
            return self._send(200, {"log": txt})
        self._send(404, {"error": "not found"})

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            body = {}
        path = urlparse(self.path).path
        if path == "/api/launch":
            cfg = load_json(SETTINGS_FILE, {})
            opts = {**cfg.get("global", {}), **cfg.get("games", {}).get(body.get("game"), {})}
            return self._send(200, launch(body["game"], opts))
        if path == "/api/config-inputs":
            return self._send(200, launch("", {}, extra=[str(EXE), "-config-inputs"], console=True))
        if path == "/api/open-url":
            u = str(body.get("url", ""))
            if u in OPEN_URLS:
                webbrowser.open(u)
                return self._send(200, {"ok": True})
            return self._send(200, {"ok": False})
        if path == "/api/pick-folder":
            return self._send(200, {"path": pick_folder()})
        if path == "/api/roms-dir":
            d = Path(str(body.get("path", "")).strip().strip('"'))
            if not d.is_dir():
                return self._send(200, {"ok": False, "error": "Esa carpeta no existe"})
            cfg = load_json(SETTINGS_FILE, {})
            cfg["romsDir"] = str(d)
            save_settings(cfg)
            return self._send(200, {"ok": True, "count": len(list(d.glob("*.zip")))})
        if path == "/api/inputs":
            return self._send(200, write_inputs(body.get("values", {})))
        if path == "/api/inputs-restore":
            return self._send(200, restore_inputs())
        if path == "/api/cover":
            return self._send(200, set_cover(body.get("game", ""), body.get("source", "")))
        if path == "/api/cover-remove":
            return self._send(200, remove_cover(body.get("game", "")))
        if path == "/api/web-search":
            q = urllib.parse.quote_plus(body.get("query", "") + " arcade sega model 3 cover")
            webbrowser.open(f"https://www.google.com/search?tbm=isch&q={q}")
            return self._send(200, {"ok": True})
        if path == "/api/stop":
            p = running["proc"]
            if p and p.poll() is None:
                p.terminate()
            return self._send(200, status())
        if path == "/api/favorite":
            favs = read_favs()
            g = body.get("game")
            if body.get("fav") and g not in favs:
                favs.append(g)
            elif not body.get("fav") and g in favs:
                favs.remove(g)
            write_favs(favs)
            return self._send(200, {"ok": True})
        if path == "/api/settings":
            cfg = load_json(SETTINGS_FILE, {})
            if body.get("game"):
                cfg.setdefault("games", {})
                if body.get("reset"):
                    cfg["games"].pop(body["game"], None)
                else:
                    cfg["games"][body["game"]] = body["values"]
            else:
                cfg["global"] = body["values"]
            save_settings(cfg)
            return self._send(200, {"ok": True})
        self._send(404, {"error": "not found"})


def resolutions():
    f = ROOT / "Resolution.txt"
    try:
        r = [l.strip() for l in f.read_text(encoding="utf-8").splitlines() if re.match(r"^\d+x\d+$", l.strip())]
        if r:
            return r
    except Exception:
        pass
    return ["496x384", "640x480", "1280x960", "1920x1080"]


WINDOW = {"w": None}


def pick_folder():
    try:
        import webview
        w = WINDOW["w"]
        if w is None:
            return None
        kind = getattr(getattr(webview, "FileDialog", None), "FOLDER", None) or webview.FOLDER_DIALOG
        r = w.create_file_dialog(kind)
        return r[0] if r else None
    except Exception:
        return None


def set_icon():
    """Apply icon.ico to the native window + taskbar (Windows)."""
    if os.name != "nt" or not ICON.exists():
        return
    import ctypes, time
    u = ctypes.windll.user32
    for _ in range(40):
        hwnd = u.FindWindowW(None, APP_NAME)
        if hwnd:
            for size, kind in ((16, 0), (32, 1)):
                h = u.LoadImageW(None, str(ICON), 1, size, size, 0x10)
                u.SendMessageW(hwnd, 0x80, kind, h)
            return
        time.sleep(0.25)


def cli_play(arg, extra):
    """Headless mode for frontends (Playnite, etc.):  Model3 Paradise.exe --play <romset|path\\to\\rom.zip> [extra supermodel args]
    Uses the same per-game / global settings as the UI, blocks until the game exits and returns Supermodel's exit code."""
    bootstrap()
    game = Path(arg.strip().strip('"')).stem
    if not (roms_dir() / f"{game}.zip").exists():
        # ROM not in the configured folder: honour an explicit path given by the frontend
        explicit = Path(arg.strip().strip('"'))
        if not explicit.is_file():
            try:
                (PROJ / "last_error.txt").write_text(f"ROM not found: {arg}\n", encoding="utf-8")
            except Exception:
                pass
            return 2
        rom_path = explicit
    else:
        rom_path = roms_dir() / f"{game}.zip"
    cfg = load_json(SETTINGS_FILE, {})
    opts = {**cfg.get("global", {}), **cfg.get("games", {}).get(game, {})}
    args = build_args(game, opts)
    args[1] = str(rom_path)
    args += extra
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    return subprocess.call(args, cwd=str(ROOT), creationflags=flags)


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--play":
        sys.exit(cli_play(sys.argv[2], sys.argv[3:]))
    bootstrap()
    try:  # own taskbar identity so our icon shows instead of python's
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Model3Paradise.App")
    except Exception:
        pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    url = f"http://127.0.0.1:{srv.server_port}/"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        import webview
        WINDOW["w"] = webview.create_window(APP_NAME, url, width=1360, height=860,
                              min_size=(980, 640), background_color="#0b0d14")
        webview.start(set_icon, debug=False)
    except Exception:
        webbrowser.open(url)
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            pass
    p = running["proc"]
    if p and p.poll() is None:
        p.terminate()


if __name__ == "__main__":
    main()
