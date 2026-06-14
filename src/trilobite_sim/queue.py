"""Synthetic price-level queues for L2 market replay simulation."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import Deque

from trilobite_sim.events import FillEvent, Side


class Owner(Enum):
    """Who owns a synthetic queue chunk."""

    MARKET = "market"
    US = "us"


@dataclass(slots=True)
class QueueChunk:
    """One FIFO chunk at a price level."""

    owner: Owner
    qty: int
    order_id: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.qty, int):
            raise TypeError("qty must be an int")
        if self.qty <= 0:
            raise ValueError("qty must be positive")
        if self.owner is Owner.US:
            if self.order_id is None:
                raise ValueError("us chunks require order_id")
            if not isinstance(self.order_id, int):
                raise TypeError("order_id must be an int")
            if self.order_id <= 0:
                raise ValueError("order_id must be positive")
        elif self.order_id is not None:
            raise ValueError("market chunks cannot have order_id")


class PriceLevelQueue:
    """FIFO queue at one price level.

    Market chunks represent inferred rest-of-market liquidity from aggregate L2
    data. Us chunks represent strategy orders inserted into that modeled queue.
    """

    def __init__(
        self,
        *,
        side: Side,
        price: int,
        market_qty: int = 0,
    ) -> None:
        if price <= 0:
            raise ValueError("price must be positive")
        if market_qty < 0:
            raise ValueError("market_qty must be non-negative")
        self.side = side
        self.price = price
        self.chunks: Deque[QueueChunk] = deque()
        self._market_qty = market_qty
        self._our_qty = 0
        if market_qty:
            self.chunks.append(QueueChunk(Owner.MARKET, market_qty))

    def snapshot(self) -> tuple[tuple[str, int, int | None], ...]:
        """Return a compact, test-friendly view of the queue."""

        return tuple((c.owner.value, c.qty, c.order_id) for c in self.chunks)

    def visible_market_qty(self) -> int:
        """Return modeled visible market quantity, excluding our orders."""

        return self._market_qty

    def our_qty(self) -> int:
        """Return remaining quantity of our orders at this level."""

        return self._our_qty

    def append_market(self, qty: int) -> None:
        """Append newly observed same-price market liquidity behind the queue."""

        if qty <= 0:
            raise ValueError("qty must be positive")
        if self._our_qty == 0 and self.chunks and self.chunks[-1].owner is Owner.MARKET:
            self.chunks[-1].qty += qty
        else:
            self.chunks.append(QueueChunk(Owner.MARKET, qty))
        self._market_qty += qty

    def insert_our_order(
        self,
        *,
        order_id: int,
        qty: int,
        ahead_fraction: float,
    ) -> None:
        """Insert our order into the queue.

        If no prior us chunk exists, the current market quantity is split by
        `ahead_fraction`. If we already have a chunk at this level, the new order
        joins the back of the current queue, preserving time priority.
        """

        if not 0.0 <= ahead_fraction <= 1.0:
            raise ValueError("ahead_fraction must be between 0 and 1")
        us_chunk = QueueChunk(Owner.US, qty, order_id)
        if self._has_us_chunk():
            self.chunks.append(us_chunk)
            self._our_qty += qty
            return

        ahead_qty = int(self._market_qty * ahead_fraction)
        self._insert_us_after_market_qty(us_chunk, ahead_qty)
        self._our_qty += qty

    def reduce_market(
        self,
        qty: int,
        optimistic_cancel_probability: float,
    ) -> int:
        """Remove modeled market liquidity according to a tunable cancel model.

        `optimistic_cancel_probability` is the fraction of a public L2 reduction
        assumed to happen ahead of us. A value of 0.0 removes from behind us
        first; 1.0 removes from ahead first; intermediate values split the
        reduction deterministically between front and back removal.

        Returns the quantity that could not be removed because no market
        liquidity remained. Public L2 reductions never delete our own chunks.
        """

        if qty < 0:
            raise ValueError("qty must be non-negative")
        if not 0.0 <= optimistic_cancel_probability <= 1.0:
            raise ValueError(
                "optimistic_cancel_probability must be between 0 and 1"
            )
        if qty == 0:
            return 0
        front_qty = int(qty * optimistic_cancel_probability)
        back_qty = qty - front_qty
        unfilled_front = self._remove_market(front_qty, from_front=True)
        unfilled_back = self._remove_market(back_qty, from_front=False)
        remaining = unfilled_front + unfilled_back
        if remaining:
            remaining = self._remove_market(remaining, from_front=True)
        return remaining

    def consume_trade(self, *, qty: int, ts_ns: int) -> list[FillEvent]:
        """Consume trade quantity front-first and emit fills for our chunks."""

        if qty < 0:
            raise ValueError("qty must be non-negative")
        fills: list[FillEvent] = []
        remaining = qty
        while remaining and self.chunks:
            chunk = self.chunks[0]
            take = min(chunk.qty, remaining)
            if chunk.owner is Owner.US:
                fills.append(
                    FillEvent(
                        ts_ns=ts_ns,
                        order_id=chunk.order_id or 0,
                        side=self.side,
                        price=self.price,
                        qty=take,
                        maker=True,
                    )
                )
                self._our_qty -= take
            else:
                self._market_qty -= take
            chunk.qty -= take
            remaining -= take
            if chunk.qty == 0:
                self.chunks.popleft()
        return fills

    def has_our_order(self, order_id: int) -> bool:
        """Return whether a live chunk exists for one of our orders."""

        return self.our_order_qty(order_id) is not None

    def our_order_qty(self, order_id: int) -> int | None:
        """Return remaining quantity for one of our chunks, if present."""

        for chunk in self.chunks:
            if chunk.owner is Owner.US and chunk.order_id == order_id:
                return chunk.qty
        return None

    def cancel_our_order(self, order_id: int) -> int:
        """Remove one of our chunks from the level and return removed qty."""

        for index, chunk in enumerate(self.chunks):
            if chunk.owner is Owner.US and chunk.order_id == order_id:
                removed = chunk.qty
                self._our_qty -= removed
                del self.chunks[index]
                return removed
        return 0

    def reduce_our_order(self, order_id: int, qty: int) -> int:
        """Reduce one of our chunks without changing its queue priority."""

        if qty <= 0:
            raise ValueError("qty must be positive")
        for index, chunk in enumerate(self.chunks):
            if chunk.owner is not Owner.US or chunk.order_id != order_id:
                continue
            reduced = min(qty, chunk.qty)
            chunk.qty -= reduced
            self._our_qty -= reduced
            if chunk.qty == 0:
                del self.chunks[index]
            return reduced
        return 0

    def _has_us_chunk(self) -> bool:
        return self._our_qty > 0

    def _insert_us_after_market_qty(
        self,
        us_chunk: QueueChunk,
        ahead_qty: int,
    ) -> None:
        remaining_ahead = ahead_qty
        inserted = False
        rebuilt: Deque[QueueChunk] = deque()

        while self.chunks:
            chunk = self.chunks.popleft()
            if inserted or chunk.owner is Owner.US:
                rebuilt.append(chunk)
                continue

            if remaining_ahead >= chunk.qty:
                rebuilt.append(chunk)
                remaining_ahead -= chunk.qty
                continue

            if remaining_ahead > 0:
                rebuilt.append(QueueChunk(Owner.MARKET, remaining_ahead))
            rebuilt.append(us_chunk)
            inserted = True
            tail_qty = chunk.qty - remaining_ahead
            if tail_qty > 0:
                rebuilt.append(QueueChunk(Owner.MARKET, tail_qty))
            remaining_ahead = 0

        if not inserted:
            rebuilt.append(us_chunk)
        self.chunks = rebuilt

    def _remove_market(self, qty: int, *, from_front: bool) -> int:
        remaining = qty
        while remaining and self._market_qty:
            index = self._find_market_index(from_front=from_front)
            if index is None:
                break
            chunk = self.chunks[index]
            take = min(chunk.qty, remaining)
            chunk.qty -= take
            self._market_qty -= take
            remaining -= take
            if chunk.qty == 0:
                if index == 0:
                    self.chunks.popleft()
                elif index == len(self.chunks) - 1:
                    self.chunks.pop()
                else:
                    del self.chunks[index]
        return remaining

    def _find_market_index(self, *, from_front: bool) -> int | None:
        if not self.chunks:
            return None
        if from_front:
            if self.chunks[0].owner is Owner.MARKET:
                return 0
        elif self.chunks[-1].owner is Owner.MARKET:
            return len(self.chunks) - 1

        if from_front:
            iterator = range(len(self.chunks))
        else:
            iterator = range(len(self.chunks) - 1, -1, -1)
        for index in iterator:
            if self.chunks[index].owner is Owner.MARKET:
                return index
        return None
