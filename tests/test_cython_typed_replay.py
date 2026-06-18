import importlib.util
import unittest
from array import array

from trilobite_sim.cython_events import (
    CythonEventBatch,
    market_events_to_cython_batch,
)
from trilobite_sim.cython_reference import run_quoteable_spread_reference
from trilobite_sim.events import BookLevelEvent, Side, TradeEvent


try:
    typed_replay_spec = importlib.util.find_spec("trilobite_sim_cython.typed_replay")
except ModuleNotFoundError:
    typed_replay_spec = None


def cython_rows(batch: CythonEventBatch, *, max_spread: int, order_qty: int):
    from trilobite_sim_cython.typed_replay import run_quoteable_spread_loop

    return tuple(
        zip(
            *run_quoteable_spread_loop(
                batch.ts_ns,
                batch.kind,
                batch.side,
                batch.price,
                batch.qty,
                max_spread,
                order_qty,
            )
        )
    )


@unittest.skipIf(
    typed_replay_spec is None,
    "Cython typed replay extension is not built",
)
class CythonTypedReplayTests(unittest.TestCase):
    def test_cython_loop_matches_python_reference(self):
        batch = market_events_to_cython_batch(
            [
                BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
                BookLevelEvent(ts_ns=2, side=Side.ASK, price=105, qty=10),
                BookLevelEvent(ts_ns=3, side=Side.ASK, price=101, qty=10),
                TradeEvent(ts_ns=4, taker_side=Side.ASK, price=100, qty=2),
                BookLevelEvent(ts_ns=5, side=Side.BID, price=102, qty=10),
            ]
        )

        reference = run_quoteable_spread_reference(
            batch,
            max_spread=2,
            order_qty=7,
        )

        self.assertEqual(
            cython_rows(batch, max_spread=2, order_qty=7),
            reference.rows(),
        )

    def test_cython_loop_is_deterministic(self):
        batch = market_events_to_cython_batch(
            [
                BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
                BookLevelEvent(ts_ns=2, side=Side.ASK, price=101, qty=10),
            ]
        )

        first = cython_rows(batch, max_spread=2, order_qty=3)
        second = cython_rows(batch, max_spread=2, order_qty=3)

        self.assertEqual(first, second)

    def test_cython_loop_supports_empty_outputs(self):
        batch = market_events_to_cython_batch(
            [
                BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
                BookLevelEvent(ts_ns=2, side=Side.ASK, price=110, qty=10),
            ]
        )

        self.assertEqual(cython_rows(batch, max_spread=2, order_qty=3), ())

    def test_cython_loop_validates_lengths(self):
        from trilobite_sim_cython.typed_replay import run_quoteable_spread_loop

        with self.assertRaisesRegex(ValueError, "matching lengths"):
            run_quoteable_spread_loop(
                array("q", [1]),
                array("q"),
                array("q"),
                array("q"),
                array("q"),
                2,
                1,
            )

    def test_cython_loop_validates_parameters(self):
        batch = CythonEventBatch.empty()

        with self.assertRaisesRegex(ValueError, "max_spread"):
            cython_rows(batch, max_spread=-1, order_qty=1)
        with self.assertRaisesRegex(ValueError, "order_qty"):
            cython_rows(batch, max_spread=1, order_qty=0)


if __name__ == "__main__":
    unittest.main()
