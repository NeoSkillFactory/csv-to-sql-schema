"""Tests for csv_profiler module."""
import os
import sys
import unittest
import tempfile
import csv

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from csv_profiler import profile_file, profile_directory, _infer_type, _sanitize_table_name

FIXTURES = os.path.join(os.path.dirname(__file__), 'fixtures')


class TestTypeInference(unittest.TestCase):
    def test_integer_inference(self):
        t, _ = _infer_type(["1", "2", "3", "100"])
        self.assertEqual(t, "INTEGER")

    def test_float_inference(self):
        t, _ = _infer_type(["1.5", "2.3", "99.9"])
        self.assertEqual(t, "FLOAT")

    def test_boolean_inference(self):
        t, _ = _infer_type(["true", "false", "yes", "no"])
        self.assertEqual(t, "BOOLEAN")

    def test_date_inference(self):
        t, _ = _infer_type(["2024-01-15", "2024-02-20"])
        self.assertEqual(t, "DATE")

    def test_timestamp_inference(self):
        t, _ = _infer_type(["2024-01-15T10:30:00", "2024-02-20T14:00:00"])
        self.assertEqual(t, "TIMESTAMP")

    def test_varchar_fallback(self):
        t, length = _infer_type(["hello", "world"])
        self.assertEqual(t, "VARCHAR")
        self.assertEqual(length, 50)

    def test_mixed_breaks_to_varchar(self):
        t, _ = _infer_type(["1", "hello", "3"])
        self.assertEqual(t, "VARCHAR")

    def test_empty_values(self):
        t, _ = _infer_type([])
        self.assertEqual(t, "VARCHAR")


class TestProfileFile(unittest.TestCase):
    def test_nullable_detection(self):
        profile = profile_file(os.path.join(FIXTURES, "mixed_types.csv"))
        col_map = {c["name"]: c for c in profile["columns"]}
        self.assertTrue(col_map["count"]["nullable"])
        self.assertTrue(col_map["note"]["nullable"])

    def test_unique_detection(self):
        profile = profile_file(os.path.join(FIXTURES, "customers.csv"))
        col_map = {c["name"]: c for c in profile["columns"]}
        self.assertTrue(col_map["id"]["unique"])
        self.assertTrue(col_map["email"]["unique"])
        self.assertFalse(col_map["country_code"]["unique"])

    def test_empty_csv(self):
        profile = profile_file(os.path.join(FIXTURES, "empty.csv"))
        self.assertEqual(profile["row_count"], 0)
        self.assertEqual(len(profile["columns"]), 3)
        for col in profile["columns"]:
            self.assertEqual(col["inferred_type"], "VARCHAR")

    def test_row_count(self):
        profile = profile_file(os.path.join(FIXTURES, "customers.csv"))
        self.assertEqual(profile["row_count"], 10)

    def test_table_name_from_filename(self):
        self.assertEqual(_sanitize_table_name("orders-2024.csv"), "orders_2024")
        self.assertEqual(_sanitize_table_name("My Data.csv"), "my_data")


class TestProfileDirectory(unittest.TestCase):
    def test_profiles_all_csvs(self):
        profiles, warnings = profile_directory(FIXTURES)
        table_names = [p["table_name"] for p in profiles]
        self.assertIn("customers", table_names)
        self.assertIn("orders", table_names)
        self.assertIn("products", table_names)

    def test_warnings_for_empty(self):
        profiles, warnings = profile_directory(FIXTURES)
        empty_warnings = [w for w in warnings if "empty" in w.lower()]
        self.assertTrue(len(empty_warnings) > 0)


if __name__ == "__main__":
    unittest.main()
