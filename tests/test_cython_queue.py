import importlib.util
import unittest

from trilobite_sim.events import Side


try:
    queue_backend_spec = importlib.util.find_spec(
        "trilobite_sim_cython.queue_backend"
    )
except ModuleNotFoundError:
    queue_backend_spec = None


@unittest.skipIf(
    queue_backend_spec is None,
    "Cython queue backend extension is not built",
)
class CythonQueueMechanicsTests(unittest.TestCase):
    def test_price_level_queue_validation(self):
        with self.assertRaises(ValueError):
            self.level(side=Side.BID, price=0, market_qty=0)
        with self.assertRaises(ValueError):
            self.level(side=Side.BID, price=100, market_qty=-1)

    def test_insert_splits_market_chunk(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)

        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.75)

        self.assertEqual(
            level.snapshot(),
            (
                ("market", 75, None),
                ("us", 5, 1),
                ("market", 25, None),
            ),
        )

    def test_insert_at_front_when_fraction_zero(self):
        level = self.level(side=Side.ASK, price=101, market_qty=100)

        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.0)

        self.assertEqual(
            level.snapshot(),
            (
                ("us", 5, 1),
                ("market", 100, None),
            ),
        )

    def test_insert_at_back_when_fraction_one(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)

        level.insert_our_order(order_id=1, qty=5, ahead_fraction=1.0)

        self.assertEqual(
            level.snapshot(),
            (
                ("market", 100, None),
                ("us", 5, 1),
            ),
        )

    def test_market_add_appends_behind(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.75)

        level.append_market(10)

        self.assertEqual(
            level.snapshot(),
            (
                ("market", 75, None),
                ("us", 5, 1),
                ("market", 25, None),
                ("market", 10, None),
            ),
        )

    def test_market_add_merges_when_only_market_chunk_exists(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)

        level.append_market(10)

        self.assertEqual(level.snapshot(), (("market", 110, None),))

    def test_market_add_rejects_non_positive_qty(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)

        with self.assertRaises(ValueError):
            level.append_market(0)

    def test_insert_rejects_invalid_ahead_fraction(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)

        with self.assertRaises(ValueError):
            level.insert_our_order(order_id=1, qty=1, ahead_fraction=-0.1)

    def test_pessimistic_reduce_behind_first(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.75)
        level.append_market(10)

        unfilled_reduction = level.reduce_market(
            30,
            optimistic_cancel_probability=0.0,
        )

        self.assertEqual(unfilled_reduction, 0)
        self.assertEqual(
            level.snapshot(),
            (
                ("market", 75, None),
                ("us", 5, 1),
                ("market", 5, None),
            ),
        )

    def test_pessimistic_reduce_uses_ahead_after_behind_exhausted(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.75)

        unfilled_reduction = level.reduce_market(
            50,
            optimistic_cancel_probability=0.0,
        )

        self.assertEqual(unfilled_reduction, 0)
        self.assertEqual(
            level.snapshot(),
            (
                ("market", 50, None),
                ("us", 5, 1),
            ),
        )

    def test_optimistic_reduce_ahead_first(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.75)
        level.append_market(10)

        unfilled_reduction = level.reduce_market(
            30,
            optimistic_cancel_probability=1.0,
        )

        self.assertEqual(unfilled_reduction, 0)
        self.assertEqual(
            level.snapshot(),
            (
                ("market", 45, None),
                ("us", 5, 1),
                ("market", 25, None),
                ("market", 10, None),
            ),
        )

    def test_optimistic_reduce_uses_behind_after_ahead_exhausted(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.75)

        unfilled_reduction = level.reduce_market(
            90,
            optimistic_cancel_probability=1.0,
        )

        self.assertEqual(unfilled_reduction, 0)
        self.assertEqual(
            level.snapshot(),
            (
                ("us", 5, 1),
                ("market", 10, None),
            ),
        )

    def test_reduce_never_deletes_our_order(self):
        level = self.level(side=Side.BID, price=100, market_qty=10)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.5)

        unfilled_reduction = level.reduce_market(
            100,
            optimistic_cancel_probability=1.0,
        )

        self.assertEqual(unfilled_reduction, 90)
        self.assertEqual(level.snapshot(), (("us", 5, 1),))

    def test_probability_reduce_splits_front_and_back(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.75)
        level.append_market(20)

        unfilled_reduction = level.reduce_market(
            40,
            optimistic_cancel_probability=0.25,
        )

        self.assertEqual(unfilled_reduction, 0)
        self.assertEqual(
            level.snapshot(),
            (
                ("market", 65, None),
                ("us", 5, 1),
                ("market", 15, None),
            ),
        )

    def test_reduce_market_validation_and_zero_noop(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)

        with self.assertRaises(ValueError):
            level.reduce_market(-1, optimistic_cancel_probability=0.0)
        with self.assertRaises(ValueError):
            level.reduce_market(1, optimistic_cancel_probability=-0.1)
        with self.assertRaises(ValueError):
            level.reduce_market(1, optimistic_cancel_probability=1.1)
        self.assertEqual(level.reduce_market(0, optimistic_cancel_probability=0.0), 0)
        self.assertEqual(level.snapshot(), (("market", 100, None),))

    def test_trade_consumes_front_and_partially_fills_us(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.75)

        fills = level.consume_trade(qty=78, ts_ns=1_000)

        self.assertEqual(
            [
                (
                    fill.ts_ns,
                    fill.order_id,
                    fill.side,
                    fill.price,
                    fill.qty,
                    fill.maker,
                )
                for fill in fills
            ],
            [(1_000, 1, Side.BID, 100, 3, True)],
        )
        self.assertEqual(
            level.snapshot(),
            (
                ("us", 2, 1),
                ("market", 25, None),
            ),
        )

    def test_trade_fills_multiple_our_orders_in_order(self):
        level = self.level(side=Side.ASK, price=101, market_qty=20)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.5)
        level.insert_our_order(order_id=2, qty=7, ahead_fraction=1.0)

        fills = level.consume_trade(qty=32, ts_ns=2_000)

        self.assertEqual(
            [(fill.order_id, fill.qty) for fill in fills],
            [(1, 5), (2, 7)],
        )
        self.assertEqual(level.snapshot(), ())

    def test_visible_market_qty_excludes_our_orders(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.75)

        self.assertEqual(level.visible_market_qty(), 100)
        self.assertEqual(level.our_qty(), 5)

    def test_cancel_our_order_removes_matching_chunk(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.5)

        self.assertTrue(level.has_our_order(1))
        self.assertEqual(level.cancel_our_order(1), 5)
        self.assertFalse(level.has_our_order(1))
        self.assertEqual(level.our_qty(), 0)
        self.assertEqual(
            level.snapshot(),
            (("market", 50, None), ("market", 50, None)),
        )

    def test_reduce_our_order_keeps_position(self):
        level = self.level(side=Side.ASK, price=101, market_qty=100)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.5)

        self.assertEqual(level.reduce_our_order(1, 2), 2)
        self.assertEqual(level.our_order_qty(1), 3)
        self.assertEqual(
            level.snapshot(),
            (("market", 50, None), ("us", 3, 1), ("market", 50, None)),
        )

    def test_reduce_our_order_to_zero_removes_chunk(self):
        level = self.level(side=Side.ASK, price=101, market_qty=100)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.5)

        self.assertEqual(level.reduce_our_order(1, 99), 5)
        self.assertIsNone(level.our_order_qty(1))
        self.assertEqual(level.our_qty(), 0)

    def test_order_lookup_cancel_and_reduce_misses(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.75)

        self.assertTrue(level.has_our_order(1))
        self.assertFalse(level.has_our_order(2))
        self.assertEqual(level.cancel_our_order(2), 0)
        self.assertEqual(level.reduce_our_order(2, 1), 0)

    def test_reduce_our_order_rejects_non_positive_qty(self):
        level = self.level(side=Side.BID, price=100, market_qty=0)
        level.insert_our_order(order_id=1, qty=5, ahead_fraction=0.0)

        with self.assertRaises(ValueError):
            level.reduce_our_order(1, 0)

    def test_consume_trade_rejects_negative_qty(self):
        level = self.level(side=Side.BID, price=100, market_qty=100)

        with self.assertRaises(ValueError):
            level.consume_trade(qty=-1, ts_ns=1)

    def level(self, *, side, price, market_qty):
        from trilobite_sim_cython.queue_backend import CythonPriceLevelQueue

        return CythonPriceLevelQueue(
            side=side,
            price=price,
            market_qty=market_qty,
        )


if __name__ == "__main__":
    unittest.main()
