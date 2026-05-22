"""MYSTRAN finite element analysis solver.

This package provides a pre-built MYSTRAN executable for structural analysis.
"""

from __future__ import annotations

from mystran._data import get_mystran_binary

__all__ = ["get_mystran_binary"]
