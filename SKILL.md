---
name: csv-to-sql-schema
description: "Analyzes CSV files, infers column types and foreign key relationships, and generates normalized SQL schemas with CREATE TABLE, indexes, and INSERT statements. Use when: csv to sql, generate schema from csv, import csv to database, csv foreign keys, normalize csv data."
version: 1.0.0
metadata: {"openclaw": {"emoji": "🗄️", "requires": {"bins": ["python3"]}}}
---

## What it does

Scans a directory of CSV files, automatically infers SQL column types (INTEGER, VARCHAR, FLOAT, DATE, BOOLEAN, TIMESTAMP), detects foreign key relationships via naming conventions and value overlap analysis, and generates production-ready DDL for PostgreSQL, MySQL, or SQLite. Optionally suggests 2NF/3NF normalization for denormalized data patterns.

## Usage

```bash
# Generate PostgreSQL schema from a directory of CSVs
python3 scripts/main.py /path/to/csvs/

# Target MySQL dialect
python3 scripts/main.py /path/to/csvs/ --dialect mysql

# SQLite with no INSERT statements
python3 scripts/main.py /path/to/csvs/ --dialect sqlite --no-inserts
```

Output is JSON to stdout containing `tables`, `foreign_keys`, `normalization_suggestions`, `ddl`, `inserts`, `indexes`, and `warnings`.

### Flags

| Flag | Description |
|---|---|
| `--dialect pg\|mysql\|sqlite` | Target SQL dialect (default: `pg`) |
| `--no-normalize` | Skip normalization suggestions |
| `--no-inserts` | Skip INSERT statement generation |
| `--batch-size N` | Rows per INSERT batch (default: 100) |
| `--sample-rows N` | Max rows to sample for type inference (0 = all) |

## When to use / when NOT to use

| Use when | Do NOT use when |
|---|---|
| You have CSV files and need a SQL schema | You need to connect to a live database |
| You want to detect FK relationships across CSVs | You need real-time ETL or streaming |
| You need DDL for pg, mysql, or sqlite | You need NoSQL schema generation |
| You want normalization suggestions | You need complex stored procedures |

## Edge cases and limitations

- Empty CSVs produce warnings but do not fail the pipeline
- Type inference uses distinct values; rare malformed values in large datasets may be masked
- FK detection relies on `_id`/`_ref`/`_fk` naming patterns and value overlap — unconventionally named FKs won't be detected
- Generated SQL is text output, not executed against any database
- VARCHAR length is rounded up to nearest 50 (min 50, max 4000); columns exceeding 500 chars become TEXT
