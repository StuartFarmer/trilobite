"""Minimal generic-event strategy loop example."""

from __future__ import annotations

from trilobite_sim.engine import create_replay_engine
from trilobite_sim.events import Event, LimitOrderAction, Side
from trilobite_sim.replay import run_strategy_loop


class JoinBestBid:
    def __init__(self, qty: int) -> None:
        self.qty = qty
        self.next_order_id = 1
        self.has_order = False

    def on_start(self, state) -> None:
        return None

    def on_event(self, event, state):
        if self.has_order:
            return None
        bid = state.best_bid()
        ask = state.best_ask()
        if bid is None or ask is None:
            return None
        if ask - bid > 2:
            return None

        order_id = self.next_order_id
        self.next_order_id += 1
        self.has_order = True
        return LimitOrderAction(
            ts_ns=event.ts_ns,
            order_id=order_id,
            side=Side.BID,
            price=bid,
            qty=self.qty,
        )

    def on_stop(self, state) -> None:
        return None


def run_example():
    engine = create_replay_engine("auto")
    result = run_strategy_loop(
        [
            Event(
                ts_ns=1,
                type="book_level",
                symbol="ES",
                source="example",
                payload={"side": "bid", "price": 100, "qty": 10},
            ),
            Event(
                ts_ns=2,
                type="book_level",
                symbol="ES",
                source="example",
                payload={"side": "ask", "price": 101, "qty": 10},
            ),
        ],
        strategy=JoinBestBid(qty=3),
        engine=engine,
    )
    return result, engine


if __name__ == "__main__":
    replay_result, replay_engine = run_example()
    print(f"actions={len(replay_result.actions)}")
    print(f"responses={len(replay_result.responses)}")
    print(f"bid_snapshot={replay_engine.snapshot(Side.BID, 100)}")
