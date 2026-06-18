import importlib.util
import unittest

from trilobite_sim.book import MarketReplayBook
from trilobite_sim.cython_events import market_events_to_cython_batch
from trilobite_sim.events import BookAction, BookLevelEvent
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
class CythonTypedSideBookTests(unittest.TestCase):
    def test_bid_book_best_price_uses_highest_price(self):
        from trilobite_sim_cython.queue_backend import CythonTypedSideBook

        book = CythonTypedSideBook(Side.BID)
        book.set_level(100, 7)
        book.set_level(102, 3)
        book.set_level(101, 5)

        self.assertEqual(book.best_price(), 102)
        self.assertEqual(
            book.snapshot_levels(),
            ((102, 3), (101, 5), (100, 7)),
        )

    def test_ask_book_best_price_uses_lowest_price(self):
        from trilobite_sim_cython.queue_backend import CythonTypedSideBook

        book = CythonTypedSideBook(Side.ASK)
        book.set_level(103, 4)
        book.set_level(101, 6)
        book.set_level(102, 8)

        self.assertEqual(book.best_price(), 101)
        self.assertEqual(
            book.snapshot_levels(),
            ((101, 6), (102, 8), (103, 4)),
        )

    def test_set_zero_and_delete_remove_levels(self):
        from trilobite_sim_cython.queue_backend import CythonTypedSideBook

        book = CythonTypedSideBook(Side.BID)
        book.set_level(100, 10)
        book.set_level(101, 11)
        book.set_level(101, 0)
        book.delete_level(100)

        self.assertEqual(len(book), 0)
        self.assertIsNone(book.best_price())
        self.assertEqual(book.snapshot_levels(), ())

    def test_get_market_qty_missing_level_is_zero(self):
        from trilobite_sim_cython.queue_backend import CythonTypedSideBook

        book = CythonTypedSideBook(Side.ASK)
        book.set_level(101, 9)

        self.assertEqual(book.get_market_qty(101), 9)
        self.assertEqual(book.get_market_qty(102), 0)

    def test_validation_rejects_bad_price_and_qty(self):
        from trilobite_sim_cython.queue_backend import CythonTypedSideBook

        book = CythonTypedSideBook(Side.BID)

        with self.assertRaises(ValueError):
            book.set_level(0, 1)
        with self.assertRaises(ValueError):
            book.set_level(100, -1)
        with self.assertRaises(ValueError):
            book.delete_level(-1)


@unittest.skipIf(
    queue_backend_spec is None,
    "Cython queue backend extension is not built",
)
class CythonTypedBookTests(unittest.TestCase):
    def test_book_events_match_python_reference_snapshots(self):
        from trilobite_sim_cython.queue_backend import CythonTypedBook

        events = [
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
            BookLevelEvent(ts_ns=2, side=Side.BID, price=101, qty=5),
            BookLevelEvent(ts_ns=3, side=Side.ASK, price=103, qty=7),
            BookLevelEvent(ts_ns=4, side=Side.ASK, price=102, qty=9),
            BookLevelEvent(ts_ns=5, side=Side.BID, price=101, qty=0),
            BookLevelEvent(
                ts_ns=6,
                side=Side.ASK,
                price=102,
                qty=0,
                action=BookAction.DELETE,
            ),
        ]
        reference = MarketReplayBook()
        typed = CythonTypedBook()

        for event in events:
            reference.apply_book_event(event)
            typed.apply_book_event(event)

        self.assertEqual(reference.best_bid(), typed.best_bid())
        self.assertEqual(reference.best_ask(), typed.best_ask())
        self.assertEqual(typed.snapshot(Side.BID), ((100, 10),))
        self.assertEqual(typed.snapshot(Side.ASK), ((103, 7),))

    def test_book_best_prices_cover_deletion_and_reinsertion(self):
        from trilobite_sim_cython.queue_backend import CythonTypedBook

        typed = CythonTypedBook()
        typed.apply_book_values(SIDE_BID_VALUE, 100, 10)
        typed.apply_book_values(SIDE_BID_VALUE, 102, 12)
        typed.apply_book_values(SIDE_ASK_VALUE, 105, 11)
        typed.apply_book_values(SIDE_ASK_VALUE, 104, 13)

        self.assertEqual(typed.best_bid(), 102)
        self.assertEqual(typed.best_ask(), 104)

        typed.apply_book_values(SIDE_BID_VALUE, 102, 0, delete=True)
        typed.apply_book_values(SIDE_ASK_VALUE, 104, 0, delete=True)

        self.assertEqual(typed.best_bid(), 100)
        self.assertEqual(typed.best_ask(), 105)

        typed.apply_book_values(SIDE_BID_VALUE, 103, 1)
        typed.apply_book_values(SIDE_ASK_VALUE, 101, 1)

        self.assertEqual(typed.best_bid(), 103)
        self.assertEqual(typed.best_ask(), 101)

    def test_typed_book_batch_runner_returns_final_summary(self):
        from trilobite_sim_cython.queue_backend import run_typed_book_event_batches

        events = [
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
            BookLevelEvent(ts_ns=2, side=Side.BID, price=101, qty=5),
            BookLevelEvent(ts_ns=3, side=Side.ASK, price=102, qty=7),
            BookLevelEvent(ts_ns=4, side=Side.BID, price=101, qty=0),
        ]
        batch = market_events_to_cython_batch(events)

        self.assertEqual(
            run_typed_book_event_batches(
                batch.kind,
                batch.side,
                batch.price,
                batch.qty,
            ),
            (100, 102, 1, 1),
        )


SIDE_BID_VALUE = 1
SIDE_ASK_VALUE = 2


if __name__ == "__main__":
    unittest.main()
