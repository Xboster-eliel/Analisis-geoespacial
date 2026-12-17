"""Point patterns and marked point process analysis package (ATRACKCS Part 1)."""

from __future__ import annotations

import os
from pathlib import Path
import sys

if sys.platform == "win32":
    _env_root = Path(sys.prefix)
    _dll_dirs = [
        _env_root / "Library" / "bin",
        _env_root / "Library" / "mingw-w64" / "bin",
        _env_root / "Scripts",
    ]
    _added: list[str] = []
    for _d in _dll_dirs:
        if _d.is_dir():
            _s = str(_d)
            if hasattr(os, "add_dll_directory"):
                try:
                    os.add_dll_directory(_s)
                except OSError:
                    pass
            _added.append(_s)
    if _added:
        _cur = os.environ.get("PATH", "")
        os.environ["PATH"] = os.pathsep.join(_added) + (os.pathsep + _cur if _cur else "")
    _gdal = _env_root / "Library" / "share" / "gdal"
    if _gdal.is_dir():
        os.environ.setdefault("GDAL_DATA", str(_gdal))

from point_patterns.config import AnalysisConfig, find_project_root, load_config

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "AnalysisConfig",
    "find_project_root",
    "load_config",
]
