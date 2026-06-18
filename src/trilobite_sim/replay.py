"""Replay loop for canonical market events and strategy actions."""

from __future__ import annotations

from typing import Iterable, Sequence

from trilobite_sim.config import QueueConfig
from trilobite_sim.engine import (
    BackendSpec,
    ReplayEngineBackend,
    create_replay_engine,
)
from trilobite_sim.events import (
    Event,
    FillEvent,
    MarketEvent,
    OrderAction,
)
from trilobite_sim.outputs import (
    ExchangeResponseEvent,
    SimulationOutput,
    StrategyActionEvent,
    ack_response_from_action,
    fill_responses_from_fills,
    strategy_action_from_order_action,
)
from trilobite_sim.strategy import Strategy


def normalize_actions(
    action_or_actions: OrderAction | Sequence[OrderAction] | None,
) -> tuple[OrderAction, ...]:
    """Normalize a strategy action return value into an ordered tuple."""

    if action_or_actions is None:
        return ()
    if isinstance(action_or_actions, (list, tuple)):
        return tuple(action_or_actions)
    return (action_or_actions,)


def run_replay(
    events: Iterable[MarketEvent],
    *,
    strategy: Strategy,
    engine: ReplayEngineBackend | None = None,
    backend: BackendSpec = "auto",
    config: QueueConfig | None = None,
) -> SimulationOutput:
    """Process market events, then strategy actions, in deterministic order."""

    if engine is not None and (backend != "auto" or config is not None):
        raise ValueError("pass either engine= or backend=/config=, not both")
    replay_backend = (
        engine if engine is not None else create_replay_engine(backend, config)
    )
    builder = _SimulationOutputBuilder()
    for trigger, event in enumerate(events):
        builder.extend_fills(replay_backend.apply_market_event(event))
        action = strategy.on_event(event, replay_backend.view())
        for action in normalize_actions(action):
            fills = replay_backend.apply_order_action(action)
            builder.append_accepted_action(trigger=trigger, action=action)
            builder.extend_fills(fills)
    return builder.build()


def run_strategy_loop(
    events: Iterable[Event],
    *,
    strategy: Strategy,
    engine: ReplayEngineBackend | None = None,
    backend: BackendSpec = "auto",
    config: QueueConfig | None = None,
) -> SimulationOutput:
    """Process generic events through a strategy-owned-context loop."""

    if engine is not None and (backend != "auto" or config is not None):
        raise ValueError("pass either engine= or backend=/config=, not both")
    replay_backend = (
        engine if engine is not None else create_replay_engine(backend, config)
    )
    builder = _SimulationOutputBuilder()
    strategy.on_start(replay_backend.view())
    for trigger, event in enumerate(events):
        builder.extend_fills(replay_backend.apply_event(event))
        for action in normalize_actions(strategy.on_event(event, replay_backend.view())):
            fills = replay_backend.apply_order_action(action)
            builder.append_accepted_action(trigger=trigger, action=action)
            builder.extend_fills(fills)
    strategy.on_stop(replay_backend.view())
    return builder.build()


class _SimulationOutputBuilder:
    def __init__(self) -> None:
        self._next_action_id = 1
        self._next_response_id = 1
        self._actions: list[StrategyActionEvent] = []
        self._responses: list[ExchangeResponseEvent] = []

    def append_accepted_action(self, *, trigger: int, action: OrderAction) -> None:
        action_id = self._next_action_id
        self._next_action_id += 1
        self._actions.append(
            strategy_action_from_order_action(
                action_id=action_id,
                trigger=trigger,
                action=action,
            )
        )
        self._responses.append(
            ack_response_from_action(
                response_id=self._next_response_id,
                action_id=action_id,
                action=action,
            )
        )
        self._next_response_id += 1

    def extend_fills(self, fills: list[FillEvent]) -> None:
        responses = fill_responses_from_fills(
            start_response_id=self._next_response_id,
            fills=fills,
        )
        self._responses.extend(responses)
        self._next_response_id += len(responses)

    def build(self) -> SimulationOutput:
        return SimulationOutput(
            actions=tuple(self._actions),
            responses=tuple(self._responses),
        )
