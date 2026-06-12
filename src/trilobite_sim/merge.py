"""Streaming merge helpers for canonical market-data events."""

from __future__ import annotations

from heapq import heappop, heappush
from typing import Iterable, Iterator

from trilobite_sim.events import MarketEvent


def merge_market_streams(*streams: Iterable[MarketEvent]) -> Iterator[MarketEvent]:
    """Merge already-sorted market-event streams by timestamp.

    Equal timestamps are yielded by stream order, then by each stream's own
    input order. The function keeps only one pending event per stream.
    """

    iterators = [iter(stream) for stream in streams]
    heap: list[tuple[int, int, int, MarketEvent]] = []
    stream_positions = [0 for _ in iterators]

    for stream_index, iterator in enumerate(iterators):
        try:
            event = next(iterator)
        except StopIteration:
            continue
        heappush(heap, (event.ts_ns, stream_index, stream_positions[stream_index], event))

    while heap:
        _, stream_index, _, event = heappop(heap)
        yield event

        stream_positions[stream_index] += 1
        try:
            next_event = next(iterators[stream_index])
        except StopIteration:
            continue
        heappush(
            heap,
            (
                next_event.ts_ns,
                stream_index,
                stream_positions[stream_index],
                next_event,
            ),
        )
