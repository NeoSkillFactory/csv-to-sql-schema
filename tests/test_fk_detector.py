"""Tests for fk_detector module."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from csv_profiler import profile_directory
from fk_detector import detect_fks

FIXTURES = os.path.join(os.path.dirname(__file__), 'fixtures')
REF_DIR = os.path.join(os.path.dirname(__file__), '..', 'references')


class TestFKDetector(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles, _ = profile_directory(FIXTURES)
        cls.fks = detect_fks(cls.profiles, REF_DIR)

    def _find_fk(self, child_table, child_column):
        for fk in self.fks:
            if fk["child_table"] == child_table and fk["child_column"] == child_column:
                return fk
        return None

    def test_id_suffix_pattern(self):
        fk = self._find_fk("orders", "customer_id")
        self.assertIsNotNone(fk)
        self.assertEqual(fk["parent_table"], "customers")
        self.assertEqual(fk["parent_column"], "id")

    def test_product_id_detected(self):
        fk = self._find_fk("orders", "product_id")
        self.assertIsNotNone(fk)
        self.assertEqual(fk["parent_table"], "products")

    def test_confidence_with_overlap(self):
        fk = self._find_fk("orders", "customer_id")
        self.assertIsNotNone(fk)
        self.assertGreaterEqual(fk["confidence"], 0.7)

    def test_no_fk_for_standalone_table(self):
        standalone_fks = [
            fk for fk in self.fks
            if fk["child_table"] == "no_relationships"
        ]
        self.assertEqual(len(standalone_fks), 0)

    def test_ignore_id_column(self):
        id_fks = [
            fk for fk in self.fks
            if fk["child_column"] == "id"
        ]
        self.assertEqual(len(id_fks), 0)

    def test_no_self_referencing(self):
        for fk in self.fks:
            self.assertNotEqual(fk["child_table"], fk["parent_table"])

    def test_match_reason_present(self):
        for fk in self.fks:
            self.assertIn("match_reason", fk)
            self.assertTrue(len(fk["match_reason"]) > 0)


if __name__ == "__main__":
    unittest.main()
