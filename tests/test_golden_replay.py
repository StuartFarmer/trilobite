import json
import unittest
from pathlib import Path

from trilobite_sim.config import QueueConfig
from trilobite_sim.engine import create_replay_engine
from trilobite_sim.events import (
    BookAction,
    BookLevelEvent,
    LimitOrderAction,
    Side,
    TradeEvent,
)


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "golden_replay"


class GoldenReplayTests(unittest.TestCase):
    def test_golden_replay_fixtures(self):
        fixture_paths = sorted(FIXTURE_DIR.glob("*.json"))
        self.assertGreater(len(fixture_paths), 0)

        for fixture_path in fixture_paths:
            with self.subTest(fixture=fixture_path.name):
                fixture = json.loads(fixture_path.read_text())
                fills, book = run_fixture(fixture)

                self.assertEqual(
                    [normalize_fill(fill) for fill in fills],
                    fixture["expected_fills"],
                )
                for expected_snapshot in fixture["expected_snapshots"]:
                    side = parse_side(expected_snapshot["side"])
                    actual = book.snapshot(side, expected_snapshot["price"])
                    self.assertEqual(
                        [list(chunk) for chunk in actual],
                        expected_snapshot["chunks"],
                    )


def run_fixture(fixture):
    config = fixture.get("config", {})
    engine = create_replay_engine(
        "cython",
        QueueConfig(
            placement_ahead_fraction=config.get("placement_ahead_fraction", 1.0),
            optimistic_cancel_probability=config.get(
                "optimistic_cancel_probability",
                0.0,
            ),
        ),
    )
    fills = []
    for step in fixture["steps"]:
        kind = step["kind"]
        if kind == "book":
            engine.apply_market_event(parse_book_event(step))
        elif kind == "trade":
            fills.extend(engine.apply_market_event(parse_trade_event(step)))
        elif kind == "limit":
            engine.apply_order_action(parse_limit_action(step))
        else:
            raise ValueError(f"unsupported step kind: {kind!r}")
    return fills, engine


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


if __name__ == "__main__":
    unittest.main()
