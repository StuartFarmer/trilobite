# cython: language_level=3

from array import array


DEF KIND_BOOK = 1
DEF SIDE_BID = 1
DEF SIDE_ASK = 2
DEF ACTION_QUOTE_BID = 1


cpdef tuple run_quoteable_spread_loop(
    long long[:] ts_ns,
    long long[:] kind,
    long long[:] side,
    long long[:] price,
    long long[:] qty,
    long long max_spread,
    long long order_qty,
):
    """Run a typed quoteable-spread loop and return primitive action columns."""
    cdef Py_ssize_t size = ts_ns.shape[0]
    cdef Py_ssize_t index
    cdef long long best_bid = 0
    cdef long long best_ask = 0
    cdef long long event_side
    cdef long long event_price
    cdef long long event_qty

    if (
        kind.shape[0] != size
        or side.shape[0] != size
        or price.shape[0] != size
        or qty.shape[0] != size
    ):
        raise ValueError("event batch fields must have matching lengths")
    if max_spread < 0:
        raise ValueError("max_spread must be non-negative")
    if order_qty <= 0:
        raise ValueError("order_qty must be positive")

    out_ts_ns = array("q")
    out_kind = array("q")
    out_side = array("q")
    out_price = array("q")
    out_qty = array("q")

    for index in range(size):
        if kind[index] != KIND_BOOK:
            continue

        event_side = side[index]
        event_price = price[index]
        event_qty = qty[index]

        if event_side == SIDE_BID:
            if event_qty > 0 and event_price > best_bid:
                best_bid = event_price
            elif event_qty == 0 and event_price == best_bid:
                best_bid = 0
        elif event_side == SIDE_ASK:
            if event_qty > 0 and (best_ask == 0 or event_price < best_ask):
                best_ask = event_price
            elif event_qty == 0 and event_price == best_ask:
                best_ask = 0
        else:
            raise ValueError("unsupported encoded side")

        if best_bid > 0 and best_ask > best_bid and best_ask - best_bid <= max_spread:
            out_ts_ns.append(ts_ns[index])
            out_kind.append(ACTION_QUOTE_BID)
            out_side.append(SIDE_BID)
            out_price.append(best_bid)
            out_qty.append(order_qty)

    return out_ts_ns, out_kind, out_side, out_price, out_qty
