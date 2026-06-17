import subprocess
import sys
import unittest


class ExampleTests(unittest.TestCase):
    def test_example_script_runs(self):
        completed = subprocess.run(
            [sys.executable, "examples/replay_poc.py"],
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertIn("actions", completed.stdout)
        self.assertIn("responses", completed.stdout)
        self.assertIn(
            "fill ts_ns=2 payload={'order_id': 1, 'side': 'bid', "
            "'price': 100, 'qty': 2, 'maker': True}",
            completed.stdout,
        )
        self.assertIn("final_bid_queue", completed.stdout)


if __name__ == "__main__":
    unittest.main()
