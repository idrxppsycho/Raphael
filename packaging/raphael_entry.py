#!/usr/bin/env python3
import sys
from pathlib import Path


def _root():
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base)
    return Path(__file__).resolve().parent.parent


root = str(_root())
if root not in sys.path:
    sys.path.insert(0, root)

from raphael.__main__ import main


if __name__ == "__main__":
    main()
