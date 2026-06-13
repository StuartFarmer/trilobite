import unittest
from array import array

from trilobite_sim.cython_events import (
    ACTION_LIMIT,
    CythonEventBatch,
    CythonOrderActionBatch,
    KIND_BOOK,
    KIND_TRADE,
    SIDE_ASK,
    SIDE_BID,
    decode_side,
    encode_side,
    market_events_to_cython_batch,
    order_actions_to_cython_batch,
)
from trilobite_sim.cython_reference import (
    ACTION_QUOTE_BID,
    run_quoteable_spread_reference,
)
from trilobite_sim.events import BookLevelEvent, LimitOrderAction, Side, TradeEvent


class CythonEventBatchTests(unittest.TestCase):
    def test_event_batch_rejects_mismatched_lengths(self):
        with self.assertRaisesRegex(ValueError, "matching lengths"):
            CythonEventBatch(
                ts_ns=array("q", [1]),
                kind=array("q"),
                side=array("q"),
                price=array("q"),
                qty=array("q"),
            )

    def test_event_batch_rejects_non_int_arrays(self):
        with self.assertRaisesRegex(TypeError, "array\\('q'\\)"):
            CythonEventBatch(
                ts_ns=array("i"),
                kind=array("q"),
                side=array("q"),
                price=array("q"),
                qty=array("q"),
            )

    def test_side_encoding_is_explicit(self):
        self.assertEqual(encode_side(Side.BID), SIDE_BID)
        self.assertEqual(encode_side(Side.ASK), SIDE_ASK)
        self.assertEqual(decode_side(SIDE_BID), Side.BID)
        self.assertEqual(decode_side(SIDE_ASK), Side.ASK)
        with self.assertRaisesRegex(ValueError, "unsupported encoded side"):
            decode_side(99)

    def test_adapter_converts_book_and_trade_events(self):
        batch = market_events_to_cython_batch(
            [
                BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
                TradeEvent(ts_ns=2, taker_side=Side.ASK, price=100, qty=3),
            ]
        )

        self.assertEqual(len(batch), 2)
        self.assertEqual(batch.ts_ns.tolist(), [1, 2])
        self.assertEqual(batch.kind.tolist(), [KIND_BOOK, KIND_TRADE])
        self.assertEqual(batch.side.tolist(), [SIDE_BID, SIDE_ASK])
        self.assertEqual(batch.price.tolist(), [100, 100])
        self.assertEqual(batch.qty.tolist(), [10, 3])

    def test_adapter_supports_empty_input(self):
        batch = market_events_to_cython_batch([])

        self.assertEqual(len(batch), 0)
        self.assertEqual(batch.ts_ns.tolist(), [])

    def test_adapter_rejects_unsupported_events(self):
        with self.assertRaisesRegex(TypeError, "unsupported market event"):
            market_events_to_cython_batch([object()])  # type: ignore[list-item]

    def test_order_action_batch_rejects_mismatched_lengths(self):
        with self.assertRaisesRegex(ValueError, "matching lengths"):
            CythonOrderActionBatch(
                ts_ns=array("q", [1]),
                kind=array("q"),
                order_id=array("q"),
                side=array("q"),
                price=array("q"),
                qty=array("q"),
            )

    def test_order_action_adapter_converts_limit_actions(self):
        batch = order_actions_to_cython_batch(
            [
                LimitOrderAction(
                    ts_ns=2,
                    order_id=10,
                    side=Side.BID,
                    price=100,
                    qty=5,
                )
            ]
        )

        self.assertEqual(len(batch), 1)
        self.assertEqual(batch.ts_ns.tolist(), [2])
        self.assertEqual(batch.kind.tolist(), [ACTION_LIMIT])
        self.assertEqual(batch.order_id.tolist(), [10])
        self.assertEqual(batch.side.tolist(), [SIDE_BID])
        self.assertEqual(batch.price.tolist(), [100])
        self.assertEqual(batch.qty.tolist(), [5])

    def test_reference_loop_emits_quoteable_spread_actions(self):
        batch = market_events_to_cython_batch(
            [
                BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
                BookLevelEvent(ts_ns=2, side=Side.ASK, price=105, qty=10),
                BookLevelEvent(ts_ns=3, side=Side.ASK, price=101, qty=10),
                TradeEvent(ts_ns=4, taker_side=Side.ASK, price=100, qty=1),
                BookLevelEvent(ts_ns=5, side=Side.BID, price=99, qty=10),
            ]
        )

        actions = run_quoteable_spread_reference(batch, max_spread=2, order_qty=7)

        self.assertEqual(
            actions.rows(),
            (
                (3, ACTION_QUOTE_BID, SIDE_BID, 100, 7),
                (5, ACTION_QUOTE_BID, SIDE_BID, 100, 7),
            ),
        )

    def test_reference_loop_validates_parameters(self):
        batch = CythonEventBatch.empty()

        with self.assertRaisesRegex(ValueError, "max_spread"):
            run_quoteable_spread_reference(batch, max_spread=-1, order_qty=1)
        with self.assertRaisesRegex(ValueError, "order_qty"):
            run_quoteable_spread_reference(batch, max_spread=1, order_qty=0)


if __name__ == "__main__":
    unittest.main()
