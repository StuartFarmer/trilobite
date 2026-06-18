# cython: language_level=3
# distutils: language = c++

from array import array

from cython.operator cimport dereference as deref
from cython.operator cimport preincrement as inc
from libcpp.map cimport map
from libcpp.vector cimport vector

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
    Event,
)
from trilobite_sim.event_adapters import market_event_from_generic
from trilobite_sim.state_view import EngineStateView


DEF OWNER_MARKET = 1
DEF OWNER_US = 2
DEF KIND_BOOK = 1
DEF KIND_TRADE = 2
DEF KIND_BOOK_DELETE = 3
DEF SIDE_BID = 1
DEF SIDE_ASK = 2
DEF ACTION_LIMIT = 1
DEF ACTION_MARKET = 2
DEF ACTION_CANCEL = 3
DEF ACTION_REDUCE = 4
DEF ACTION_REPLACE = 5
DEF ORDER_OPEN_CODE = 1
DEF ORDER_PARTIAL_CODE = 2
DEF ORDER_FILLED_CODE = 3
DEF ORDER_CANCELLED_CODE = 4
DEF ORDER_REPLACED_CODE = 5


ORDER_STATUS_OPEN = ORDER_OPEN_CODE
ORDER_STATUS_PARTIAL = ORDER_PARTIAL_CODE
ORDER_STATUS_FILLED = ORDER_FILLED_CODE
ORDER_STATUS_CANCELLED = ORDER_CANCELLED_CODE
ORDER_STATUS_REPLACED = ORDER_REPLACED_CODE


ctypedef struct _OrderRecord:
    long long order_id
    long long side_code
    long long price
    long long original_qty
    long long remaining_qty
    long long accepted_ts_ns
    long long status


cdef class CythonPriceLevelQueue:
    """Cython implementation of the synthetic price-level queue."""

    cdef public object side
    cdef long long side_code
    cdef public long long price
    cdef vector[int] owners
    cdef vector[long long] qtys
    cdef vector[long long] order_ids
    cdef Py_ssize_t head
    cdef long long _market_qty
    cdef long long _our_qty

    def __init__(self, object side, long long price, long long market_qty=0):
        if price <= 0:
            raise ValueError("price must be positive")
        if market_qty < 0:
            raise ValueError("market_qty must be non-negative")
        self.side = side
        self.side_code = _encode_side(side)
        self.price = price
        self.owners.clear()
        self.qtys.clear()
        self.order_ids.clear()
        self.head = 0
        self._market_qty = market_qty
        self._our_qty = 0
        if market_qty:
            self._append_chunk(OWNER_MARKET, market_qty, 0)

    def snapshot(self):
        cdef Py_ssize_t index
        cdef Py_ssize_t size = <Py_ssize_t>self.owners.size()
        cdef list rows = []
        cdef int owner
        for index in range(self.head, size):
            owner = self.owners[index]
            if owner == OWNER_MARKET:
                rows.append(("market", self.qtys[index], None))
            else:
                rows.append(("us", self.qtys[index], self.order_ids[index]))
        return tuple(rows)

    def visible_market_qty(self):
        return self._market_qty

    def our_qty(self):
        return self._our_qty

    def has_our_order(self, long long order_id):
        return self._find_us_index(order_id) >= 0

    def our_order_qty(self, long long order_id):
        cdef Py_ssize_t index = self._find_us_index(order_id)
        if index < 0:
            return None
        return self.qtys[index]

    def cancel_our_order(self, long long order_id):
        return self._cancel_our_order(order_id)

    def reduce_our_order(self, long long order_id, long long qty):
        return self._reduce_our_order(order_id, qty)

    def append_market(self, long long qty):
        cdef Py_ssize_t last
        if qty <= 0:
            raise ValueError("qty must be positive")
        if self._our_qty == 0 and self._active_size() > 0:
            last = <Py_ssize_t>self.owners.size() - 1
            if self.owners[last] == OWNER_MARKET:
                self.qtys[last] = self.qtys[last] + qty
            else:
                self._append_chunk(OWNER_MARKET, qty, 0)
        else:
            self._append_chunk(OWNER_MARKET, qty, 0)
        self._market_qty += qty

    def insert_our_order(
        self,
        long long order_id,
        long long qty,
        double ahead_fraction,
    ):
        cdef long long ahead_qty
        if not 0.0 <= ahead_fraction <= 1.0:
            raise ValueError("ahead_fraction must be between 0 and 1")
        self._validate_us_chunk(qty, order_id)
        if self._our_qty > 0:
            self._append_chunk(OWNER_US, qty, order_id)
            self._our_qty += qty
            return
        ahead_qty = <long long>(self._market_qty * ahead_fraction)
        self._insert_us_after_market_qty(order_id, qty, ahead_qty)
        self._our_qty += qty

    def reduce_market(self, long long qty, double optimistic_cancel_probability):
        cdef long long front_qty
        cdef long long back_qty
        cdef long long remaining
        cdef long long unfilled_front
        cdef long long unfilled_back
        if qty < 0:
            raise ValueError("qty must be non-negative")
        if not 0.0 <= optimistic_cancel_probability <= 1.0:
            raise ValueError("optimistic_cancel_probability must be between 0 and 1")
        if qty == 0:
            return 0
        front_qty = <long long>(qty * optimistic_cancel_probability)
        back_qty = qty - front_qty
        unfilled_front = self._remove_market(front_qty, True)
        unfilled_back = self._remove_market(back_qty, False)
        remaining = unfilled_front + unfilled_back
        if remaining:
            remaining = self._remove_market(remaining, True)
        return remaining

    def consume_trade(self, long long qty, long long ts_ns):
        cdef list fills = []
        cdef long long remaining
        cdef long long take
        cdef int owner
        cdef long long order_id
        if qty < 0:
            raise ValueError("qty must be non-negative")
        remaining = qty
        while remaining and self._active_size() > 0:
            owner = self.owners[self.head]
            take = self.qtys[self.head] if self.qtys[self.head] < remaining else remaining
            if owner == OWNER_US:
                order_id = self.order_ids[self.head]
                fills.append(
                    FillEvent(
                        ts_ns=ts_ns,
                        order_id=order_id,
                        side=self.side,
                        price=self.price,
                        qty=take,
                        maker=True,
                    )
                )
                self._our_qty -= take
            else:
                self._market_qty -= take
            self.qtys[self.head] = self.qtys[self.head] - take
            remaining -= take
            if self.qtys[self.head] == 0:
                self._erase_chunk(self.head)
        return fills

    cdef void _consume_trade_into_columns(
        self,
        long long qty,
        long long ts_ns,
        object out_ts_ns,
        object out_order_id,
        object out_side,
        object out_price,
        object out_qty,
        object out_maker,
    ):
        cdef long long remaining
        cdef long long take
        cdef int owner
        cdef long long order_id
        if qty < 0:
            raise ValueError("qty must be non-negative")
        remaining = qty
        while remaining and self._active_size() > 0:
            owner = self.owners[self.head]
            take = self.qtys[self.head] if self.qtys[self.head] < remaining else remaining
            if owner == OWNER_US:
                order_id = self.order_ids[self.head]
                out_ts_ns.append(ts_ns)
                out_order_id.append(order_id)
                out_side.append(self.side_code)
                out_price.append(self.price)
                out_qty.append(take)
                out_maker.append(1)
                self._our_qty -= take
            else:
                self._market_qty -= take
            self.qtys[self.head] = self.qtys[self.head] - take
            remaining -= take
            if self.qtys[self.head] == 0:
                self._erase_chunk(self.head)

    cdef void _append_chunk(self, int owner, long long qty, long long order_id):
        if owner == OWNER_MARKET:
            if qty <= 0:
                raise ValueError("qty must be positive")
            if order_id != 0:
                raise ValueError("market chunks cannot have order_id")
        else:
            self._validate_us_chunk(qty, order_id)
        self.owners.push_back(owner)
        self.qtys.push_back(qty)
        self.order_ids.push_back(order_id if owner == OWNER_US else 0)

    cdef void _validate_us_chunk(self, long long qty, long long order_id):
        if qty <= 0:
            raise ValueError("qty must be positive")
        if order_id <= 0:
            raise ValueError("order_id must be positive")

    cdef void _insert_us_after_market_qty(
        self,
        long long order_id,
        long long qty,
        long long ahead_qty,
    ):
        cdef long long remaining_ahead = ahead_qty
        cdef bint inserted = False
        cdef vector[int] owners
        cdef vector[long long] qtys
        cdef vector[long long] order_ids
        cdef Py_ssize_t index
        cdef Py_ssize_t size = <Py_ssize_t>self.owners.size()
        cdef int owner
        cdef long long chunk_qty
        cdef long long chunk_order_id
        cdef long long tail_qty

        for index in range(self.head, size):
            owner = self.owners[index]
            chunk_qty = self.qtys[index]
            chunk_order_id = self.order_ids[index]

            if inserted or owner == OWNER_US:
                owners.push_back(owner)
                qtys.push_back(chunk_qty)
                order_ids.push_back(chunk_order_id)
                continue

            if remaining_ahead >= chunk_qty:
                owners.push_back(owner)
                qtys.push_back(chunk_qty)
                order_ids.push_back(chunk_order_id)
                remaining_ahead -= chunk_qty
                continue

            if remaining_ahead > 0:
                owners.push_back(OWNER_MARKET)
                qtys.push_back(remaining_ahead)
                order_ids.push_back(0)
            owners.push_back(OWNER_US)
            qtys.push_back(qty)
            order_ids.push_back(order_id)
            inserted = True
            tail_qty = chunk_qty - remaining_ahead
            if tail_qty > 0:
                owners.push_back(OWNER_MARKET)
                qtys.push_back(tail_qty)
                order_ids.push_back(0)
            remaining_ahead = 0

        if not inserted:
            owners.push_back(OWNER_US)
            qtys.push_back(qty)
            order_ids.push_back(order_id)

        self.owners = owners
        self.qtys = qtys
        self.order_ids = order_ids
        self.head = 0

    cdef long long _remove_market(self, long long qty, bint from_front):
        cdef long long remaining = qty
        cdef Py_ssize_t index
        cdef long long take
        while remaining and self._market_qty:
            index = self._find_market_index(from_front)
            if index < 0:
                break
            take = self.qtys[index] if self.qtys[index] < remaining else remaining
            self.qtys[index] = self.qtys[index] - take
            self._market_qty -= take
            remaining -= take
            if self.qtys[index] == 0:
                self._erase_chunk(index)
        return remaining

    cdef Py_ssize_t _find_market_index(self, bint from_front):
        cdef Py_ssize_t index
        cdef Py_ssize_t size = <Py_ssize_t>self.owners.size()
        if self.head >= size:
            return -1
        if from_front:
            for index in range(self.head, size):
                if self.owners[index] == OWNER_MARKET:
                    return index
        else:
            for index in range(size - 1, self.head - 1, -1):
                if self.owners[index] == OWNER_MARKET:
                    return index
        return -1

    cdef Py_ssize_t _find_us_index(self, long long order_id):
        cdef Py_ssize_t index
        cdef Py_ssize_t size = <Py_ssize_t>self.owners.size()
        if order_id <= 0:
            raise ValueError("order_id must be positive")
        for index in range(self.head, size):
            if self.owners[index] == OWNER_US and self.order_ids[index] == order_id:
                return index
        return -1

    cdef long long _cancel_our_order(self, long long order_id):
        cdef Py_ssize_t index = self._find_us_index(order_id)
        cdef long long removed
        if index < 0:
            return 0
        removed = self.qtys[index]
        self._our_qty -= removed
        self._erase_chunk(index)
        return removed

    cdef long long _reduce_our_order(self, long long order_id, long long qty):
        cdef Py_ssize_t index
        cdef long long reduced
        if qty <= 0:
            raise ValueError("qty must be positive")
        index = self._find_us_index(order_id)
        if index < 0:
            return 0
        reduced = self.qtys[index] if self.qtys[index] < qty else qty
        self.qtys[index] = self.qtys[index] - reduced
        self._our_qty -= reduced
        if self.qtys[index] == 0:
            self._erase_chunk(index)
        return reduced

    cdef Py_ssize_t _active_size(self):
        return <Py_ssize_t>self.owners.size() - self.head

    cdef void _erase_chunk(self, Py_ssize_t index):
        cdef Py_ssize_t size = <Py_ssize_t>self.owners.size()
        if index < self.head or index >= size:
            raise IndexError("queue chunk index out of range")
        if index == self.head:
            self.head += 1
            self._compact_consumed()
            return
        if index == size - 1:
            self.owners.pop_back()
            self.qtys.pop_back()
            self.order_ids.pop_back()
            return
        self.owners.erase(self.owners.begin() + index)
        self.qtys.erase(self.qtys.begin() + index)
        self.order_ids.erase(self.order_ids.begin() + index)

    cdef void _compact_consumed(self):
        if self.head == 0:
            return
        if self.head < 64 and self.head * 2 < <Py_ssize_t>self.owners.size():
            return
        self.owners.erase(self.owners.begin(), self.owners.begin() + self.head)
        self.qtys.erase(self.qtys.begin(), self.qtys.begin() + self.head)
        self.order_ids.erase(self.order_ids.begin(), self.order_ids.begin() + self.head)
        self.head = 0


cdef class _BookLevelState:
    cdef public object side
    cdef public long long price
    cdef public long long market_qty
    cdef public object queue

    def __init__(self, object side, long long price, long long market_qty=0):
        self.side = side
        self.price = price
        self.market_qty = market_qty
        self.queue = None

    def visible_market_qty(self):
        if self.queue is None:
            return self.market_qty
        return self.queue.visible_market_qty()

    def our_qty(self):
        if self.queue is None:
            return 0
        return self.queue.our_qty()

    def total_qty(self):
        return self.visible_market_qty() + self.our_qty()

    def snapshot(self):
        if self.queue is None:
            if self.market_qty == 0:
                return ()
            return (("market", self.market_qty, None),)
        return self.queue.snapshot()

    def promote(self):
        if self.queue is None:
            self.queue = CythonPriceLevelQueue(self.side, self.price, self.market_qty)
            self.market_qty = 0
        return self.queue


cdef class CythonTypedSideBook:
    """Typed sparse price-level store for one side of the book.

    Bid prices are keyed as negative prices so the ordered C++ map exposes the
    best level at ``begin()`` for both sides.
    """

    cdef public long long side_code
    cdef map[long long, long long] _levels

    def __init__(self, object side):
        self.side_code = _encode_side(side)
        self._levels.clear()

    def __len__(self):
        return <Py_ssize_t>self._levels.size()

    def clear(self):
        self._levels.clear()

    def set_level(self, long long price, long long qty):
        self._set_level(price, qty)

    def delete_level(self, long long price):
        self._delete_level(price)

    def get_market_qty(self, long long price):
        cdef map[long long, long long].iterator it
        self._validate_price(price)
        it = self._levels.find(self._key(price))
        if it == self._levels.end():
            return 0
        return deref(it).second

    def best_price(self):
        if self._levels.empty():
            return None
        return self._best_price_value()

    def snapshot_levels(self):
        cdef list rows = []
        cdef map[long long, long long].iterator it = self._levels.begin()
        while it != self._levels.end():
            rows.append((
                self._price_from_key(deref(it).first),
                deref(it).second,
            ))
            inc(it)
        return tuple(rows)

    cdef void _set_level(self, long long price, long long qty):
        cdef long long key
        self._validate_price(price)
        if qty < 0:
            raise ValueError("qty must be non-negative")
        key = self._key(price)
        if qty == 0:
            self._levels.erase(key)
            return
        self._levels[key] = qty

    cdef void _delete_level(self, long long price):
        self._validate_price(price)
        self._levels.erase(self._key(price))

    cdef long long _best_price_value(self):
        cdef map[long long, long long].iterator it
        it = self._levels.begin()
        return self._price_from_key(deref(it).first)

    cdef long long _key(self, long long price):
        if self.side_code == SIDE_BID:
            return -price
        return price

    cdef long long _price_from_key(self, long long key):
        if self.side_code == SIDE_BID:
            return -key
        return key

    cdef void _validate_price(self, long long price):
        if price <= 0:
            raise ValueError("price must be positive")


cdef class CythonTypedBook:
    """Typed book-level market-data store.

    This is intentionally book-event only. Strategy order queues and lifecycle
    tracking are wired in later waves after level parity is proven.
    """

    cdef CythonTypedSideBook _bids
    cdef CythonTypedSideBook _asks

    def __init__(self):
        self._bids = CythonTypedSideBook(Side.BID)
        self._asks = CythonTypedSideBook(Side.ASK)

    def apply_book_event(self, object event):
        if not isinstance(event, BookLevelEvent):
            raise TypeError(f"unsupported book event: {event!r}")
        self._apply_book_values(
            _encode_side(event.side),
            event.price,
            event.qty,
            event.action is BookAction.DELETE,
        )

    def apply_book_values(
        self,
        long long side,
        long long price,
        long long qty,
        bint delete=False,
    ):
        self._apply_book_values(side, price, qty, delete)

    def best_bid(self):
        if self._bids._levels.empty():
            return None
        return self._bids._best_price_value()

    def best_ask(self):
        if self._asks._levels.empty():
            return None
        return self._asks._best_price_value()

    def snapshot(self, object side):
        if side is Side.BID:
            return self._bids.snapshot_levels()
        if side is Side.ASK:
            return self._asks.snapshot_levels()
        raise ValueError(f"unsupported side: {side!r}")

    def level_qty(self, object side, long long price):
        if side is Side.BID:
            return self._bids.get_market_qty(price)
        if side is Side.ASK:
            return self._asks.get_market_qty(price)
        raise ValueError(f"unsupported side: {side!r}")

    cdef void _apply_book_values(
        self,
        long long side,
        long long price,
        long long qty,
        bint delete,
    ):
        cdef CythonTypedSideBook levels = self._side_book(side)
        if delete:
            levels._delete_level(price)
        else:
            levels._set_level(price, qty)

    cdef CythonTypedSideBook _side_book(self, long long side):
        if side == SIDE_BID:
            return self._bids
        if side == SIDE_ASK:
            return self._asks
        raise ValueError("unsupported encoded side")


cdef class CythonOrderRegistry:
    """Typed user-order lifecycle registry."""

    cdef map[long long, _OrderRecord] _orders

    def __init__(self):
        self._orders.clear()

    def __len__(self):
        return <Py_ssize_t>self._orders.size()

    def accept_order(
        self,
        long long order_id,
        object side,
        long long price,
        long long qty,
        long long accepted_ts_ns,
    ):
        self._accept_order(
            order_id,
            _encode_side(side),
            price,
            qty,
            accepted_ts_ns,
        )

    def apply_fill(self, long long order_id, long long qty):
        self._apply_fill(order_id, qty)

    def cancel_order(self, long long order_id):
        return self._cancel_order(order_id)

    def snapshot_order(self, long long order_id):
        cdef map[long long, _OrderRecord].iterator it = self._orders.find(order_id)
        if it == self._orders.end():
            return None
        return self._record_tuple(deref(it).second)

    def snapshot_orders(self):
        cdef list rows = []
        cdef map[long long, _OrderRecord].iterator it = self._orders.begin()
        while it != self._orders.end():
            rows.append(self._record_tuple(deref(it).second))
            inc(it)
        return tuple(rows)

    cdef bint _lookup_order(self, long long order_id, _OrderRecord* out):
        cdef map[long long, _OrderRecord].iterator it = self._orders.find(order_id)
        if it == self._orders.end():
            return False
        out[0] = deref(it).second
        return True

    cdef bint _lookup_live_order(self, long long order_id, _OrderRecord* out):
        cdef bint found = self._lookup_order(order_id, out)
        if not found:
            return False
        if out[0].status == ORDER_FILLED_CODE or out[0].status == ORDER_CANCELLED_CODE:
            return False
        return True

    cdef void _accept_order(
        self,
        long long order_id,
        long long side_code,
        long long price,
        long long qty,
        long long accepted_ts_ns,
    ):
        cdef _OrderRecord record
        if order_id <= 0:
            raise ValueError("order_id must be positive")
        if side_code != SIDE_BID and side_code != SIDE_ASK:
            raise ValueError("unsupported encoded side")
        if price <= 0:
            raise ValueError("price must be positive")
        if qty <= 0:
            raise ValueError("qty must be positive")
        if accepted_ts_ns < 0:
            raise ValueError("accepted_ts_ns must be non-negative")
        if self._orders.find(order_id) != self._orders.end():
            raise ValueError("duplicate order_id")

        record.order_id = order_id
        record.side_code = side_code
        record.price = price
        record.original_qty = qty
        record.remaining_qty = qty
        record.accepted_ts_ns = accepted_ts_ns
        record.status = ORDER_OPEN_CODE
        self._orders[order_id] = record

    cdef void _apply_fill(self, long long order_id, long long qty):
        cdef map[long long, _OrderRecord].iterator it = self._orders.find(order_id)
        cdef _OrderRecord record
        if qty <= 0:
            raise ValueError("qty must be positive")
        if it == self._orders.end():
            raise KeyError(order_id)
        record = deref(it).second
        if record.status == ORDER_CANCELLED_CODE:
            raise ValueError("cancelled orders cannot be filled")
        if record.status == ORDER_FILLED_CODE:
            raise ValueError("filled orders cannot be filled")
        if qty > record.remaining_qty:
            raise ValueError("fill qty exceeds remaining qty")

        record.remaining_qty -= qty
        if record.remaining_qty == 0:
            record.status = ORDER_FILLED_CODE
        elif record.remaining_qty < record.original_qty:
            record.status = ORDER_PARTIAL_CODE
        else:
            record.status = ORDER_OPEN_CODE
        self._orders[order_id] = record

    cdef bint _cancel_order(self, long long order_id):
        cdef map[long long, _OrderRecord].iterator it = self._orders.find(order_id)
        cdef _OrderRecord record
        if it == self._orders.end():
            return False
        record = deref(it).second
        if record.status == ORDER_FILLED_CODE or record.status == ORDER_CANCELLED_CODE:
            return False
        record.status = ORDER_CANCELLED_CODE
        self._orders[order_id] = record
        return True

    cdef void _apply_user_reduction(self, long long order_id, long long qty):
        cdef map[long long, _OrderRecord].iterator it = self._orders.find(order_id)
        cdef _OrderRecord record
        if qty <= 0:
            raise ValueError("qty must be positive")
        if it == self._orders.end():
            return
        record = deref(it).second
        if record.status == ORDER_FILLED_CODE or record.status == ORDER_CANCELLED_CODE:
            return
        if qty >= record.remaining_qty:
            record.remaining_qty = 0
            record.status = ORDER_CANCELLED_CODE
        else:
            record.remaining_qty -= qty
            record.status = ORDER_PARTIAL_CODE
        self._orders[order_id] = record

    cdef void _replace_live_order(
        self,
        long long order_id,
        long long side_code,
        long long price,
        long long qty,
        long long accepted_ts_ns,
    ):
        cdef map[long long, _OrderRecord].iterator it = self._orders.find(order_id)
        cdef _OrderRecord record
        if order_id <= 0:
            raise ValueError("order_id must be positive")
        if side_code != SIDE_BID and side_code != SIDE_ASK:
            raise ValueError("unsupported encoded side")
        if price <= 0:
            raise ValueError("price must be positive")
        if qty <= 0:
            raise ValueError("qty must be positive")
        if accepted_ts_ns < 0:
            raise ValueError("accepted_ts_ns must be non-negative")
        if it == self._orders.end():
            self._accept_order(order_id, side_code, price, qty, accepted_ts_ns)
            return
        record = deref(it).second
        record.side_code = side_code
        record.price = price
        record.original_qty = qty
        record.remaining_qty = qty
        record.accepted_ts_ns = accepted_ts_ns
        record.status = ORDER_OPEN_CODE
        self._orders[order_id] = record

    cdef tuple _record_tuple(self, _OrderRecord record):
        return (
            record.order_id,
            record.side_code,
            record.price,
            record.original_qty,
            record.remaining_qty,
            record.accepted_ts_ns,
            record.status,
        )


cdef class _TypedLevelStore:
    """Sparse typed side store for queue-bearing replay levels."""

    cdef long long side_code
    cdef map[long long, Py_ssize_t] _index_by_key
    cdef vector[long long] _prices
    cdef vector[long long] _market_qty
    cdef list _queues

    def __init__(self, long long side_code):
        if side_code != SIDE_BID and side_code != SIDE_ASK:
            raise ValueError("unsupported encoded side")
        self.side_code = side_code
        self._index_by_key.clear()
        self._prices.clear()
        self._market_qty.clear()
        self._queues = []

    def __len__(self):
        return <Py_ssize_t>self._index_by_key.size()

    def snapshot_level(self, long long price):
        cdef Py_ssize_t index = self._find_index(price)
        cdef object queue
        if index < 0:
            return ()
        queue = self._queues[index]
        if queue is None:
            if self._market_qty[index] == 0:
                return ()
            return (("market", self._market_qty[index], None),)
        return (<CythonPriceLevelQueue>queue).snapshot()

    def best_price(self):
        if self._index_by_key.empty():
            return None
        return self._price_from_key(deref(self._index_by_key.begin()).first)

    cdef long long _key(self, long long price):
        if self.side_code == SIDE_BID:
            return -price
        return price

    cdef long long _price_from_key(self, long long key):
        if self.side_code == SIDE_BID:
            return -key
        return key

    cdef Py_ssize_t _find_index(self, long long price):
        cdef map[long long, Py_ssize_t].iterator it
        if price <= 0:
            raise ValueError("price must be positive")
        it = self._index_by_key.find(self._key(price))
        if it == self._index_by_key.end():
            return -1
        return deref(it).second

    cdef Py_ssize_t _ensure_index(self, long long price, long long market_qty=0):
        cdef Py_ssize_t index = self._find_index(price)
        if market_qty < 0:
            raise ValueError("market_qty must be non-negative")
        if index >= 0:
            return index
        index = <Py_ssize_t>self._prices.size()
        self._prices.push_back(price)
        self._market_qty.push_back(market_qty)
        self._queues.append(None)
        self._index_by_key[self._key(price)] = index
        return index

    cdef void _delete_index(self, Py_ssize_t index):
        if index < 0 or index >= <Py_ssize_t>self._prices.size():
            return
        self._index_by_key.erase(self._key(self._prices[index]))
        self._market_qty[index] = 0
        self._queues[index] = None

    cdef void _delete_price(self, long long price):
        cdef Py_ssize_t index = self._find_index(price)
        if index >= 0:
            self._delete_index(index)

    cdef long long _visible_market_qty(self, Py_ssize_t index):
        cdef object queue = self._queues[index]
        if queue is None:
            return self._market_qty[index]
        return (<CythonPriceLevelQueue>queue).visible_market_qty()

    cdef long long _our_qty(self, Py_ssize_t index):
        cdef object queue = self._queues[index]
        if queue is None:
            return 0
        return (<CythonPriceLevelQueue>queue).our_qty()

    cdef long long _total_qty(self, Py_ssize_t index):
        return self._visible_market_qty(index) + self._our_qty(index)

    cdef CythonPriceLevelQueue _promote_index(self, Py_ssize_t index):
        cdef object queue = self._queues[index]
        if queue is None:
            queue = CythonPriceLevelQueue(
                _decode_side(self.side_code),
                self._prices[index],
                self._market_qty[index],
            )
            self._queues[index] = queue
            self._market_qty[index] = 0
        return <CythonPriceLevelQueue>queue

    cdef Py_ssize_t _best_index(self):
        if self._index_by_key.empty():
            return -1
        return deref(self._index_by_key.begin()).second

    cdef void _apply_book_values(
        self,
        long long price,
        long long qty,
        bint delete,
        double optimistic_cancel_probability,
    ):
        cdef Py_ssize_t index
        cdef CythonPriceLevelQueue queue
        cdef long long current
        if price <= 0:
            raise ValueError("price must be positive")
        if qty < 0:
            raise ValueError("qty must be non-negative")
        if delete:
            self._delete_price(price)
            return

        index = self._find_index(price)
        if index < 0:
            if qty > 0:
                self._ensure_index(price, qty)
            return

        if self._queues[index] is None:
            if qty > 0:
                self._market_qty[index] = qty
            else:
                self._delete_index(index)
            return

        queue = <CythonPriceLevelQueue>self._queues[index]
        current = queue.visible_market_qty()
        if qty > current:
            queue.append_market(qty - current)
        elif qty < current:
            queue.reduce_market(current - qty, optimistic_cancel_probability)
        if self._total_qty(index) == 0:
            self._delete_index(index)


cdef class CythonTypedReplayEngine:
    """Cython replay backend using typed price lookup and order registry."""

    cdef double placement_ahead_fraction
    cdef double optimistic_cancel_probability
    cdef _TypedLevelStore _bids
    cdef _TypedLevelStore _asks
    cdef CythonOrderRegistry _orders

    def __init__(self, object config=None):
        if config is None:
            self.placement_ahead_fraction = 1.0
            self.optimistic_cancel_probability = 0.0
        else:
            self.placement_ahead_fraction = getattr(
                config,
                "placement_ahead_fraction",
                1.0,
            )
            self.optimistic_cancel_probability = getattr(
                config,
                "optimistic_cancel_probability",
                0.0,
            )
        if not 0.0 <= self.placement_ahead_fraction <= 1.0:
            raise ValueError("placement_ahead_fraction must be between 0 and 1")
        if not 0.0 <= self.optimistic_cancel_probability <= 1.0:
            raise ValueError("optimistic_cancel_probability must be between 0 and 1")
        self._bids = _TypedLevelStore(SIDE_BID)
        self._asks = _TypedLevelStore(SIDE_ASK)
        self._orders = CythonOrderRegistry()

    def apply_market_event(self, object event):
        if isinstance(event, BookLevelEvent):
            self._apply_book_values(
                _encode_side(event.side),
                event.price,
                event.qty,
                event.action is BookAction.DELETE,
            )
            return []
        if isinstance(event, TradeEvent):
            return self._apply_trade_values(
                _encode_side(event.taker_side),
                event.price,
                event.qty,
                event.ts_ns,
            )
        raise TypeError(f"unsupported market event: {event!r}")

    def apply_event(self, object event):
        cdef object market_event
        if isinstance(event, Event):
            market_event = market_event_from_generic(event)
            if market_event is None:
                return []
            return self.apply_market_event(market_event)
        return self.apply_market_event(event)

    def apply_order_action(self, object action):
        if isinstance(action, LimitOrderAction):
            self._apply_limit_values(
                _encode_side(action.side),
                action.price,
                action.order_id,
                action.qty,
                action.ts_ns,
            )
            return []
        if isinstance(action, MarketOrderAction):
            return self._apply_market_order_values(
                _encode_side(action.side),
                action.order_id,
                action.qty,
                action.ts_ns,
            )
        if isinstance(action, CancelOrderAction):
            self._cancel_order_values(action.order_id)
            return []
        if isinstance(action, ReduceOrderAction):
            self._reduce_order_values(action.order_id, action.qty)
            return []
        if isinstance(action, ReplaceOrderAction):
            self._replace_order_values(
                action.order_id,
                _encode_side(action.side),
                action.price,
                action.qty,
                action.ts_ns,
            )
            return []
        raise NotImplementedError(f"unsupported order action: {action!r}")

    def snapshot(self, object side, long long price):
        return self._levels(_encode_side(side)).snapshot_level(price)

    def best_bid(self):
        return self._bids.best_price()

    def best_ask(self):
        return self._asks.best_price()

    def view(self):
        return EngineStateView(self)

    def snapshot_order(self, long long order_id):
        return self._orders.snapshot_order(order_id)

    cdef _TypedLevelStore _levels(self, long long side_code):
        if side_code == SIDE_BID:
            return self._bids
        if side_code == SIDE_ASK:
            return self._asks
        raise ValueError("unsupported encoded side")

    cdef void _apply_book_values(
        self,
        long long side_code,
        long long price,
        long long qty,
        bint delete,
    ):
        self._levels(side_code)._apply_book_values(
            price,
            qty,
            delete,
            self.optimistic_cancel_probability,
        )

    cdef list _apply_trade_values(
        self,
        long long taker_side_code,
        long long price,
        long long qty,
        long long ts_ns,
    ):
        cdef long long resting_side_code = SIDE_BID if taker_side_code == SIDE_ASK else SIDE_ASK
        cdef _TypedLevelStore levels = self._levels(resting_side_code)
        cdef Py_ssize_t index = levels._find_index(price)
        cdef object queue_obj
        cdef list fills
        cdef object fill
        if index < 0:
            return []
        queue_obj = levels._queues[index]
        if queue_obj is None:
            levels._market_qty[index] = max(0, levels._market_qty[index] - qty)
            if levels._market_qty[index] == 0:
                levels._delete_index(index)
            return []
        fills = (<CythonPriceLevelQueue>queue_obj).consume_trade(qty, ts_ns)
        for fill in fills:
            self._orders._apply_fill(fill.order_id, fill.qty)
        if levels._total_qty(index) == 0:
            levels._delete_index(index)
        return fills

    cdef void _apply_trade_values_into_columns(
        self,
        long long taker_side_code,
        long long price,
        long long qty,
        long long ts_ns,
        object out_ts_ns,
        object out_order_id,
        object out_side,
        object out_price,
        object out_qty,
        object out_maker,
    ):
        cdef long long resting_side_code = SIDE_BID if taker_side_code == SIDE_ASK else SIDE_ASK
        cdef _TypedLevelStore levels = self._levels(resting_side_code)
        cdef Py_ssize_t index = levels._find_index(price)
        if index < 0:
            return
        if levels._queues[index] is None:
            levels._market_qty[index] = max(0, levels._market_qty[index] - qty)
            if levels._market_qty[index] == 0:
                levels._delete_index(index)
            return
        self._consume_queue_into_columns(
            <CythonPriceLevelQueue>levels._queues[index],
            qty,
            ts_ns,
            out_ts_ns,
            out_order_id,
            out_side,
            out_price,
            out_qty,
            out_maker,
        )
        if levels._total_qty(index) == 0:
            levels._delete_index(index)

    cdef void _apply_limit_values(
        self,
        long long side_code,
        long long price,
        long long order_id,
        long long qty,
        long long ts_ns,
    ):
        cdef _TypedLevelStore levels = self._levels(side_code)
        cdef Py_ssize_t index = levels._ensure_index(price, 0)
        cdef CythonPriceLevelQueue queue = levels._promote_index(index)
        self._orders._accept_order(order_id, side_code, price, qty, ts_ns)
        queue.insert_our_order(order_id, qty, self.placement_ahead_fraction)

    cdef bint _cancel_order_values(self, long long order_id):
        cdef _OrderRecord record
        cdef _TypedLevelStore levels
        cdef Py_ssize_t index
        cdef CythonPriceLevelQueue queue
        cdef long long removed
        if not self._orders._lookup_live_order(order_id, &record):
            return False
        levels = self._levels(record.side_code)
        index = levels._find_index(record.price)
        if index < 0 or levels._queues[index] is None:
            self._orders._cancel_order(order_id)
            return False
        queue = <CythonPriceLevelQueue>levels._queues[index]
        removed = queue._cancel_our_order(order_id)
        self._orders._cancel_order(order_id)
        if levels._total_qty(index) == 0:
            levels._delete_index(index)
        return removed > 0

    cdef long long _reduce_order_values(self, long long order_id, long long qty):
        cdef _OrderRecord record
        cdef _TypedLevelStore levels
        cdef Py_ssize_t index
        cdef CythonPriceLevelQueue queue
        cdef long long reduced
        if qty <= 0:
            raise ValueError("qty must be positive")
        if not self._orders._lookup_live_order(order_id, &record):
            return 0
        levels = self._levels(record.side_code)
        index = levels._find_index(record.price)
        if index < 0 or levels._queues[index] is None:
            return 0
        queue = <CythonPriceLevelQueue>levels._queues[index]
        reduced = queue._reduce_our_order(order_id, qty)
        if reduced:
            self._orders._apply_user_reduction(order_id, reduced)
        if levels._total_qty(index) == 0:
            levels._delete_index(index)
        return reduced

    cdef bint _replace_order_values(
        self,
        long long order_id,
        long long new_side_code,
        long long new_price,
        long long new_qty,
        long long ts_ns,
    ):
        cdef _OrderRecord record
        cdef _TypedLevelStore old_levels
        cdef _TypedLevelStore new_levels
        cdef Py_ssize_t old_index
        cdef Py_ssize_t new_index
        cdef CythonPriceLevelQueue queue
        cdef long long reduction
        if new_price <= 0:
            raise ValueError("price must be positive")
        if new_qty <= 0:
            raise ValueError("qty must be positive")
        if ts_ns < 0:
            raise ValueError("ts_ns must be non-negative")
        if not self._orders._lookup_live_order(order_id, &record):
            return False
        old_levels = self._levels(record.side_code)
        old_index = old_levels._find_index(record.price)
        if old_index < 0 or old_levels._queues[old_index] is None:
            return False
        queue = <CythonPriceLevelQueue>old_levels._queues[old_index]

        if (
            record.side_code == new_side_code
            and record.price == new_price
            and new_qty <= record.remaining_qty
        ):
            reduction = record.remaining_qty - new_qty
            if reduction:
                queue._reduce_our_order(order_id, reduction)
                self._orders._apply_user_reduction(order_id, reduction)
                if old_levels._total_qty(old_index) == 0:
                    old_levels._delete_index(old_index)
            return True

        queue._cancel_our_order(order_id)
        if old_levels._total_qty(old_index) == 0:
            old_levels._delete_index(old_index)
        self._orders._replace_live_order(
            order_id,
            new_side_code,
            new_price,
            new_qty,
            ts_ns,
        )
        new_levels = self._levels(new_side_code)
        new_index = new_levels._ensure_index(new_price, 0)
        queue = new_levels._promote_index(new_index)
        queue.insert_our_order(order_id, new_qty, self.placement_ahead_fraction)
        return True

    cdef object _best_price(self, long long side_code):
        cdef _TypedLevelStore levels = self._levels(side_code)
        if levels._index_by_key.empty():
            return None
        return levels._price_from_key(deref(levels._index_by_key.begin()).first)

    cdef list _apply_market_order_values(
        self,
        long long side_code,
        long long order_id,
        long long qty,
        long long ts_ns,
    ):
        cdef long long remaining
        cdef long long take
        cdef long long resting_side_code
        cdef _TypedLevelStore levels
        cdef Py_ssize_t index
        cdef long long price
        cdef list fills = []
        cdef object fill
        if order_id <= 0:
            raise ValueError("order_id must be positive")
        if qty <= 0:
            raise ValueError("qty must be positive")
        if ts_ns < 0:
            raise ValueError("ts_ns must be non-negative")

        remaining = qty
        resting_side_code = SIDE_ASK if side_code == SIDE_BID else SIDE_BID
        levels = self._levels(resting_side_code)
        while remaining:
            index = levels._best_index()
            if index < 0:
                break
            price = levels._prices[index]
            take = levels._total_qty(index)
            if take > remaining:
                take = remaining
            if take == 0:
                levels._delete_index(index)
                continue
            fills.append(
                FillEvent(
                    ts_ns=ts_ns,
                    order_id=order_id,
                    side=_decode_side(side_code),
                    price=price,
                    qty=take,
                    maker=False,
                )
            )
            if levels._queues[index] is None:
                levels._market_qty[index] = max(0, levels._market_qty[index] - take)
            else:
                for fill in (<CythonPriceLevelQueue>levels._queues[index]).consume_trade(take, ts_ns):
                    self._orders._apply_fill(fill.order_id, fill.qty)
                    fills.append(fill)
            remaining -= take
            if levels._total_qty(index) == 0:
                levels._delete_index(index)
        return fills

    cdef void _apply_market_order_values_into_columns(
        self,
        long long side_code,
        long long order_id,
        long long qty,
        long long ts_ns,
        object out_ts_ns,
        object out_order_id,
        object out_side,
        object out_price,
        object out_qty,
        object out_maker,
    ):
        cdef long long remaining
        cdef long long take
        cdef long long resting_side_code
        cdef _TypedLevelStore levels
        cdef Py_ssize_t index
        cdef long long price
        if order_id <= 0:
            raise ValueError("order_id must be positive")
        if qty <= 0:
            raise ValueError("qty must be positive")
        if ts_ns < 0:
            raise ValueError("ts_ns must be non-negative")

        remaining = qty
        resting_side_code = SIDE_ASK if side_code == SIDE_BID else SIDE_BID
        levels = self._levels(resting_side_code)
        while remaining:
            index = levels._best_index()
            if index < 0:
                break
            price = levels._prices[index]
            take = levels._total_qty(index)
            if take > remaining:
                take = remaining
            if take == 0:
                levels._delete_index(index)
                continue
            out_ts_ns.append(ts_ns)
            out_order_id.append(order_id)
            out_side.append(side_code)
            out_price.append(price)
            out_qty.append(take)
            out_maker.append(0)
            if levels._queues[index] is None:
                levels._market_qty[index] = max(0, levels._market_qty[index] - take)
            else:
                self._consume_queue_into_columns(
                    <CythonPriceLevelQueue>levels._queues[index],
                    take,
                    ts_ns,
                    out_ts_ns,
                    out_order_id,
                    out_side,
                    out_price,
                    out_qty,
                    out_maker,
                )
            remaining -= take
            if levels._total_qty(index) == 0:
                levels._delete_index(index)

    cdef void _consume_queue_into_columns(
        self,
        CythonPriceLevelQueue queue,
        long long qty,
        long long ts_ns,
        object out_ts_ns,
        object out_order_id,
        object out_side,
        object out_price,
        object out_qty,
        object out_maker,
    ):
        cdef long long remaining
        cdef long long take
        cdef int owner
        cdef long long order_id
        if qty < 0:
            raise ValueError("qty must be non-negative")
        remaining = qty
        while remaining and queue._active_size() > 0:
            owner = queue.owners[queue.head]
            take = queue.qtys[queue.head] if queue.qtys[queue.head] < remaining else remaining
            if owner == OWNER_US:
                order_id = queue.order_ids[queue.head]
                out_ts_ns.append(ts_ns)
                out_order_id.append(order_id)
                out_side.append(queue.side_code)
                out_price.append(queue.price)
                out_qty.append(take)
                out_maker.append(1)
                queue._our_qty -= take
                self._orders._apply_fill(order_id, take)
            else:
                queue._market_qty -= take
            queue.qtys[queue.head] = queue.qtys[queue.head] - take
            remaining -= take
            if queue.qtys[queue.head] == 0:
                queue._erase_chunk(queue.head)


cdef class CythonReplayEngine:
    """Parallel Cython replay backend with the Python backend contract shape."""

    cdef double placement_ahead_fraction
    cdef double optimistic_cancel_probability
    cdef dict _bids
    cdef dict _asks

    def __init__(self, object config=None):
        if config is None:
            self.placement_ahead_fraction = 1.0
            self.optimistic_cancel_probability = 0.0
        else:
            self.placement_ahead_fraction = getattr(
                config,
                "placement_ahead_fraction",
                1.0,
            )
            self.optimistic_cancel_probability = getattr(
                config,
                "optimistic_cancel_probability",
                0.0,
            )
        if not 0.0 <= self.placement_ahead_fraction <= 1.0:
            raise ValueError("placement_ahead_fraction must be between 0 and 1")
        if not 0.0 <= self.optimistic_cancel_probability <= 1.0:
            raise ValueError("optimistic_cancel_probability must be between 0 and 1")
        self._bids = {}
        self._asks = {}

    @staticmethod
    def supported_fixture_names():
        return [
            "ask_side_maker_fill",
            "delete_pure_level",
            "exhausted_reduction_keeps_us",
            "multiple_our_orders_fill_in_order",
            "pure_market_trade",
            "promotion_maker_fill",
            "reduction_then_fill",
        ]

    def apply_market_event(self, object event):
        if isinstance(event, BookLevelEvent):
            self._apply_book_values(
                event.side,
                event.price,
                event.qty,
                event.action is BookAction.DELETE,
            )
            return []
        if isinstance(event, TradeEvent):
            return self._apply_trade_values(
                event.taker_side,
                event.price,
                event.qty,
                event.ts_ns,
            )
        raise TypeError(f"unsupported market event: {event!r}")

    def apply_event(self, object event):
        cdef object market_event
        if isinstance(event, Event):
            market_event = market_event_from_generic(event)
            if market_event is None:
                return []
            return self.apply_market_event(market_event)
        return self.apply_market_event(event)

    def apply_order_action(self, object action):
        if isinstance(action, LimitOrderAction):
            self._apply_limit_values(
                action.side,
                action.price,
                action.order_id,
                action.qty,
            )
            return []
        if isinstance(action, MarketOrderAction):
            return self._apply_market_order_values(
                action.side,
                action.order_id,
                action.qty,
                action.ts_ns,
            )
        if isinstance(action, CancelOrderAction):
            self._cancel_order_values(action.order_id)
            return []
        if isinstance(action, ReduceOrderAction):
            self._reduce_order_values(action.order_id, action.qty)
            return []
        if isinstance(action, ReplaceOrderAction):
            self._replace_order_values(
                action.order_id,
                action.side,
                action.price,
                action.qty,
                action.ts_ns,
            )
            return []
        raise NotImplementedError(f"unsupported order action: {action!r}")

    def snapshot(self, object side, long long price):
        cdef dict levels = self._levels(side)
        cdef object state = levels.get(price)
        if state is None:
            return ()
        return state.snapshot()

    def best_bid(self):
        return self._best_price(Side.BID)

    def best_ask(self):
        return self._best_price(Side.ASK)

    def view(self):
        return EngineStateView(self)

    cdef dict _levels(self, object side):
        if side is Side.BID:
            return self._bids
        if side is Side.ASK:
            return self._asks
        raise ValueError(f"unsupported side: {side!r}")

    cdef void _apply_book_values(
        self,
        object side,
        long long price,
        long long qty,
        bint delete,
    ):
        cdef dict levels = self._levels(side)
        cdef object state
        cdef object queue
        cdef long long current

        if delete:
            levels.pop(price, None)
            return

        state = levels.get(price)
        if state is None:
            if qty > 0:
                levels[price] = _BookLevelState(side, price, qty)
            return

        if state.queue is None:
            if qty > 0:
                state.market_qty = qty
            else:
                levels.pop(price, None)
            return

        queue = state.queue
        current = queue.visible_market_qty()
        if qty > current:
            queue.append_market(qty - current)
        elif qty < current:
            queue.reduce_market(
                current - qty,
                self.optimistic_cancel_probability,
            )
        if state.total_qty() == 0:
            levels.pop(price, None)

    cdef list _apply_trade_values(
        self,
        object taker_side,
        long long price,
        long long qty,
        long long ts_ns,
    ):
        cdef object resting_side = Side.BID if taker_side is Side.ASK else Side.ASK
        cdef dict levels = self._levels(resting_side)
        cdef object state = levels.get(price)
        cdef list fills
        if state is None:
            return []
        if state.queue is None:
            state.market_qty = max(0, state.market_qty - qty)
            if state.market_qty == 0:
                levels.pop(price, None)
            return []
        fills = state.queue.consume_trade(qty, ts_ns)
        if state.total_qty() == 0:
            levels.pop(price, None)
        return fills

    cdef void _apply_trade_values_into_columns(
        self,
        object taker_side,
        long long price,
        long long qty,
        long long ts_ns,
        object out_ts_ns,
        object out_order_id,
        object out_side,
        object out_price,
        object out_qty,
        object out_maker,
    ):
        cdef object resting_side = Side.BID if taker_side is Side.ASK else Side.ASK
        cdef dict levels = self._levels(resting_side)
        cdef object state = levels.get(price)
        cdef CythonPriceLevelQueue queue
        if state is None:
            return
        if state.queue is None:
            state.market_qty = max(0, state.market_qty - qty)
            if state.market_qty == 0:
                levels.pop(price, None)
            return
        queue = <CythonPriceLevelQueue>state.queue
        queue._consume_trade_into_columns(
            qty,
            ts_ns,
            out_ts_ns,
            out_order_id,
            out_side,
            out_price,
            out_qty,
            out_maker,
        )
        if state.total_qty() == 0:
            levels.pop(price, None)

    cdef void _apply_limit_values(
        self,
        object side,
        long long price,
        long long order_id,
        long long qty,
    ):
        cdef dict levels = self._levels(side)
        cdef object state = levels.get(price)
        cdef object queue
        if state is None:
            state = _BookLevelState(side, price, 0)
            levels[price] = state
        queue = state.promote()
        queue.insert_our_order(
            order_id,
            qty,
            self.placement_ahead_fraction,
        )

    cdef object _find_order_location(self, long long order_id):
        cdef object side
        cdef dict levels
        cdef object price
        cdef object state
        cdef object qty
        cdef CythonPriceLevelQueue queue
        if order_id <= 0:
            raise ValueError("order_id must be positive")
        for side in (Side.BID, Side.ASK):
            levels = self._levels(side)
            for price, state in levels.items():
                if state.queue is None:
                    continue
                queue = <CythonPriceLevelQueue>state.queue
                qty = queue.our_order_qty(order_id)
                if qty is not None:
                    return side, price, state, qty
        return None

    cdef bint _cancel_order_values(self, long long order_id):
        cdef object found = self._find_order_location(order_id)
        cdef object side
        cdef object price
        cdef object state
        cdef object qty
        cdef CythonPriceLevelQueue queue
        cdef long long removed
        if found is None:
            return False
        side, price, state, qty = found
        queue = <CythonPriceLevelQueue>state.queue
        removed = queue._cancel_our_order(order_id)
        if state.total_qty() == 0:
            self._levels(side).pop(price, None)
        return removed > 0

    cdef long long _reduce_order_values(self, long long order_id, long long qty):
        cdef object found = self._find_order_location(order_id)
        cdef object side
        cdef object price
        cdef object state
        cdef object current_qty
        cdef CythonPriceLevelQueue queue
        cdef long long reduced
        if qty <= 0:
            raise ValueError("qty must be positive")
        if found is None:
            return 0
        side, price, state, current_qty = found
        queue = <CythonPriceLevelQueue>state.queue
        reduced = queue._reduce_our_order(order_id, qty)
        if state.total_qty() == 0:
            self._levels(side).pop(price, None)
        return reduced

    cdef bint _replace_order_values(
        self,
        long long order_id,
        object new_side,
        long long new_price,
        long long new_qty,
        long long ts_ns,
    ):
        cdef object found = self._find_order_location(order_id)
        cdef object side
        cdef object price
        cdef object state
        cdef object current_qty
        cdef CythonPriceLevelQueue queue
        cdef long long reduction
        if new_price <= 0:
            raise ValueError("price must be positive")
        if new_qty <= 0:
            raise ValueError("qty must be positive")
        if ts_ns < 0:
            raise ValueError("ts_ns must be non-negative")
        if found is None:
            return False
        side, price, state, current_qty = found
        queue = <CythonPriceLevelQueue>state.queue

        if side is new_side and price == new_price and new_qty <= current_qty:
            reduction = <long long>current_qty - new_qty
            if reduction:
                queue._reduce_our_order(order_id, reduction)
                if state.total_qty() == 0:
                    self._levels(side).pop(price, None)
            return True

        queue._cancel_our_order(order_id)
        if state.total_qty() == 0:
            self._levels(side).pop(price, None)
        self._apply_limit_values(new_side, new_price, order_id, new_qty)
        return True

    cdef object _best_price(self, object side):
        cdef dict levels = self._levels(side)
        cdef object price
        cdef object state
        cdef object best = None
        if side is Side.BID:
            for price, state in levels.items():
                if state.total_qty() <= 0:
                    continue
                if best is None or price > best:
                    best = price
            return best
        if side is Side.ASK:
            for price, state in levels.items():
                if state.total_qty() <= 0:
                    continue
                if best is None or price < best:
                    best = price
            return best
        raise ValueError(f"unsupported side: {side!r}")

    cdef list _apply_market_order_values(
        self,
        object side,
        long long order_id,
        long long qty,
        long long ts_ns,
    ):
        cdef long long remaining
        cdef long long take
        cdef object resting_side
        cdef dict levels
        cdef object price
        cdef object state
        cdef list fills = []
        if order_id <= 0:
            raise ValueError("order_id must be positive")
        if qty <= 0:
            raise ValueError("qty must be positive")
        if ts_ns < 0:
            raise ValueError("ts_ns must be non-negative")

        remaining = qty
        resting_side = Side.ASK if side is Side.BID else Side.BID
        levels = self._levels(resting_side)

        while remaining:
            price = self._best_price(resting_side)
            if price is None:
                break
            state = levels[price]
            take = state.total_qty()
            if take > remaining:
                take = remaining
            if take == 0:
                levels.pop(price, None)
                continue

            fills.append(
                FillEvent(
                    ts_ns=ts_ns,
                    order_id=order_id,
                    side=side,
                    price=price,
                    qty=take,
                    maker=False,
                )
            )
            if state.queue is None:
                state.market_qty = max(0, state.market_qty - take)
            else:
                fills.extend(state.queue.consume_trade(take, ts_ns))
            remaining -= take

            if state.total_qty() == 0:
                levels.pop(price, None)

        return fills

    cdef void _apply_market_order_values_into_columns(
        self,
        long long side_code,
        long long order_id,
        long long qty,
        long long ts_ns,
        object out_ts_ns,
        object out_order_id,
        object out_side,
        object out_price,
        object out_qty,
        object out_maker,
    ):
        cdef long long remaining
        cdef long long take
        cdef object side = _decode_side(side_code)
        cdef object resting_side
        cdef dict levels
        cdef object price
        cdef object state
        cdef CythonPriceLevelQueue queue
        if order_id <= 0:
            raise ValueError("order_id must be positive")
        if qty <= 0:
            raise ValueError("qty must be positive")
        if ts_ns < 0:
            raise ValueError("ts_ns must be non-negative")

        remaining = qty
        resting_side = Side.ASK if side is Side.BID else Side.BID
        levels = self._levels(resting_side)

        while remaining:
            price = self._best_price(resting_side)
            if price is None:
                break
            state = levels[price]
            take = state.total_qty()
            if take > remaining:
                take = remaining
            if take == 0:
                levels.pop(price, None)
                continue

            out_ts_ns.append(ts_ns)
            out_order_id.append(order_id)
            out_side.append(side_code)
            out_price.append(price)
            out_qty.append(take)
            out_maker.append(0)

            if state.queue is None:
                state.market_qty = max(0, state.market_qty - take)
            else:
                queue = <CythonPriceLevelQueue>state.queue
                queue._consume_trade_into_columns(
                    take,
                    ts_ns,
                    out_ts_ns,
                    out_order_id,
                    out_side,
                    out_price,
                    out_qty,
                    out_maker,
                )
            remaining -= take

            if state.total_qty() == 0:
                levels.pop(price, None)


cdef object _decode_side(long long side):
    if side == SIDE_BID:
        return Side.BID
    if side == SIDE_ASK:
        return Side.ASK
    raise ValueError("unsupported encoded side")


cdef long long _encode_side(object side):
    if side is Side.BID:
        return SIDE_BID
    if side is Side.ASK:
        return SIDE_ASK
    raise ValueError(f"unsupported side: {side!r}")


cpdef tuple run_typed_book_event_batches(
    long long[:] market_kind,
    long long[:] market_side,
    long long[:] market_price,
    long long[:] market_qty,
):
    """Apply book-level rows to the typed book and return final summary state."""
    cdef Py_ssize_t market_size = market_kind.shape[0]
    cdef Py_ssize_t market_index
    cdef CythonTypedBook book = CythonTypedBook()
    cdef object best_bid
    cdef object best_ask

    if (
        market_side.shape[0] != market_size
        or market_price.shape[0] != market_size
        or market_qty.shape[0] != market_size
    ):
        raise ValueError("market batch fields must have matching lengths")

    for market_index in range(market_size):
        if market_kind[market_index] == KIND_BOOK:
            book._apply_book_values(
                market_side[market_index],
                market_price[market_index],
                market_qty[market_index],
                False,
            )
        elif market_kind[market_index] == KIND_BOOK_DELETE:
            book._apply_book_values(
                market_side[market_index],
                market_price[market_index],
                market_qty[market_index],
                True,
            )
        else:
            raise ValueError("typed book batch only supports book events")

    best_bid = book.best_bid()
    best_ask = book.best_ask()
    return best_bid, best_ask, len(book._bids), len(book._asks)


cpdef tuple run_queue_replay_batches(
    long long[:] market_ts_ns,
    long long[:] market_kind,
    long long[:] market_side,
    long long[:] market_price,
    long long[:] market_qty,
    long long[:] action_ts_ns,
    long long[:] action_kind,
    long long[:] action_order_id,
    long long[:] action_side,
    long long[:] action_price,
    long long[:] action_qty,
    double placement_ahead_fraction,
    double optimistic_cancel_probability,
):
    """Run typed market and limit-action rows through the Cython queue backend."""
    cdef Py_ssize_t market_size = market_ts_ns.shape[0]
    cdef Py_ssize_t action_size = action_ts_ns.shape[0]
    cdef Py_ssize_t market_index = 0
    cdef Py_ssize_t action_index = 0
    cdef CythonReplayEngine engine = CythonReplayEngine(None)
    cdef object side

    if (
        market_kind.shape[0] != market_size
        or market_side.shape[0] != market_size
        or market_price.shape[0] != market_size
        or market_qty.shape[0] != market_size
    ):
        raise ValueError("market batch fields must have matching lengths")
    if (
        action_kind.shape[0] != action_size
        or action_order_id.shape[0] != action_size
        or action_side.shape[0] != action_size
        or action_price.shape[0] != action_size
        or action_qty.shape[0] != action_size
    ):
        raise ValueError("action batch fields must have matching lengths")
    if not 0.0 <= placement_ahead_fraction <= 1.0:
        raise ValueError("placement_ahead_fraction must be between 0 and 1")
    if not 0.0 <= optimistic_cancel_probability <= 1.0:
        raise ValueError("optimistic_cancel_probability must be between 0 and 1")

    engine.placement_ahead_fraction = placement_ahead_fraction
    engine.optimistic_cancel_probability = optimistic_cancel_probability

    out_ts_ns = array("q")
    out_order_id = array("q")
    out_side = array("q")
    out_price = array("q")
    out_qty = array("q")
    out_maker = array("q")

    while market_index < market_size or action_index < action_size:
        if action_index >= action_size or (
            market_index < market_size
            and market_ts_ns[market_index] <= action_ts_ns[action_index]
        ):
            if market_kind[market_index] == KIND_BOOK:
                engine._apply_book_values(
                    _decode_side(market_side[market_index]),
                    market_price[market_index],
                    market_qty[market_index],
                    False,
                )
            elif market_kind[market_index] == KIND_BOOK_DELETE:
                engine._apply_book_values(
                    _decode_side(market_side[market_index]),
                    market_price[market_index],
                    market_qty[market_index],
                    True,
                )
            elif market_kind[market_index] == KIND_TRADE:
                engine._apply_trade_values_into_columns(
                    _decode_side(market_side[market_index]),
                    market_price[market_index],
                    market_qty[market_index],
                    market_ts_ns[market_index],
                    out_ts_ns,
                    out_order_id,
                    out_side,
                    out_price,
                    out_qty,
                    out_maker,
                )
            else:
                raise ValueError("unsupported market event kind")
            market_index += 1
        else:
            if action_kind[action_index] == ACTION_LIMIT:
                side = _decode_side(action_side[action_index])
                engine._apply_limit_values(
                    side,
                    action_price[action_index],
                    action_order_id[action_index],
                    action_qty[action_index],
                )
            elif action_kind[action_index] == ACTION_MARKET:
                engine._apply_market_order_values_into_columns(
                    action_side[action_index],
                    action_order_id[action_index],
                    action_qty[action_index],
                    action_ts_ns[action_index],
                    out_ts_ns,
                    out_order_id,
                    out_side,
                    out_price,
                    out_qty,
                    out_maker,
                )
            elif action_kind[action_index] == ACTION_CANCEL:
                engine._cancel_order_values(action_order_id[action_index])
            elif action_kind[action_index] == ACTION_REDUCE:
                engine._reduce_order_values(
                    action_order_id[action_index],
                    action_qty[action_index],
                )
            elif action_kind[action_index] == ACTION_REPLACE:
                engine._replace_order_values(
                    action_order_id[action_index],
                    _decode_side(action_side[action_index]),
                    action_price[action_index],
                    action_qty[action_index],
                    action_ts_ns[action_index],
                )
            else:
                raise ValueError("unsupported action kind")
            action_index += 1

    return out_ts_ns, out_order_id, out_side, out_price, out_qty, out_maker


cpdef tuple run_typed_queue_replay_batches(
    long long[:] market_ts_ns,
    long long[:] market_kind,
    long long[:] market_side,
    long long[:] market_price,
    long long[:] market_qty,
    long long[:] action_ts_ns,
    long long[:] action_kind,
    long long[:] action_order_id,
    long long[:] action_side,
    long long[:] action_price,
    long long[:] action_qty,
    double placement_ahead_fraction,
    double optimistic_cancel_probability,
):
    """Run rows through the typed price-store replay backend."""
    cdef Py_ssize_t market_size = market_ts_ns.shape[0]
    cdef Py_ssize_t action_size = action_ts_ns.shape[0]
    cdef Py_ssize_t market_index = 0
    cdef Py_ssize_t action_index = 0
    cdef CythonTypedReplayEngine engine = CythonTypedReplayEngine(None)

    if (
        market_kind.shape[0] != market_size
        or market_side.shape[0] != market_size
        or market_price.shape[0] != market_size
        or market_qty.shape[0] != market_size
    ):
        raise ValueError("market batch fields must have matching lengths")
    if (
        action_kind.shape[0] != action_size
        or action_order_id.shape[0] != action_size
        or action_side.shape[0] != action_size
        or action_price.shape[0] != action_size
        or action_qty.shape[0] != action_size
    ):
        raise ValueError("action batch fields must have matching lengths")
    if not 0.0 <= placement_ahead_fraction <= 1.0:
        raise ValueError("placement_ahead_fraction must be between 0 and 1")
    if not 0.0 <= optimistic_cancel_probability <= 1.0:
        raise ValueError("optimistic_cancel_probability must be between 0 and 1")

    engine.placement_ahead_fraction = placement_ahead_fraction
    engine.optimistic_cancel_probability = optimistic_cancel_probability

    out_ts_ns = array("q")
    out_order_id = array("q")
    out_side = array("q")
    out_price = array("q")
    out_qty = array("q")
    out_maker = array("q")

    while market_index < market_size or action_index < action_size:
        if action_index >= action_size or (
            market_index < market_size
            and market_ts_ns[market_index] <= action_ts_ns[action_index]
        ):
            if market_kind[market_index] == KIND_BOOK:
                engine._apply_book_values(
                    market_side[market_index],
                    market_price[market_index],
                    market_qty[market_index],
                    False,
                )
            elif market_kind[market_index] == KIND_BOOK_DELETE:
                engine._apply_book_values(
                    market_side[market_index],
                    market_price[market_index],
                    market_qty[market_index],
                    True,
                )
            elif market_kind[market_index] == KIND_TRADE:
                engine._apply_trade_values_into_columns(
                    market_side[market_index],
                    market_price[market_index],
                    market_qty[market_index],
                    market_ts_ns[market_index],
                    out_ts_ns,
                    out_order_id,
                    out_side,
                    out_price,
                    out_qty,
                    out_maker,
                )
            else:
                raise ValueError("unsupported market event kind")
            market_index += 1
        else:
            if action_kind[action_index] == ACTION_LIMIT:
                engine._apply_limit_values(
                    action_side[action_index],
                    action_price[action_index],
                    action_order_id[action_index],
                    action_qty[action_index],
                    action_ts_ns[action_index],
                )
            elif action_kind[action_index] == ACTION_MARKET:
                engine._apply_market_order_values_into_columns(
                    action_side[action_index],
                    action_order_id[action_index],
                    action_qty[action_index],
                    action_ts_ns[action_index],
                    out_ts_ns,
                    out_order_id,
                    out_side,
                    out_price,
                    out_qty,
                    out_maker,
                )
            elif action_kind[action_index] == ACTION_CANCEL:
                engine._cancel_order_values(action_order_id[action_index])
            elif action_kind[action_index] == ACTION_REDUCE:
                engine._reduce_order_values(
                    action_order_id[action_index],
                    action_qty[action_index],
                )
            elif action_kind[action_index] == ACTION_REPLACE:
                engine._replace_order_values(
                    action_order_id[action_index],
                    action_side[action_index],
                    action_price[action_index],
                    action_qty[action_index],
                    action_ts_ns[action_index],
                )
            else:
                raise ValueError("unsupported action kind")
            action_index += 1

    return out_ts_ns, out_order_id, out_side, out_price, out_qty, out_maker


cpdef tuple run_one_shot_limit_replay_batches(
    long long[:] market_ts_ns,
    long long[:] market_kind,
    long long[:] market_side,
    long long[:] market_price,
    long long[:] market_qty,
    long long order_id,
    long long order_side,
    long long order_price,
    long long order_qty,
    double placement_ahead_fraction,
    double optimistic_cancel_probability,
):
    """Run a typed replay loop with a compiled one-shot limit policy."""
    cdef Py_ssize_t market_size = market_ts_ns.shape[0]
    cdef Py_ssize_t market_index
    cdef CythonReplayEngine engine = CythonReplayEngine(None)
    cdef bint sent = False
    cdef object decoded_order_side

    if (
        market_kind.shape[0] != market_size
        or market_side.shape[0] != market_size
        or market_price.shape[0] != market_size
        or market_qty.shape[0] != market_size
    ):
        raise ValueError("market batch fields must have matching lengths")
    if order_id <= 0:
        raise ValueError("order_id must be positive")
    if order_price <= 0:
        raise ValueError("order_price must be positive")
    if order_qty <= 0:
        raise ValueError("order_qty must be positive")
    if not 0.0 <= placement_ahead_fraction <= 1.0:
        raise ValueError("placement_ahead_fraction must be between 0 and 1")
    if not 0.0 <= optimistic_cancel_probability <= 1.0:
        raise ValueError("optimistic_cancel_probability must be between 0 and 1")

    decoded_order_side = _decode_side(order_side)
    engine.placement_ahead_fraction = placement_ahead_fraction
    engine.optimistic_cancel_probability = optimistic_cancel_probability

    out_action_ts_ns = array("q")
    out_action_kind = array("q")
    out_action_order_id = array("q")
    out_action_side = array("q")
    out_action_price = array("q")
    out_action_qty = array("q")

    out_fill_ts_ns = array("q")
    out_fill_order_id = array("q")
    out_fill_side = array("q")
    out_fill_price = array("q")
    out_fill_qty = array("q")
    out_fill_maker = array("q")

    for market_index in range(market_size):
        if market_kind[market_index] == KIND_BOOK:
            engine._apply_book_values(
                _decode_side(market_side[market_index]),
                market_price[market_index],
                market_qty[market_index],
                False,
            )
        elif market_kind[market_index] == KIND_BOOK_DELETE:
            engine._apply_book_values(
                _decode_side(market_side[market_index]),
                market_price[market_index],
                market_qty[market_index],
                True,
            )
        elif market_kind[market_index] == KIND_TRADE:
            engine._apply_trade_values_into_columns(
                _decode_side(market_side[market_index]),
                market_price[market_index],
                market_qty[market_index],
                market_ts_ns[market_index],
                out_fill_ts_ns,
                out_fill_order_id,
                out_fill_side,
                out_fill_price,
                out_fill_qty,
                out_fill_maker,
            )
        else:
            raise ValueError("unsupported market event kind")

        if not sent:
            sent = True
            out_action_ts_ns.append(market_ts_ns[market_index])
            out_action_kind.append(ACTION_LIMIT)
            out_action_order_id.append(order_id)
            out_action_side.append(order_side)
            out_action_price.append(order_price)
            out_action_qty.append(order_qty)
            engine._apply_limit_values(
                decoded_order_side,
                order_price,
                order_id,
                order_qty,
            )

    return (
        (
            out_action_ts_ns,
            out_action_kind,
            out_action_order_id,
            out_action_side,
            out_action_price,
            out_action_qty,
        ),
        (
            out_fill_ts_ns,
            out_fill_order_id,
            out_fill_side,
            out_fill_price,
            out_fill_qty,
            out_fill_maker,
        ),
    )
