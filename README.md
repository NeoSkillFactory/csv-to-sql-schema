# csv-to-sql-schema

![Audit](https://img.shields.io/badge/audit%3A%20PASS-brightgreen) ![License](https://img.shields.io/badge/license-MIT-blue) ![OpenClaw](https://img.shields.io/badge/OpenClaw-skill-orange)

> Analyzes CSV files, infers column types and foreign key relationships, and generates normalized SQL schemas with CREATE TABLE, indexes, and INSERT statements. Use when: csv to sql, generate schema from csv, import csv to database, csv foreign keys, normalize csv data.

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

## Installation

### OpenClaw (recommended)

Copy the skill into your OpenClaw skills directory:

```bash
git clone https://github.com/NeoSkillFactory/csv-to-sql-schema.git
cp -r csv-to-sql-schema ~/.openclaw/skills/csv-to-sql-schema
```

### Standalone

```bash
git clone https://github.com/NeoSkillFactory/csv-to-sql-schema.git
cd csv-to-sql-schema
npm install
```

## License

MIT © NeoSkillFactory
