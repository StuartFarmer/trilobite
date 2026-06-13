"""Python reference behavior for Cython typed replay loops."""

from __future__ import annotations

from array import array
from dataclasses import dataclass

from trilobite_sim.cython_events import (
    CythonEventBatch,
    KIND_BOOK,
    SIDE_ASK,
    SIDE_BID,
)


ACTION_QUOTE_BID = 1


@dataclass(frozen=True, slots=True)
class CythonActionBatch:
    """Compact primitive action rows emitted by typed replay experiments."""

    ts_ns: array
    kind: array
    side: array
    price: array
    qty: array

    def __len__(self) -> int:
        return len(self.ts_ns)

    def rows(self) -> tuple[tuple[int, int, int, int, int], ...]:
        return tuple(zip(self.ts_ns, self.kind, self.side, self.price, self.qty))


def run_quoteable_spread_reference(
    batch: CythonEventBatch,
    *,
    max_spread: int,
    order_qty: int,
) -> CythonActionBatch:
    """Emit one bid quote action whenever top-of-book spread is quoteable."""

    if max_spread < 0:
        raise ValueError("max_spread must be non-negative")
    if order_qty <= 0:
        raise ValueError("order_qty must be positive")

    best_bid = 0
    best_ask = 0
    actions = CythonActionBatch(
        ts_ns=array("q"),
        kind=array("q"),
        side=array("q"),
        price=array("q"),
        qty=array("q"),
    )

    for index in range(len(batch)):
        if batch.kind[index] != KIND_BOOK:
            continue

        side = batch.side[index]
        price = batch.price[index]
        qty = batch.qty[index]

        if side == SIDE_BID:
            best_bid = price if qty > 0 and price > best_bid else best_bid
            if qty == 0 and price == best_bid:
                best_bid = 0
        elif side == SIDE_ASK:
            best_ask = price if qty > 0 and (best_ask == 0 or price < best_ask) else best_ask
            if qty == 0 and price == best_ask:
                best_ask = 0
        else:
            raise ValueError(f"unsupported encoded side: {side!r}")

        if best_bid > 0 and best_ask > best_bid and best_ask - best_bid <= max_spread:
            actions.ts_ns.append(batch.ts_ns[index])
            actions.kind.append(ACTION_QUOTE_BID)
            actions.side.append(SIDE_BID)
            actions.price.append(best_bid)
            actions.qty.append(order_qty)

    return actions
