import unittest
from array import array

from trilobite_sim.cython_events import (
    ACTION_CANCEL,
    ACTION_LIMIT,
    ACTION_MARKET,
    ACTION_REDUCE,
    ACTION_REPLACE,
    CythonEventBatch,
    CythonFillBatch,
    CythonOrderActionBatch,
    CythonReplayResultBatch,
    KIND_BOOK,
    KIND_BOOK_DELETE,
    KIND_TRADE,
    SIDE_ASK,
    SIDE_BID,
    actions_from_cython_batch,
    decode_side,
    encode_side,
    exchange_responses_from_cython_batches,
    fills_to_cython_batch,
    market_events_to_cython_batch,
    order_actions_to_cython_batch,
    simulation_output_from_cython_batches,
    strategy_actions_from_cython_batch,
)
from trilobite_sim.cython_reference import (
    ACTION_QUOTE_BID,
    run_quoteable_spread_reference,
)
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
        with self.assertRaisesRegex(TypeError, "ts_ns must be an array"):
            CythonEventBatch(
                ts_ns=[],  # type: ignore[arg-type]
                kind=array("q"),
                side=array("q"),
                price=array("q"),
                qty=array("q"),
            )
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
        with self.assertRaisesRegex(ValueError, "unsupported side"):
            encode_side(object())  # type: ignore[arg-type]
        with self.assertRaisesRegex(ValueError, "unsupported encoded side"):
            decode_side(99)

    def test_adapter_converts_book_and_trade_events(self):
        batch = market_events_to_cython_batch(
            [
                BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
                BookLevelEvent(
                    ts_ns=2,
                    side=Side.BID,
                    price=100,
                    qty=0,
                    action=BookAction.DELETE,
                ),
                TradeEvent(ts_ns=2, taker_side=Side.ASK, price=100, qty=3),
            ]
        )

        self.assertEqual(len(batch), 3)
        self.assertEqual(batch.ts_ns.tolist(), [1, 2, 2])
        self.assertEqual(batch.kind.tolist(), [KIND_BOOK, KIND_BOOK_DELETE, KIND_TRADE])
        self.assertEqual(batch.side.tolist(), [SIDE_BID, SIDE_BID, SIDE_ASK])
        self.assertEqual(batch.price.tolist(), [100, 100, 100])
        self.assertEqual(batch.qty.tolist(), [10, 0, 3])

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

    def test_order_action_batch_rejects_non_array_fields(self):
        with self.assertRaisesRegex(TypeError, "ts_ns must be an array"):
            CythonOrderActionBatch(
                ts_ns=[],  # type: ignore[arg-type]
                kind=array("q"),
                order_id=array("q"),
                side=array("q"),
                price=array("q"),
                qty=array("q"),
            )
        with self.assertRaisesRegex(TypeError, "array\\('q'\\)"):
            CythonOrderActionBatch(
                ts_ns=array("i"),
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

    def test_order_action_adapter_converts_market_actions(self):
        batch = order_actions_to_cython_batch(
            [
                MarketOrderAction(
                    ts_ns=3,
                    order_id=11,
                    side=Side.ASK,
                    qty=6,
                )
            ]
        )

        self.assertEqual(len(batch), 1)
        self.assertEqual(batch.ts_ns.tolist(), [3])
        self.assertEqual(batch.kind.tolist(), [ACTION_MARKET])
        self.assertEqual(batch.order_id.tolist(), [11])
        self.assertEqual(batch.side.tolist(), [SIDE_ASK])
        self.assertEqual(batch.price.tolist(), [0])
        self.assertEqual(batch.qty.tolist(), [6])

    def test_order_action_adapter_converts_lifecycle_actions(self):
        batch = order_actions_to_cython_batch(
            [
                CancelOrderAction(ts_ns=4, order_id=11),
                ReduceOrderAction(ts_ns=5, order_id=12, qty=2),
                ReplaceOrderAction(
                    ts_ns=6,
                    order_id=13,
                    side=Side.BID,
                    price=100,
                    qty=3,
                ),
            ]
        )

        self.assertEqual(len(batch), 3)
        self.assertEqual(
            batch.kind.tolist(),
            [ACTION_CANCEL, ACTION_REDUCE, ACTION_REPLACE],
        )
        self.assertEqual(batch.order_id.tolist(), [11, 12, 13])
        self.assertEqual(batch.side.tolist(), [0, 0, SIDE_BID])
        self.assertEqual(batch.price.tolist(), [0, 0, 100])
        self.assertEqual(batch.qty.tolist(), [0, 2, 3])

    def test_action_batch_materializes_all_order_actions(self):
        batch = CythonOrderActionBatch(
            ts_ns=array("q", [1, 2, 3, 4, 5]),
            kind=array(
                "q",
                [
                    ACTION_LIMIT,
                    ACTION_MARKET,
                    ACTION_CANCEL,
                    ACTION_REDUCE,
                    ACTION_REPLACE,
                ],
            ),
            order_id=array("q", [10, 11, 12, 13, 14]),
            side=array("q", [SIDE_BID, SIDE_ASK, 0, 0, SIDE_BID]),
            price=array("q", [100, 0, 0, 0, 101]),
            qty=array("q", [5, 6, 0, 2, 3]),
        )

        self.assertEqual(
            actions_from_cython_batch(batch),
            (
                LimitOrderAction(
                    ts_ns=1,
                    order_id=10,
                    side=Side.BID,
                    price=100,
                    qty=5,
                ),
                MarketOrderAction(
                    ts_ns=2,
                    order_id=11,
                    side=Side.ASK,
                    qty=6,
                ),
                CancelOrderAction(ts_ns=3, order_id=12),
                ReduceOrderAction(ts_ns=4, order_id=13, qty=2),
                ReplaceOrderAction(
                    ts_ns=5,
                    order_id=14,
                    side=Side.BID,
                    price=101,
                    qty=3,
                ),
            ),
        )

    def test_action_batch_rejects_unsupported_kind(self):
        batch = CythonOrderActionBatch(
            ts_ns=array("q", [1]),
            kind=array("q", [99]),
            order_id=array("q", [10]),
            side=array("q", [0]),
            price=array("q", [0]),
            qty=array("q", [0]),
        )

        with self.assertRaisesRegex(ValueError, "unsupported action kind"):
            actions_from_cython_batch(batch)

    def test_order_action_adapter_rejects_unsupported_actions(self):
        with self.assertRaisesRegex(TypeError, "unsupported order action"):
            order_actions_to_cython_batch([object()])  # type: ignore[list-item]

    def test_fill_batch_rejects_mismatched_lengths(self):
        with self.assertRaisesRegex(ValueError, "matching lengths"):
            CythonFillBatch(
                ts_ns=array("q", [1]),
                order_id=array("q"),
                side=array("q"),
                price=array("q"),
                qty=array("q"),
                maker=array("q"),
            )

    def test_fill_batch_rejects_non_array_fields(self):
        with self.assertRaisesRegex(TypeError, "ts_ns must be an array"):
            CythonFillBatch(
                ts_ns=[],  # type: ignore[arg-type]
                order_id=array("q"),
                side=array("q"),
                price=array("q"),
                qty=array("q"),
                maker=array("q"),
            )

    def test_fill_batch_rejects_non_int_arrays(self):
        with self.assertRaisesRegex(TypeError, "array\\('q'\\)"):
            CythonFillBatch(
                ts_ns=array("i"),
                order_id=array("q"),
                side=array("q"),
                price=array("q"),
                qty=array("q"),
                maker=array("q"),
            )

    def test_fill_batch_materializes_fill_events(self):
        batch = CythonFillBatch(
            ts_ns=array("q", [3, 4]),
            order_id=array("q", [10, 11]),
            side=array("q", [SIDE_BID, SIDE_ASK]),
            price=array("q", [100, 101]),
            qty=array("q", [5, 6]),
            maker=array("q", [1, 0]),
        )

        self.assertEqual(
            batch.to_fill_events(),
            (
                FillEvent(
                    ts_ns=3,
                    order_id=10,
                    side=Side.BID,
                    price=100,
                    qty=5,
                    maker=True,
                ),
                FillEvent(
                    ts_ns=4,
                    order_id=11,
                    side=Side.ASK,
                    price=101,
                    qty=6,
                    maker=False,
                ),
            ),
        )

    def test_fill_adapter_converts_python_fills(self):
        batch = fills_to_cython_batch(
            [
                FillEvent(
                    ts_ns=3,
                    order_id=10,
                    side=Side.BID,
                    price=100,
                    qty=5,
                    maker=True,
                )
            ]
        )

        self.assertEqual(batch.rows(), ((3, 10, SIDE_BID, 100, 5, 1),))

    def test_cython_actions_convert_to_strategy_action_rows(self):
        batch = order_actions_to_cython_batch(
            [
                LimitOrderAction(
                    ts_ns=1,
                    order_id=10,
                    side=Side.BID,
                    price=100,
                    qty=5,
                ),
                MarketOrderAction(
                    ts_ns=2,
                    order_id=11,
                    side=Side.ASK,
                    qty=6,
                ),
                CancelOrderAction(ts_ns=3, order_id=12),
                ReduceOrderAction(ts_ns=4, order_id=13, qty=7),
                ReplaceOrderAction(
                    ts_ns=5,
                    order_id=14,
                    side=Side.ASK,
                    price=101,
                    qty=8,
                ),
            ]
        )

        actions = strategy_actions_from_cython_batch(
            batch,
            trigger=9,
            start_action_id=20,
        )

        self.assertEqual(
            [(action.action_id, action.ts_ns, action.trigger, action.type) for action in actions],
            [
                (20, 1, 9, "new_limit"),
                (21, 2, 9, "market_order"),
                (22, 3, 9, "cancel"),
                (23, 4, 9, "reduce"),
                (24, 5, 9, "replace"),
            ],
        )
        self.assertEqual(
            [action.payload for action in actions],
            [
                {"order_id": 10, "side": "bid", "price": 100, "qty": 5},
                {"order_id": 11, "side": "ask", "qty": 6},
                {"order_id": 12},
                {"order_id": 13, "qty": 7},
                {"order_id": 14, "side": "ask", "price": 101, "qty": 8},
            ],
        )

    def test_cython_fills_convert_to_exchange_response_rows(self):
        action_batch = order_actions_to_cython_batch(
            [
                LimitOrderAction(
                    ts_ns=1,
                    order_id=10,
                    side=Side.BID,
                    price=100,
                    qty=5,
                )
            ]
        )
        fill_batch = fills_to_cython_batch(
            [
                FillEvent(
                    ts_ns=3,
                    order_id=10,
                    side=Side.BID,
                    price=100,
                    qty=2,
                    maker=True,
                )
            ]
        )

        responses = exchange_responses_from_cython_batches(
            actions=action_batch,
            fills=fill_batch,
            start_action_id=20,
            start_response_id=30,
        )

        self.assertEqual(
            [(response.response_id, response.ts_ns, response.type) for response in responses],
            [(30, 1, "ack"), (31, 3, "fill")],
        )
        self.assertEqual(
            [response.payload for response in responses],
            [
                {"action_id": 20, "order_id": 10},
                {
                    "order_id": 10,
                    "side": "bid",
                    "price": 100,
                    "qty": 2,
                    "maker": True,
                },
            ],
        )

    def test_cython_batches_convert_to_simulation_output(self):
        action_batch = order_actions_to_cython_batch(
            [
                LimitOrderAction(
                    ts_ns=1,
                    order_id=10,
                    side=Side.BID,
                    price=100,
                    qty=5,
                )
            ]
        )
        output = simulation_output_from_cython_batches(
            actions=action_batch,
            fills=CythonFillBatch.empty(),
            trigger=4,
        )

        self.assertEqual(output.actions[0].trigger, 4)
        self.assertEqual(output.actions[0].payload["order_id"], 10)
        self.assertEqual(output.responses[0].payload, {"action_id": 1, "order_id": 10})

    def test_replay_result_batch_groups_actions_and_fills(self):
        result = CythonReplayResultBatch(
            actions=CythonOrderActionBatch.empty(),
            fills=CythonFillBatch.empty(),
        )

        self.assertEqual(len(result.actions), 0)
        self.assertEqual(len(result.fills), 0)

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

        self.assertEqual(len(actions), 2)
        self.assertEqual(
            actions.rows(),
            (
                (3, ACTION_QUOTE_BID, SIDE_BID, 100, 7),
                (5, ACTION_QUOTE_BID, SIDE_BID, 100, 7),
            ),
        )

    def test_reference_loop_handles_top_of_book_deletions(self):
        batch = CythonEventBatch(
            ts_ns=array("q", [1, 2, 3, 4]),
            kind=array("q", [KIND_BOOK, KIND_BOOK, KIND_BOOK, KIND_BOOK]),
            side=array("q", [SIDE_BID, SIDE_ASK, SIDE_BID, SIDE_ASK]),
            price=array("q", [100, 101, 100, 101]),
            qty=array("q", [10, 10, 0, 0]),
        )

        actions = run_quoteable_spread_reference(batch, max_spread=2, order_qty=7)

        self.assertEqual(actions.rows(), ((2, ACTION_QUOTE_BID, SIDE_BID, 100, 7),))

    def test_reference_loop_rejects_unsupported_encoded_side(self):
        batch = CythonEventBatch(
            ts_ns=array("q", [1]),
            kind=array("q", [KIND_BOOK]),
            side=array("q", [99]),
            price=array("q", [100]),
            qty=array("q", [10]),
        )

        with self.assertRaisesRegex(ValueError, "unsupported encoded side"):
            run_quoteable_spread_reference(batch, max_spread=2, order_qty=7)

    def test_reference_loop_validates_parameters(self):
        batch = CythonEventBatch.empty()

        with self.assertRaisesRegex(ValueError, "max_spread"):
            run_quoteable_spread_reference(batch, max_spread=-1, order_qty=1)
        with self.assertRaisesRegex(ValueError, "order_qty"):
            run_quoteable_spread_reference(batch, max_spread=1, order_qty=0)


if __name__ == "__main__":
    unittest.main()
