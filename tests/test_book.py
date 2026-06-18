import unittest
from types import SimpleNamespace

from trilobite_sim.book import BookLevelState, MarketReplayBook
from trilobite_sim.config import QueueConfig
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
    def test_queue_config_validation(self):
        with self.assertRaises(ValueError):
            QueueConfig(placement_ahead_fraction=-0.1)
        with self.assertRaises(ValueError):
            QueueConfig(optimistic_cancel_probability=1.1)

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
        self.assertIsNone(book.level(Side.BID, 100))
        self.assertIsNone(book.level(Side.BID, 999))

    def test_empty_and_zero_qty_book_sets_stay_empty(self):
        book = MarketReplayBook()

        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=0)
        )

        self.assertIsNone(book.best_bid())
        self.assertEqual(book.snapshot(Side.BID, 100), ())

    def test_empty_book_level_state_snapshot_is_empty(self):
        state = BookLevelState(side=Side.BID, price=100)

        self.assertEqual(state.snapshot(), ())

    def test_promoting_already_promoted_level_returns_existing_queue(self):
        state = BookLevelState(side=Side.BID, price=100, market_qty=2)
        queue = state.promote()

        self.assertIs(state.promote(), queue)
        self.assertEqual(state.market_qty, 0)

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

    def test_zero_qty_set_deletes_pure_level(self):
        book = MarketReplayBook()
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )

        book.apply_book_event(
            BookLevelEvent(ts_ns=2, side=Side.BID, price=100, qty=0)
        )

        self.assertIsNone(book.best_bid())
        self.assertEqual(book.snapshot(Side.BID, 100), ())

    def test_existing_pure_level_set_updates_quantity(self):
        book = MarketReplayBook()
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )

        book.apply_book_event(
            BookLevelEvent(ts_ns=2, side=Side.BID, price=100, qty=6)
        )

        self.assertEqual(book.snapshot(Side.BID, 100), (("market", 6, None),))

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

    def test_book_set_same_visible_qty_keeps_promoted_level_unchanged(self):
        book = MarketReplayBook(QueueConfig(placement_ahead_fraction=0.5))
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )
        book.apply_limit_order(
            LimitOrderAction(ts_ns=2, order_id=1, side=Side.BID, price=100, qty=3)
        )

        book.apply_book_event(
            BookLevelEvent(ts_ns=3, side=Side.BID, price=100, qty=10)
        )

        self.assertEqual(
            book.snapshot(Side.BID, 100),
            (("market", 5, None), ("us", 3, 1), ("market", 5, None)),
        )

    def test_book_set_decrease_removes_empty_promoted_level(self):
        book = MarketReplayBook(QueueConfig(placement_ahead_fraction=0.5))
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )
        book.apply_limit_order(
            LimitOrderAction(ts_ns=2, order_id=1, side=Side.BID, price=100, qty=3)
        )
        book.cancel_order(CancelOrderAction(ts_ns=3, order_id=1))

        book.apply_book_event(
            BookLevelEvent(ts_ns=4, side=Side.BID, price=100, qty=0)
        )

        self.assertEqual(book.snapshot(Side.BID, 100), ())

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

    def test_trade_missing_or_pure_level_deletes_when_exhausted(self):
        book = MarketReplayBook()

        self.assertEqual(
            book.apply_trade_event(
                TradeEvent(ts_ns=1, taker_side=Side.ASK, price=100, qty=1)
            ),
            [],
        )

        book.apply_book_event(
            BookLevelEvent(ts_ns=2, side=Side.BID, price=100, qty=3)
        )
        self.assertEqual(
            book.apply_trade_event(
                TradeEvent(ts_ns=3, taker_side=Side.ASK, price=100, qty=3)
            ),
            [],
        )
        self.assertEqual(book.snapshot(Side.BID, 100), ())

    def test_trade_pure_level_keeps_remaining_market_qty(self):
        book = MarketReplayBook()
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=3)
        )

        fills = book.apply_trade_event(
            TradeEvent(ts_ns=2, taker_side=Side.ASK, price=100, qty=1)
        )

        self.assertEqual(fills, [])
        self.assertEqual(book.snapshot(Side.BID, 100), (("market", 2, None),))

    def test_trade_consumes_promoted_level_and_removes_empty_price(self):
        book = MarketReplayBook(QueueConfig(placement_ahead_fraction=0.0))
        book.apply_limit_order(
            LimitOrderAction(ts_ns=1, order_id=1, side=Side.BID, price=100, qty=2)
        )

        fills = book.apply_trade_event(
            TradeEvent(ts_ns=2, taker_side=Side.ASK, price=100, qty=2)
        )

        self.assertEqual([(fill.order_id, fill.qty) for fill in fills], [(1, 2)])
        self.assertEqual(book.snapshot(Side.BID, 100), ())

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

    def test_market_order_against_empty_book_emits_no_fills(self):
        book = MarketReplayBook()

        fills = book.apply_market_order(
            MarketOrderAction(ts_ns=1, order_id=7, side=Side.BID, qty=6)
        )

        self.assertEqual(fills, [])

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

    def test_cancel_order_removes_empty_level(self):
        book = MarketReplayBook()
        book.apply_limit_order(
            LimitOrderAction(ts_ns=1, order_id=1, side=Side.ASK, price=101, qty=4)
        )

        self.assertTrue(book.cancel_order(CancelOrderAction(ts_ns=2, order_id=1)))
        self.assertEqual(book.snapshot(Side.ASK, 101), ())

    def test_lifecycle_actions_miss_missing_order(self):
        book = MarketReplayBook()
        book.apply_book_event(
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10)
        )

        self.assertFalse(book.cancel_order(CancelOrderAction(ts_ns=1, order_id=99)))
        self.assertEqual(
            book.reduce_order(ReduceOrderAction(ts_ns=2, order_id=99, qty=1)),
            0,
        )
        self.assertFalse(
            book.replace_order(
                ReplaceOrderAction(
                    ts_ns=3,
                    order_id=99,
                    side=Side.BID,
                    price=100,
                    qty=1,
                )
            )
        )

    def test_lifecycle_defensive_paths_ignore_unpromoted_state(self):
        book = MarketReplayBook()
        state = BookLevelState(side=Side.BID, price=100, market_qty=1)
        book._find_our_order = lambda order_id: (Side.BID, 100, state, 1)  # type: ignore[method-assign]

        self.assertFalse(book.cancel_order(CancelOrderAction(ts_ns=1, order_id=1)))
        self.assertEqual(book.reduce_order(ReduceOrderAction(ts_ns=2, order_id=1, qty=1)), 0)
        self.assertFalse(
            book.replace_order(
                ReplaceOrderAction(
                    ts_ns=3,
                    order_id=1,
                    side=Side.BID,
                    price=100,
                    qty=1,
                )
            )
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

    def test_reduce_order_removes_empty_level(self):
        book = MarketReplayBook()
        book.apply_limit_order(
            LimitOrderAction(ts_ns=1, order_id=1, side=Side.ASK, price=101, qty=5)
        )

        self.assertEqual(
            book.reduce_order(ReduceOrderAction(ts_ns=2, order_id=1, qty=5)),
            5,
        )
        self.assertEqual(book.snapshot(Side.ASK, 101), ())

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

    def test_replace_same_price_same_qty_keeps_priority_without_reduction(self):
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
                qty=5,
            )
        )

        self.assertTrue(replaced)
        self.assertEqual(
            book.snapshot(Side.BID, 100),
            (("market", 5, None), ("us", 5, 1), ("market", 5, None)),
        )

    def test_replace_same_price_defensive_zero_qty_removes_empty_level(self):
        book = MarketReplayBook()
        book.apply_limit_order(
            LimitOrderAction(ts_ns=1, order_id=1, side=Side.BID, price=100, qty=5)
        )

        replaced = book.replace_order(
            SimpleNamespace(
                ts_ns=2,
                order_id=1,
                side=Side.BID,
                price=100,
                qty=0,
            )
        )

        self.assertTrue(replaced)
        self.assertEqual(book.snapshot(Side.BID, 100), ())

    def test_replace_price_change_removes_empty_old_level(self):
        book = MarketReplayBook()
        book.apply_limit_order(
            LimitOrderAction(ts_ns=1, order_id=1, side=Side.BID, price=100, qty=5)
        )

        replaced = book.replace_order(
            ReplaceOrderAction(
                ts_ns=2,
                order_id=1,
                side=Side.BID,
                price=99,
                qty=4,
            )
        )

        self.assertTrue(replaced)
        self.assertEqual(book.snapshot(Side.BID, 100), ())
        self.assertEqual(book.snapshot(Side.BID, 99), (("us", 4, 1),))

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

    def test_market_order_discards_stale_zero_qty_level(self):
        book = MarketReplayBook()
        book._asks[101] = BookLevelState(side=Side.ASK, price=101, market_qty=0)
        prices = iter((101, None))
        book._best_price = lambda side: next(prices)  # type: ignore[method-assign]

        fills = book.apply_market_order(
            MarketOrderAction(ts_ns=1, order_id=7, side=Side.BID, qty=1)
        )

        self.assertEqual(fills, [])
        self.assertEqual(book.snapshot(Side.ASK, 101), ())


if __name__ == "__main__":
    unittest.main()
