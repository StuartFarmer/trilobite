"""Repeatable Python vs Cython benchmark harness.

This script keeps benchmark setup deterministic and emits machine-readable JSON
so runs can be compared over time.
"""

from __future__ import annotations

import argparse
import gc
import json
import platform
import statistics
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BENCHMARKS = ROOT / "benchmarks"
SRC = ROOT / "src"
CYTHON = ROOT / "cython"
for path in (ROOT, BENCHMARKS, SRC, CYTHON):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import replay_perf as perf


BenchmarkCase = tuple[str, Callable[[int], object], Callable[[object], int]]


def benchmark_cases(*, require_cython: bool) -> list[BenchmarkCase]:
    cases: list[BenchmarkCase] = [
        (
            "python_pure_market_updates",
            lambda count: perf.book_update_events(count),
            perf.bench_apply_book_updates,
        ),
        (
            "python_mixed_queue_reductions",
            lambda count: perf.book_update_events(count),
            perf.bench_mixed_queue_reductions,
        ),
        (
            "python_queue_object",
            lambda count: perf.queue_replay_payload(count),
            perf.bench_python_queue_object_steps,
        ),
        (
            "python_lifecycle_replay",
            lambda count: perf.lifecycle_replay_payload(count),
            perf.bench_python_lifecycle_replay,
        ),
    ]

    queue_backend = perf.cython_queue_backend_module()
    if queue_backend is None:
        if require_cython:
            raise SystemExit(
                "trilobite_sim_cython.queue_backend is not importable; "
                "run scripts/build_cython.sh first"
            )
        return cases

    cases.extend(
        [
            (
                "cython_queue_object",
                lambda count: (queue_backend, *perf.queue_replay_payload(count)),
                perf.bench_cython_queue_object_steps,
            ),
            (
                "cython_queue_batch",
                lambda count: _queue_batch_payload(queue_backend, count),
                perf.bench_cython_queue_batch,
            ),
            (
                "cython_typed_queue_batch",
                lambda count: _queue_batch_payload(queue_backend, count),
                perf.bench_cython_typed_queue_batch,
            ),
            (
                "cython_lifecycle_batch",
                lambda count: _lifecycle_batch_payload(queue_backend, count),
                perf.bench_cython_lifecycle_batch,
            ),
            (
                "cython_typed_lifecycle_batch",
                lambda count: _lifecycle_batch_payload(queue_backend, count),
                perf.bench_cython_typed_queue_batch,
            ),
        ]
    )
    return cases


def _queue_batch_payload(queue_backend: object, count: int) -> tuple[object, Any, Any]:
    events, actions = perf.queue_replay_payload(count)
    return (
        queue_backend,
        perf.market_events_to_cython_batch(events),
        perf.order_actions_to_cython_batch(actions),
    )


def _lifecycle_batch_payload(queue_backend: object, count: int) -> tuple[object, Any, Any]:
    events, actions = perf.lifecycle_replay_payload(count)
    return (
        queue_backend,
        perf.market_events_to_cython_batch(events),
        perf.order_actions_to_cython_batch(actions),
    )


def time_one_case(
    name: str,
    setup: Callable[[int], object],
    fn: Callable[[object], int],
    *,
    events: int,
    repeats: int,
    warmups: int,
) -> dict[str, Any]:
    for _ in range(warmups):
        fn(setup(events))

    timings: list[float] = []
    processed_counts: list[int] = []
    for _ in range(repeats):
        payload = setup(events)
        was_enabled = gc.isenabled()
        gc.disable()
        started = time.perf_counter()
        try:
            processed = fn(payload)
        finally:
            elapsed = time.perf_counter() - started
            if was_enabled:
                gc.enable()
        timings.append(elapsed)
        processed_counts.append(processed)

    if len(set(processed_counts)) != 1:
        raise RuntimeError(f"{name} processed inconsistent counts: {processed_counts}")

    processed = processed_counts[0]
    median_seconds = statistics.median(timings)
    best_seconds = min(timings)
    return {
        "name": name,
        "backend_role": backend_role(name),
        "events": events,
        "processed": processed,
        "repeats": repeats,
        "warmups": warmups,
        "seconds": timings,
        "median_seconds": median_seconds,
        "best_seconds": best_seconds,
        "median_rate_per_sec": processed / median_seconds if median_seconds else None,
        "best_rate_per_sec": processed / best_seconds if best_seconds else None,
    }


def backend_role(name: str) -> str:
    if name.startswith("cython_typed"):
        return "preferred_product_cython"
    if name.startswith("cython"):
        return "compatibility_cython"
    if name.startswith("python"):
        return "reference_python"
    return "support"


def run(args: argparse.Namespace) -> dict[str, Any]:
    results = [
        time_one_case(
            name,
            setup,
            fn,
            events=args.events,
            repeats=args.repeats,
            warmups=args.warmups,
        )
        for name, setup, fn in benchmark_cases(require_cython=not args.allow_missing_cython)
    ]
    return {
        "metadata": {
            "backend_policy": (
                "Typed Cython is the preferred product backend; Python is the "
                "reference fallback; object Cython rows are compatibility paths."
            ),
            "preferred_backend": "cython_typed",
            "fallback_backend": "python",
            "python": sys.version,
            "platform": platform.platform(),
            "processor": platform.processor(),
            "events": args.events,
            "repeats": args.repeats,
            "warmups": args.warmups,
        },
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", type=int, default=200_000)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--warmups", type=int, default=1)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--allow-missing-cython", action="store_true")
    args = parser.parse_args()

    if args.events <= 0:
        raise SystemExit("--events must be positive")
    if args.repeats <= 0:
        raise SystemExit("--repeats must be positive")
    if args.warmups < 0:
        raise SystemExit("--warmups must be non-negative")

    payload = run(args)
    text = json.dumps(payload, indent=2, sort_keys=True)
    if args.output is None:
        print(text)
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n")
        print(args.output)


if __name__ == "__main__":
    main()
