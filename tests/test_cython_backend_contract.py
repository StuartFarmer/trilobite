import importlib.util
import json
import unittest
from pathlib import Path

from trilobite_sim.book import QueueConfig
from trilobite_sim.cython_events import (
    SIDE_BID,
    SIDE_ASK,
    market_events_to_cython_batch,
    order_actions_to_cython_batch,
)
from trilobite_sim.engine import (
    PythonReplayEngine,
    create_replay_engine,
)
from trilobite_sim.events import (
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


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "golden_replay"

try:
    queue_backend_spec = importlib.util.find_spec(
        "trilobite_sim_cython.queue_backend"
    )
except ModuleNotFoundError:
    queue_backend_spec = None


@unittest.skipIf(
    queue_backend_spec is None,
    "Cython queue backend extension is not built",
)
class CythonBackendContractTests(unittest.TestCase):
    def test_preferred_product_backend_is_typed_cython(self):
        backend = create_replay_engine("cython", QueueConfig())

        self.assertEqual(type(backend).__name__, "CythonTypedReplayEngine")

    def test_backend_exposes_replay_engine_contract(self):
        from trilobite_sim_cython.queue_backend import (
            CythonReplayEngine,
            CythonTypedReplayEngine,
        )

        backend = CythonReplayEngine(QueueConfig())
        typed_backend = CythonTypedReplayEngine(QueueConfig())

        self.assertTrue(callable(backend.apply_market_event))
        self.assertTrue(callable(backend.apply_event))
        self.assertTrue(callable(backend.apply_order_action))
        self.assertTrue(callable(backend.snapshot))
        self.assertTrue(callable(backend.best_bid))
        self.assertTrue(callable(backend.best_ask))
        self.assertTrue(callable(backend.view))
        self.assertTrue(callable(typed_backend.apply_market_event))
        self.assertTrue(callable(typed_backend.apply_event))
        self.assertTrue(callable(typed_backend.apply_order_action))
        self.assertTrue(callable(typed_backend.snapshot))
        self.assertTrue(callable(typed_backend.best_bid))
        self.assertTrue(callable(typed_backend.best_ask))
        self.assertTrue(callable(typed_backend.view))

    def test_cython_backends_apply_generic_events_like_python_reference(self):
        from trilobite_sim_cython.queue_backend import (
            CythonReplayEngine,
            CythonTypedReplayEngine,
        )

        for backend_factory in (CythonReplayEngine, CythonTypedReplayEngine):
            with self.subTest(backend=backend_factory.__name__):
                backend = backend_factory(QueueConfig())
                backend.apply_event(
                    Event(
                        ts_ns=1,
                        type="book_level",
                        payload={"side": "bid", "price": 100, "qty": 10},
                    )
                )
                fills = backend.apply_event(
                    Event(
                        ts_ns=2,
                        type="trade",
                        payload={"taker_side": "ask", "price": 100, "qty": 3},
                    )
                )
                noop_fills = backend.apply_event(Event(ts_ns=3, type="timer"))

                self.assertEqual(fills, [])
                self.assertEqual(noop_fills, [])
                self.assertEqual(backend.snapshot(Side.BID, 100), (("market", 7, None),))

    def test_cython_backends_expose_strategy_state_view(self):
        from trilobite_sim_cython.queue_backend import (
            CythonReplayEngine,
            CythonTypedReplayEngine,
        )

        for backend_factory in (CythonReplayEngine, CythonTypedReplayEngine):
            with self.subTest(backend=backend_factory.__name__):
                backend = backend_factory(QueueConfig())
                backend.apply_market_event(
                    BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
                )
                backend.apply_market_event(
                    BookLevelEvent(ts_ns=2, side=Side.ASK, price=101, qty=12)
                )

                view = backend.view()

                self.assertEqual(view.best_bid(), 100)
                self.assertEqual(view.best_ask(), 101)
                self.assertEqual(view.level_qty(Side.BID, 100), 10)
                self.assertEqual(view.snapshot_level(Side.ASK, 101), (("market", 12, None),))

    def test_preferred_product_backend_exposes_strategy_state_view(self):
        backend = create_replay_engine("cython", QueueConfig())
        backend.apply_market_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )
        backend.apply_market_event(
            BookLevelEvent(ts_ns=2, side=Side.ASK, price=101, qty=12)
        )

        view = backend.view()

        self.assertEqual(view.best_bid(), 100)
        self.assertEqual(view.best_ask(), 101)
        self.assertEqual(view.level_qty(Side.BID, 100), 10)
        self.assertEqual(view.snapshot_level(Side.ASK, 101), (("market", 12, None),))

    def test_backend_config_validation_matches_python_reference(self):
        from trilobite_sim_cython.queue_backend import (
            CythonReplayEngine,
            CythonTypedReplayEngine,
        )

        for backend_factory in (CythonReplayEngine, CythonTypedReplayEngine):
            with self.subTest(backend=backend_factory.__name__):
                with self.assertRaises(ValueError):
                    backend_factory(QueueConfig(placement_ahead_fraction=-0.1))
                with self.assertRaises(ValueError):
                    backend_factory(QueueConfig(optimistic_cancel_probability=1.1))

    def test_backend_edge_paths_match_python_reference(self):
        from trilobite_sim_cython.queue_backend import (
            CythonReplayEngine,
            CythonTypedReplayEngine,
        )

        events = [
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=0),
            BookLevelEvent(ts_ns=2, side=Side.BID, price=101, qty=3),
            TradeEvent(ts_ns=3, taker_side=Side.ASK, price=101, qty=3),
        ]
        actions = [
            MarketOrderAction(ts_ns=4, order_id=50, side=Side.BID, qty=1),
            CancelOrderAction(ts_ns=5, order_id=99),
            ReduceOrderAction(ts_ns=6, order_id=99, qty=1),
            ReplaceOrderAction(
                ts_ns=7,
                order_id=99,
                side=Side.BID,
                price=100,
                qty=1,
            ),
        ]

        for backend_factory in (CythonReplayEngine, CythonTypedReplayEngine):
            with self.subTest(backend=backend_factory.__name__):
                python_backend = PythonReplayEngine()
                cython_backend = backend_factory(QueueConfig())
                python_fills = []
                cython_fills = []
                for event in events:
                    python_fills.extend(python_backend.apply_market_event(event))
                    cython_fills.extend(cython_backend.apply_market_event(event))
                for action in actions:
                    python_fills.extend(python_backend.apply_order_action(action))
                    cython_fills.extend(cython_backend.apply_order_action(action))

                self.assertEqual(
                    [normalize_fill(fill) for fill in cython_fills],
                    [normalize_fill(fill) for fill in python_fills],
                )
                self.assertEqual(cython_backend.snapshot(Side.BID, 100), ())
                self.assertEqual(cython_backend.snapshot(Side.BID, 101), ())

    def test_backend_rejects_unsupported_inputs(self):
        from trilobite_sim_cython.queue_backend import (
            CythonReplayEngine,
            CythonTypedReplayEngine,
        )

        for backend_factory in (CythonReplayEngine, CythonTypedReplayEngine):
            with self.subTest(backend=backend_factory.__name__):
                backend = backend_factory(QueueConfig())
                with self.assertRaises(TypeError):
                    backend.apply_market_event(object())
                with self.assertRaises(NotImplementedError):
                    backend.apply_order_action(object())

    def test_supported_fixtures_are_advertised(self):
        from trilobite_sim_cython.queue_backend import CythonReplayEngine

        supported = set(CythonReplayEngine.supported_fixture_names())

        self.assertIn("pure_market_trade", supported)
        self.assertIn("promotion_maker_fill", supported)
        self.assertIn("reduction_then_fill", supported)

    def test_golden_replay_fixtures(self):
        from trilobite_sim_cython.queue_backend import CythonReplayEngine

        supported = set(CythonReplayEngine.supported_fixture_names())
        for fixture_path in sorted(FIXTURE_DIR.glob("*.json")):
            fixture = json.loads(fixture_path.read_text())
            if fixture["name"] not in supported:
                continue
            with self.subTest(fixture=fixture_path.name):
                fills, backend = run_fixture(CythonReplayEngine, fixture)

                self.assertEqual(fills, fixture["expected_fills"])
                for expected_snapshot in fixture["expected_snapshots"]:
                    side = parse_side(expected_snapshot["side"])
                    actual = backend.snapshot(side, expected_snapshot["price"])
                    self.assertEqual(
                        [list(chunk) for chunk in actual],
                        expected_snapshot["chunks"],
                    )

    def test_batch_runner_matches_backend_fills(self):
        from trilobite_sim_cython.queue_backend import run_queue_replay_batches

        market_batch = market_events_to_cython_batch(
            [
                BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
                TradeEvent(ts_ns=3, taker_side=Side.ASK, price=100, qty=7),
            ]
        )
        action_batch = order_actions_to_cython_batch(
            [
                LimitOrderAction(
                    ts_ns=2,
                    order_id=1,
                    side=Side.BID,
                    price=100,
                    qty=3,
                )
            ]
        )

        out = run_queue_replay_batches(
            market_batch.ts_ns,
            market_batch.kind,
            market_batch.side,
            market_batch.price,
            market_batch.qty,
            action_batch.ts_ns,
            action_batch.kind,
            action_batch.order_id,
            action_batch.side,
            action_batch.price,
            action_batch.qty,
            0.5,
            0.0,
        )

        self.assertEqual(
            tuple(zip(*out)),
            ((3, 1, SIDE_BID, 100, 2, 1),),
        )

    def test_batch_runner_matches_python_reference_fill_order(self):
        from trilobite_sim_cython.queue_backend import run_queue_replay_batches

        config = QueueConfig(
            placement_ahead_fraction=0.5,
            optimistic_cancel_probability=0.5,
        )
        market_events = [
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
            BookLevelEvent(ts_ns=2, side=Side.ASK, price=101, qty=8),
            BookLevelEvent(ts_ns=4, side=Side.BID, price=100, qty=7),
            TradeEvent(ts_ns=5, taker_side=Side.ASK, price=100, qty=8),
            TradeEvent(ts_ns=6, taker_side=Side.BID, price=101, qty=9),
            TradeEvent(ts_ns=7, taker_side=Side.ASK, price=100, qty=3),
        ]
        order_actions = [
            LimitOrderAction(
                ts_ns=3,
                order_id=10,
                side=Side.BID,
                price=100,
                qty=4,
            ),
            LimitOrderAction(
                ts_ns=3,
                order_id=11,
                side=Side.ASK,
                price=101,
                qty=3,
            ),
            LimitOrderAction(
                ts_ns=4,
                order_id=12,
                side=Side.BID,
                price=100,
                qty=2,
            ),
        ]

        market_batch = market_events_to_cython_batch(market_events)
        action_batch = order_actions_to_cython_batch(order_actions)

        out = run_queue_replay_batches(
            market_batch.ts_ns,
            market_batch.kind,
            market_batch.side,
            market_batch.price,
            market_batch.qty,
            action_batch.ts_ns,
            action_batch.kind,
            action_batch.order_id,
            action_batch.side,
            action_batch.price,
            action_batch.qty,
            config.placement_ahead_fraction,
            config.optimistic_cancel_probability,
        )

        self.assertEqual(
            tuple(zip(*out)),
            reference_fill_rows(config, market_events, order_actions),
        )

    def test_batch_runner_matches_python_reference_for_golden_fixtures(self):
        from trilobite_sim_cython.queue_backend import CythonReplayEngine
        from trilobite_sim_cython.queue_backend import run_queue_replay_batches

        supported = set(CythonReplayEngine.supported_fixture_names())
        for fixture_path in sorted(FIXTURE_DIR.glob("*.json")):
            fixture = json.loads(fixture_path.read_text())
            if fixture["name"] not in supported:
                continue
            with self.subTest(fixture=fixture_path.name):
                config = parse_config(fixture)
                market_events = fixture_market_events(fixture)
                order_actions = fixture_order_actions(fixture)
                market_batch = market_events_to_cython_batch(market_events)
                action_batch = order_actions_to_cython_batch(order_actions)

                out = run_queue_replay_batches(
                    market_batch.ts_ns,
                    market_batch.kind,
                    market_batch.side,
                    market_batch.price,
                    market_batch.qty,
                    action_batch.ts_ns,
                    action_batch.kind,
                    action_batch.order_id,
                    action_batch.side,
                    action_batch.price,
                    action_batch.qty,
                    config.placement_ahead_fraction,
                    config.optimistic_cancel_probability,
                )

                self.assertEqual(
                    tuple(zip(*out)),
                    reference_fill_rows(config, market_events, order_actions),
                )

    def test_market_order_object_path_matches_python_reference(self):
        from trilobite_sim_cython.queue_backend import CythonReplayEngine

        config = QueueConfig()
        market_events = [
            BookLevelEvent(ts_ns=1, side=Side.ASK, price=101, qty=5),
            BookLevelEvent(ts_ns=2, side=Side.ASK, price=102, qty=7),
        ]
        order_actions = [
            MarketOrderAction(ts_ns=3, order_id=50, side=Side.BID, qty=9)
        ]

        python_backend = PythonReplayEngine(config)
        cython_backend = CythonReplayEngine(config)
        python_fills = []
        cython_fills = []
        for event in market_events:
            python_fills.extend(python_backend.apply_market_event(event))
            cython_fills.extend(cython_backend.apply_market_event(event))
        for action in order_actions:
            python_fills.extend(python_backend.apply_order_action(action))
            cython_fills.extend(cython_backend.apply_order_action(action))

        self.assertEqual(
            [normalize_fill(fill) for fill in cython_fills],
            [normalize_fill(fill) for fill in python_fills],
        )
        self.assertEqual(cython_backend.snapshot(Side.ASK, 101), ())
        self.assertEqual(
            cython_backend.snapshot(Side.ASK, 102),
            (("market", 3, None),),
        )

    def test_market_order_batch_path_matches_python_reference(self):
        from trilobite_sim_cython.queue_backend import run_queue_replay_batches

        config = QueueConfig(placement_ahead_fraction=0.0)
        market_events = [
            BookLevelEvent(ts_ns=1, side=Side.ASK, price=101, qty=5),
            BookLevelEvent(ts_ns=2, side=Side.ASK, price=102, qty=7),
        ]
        order_actions = [
            LimitOrderAction(
                ts_ns=3,
                order_id=10,
                side=Side.ASK,
                price=101,
                qty=2,
            ),
            MarketOrderAction(ts_ns=4, order_id=50, side=Side.BID, qty=8),
        ]
        market_batch = market_events_to_cython_batch(market_events)
        action_batch = order_actions_to_cython_batch(order_actions)

        out = run_queue_replay_batches(
            market_batch.ts_ns,
            market_batch.kind,
            market_batch.side,
            market_batch.price,
            market_batch.qty,
            action_batch.ts_ns,
            action_batch.kind,
            action_batch.order_id,
            action_batch.side,
            action_batch.price,
            action_batch.qty,
            config.placement_ahead_fraction,
            config.optimistic_cancel_probability,
        )

        self.assertEqual(
            tuple(zip(*out)),
            reference_fill_rows(config, market_events, order_actions),
        )

    def test_market_order_partial_and_empty_book_behavior(self):
        from trilobite_sim_cython.queue_backend import CythonReplayEngine

        backend = CythonReplayEngine(QueueConfig())
        backend.apply_market_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=3)
        )

        partial = backend.apply_order_action(
            MarketOrderAction(ts_ns=2, order_id=50, side=Side.ASK, qty=5)
        )
        empty = backend.apply_order_action(
            MarketOrderAction(ts_ns=3, order_id=51, side=Side.ASK, qty=5)
        )

        self.assertEqual(
            [normalize_fill(fill) for fill in partial],
            [
                {
                    "ts_ns": 2,
                    "order_id": 50,
                    "side": "ask",
                    "price": 100,
                    "qty": 3,
                    "maker": False,
                }
            ],
        )
        self.assertEqual(empty, [])

    def test_lifecycle_object_path_matches_python_reference(self):
        from trilobite_sim_cython.queue_backend import CythonReplayEngine

        config = QueueConfig(placement_ahead_fraction=0.5)
        market_events = [
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
            BookLevelEvent(ts_ns=2, side=Side.ASK, price=101, qty=10),
        ]
        order_actions = [
            LimitOrderAction(ts_ns=3, order_id=1, side=Side.BID, price=100, qty=5),
            ReduceOrderAction(ts_ns=4, order_id=1, qty=2),
            ReplaceOrderAction(
                ts_ns=5,
                order_id=1,
                side=Side.BID,
                price=99,
                qty=4,
            ),
            CancelOrderAction(ts_ns=6, order_id=1),
        ]

        python_backend = PythonReplayEngine(config)
        cython_backend = CythonReplayEngine(config)
        for event in market_events:
            python_backend.apply_market_event(event)
            cython_backend.apply_market_event(event)
        for action in order_actions:
            self.assertEqual(
                [normalize_fill(fill) for fill in cython_backend.apply_order_action(action)],
                [normalize_fill(fill) for fill in python_backend.apply_order_action(action)],
            )

        self.assertEqual(
            cython_backend.snapshot(Side.BID, 100),
            python_backend.snapshot(Side.BID, 100),
        )
        self.assertEqual(
            cython_backend.snapshot(Side.BID, 99),
            python_backend.snapshot(Side.BID, 99),
        )

    def test_lifecycle_batch_path_matches_python_reference(self):
        from trilobite_sim_cython.queue_backend import run_queue_replay_batches

        config = QueueConfig(placement_ahead_fraction=0.5)
        market_events = [
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
            BookLevelEvent(ts_ns=2, side=Side.BID, price=99, qty=8),
            TradeEvent(ts_ns=7, taker_side=Side.ASK, price=99, qty=12),
        ]
        order_actions = [
            LimitOrderAction(ts_ns=3, order_id=1, side=Side.BID, price=100, qty=5),
            ReduceOrderAction(ts_ns=4, order_id=1, qty=2),
            ReplaceOrderAction(
                ts_ns=5,
                order_id=1,
                side=Side.BID,
                price=99,
                qty=4,
            ),
        ]
        market_batch = market_events_to_cython_batch(market_events)
        action_batch = order_actions_to_cython_batch(order_actions)

        out = run_queue_replay_batches(
            market_batch.ts_ns,
            market_batch.kind,
            market_batch.side,
            market_batch.price,
            market_batch.qty,
            action_batch.ts_ns,
            action_batch.kind,
            action_batch.order_id,
            action_batch.side,
            action_batch.price,
            action_batch.qty,
            config.placement_ahead_fraction,
            config.optimistic_cancel_probability,
        )

        self.assertEqual(
            tuple(zip(*out)),
            reference_fill_rows(config, market_events, order_actions),
        )

    def test_typed_engine_object_path_matches_python_reference(self):
        from trilobite_sim_cython.queue_backend import CythonTypedReplayEngine

        config = QueueConfig(placement_ahead_fraction=0.5)
        market_events = [
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
            BookLevelEvent(ts_ns=2, side=Side.BID, price=99, qty=8),
            TradeEvent(ts_ns=7, taker_side=Side.ASK, price=99, qty=12),
        ]
        order_actions = [
            LimitOrderAction(ts_ns=3, order_id=1, side=Side.BID, price=100, qty=5),
            ReduceOrderAction(ts_ns=4, order_id=1, qty=2),
            ReplaceOrderAction(
                ts_ns=5,
                order_id=1,
                side=Side.BID,
                price=99,
                qty=4,
            ),
        ]

        python_backend = PythonReplayEngine(config)
        typed_backend = CythonTypedReplayEngine(config)
        python_fills = []
        typed_fills = []
        action_index = 0
        for event in market_events:
            while (
                action_index < len(order_actions)
                and order_actions[action_index].ts_ns < event.ts_ns
            ):
                python_fills.extend(
                    python_backend.apply_order_action(order_actions[action_index])
                )
                typed_fills.extend(
                    typed_backend.apply_order_action(order_actions[action_index])
                )
                action_index += 1
            python_fills.extend(python_backend.apply_market_event(event))
            typed_fills.extend(typed_backend.apply_market_event(event))

        self.assertEqual(
            [normalize_fill(fill) for fill in typed_fills],
            [normalize_fill(fill) for fill in python_fills],
        )
        self.assertEqual(
            typed_backend.snapshot(Side.BID, 99),
            python_backend.snapshot(Side.BID, 99),
        )

    def test_typed_batch_path_matches_python_reference(self):
        from trilobite_sim_cython.queue_backend import run_typed_queue_replay_batches

        config = QueueConfig(placement_ahead_fraction=0.5)
        market_events = [
            BookLevelEvent(ts_ns=1, side=Side.ASK, price=101, qty=5),
            BookLevelEvent(ts_ns=2, side=Side.ASK, price=102, qty=7),
            TradeEvent(ts_ns=7, taker_side=Side.BID, price=101, qty=6),
        ]
        order_actions = [
            LimitOrderAction(ts_ns=3, order_id=10, side=Side.ASK, price=101, qty=4),
            ReduceOrderAction(ts_ns=4, order_id=10, qty=1),
            MarketOrderAction(ts_ns=5, order_id=50, side=Side.BID, qty=8),
        ]
        market_batch = market_events_to_cython_batch(market_events)
        action_batch = order_actions_to_cython_batch(order_actions)

        out = run_typed_queue_replay_batches(
            market_batch.ts_ns,
            market_batch.kind,
            market_batch.side,
            market_batch.price,
            market_batch.qty,
            action_batch.ts_ns,
            action_batch.kind,
            action_batch.order_id,
            action_batch.side,
            action_batch.price,
            action_batch.qty,
            config.placement_ahead_fraction,
            config.optimistic_cancel_probability,
        )

        self.assertEqual(
            tuple(zip(*out)),
            reference_fill_rows(config, market_events, order_actions),
        )


def run_fixture(backend_factory, fixture):
    backend = backend_factory(parse_config(fixture))
    fills = []
    for step in fixture["steps"]:
        kind = step["kind"]
        if kind == "book":
            fills.extend(backend.apply_market_event(parse_book_event(step)))
        elif kind == "trade":
            fills.extend(backend.apply_market_event(parse_trade_event(step)))
        elif kind == "limit":
            fills.extend(backend.apply_order_action(parse_limit_action(step)))
        else:
            raise ValueError(f"unsupported step kind: {kind!r}")
    return [normalize_fill(fill) for fill in fills], backend


def parse_config(fixture):
    raw = fixture.get("config", {})
    return QueueConfig(
        placement_ahead_fraction=raw.get("placement_ahead_fraction", 1.0),
        optimistic_cancel_probability=raw.get(
            "optimistic_cancel_probability",
            0.0,
        ),
    )


def parse_book_event(step):
    return BookLevelEvent(
        ts_ns=step["ts_ns"],
        side=parse_side(step["side"]),
        price=step["price"],
        qty=step["qty"],
        action=parse_book_action(step.get("action", "set")),
    )


def parse_trade_event(step):
    return TradeEvent(
        ts_ns=step["ts_ns"],
        taker_side=parse_side(step["taker_side"]),
        price=step["price"],
        qty=step["qty"],
    )


def parse_limit_action(step):
    return LimitOrderAction(
        ts_ns=step["ts_ns"],
        order_id=step["order_id"],
        side=parse_side(step["side"]),
        price=step["price"],
        qty=step["qty"],
    )


def parse_side(value):
    if value == "bid":
        return Side.BID
    if value == "ask":
        return Side.ASK
    raise ValueError(f"unsupported side: {value!r}")


def parse_book_action(value):
    if value == "set":
        return BookAction.SET
    if value == "delete":
        return BookAction.DELETE
    raise ValueError(f"unsupported book action: {value!r}")


def normalize_fill(fill):
    return {
        "ts_ns": fill.ts_ns,
        "order_id": fill.order_id,
        "side": fill.side.value,
        "price": fill.price,
        "qty": fill.qty,
        "maker": fill.maker,
    }


def reference_fill_rows(config, market_events, order_actions):
    backend = PythonReplayEngine(config)
    fills = []
    action_index = 0
    for event in market_events:
        while (
            action_index < len(order_actions)
            and order_actions[action_index].ts_ns < event.ts_ns
        ):
            fills.extend(backend.apply_order_action(order_actions[action_index]))
            action_index += 1
        fills.extend(backend.apply_market_event(event))
    while action_index < len(order_actions):
        fills.extend(backend.apply_order_action(order_actions[action_index]))
        action_index += 1
    return tuple(
        (
            fill.ts_ns,
            fill.order_id,
            encode_side(fill.side),
            fill.price,
            fill.qty,
            1 if fill.maker else 0,
        )
        for fill in fills
    )


def fixture_market_events(fixture):
    events = []
    for step in fixture["steps"]:
        if step["kind"] == "book":
            events.append(parse_book_event(step))
        elif step["kind"] == "trade":
            events.append(parse_trade_event(step))
    return events


def fixture_order_actions(fixture):
    actions = []
    for step in fixture["steps"]:
        if step["kind"] == "limit":
            actions.append(parse_limit_action(step))
    return actions


def encode_side(side):
    if side is Side.BID:
        return SIDE_BID
    if side is Side.ASK:
        return SIDE_ASK
    raise ValueError(f"unsupported side: {side!r}")


if __name__ == "__main__":
    unittest.main()
