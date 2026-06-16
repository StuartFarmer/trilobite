import unittest

from trilobite_sim.book import MarketReplayBook
from trilobite_sim.events import BookLevelEvent, Side
from trilobite_sim.strategy import NoopStrategy, OneShotLimitStrategy


class StrategyTests(unittest.TestCase):
    def test_noop_strategy_returns_none(self):
        strategy = NoopStrategy()
        event = BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        book = MarketReplayBook()

        self.assertIsNone(strategy.on_start(book))
        action = strategy.on_event(event, book)
        self.assertIsNone(strategy.on_stop(book))

        self.assertIsNone(action)

    def test_toy_strategy_emits_order_once(self):
        strategy = OneShotLimitStrategy(
            order_id=1,
            side=Side.BID,
            price=100,
            qty=3,
        )
        book = MarketReplayBook()
        first = BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        second = BookLevelEvent(ts_ns=2, side=Side.ASK, price=101, qty=10)

        self.assertIsNone(strategy.on_start(book))
        action = strategy.on_event(first, book)
        no_action = strategy.on_event(second, book)
        self.assertIsNone(strategy.on_stop(book))

        self.assertIsNotNone(action)
        assert action is not None
        self.assertEqual(action.ts_ns, 1)
        self.assertEqual(action.order_id, 1)
        self.assertEqual(action.side, Side.BID)
        self.assertEqual(action.price, 100)
        self.assertEqual(action.qty, 3)
        self.assertIsNone(no_action)


if __name__ == "__main__":
    unittest.main()
