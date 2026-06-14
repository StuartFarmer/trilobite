"""Market replay book built on synthetic price-level queues."""

from __future__ import annotations

from dataclasses import dataclass

from trilobite_sim.events import (
    BookAction,
    BookLevelEvent,
    CancelOrderAction,
    FillEvent,
    LimitOrderAction,
    MarketOrderAction,
    ReduceOrderAction,
    ReplaceOrderAction,
    Side,
    TradeEvent,
)
from trilobite_sim.queue import PriceLevelQueue


@dataclass(frozen=True, slots=True)
class QueueConfig:
    """Tunable queue behavior for our simulated order entry."""

    placement_ahead_fraction: float = 1.0
    optimistic_cancel_probability: float = 0.0

    def __post_init__(self) -> None:
        if not 0.0 <= self.placement_ahead_fraction <= 1.0:
            raise ValueError("placement_ahead_fraction must be between 0 and 1")
        if not 0.0 <= self.optimistic_cancel_probability <= 1.0:
            raise ValueError(
                "optimistic_cancel_probability must be between 0 and 1"
            )


@dataclass(slots=True)
class BookLevelState:
    """Internal per-price state.

    Pure market levels keep only aggregate market quantity. A level promotes to
    `PriceLevelQueue` when one of our strategy orders joins that price.
    """

    side: Side
    price: int
    market_qty: int = 0
    queue: PriceLevelQueue | None = None

    def visible_market_qty(self) -> int:
        if self.queue is None:
            return self.market_qty
        return self.queue.visible_market_qty()

    def our_qty(self) -> int:
        if self.queue is None:
            return 0
        return self.queue.our_qty()

    def total_qty(self) -> int:
        return self.visible_market_qty() + self.our_qty()

    def snapshot(self) -> tuple[tuple[str, int, int | None], ...]:
        if self.queue is None:
            if self.market_qty == 0:
                return ()
            return (("market", self.market_qty, None),)
        return self.queue.snapshot()

    def promote(self) -> PriceLevelQueue:
        if self.queue is None:
            self.queue = PriceLevelQueue(
                side=self.side,
                price=self.price,
                market_qty=self.market_qty,
            )
            self.market_qty = 0
        return self.queue


class MarketReplayBook:
    """A single-symbol replay book with synthetic queues per price level."""

    def __init__(self, config: QueueConfig | None = None) -> None:
        self.config = config or QueueConfig()
        self._bids: dict[int, BookLevelState] = {}
        self._asks: dict[int, BookLevelState] = {}

    def best_bid(self) -> int | None:
        prices = [
            price
            for price, state in self._bids.items()
            if state.total_qty() > 0
        ]
        return max(prices) if prices else None

    def best_ask(self) -> int | None:
        prices = [
            price
            for price, state in self._asks.items()
            if state.total_qty() > 0
        ]
        return min(prices) if prices else None

    def level(self, side: Side, price: int) -> PriceLevelQueue | None:
        state = self._levels(side).get(price)
        if state is None:
            return None
        return state.queue

    def apply_book_event(self, event: BookLevelEvent) -> None:
        levels = self._levels(event.side)
        if event.action is BookAction.DELETE:
            levels.pop(event.price, None)
            return

        state = levels.get(event.price)
        if state is None:
            if event.qty > 0:
                levels[event.price] = BookLevelState(
                    side=event.side,
                    price=event.price,
                    market_qty=event.qty,
                )
            return

        if state.queue is None:
            if event.qty > 0:
                state.market_qty = event.qty
            else:
                levels.pop(event.price, None)
            return

        current = state.queue.visible_market_qty()
        if event.qty > current:
            state.queue.append_market(event.qty - current)
        elif event.qty < current:
            state.queue.reduce_market(
                current - event.qty,
                optimistic_cancel_probability=(
                    self.config.optimistic_cancel_probability
                ),
            )
        if state.total_qty() == 0:
            levels.pop(event.price, None)

    def apply_trade_event(self, event: TradeEvent) -> list[FillEvent]:
        resting_side = Side.BID if event.taker_side is Side.ASK else Side.ASK
        levels = self._levels(resting_side)
        state = levels.get(event.price)
        if state is None:
            return []
        if state.queue is None:
            state.market_qty = max(0, state.market_qty - event.qty)
            if state.market_qty == 0:
                levels.pop(event.price, None)
            return []
        fills = state.queue.consume_trade(qty=event.qty, ts_ns=event.ts_ns)
        if state.total_qty() == 0:
            levels.pop(event.price, None)
        return fills

    def apply_limit_order(self, action: LimitOrderAction) -> None:
        levels = self._levels(action.side)
        state = levels.get(action.price)
        if state is None:
            state = BookLevelState(side=action.side, price=action.price)
            levels[action.price] = state
        level = state.promote()
        level.insert_our_order(
            order_id=action.order_id,
            qty=action.qty,
            ahead_fraction=self.config.placement_ahead_fraction,
        )

    def cancel_order(self, action: CancelOrderAction) -> bool:
        found = self._find_our_order(action.order_id)
        if found is None:
            return False
        side, price, state, _qty = found
        if state.queue is None:
            return False
        removed = state.queue.cancel_our_order(action.order_id)
        if state.total_qty() == 0:
            self._levels(side).pop(price, None)
        return removed > 0

    def reduce_order(self, action: ReduceOrderAction) -> int:
        found = self._find_our_order(action.order_id)
        if found is None:
            return 0
        side, price, state, _qty = found
        if state.queue is None:
            return 0
        reduced = state.queue.reduce_our_order(action.order_id, action.qty)
        if state.total_qty() == 0:
            self._levels(side).pop(price, None)
        return reduced

    def replace_order(self, action: ReplaceOrderAction) -> bool:
        found = self._find_our_order(action.order_id)
        if found is None:
            return False
        side, price, state, current_qty = found
        if state.queue is None:
            return False

        if side is action.side and price == action.price and action.qty <= current_qty:
            reduction = current_qty - action.qty
            if reduction:
                state.queue.reduce_our_order(action.order_id, reduction)
                if state.total_qty() == 0:
                    self._levels(side).pop(price, None)
            return True

        state.queue.cancel_our_order(action.order_id)
        if state.total_qty() == 0:
            self._levels(side).pop(price, None)
        self.apply_limit_order(
            LimitOrderAction(
                ts_ns=action.ts_ns,
                order_id=action.order_id,
                side=action.side,
                price=action.price,
                qty=action.qty,
            )
        )
        return True

    def apply_market_order(self, action: MarketOrderAction) -> list[FillEvent]:
        remaining = action.qty
        fills: list[FillEvent] = []
        resting_side = Side.ASK if action.side is Side.BID else Side.BID
        levels = self._levels(resting_side)

        while remaining:
            price = self._best_price(resting_side)
            if price is None:
                break
            state = levels[price]
            take = min(remaining, state.total_qty())
            if take == 0:
                levels.pop(price, None)
                continue

            fills.append(
                FillEvent(
                    ts_ns=action.ts_ns,
                    order_id=action.order_id,
                    side=action.side,
                    price=price,
                    qty=take,
                    maker=False,
                )
            )
            fills.extend(self._consume_level(state, qty=take, ts_ns=action.ts_ns))
            remaining -= take

            if state.total_qty() == 0:
                levels.pop(price, None)

        return fills

    def snapshot(self, side: Side, price: int) -> tuple[tuple[str, int, int | None], ...]:
        state = self._levels(side).get(price)
        if state is None:
            return ()
        return state.snapshot()

    def _levels(self, side: Side) -> dict[int, BookLevelState]:
        if side is Side.BID:
            return self._bids
        return self._asks

    def _best_price(self, side: Side) -> int | None:
        if side is Side.BID:
            return self.best_bid()
        return self.best_ask()

    def _find_our_order(
        self,
        order_id: int,
    ) -> tuple[Side, int, BookLevelState, int] | None:
        for side, levels in ((Side.BID, self._bids), (Side.ASK, self._asks)):
            for price, state in levels.items():
                if state.queue is None:
                    continue
                qty = state.queue.our_order_qty(order_id)
                if qty is not None:
                    return side, price, state, qty
        return None

    def _consume_level(
        self,
        state: BookLevelState,
        *,
        qty: int,
        ts_ns: int,
    ) -> list[FillEvent]:
        if state.queue is not None:
            return state.queue.consume_trade(qty=qty, ts_ns=ts_ns)
        state.market_qty = max(0, state.market_qty - qty)
        return []
