import importlib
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
from trilobite_sim.engine import PythonReplayEngine
from trilobite_sim.events import (
    BookAction,
    BookLevelEvent,
    LimitOrderAction,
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
    def test_backend_exposes_replay_engine_contract(self):
        from trilobite_sim_cython.queue_backend import CythonReplayEngine

        backend = CythonReplayEngine(QueueConfig())

        self.assertTrue(callable(backend.apply_market_event))
        self.assertTrue(callable(backend.apply_order_action))
        self.assertTrue(callable(backend.snapshot))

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
