"""Bundled MYSTRAN data files.

Provides the path to the bundled mystran executable when installed from a wheel.
"""

from __future__ import annotations

import platform
from pathlib import Path

_DATA_DIR = Path(__file__).parent


def get_mystran_binary() -> Path | None:
    """Return the path to the bundled mystran executable, or None if not found.

    When installed from a wheel, the executable is bundled inside this package.
    Returns None if this is a source install without a pre-built binary.
    """
    name = "mystran.exe" if platform.system() == "Windows" else "mystran"
    exe = _DATA_DIR / "bin" / name
    return exe if exe.exists() else None
