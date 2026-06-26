"""Compatibility wrapper for the renamed strategy loop example."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from examples.strategy_loop import JoinBestBid, run_example
from trilobite import Side

__all__ = ["JoinBestBid", "run_example"]


if __name__ == "__main__":
    result, engine = run_example()
    print(f"actions={len(result.actions)}")
    print(f"responses={len(result.responses)}")
    print(f"bid_snapshot={engine.snapshot(Side.BID, 100)}")
