import unittest


class ImportTests(unittest.TestCase):
    def test_package_imports(self):
        import trilobite

        expected_exports = {
            "EquityAnalyzer",
            "Event",
            "FillMetricsAnalyzer",
            "InventoryAnalyzer",
            "LimitOrderAction",
            "OrderLifecycleAnalyzer",
            "QueueConfig",
            "Side",
            "SimulationOutput",
            "run_strategy_loop",
        }

        self.assertLessEqual(expected_exports, set(trilobite.__all__))
        for name in expected_exports:
            self.assertIsNotNone(getattr(trilobite, name))
