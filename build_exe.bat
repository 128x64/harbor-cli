@echo off
rem Builds dist\harbor.exe. Run install.bat first (it creates .venv).
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run install.bat first.
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install --upgrade pyinstaller || exit /b 1
".venv\Scripts\python.exe" build_exe.py
if errorlevel 1 (echo Build failed.& exit /b 1)
echo.
echo Done: dist\harbor.exe  (copy it anywhere; put model.gguf next to it)
exit /b 0
