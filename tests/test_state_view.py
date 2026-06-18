import unittest

from trilobite_sim.events import Side
from trilobite_sim.state_view import EngineStateView, MarketStateView


class StateViewTests(unittest.TestCase):
    def test_state_view_contract_imports(self):
        view = EngineStateView(FakeReplayBackend())

        self.assertIsInstance(view, MarketStateView)

    def test_empty_state_view_defaults(self):
        view = EngineStateView(EmptyReplayBackend())

        self.assertIsNone(view.best_bid())
        self.assertIsNone(view.best_ask())
        self.assertEqual(view.level_qty(Side.BID, 100), 0)
        self.assertEqual(view.snapshot_level("ask", 101), ())
        self.assertEqual(view.open_orders(), ())
        self.assertIsNone(view.order(1))
        self.assertEqual(view.position(), 0)
        self.assertEqual(view.realized_pnl(), 0)

    def test_engine_state_view_best_quotes_and_snapshots(self):
        view = EngineStateView(FakeReplayBackend())

        self.assertEqual(view.best_bid(), 100)
        self.assertEqual(view.best_ask(), 101)
        self.assertEqual(view.level_qty("bid", 100), 3)
        self.assertEqual(
            view.snapshot_level(Side.BID, 100),
            (("market", 3, None),),
        )

    def test_engine_state_view_exposes_normalized_order_state(self):
        view = EngineStateView(FakeReplayBackendWithOrders())

        self.assertEqual(
            view.order(10),
            (10, "bid", 100, 5, 3, 1, "partial"),
        )
        self.assertEqual(
            view.order(20),
            (20, "ask", 101, 2, 2, 2, "cancelled"),
        )
        self.assertEqual(
            view.open_orders(),
            ((10, "bid", 100, 5, 3, 1, "partial"),),
        )

    def test_engine_state_view_preserves_unrecognized_order_shape(self):
        view = EngineStateView(FakeReplayBackendWithOpaqueOrder())

        self.assertEqual(view.order(10), {"order_id": 10})

    def test_state_view_has_no_public_mutating_book_methods(self):
        view = EngineStateView(FakeReplayBackend())

        self.assertFalse(hasattr(view, "apply_book_event"))
        self.assertFalse(hasattr(view, "apply_limit_order"))
        self.assertFalse(hasattr(view, "apply_market_order"))

    def test_state_view_rejects_bad_side_and_order_id(self):
        view = EngineStateView(FakeReplayBackend())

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

    def snapshot_order(self, order_id):
        return None

    def snapshot_orders(self):
        return ()


class FakeReplayBackendWithOrders(FakeReplayBackend):
    def snapshot_order(self, order_id):
        if order_id == 10:
            return (10, 1, 100, 5, 3, 1, 2)
        if order_id == 20:
            return (20, 2, 101, 2, 2, 2, 4)
        return None

    def snapshot_orders(self):
        return (
            (10, 1, 100, 5, 3, 1, 2),
            (20, 2, 101, 2, 2, 2, 4),
        )


class FakeReplayBackendWithOpaqueOrder(FakeReplayBackend):
    def snapshot_order(self, order_id):
        return {"order_id": order_id}


class EmptyReplayBackend:
    def best_bid(self):
        return None

    def best_ask(self):
        return None

    def snapshot(self, side, price):
        return ()


if __name__ == "__main__":
    unittest.main()
