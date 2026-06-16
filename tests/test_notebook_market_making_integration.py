import json
import unittest
from pathlib import Path

from examples.repo_market_making import run_repo_market_making_simulation
from trilobite_sim.events import Side


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "07_strategy_loop_market_maker.ipynb"


class NotebookMarketMakingIntegrationTests(unittest.TestCase):
    def test_repo_market_making_simulation_collects_results(self):
        run = run_repo_market_making_simulation(root=ROOT)
        summary = run.summary

        self.assertEqual(summary.event_count, 4719)
        self.assertEqual(summary.book_event_count, 4527)
        self.assertEqual(summary.trade_event_count, 192)
        self.assertEqual(summary.action_count, 192)
        self.assertEqual(summary.fill_count, 144)
        self.assertEqual(summary.maker_fill_count, 144)
        self.assertEqual(summary.total_fill_qty, 144000)
        self.assertEqual(summary.position, 140000)
        self.assertEqual(summary.cash_ticks, -106009899000)
        self.assertEqual(summary.buy_qty, 142000)
        self.assertEqual(summary.sell_qty, 2000)
        self.assertEqual(summary.top_fill_prices[0], (("bid", 757231), 50))
        self.assertEqual(
            run.engine.snapshot(Side.BID, 757231),
            (("us", 1000, 54),),
        )
        self.assertEqual(
            run.engine.snapshot(Side.ASK, 757232)[0],
            ("us", 1000, 10),
        )

    def test_strategy_loop_market_maker_notebook_executes(self):
        notebook = json.loads(NOTEBOOK.read_text())
        namespace = {"__name__": "__notebook_test__"}

        for index, cell in enumerate(notebook["cells"]):
            if cell["cell_type"] != "code":
                continue
            source = "".join(cell["source"])
            with self.subTest(cell=index):
                exec(compile(source, f"{NOTEBOOK}#cell-{index}", "exec"), namespace)

        summary = namespace["summary"]
        accounting = namespace["accounting"]
        self.assertEqual(summary.fill_count, 144)
        self.assertEqual(accounting.position, 140000)


if __name__ == "__main__":
    unittest.main()
