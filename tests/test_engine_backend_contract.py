import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from trilobite_sim.book import QueueConfig
from trilobite_sim.engine import (
    BackendUnavailableError,
    PythonReplayEngine,
    create_replay_engine,
)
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
    def test_create_replay_engine_returns_python_for_python_backend(self):
        backend = create_replay_engine("python", QueueConfig())

        self.assertIsInstance(backend, PythonReplayEngine)

    def test_create_replay_engine_rejects_unknown_backend(self):
        with self.assertRaisesRegex(ValueError, "unsupported replay backend"):
            create_replay_engine("rust")  # type: ignore[arg-type]

    def test_create_replay_engine_auto_prefers_cython_typed_when_available(self):
        fake_module = Mock()
        fake_module.CythonTypedReplayEngine = FakeCythonTypedReplayEngine

        with patch("trilobite_sim.engine.import_module", return_value=fake_module):
            backend = create_replay_engine(
                "auto",
                QueueConfig(placement_ahead_fraction=0.25),
            )

        self.assertIsInstance(backend, FakeCythonTypedReplayEngine)
        self.assertEqual(backend.config.placement_ahead_fraction, 0.25)

    def test_create_replay_engine_auto_falls_back_to_python_when_cython_missing(self):
        with patch("trilobite_sim.engine.import_module", side_effect=ImportError):
            backend = create_replay_engine("auto", QueueConfig())

        self.assertIsInstance(backend, PythonReplayEngine)

    def test_create_replay_engine_cython_raises_when_cython_missing(self):
        with patch("trilobite_sim.engine.import_module", side_effect=ImportError):
            with self.assertRaisesRegex(
                BackendUnavailableError,
                "Cython replay backend requested",
            ):
                create_replay_engine("cython", QueueConfig())

    def test_create_replay_engine_python_does_not_import_cython(self):
        with patch("trilobite_sim.engine.import_module") as import_module:
            backend = create_replay_engine("python", QueueConfig())

        self.assertIsInstance(backend, PythonReplayEngine)
        import_module.assert_not_called()

    def test_create_replay_engine_preserves_injected_backend(self):
        injected = PythonReplayEngine()

        backend = create_replay_engine(injected)

        self.assertIs(backend, injected)

    def test_python_backend_exposes_best_quotes(self):
        backend = PythonReplayEngine()
        backend.apply_market_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )
        backend.apply_market_event(
            BookLevelEvent(ts_ns=2, side=Side.ASK, price=101, qty=12)
        )

        self.assertEqual(backend.best_bid(), 100)
        self.assertEqual(backend.best_ask(), 101)

    def test_cython_like_backend_applies_canonical_market_events(self):
        fake = FakeCythonTypedReplayEngine(QueueConfig())
        event = BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)

        fills = fake.apply_event(event)

        self.assertEqual(fills, [])
        self.assertEqual(fake.market_events, [event])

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


class FakeCythonTypedReplayEngine:
    def __init__(self, config):
        self.config = config
        self.market_events = []

    def apply_market_event(self, event):
        self.market_events.append(event)
        return []

    def apply_event(self, event):
        return self.apply_market_event(event)

    def apply_order_action(self, action):
        return []

    def snapshot(self, side, price):
        return ()

    def best_bid(self):
        return None

    def best_ask(self):
        return None


if __name__ == "__main__":
    unittest.main()
