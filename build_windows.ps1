$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$buildPython = Join-Path $PSScriptRoot ".venv-build\Scripts\python.exe"
if (-not (Test-Path $buildPython)) {
    throw "Build environment not found. Create it with: py -3.11 -m venv .venv-build"
}

$tclVersion = & $buildPython -c "import tkinter; print(tkinter.Tcl().eval('info patchlevel'))"
if ($LASTEXITCODE -ne 0) {
    throw "Could not read the build environment's Tcl version."
}
if (-not $tclVersion.StartsWith("8.6")) {
    throw "Build with Tcl/Tk 8.6; found Tcl $tclVersion."
}

& $buildPython -c "import sqlite3"
if ($LASTEXITCODE -ne 0) {
    throw "SQLite cannot be imported in the build environment."
}

& $buildPython -m PyInstaller --noconfirm --clean package_windows.spec
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed with exit code $LASTEXITCODE."
}
