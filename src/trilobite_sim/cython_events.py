"""Typed event batches for optional Cython replay experiments."""

from __future__ import annotations

from array import array
from dataclasses import dataclass
from typing import Iterable

from trilobite_sim.events import (
    BookAction,
    BookLevelEvent,
    CancelOrderAction,
    FillEvent,
    LimitOrderAction,
    MarketOrderAction,
    MarketEvent,
    OrderAction,
    ReduceOrderAction,
    ReplaceOrderAction,
    Side,
    TradeEvent,
)
from trilobite_sim.outputs import (
    ExchangeResponseEvent,
    SimulationOutput,
    ack_response_from_action,
    fill_response_from_fill,
    strategy_action_from_order_action,
)


KIND_BOOK = 1
KIND_TRADE = 2
KIND_BOOK_DELETE = 3
ACTION_LIMIT = 1
ACTION_MARKET = 2
ACTION_CANCEL = 3
ACTION_REDUCE = 4
ACTION_REPLACE = 5

SIDE_BID = 1
SIDE_ASK = 2

_INT_ARRAY_CODE = "q"


@dataclass(frozen=True, slots=True)
class CythonEventBatch:
    """Columnar market-event batch backed by memoryview-compatible arrays."""

    ts_ns: array
    kind: array
    side: array
    price: array
    qty: array

    def __post_init__(self) -> None:
        lengths = {
            len(self.ts_ns),
            len(self.kind),
            len(self.side),
            len(self.price),
            len(self.qty),
        }
        if len(lengths) != 1:
            raise ValueError("event batch fields must have matching lengths")
        for name, field in (
            ("ts_ns", self.ts_ns),
            ("kind", self.kind),
            ("side", self.side),
            ("price", self.price),
            ("qty", self.qty),
        ):
            if not isinstance(field, array):
                raise TypeError(f"{name} must be an array")
            if field.typecode != _INT_ARRAY_CODE:
                raise TypeError(f"{name} must use array('{_INT_ARRAY_CODE}')")

    def __len__(self) -> int:
        return len(self.ts_ns)

    @classmethod
    def empty(cls) -> "CythonEventBatch":
        return cls(
            ts_ns=_int_array(),
            kind=_int_array(),
            side=_int_array(),
            price=_int_array(),
            qty=_int_array(),
        )


@dataclass(frozen=True, slots=True)
class CythonOrderActionBatch:
    """Columnar order-action batch backed by memoryview-compatible arrays."""

    ts_ns: array
    kind: array
    order_id: array
    side: array
    price: array
    qty: array

    def __post_init__(self) -> None:
        lengths = {
            len(self.ts_ns),
            len(self.kind),
            len(self.order_id),
            len(self.side),
            len(self.price),
            len(self.qty),
        }
        if len(lengths) != 1:
            raise ValueError("order-action batch fields must have matching lengths")
        for name, field in (
            ("ts_ns", self.ts_ns),
            ("kind", self.kind),
            ("order_id", self.order_id),
            ("side", self.side),
            ("price", self.price),
            ("qty", self.qty),
        ):
            if not isinstance(field, array):
                raise TypeError(f"{name} must be an array")
            if field.typecode != _INT_ARRAY_CODE:
                raise TypeError(f"{name} must use array('{_INT_ARRAY_CODE}')")

    def __len__(self) -> int:
        return len(self.ts_ns)

    @classmethod
    def empty(cls) -> "CythonOrderActionBatch":
        return cls(
            ts_ns=_int_array(),
            kind=_int_array(),
            order_id=_int_array(),
            side=_int_array(),
            price=_int_array(),
            qty=_int_array(),
        )


@dataclass(frozen=True, slots=True)
class CythonFillBatch:
    """Columnar fill batch backed by memoryview-compatible arrays."""

    ts_ns: array
    order_id: array
    side: array
    price: array
    qty: array
    maker: array

    def __post_init__(self) -> None:
        _validate_int_arrays(
            "fill batch",
            (
                ("ts_ns", self.ts_ns),
                ("order_id", self.order_id),
                ("side", self.side),
                ("price", self.price),
                ("qty", self.qty),
                ("maker", self.maker),
            ),
        )

    def __len__(self) -> int:
        return len(self.ts_ns)

    @classmethod
    def empty(cls) -> "CythonFillBatch":
        return cls(
            ts_ns=_int_array(),
            order_id=_int_array(),
            side=_int_array(),
            price=_int_array(),
            qty=_int_array(),
            maker=_int_array(),
        )

    def rows(self) -> tuple[tuple[int, int, int, int, int, int], ...]:
        return tuple(zip(self.ts_ns, self.order_id, self.side, self.price, self.qty, self.maker))

    def to_fill_events(self) -> tuple[FillEvent, ...]:
        return tuple(
            FillEvent(
                ts_ns=ts_ns,
                order_id=order_id,
                side=decode_side(side),
                price=price,
                qty=qty,
                maker=bool(maker),
            )
            for ts_ns, order_id, side, price, qty, maker in self.rows()
        )


@dataclass(frozen=True, slots=True)
class CythonReplayResultBatch:
    """Typed replay result containing primitive action and fill columns."""

    actions: CythonOrderActionBatch
    fills: CythonFillBatch


def market_events_to_cython_batch(events: Iterable[MarketEvent]) -> CythonEventBatch:
    """Convert canonical market events into a typed Cython event batch."""

    batch = CythonEventBatch.empty()
    for event in events:
        if isinstance(event, BookLevelEvent):
            batch.ts_ns.append(event.ts_ns)
            batch.kind.append(
                KIND_BOOK_DELETE
                if event.action is BookAction.DELETE
                else KIND_BOOK
            )
            batch.side.append(encode_side(event.side))
            batch.price.append(event.price)
            batch.qty.append(event.qty)
            continue
        if isinstance(event, TradeEvent):
            batch.ts_ns.append(event.ts_ns)
            batch.kind.append(KIND_TRADE)
            batch.side.append(encode_side(event.taker_side))
            batch.price.append(event.price)
            batch.qty.append(event.qty)
            continue
        raise TypeError(f"unsupported market event: {event!r}")
    return batch


def order_actions_to_cython_batch(
    actions: Iterable[OrderAction],
) -> CythonOrderActionBatch:
    """Convert supported order actions into a typed Cython action batch."""

    batch = CythonOrderActionBatch.empty()
    for action in actions:
        if isinstance(action, LimitOrderAction):
            batch.ts_ns.append(action.ts_ns)
            batch.kind.append(ACTION_LIMIT)
            batch.order_id.append(action.order_id)
            batch.side.append(encode_side(action.side))
            batch.price.append(action.price)
            batch.qty.append(action.qty)
            continue
        if isinstance(action, MarketOrderAction):
            batch.ts_ns.append(action.ts_ns)
            batch.kind.append(ACTION_MARKET)
            batch.order_id.append(action.order_id)
            batch.side.append(encode_side(action.side))
            batch.price.append(0)
            batch.qty.append(action.qty)
            continue
        if isinstance(action, CancelOrderAction):
            batch.ts_ns.append(action.ts_ns)
            batch.kind.append(ACTION_CANCEL)
            batch.order_id.append(action.order_id)
            batch.side.append(0)
            batch.price.append(0)
            batch.qty.append(0)
            continue
        if isinstance(action, ReduceOrderAction):
            batch.ts_ns.append(action.ts_ns)
            batch.kind.append(ACTION_REDUCE)
            batch.order_id.append(action.order_id)
            batch.side.append(0)
            batch.price.append(0)
            batch.qty.append(action.qty)
            continue
        if isinstance(action, ReplaceOrderAction):
            batch.ts_ns.append(action.ts_ns)
            batch.kind.append(ACTION_REPLACE)
            batch.order_id.append(action.order_id)
            batch.side.append(encode_side(action.side))
            batch.price.append(action.price)
            batch.qty.append(action.qty)
            continue
        raise TypeError(f"unsupported order action: {action!r}")
    return batch


def fills_to_cython_batch(fills: Iterable[FillEvent]) -> CythonFillBatch:
    """Convert canonical fill events into a typed Cython fill batch."""

    batch = CythonFillBatch.empty()
    for fill in fills:
        batch.ts_ns.append(fill.ts_ns)
        batch.order_id.append(fill.order_id)
        batch.side.append(encode_side(fill.side))
        batch.price.append(fill.price)
        batch.qty.append(fill.qty)
        batch.maker.append(1 if fill.maker else 0)
    return batch


def actions_from_cython_batch(
    batch: CythonOrderActionBatch,
) -> tuple[OrderAction, ...]:
    """Materialize typed action rows into canonical Python action objects."""

    actions: list[OrderAction] = []
    for ts_ns, kind, order_id, side, price, qty in zip(
        batch.ts_ns,
        batch.kind,
        batch.order_id,
        batch.side,
        batch.price,
        batch.qty,
    ):
        if kind == ACTION_LIMIT:
            actions.append(
                LimitOrderAction(
                    ts_ns=ts_ns,
                    order_id=order_id,
                    side=decode_side(side),
                    price=price,
                    qty=qty,
                )
            )
            continue
        if kind == ACTION_MARKET:
            actions.append(
                MarketOrderAction(
                    ts_ns=ts_ns,
                    order_id=order_id,
                    side=decode_side(side),
                    qty=qty,
                )
            )
            continue
        if kind == ACTION_CANCEL:
            actions.append(CancelOrderAction(ts_ns=ts_ns, order_id=order_id))
            continue
        if kind == ACTION_REDUCE:
            actions.append(
                ReduceOrderAction(ts_ns=ts_ns, order_id=order_id, qty=qty)
            )
            continue
        if kind == ACTION_REPLACE:
            actions.append(
                ReplaceOrderAction(
                    ts_ns=ts_ns,
                    order_id=order_id,
                    side=decode_side(side),
                    price=price,
                    qty=qty,
                )
            )
            continue
        raise ValueError(f"unsupported action kind: {kind!r}")
    return tuple(actions)


def strategy_actions_from_cython_batch(
    batch: CythonOrderActionBatch,
    *,
    trigger: int,
    start_action_id: int = 1,
) -> tuple:
    """Convert Cython action rows into lean strategy action output rows."""

    return tuple(
        strategy_action_from_order_action(
            action_id=start_action_id + index,
            trigger=trigger,
            action=action,
        )
        for index, action in enumerate(actions_from_cython_batch(batch))
    )


def exchange_responses_from_cython_batches(
    *,
    actions: CythonOrderActionBatch,
    fills: CythonFillBatch,
    start_action_id: int = 1,
    start_response_id: int = 1,
) -> tuple[ExchangeResponseEvent, ...]:
    """Convert Cython action/fill rows into lean exchange response rows."""

    responses: list[ExchangeResponseEvent] = []
    response_id = start_response_id
    for index, action in enumerate(actions_from_cython_batch(actions)):
        responses.append(
            ack_response_from_action(
                response_id=response_id,
                action_id=start_action_id + index,
                action=action,
            )
        )
        response_id += 1
    for fill in fills.to_fill_events():
        responses.append(
            fill_response_from_fill(response_id=response_id, fill=fill)
        )
        response_id += 1
    return tuple(responses)


def simulation_output_from_cython_batches(
    *,
    actions: CythonOrderActionBatch,
    fills: CythonFillBatch,
    trigger: int,
) -> SimulationOutput:
    """Adapt Cython primitive result batches to the lean simulation output."""

    return SimulationOutput(
        actions=strategy_actions_from_cython_batch(actions, trigger=trigger),
        responses=exchange_responses_from_cython_batches(
            actions=actions,
            fills=fills,
        ),
    )


def encode_side(side: Side) -> int:
    if side is Side.BID:
        return SIDE_BID
    if side is Side.ASK:
        return SIDE_ASK
    raise ValueError(f"unsupported side: {side!r}")


def decode_side(side: int) -> Side:
    if side == SIDE_BID:
        return Side.BID
    if side == SIDE_ASK:
        return Side.ASK
    raise ValueError(f"unsupported encoded side: {side!r}")


def _int_array(values: Iterable[int] = ()) -> array:
    return array(_INT_ARRAY_CODE, values)


def _validate_int_arrays(
    label: str,
    fields: tuple[tuple[str, array], ...],
) -> None:
    lengths = {len(field) for _, field in fields}
    if len(lengths) != 1:
        raise ValueError(f"{label} fields must have matching lengths")
    for name, field in fields:
        if not isinstance(field, array):
            raise TypeError(f"{name} must be an array")
        if field.typecode != _INT_ARRAY_CODE:
            raise TypeError(f"{name} must use array('{_INT_ARRAY_CODE}')")
