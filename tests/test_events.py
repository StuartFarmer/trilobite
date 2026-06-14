import unittest

from trilobite_sim.events import (
    BookAction,
    BookLevelEvent,
    CancelOrderAction,
    FillEvent,
    LimitOrderAction,
    MarketOrderAction,
    ReduceOrderAction,
    ReplaceOrderAction,
    Side,
    TradeEvent,
)


class EventShapeTests(unittest.TestCase):
    def test_book_level_event_shape(self):
        event = BookLevelEvent(
            ts_ns=10,
            side=Side.BID,
            price=100,
            qty=25,
            action=BookAction.SET,
            seq=7,
        )

        self.assertEqual(event.ts_ns, 10)
        self.assertEqual(event.side, Side.BID)
        self.assertEqual(event.price, 100)
        self.assertEqual(event.qty, 25)
        self.assertEqual(event.action, BookAction.SET)
        self.assertEqual(event.seq, 7)

    def test_delete_event_requires_zero_qty(self):
        with self.assertRaises(ValueError):
            BookLevelEvent(
                ts_ns=10,
                side=Side.ASK,
                price=100,
                qty=1,
                action=BookAction.DELETE,
            )

    def test_trade_event_shape(self):
        event = TradeEvent(
            ts_ns=11,
            taker_side=Side.ASK,
            price=99,
            qty=3,
            trade_id="abc",
        )

        self.assertEqual(event.taker_side, Side.ASK)
        self.assertEqual(event.price, 99)
        self.assertEqual(event.qty, 3)
        self.assertEqual(event.trade_id, "abc")

    def test_order_action_shape(self):
        limit = LimitOrderAction(
            ts_ns=12,
            order_id=1,
            side=Side.BID,
            price=98,
            qty=4,
        )
        market = MarketOrderAction(ts_ns=13, order_id=2, side=Side.ASK, qty=5)
        cancel = CancelOrderAction(ts_ns=14, order_id=1)
        reduce = ReduceOrderAction(ts_ns=15, order_id=1, qty=2)
        replace = ReplaceOrderAction(
            ts_ns=16,
            order_id=1,
            side=Side.ASK,
            price=101,
            qty=3,
        )

        self.assertEqual(limit.side, Side.BID)
        self.assertEqual(limit.price, 98)
        self.assertEqual(market.side, Side.ASK)
        self.assertEqual(market.qty, 5)
        self.assertEqual(cancel.order_id, 1)
        self.assertEqual(reduce.qty, 2)
        self.assertEqual(replace.price, 101)

    def test_fill_event_shape(self):
        fill = FillEvent(
            ts_ns=15,
            order_id=1,
            side=Side.BID,
            price=100,
            qty=2,
            maker=True,
        )

        self.assertTrue(fill.maker)
        self.assertEqual(fill.order_id, 1)
        self.assertEqual(fill.qty, 2)

    def test_integer_validation(self):
        with self.assertRaises(TypeError):
            LimitOrderAction(
                ts_ns=1.5,  # type: ignore[arg-type]
                order_id=1,
                side=Side.BID,
                price=100,
                qty=1,
            )
        with self.assertRaises(ValueError):
            TradeEvent(ts_ns=1, taker_side=Side.BID, price=100, qty=0)


if __name__ == "__main__":
    unittest.main()
