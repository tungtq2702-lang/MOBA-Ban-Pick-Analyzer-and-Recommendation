from pathlib import Path
import sys


ROOT = Path(SPECPATH)
PYTHON_BASE = Path(sys.base_prefix)
CODE = ROOT / "code"
FRONTEND = CODE / "Frontend"
BACKEND = CODE / "Backend"
DATABASE_ADMIN = CODE / "Create & Develop Database"

runtime_library_directories = (
    PYTHON_BASE / "DLLs",
    PYTHON_BASE / "Library" / "bin",
    PYTHON_BASE / "bin",
)
tcl_tk_binaries = []
for library_name in ("tcl86t.dll", "tk86t.dll", "sqlite3.dll"):
    library_path = next(
        (
            directory / library_name
            for directory in runtime_library_directories
            if (directory / library_name).is_file()
        ),
        None,
    )
    if library_path is None:
        raise FileNotFoundError(
            f"Could not find {library_name} in the Python build runtime."
        )
    tcl_tk_binaries.append((str(library_path), "."))

asset_datas = [
    (
        str(path),
        str(Path("assets") / path.relative_to(ROOT / "assets").parent),
    )
    for path in (ROOT / "assets").rglob("*")
    if path.is_file()
]

a = Analysis(
    [str(FRONTEND / "UI.py")],
    pathex=[
        str(FRONTEND),
        str(BACKEND),
        str(DATABASE_ADMIN),
    ],
    binaries=tcl_tk_binaries,
    datas=asset_datas + [
        (str(ROOT / "data" / "aov-v0.db"), "data"),
    ],
    hiddenimports=[
        "aov_ui",
        "app_paths",
        "analysis",
        "matches_input",
        "recommendation",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MOBA Draft Recommendation",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="MOBA Draft Recommendation",
)
