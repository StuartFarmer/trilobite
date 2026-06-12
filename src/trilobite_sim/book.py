"""Market replay book built on synthetic price-level queues."""

from __future__ import annotations

from dataclasses import dataclass

from trilobite_sim.events import (
    BookAction,
    BookLevelEvent,
    FillEvent,
    LimitOrderAction,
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


class MarketReplayBook:
    """A single-symbol replay book with synthetic queues per price level."""

    def __init__(self, config: QueueConfig | None = None) -> None:
        self.config = config or QueueConfig()
        self._bids: dict[int, PriceLevelQueue] = {}
        self._asks: dict[int, PriceLevelQueue] = {}

    def best_bid(self) -> int | None:
        prices = [
            price
            for price, level in self._bids.items()
            if level.visible_market_qty() + level.our_qty() > 0
        ]
        return max(prices) if prices else None

    def best_ask(self) -> int | None:
        prices = [
            price
            for price, level in self._asks.items()
            if level.visible_market_qty() + level.our_qty() > 0
        ]
        return min(prices) if prices else None

    def level(self, side: Side, price: int) -> PriceLevelQueue | None:
        return self._levels(side).get(price)

    def apply_book_event(self, event: BookLevelEvent) -> None:
        levels = self._levels(event.side)
        if event.action is BookAction.DELETE:
            levels.pop(event.price, None)
            return

        level = levels.get(event.price)
        if level is None:
            if event.qty > 0:
                levels[event.price] = PriceLevelQueue(
                    side=event.side,
                    price=event.price,
                    market_qty=event.qty,
                )
            return

        current = level.visible_market_qty()
        if event.qty > current:
            level.append_market(event.qty - current)
        elif event.qty < current:
            level.reduce_market(
                current - event.qty,
                optimistic_cancel_probability=(
                    self.config.optimistic_cancel_probability
                ),
            )
        if level.visible_market_qty() == 0 and level.our_qty() == 0:
            levels.pop(event.price, None)

    def apply_trade_event(self, event: TradeEvent) -> list[FillEvent]:
        resting_side = Side.BID if event.taker_side is Side.ASK else Side.ASK
        level = self.level(resting_side, event.price)
        if level is None:
            return []
        fills = level.consume_trade(qty=event.qty, ts_ns=event.ts_ns)
        if level.visible_market_qty() == 0 and level.our_qty() == 0:
            self._levels(resting_side).pop(event.price, None)
        return fills

    def apply_limit_order(self, action: LimitOrderAction) -> None:
        levels = self._levels(action.side)
        level = levels.get(action.price)
        if level is None:
            level = PriceLevelQueue(side=action.side, price=action.price)
            levels[action.price] = level
        level.insert_our_order(
            order_id=action.order_id,
            qty=action.qty,
            ahead_fraction=self.config.placement_ahead_fraction,
        )

    def snapshot(self, side: Side, price: int) -> tuple[tuple[str, int, int | None], ...]:
        level = self.level(side, price)
        if level is None:
            return ()
        return level.snapshot()

    def _levels(self, side: Side) -> dict[int, PriceLevelQueue]:
        if side is Side.BID:
            return self._bids
        return self._asks
