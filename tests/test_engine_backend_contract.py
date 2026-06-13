import importlib
import json
import unittest
from pathlib import Path

from trilobite_sim.book import QueueConfig
from trilobite_sim.engine import PythonReplayEngine
from trilobite_sim.events import (
    BookAction,
    BookLevelEvent,
    LimitOrderAction,
    MarketOrderAction,
    Side,
    TradeEvent,
)


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "golden_replay"


class EngineBackendContractTests(unittest.TestCase):
    def test_python_backend_matches_golden_fixtures(self):
        for fixture_path in golden_fixture_paths():
            with self.subTest(backend="python", fixture=fixture_path.name):
                fixture = load_fixture(fixture_path)
                fills, backend = run_fixture(PythonReplayEngine, fixture)

                self.assertEqual(fills, fixture["expected_fills"])
                assert_snapshots(self, backend, fixture)

    def test_python_backend_applies_market_order_actions(self):
        backend = PythonReplayEngine()
        backend.apply_market_event(
            BookLevelEvent(ts_ns=1, side=Side.ASK, price=101, qty=4)
        )
        backend.apply_market_event(
            BookLevelEvent(ts_ns=1, side=Side.ASK, price=102, qty=5)
        )

        fills = backend.apply_order_action(
            MarketOrderAction(ts_ns=2, order_id=7, side=Side.BID, qty=6)
        )

        self.assertEqual(
            [normalize_fill(fill) for fill in fills],
            [
                {
                    "ts_ns": 2,
                    "order_id": 7,
                    "side": "bid",
                    "price": 101,
                    "qty": 4,
                    "maker": False,
                },
                {
                    "ts_ns": 2,
                    "order_id": 7,
                    "side": "bid",
                    "price": 102,
                    "qty": 2,
                    "maker": False,
                },
            ],
        )
        self.assertEqual(backend.snapshot(Side.ASK, 101), ())
        self.assertEqual(backend.snapshot(Side.ASK, 102), (("market", 3, None),))

    def test_optional_compiled_backend_skip_or_match(self):
        try:
            module = importlib.import_module("trilobite_sim_compiled")
        except ImportError:
            self.skipTest("compiled backend is not available yet")

        backend_factory = getattr(module, "CompiledReplayEngine", None)
        if backend_factory is None:
            self.fail("trilobite_sim_compiled lacks CompiledReplayEngine")
        supported_fixture_names = set(
            getattr(backend_factory, "supported_fixture_names", lambda: [])()
        )
        self.assertGreater(
            len(supported_fixture_names),
            0,
            "compiled backend must advertise supported fixtures",
        )

        for fixture_path in golden_fixture_paths():
            with self.subTest(backend="compiled", fixture=fixture_path.name):
                fixture = load_fixture(fixture_path)
                if fixture["name"] not in supported_fixture_names:
                    self.skipTest(
                        f"compiled backend does not support {fixture['name']} yet"
                    )
                fills, backend = run_fixture(backend_factory, fixture)

                self.assertEqual(fills, fixture["expected_fills"])
                assert_snapshots(self, backend, fixture)


def golden_fixture_paths():
    paths = sorted(FIXTURE_DIR.glob("*.json"))
    if not paths:
        raise AssertionError("no golden replay fixtures found")
    return paths


def load_fixture(path):
    return json.loads(path.read_text())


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


def assert_snapshots(test_case, backend, fixture):
    for expected_snapshot in fixture["expected_snapshots"]:
        side = parse_side(expected_snapshot["side"])
        actual = backend.snapshot(side, expected_snapshot["price"])
        test_case.assertEqual(
            [list(chunk) for chunk in actual],
            expected_snapshot["chunks"],
        )


if __name__ == "__main__":
    unittest.main()
