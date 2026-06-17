import dataclasses
import unittest

from trilobite_sim.events import (
    CancelOrderAction,
    FillEvent,
    LimitOrderAction,
    MarketOrderAction,
    ReduceOrderAction,
    ReplaceOrderAction,
    Side,
)
from trilobite_sim.outputs import (
    ExchangeResponseEvent,
    SimulationOutput,
    StrategyActionEvent,
    ack_response_from_action,
    fill_response_from_fill,
    strategy_action_from_order_action,
)


class OutputPrimitiveTests(unittest.TestCase):
    def test_output_primitives_accept_minimal_shape(self):
        action = StrategyActionEvent(
            action_id=1,
            ts_ns=10,
            trigger=0,
            type="new_limit",
            payload={"order_id": 7},
        )
        response = ExchangeResponseEvent(
            response_id=1,
            ts_ns=11,
            type="ack",
            payload={"action_id": 1, "order_id": 7},
        )
        output = SimulationOutput(actions=(action,), responses=(response,))

        self.assertEqual(output.actions, (action,))
        self.assertEqual(output.responses, (response,))
        self.assertEqual(
            tuple(field.name for field in dataclasses.fields(StrategyActionEvent)),
            ("action_id", "ts_ns", "trigger", "type", "payload"),
        )
        self.assertEqual(
            tuple(field.name for field in dataclasses.fields(ExchangeResponseEvent)),
            ("response_id", "ts_ns", "type", "payload"),
        )
        self.assertEqual(
            tuple(field.name for field in dataclasses.fields(SimulationOutput)),
            ("actions", "responses"),
        )

    def test_output_primitives_reject_invalid_minimal_shape(self):
        with self.assertRaises(ValueError):
            StrategyActionEvent(action_id=0, ts_ns=1, trigger=0, type="x")
        with self.assertRaises(TypeError):
            StrategyActionEvent(
                action_id="1",  # type: ignore[arg-type]
                ts_ns=1,
                trigger=0,
                type="x",
            )
        with self.assertRaises(ValueError):
            StrategyActionEvent(action_id=1, ts_ns=-1, trigger=0, type="x")
        with self.assertRaises(ValueError):
            StrategyActionEvent(action_id=1, ts_ns=1, trigger=-1, type="x")
        with self.assertRaises(ValueError):
            StrategyActionEvent(action_id=1, ts_ns=1, trigger=0, type="")
        with self.assertRaises(TypeError):
            StrategyActionEvent(
                action_id=1,
                ts_ns=1,
                trigger=0,
                type=1,  # type: ignore[arg-type]
            )
        with self.assertRaises(TypeError):
            StrategyActionEvent(
                action_id=1,
                ts_ns=1,
                trigger=0,
                type="x",
                payload=[],  # type: ignore[arg-type]
            )
        with self.assertRaises(ValueError):
            ExchangeResponseEvent(response_id=0, ts_ns=1, type="ack")
        with self.assertRaises(ValueError):
            ExchangeResponseEvent(response_id=1, ts_ns=-1, type="ack")
        with self.assertRaises(ValueError):
            ExchangeResponseEvent(response_id=1, ts_ns=1, type="")
        with self.assertRaises(TypeError):
            ExchangeResponseEvent(
                response_id=1,
                ts_ns=1,
                type="ack",
                payload=[],  # type: ignore[arg-type]
            )


class OutputSerializerTests(unittest.TestCase):
    def test_strategy_action_serializer_covers_all_action_types(self):
        cases = [
            (
                LimitOrderAction(
                    ts_ns=10,
                    order_id=1,
                    side=Side.BID,
                    price=100,
                    qty=5,
                ),
                "new_limit",
                {"order_id": 1, "side": "bid", "price": 100, "qty": 5},
            ),
            (
                MarketOrderAction(ts_ns=11, order_id=2, side=Side.ASK, qty=3),
                "market_order",
                {"order_id": 2, "side": "ask", "qty": 3},
            ),
            (
                CancelOrderAction(ts_ns=12, order_id=3),
                "cancel",
                {"order_id": 3},
            ),
            (
                ReduceOrderAction(ts_ns=13, order_id=4, qty=2),
                "reduce",
                {"order_id": 4, "qty": 2},
            ),
            (
                ReplaceOrderAction(
                    ts_ns=14,
                    order_id=5,
                    side=Side.ASK,
                    price=101,
                    qty=6,
                ),
                "replace",
                {"order_id": 5, "side": "ask", "price": 101, "qty": 6},
            ),
        ]

        for index, (order_action, expected_type, expected_payload) in enumerate(cases, 1):
            with self.subTest(expected_type=expected_type):
                action = strategy_action_from_order_action(
                    action_id=index,
                    trigger=9,
                    action=order_action,
                )

                self.assertEqual(action.action_id, index)
                self.assertEqual(action.ts_ns, order_action.ts_ns)
                self.assertEqual(action.trigger, 9)
                self.assertEqual(action.type, expected_type)
                self.assertEqual(action.payload, expected_payload)

    def test_strategy_action_serializer_rejects_unsupported_action(self):
        with self.assertRaises(TypeError):
            strategy_action_from_order_action(
                action_id=1,
                trigger=0,
                action=object(),  # type: ignore[arg-type]
            )

    def test_ack_response_payload_is_minimal(self):
        action = LimitOrderAction(
            ts_ns=10,
            order_id=7,
            side=Side.BID,
            price=100,
            qty=5,
        )

        response = ack_response_from_action(
            response_id=3,
            action_id=2,
            action=action,
        )

        self.assertEqual(
            response,
            ExchangeResponseEvent(
                response_id=3,
                ts_ns=10,
                type="ack",
                payload={"action_id": 2, "order_id": 7},
            ),
        )

    def test_fill_response_payload_is_minimal(self):
        fill = FillEvent(
            ts_ns=20,
            order_id=7,
            side=Side.BID,
            price=100,
            qty=2,
            maker=True,
        )

        response = fill_response_from_fill(response_id=4, fill=fill)

        self.assertEqual(
            response,
            ExchangeResponseEvent(
                response_id=4,
                ts_ns=20,
                type="fill",
                payload={
                    "order_id": 7,
                    "side": "bid",
                    "price": 100,
                    "qty": 2,
                    "maker": True,
                },
            ),
        )


if __name__ == "__main__":
    unittest.main()
