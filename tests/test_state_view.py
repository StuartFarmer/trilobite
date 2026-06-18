import unittest

from trilobite_sim.book import MarketReplayBook, QueueConfig
from trilobite_sim.events import BookLevelEvent, LimitOrderAction, Side
from trilobite_sim.state_view import BookStateView, EngineStateView, MarketStateView


class StateViewTests(unittest.TestCase):
    def test_state_view_contract_imports(self):
        view = BookStateView(MarketReplayBook())

        self.assertIsInstance(view, MarketStateView)

    def test_empty_state_view_defaults(self):
        view = BookStateView(MarketReplayBook())

        self.assertIsNone(view.best_bid())
        self.assertIsNone(view.best_ask())
        self.assertEqual(view.level_qty(Side.BID, 100), 0)
        self.assertEqual(view.snapshot_level("ask", 101), ())
        self.assertEqual(view.open_orders(), ())
        self.assertIsNone(view.order(1))
        self.assertEqual(view.position(), 0)
        self.assertEqual(view.realized_pnl(), 0)

    def test_book_state_view_best_quotes_and_snapshots(self):
        book = MarketReplayBook(QueueConfig(placement_ahead_fraction=0.5))
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )
        book.apply_book_event(
            BookLevelEvent(ts_ns=2, side=Side.ASK, price=101, qty=12)
        )
        book.apply_limit_order(
            LimitOrderAction(
                ts_ns=3,
                order_id=1,
                side=Side.BID,
                price=100,
                qty=4,
            )
        )
        view = BookStateView(book)

        self.assertEqual(view.best_bid(), 100)
        self.assertEqual(view.best_ask(), 101)
        self.assertEqual(view.level_qty("bid", 100), 14)
        self.assertEqual(
            view.snapshot_level(Side.BID, 100),
            (("market", 5, None), ("us", 4, 1), ("market", 5, None)),
        )

    def test_state_view_has_no_public_mutating_book_methods(self):
        view = BookStateView(MarketReplayBook())

        self.assertFalse(hasattr(view, "apply_book_event"))
        self.assertFalse(hasattr(view, "apply_limit_order"))
        self.assertFalse(hasattr(view, "apply_market_order"))

    def test_state_view_rejects_bad_side_and_order_id(self):
        view = BookStateView(MarketReplayBook())

        with self.assertRaises(ValueError):
            view.snapshot_level("bad", 100)
        with self.assertRaises(ValueError):
            view.order(0)

    def test_engine_state_view_defaults_and_validation(self):
        view = EngineStateView(FakeReplayBackend())

        self.assertEqual(view.best_bid(), 100)
        self.assertEqual(view.best_ask(), 101)
        self.assertEqual(view.level_qty("bid", 100), 3)
        self.assertEqual(view.snapshot_level(Side.BID, 100), (("market", 3, None),))
        self.assertIsNone(view.order(1))
        self.assertEqual(view.open_orders(), ())
        self.assertEqual(view.position(), 0)
        self.assertEqual(view.realized_pnl(), 0)
        with self.assertRaises(ValueError):
            view.order(0)


class FakeReplayBackend:
    def best_bid(self):
        return 100

    def best_ask(self):
        return 101

    def snapshot(self, side, price):
        if side is Side.BID and price == 100:
            return (("market", 3, None),)
        return ()


if __name__ == "__main__":
    unittest.main()
