"""Integration tests — end-to-end pipeline."""
import os
import sys
import json
import subprocess
import unittest

FIXTURES = os.path.join(os.path.dirname(__file__), 'fixtures')
MAIN_SCRIPT = os.path.join(os.path.dirname(__file__), '..', 'scripts', 'main.py')


class TestIntegration(unittest.TestCase):
    def _run_main(self, *extra_args):
        cmd = [sys.executable, MAIN_SCRIPT, FIXTURES] + list(extra_args)
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, f"stderr: {result.stderr}")
        return json.loads(result.stdout)

    def test_full_pipeline_pg(self):
        data = self._run_main("--dialect", "pg")
        self.assertIn("tables", data)
        self.assertIn("foreign_keys", data)
        self.assertIn("ddl", data)
        self.assertIn("CREATE TABLE customers", data["ddl"])
        fk_tables = [fk["child_table"] for fk in data["foreign_keys"]]
        self.assertIn("orders", fk_tables)

    def test_full_pipeline_mysql(self):
        data = self._run_main("--dialect", "mysql")
        self.assertIn("TINYINT(1)", data["ddl"])
        self.assertIn("INSERT INTO", data["inserts"])

    def test_full_pipeline_sqlite(self):
        data = self._run_main("--dialect", "sqlite")
        self.assertIn("REFERENCES", data["ddl"])
        self.assertNotIn("ALTER TABLE", data["ddl"])

    def test_no_inserts_flag(self):
        data = self._run_main("--no-inserts")
        self.assertEqual(data["inserts"], "")

    def test_no_normalize_flag(self):
        data = self._run_main("--no-normalize")
        self.assertEqual(data["normalization_suggestions"], [])

    def test_warnings_for_empty_csv(self):
        data = self._run_main()
        has_empty_warning = any("empty" in w.lower() for w in data["warnings"])
        self.assertTrue(has_empty_warning)

    def test_output_has_indexes(self):
        data = self._run_main()
        self.assertIn("indexes", data)
        self.assertIn("CREATE INDEX", data["indexes"])


if __name__ == "__main__":
    unittest.main()
