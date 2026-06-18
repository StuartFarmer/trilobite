import importlib.util
import unittest

from trilobite_sim.cython_events import SIDE_BID, SIDE_ASK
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
class CythonOrderRegistryTests(unittest.TestCase):
    def test_accept_order_stores_typed_record(self):
        from trilobite_sim_cython.queue_backend import (
            ORDER_STATUS_OPEN,
            CythonOrderRegistry,
        )

        registry = CythonOrderRegistry()
        registry.accept_order(
            order_id=10,
            side=Side.BID,
            price=100,
            qty=5,
            accepted_ts_ns=123,
        )

        self.assertEqual(len(registry), 1)
        self.assertEqual(
            registry.snapshot_order(10),
            (10, SIDE_BID, 100, 5, 5, 123, ORDER_STATUS_OPEN),
        )

    def test_snapshot_orders_are_sorted_by_order_id(self):
        from trilobite_sim_cython.queue_backend import (
            ORDER_STATUS_OPEN,
            CythonOrderRegistry,
        )

        registry = CythonOrderRegistry()
        registry.accept_order(20, Side.ASK, 101, 2, 1)
        registry.accept_order(10, Side.BID, 100, 3, 1)

        self.assertEqual(
            registry.snapshot_orders(),
            (
                (10, SIDE_BID, 100, 3, 3, 1, ORDER_STATUS_OPEN),
                (20, SIDE_ASK, 101, 2, 2, 1, ORDER_STATUS_OPEN),
            ),
        )

    def test_duplicate_order_id_is_rejected(self):
        from trilobite_sim_cython.queue_backend import CythonOrderRegistry

        registry = CythonOrderRegistry()
        registry.accept_order(10, Side.BID, 100, 3, 1)

        with self.assertRaises(ValueError):
            registry.accept_order(10, Side.ASK, 101, 2, 2)

    def test_fill_updates_partial_and_filled_status(self):
        from trilobite_sim_cython.queue_backend import (
            ORDER_STATUS_FILLED,
            ORDER_STATUS_PARTIAL,
            CythonOrderRegistry,
        )

        registry = CythonOrderRegistry()
        registry.accept_order(10, Side.BID, 100, 5, 1)

        registry.apply_fill(10, 2)
        self.assertEqual(
            registry.snapshot_order(10),
            (10, SIDE_BID, 100, 5, 3, 1, ORDER_STATUS_PARTIAL),
        )

        registry.apply_fill(10, 3)
        self.assertEqual(
            registry.snapshot_order(10),
            (10, SIDE_BID, 100, 5, 0, 1, ORDER_STATUS_FILLED),
        )

    def test_cancel_marks_active_orders_and_blocks_later_fill(self):
        from trilobite_sim_cython.queue_backend import (
            ORDER_STATUS_CANCELLED,
            CythonOrderRegistry,
        )

        registry = CythonOrderRegistry()
        registry.accept_order(10, Side.ASK, 101, 5, 1)

        self.assertTrue(registry.cancel_order(10))
        self.assertEqual(
            registry.snapshot_order(10),
            (10, SIDE_ASK, 101, 5, 5, 1, ORDER_STATUS_CANCELLED),
        )
        self.assertFalse(registry.cancel_order(10))
        self.assertFalse(registry.cancel_order(99))

        with self.assertRaises(ValueError):
            registry.apply_fill(10, 1)

    def test_invalid_fill_is_rejected(self):
        from trilobite_sim_cython.queue_backend import CythonOrderRegistry

        registry = CythonOrderRegistry()
        registry.accept_order(10, Side.BID, 100, 2, 1)

        with self.assertRaises(ValueError):
            registry.apply_fill(10, 0)
        with self.assertRaises(ValueError):
            registry.apply_fill(10, 3)
        with self.assertRaises(KeyError):
            registry.apply_fill(99, 1)


if __name__ == "__main__":
    unittest.main()
