import unittest

from trilobite_sim.events import BookLevelEvent, Side, TradeEvent
from trilobite_sim.merge import merge_market_streams


def book(ts_ns, price):
    return BookLevelEvent(ts_ns=ts_ns, side=Side.BID, price=price, qty=10)


def trade(ts_ns, price):
    return TradeEvent(ts_ns=ts_ns, taker_side=Side.ASK, price=price, qty=1)


class MergeTests(unittest.TestCase):
    def test_merge_empty_streams(self):
        self.assertEqual(list(merge_market_streams()), [])
        self.assertEqual(list(merge_market_streams([], [])), [])

    def test_merge_non_overlapping_streams(self):
        first = [book(1, 100), book(2, 101)]
        second = [trade(3, 100), trade(4, 101)]

        merged = list(merge_market_streams(first, second))

        self.assertEqual(merged, [*first, *second])

    def test_merge_interleaved_streams(self):
        first = [book(1, 100), book(4, 101), book(6, 102)]
        second = [trade(2, 100), trade(3, 101), trade(5, 102)]

        merged = list(merge_market_streams(first, second))

        self.assertEqual([event.ts_ns for event in merged], [1, 2, 3, 4, 5, 6])
        self.assertEqual(merged, [first[0], second[0], second[1], first[1], second[2], first[2]])

    def test_merge_timestamp_ties_are_stable(self):
        first = [book(1, 100), book(2, 101)]
        second = [trade(1, 102), trade(2, 103)]
        third = [book(1, 104), book(2, 105)]

        merged = list(merge_market_streams(first, second, third))

        self.assertEqual(
            merged,
            [first[0], second[0], third[0], first[1], second[1], third[1]],
        )


if __name__ == "__main__":
    unittest.main()
