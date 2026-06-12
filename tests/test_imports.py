import unittest


class ImportTests(unittest.TestCase):
    def test_package_imports(self):
        import trilobite_sim

        self.assertEqual(trilobite_sim.__all__, [])
