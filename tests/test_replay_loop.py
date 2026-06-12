import unittest

from trilobite_sim.book import MarketReplayBook, QueueConfig
from trilobite_sim.events import BookLevelEvent, Side, TradeEvent
from trilobite_sim.replay import run_replay
from trilobite_sim.strategy import NoopStrategy, OneShotLimitStrategy


class ReplayLoopTests(unittest.TestCase):
    def test_replay_processes_market_then_strategy(self):
        book = MarketReplayBook(QueueConfig(placement_ahead_fraction=1.0))
        strategy = OneShotLimitStrategy(
            order_id=1,
            side=Side.BID,
            price=100,
            qty=3,
        )

        result = run_replay(
            [BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)],
            book=book,
            strategy=strategy,
        )

        self.assertEqual(len(result.actions), 1)
        self.assertEqual(
            book.snapshot(Side.BID, 100),
            (
                ("market", 10, None),
                ("us", 3, 1),
            ),
        )

    def test_resting_strategy_order_fills_later(self):
        book = MarketReplayBook(QueueConfig(placement_ahead_fraction=0.5))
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
            book=book,
            strategy=strategy,
        )

        self.assertEqual([(fill.order_id, fill.qty) for fill in result.fills], [(1, 2)])
        self.assertEqual(
            book.snapshot(Side.BID, 100),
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
            book=MarketReplayBook(),
            strategy=NoopStrategy(),
        )

        self.assertEqual(result.actions, [])
        self.assertEqual(result.fills, [])


if __name__ == "__main__":
    unittest.main()
