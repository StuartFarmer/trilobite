import unittest

from trilobite_sim.config import QueueConfig
from trilobite_sim.engine import create_replay_engine
from trilobite_sim.events import (
    BookLevelEvent,
    CancelOrderAction,
    LimitOrderAction,
    MarketOrderAction,
    ReduceOrderAction,
    ReplaceOrderAction,
    Side,
    TradeEvent,
)
from trilobite_sim.replay import run_replay
from trilobite_sim.strategy import NoopStrategy, OneShotLimitStrategy


class ReplayLoopTests(unittest.TestCase):
    def test_replay_processes_market_then_strategy(self):
        engine = create_replay_engine(
            "cython",
            QueueConfig(placement_ahead_fraction=1.0),
        )
        strategy = OneShotLimitStrategy(
            order_id=1,
            side=Side.BID,
            price=100,
            qty=3,
        )

        result = run_replay(
            [BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)],
            strategy=strategy,
            engine=engine,
        )

        self.assertEqual(len(result.actions), 1)
        self.assertEqual(result.actions[0].payload["order_id"], 1)
        self.assertEqual(result.responses[0].type, "ack")
        self.assertEqual(
            engine.snapshot(Side.BID, 100),
            (
                ("market", 10, None),
                ("us", 3, 1),
            ),
        )

    def test_resting_strategy_order_fills_later(self):
        engine = create_replay_engine(
            "cython",
            QueueConfig(placement_ahead_fraction=0.5),
        )
        strategy = OneShotLimitStrategy(
            order_id=1,
            side=Side.BID,
            price=100,
            qty=3,
        )

        result = run_replay(
            [
                BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
                TradeEvent(ts_ns=2, taker_side=Side.ASK, price=100, qty=7),
            ],
            strategy=strategy,
            engine=engine,
        )

        self.assertEqual(
            [(fill["order_id"], fill["qty"]) for fill in fill_payloads(result)],
            [(1, 2)],
        )
        self.assertEqual(
            engine.snapshot(Side.BID, 100),
            (
                ("us", 1, 1),
                ("market", 5, None),
            ),
        )

    def test_noop_replay_emits_no_fills(self):
        result = run_replay(
            [
                BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
                TradeEvent(ts_ns=2, taker_side=Side.ASK, price=100, qty=7),
            ],
            strategy=NoopStrategy(),
            backend="cython",
        )

        self.assertEqual(result.actions, ())
        self.assertEqual(result.responses, ())

    def test_replay_applies_lifecycle_strategy_actions(self):
        class LifecycleStrategy:
            def __init__(self):
                self.index = 0

            def on_event(self, event, book):
                self.index += 1
                if self.index == 1:
                    return LimitOrderAction(
                        ts_ns=event.ts_ns,
                        order_id=1,
                        side=Side.BID,
                        price=100,
                        qty=5,
                    )
                if self.index == 2:
                    return ReduceOrderAction(ts_ns=event.ts_ns, order_id=1, qty=2)
                if self.index == 3:
                    return ReplaceOrderAction(
                        ts_ns=event.ts_ns,
                        order_id=1,
                        side=Side.BID,
                        price=99,
                        qty=2,
                    )
                return CancelOrderAction(ts_ns=event.ts_ns, order_id=1)

        engine = create_replay_engine(
            "cython",
            QueueConfig(placement_ahead_fraction=1.0),
        )
        result = run_replay(
            [
                BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
                BookLevelEvent(ts_ns=2, side=Side.BID, price=100, qty=10),
                BookLevelEvent(ts_ns=3, side=Side.BID, price=99, qty=10),
                BookLevelEvent(ts_ns=4, side=Side.BID, price=99, qty=10),
            ],
            strategy=LifecycleStrategy(),
            engine=engine,
        )

        self.assertEqual(
            [action.type for action in result.actions],
            ["new_limit", "reduce", "replace", "cancel"],
        )
        self.assertEqual(engine.snapshot(Side.BID, 100), (("market", 10, None),))
        self.assertEqual(engine.snapshot(Side.BID, 99), (("market", 10, None),))

    def test_replay_applies_market_order_strategy_action(self):
        class MarketOrderStrategy:
            def on_event(self, event, book):
                return MarketOrderAction(
                    ts_ns=event.ts_ns,
                    order_id=7,
                    side=Side.BID,
                    qty=2,
                )

        result = run_replay(
            [BookLevelEvent(ts_ns=1, side=Side.ASK, price=101, qty=3)],
            strategy=MarketOrderStrategy(),
            backend="cython",
        )

        self.assertEqual(
            [
                (
                    fill["order_id"],
                    fill["side"],
                    fill["price"],
                    fill["qty"],
                    fill["maker"],
                )
                for fill in fill_payloads(result)
            ],
            [(7, "bid", 101, 2, False)],
        )

    def test_replay_rejects_unsupported_market_event(self):
        with self.assertRaises(TypeError):
            run_replay(
                [object()],  # type: ignore[list-item]
                strategy=NoopStrategy(),
                backend="cython",
            )

    def test_replay_rejects_engine_with_backend_or_config(self):
        engine = create_replay_engine("cython")

        with self.assertRaises(ValueError):
            run_replay(
                [],
                strategy=NoopStrategy(),
                engine=engine,
                backend="cython",
            )
        with self.assertRaises(ValueError):
            run_replay(
                [],
                strategy=NoopStrategy(),
                engine=engine,
                config=QueueConfig(),
            )

    def test_replay_rejects_unsupported_order_action(self):
        class BadStrategy:
            def on_event(self, event, book):
                return object()

        with self.assertRaises(NotImplementedError):
            run_replay(
                [BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)],
                strategy=BadStrategy(),
                backend="cython",
            )


def fill_payloads(result):
    return [
        response.payload
        for response in result.responses
        if response.type == "fill"
    ]


if __name__ == "__main__":
    unittest.main()
