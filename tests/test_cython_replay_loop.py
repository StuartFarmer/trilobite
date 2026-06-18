import importlib.util
import unittest

from trilobite_sim.config import QueueConfig
from trilobite_sim.cython_events import (
    ACTION_LIMIT,
    CythonFillBatch,
    CythonOrderActionBatch,
    CythonReplayResultBatch,
    SIDE_BID,
    actions_from_cython_batch,
    market_events_to_cython_batch,
    simulation_output_from_cython_batches,
)
from trilobite_sim.events import BookLevelEvent, Side, TradeEvent
from trilobite_sim.replay import run_replay
from trilobite_sim.strategy import OneShotLimitStrategy


try:
    queue_backend_spec = importlib.util.find_spec(
        "trilobite_sim_cython.queue_backend"
    )
except ModuleNotFoundError:
    queue_backend_spec = None


@unittest.skipIf(
    queue_backend_spec is None,
    "Cython queue backend extension is not built",
)
class CythonReplayLoopTests(unittest.TestCase):
    def test_one_shot_limit_loop_matches_backend_simulation_output(self):
        from trilobite_sim_cython.queue_backend import (
            run_one_shot_limit_replay_batches,
        )

        config = QueueConfig(placement_ahead_fraction=0.5)
        events = [
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
            TradeEvent(ts_ns=2, taker_side=Side.ASK, price=100, qty=7),
        ]
        backend_result = run_replay(
            events,
            strategy=OneShotLimitStrategy(
                order_id=1,
                side=Side.BID,
                price=100,
                qty=3,
            ),
            backend="cython",
            config=config,
        )
        market_batch = market_events_to_cython_batch(events)

        cython_result = replay_result_from_raw(
            run_one_shot_limit_replay_batches(
                market_batch.ts_ns,
                market_batch.kind,
                market_batch.side,
                market_batch.price,
                market_batch.qty,
                1,
                SIDE_BID,
                100,
                3,
                config.placement_ahead_fraction,
                config.optimistic_cancel_probability,
            )
        )

        cython_output = simulation_output_from_cython_batches(
            actions=cython_result.actions,
            fills=cython_result.fills,
            trigger=0,
        )

        self.assertEqual(cython_output, backend_result)

    def test_one_shot_loop_emits_expected_strategy_action_and_fill_response_rows(self):
        from trilobite_sim_cython.queue_backend import (
            run_one_shot_limit_replay_batches,
        )

        market_batch = market_events_to_cython_batch(
            [
                BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
                TradeEvent(ts_ns=2, taker_side=Side.ASK, price=100, qty=7),
            ]
        )

        cython_result = replay_result_from_raw(
            run_one_shot_limit_replay_batches(
                market_batch.ts_ns,
                market_batch.kind,
                market_batch.side,
                market_batch.price,
                market_batch.qty,
                1,
                SIDE_BID,
                100,
                3,
                0.5,
                0.0,
            )
        )

        self.assertEqual(
            tuple(zip(
                cython_result.actions.ts_ns,
                cython_result.actions.kind,
                cython_result.actions.order_id,
                cython_result.actions.side,
                cython_result.actions.price,
                cython_result.actions.qty,
            )),
            ((1, ACTION_LIMIT, 1, SIDE_BID, 100, 3),),
        )
        self.assertEqual(
            cython_result.fills.rows(),
            ((2, 1, SIDE_BID, 100, 2, 1),),
        )
        cython_output = simulation_output_from_cython_batches(
            actions=cython_result.actions,
            fills=cython_result.fills,
            trigger=0,
        )
        self.assertEqual(
            [
                (
                    action.action_id,
                    action.ts_ns,
                    action.trigger,
                    action.type,
                    action.payload,
                )
                for action in cython_output.actions
            ],
            [
                (
                    1,
                    1,
                    0,
                    "new_limit",
                    {"order_id": 1, "side": "bid", "price": 100, "qty": 3},
                )
            ],
        )
        self.assertEqual(
            [
                (response.response_id, response.ts_ns, response.type, response.payload)
                for response in cython_output.responses
            ],
            [
                (1, 1, "ack", {"action_id": 1, "order_id": 1}),
                (
                    2,
                    2,
                    "fill",
                    {
                        "order_id": 1,
                        "side": "bid",
                        "price": 100,
                        "qty": 2,
                        "maker": True,
                    },
                ),
            ],
        )

    def test_materialized_actions_replay_to_matching_cython_snapshot(self):
        from trilobite_sim_cython.queue_backend import (
            CythonTypedReplayEngine,
            run_one_shot_limit_replay_batches,
        )

        config = QueueConfig(placement_ahead_fraction=0.5)
        events = [
            BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
            TradeEvent(ts_ns=2, taker_side=Side.ASK, price=100, qty=7),
        ]
        reference_engine = CythonTypedReplayEngine(config)
        run_replay(
            events,
            strategy=OneShotLimitStrategy(
                order_id=1,
                side=Side.BID,
                price=100,
                qty=3,
            ),
            engine=reference_engine,
        )
        market_batch = market_events_to_cython_batch(events)
        cython_result = replay_result_from_raw(
            run_one_shot_limit_replay_batches(
                market_batch.ts_ns,
                market_batch.kind,
                market_batch.side,
                market_batch.price,
                market_batch.qty,
                1,
                SIDE_BID,
                100,
                3,
                config.placement_ahead_fraction,
                config.optimistic_cancel_probability,
            )
        )

        engine = CythonTypedReplayEngine(config)
        actions = list(actions_from_cython_batch(cython_result.actions))
        action_index = 0
        for event in events:
            engine.apply_market_event(event)
            while action_index < len(actions) and actions[action_index].ts_ns == event.ts_ns:
                engine.apply_order_action(actions[action_index])
                action_index += 1

        self.assertEqual(
            engine.snapshot(Side.BID, 100),
            reference_engine.snapshot(Side.BID, 100),
        )

    def test_one_shot_loop_emits_no_action_for_empty_market_batch(self):
        from trilobite_sim_cython.queue_backend import (
            run_one_shot_limit_replay_batches,
        )

        market_batch = market_events_to_cython_batch([])

        cython_result = replay_result_from_raw(
            run_one_shot_limit_replay_batches(
                market_batch.ts_ns,
                market_batch.kind,
                market_batch.side,
                market_batch.price,
                market_batch.qty,
                1,
                SIDE_BID,
                100,
                3,
                0.5,
                0.0,
            )
        )

        self.assertEqual(len(cython_result.actions), 0)
        self.assertEqual(len(cython_result.fills), 0)


def replay_result_from_raw(raw):
    actions, fills = raw
    return CythonReplayResultBatch(
        actions=CythonOrderActionBatch(
            ts_ns=actions[0],
            kind=actions[1],
            order_id=actions[2],
            side=actions[3],
            price=actions[4],
            qty=actions[5],
        ),
        fills=CythonFillBatch(
            ts_ns=fills[0],
            order_id=fills[1],
            side=fills[2],
            price=fills[3],
            qty=fills[4],
            maker=fills[5],
        ),
    )


if __name__ == "__main__":
    unittest.main()
