# Notice and credits

## Supermodel — the emulator

**Model3 Paradise is only a graphical front end.** All emulation is done by
**[Supermodel](https://github.com/trzy/Supermodel)**, the Sega Model 3 arcade emulator by
**The Supermodel Team** — *Copyright © 2003-2026 The Supermodel Team*, released under the
**GNU General Public License v3**.

Every game that runs through this project runs on their work. Please support the original project:

- Source code & releases: <https://github.com/trzy/Supermodel>
- Their Discord (linked from their README) is the place to get emulation support.

Model3 Paradise is an **independent project, not affiliated with or endorsed by the Supermodel Team**.
Bugs in this front end should be reported *here*, not to them.

### Redistribution of the Supermodel binary

Release builds of `Model3 Paradise.exe` contain an **unmodified** copy of the official Supermodel
Windows binary and its `Games.xml` / `Music.xml` / `Assets`, taken from the official release
named in the release notes of each Model3 Paradise version (Model3 Paradise 0.9.13 bundles
`v0.4-20261201-git-792e338`). The complete corresponding source code of that Supermodel version is available at
<https://github.com/trzy/Supermodel> (tag of the same name). The Supermodel license text is shipped with the app
(`Supermodel Data/LICENSE.txt`) and in this repository (`LICENSE`).

## Model3 Paradise

Copyright © 2026 **Fvo46**. Licensed under the **GNU General Public License v3** (see [`LICENSE`](LICENSE)).

**AI disclosure:** this project was written with the assistance of **Claude**, an AI assistant by Anthropic, under the
direction and testing of Fvo46. Claude is not a copyright holder; the emulator (Supermodel) is not Claude's work.

## Third-party components bundled in the executable

| Component | License | Use |
|---|---|---|
| [Supermodel](https://github.com/trzy/Supermodel) | GPL v3 | The emulator (unmodified binary) |
| [pywebview](https://github.com/r0x0r/pywebview) | BSD-3-Clause | Native window around the web UI |
| [pythonnet](https://github.com/pythonnet/pythonnet) / [clr_loader](https://github.com/pythonnet/clr-loader) | MIT | .NET bridge used by pywebview on Windows |
| [PyInstaller](https://pyinstaller.org) | GPL v2+ with bootloader exception | Packaging into a single `.exe` |
| Microsoft Edge WebView2 Runtime | Microsoft license (already part of Windows 10/11) | Renders the UI — not bundled |

## What this project does **not** include

- **No ROMs and no BIOS files.** You must supply game ROM sets that you are legally entitled to use.
- No game artwork. Cover images are chosen by you and stay on your machine.
- "Sega", "Model 3" and game titles are trademarks of their respective owners and are used here only to
  describe compatibility.
