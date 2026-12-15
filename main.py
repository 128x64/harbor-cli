#!/usr/bin/env python3
"""Harbor CLI main script.

Run from source:  python main.py   |   python main.py --help
Packaged (harbor.exe):  the program looks for model.gguf (or a models folder) NEXT TO the .exe, wherever you put it.
"""
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    HERE = Path(sys.executable).resolve().parent
else:
    HERE = Path(__file__).resolve().parent
    sys.path.insert(0, str(HERE))

from harbor.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(main_dir=HERE))
