import importlib.util
import unittest
from array import array

from trilobite_sim.book import MarketReplayBook, QueueConfig
from trilobite_sim.events import BookLevelEvent, Side, TradeEvent
from trilobite_sim.replay import run_replay


try:
    cython_strategies = importlib.util.find_spec("trilobite_sim_cython.strategies")
except ModuleNotFoundError:
    cython_strategies = None


@unittest.skipIf(
    cython_strategies is None,
    "Cython strategy extension is not built",
)
class CythonStrategyTests(unittest.TestCase):
    def test_spread_kernel(self):
        from trilobite_sim_cython.strategies import (
            count_quoteable_spreads,
            should_quote_spread,
        )

        self.assertTrue(should_quote_spread(100, 101, 2))
        self.assertFalse(should_quote_spread(100, 105, 2))
        self.assertFalse(should_quote_spread(100, 100, 2))
        self.assertEqual(
            count_quoteable_spreads(
                array("q", [100, 100, 0, 100]),
                array("q", [101, 105, 101, 100]),
                2,
            ),
            1,
        )

    def test_cython_strategy_matches_replay_contract(self):
        from trilobite_sim_cython.strategies import CythonOneShotLimitStrategy

        book = MarketReplayBook(QueueConfig(placement_ahead_fraction=0.5))
        strategy = CythonOneShotLimitStrategy(
            order_id=1,
            side=Side.BID,
            price=100,
            qty=3,
        )

        result = run_replay(
            [
                BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
                TradeEvent(ts_ns=2, taker_side=Side.ASK, price=100, qty=7),
            ],
            book=book,
            strategy=strategy,
        )

        self.assertEqual(
            [
                (response.payload["order_id"], response.payload["qty"])
                for response in result.responses
                if response.type == "fill"
            ],
            [(1, 2)],
        )
        self.assertEqual(len(result.actions), 1)
