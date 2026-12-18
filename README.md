# 🌴 Model3 Paradise

**A modern, portable Supermodel UI — a GUI, launcher and front end for [Supermodel](https://github.com/trzy/Supermodel), the Sega Model 3 arcade emulator.**

Game library with covers · per-game settings · graphical controller/keyboard mapping · one-file portable `.exe` · works with Playnite.

> Created by **[Fvo46](https://github.com/Fvo46)**, with the assistance of **[Claude](https://claude.ai)** (an AI assistant by Anthropic) — see [Authorship & AI disclosure](#authorship--ai-disclosure).
>
> **Credit where it's due:** all the emulation is the work of **[The Supermodel Team](https://github.com/trzy/Supermodel)**
> (© 2003-2026, GPLv3). Model3 Paradise is just a front end that runs their emulator — it is an independent
> project and is **not affiliated with or endorsed by them**. Please star and support the original project.
> See [NOTICE.md](NOTICE.md).

<p align="center">
  <img src="docs/screenshots/library-grid.png" width="49%" alt="Library, grid view with 2:3 covers">
  <img src="docs/screenshots/library-list.png" width="49%" alt="Library, list view">
</p>

## Why?

Supermodel is a command-line emulator (and, at the time of writing, its official releases ship no UI). If you were looking for a **Supermodel UI**, a **Model 3 UI / GUI** or a **Sega Model 3 launcher** for Windows, this is it. Setting up resolution,
audio, the net board and — above all — the controller mapping means editing `Supermodel.ini` and remembering dozens of switches.
Model3 Paradise puts all of that behind a clean interface, so you can just pick a game and play.

## Features

- 🎮 **Library** — grid or list view, search, favorites, covers designed for **2:3 portrait art (e.g. 600×900)**; any other aspect ratio is letterboxed nicely.
- ⚙️ **Global and per-game settings** — resolution, fullscreen/borderless, VSync, supersampling, 2D upscaling, CRT colors, wide-screen, sound/music volume, audio channels, force feedback, threading, extra arguments…
- 🕹️ **Graphical input mapping** — click *Add* and press a key, a gamepad button, move an axis or use the mouse. Edits `Config/Supermodel.ini` in place and keeps an automatic backup of the original. Defaults ship pre-mapped for an Xbox-style pad (verified with a GameSir X20 in XInput mode).
- 🖼️ **Cover finder** — opens a web image search for the game; paste the image URL (or a file path) and it is saved as that game's cover.
- 🌐 **Net-board toggle** — needed by linked games such as *Daytona USA 2* (enabled by default; the simulated net board is used).
- 🚀 **Headless mode for frontends** — `"Model3 Paradise.exe" --play "<rom.zip>"` launches the game with your saved settings and waits until it exits (see [Playnite](#use-it-from-playnite-and-other-frontends)).
- 📦 **Truly portable** — one `.exe`. On first run it unpacks the Supermodel engine and creates a `Supermodel Data` folder beside it (settings, saves, NVRAM, covers). Drop the exe into an existing Supermodel folder and it will use that one instead.

<details>
<summary>More screenshots</summary>

<p align="center">
  <img src="docs/screenshots/controls.png" width="49%" alt="Controls editor">
  <img src="docs/screenshots/game-settings.png" width="49%" alt="Game panel with cover finder and per-game settings">
  <img src="docs/screenshots/settings.png" width="49%" alt="Global settings">
</p>
</details>

## Quick start

1. Download `Model3 Paradise.exe` from the [Releases](../../releases) page.
2. Run it. A `Supermodel Data` folder is created next to the exe.
3. Open **Ajustes globales → Carpeta de ROMs** and point it at the folder containing your ROM sets (`.zip`), or drop them into `Supermodel Data/Roms`.
4. Pick a game and press play.

**Requirements:** Windows 10/11 (x64) with the Microsoft Edge **WebView2 Runtime** (already included in practically every current Windows install). A GPU/driver with modern OpenGL support (a Supermodel requirement — see its README).

> **ROMs are not included** and will never be. You need Model 3 ROM sets that you are legally entitled to use, with the filenames Supermodel expects (e.g. `daytona2.zip`, `vf3.zip`).

## Use it from Playnite and other frontends

Configure the emulator **once**; every game then launches directly, without showing the UI.

In Playnite: *Configure emulators → Add → Add custom*, then add a profile:

| Field | Value |
|---|---|
| Executable | `Model3 Paradise.exe` |
| Arguments | `--play "{ImagePath}"` |
| Working directory | `{EmulatorDir}` |
| Supported file types | `zip` |
| Tracking mode | Default |

Then import your games with *Add game → Scan emulated directory* (platform *Sega Model 3*, folder `Supermodel Data/Roms`).
The same recipe works with any frontend that can run a command line. Extra Supermodel arguments can be appended
(`--play "game.zip" -window`). Exit code is Supermodel's, or `2` if the ROM isn't found.

## The `Supermodel Data` folder

```
Supermodel Data/
├─ Supermodel.exe        the emulator (unpacked from the app; refreshed automatically when the app ships a newer one)
├─ Config/               Games.xml, Music.xml, Supermodel.ini (+ Supermodel.ini.original-backup)
├─ Roms/  Saves/  NVRAM/ your data
├─ Snaps/                optional images, used as covers
└─ Launcher/             this app's settings + custom covers
```

Back up or move this folder and you move everything.

## Build from source

Requires Python 3.10+.

```powershell
pip install pyinstaller pywebview
powershell -ExecutionPolicy Bypass -File build.ps1
```

`build.ps1` downloads the latest official Supermodel Windows release from
[trzy/Supermodel](https://github.com/trzy/Supermodel/releases) (the engine is **not** stored in this repo), bundles it, and writes
`dist/Model3 Paradise.exe`. Options: `-Tag v0.4-…` to pin a Supermodel release, `-EngineZip <path>` to use a zip you already have.

Run from source (after one `build.ps1`, which creates `runtime/`):

```powershell
python src/app.py                 # data in ./Supermodel Data
$env:M3P_ROOT="D:\Emulators\Supermodel"; python src/app.py     # use an existing Supermodel folder
python tools/screenshots.py       # regenerate docs/screenshots
```

The app is a tiny Python backend (standard library HTTP server) + a single-page UI (`src/ui/index.html`, no build step, no dependencies)
shown in a native WebView2 window through [pywebview](https://github.com/r0x0r/pywebview).

## Notes & limitations

- The interface is currently in **Spanish**. Translations are welcome — all UI text is in `src/ui/index.html`.
- Gamepad capture is calibrated for **Xbox/XInput-style pads**. Other pads may report different button numbers; you can still edit the bindings by hand.
- Developed and tested on Windows 11 with an NVIDIA GPU. Release 0.9.13 bundles Supermodel `0.4-20261201-git-792e338`. A ROM set must match the checksums in the Supermodel version you bundle — when Supermodel updates a definition, a dump that used to load may need the updated file.

## Authorship & AI disclosure

Model3 Paradise was designed and directed by **Fvo46** and **written with the assistance of Claude**, an AI assistant made by
Anthropic. Claude wrote and iterated on the code, the UI, the build script and the documentation; Fvo46 set the goals, made the
design decisions, supplied the hardware (an Xbox-style gamepad, a Windows 11 PC) and tested the result in real use.
As with any software, review it before trusting it, and please report anything odd. The emulator itself is the work of
the Supermodel Team (see [NOTICE.md](NOTICE.md)) and has nothing to do with Claude.

## Contributing

Issues and pull requests are welcome. Bugs in the *emulation* belong upstream at [trzy/Supermodel](https://github.com/trzy/Supermodel).

## License

Copyright © 2026 Fvo46. Model3 Paradise is free software under the **GNU General Public License v3.0** — see [LICENSE](LICENSE).
It bundles an unmodified copy of Supermodel (also GPLv3); full credits and third-party licenses are in [NOTICE.md](NOTICE.md).

---

## 🇪🇸 Resumen en español

**Model3 Paradise** es una interfaz gráfica (UI / GUI) moderna y portátil para **Supermodel**, el emulador de Sega Model 3.
Biblioteca con portadas (pensada para arte 2:3, p. ej. 600×900), vista cuadrícula/lista, ajustes globales y por juego,
**editor gráfico de controles** (teclado, mando y ratón), buscador de portadas, y un modo directo
`"Model3 Paradise.exe" --play "<rom.zip>"` para **Playnite** y otros frontends (un solo perfil de emulador para todos los juegos).
Es un único `.exe`: la primera vez crea una carpeta `Supermodel Data` junto a él. **No incluye ROMs.**

**Autoría:** creado por **Fvo46** con la ayuda de **Claude** (IA de Anthropic), que escribió el código y la documentación bajo su dirección y pruebas.

**Créditos:** todo el mérito de la emulación es del **Supermodel Team** (GPLv3, <https://github.com/trzy/Supermodel>).
Este proyecto es independiente y no está afiliado a ellos. Licencia: **GPLv3**.
