import unittest
from unittest.mock import patch

from trilobite.config import QueueConfig
from trilobite.engine import create_replay_engine
from trilobite.events import (
    BookAction,
    BookLevelEvent,
    CancelOrderAction,
    Event,
    LimitOrderAction,
    MarketOrderAction,
    ReduceOrderAction,
    ReplaceOrderAction,
    Side,
    TradeEvent,
)
from trilobite.event_adapters import market_event_from_generic
from trilobite.replay import normalize_actions
from trilobite.replay import run_strategy_loop
from trilobite.strategy import NoopStrategy


class StrategyLoopPrimitiveTests(unittest.TestCase):
    def test_generic_event_defaults(self):
        event = Event(ts_ns=10, type="timer")

        self.assertEqual(event.ts_ns, 10)
        self.assertEqual(event.type, "timer")
        self.assertEqual(event.payload, {})
        self.assertIsNone(event.symbol)
        self.assertIsNone(event.source)
        self.assertIsNone(event.seq)
        self.assertEqual(event.meta, {})

    def test_generic_event_rejects_invalid_shape(self):
        with self.assertRaises(ValueError):
            Event(ts_ns=-1, type="timer")
        with self.assertRaises(ValueError):
            Event(ts_ns=1, type="")
        with self.assertRaises(TypeError):
            Event(ts_ns=1, type=123)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            Event(ts_ns=1, type="timer", payload=[])  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            Event(ts_ns=1, type="timer", meta=[])  # type: ignore[arg-type]

    def test_normalize_actions_none(self):
        self.assertEqual(normalize_actions(None), ())

    def test_normalize_actions_single_action(self):
        action = LimitOrderAction(
            ts_ns=1,
            order_id=1,
            side=Side.BID,
            price=100,
            qty=2,
        )

        self.assertEqual(normalize_actions(action), (action,))

    def test_normalize_actions_preserves_list_and_tuple_order(self):
        first = LimitOrderAction(
            ts_ns=1,
            order_id=1,
            side=Side.BID,
            price=100,
            qty=2,
        )
        second = MarketOrderAction(
            ts_ns=2,
            order_id=2,
            side=Side.ASK,
            qty=1,
        )

        self.assertEqual(normalize_actions([first, second]), (first, second))
        self.assertEqual(normalize_actions((first, second)), (first, second))

    def test_normalize_actions_treats_dict_as_single_object(self):
        action = {"type": "limit"}

        self.assertEqual(normalize_actions(action), (action,))  # type: ignore[arg-type]

    def test_book_level_event_adapter(self):
        event = Event(
            ts_ns=1,
            type="book_level",
            payload={
                "side": "bid",
                "price": 100,
                "qty": 10,
                "action": "set",
            },
            seq=7,
        )

        adapted = market_event_from_generic(event)

        self.assertEqual(
            adapted,
            BookLevelEvent(
                ts_ns=1,
                side=Side.BID,
                price=100,
                qty=10,
                seq=7,
            ),
        )

    def test_book_level_event_adapter_accepts_enum_values(self):
        event = Event(
            ts_ns=1,
            type="book_level",
            payload={
                "side": Side.ASK,
                "price": 101,
                "qty": 0,
                "action": BookAction.DELETE,
            },
            seq=7,
        )

        adapted = market_event_from_generic(event)

        self.assertEqual(
            adapted,
            BookLevelEvent(
                ts_ns=1,
                side=Side.ASK,
                price=101,
                qty=0,
                action=BookAction.DELETE,
                seq=7,
            ),
        )

    def test_book_level_event_adapter_validates_payload_values(self):
        with self.assertRaisesRegex(TypeError, "price must be an int"):
            market_event_from_generic(
                Event(
                    ts_ns=1,
                    type="book_level",
                    payload={
                        "side": "bid",
                        "price": "100",
                        "qty": 1,
                    },
                )
            )
        with self.assertRaisesRegex(ValueError, "unsupported side"):
            market_event_from_generic(
                Event(
                    ts_ns=1,
                    type="book_level",
                    payload={
                        "side": "buy",
                        "price": 100,
                        "qty": 1,
                    },
                )
            )
        with self.assertRaisesRegex(ValueError, "unsupported book action"):
            market_event_from_generic(
                Event(
                    ts_ns=1,
                    type="book_level",
                    payload={
                        "side": "bid",
                        "price": 100,
                        "qty": 1,
                        "action": "replace",
                    },
                )
            )

    def test_trade_event_adapter_validates_required_payload(self):
        with self.assertRaisesRegex(KeyError, "taker_side"):
            market_event_from_generic(
                Event(
                    ts_ns=1,
                    type="trade",
                    payload={"price": 100, "qty": 2},
                )
            )

    def test_generic_book_stream_matches_canonical_book_stream(self):
        generic_backend = create_replay_engine("cython")
        canonical_backend = create_replay_engine("cython")

        generic_backend.apply_event(
            Event(
                ts_ns=1,
                type="book_level",
                payload={"side": "bid", "price": 100, "qty": 10},
            )
        )
        canonical_backend.apply_market_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )

        self.assertEqual(
            generic_backend.snapshot(Side.BID, 100),
            canonical_backend.snapshot(Side.BID, 100),
        )

    def test_generic_trade_stream_matches_canonical_trade_stream(self):
        generic_backend = create_replay_engine("cython")
        canonical_backend = create_replay_engine("cython")
        for backend in (generic_backend, canonical_backend):
            backend.apply_market_event(
                BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
            )

        generic_fills = generic_backend.apply_event(
            Event(
                ts_ns=2,
                type="trade",
                payload={
                    "taker_side": "ask",
                    "price": 100,
                    "qty": 3,
                },
            )
        )
        canonical_fills = canonical_backend.apply_market_event(
            TradeEvent(ts_ns=2, taker_side=Side.ASK, price=100, qty=3)
        )

        self.assertEqual(generic_fills, canonical_fills)
        self.assertEqual(
            generic_backend.snapshot(Side.BID, 100),
            canonical_backend.snapshot(Side.BID, 100),
        )

    def test_unknown_generic_event_is_noop(self):
        backend = create_replay_engine("cython")

        fills = backend.apply_event(
            Event(ts_ns=1, type="timer", payload={"name": "heartbeat"})
        )

        self.assertEqual(fills, [])
        self.assertEqual(backend.snapshot(Side.BID, 100), ())

    def test_engine_dispatches_canonical_market_event(self):
        backend = create_replay_engine("cython")

        backend.apply_event(BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10))

        self.assertEqual(backend.snapshot(Side.BID, 100), (("market", 10, None),))

    def test_engine_rejects_unsupported_market_and_order_objects(self):
        backend = create_replay_engine("cython")

        with self.assertRaises(TypeError):
            backend.apply_market_event(object())  # type: ignore[arg-type]
        with self.assertRaises(NotImplementedError):
            backend.apply_order_action(object())  # type: ignore[arg-type]

    def test_engine_applies_lifecycle_order_actions(self):
        backend = create_replay_engine("cython")
        backend.apply_market_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )
        backend.apply_order_action(
            LimitOrderAction(ts_ns=2, order_id=1, side=Side.BID, price=100, qty=5)
        )
        backend.apply_order_action(ReduceOrderAction(ts_ns=3, order_id=1, qty=2))
        backend.apply_order_action(
            ReplaceOrderAction(
                ts_ns=4,
                order_id=1,
                side=Side.BID,
                price=99,
                qty=2,
            )
        )
        backend.apply_order_action(CancelOrderAction(ts_ns=5, order_id=1))

        self.assertEqual(backend.snapshot(Side.BID, 100), (("market", 10, None),))
        self.assertEqual(backend.snapshot(Side.BID, 99), ())

    def test_run_strategy_loop_calls_lifecycle_hooks_and_state_view(self):
        class RecordingStrategy:
            def __init__(self):
                self.calls = []

            def on_start(self, state):
                self.calls.append(("start", state.best_bid()))

            def on_event(self, event, state):
                self.calls.append(("event", event.type, state.best_bid()))
                return None

            def on_stop(self, state):
                self.calls.append(("stop", state.best_bid()))

        strategy = RecordingStrategy()

        run_strategy_loop(
            [
                Event(
                    ts_ns=1,
                    type="book_level",
                    payload={"side": "bid", "price": 100, "qty": 10},
                )
            ],
            strategy=strategy,
        )

        self.assertEqual(
            strategy.calls,
            [
                ("start", None),
                ("event", "book_level", 100),
                ("stop", 100),
            ],
        )

    def test_run_strategy_loop_defaults_to_auto_backend_resolver(self):
        class NoopRecordingStrategy:
            def on_start(self, state):
                return None

            def on_event(self, event, state):
                return None

            def on_stop(self, state):
                return None

        engine = create_replay_engine("cython")
        with patch(
            "trilobite.replay.create_replay_engine",
            return_value=engine,
        ) as create_engine:
            run_strategy_loop(
                [Event(ts_ns=1, type="timer")],
                strategy=NoopRecordingStrategy(),
            )

        create_engine.assert_called_once_with("auto", None)

    def test_run_strategy_loop_accepts_explicit_backend_mode(self):
        class JoinBidStrategy:
            def on_start(self, state):
                return None

            def on_event(self, event, state):
                bid = state.best_bid()
                if bid is None:
                    return None
                return LimitOrderAction(
                    ts_ns=event.ts_ns,
                    order_id=1,
                    side=Side.BID,
                    price=bid,
                    qty=2,
                )

            def on_stop(self, state):
                return None

        result = run_strategy_loop(
            [
                Event(
                    ts_ns=1,
                    type="book_level",
                    payload={"side": "bid", "price": 100, "qty": 10},
                )
            ],
            strategy=JoinBidStrategy(),
            backend="cython",
        )

        self.assertEqual([action.type for action in result.actions], ["new_limit"])

    def test_run_strategy_loop_rejects_engine_and_backend_together(self):
        with self.assertRaisesRegex(ValueError, "either engine= or backend="):
            run_strategy_loop(
                [Event(ts_ns=1, type="timer")],
                strategy=NoopStrategy(),
                engine=create_replay_engine("cython"),
                backend="cython",
            )

    def test_run_strategy_loop_rejects_engine_and_config_together(self):
        with self.assertRaisesRegex(ValueError, "either engine= or backend=/config="):
            run_strategy_loop(
                [Event(ts_ns=1, type="timer")],
                strategy=NoopStrategy(),
                engine=create_replay_engine("cython"),
                config=QueueConfig(),
            )

    def test_run_strategy_loop_applies_one_shot_strategy_action(self):
        from trilobite.strategy import OneShotLimitStrategy

        engine = create_replay_engine("cython")
        result = run_strategy_loop(
            [
                Event(
                    ts_ns=1,
                    type="book_level",
                    payload={"side": "bid", "price": 100, "qty": 10},
                )
            ],
            strategy=OneShotLimitStrategy(
                order_id=1,
                side=Side.BID,
                price=100,
                qty=3,
            ),
            engine=engine,
        )

        self.assertEqual([action.payload["order_id"] for action in result.actions], [1])
        self.assertEqual(
            [(response.type, response.payload["order_id"]) for response in result.responses],
            [("ack", 1)],
        )
        self.assertEqual(
            engine.snapshot(Side.BID, 100),
            (("market", 10, None), ("us", 3, 1)),
        )

    def test_strategy_returns_multiple_actions_in_order(self):
        class MultiActionStrategy:
            def on_start(self, state):
                return None

            def on_event(self, event, state):
                return [
                    LimitOrderAction(
                        ts_ns=event.ts_ns,
                        order_id=1,
                        side=Side.BID,
                        price=100,
                        qty=1,
                    ),
                    LimitOrderAction(
                        ts_ns=event.ts_ns,
                        order_id=2,
                        side=Side.BID,
                        price=100,
                        qty=1,
                    ),
                ]

            def on_stop(self, state):
                return None

        engine = create_replay_engine("cython")
        result = run_strategy_loop(
            [Event(ts_ns=1, type="timer")],
            strategy=MultiActionStrategy(),
            engine=engine,
        )

        self.assertEqual(
            [action.payload["order_id"] for action in result.actions],
            [1, 2],
        )
        self.assertEqual([action.trigger for action in result.actions], [0, 0])
        self.assertEqual(
            engine.snapshot(Side.BID, 100),
            (("us", 1, 1), ("us", 1, 2)),
        )

    def test_strategy_returns_tuple_actions_in_order(self):
        class TupleActionStrategy:
            def on_start(self, state):
                return None

            def on_event(self, event, state):
                return (
                    LimitOrderAction(
                        ts_ns=event.ts_ns,
                        order_id=1,
                        side=Side.ASK,
                        price=101,
                        qty=1,
                    ),
                    LimitOrderAction(
                        ts_ns=event.ts_ns,
                        order_id=2,
                        side=Side.ASK,
                        price=101,
                        qty=1,
                    ),
                )

            def on_stop(self, state):
                return None

        result = run_strategy_loop(
            [Event(ts_ns=1, type="timer")],
            strategy=TupleActionStrategy(),
        )

        self.assertEqual(
            [action.payload["order_id"] for action in result.actions],
            [1, 2],
        )

    def test_example_strategy_runs(self):
        from examples.strategy_loop import run_example

        result, engine = run_example()

        self.assertEqual(len(result.actions), 1)
        self.assertEqual(result.responses[0].type, "ack")
        self.assertEqual(engine.snapshot(Side.BID, 100)[-1], ("us", 3, 1))

    def test_legacy_example_strategy_import_still_runs(self):
        from examples.strategy_loop_mvp import run_example

        result, engine = run_example()

        self.assertEqual(len(result.actions), 1)
        self.assertEqual(engine.snapshot(Side.BID, 100)[-1], ("us", 3, 1))


if __name__ == "__main__":
    unittest.main()
