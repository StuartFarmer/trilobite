"""Replay engine backend contract and resolver."""

from __future__ import annotations

from importlib import import_module
from typing import Literal, Protocol, TypeAlias, cast

from trilobite_sim.config import QueueConfig
from trilobite_sim.events import (
    Event,
    FillEvent,
    MarketEvent,
    OrderAction,
    Side,
)
from trilobite_sim.state_view import MarketStateView


Snapshot = tuple[tuple[str, int, int | None], ...]
BackendMode = Literal["auto", "cython"]


class BackendUnavailableError(RuntimeError):
    """Raised when a requested replay backend cannot be constructed."""


class ReplayEngineBackend(Protocol):
    """Minimal backend contract shared by Python and compiled engines."""

    def apply_market_event(self, event: MarketEvent) -> list[FillEvent]:
        """Apply a public market-data event and return any fills."""

    def apply_event(self, event: MarketEvent | Event) -> list[FillEvent]:
        """Apply a canonical or generic event and return any fills."""

    def apply_order_action(self, action: OrderAction) -> list[FillEvent]:
        """Apply one of our order actions and return any immediate fills."""

    def snapshot(self, side: Side, price: int) -> Snapshot:
        """Return a normalized snapshot for one price level."""

    def best_bid(self) -> int | None:
        """Return current best bid price."""

    def best_ask(self) -> int | None:
        """Return current best ask price."""

    def view(self) -> MarketStateView:
        """Return read-only strategy-facing state."""


BackendSpec: TypeAlias = BackendMode | ReplayEngineBackend


def create_replay_engine(
    backend: BackendSpec = "auto",
    config: QueueConfig | None = None,
) -> ReplayEngineBackend:
    """Create a replay backend, preferring typed Cython in auto mode."""

    if not isinstance(backend, str):
        return backend
    if backend == "auto" or backend == "cython":
        try:
            return _create_cython_replay_engine(config)
        except ImportError as exc:
            raise BackendUnavailableError(
                "Cython replay backend requested but not available. "
                "Build it with scripts/build_cython.sh before running product "
                "replay."
            ) from exc
    raise ValueError(
        "unsupported replay backend: "
        f"{backend!r}; expected 'auto', 'cython', or backend instance"
    )


def _create_cython_replay_engine(
    config: QueueConfig | None,
) -> ReplayEngineBackend:
    module = import_module("trilobite_sim_cython.queue_backend")
    engine_cls = module.CythonTypedReplayEngine
    return cast(ReplayEngineBackend, engine_cls(config))
