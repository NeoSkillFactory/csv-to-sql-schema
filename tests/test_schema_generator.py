"""Tests for schema_generator module."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from csv_profiler import profile_directory
from fk_detector import detect_fks
from schema_generator import generate, _topological_sort

FIXTURES = os.path.join(os.path.dirname(__file__), 'fixtures')
REF_DIR = os.path.join(os.path.dirname(__file__), '..', 'references')


class TestSchemaGenerator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles, _ = profile_directory(FIXTURES)
        cls.fks = detect_fks(cls.profiles, REF_DIR)

    def test_pg_types(self):
        ddl, _ = generate(self.profiles, self.fks, [], "pg", REF_DIR)
        self.assertIn("INTEGER", ddl)
        self.assertIn("CREATE TABLE", ddl)

    def test_mysql_types(self):
        ddl, _ = generate(self.profiles, self.fks, [], "mysql", REF_DIR)
        self.assertIn("TINYINT(1)", ddl)

    def test_sqlite_types(self):
        ddl, _ = generate(self.profiles, self.fks, [], "sqlite", REF_DIR)
        self.assertNotIn("ALTER TABLE", ddl)
        self.assertIn("REFERENCES", ddl)

    def test_pk_detection(self):
        ddl, _ = generate(self.profiles, self.fks, [], "pg", REF_DIR)
        self.assertIn("PRIMARY KEY", ddl)

    def test_fk_constraint_pg(self):
        ddl, _ = generate(self.profiles, self.fks, [], "pg", REF_DIR)
        self.assertIn("ALTER TABLE", ddl)
        self.assertIn("FOREIGN KEY", ddl)

    def test_fk_inline_sqlite(self):
        ddl, _ = generate(self.profiles, self.fks, [], "sqlite", REF_DIR)
        self.assertIn("REFERENCES customers(id)", ddl)

    def test_index_on_fk(self):
        _, indexes = generate(self.profiles, self.fks, [], "pg", REF_DIR)
        self.assertIn("CREATE INDEX", indexes)
        self.assertIn("customer_id", indexes)

    def test_topological_order(self):
        fks = [{"child_table": "orders", "parent_table": "customers"}]
        order = _topological_sort(["orders", "customers"], fks)
        ci = order.index("customers")
        oi = order.index("orders")
        self.assertLess(ci, oi, "customers should come before orders")


if __name__ == "__main__":
    unittest.main()
