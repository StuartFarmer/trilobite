import csv
import json
import unittest
from pathlib import Path

from trilobite.adapters import (
    decimal_to_int,
    iter_order_book_file,
    iter_trade_file,
    parse_order_book_line,
    parse_trade_row,
    seconds_to_ns,
    event_ts,
)
from trilobite.events import BookAction, Side


DATA_ROOT = Path(__file__).resolve().parents[1] / "examples" / "data"


class AdapterTests(unittest.TestCase):
    def test_parse_book_snapshot_row(self):
        row = {
            "type": "snapshot",
            "ts": 1_000,
            "cts": 999,
            "data": {
                "seq": 7,
                "s": "BTCUSDT",
                "b": [["100.0", "1.5"]],
                "a": [["101.0", "2.0"]],
            },
        }

        events = parse_order_book_line(json.dumps(row))

        self.assertEqual(len(events), 2)
        self.assertEqual(events[0].ts_ns, 999_000_000)
        self.assertEqual(events[0].side, Side.BID)
        self.assertEqual(events[0].price, 1000)
        self.assertEqual(events[0].qty, 1_500_000)
        self.assertEqual(events[0].action, BookAction.SET)
        self.assertEqual(events[0].seq, 7)
        self.assertEqual(events[1].side, Side.ASK)
        self.assertEqual(events[1].price, 1010)
        self.assertEqual(events[1].qty, 2_000_000)

    def test_parse_book_delta_zero_as_delete(self):
        row = {
            "type": "delta",
            "ts": 1_000,
            "data": {
                "seq": 8,
                "s": "BTCUSDT",
                "b": [["100.0", "0"]],
                "a": [],
            },
        }

        events = parse_order_book_line(json.dumps(row))

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].action, BookAction.DELETE)
        self.assertEqual(events[0].qty, 0)

    def test_parse_trade_row(self):
        row = {
            "timestamp": "1770163200.0508",
            "symbol": "BTCUSDT",
            "side": "Buy",
            "size": "0.011",
            "price": "75723.20",
            "tickDirection": "PlusTick",
            "trdMatchID": "abc",
            "grossValue": "0",
            "homeNotional": "0.011",
            "foreignNotional": "832.9552",
            "RPI": "0",
        }

        event = parse_trade_row(row)

        self.assertEqual(event.ts_ns, 1_770_163_200_050_800_000)
        self.assertEqual(event.taker_side, Side.BID)
        self.assertEqual(event.price, 757_232)
        self.assertEqual(event.qty, 11_000)
        self.assertEqual(event.trade_id, "abc")

    def test_decimal_helpers(self):
        self.assertEqual(decimal_to_int("75723.20", 10), 757_232)
        self.assertEqual(decimal_to_int("0.001", 1_000_000), 1_000)
        self.assertEqual(seconds_to_ns("1.25"), 1_250_000_000)

    def test_decimal_helpers_reject_unrepresentable_values(self):
        with self.assertRaises(ValueError):
            decimal_to_int("1", 0)
        with self.assertRaises(ValueError):
            decimal_to_int("1.25", 10)
        with self.assertRaises(ValueError):
            seconds_to_ns("1.0000000001")

    def test_parse_trade_side_rejects_unknown_side(self):
        with self.assertRaises(ValueError):
            parse_trade_row(
                {
                    "timestamp": "1",
                    "side": "Hold",
                    "size": "1",
                    "price": "1",
                }
            )

    def test_iter_order_book_file_skips_blank_lines(self):
        path = Path("/tmp/trilobite_blank_order_book.jsonl")
        path.write_text(
            "\n"
            + json.dumps(
                {
                    "ts": 1,
                    "data": {
                        "seq": 1,
                        "b": [["100", "1"]],
                        "a": [],
                    },
                }
            )
            + "\n"
        )

        events = list(iter_order_book_file(path, price_scale=1, qty_scale=1))

        self.assertEqual(len(events), 1)
        self.assertEqual(event_ts(events[0]), 1_000_000)

    def test_sample_files_adapter_smoke(self):
        order_book_events = list(
            iter_order_book_file(DATA_ROOT / "order_book_example.jsonl")
        )
        trade_events = list(iter_trade_file(DATA_ROOT / "trades_example.csv"))

        self.assertGreater(len(order_book_events), 0)
        self.assertGreater(len(trade_events), 0)
        self.assertEqual(order_book_events[0].price, 757_110)
        self.assertEqual(order_book_events[0].qty, 492_000)
        self.assertEqual(trade_events[0].price, 757_231)
        self.assertEqual(trade_events[0].qty, 1_000)


if __name__ == "__main__":
    unittest.main()
