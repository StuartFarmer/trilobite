import unittest

from trilobite_sim.book import MarketReplayBook, QueueConfig
from trilobite_sim.events import (
    BookAction,
    BookLevelEvent,
    CancelOrderAction,
    LimitOrderAction,
    MarketOrderAction,
    ReduceOrderAction,
    ReplaceOrderAction,
    Side,
    TradeEvent,
)


class MarketReplayBookTests(unittest.TestCase):
    def test_apply_book_set_and_best_quote(self):
        book = MarketReplayBook()

        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=99, qty=20)
        )
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.ASK, price=101, qty=15)
        )
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.ASK, price=102, qty=25)
        )

        self.assertEqual(book.best_bid(), 100)
        self.assertEqual(book.best_ask(), 101)
        self.assertEqual(book.snapshot(Side.BID, 100), (("market", 10, None),))

    def test_apply_book_delete(self):
        book = MarketReplayBook()
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )

        book.apply_book_event(
            BookLevelEvent(
                ts_ns=2,
                side=Side.BID,
                price=100,
                qty=0,
                action=BookAction.DELETE,
            )
        )

        self.assertIsNone(book.best_bid())
        self.assertEqual(book.snapshot(Side.BID, 100), ())

    def test_book_set_increase_appends_market_liquidity(self):
        book = MarketReplayBook(
            QueueConfig(placement_ahead_fraction=0.5)
        )
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )
        book.apply_limit_order(
            LimitOrderAction(
                ts_ns=2,
                order_id=1,
                side=Side.BID,
                price=100,
                qty=3,
            )
        )

        book.apply_book_event(
            BookLevelEvent(ts_ns=3, side=Side.BID, price=100, qty=15)
        )

        self.assertEqual(
            book.snapshot(Side.BID, 100),
            (
                ("market", 5, None),
                ("us", 3, 1),
                ("market", 5, None),
                ("market", 5, None),
            ),
        )

    def test_book_set_decrease_uses_cancel_probability(self):
        book = MarketReplayBook(
            QueueConfig(
                placement_ahead_fraction=0.5,
                optimistic_cancel_probability=1.0,
            )
        )
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )
        book.apply_limit_order(
            LimitOrderAction(
                ts_ns=2,
                order_id=1,
                side=Side.BID,
                price=100,
                qty=3,
            )
        )

        book.apply_book_event(
            BookLevelEvent(ts_ns=3, side=Side.BID, price=100, qty=6)
        )

        self.assertEqual(
            book.snapshot(Side.BID, 100),
            (
                ("market", 1, None),
                ("us", 3, 1),
                ("market", 5, None),
            ),
        )

    def test_trade_routes_to_bid_queue_for_sell_taker(self):
        book = MarketReplayBook(QueueConfig(placement_ahead_fraction=0.5))
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )
        book.apply_limit_order(
            LimitOrderAction(
                ts_ns=2,
                order_id=1,
                side=Side.BID,
                price=100,
                qty=3,
            )
        )

        fills = book.apply_trade_event(
            TradeEvent(ts_ns=3, taker_side=Side.ASK, price=100, qty=7)
        )

        self.assertEqual([(fill.order_id, fill.qty) for fill in fills], [(1, 2)])
        self.assertEqual(
            book.snapshot(Side.BID, 100),
            (
                ("us", 1, 1),
                ("market", 5, None),
            ),
        )

    def test_trade_routes_to_ask_queue_for_buy_taker(self):
        book = MarketReplayBook(QueueConfig(placement_ahead_fraction=0.0))
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.ASK, price=101, qty=10)
        )
        book.apply_limit_order(
            LimitOrderAction(
                ts_ns=2,
                order_id=1,
                side=Side.ASK,
                price=101,
                qty=3,
            )
        )

        fills = book.apply_trade_event(
            TradeEvent(ts_ns=3, taker_side=Side.BID, price=101, qty=2)
        )

        self.assertEqual([(fill.order_id, fill.qty) for fill in fills], [(1, 2)])
        self.assertEqual(
            book.snapshot(Side.ASK, 101),
            (
                ("us", 1, 1),
                ("market", 10, None),
            ),
        )

    def test_market_buy_consumes_best_asks_as_taker(self):
        book = MarketReplayBook()
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.ASK, price=101, qty=4)
        )
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.ASK, price=102, qty=5)
        )

        fills = book.apply_market_order(
            MarketOrderAction(ts_ns=2, order_id=7, side=Side.BID, qty=6)
        )

        self.assertEqual(
            [
                (fill.order_id, fill.side, fill.price, fill.qty, fill.maker)
                for fill in fills
            ],
            [
                (7, Side.BID, 101, 4, False),
                (7, Side.BID, 102, 2, False),
            ],
        )
        self.assertEqual(book.snapshot(Side.ASK, 101), ())
        self.assertEqual(book.snapshot(Side.ASK, 102), (("market", 3, None),))

    def test_market_sell_can_hit_our_resting_bid(self):
        book = MarketReplayBook(QueueConfig(placement_ahead_fraction=0.0))
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=5)
        )
        book.apply_limit_order(
            LimitOrderAction(
                ts_ns=2,
                order_id=1,
                side=Side.BID,
                price=100,
                qty=3,
            )
        )

        fills = book.apply_market_order(
            MarketOrderAction(ts_ns=3, order_id=2, side=Side.ASK, qty=2)
        )

        self.assertEqual(
            [
                (fill.order_id, fill.side, fill.price, fill.qty, fill.maker)
                for fill in fills
            ],
            [
                (2, Side.ASK, 100, 2, False),
                (1, Side.BID, 100, 2, True),
            ],
        )
        self.assertEqual(
            book.snapshot(Side.BID, 100),
            (
                ("us", 1, 1),
                ("market", 5, None),
            ),
        )

    def test_cancel_order_removes_our_resting_chunk(self):
        book = MarketReplayBook(QueueConfig(placement_ahead_fraction=0.5))
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )
        book.apply_limit_order(
            LimitOrderAction(ts_ns=2, order_id=1, side=Side.BID, price=100, qty=4)
        )

        self.assertTrue(book.cancel_order(CancelOrderAction(ts_ns=3, order_id=1)))
        self.assertFalse(book.cancel_order(CancelOrderAction(ts_ns=4, order_id=1)))
        self.assertEqual(
            book.snapshot(Side.BID, 100),
            (("market", 5, None), ("market", 5, None)),
        )

    def test_reduce_order_keeps_queue_position(self):
        book = MarketReplayBook(QueueConfig(placement_ahead_fraction=0.5))
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.ASK, price=101, qty=10)
        )
        book.apply_limit_order(
            LimitOrderAction(ts_ns=2, order_id=1, side=Side.ASK, price=101, qty=5)
        )

        reduced = book.reduce_order(ReduceOrderAction(ts_ns=3, order_id=1, qty=2))

        self.assertEqual(reduced, 2)
        self.assertEqual(
            book.snapshot(Side.ASK, 101),
            (("market", 5, None), ("us", 3, 1), ("market", 5, None)),
        )

    def test_replace_same_price_reduce_keeps_priority(self):
        book = MarketReplayBook(QueueConfig(placement_ahead_fraction=0.5))
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )
        book.apply_limit_order(
            LimitOrderAction(ts_ns=2, order_id=1, side=Side.BID, price=100, qty=5)
        )

        replaced = book.replace_order(
            ReplaceOrderAction(
                ts_ns=3,
                order_id=1,
                side=Side.BID,
                price=100,
                qty=3,
            )
        )

        self.assertTrue(replaced)
        self.assertEqual(
            book.snapshot(Side.BID, 100),
            (("market", 5, None), ("us", 3, 1), ("market", 5, None)),
        )

    def test_replace_price_change_loses_priority(self):
        book = MarketReplayBook(QueueConfig(placement_ahead_fraction=1.0))
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )
        book.apply_book_event(
            BookLevelEvent(ts_ns=2, side=Side.BID, price=99, qty=8)
        )
        book.apply_limit_order(
            LimitOrderAction(ts_ns=3, order_id=1, side=Side.BID, price=100, qty=5)
        )

        replaced = book.replace_order(
            ReplaceOrderAction(
                ts_ns=4,
                order_id=1,
                side=Side.BID,
                price=99,
                qty=4,
            )
        )

        self.assertTrue(replaced)
        self.assertEqual(book.snapshot(Side.BID, 100), (("market", 10, None),))
        self.assertEqual(
            book.snapshot(Side.BID, 99),
            (("market", 8, None), ("us", 4, 1)),
        )


if __name__ == "__main__":
    unittest.main()
