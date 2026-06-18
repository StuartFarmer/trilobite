"""Order lifecycle analyzer over lean simulation rows."""

from __future__ import annotations

from typing import Any

from trilobite_sim.analyzers.base import Analyzer


class OrderLifecycleAnalyzer(Analyzer):
    """Derive conservative order lifecycle facts from action/response rows."""

    def analyze(self, actions, responses):
        action_by_id = {action.action_id: action for action in actions}
        records: dict[int, dict[str, Any]] = {}

        for action in actions:
            order_id = action.payload.get("order_id")
            if order_id is None:
                continue
            record = _ensure_order_record(records, order_id)
            record["action_ids"].append(action.action_id)
            record["action_types"].append(action.type)
            record["first_action_ts_ns"] = _min_optional(
                record["first_action_ts_ns"],
                action.ts_ns,
            )
            record["last_action_ts_ns"] = _max_optional(
                record["last_action_ts_ns"],
                action.ts_ns,
            )
            _capture_submitted_shape(record, action)

        for response in responses:
            if response.type == "ack":
                action = action_by_id.get(response.payload.get("action_id"))
                order_id = response.payload.get("order_id")
                if order_id is None and action is not None:
                    order_id = action.payload.get("order_id")
                if order_id is None:
                    continue
                record = _ensure_order_record(records, order_id)
                record["ack_ts_ns"] = _min_optional(
                    record["ack_ts_ns"],
                    response.ts_ns,
                )
                if action is not None and action.action_id not in record["action_ids"]:
                    record["action_ids"].append(action.action_id)
                continue

            if response.type != "fill":
                continue

            order_id = response.payload.get("order_id")
            if order_id is None:
                continue
            qty = response.payload.get("qty", 0)
            record = _ensure_order_record(records, order_id)
            record["filled_qty"] += qty
            record["first_fill_ts_ns"] = _min_optional(
                record["first_fill_ts_ns"],
                response.ts_ns,
            )
            record["last_fill_ts_ns"] = _max_optional(
                record["last_fill_ts_ns"],
                response.ts_ns,
            )

        orders = []
        for order_id in sorted(records):
            record = records[order_id]
            record["status"] = _status(record)
            orders.append(record)
        return {"orders": orders}


def _ensure_order_record(
    records: dict[int, dict[str, Any]],
    order_id: int,
) -> dict[str, Any]:
    if order_id not in records:
        records[order_id] = {
            "order_id": order_id,
            "action_ids": [],
            "action_types": [],
            "first_action_ts_ns": None,
            "last_action_ts_ns": None,
            "ack_ts_ns": None,
            "side": None,
            "price": None,
            "submitted_qty": None,
            "filled_qty": 0,
            "first_fill_ts_ns": None,
            "last_fill_ts_ns": None,
            "status": "submitted",
        }
    return records[order_id]


def _capture_submitted_shape(record: dict[str, Any], action) -> None:
    if record["submitted_qty"] is None and "qty" in action.payload:
        record["submitted_qty"] = action.payload["qty"]
    if record["side"] is None and "side" in action.payload:
        record["side"] = action.payload["side"]
    if record["price"] is None and "price" in action.payload:
        record["price"] = action.payload["price"]


def _status(record: dict[str, Any]) -> str:
    submitted_qty = record["submitted_qty"]
    filled_qty = record["filled_qty"]
    if submitted_qty is not None and filled_qty >= submitted_qty:
        return "filled"
    if filled_qty:
        return "partially_filled"
    if record["ack_ts_ns"] is not None:
        return "acked"
    return "submitted"


def _min_optional(current: int | None, value: int) -> int:
    if current is None:
        return value
    return min(current, value)


def _max_optional(current: int | None, value: int) -> int:
    if current is None:
        return value
    return max(current, value)
