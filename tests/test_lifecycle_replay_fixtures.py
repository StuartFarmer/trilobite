import importlib.util
import json
import unittest
from pathlib import Path

from trilobite_sim.config import QueueConfig
from trilobite_sim.engine import create_replay_engine
from trilobite_sim.events import (
    BookAction,
    BookLevelEvent,
    CancelOrderAction,
    LimitOrderAction,
    ReduceOrderAction,
    ReplaceOrderAction,
    Side,
    TradeEvent,
)


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "lifecycle_replay"

try:
    queue_backend_spec = importlib.util.find_spec(
        "trilobite_sim_cython.queue_backend"
    )
except ModuleNotFoundError:
    queue_backend_spec = None


class LifecycleReplayFixtureTests(unittest.TestCase):
    def test_typed_cython_lifecycle_fixtures(self):
        for fixture_path in sorted(FIXTURE_DIR.glob("*.json")):
            fixture = json.loads(fixture_path.read_text())
            with self.subTest(fixture=fixture_path.name):
                fills, backend = run_fixture(
                    lambda config: create_replay_engine("cython", config),
                    fixture,
                )

                self.assertEqual(fills, fixture["expected_fills"])
                assert_expected_snapshots(self, backend, fixture)

    @unittest.skipIf(
        queue_backend_spec is None,
        "Cython queue backend extension is not built",
    )
    def test_cython_lifecycle_fixtures(self):
        from trilobite_sim_cython.queue_backend import CythonTypedReplayEngine

        for fixture_path in sorted(FIXTURE_DIR.glob("*.json")):
            fixture = json.loads(fixture_path.read_text())
            for backend_factory in (CythonTypedReplayEngine,):
                with self.subTest(
                    fixture=fixture_path.name,
                    backend=backend_factory.__name__,
                ):
                    fills, backend = run_fixture(backend_factory, fixture)

                    self.assertEqual(fills, fixture["expected_fills"])
                    assert_expected_snapshots(self, backend, fixture)


def run_fixture(backend_factory, fixture):
    backend = backend_factory(parse_config(fixture))
    fills = []
    for step in fixture["steps"]:
        kind = step["kind"]
        if kind == "book":
            fills.extend(backend.apply_market_event(parse_book_event(step)))
        elif kind == "trade":
            fills.extend(backend.apply_market_event(parse_trade_event(step)))
        else:
            fills.extend(backend.apply_order_action(parse_order_action(step)))
    return [normalize_fill(fill) for fill in fills], backend


def assert_expected_snapshots(testcase, backend, fixture):
    for expected_snapshot in fixture["expected_snapshots"]:
        testcase.assertEqual(
            [list(chunk) for chunk in backend.snapshot(
                parse_side(expected_snapshot["side"]),
                expected_snapshot["price"],
            )],
            expected_snapshot["chunks"],
        )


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


def parse_order_action(step):
    kind = step["kind"]
    if kind == "limit":
        return LimitOrderAction(
            ts_ns=step["ts_ns"],
            order_id=step["order_id"],
            side=parse_side(step["side"]),
            price=step["price"],
            qty=step["qty"],
        )
    if kind == "cancel":
        return CancelOrderAction(ts_ns=step["ts_ns"], order_id=step["order_id"])
    if kind == "reduce":
        return ReduceOrderAction(
            ts_ns=step["ts_ns"],
            order_id=step["order_id"],
            qty=step["qty"],
        )
    if kind == "replace":
        return ReplaceOrderAction(
            ts_ns=step["ts_ns"],
            order_id=step["order_id"],
            side=parse_side(step["side"]),
            price=step["price"],
            qty=step["qty"],
        )
    raise ValueError(f"unsupported order action kind: {kind!r}")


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


if __name__ == "__main__":
    unittest.main()
