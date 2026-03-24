"""Tests for normalizer module."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from csv_profiler import profile_file
from normalizer import suggest


FIXTURES = os.path.join(os.path.dirname(__file__), 'fixtures')


class TestNormalizer(unittest.TestCase):
    def test_covarying_pair_detected(self):
        profile = profile_file(os.path.join(FIXTURES, "customers.csv"))
        suggestions = suggest([profile])
        country_sug = [
            s for s in suggestions
            if "country_code" in s["columns"] and "country_name" in s["columns"]
        ]
        self.assertTrue(len(country_sug) > 0, "Should detect country_code/country_name covariance")
        sug = country_sug[0]
        self.assertGreater(sug["row_reduction_pct"], 0)

    def test_no_normalization_for_standalone(self):
        profile = profile_file(os.path.join(FIXTURES, "no_relationships.csv"))
        suggestions = suggest([profile])
        self.assertEqual(len(suggestions), 0)

    def test_small_table_skipped(self):
        profile = profile_file(os.path.join(FIXTURES, "products.csv"))
        suggestions = suggest([profile])
        category_sug = [
            s for s in suggestions
            if "category" in s["columns"]
        ]
        self.assertEqual(len(category_sug), 0, "5-row table should not trigger normalization for category")

    def test_suggestion_has_required_fields(self):
        profile = profile_file(os.path.join(FIXTURES, "customers.csv"))
        suggestions = suggest([profile])
        if suggestions:
            sug = suggestions[0]
            self.assertIn("source_table", sug)
            self.assertIn("columns", sug)
            self.assertIn("suggested_table", sug)
            self.assertIn("suggested_pk", sug)
            self.assertIn("reason", sug)
            self.assertIn("row_reduction_pct", sug)

    def test_empty_csv_no_crash(self):
        profile = profile_file(os.path.join(FIXTURES, "empty.csv"))
        suggestions = suggest([profile])
        self.assertEqual(len(suggestions), 0)


if __name__ == "__main__":
    unittest.main()
