# Building the Windows portable app

1. Install Python 3.11 if it is not already available.
2. Create an isolated build environment and install its dependencies:

   ```powershell
   py -3.11 -m venv .venv-build
   .\.venv-build\Scripts\python.exe -m pip install -r requirements-build.txt
   ```

3. Run `powershell -NoProfile -ExecutionPolicy Bypass -File .\build_windows.ps1`
   from PowerShell. The script verifies that the build uses Tcl/Tk 8.6.
   The policy bypass applies only to that build process.
4. Distribute the complete `dist\MOBA Draft Recommendation` folder. Start
   `MOBA Draft Recommendation.exe` inside it.

The package includes the current `data\aov-v0.db` as its initial database. On
first launch, the app copies it to
`%LOCALAPPDATA%\MOBA Draft Recommendation\aov-v0.db`; subsequent launches and
app updates keep that user database unchanged. Back up that file before
replacing or removing it.

This creates a portable application folder, not an installer or an updater.
