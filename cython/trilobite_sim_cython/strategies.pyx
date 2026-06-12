# cython: language_level=3

from trilobite_sim.events import LimitOrderAction


cpdef bint should_quote_spread(long long best_bid, long long best_ask, long long max_spread):
    """Return true when the visible spread is valid and within the threshold."""
    if best_bid <= 0 or best_ask <= 0:
        return False
    if best_ask <= best_bid:
        return False
    return (best_ask - best_bid) <= max_spread


cpdef Py_ssize_t count_quoteable_spreads(
    long long[:] bids,
    long long[:] asks,
    long long max_spread,
):
    """Count quoteable spreads in a typed bulk loop."""
    cdef Py_ssize_t index
    cdef Py_ssize_t count = 0
    cdef Py_ssize_t size = bids.shape[0]
    cdef long long bid
    cdef long long ask

    if asks.shape[0] != size:
        raise ValueError("bids and asks must have the same length")

    for index in range(size):
        bid = bids[index]
        ask = asks[index]
        if bid > 0 and ask > bid and ask - bid <= max_spread:
            count += 1
    return count


cdef class CythonOneShotLimitStrategy:
    """Cython implementation of the existing one-shot strategy contract."""

    cdef public unsigned long long order_id
    cdef public object side
    cdef public unsigned long long price
    cdef public unsigned long long qty
    cdef bint _sent

    def __init__(
        self,
        unsigned long long order_id,
        object side,
        unsigned long long price,
        unsigned long long qty,
    ):
        self.order_id = order_id
        self.side = side
        self.price = price
        self.qty = qty
        self._sent = False

    cpdef object on_event(self, object event, object book):
        if self._sent:
            return None
        self._sent = True
        return LimitOrderAction(
            ts_ns=event.ts_ns,
            order_id=self.order_id,
            side=self.side,
            price=self.price,
            qty=self.qty,
        )
