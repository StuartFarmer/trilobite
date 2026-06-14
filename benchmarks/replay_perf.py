"""Microbenchmarks for the Python market replay POC."""

from __future__ import annotations

import argparse
import cProfile
import io
import pstats
import sys
import time
from array import array
from pathlib import Path
from typing import Callable, Iterable

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trilobite_sim.adapters import iter_order_book_file, iter_trade_file
from trilobite_sim.book import MarketReplayBook, QueueConfig
from trilobite_sim.cython_events import (
    SIDE_BID,
    market_events_to_cython_batch,
    order_actions_to_cython_batch,
)
from trilobite_sim.cython_reference import run_quoteable_spread_reference
from trilobite_sim.engine import PythonReplayEngine
from trilobite_sim.events import (
    BookLevelEvent,
    LimitOrderAction,
    ReduceOrderAction,
    ReplaceOrderAction,
    Side,
    TradeEvent,
)
from trilobite_sim.merge import merge_market_streams
from trilobite_sim.replay import run_replay
from trilobite_sim.strategy import NoopStrategy, OneShotLimitStrategy


def compiled_backend_factory():
    try:
        import trilobite_sim_compiled
    except ImportError:
        return None
    return trilobite_sim_compiled.CompiledReplayEngine


def cython_strategy_module():
    try:
        from trilobite_sim_cython import strategies
    except ImportError:
        return None
    return strategies


def cython_typed_replay_module():
    try:
        from trilobite_sim_cython import typed_replay
    except ImportError:
        return None
    return typed_replay


def cython_queue_backend_module():
    try:
        from trilobite_sim_cython import queue_backend
    except ImportError:
        return None
    return queue_backend


def book_update_events(count: int) -> list[BookLevelEvent]:
    return [
        BookLevelEvent(
            ts_ns=index,
            side=Side.BID,
            price=100,
            qty=100 if index % 2 == 0 else 99,
        )
        for index in range(count)
    ]


def trade_events(count: int, *, price: int = 100) -> list[TradeEvent]:
    return [
        TradeEvent(ts_ns=index, taker_side=Side.ASK, price=price, qty=1)
        for index in range(count)
    ]


def spread_arrays(count: int) -> tuple[array, array, int]:
    bids = array("q", (100 for _ in range(count)))
    asks = array("q", (101 if index % 2 == 0 else 105 for index in range(count)))
    return bids, asks, 2


def quoteable_market_events(count: int) -> list[BookLevelEvent]:
    events: list[BookLevelEvent] = []
    for index in range(count):
        if index % 2 == 0:
            events.append(
                BookLevelEvent(
                    ts_ns=index,
                    side=Side.BID,
                    price=100 + (index % 4),
                    qty=10,
                )
            )
        else:
            events.append(
                BookLevelEvent(
                    ts_ns=index,
                    side=Side.ASK,
                    price=102 + (index % 4),
                    qty=10,
                )
            )
    return events


def queue_replay_payload(count: int):
    events: list[BookLevelEvent | TradeEvent] = [
        BookLevelEvent(ts_ns=0, side=Side.BID, price=100, qty=count + 10)
    ]
    actions = [
        LimitOrderAction(
            ts_ns=1,
            order_id=1,
            side=Side.BID,
            price=100,
            qty=count,
        )
    ]
    events.extend(
        TradeEvent(ts_ns=index + 2, taker_side=Side.ASK, price=100, qty=1)
        for index in range(count)
    )
    return events, actions


def lifecycle_replay_payload(count: int):
    order_count = max(1, count // 4)
    events: list[BookLevelEvent | TradeEvent] = [
        BookLevelEvent(ts_ns=0, side=Side.BID, price=100, qty=order_count * 10),
        BookLevelEvent(ts_ns=1, side=Side.BID, price=99, qty=order_count * 10),
    ]
    actions = []
    ts_ns = 2
    for order_id in range(1, order_count + 1):
        actions.append(
            LimitOrderAction(
                ts_ns=ts_ns,
                order_id=order_id,
                side=Side.BID,
                price=100,
                qty=5,
            )
        )
        actions.append(
            ReduceOrderAction(ts_ns=ts_ns + 1, order_id=order_id, qty=1)
        )
        actions.append(
            ReplaceOrderAction(
                ts_ns=ts_ns + 2,
                order_id=order_id,
                side=Side.BID,
                price=99,
                qty=4,
            )
        )
        ts_ns += 3
    events.append(
        TradeEvent(
            ts_ns=ts_ns + 1,
            taker_side=Side.ASK,
            price=99,
            qty=order_count * 20,
        )
    )
    return events, actions


def bench_apply_book_updates(events: Iterable[BookLevelEvent]) -> int:
    book = MarketReplayBook(QueueConfig(optimistic_cancel_probability=0.0))
    processed = 0
    for event in events:
        book.apply_book_event(event)
        processed += 1
    return processed


def bench_trade_misses(events: Iterable[TradeEvent]) -> int:
    book = MarketReplayBook()
    processed = 0
    for event in events:
        book.apply_trade_event(event)
        processed += 1
    return processed


def bench_trade_consumes_market(events: list[TradeEvent]) -> int:
    book = MarketReplayBook()
    book.apply_book_event(
        BookLevelEvent(ts_ns=0, side=Side.BID, price=100, qty=len(events) + 1)
    )
    for event in events:
        book.apply_trade_event(event)
    return len(events)


def bench_promote_levels(events: list[BookLevelEvent]) -> int:
    book = MarketReplayBook(QueueConfig(placement_ahead_fraction=0.5))
    processed = 0
    for index, event in enumerate(events, start=1):
        book.apply_book_event(event)
        book.apply_limit_order(
            LimitOrderAction(
                ts_ns=event.ts_ns,
                order_id=index,
                side=event.side,
                price=event.price,
                qty=1,
            )
        )
        processed += 2
    return processed


def bench_mixed_queue_reductions(events: list[BookLevelEvent]) -> int:
    book = MarketReplayBook(
        QueueConfig(
            placement_ahead_fraction=0.5,
            optimistic_cancel_probability=0.5,
        )
    )
    book.apply_book_event(BookLevelEvent(ts_ns=0, side=Side.BID, price=100, qty=100))
    book.apply_limit_order(
        LimitOrderAction(ts_ns=1, order_id=1, side=Side.BID, price=100, qty=5)
    )
    for event in events:
        book.apply_book_event(event)
    return len(events)


def bench_full_replay_noop(events: list[BookLevelEvent]) -> int:
    book = MarketReplayBook(QueueConfig(optimistic_cancel_probability=0.0))
    result = run_replay(
        events,
        book=book,
        strategy=NoopStrategy(),
    )
    return len(events) + len(result.fills) + len(result.actions)


def bench_python_replay_oneshot(events: list[BookLevelEvent | TradeEvent]) -> int:
    result = run_replay(
        events,
        book=MarketReplayBook(QueueConfig(placement_ahead_fraction=0.5)),
        strategy=OneShotLimitStrategy(
            order_id=1,
            side=Side.BID,
            price=100,
            qty=len(events),
        ),
    )
    return len(events) + len(result.fills) + len(result.actions)


def bench_python_spread_scan(payload) -> int:
    bids, asks, max_spread = payload
    count = 0
    for bid, ask in zip(bids, asks):
        if bid > 0 and ask > bid and ask - bid <= max_spread:
            count += 1
    return len(bids) + count


def bench_cython_spread_scan(payload) -> int:
    strategies, bids, asks, max_spread = payload
    count = strategies.count_quoteable_spreads(bids, asks, max_spread)
    return len(bids) + count


def bench_event_batch_build(events: list[BookLevelEvent]) -> int:
    batch = market_events_to_cython_batch(events)
    return len(batch)


def bench_python_typed_reference_loop(batch) -> int:
    actions = run_quoteable_spread_reference(batch, max_spread=2, order_qty=1)
    return len(batch) + len(actions)


def bench_cython_typed_loop(payload) -> int:
    typed_replay, batch = payload
    out = typed_replay.run_quoteable_spread_loop(
        batch.ts_ns,
        batch.kind,
        batch.side,
        batch.price,
        batch.qty,
        2,
        1,
    )
    return len(batch) + len(out[0])


def bench_python_queue_object_steps(payload) -> int:
    events, actions = payload
    backend = PythonReplayEngine(QueueConfig(placement_ahead_fraction=0.5))
    fills = 0
    action_index = 0
    for event in events:
        while action_index < len(actions) and actions[action_index].ts_ns < event.ts_ns:
            fills += len(backend.apply_order_action(actions[action_index]))
            action_index += 1
        fills += len(backend.apply_market_event(event))
    while action_index < len(actions):
        fills += len(backend.apply_order_action(actions[action_index]))
        action_index += 1
    return len(events) + len(actions) + fills


def bench_cython_queue_object_steps(payload) -> int:
    queue_backend, events, actions = payload
    backend = queue_backend.CythonReplayEngine(
        QueueConfig(placement_ahead_fraction=0.5)
    )
    fills = 0
    action_index = 0
    for event in events:
        while action_index < len(actions) and actions[action_index].ts_ns < event.ts_ns:
            fills += len(backend.apply_order_action(actions[action_index]))
            action_index += 1
        fills += len(backend.apply_market_event(event))
    while action_index < len(actions):
        fills += len(backend.apply_order_action(actions[action_index]))
        action_index += 1
    return len(events) + len(actions) + fills


def bench_cython_queue_batch(payload) -> int:
    queue_backend, market_batch, action_batch = payload
    out = queue_backend.run_queue_replay_batches(
        market_batch.ts_ns,
        market_batch.kind,
        market_batch.side,
        market_batch.price,
        market_batch.qty,
        action_batch.ts_ns,
        action_batch.kind,
        action_batch.order_id,
        action_batch.side,
        action_batch.price,
        action_batch.qty,
        0.5,
        0.0,
    )
    return len(market_batch) + len(action_batch) + len(out[0])


def bench_python_lifecycle_replay(payload) -> int:
    events, actions = payload
    backend = PythonReplayEngine(QueueConfig(placement_ahead_fraction=0.5))
    fills = 0
    action_index = 0
    for event in events:
        while action_index < len(actions) and actions[action_index].ts_ns < event.ts_ns:
            fills += len(backend.apply_order_action(actions[action_index]))
            action_index += 1
        fills += len(backend.apply_market_event(event))
    while action_index < len(actions):
        fills += len(backend.apply_order_action(actions[action_index]))
        action_index += 1
    return len(events) + len(actions) + fills


def bench_cython_lifecycle_batch(payload) -> int:
    queue_backend, market_batch, action_batch = payload
    out = queue_backend.run_queue_replay_batches(
        market_batch.ts_ns,
        market_batch.kind,
        market_batch.side,
        market_batch.price,
        market_batch.qty,
        action_batch.ts_ns,
        action_batch.kind,
        action_batch.order_id,
        action_batch.side,
        action_batch.price,
        action_batch.qty,
        0.5,
        0.0,
    )
    return len(market_batch) + len(action_batch) + len(out[0])


def bench_cython_typed_queue_batch(payload) -> int:
    queue_backend, market_batch, action_batch = payload
    out = queue_backend.run_typed_queue_replay_batches(
        market_batch.ts_ns,
        market_batch.kind,
        market_batch.side,
        market_batch.price,
        market_batch.qty,
        action_batch.ts_ns,
        action_batch.kind,
        action_batch.order_id,
        action_batch.side,
        action_batch.price,
        action_batch.qty,
        0.5,
        0.0,
    )
    return len(market_batch) + len(action_batch) + len(out[0])


def bench_cython_one_shot_replay(payload) -> int:
    queue_backend, market_batch, order_qty = payload
    actions, fills = queue_backend.run_one_shot_limit_replay_batches(
        market_batch.ts_ns,
        market_batch.kind,
        market_batch.side,
        market_batch.price,
        market_batch.qty,
        1,
        SIDE_BID,
        100,
        order_qty,
        0.5,
        0.0,
    )
    return len(market_batch) + len(actions[0]) + len(fills[0])


def bench_cython_typed_book_updates(payload) -> int:
    queue_backend, market_batch = payload
    queue_backend.run_typed_book_event_batches(
        market_batch.kind,
        market_batch.side,
        market_batch.price,
        market_batch.qty,
    )
    return len(market_batch)


def bench_compiled_apply_book_updates(payload) -> int:
    backend_factory, events = payload
    backend = backend_factory(QueueConfig(optimistic_cancel_probability=0.0))
    for event in events:
        backend.apply_market_event(event)
    return len(events)


def bench_compiled_trade_consumes_market(payload) -> int:
    backend_factory, events = payload
    backend = backend_factory(QueueConfig())
    backend.apply_market_event(
        BookLevelEvent(ts_ns=0, side=Side.BID, price=100, qty=len(events) + 1)
    )
    for event in events:
        backend.apply_market_event(event)
    return len(events)


def bench_compiled_full_replay_noop(payload) -> int:
    backend_factory, events = payload
    backend = backend_factory(QueueConfig(optimistic_cancel_probability=0.0))
    for event in events:
        backend.apply_market_event(event)
    return len(events)


def bench_merge_streams(
    streams: tuple[list[BookLevelEvent], list[TradeEvent]],
) -> int:
    first, second = streams
    return sum(1 for _ in merge_market_streams(first, second))


def bench_parse_sample_files(count: int) -> int:
    parsed = 0
    order_book_path = ROOT / "order_book_example.jsonl"
    trades_path = ROOT / "trades_example.csv"
    while parsed < count:
        for _ in iter_order_book_file(order_book_path):
            parsed += 1
            if parsed >= count:
                return parsed
        for _ in iter_trade_file(trades_path):
            parsed += 1
            if parsed >= count:
                return parsed
    return parsed


def time_case(
    name: str,
    setup: Callable[[], object],
    func: Callable[[object], int],
) -> float:
    payload = setup()
    started = time.perf_counter()
    processed = func(payload)
    elapsed = time.perf_counter() - started
    rate = processed / elapsed if elapsed else float("inf")
    print(f"{name:28s} {processed:10d} events {elapsed:8.4f}s {rate:12,.0f}/s")
    return elapsed


def run_suite(count: int) -> None:
    print(f"event_count={count}")
    time_case(
        "pure_market_updates",
        lambda: book_update_events(count),
        bench_apply_book_updates,
    )
    time_case("trade_misses", lambda: trade_events(count), bench_trade_misses)
    time_case(
        "trade_consumes_market",
        lambda: trade_events(count),
        bench_trade_consumes_market,
    )
    time_case(
        "promote_levels",
        lambda: [
            BookLevelEvent(
                ts_ns=index,
                side=Side.BID,
                price=100 + index,
                qty=100,
            )
            for index in range(count // 2)
        ],
        bench_promote_levels,
    )
    time_case(
        "mixed_queue_reductions",
        lambda: book_update_events(count),
        bench_mixed_queue_reductions,
    )
    time_case(
        "full_replay_noop",
        lambda: book_update_events(count),
        bench_full_replay_noop,
    )
    time_case(
        "merge_streams",
        lambda: (
            [
                BookLevelEvent(
                    ts_ns=index * 2,
                    side=Side.BID,
                    price=100,
                    qty=100,
                )
                for index in range(count // 2)
            ],
            [
                TradeEvent(
                    ts_ns=index * 2 + 1,
                    taker_side=Side.ASK,
                    price=100,
                    qty=1,
                )
                for index in range(count - count // 2)
            ],
        ),
        bench_merge_streams,
    )
    time_case("parse_sample_files", lambda: count, bench_parse_sample_files)
    time_case(
        "python_spread_scan",
        lambda: spread_arrays(count),
        bench_python_spread_scan,
    )
    strategies = cython_strategy_module()
    if strategies is None:
        print("cython_strategy             unavailable")
    else:
        time_case(
            "cython_spread_scan",
            lambda: (strategies, *spread_arrays(count)),
            bench_cython_spread_scan,
        )
    time_case(
        "event_batch_build",
        lambda: quoteable_market_events(count),
        bench_event_batch_build,
    )
    typed_batch = market_events_to_cython_batch(quoteable_market_events(count))
    time_case(
        "python_typed_reference",
        lambda: typed_batch,
        bench_python_typed_reference_loop,
    )
    typed_replay = cython_typed_replay_module()
    if typed_replay is None:
        print("cython_typed_loop           unavailable")
    else:
        time_case(
            "cython_typed_loop",
            lambda: (typed_replay, typed_batch),
            bench_cython_typed_loop,
        )
    time_case(
        "python_queue_object",
        lambda: queue_replay_payload(count),
        bench_python_queue_object_steps,
    )
    time_case(
        "python_replay_oneshot",
        lambda: queue_replay_payload(count)[0],
        bench_python_replay_oneshot,
    )
    time_case(
        "python_lifecycle_replay",
        lambda: lifecycle_replay_payload(count),
        bench_python_lifecycle_replay,
    )
    queue_backend = cython_queue_backend_module()
    if queue_backend is None:
        print("cython_queue_backend        unavailable")
    else:
        time_case(
            "cython_queue_object",
            lambda: (queue_backend, *queue_replay_payload(count)),
            bench_cython_queue_object_steps,
        )
        events, actions = queue_replay_payload(count)
        market_batch = market_events_to_cython_batch(events)
        action_batch = order_actions_to_cython_batch(actions)
        time_case(
            "cython_queue_batch_hot",
            lambda: (queue_backend, market_batch, action_batch),
            bench_cython_queue_batch,
        )
        time_case(
            "cython_typed_queue_hot",
            lambda: (queue_backend, market_batch, action_batch),
            bench_cython_typed_queue_batch,
        )
        time_case(
            "cython_replay_oneshot_hot",
            lambda: (queue_backend, market_batch, len(events)),
            bench_cython_one_shot_replay,
        )
        typed_book_batch = market_events_to_cython_batch(book_update_events(count))
        time_case(
            "cython_typed_book_hot",
            lambda: (queue_backend, typed_book_batch),
            bench_cython_typed_book_updates,
        )
        lifecycle_events, lifecycle_actions = lifecycle_replay_payload(count)
        lifecycle_market_batch = market_events_to_cython_batch(lifecycle_events)
        lifecycle_action_batch = order_actions_to_cython_batch(lifecycle_actions)
        time_case(
            "cython_lifecycle_hot",
            lambda: (
                queue_backend,
                lifecycle_market_batch,
                lifecycle_action_batch,
            ),
            bench_cython_lifecycle_batch,
        )
        time_case(
            "cython_typed_lifecycle_hot",
            lambda: (
                queue_backend,
                lifecycle_market_batch,
                lifecycle_action_batch,
            ),
            bench_cython_typed_queue_batch,
        )
    backend_factory = compiled_backend_factory()
    if backend_factory is None:
        print("compiled_backend             unavailable")
        return
    time_case(
        "compiled_pure_updates",
        lambda: (backend_factory, book_update_events(count)),
        bench_compiled_apply_book_updates,
    )
    time_case(
        "compiled_trade_consumes",
        lambda: (backend_factory, trade_events(count)),
        bench_compiled_trade_consumes_market,
    )
    time_case(
        "compiled_full_noop",
        lambda: (backend_factory, book_update_events(count)),
        bench_compiled_full_replay_noop,
    )


def profile_suite(count: int, limit: int) -> None:
    run_suite(count)
    events = book_update_events(count)
    profiler = cProfile.Profile()
    profiler.enable()
    bench_full_replay_noop(events)
    profiler.disable()
    output = io.StringIO()
    stats = pstats.Stats(profiler, stream=output).strip_dirs().sort_stats("cumtime")
    stats.print_stats(limit)
    print()
    print("profile_case=full_replay_noop")
    print(output.getvalue())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", type=int, default=200_000)
    parser.add_argument("--profile", action="store_true")
    parser.add_argument("--profile-limit", type=int, default=25)
    args = parser.parse_args()

    if args.profile:
        profile_suite(args.events, args.profile_limit)
    else:
        run_suite(args.events)


if __name__ == "__main__":
    main()
