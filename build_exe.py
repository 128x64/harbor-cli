"""Build the standalone program harbor.exe (Windows, also works on macOS/Linux for a native binary).

    python build_exe.py          (or double-click build_exe.bat)

Needs PyInstaller (installed automatically by build_exe.bat). Output: dist/harbor.exe - a single file you can copy anywhere.
Put a model file next to it (model.gguf, or a models folder with model.gguf inside). Harbor CLI looks there first.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> int:
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("PyInstaller is missing. Install it with:  python -m pip install pyinstaller")
        return 2
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--console", "--name", "harbor",
           "--collect-submodules", "harbor", "--paths", str(ROOT), str(ROOT / "main.py")]
    rc = subprocess.call(cmd, cwd=str(ROOT))
    if rc == 0:
        exe = ROOT / "dist" / ("harbor.exe" if sys.platform == "win32" else "harbor")
        (ROOT / "dist" / "READ-ME-FIRST.txt").write_text(
            "Harbor CLI - standalone program\n\n"
            "1. Copy harbor.exe to any folder.\n"
            "2. Put your model next to it: model.gguf (or a models folder containing model.gguf).\n"
            "   For GGUF models also place llama-server.exe next to it (llama.cpp releases).\n"
            "3. Double-click harbor.exe (or run it in a terminal from your project folder).\n"
            "4. The guided setup runs on the first start. Run  harbor.exe --onboard  to change settings.\n\n"
            "Hosted models: set NVIDIA_API_KEY, or choose a provider in the guided setup.\n", encoding="utf-8")
        print("Built:", exe)
    return rc


if __name__ == "__main__":
    sys.exit(main())
