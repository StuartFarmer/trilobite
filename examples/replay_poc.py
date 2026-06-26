"""Compatibility wrapper for the renamed basic replay example."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from examples.basic_replay import main


if __name__ == "__main__":
    main()
