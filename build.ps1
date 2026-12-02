<#
  Builds "Model3 Paradise.exe": a single-file, portable app (output: dist\Model3 Paradise.exe).

  Usage (PowerShell, from the repo root):
    powershell -ExecutionPolicy Bypass -File build.ps1                    # downloads the latest official Supermodel Windows release
    powershell -ExecutionPolicy Bypass -File build.ps1 -Tag v0.4-20261201-git-792e338   # pin a specific Supermodel release
    powershell -ExecutionPolicy Bypass -File build.ps1 -EngineZip C:\path\supermodel-...-windows.zip   # use a zip you already have

  Requires: Python 3.10+  and  pip install pyinstaller pywebview
  The Supermodel engine is NOT stored in this repository; it is fetched from the official releases at
  https://github.com/trzy/Supermodel/releases and bundled into the exe (Supermodel is GPLv3, see NOTICE.md).
#>
param(
    [string]$EngineZip = "",
    [string]$Tag = ""
)
$ErrorActionPreference = "Stop"
$here    = Split-Path -Parent $MyInvocation.MyCommand.Path
$build   = Join-Path $here "build"
$runtime = Join-Path $here "runtime"
$dist    = Join-Path $here "dist"
New-Item -ItemType Directory -Force $build | Out-Null

# 1) Get the official Supermodel Windows release
if (-not $EngineZip) {
    $api = if ($Tag) { "https://api.github.com/repos/trzy/Supermodel/releases/tags/$Tag" }
           else      { "https://api.github.com/repos/trzy/Supermodel/releases/latest" }
    $rel   = Invoke-RestMethod $api -Headers @{ "User-Agent" = "model3-paradise-build" }
    $asset = $rel.assets | Where-Object { $_.name -like "*windows.zip" } | Select-Object -First 1
    if (-not $asset) { throw "No Windows asset found in Supermodel release $($rel.tag_name)" }
    $EngineZip = Join-Path $build $asset.name
    if (-not (Test-Path $EngineZip)) {
        Write-Host "Downloading $($asset.name) from github.com/trzy/Supermodel ($($rel.tag_name)) ..."
        Invoke-WebRequest $asset.browser_download_url -OutFile $EngineZip
    }
}
$ex = Join-Path $build "engine"
Remove-Item $ex -Recurse -Force -ErrorAction SilentlyContinue
Expand-Archive $EngineZip -DestinationPath $ex
$eroot = (Get-ChildItem $ex -Directory | Select-Object -First 1).FullName      # the zip has one top-level folder
if (-not $eroot -or -not (Test-Path "$eroot\supermodel.exe")) { $eroot = $ex }
if (-not (Test-Path "$eroot\supermodel.exe")) { throw "supermodel.exe not found inside $EngineZip" }

# 2) Assemble runtime\ (what gets unpacked next to the exe on first run)
Remove-Item $runtime -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force "$runtime\Config", "$runtime\Assets" | Out-Null
Copy-Item "$eroot\supermodel.exe" "$runtime\Supermodel.exe"
foreach ($f in "LICENSE.txt", "wnaspi32.dll") { if (Test-Path "$eroot\$f") { Copy-Item "$eroot\$f" $runtime } }
Copy-Item "$eroot\Config\Games.xml", "$eroot\Config\Music.xml" "$runtime\Config"
Copy-Item "$eroot\Assets\*" "$runtime\Assets"
Copy-Item "$here\resources\Supermodel.ini" "$runtime\Config\Supermodel.ini"    # default gamepad-friendly mapping

# 3) Single-file exe
python -m PyInstaller --noconfirm --clean --onefile --noconsole `
    --name "Model3 Paradise" --icon "$here\src\icon.ico" `
    --add-data "$here\src\ui;ui" --add-data "$here\src\icon.png;." --add-data "$here\src\icon.ico;." `
    --add-data "$runtime;runtime" `
    --collect-all webview --collect-all pythonnet --collect-all clr_loader `
    --distpath $dist --workpath "$build\pyi" --specpath "$build\pyi" `
    "$here\src\app.py"
Write-Host "Done -> $dist\Model3 Paradise.exe"
