"""Tests for data_loader module."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from csv_profiler import profile_directory
from fk_detector import detect_fks
from data_loader import generate, _escape_value

FIXTURES = os.path.join(os.path.dirname(__file__), 'fixtures')
REF_DIR = os.path.join(os.path.dirname(__file__), '..', 'references')


class TestEscapeValue(unittest.TestCase):
    def test_string_escaping(self):
        result = _escape_value("O'Brien", "VARCHAR")
        self.assertEqual(result, "'O''Brien'")

    def test_null_handling(self):
        result = _escape_value("", "INTEGER")
        self.assertEqual(result, "NULL")

    def test_integer_passthrough(self):
        result = _escape_value("42", "INTEGER")
        self.assertEqual(result, "42")

    def test_boolean_true(self):
        result = _escape_value("true", "BOOLEAN")
        self.assertEqual(result, "1")

    def test_boolean_false(self):
        result = _escape_value("false", "BOOLEAN")
        self.assertEqual(result, "0")


class TestDataLoader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles, _ = profile_directory(FIXTURES)
        cls.fks = detect_fks(cls.profiles, REF_DIR)

    def test_insert_order(self):
        output = generate(self.profiles, self.fks, "pg")
        cust_pos = output.find("INSERT INTO customers")
        order_pos = output.find("INSERT INTO orders")
        if cust_pos >= 0 and order_pos >= 0:
            self.assertLess(cust_pos, order_pos,
                            "customers INSERTs should come before orders")

    def test_batch_sizing(self):
        output = generate(self.profiles, self.fks, "pg", batch_size=5)
        insert_count = output.count("INSERT INTO orders")
        self.assertGreater(insert_count, 1, "15 rows with batch=5 should produce multiple INSERTs")

    def test_sqlite_single_row(self):
        output = generate(self.profiles, self.fks, "sqlite")
        lines = [l for l in output.split("\n") if l.startswith("INSERT INTO orders")]
        order_profile = next(p for p in self.profiles if p["table_name"] == "orders")
        self.assertEqual(len(lines), order_profile["row_count"])

    def test_empty_table_skip(self):
        output = generate(self.profiles, self.fks, "pg")
        self.assertIn("-- Table empty has no data", output)

    def test_generates_all_tables(self):
        output = generate(self.profiles, self.fks, "pg")
        self.assertIn("INSERT INTO customers", output)
        self.assertIn("INSERT INTO products", output)


if __name__ == "__main__":
    unittest.main()
