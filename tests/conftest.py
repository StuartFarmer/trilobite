from __future__ import annotations

from importlib import import_module
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
CYTHON_ROOT = ROOT / "cython"


def pytest_sessionstart(session):
    try:
        import_module("trilobite_sim_cython.queue_backend")
    except ImportError:
        subprocess.run(
            [sys.executable, "setup.py", "build_ext", "--inplace"],
            cwd=CYTHON_ROOT,
            check=True,
        )
