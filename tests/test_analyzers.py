import unittest

from trilobite_sim.analyzers import (
    Analyzer,
    EquityAnalyzer,
    FillMetricsAnalyzer,
    InventoryAnalyzer,
    OrderLifecycleAnalyzer,
)
from trilobite_sim.book import QueueConfig
from trilobite_sim.engine import PythonReplayEngine
from trilobite_sim.events import BookAction, BookLevelEvent, Event, Side
from trilobite_sim.outputs import ExchangeResponseEvent, StrategyActionEvent
from trilobite_sim.replay import run_strategy_loop
from trilobite_sim.strategy import OneShotLimitStrategy


def action_row(action_id=1, ts_ns=1, order_id=1, qty=1):
    return StrategyActionEvent(
        action_id=action_id,
        ts_ns=ts_ns,
        trigger=0,
        type="new_limit",
        payload={"order_id": order_id, "side": "bid", "price": 100, "qty": qty},
    )


def ack_response(response_id=1, ts_ns=1, action_id=1, order_id=1):
    return ExchangeResponseEvent(
        response_id=response_id,
        ts_ns=ts_ns,
        type="ack",
        payload={"action_id": action_id, "order_id": order_id},
    )


def fill_response(
    response_id,
    ts_ns,
    order_id,
    side,
    price,
    qty,
    maker=True,
):
    return ExchangeResponseEvent(
        response_id=response_id,
        ts_ns=ts_ns,
        type="fill",
        payload={
            "order_id": order_id,
            "side": side,
            "price": price,
            "qty": qty,
            "maker": maker,
        },
    )


class AnalyzerBaseTests(unittest.TestCase):
    def test_analyzer_base_methods_are_abstract(self):
        analyzer = Analyzer()

        with self.assertRaises(NotImplementedError):
            analyzer.analyze((), ())
        with self.assertRaises(NotImplementedError):
            analyzer.plot((), ())

    def test_analyzers_package_exports_base_and_core_analyzers(self):
        self.assertTrue(issubclass(InventoryAnalyzer, Analyzer))
        self.assertTrue(issubclass(FillMetricsAnalyzer, Analyzer))
        self.assertTrue(issubclass(OrderLifecycleAnalyzer, Analyzer))
        self.assertTrue(issubclass(EquityAnalyzer, Analyzer))


class InventoryAnalyzerTests(unittest.TestCase):
    def test_inventory_analyzer_derives_position_and_cash(self):
        responses = (
            ack_response(),
            fill_response(2, 2, 1, "bid", 100, 3),
            fill_response(3, 3, 2, "ask", 101, 1),
        )

        result = InventoryAnalyzer().analyze((action_row(),), responses)

        self.assertEqual(
            result,
            {
                "position": 2,
                "cash_ticks": -199,
                "buy_qty": 3,
                "sell_qty": 1,
            },
        )

    def test_inventory_analyzer_ignores_non_fill_responses(self):
        result = InventoryAnalyzer().analyze((action_row(),), (ack_response(),))

        self.assertEqual(
            result,
            {
                "position": 0,
                "cash_ticks": 0,
                "buy_qty": 0,
                "sell_qty": 0,
            },
        )


class FillMetricsAnalyzerTests(unittest.TestCase):
    def test_fill_metrics_analyzer_counts_fills(self):
        responses = (
            ack_response(),
            fill_response(2, 2, 1, "bid", 100, 3, maker=True),
            fill_response(3, 3, 2, "ask", 101, 1, maker=False),
        )

        result = FillMetricsAnalyzer().analyze((action_row(),), responses)

        self.assertEqual(result["fill_count"], 2)
        self.assertEqual(result["maker_fill_count"], 1)
        self.assertEqual(result["taker_fill_count"], 1)
        self.assertEqual(result["total_fill_qty"], 4)
        self.assertEqual(result["buy_qty"], 3)
        self.assertEqual(result["sell_qty"], 1)
        self.assertEqual(result["buy_notional"], 300)
        self.assertEqual(result["sell_notional"], 101)
        self.assertEqual(result["avg_buy_price"], 100)
        self.assertEqual(result["avg_sell_price"], 101)
        self.assertEqual(result["maker_ratio"], 0.5)

    def test_fill_metrics_analyzer_handles_empty_responses(self):
        result = FillMetricsAnalyzer().analyze((), ())

        self.assertEqual(
            result,
            {
                "fill_count": 0,
                "maker_fill_count": 0,
                "taker_fill_count": 0,
                "total_fill_qty": 0,
                "buy_qty": 0,
                "sell_qty": 0,
                "buy_notional": 0,
                "sell_notional": 0,
                "avg_buy_price": None,
                "avg_sell_price": None,
                "maker_ratio": 0.0,
            },
        )


class OrderLifecycleAnalyzerTests(unittest.TestCase):
    def test_order_lifecycle_analyzer_links_actions_acks_and_fills(self):
        actions = (action_row(ts_ns=1, order_id=7, qty=3),)
        responses = (
            ack_response(response_id=1, ts_ns=1, action_id=1, order_id=7),
            fill_response(2, 2, 7, "bid", 100, 2),
        )

        result = OrderLifecycleAnalyzer().analyze(actions, responses)

        self.assertEqual(len(result["orders"]), 1)
        self.assertEqual(
            result["orders"][0],
            {
                "order_id": 7,
                "action_ids": [1],
                "action_types": ["new_limit"],
                "first_action_ts_ns": 1,
                "last_action_ts_ns": 1,
                "ack_ts_ns": 1,
                "side": "bid",
                "price": 100,
                "submitted_qty": 3,
                "filled_qty": 2,
                "first_fill_ts_ns": 2,
                "last_fill_ts_ns": 2,
                "status": "partially_filled",
            },
        )

    def test_order_lifecycle_analyzer_reports_unfilled_acknowledged_order(self):
        result = OrderLifecycleAnalyzer().analyze(
            (action_row(ts_ns=1, order_id=3),),
            (ack_response(response_id=1, ts_ns=1, action_id=1, order_id=3),),
        )

        order = result["orders"][0]
        self.assertEqual(order["order_id"], 3)
        self.assertEqual(order["filled_qty"], 0)
        self.assertEqual(order["status"], "acked")

    def test_order_lifecycle_analyzer_accepts_replay_output(self):
        events = replay_market_events()
        result = run_strategy_loop(
            events,
            strategy=OneShotLimitStrategy(
                order_id=1,
                side=Side.BID,
                price=100,
                qty=3,
            ),
            engine=PythonReplayEngine(QueueConfig(placement_ahead_fraction=0.5)),
        )

        lifecycle = OrderLifecycleAnalyzer().analyze(
            result.actions,
            result.responses,
        )

        self.assertEqual(len(lifecycle["orders"]), 1)
        order = lifecycle["orders"][0]
        self.assertEqual(order["order_id"], 1)
        self.assertEqual(order["submitted_qty"], 3)
        self.assertEqual(order["filled_qty"], 2)
        self.assertEqual(order["status"], "partially_filled")

    def test_order_lifecycle_analyzer_reports_filled_and_submitted_statuses(self):
        result = OrderLifecycleAnalyzer().analyze(
            (
                action_row(action_id=1, ts_ns=1, order_id=1, qty=2),
                action_row(action_id=2, ts_ns=3, order_id=2, qty=1),
                StrategyActionEvent(
                    action_id=3,
                    ts_ns=4,
                    trigger=0,
                    type="cancel",
                    payload={"order_id": 2},
                ),
            ),
            (
                ack_response(response_id=1, ts_ns=1, action_id=1, order_id=1),
                fill_response(2, 2, 1, "bid", 100, 2),
            ),
        )

        self.assertEqual(result["orders"][0]["status"], "filled")
        self.assertEqual(result["orders"][1]["status"], "submitted")
        self.assertEqual(result["orders"][1]["last_action_ts_ns"], 4)
        self.assertEqual(result["orders"][1]["action_types"], ["new_limit", "cancel"])

    def test_order_lifecycle_analyzer_handles_sparse_rows(self):
        action_without_order_id = StrategyActionEvent(
            action_id=1,
            ts_ns=1,
            trigger=0,
            type="noop",
            payload={},
        )
        action_for_mismatched_ack = action_row(action_id=2, order_id=5)

        result = OrderLifecycleAnalyzer().analyze(
            (action_without_order_id, action_for_mismatched_ack),
            (
                ExchangeResponseEvent(
                    response_id=1,
                    ts_ns=2,
                    type="ack",
                    payload={"action_id": 2},
                ),
                ExchangeResponseEvent(
                    response_id=2,
                    ts_ns=3,
                    type="ack",
                    payload={"action_id": 2, "order_id": 6},
                ),
                ExchangeResponseEvent(
                    response_id=3,
                    ts_ns=4,
                    type="ack",
                    payload={"action_id": 999},
                ),
                ExchangeResponseEvent(
                    response_id=4,
                    ts_ns=5,
                    type="reject",
                    payload={},
                ),
                ExchangeResponseEvent(
                    response_id=5,
                    ts_ns=6,
                    type="fill",
                    payload={"qty": 1},
                ),
            ),
        )

        self.assertEqual([order["order_id"] for order in result["orders"]], [5, 6])
        self.assertEqual(result["orders"][0]["ack_ts_ns"], 2)
        self.assertEqual(result["orders"][1]["action_ids"], [2])


class EquityAnalyzerTests(unittest.TestCase):
    def test_equity_analyzer_rejects_unknown_mark_mode(self):
        with self.assertRaises(ValueError):
            EquityAnalyzer((), mark="last")

    def test_equity_analyzer_reconstructs_mid_marks(self):
        result = EquityAnalyzer(
            (
                Event(
                    ts_ns=1,
                    type="book_level",
                    payload={"side": "bid", "price": 100, "qty": 10},
                ),
                Event(
                    ts_ns=2,
                    type="book_level",
                    payload={"side": "ask", "price": 102, "qty": 10},
                ),
            )
        ).analyze((), ())

        self.assertEqual(result["mark_price"], 101.0)
        self.assertEqual(result["cash_ticks"], 0)
        self.assertEqual(result["position"], 0)
        self.assertEqual(result["inventory_value_ticks"], 0.0)
        self.assertEqual(result["equity_ticks"], 0.0)
        self.assertEqual(result["curve"][-1]["mark_price"], 101.0)

    def test_equity_analyzer_derives_equity_from_replay_output(self):
        events = replay_market_events()
        result = run_strategy_loop(
            events,
            strategy=OneShotLimitStrategy(
                order_id=1,
                side=Side.BID,
                price=100,
                qty=3,
            ),
            engine=PythonReplayEngine(QueueConfig(placement_ahead_fraction=0.5)),
        )

        equity = EquityAnalyzer(events).analyze(result.actions, result.responses)

        self.assertEqual(equity["cash_ticks"], -200)
        self.assertEqual(equity["position"], 2)
        self.assertEqual(equity["mark_price"], 100.5)
        self.assertEqual(equity["inventory_value_ticks"], 201.0)
        self.assertEqual(equity["equity_ticks"], 1.0)
        self.assertEqual(equity["curve"][-1]["equity_ticks"], 1.0)

    def test_equity_analyzer_handles_ask_fills_without_mark(self):
        result = EquityAnalyzer(()).analyze(
            (),
            (fill_response(1, 1, 1, "ask", 101, 2),),
        )

        self.assertEqual(result["cash_ticks"], 202)
        self.assertEqual(result["position"], -2)
        self.assertIsNone(result["mark_price"])
        self.assertIsNone(result["inventory_value_ticks"])
        self.assertIsNone(result["equity_ticks"])
        self.assertIsNone(result["curve"][0]["equity_ticks"])

    def test_equity_analyzer_supports_bid_and_ask_marks(self):
        events = (
            Event(
                ts_ns=1,
                type="book_level",
                payload={"side": "bid", "price": 100, "qty": 10},
            ),
            Event(
                ts_ns=2,
                type="book_level",
                payload={"side": "ask", "price": 102, "qty": 10},
            ),
        )

        bid_equity = EquityAnalyzer(events, mark="bid").analyze((), ())
        ask_equity = EquityAnalyzer(events, mark="ask").analyze((), ())

        self.assertEqual(bid_equity["mark_price"], 100)
        self.assertEqual(ask_equity["mark_price"], 102)

    def test_equity_analyzer_handles_book_level_event_and_deletes(self):
        events = (
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
            BookLevelEvent(ts_ns=2, side=Side.ASK, price=102, qty=10),
            BookLevelEvent(
                ts_ns=3,
                side=Side.ASK,
                price=102,
                qty=0,
                action=BookAction.DELETE,
            ),
            Event(
                ts_ns=4,
                type="book_level",
                payload={"side": Side.ASK, "price": 103, "qty": 10},
            ),
            Event(
                ts_ns=5,
                type="book_level",
                payload={
                    "side": Side.ASK,
                    "price": 103,
                    "qty": 0,
                    "action": BookAction.DELETE,
                },
            ),
            Event(
                ts_ns=6,
                type="book_level",
                payload={"side": "ask", "price": 104, "qty": 0},
            ),
        )

        result = EquityAnalyzer(events).analyze((), ())

        self.assertEqual(result["curve"][0]["mark_price"], 101.0)
        self.assertIsNone(result["curve"][1]["mark_price"])
        self.assertEqual(result["curve"][2]["mark_price"], 101.5)
        self.assertIsNone(result["mark_price"])

    def test_equity_analyzer_rejects_bad_book_payload_values(self):
        with self.assertRaises(ValueError):
            EquityAnalyzer(
                (
                    Event(
                        ts_ns=1,
                        type="book_level",
                        payload={"side": "bad", "price": 100, "qty": 1},
                    ),
                )
            ).analyze((), ())

        with self.assertRaises(ValueError):
            EquityAnalyzer(
                (
                    Event(
                        ts_ns=1,
                        type="book_level",
                        payload={
                            "side": "bid",
                            "price": 100,
                            "qty": 1,
                            "action": "bad",
                        },
                    ),
                )
            ).analyze((), ())


def replay_market_events():
    return (
        Event(
            ts_ns=1,
            type="book_level",
            payload={"side": "bid", "price": 100, "qty": 10},
        ),
        Event(
            ts_ns=1,
            type="book_level",
            payload={"side": "ask", "price": 101, "qty": 10},
        ),
        Event(
            ts_ns=2,
            type="trade",
            payload={"taker_side": "ask", "price": 100, "qty": 7},
        ),
    )


if __name__ == "__main__":
    unittest.main()
