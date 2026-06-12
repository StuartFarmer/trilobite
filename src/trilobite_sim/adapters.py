"""Adapters from example venue files into canonical market events."""

from __future__ import annotations

import csv
import json
from decimal import Decimal
from pathlib import Path
from typing import Iterable

from trilobite_sim.events import (
    BookAction,
    BookLevelEvent,
    MarketEvent,
    Side,
    TradeEvent,
)


DEFAULT_PRICE_SCALE = 10
DEFAULT_QTY_SCALE = 1_000_000


def parse_order_book_line(
    line: str,
    *,
    price_scale: int = DEFAULT_PRICE_SCALE,
    qty_scale: int = DEFAULT_QTY_SCALE,
    use_cts: bool = True,
) -> list[BookLevelEvent]:
    """Parse one example JSONL order-book row into book-level events."""

    raw = json.loads(line)
    ts_key = "cts" if use_cts and raw.get("cts") is not None else "ts"
    ts_ns = int(raw[ts_key]) * 1_000_000
    seq = raw.get("data", {}).get("seq")
    events: list[BookLevelEvent] = []
    data = raw["data"]
    for side, raw_levels in ((Side.BID, data.get("b", [])), (Side.ASK, data.get("a", []))):
        for raw_price, raw_qty in raw_levels:
            price = decimal_to_int(raw_price, price_scale)
            qty = decimal_to_int(raw_qty, qty_scale)
            action = BookAction.DELETE if qty == 0 else BookAction.SET
            events.append(
                BookLevelEvent(
                    ts_ns=ts_ns,
                    side=side,
                    price=price,
                    qty=qty,
                    action=action,
                    seq=seq,
                )
            )
    return events


def iter_order_book_file(
    path: str | Path,
    *,
    price_scale: int = DEFAULT_PRICE_SCALE,
    qty_scale: int = DEFAULT_QTY_SCALE,
    use_cts: bool = True,
) -> Iterable[BookLevelEvent]:
    with Path(path).open() as handle:
        for line in handle:
            if not line.strip():
                continue
            yield from parse_order_book_line(
                line,
                price_scale=price_scale,
                qty_scale=qty_scale,
                use_cts=use_cts,
            )


def parse_trade_row(
    row: dict[str, str],
    *,
    price_scale: int = DEFAULT_PRICE_SCALE,
    qty_scale: int = DEFAULT_QTY_SCALE,
) -> TradeEvent:
    """Parse one example CSV trade row into a canonical trade event."""

    return TradeEvent(
        ts_ns=seconds_to_ns(row["timestamp"]),
        taker_side=parse_trade_side(row["side"]),
        price=decimal_to_int(row["price"], price_scale),
        qty=decimal_to_int(row["size"], qty_scale),
        trade_id=row.get("trdMatchID") or None,
    )


def iter_trade_file(
    path: str | Path,
    *,
    price_scale: int = DEFAULT_PRICE_SCALE,
    qty_scale: int = DEFAULT_QTY_SCALE,
) -> Iterable[TradeEvent]:
    with Path(path).open(newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            yield parse_trade_row(
                row,
                price_scale=price_scale,
                qty_scale=qty_scale,
            )


def parse_trade_side(value: str) -> Side:
    if value == "Buy":
        return Side.BID
    if value == "Sell":
        return Side.ASK
    raise ValueError(f"unsupported trade side: {value!r}")


def decimal_to_int(value: str, scale: int) -> int:
    if scale <= 0:
        raise ValueError("scale must be positive")
    scaled = Decimal(value) * scale
    if scaled != scaled.to_integral_value():
        raise ValueError(f"{value!r} is not integral at scale {scale}")
    return int(scaled)


def seconds_to_ns(value: str) -> int:
    ns = Decimal(value) * Decimal("1000000000")
    if ns != ns.to_integral_value():
        raise ValueError(f"{value!r} cannot be represented as integer ns")
    return int(ns)


def event_ts(event: MarketEvent) -> int:
    return event.ts_ns
