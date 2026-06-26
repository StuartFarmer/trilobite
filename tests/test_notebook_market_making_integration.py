import json
import unittest
from collections import Counter
from pathlib import Path

from examples.repo_market_making import (
    build_repo_strategy_events,
    run_repo_market_making_simulation,
)
from trilobite.events import Side


ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT / "examples" / "data"
NOTEBOOK = ROOT / "notebooks" / "07_strategy_loop_market_maker.ipynb"


class NotebookMarketMakingIntegrationTests(unittest.TestCase):
    def test_repo_market_making_simulation_collects_results(self):
        run = run_repo_market_making_simulation(root=DATA_ROOT)
        fills = fill_payloads(run)
        accounting = account_from_fill_payloads(fills)
        top_fill_prices = Counter(
            (fill["side"], fill["price"]) for fill in fills
        ).most_common(8)

        self.assertEqual(len(build_repo_strategy_events(root=DATA_ROOT)), 4719)
        self.assertEqual(run.strategy.book_events_seen, 4527)
        self.assertEqual(run.strategy.trade_events_seen, 192)
        self.assertEqual(len(run.output.actions), 192)
        self.assertEqual(len(run.output.responses), 336)
        self.assertEqual(len(fills), 144)
        self.assertEqual(accounting["maker_fill_count"], 144)
        self.assertEqual(accounting["total_fill_qty"], 144000)
        self.assertEqual(accounting["position"], 140000)
        self.assertEqual(accounting["cash_ticks"], -106009899000)
        self.assertEqual(accounting["buy_qty"], 142000)
        self.assertEqual(accounting["sell_qty"], 2000)
        self.assertEqual(top_fill_prices[0], (("bid", 757231), 50))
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

        fills = namespace["fills"]
        accounting = namespace["accounting"]
        self.assertEqual(len(fills), 144)
        self.assertEqual(accounting["position"], 140000)


def fill_payloads(run):
    return [
        response.payload
        for response in run.output.responses
        if response.type == "fill"
    ]


def account_from_fill_payloads(fills):
    account = {
        "position": 0,
        "cash_ticks": 0,
        "buy_qty": 0,
        "sell_qty": 0,
        "maker_fill_count": 0,
        "total_fill_qty": 0,
    }
    for fill in fills:
        qty = fill["qty"]
        account["total_fill_qty"] += qty
        account["maker_fill_count"] += int(fill["maker"])
        if fill["side"] == "bid":
            account["position"] += qty
            account["buy_qty"] += qty
            account["cash_ticks"] -= fill["price"] * qty
        else:
            account["position"] -= qty
            account["sell_qty"] += qty
            account["cash_ticks"] += fill["price"] * qty
    return account


if __name__ == "__main__":
    unittest.main()
