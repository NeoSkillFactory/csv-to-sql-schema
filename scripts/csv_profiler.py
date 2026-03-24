"""CSV scanning and type inference module."""
import csv
import re
import os
from pathlib import Path


def _sanitize_table_name(filename):
    """Derive a snake_case table name from a CSV filename."""
    name = Path(filename).stem
    name = re.sub(r'[^a-zA-Z0-9]', '_', name)
    name = re.sub(r'_+', '_', name).strip('_').lower()
    return name


def _infer_type(values):
    """Infer the SQL type for a list of non-empty string values."""
    if not values:
        return "VARCHAR", 255

    bool_pattern = re.compile(r'^(true|false|yes|no|0|1)$', re.IGNORECASE)
    int_pattern = re.compile(r'^-?\d+$')
    float_pattern = re.compile(r'^-?\d+\.\d+$')
    date_pattern = re.compile(r'^(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})$')
    ts_pattern = re.compile(r'^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}')

    if all(bool_pattern.match(v) for v in values):
        return "BOOLEAN", 0

    if all(int_pattern.match(v) for v in values):
        max_digits = max(len(v.lstrip('-')) for v in values)
        if max_digits <= 18:
            return "INTEGER", 0
        return "VARCHAR", _round_length(max(len(v) for v in values))

    if all(float_pattern.match(v) for v in values):
        return "FLOAT", 0

    if all(date_pattern.match(v) for v in values):
        return "DATE", 0

    if all(ts_pattern.match(v) for v in values):
        return "TIMESTAMP", 0

    max_len = max(len(v) for v in values) if values else 50
    return "VARCHAR", _round_length(max_len)


def _round_length(length):
    """Round VARCHAR length up to nearest 50, min 50, max 4000."""
    if length <= 0:
        return 50
    rounded = ((length + 49) // 50) * 50
    return max(50, min(rounded, 4000))


def profile_file(filepath, sample_rows=0):
    """Profile a single CSV file, returning a TableProfile dict."""
    table_name = _sanitize_table_name(os.path.basename(filepath))

    with open(filepath, 'r', newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            return _empty_profile(filepath, table_name)

        rows = []
        for i, row in enumerate(reader):
            rows.append(row)
            if sample_rows > 0 and i + 1 >= sample_rows:
                break

    if not rows:
        return _empty_profile(filepath, table_name, reader.fieldnames)

    columns = []
    for col_name in reader.fieldnames:
        all_values = [row.get(col_name, '').strip() for row in rows]
        non_empty = [v for v in all_values if v != '']
        null_count = len(all_values) - len(non_empty)
        distinct = set(non_empty)

        inferred_type, max_len = _infer_type(list(distinct))
        columns.append({
            "name": col_name,
            "inferred_type": inferred_type,
            "nullable": null_count > 0,
            "unique": len(distinct) == len(rows) and len(rows) > 0,
            "sample_values": list(distinct)[:5],
            "distinct_count": len(distinct),
            "null_count": null_count,
            "max_length": max_len if inferred_type == "VARCHAR" else 0,
        })

    return {
        "file": os.path.basename(filepath),
        "table_name": table_name,
        "row_count": len(rows),
        "columns": columns,
        "_rows": rows,
    }


def _empty_profile(filepath, table_name, fieldnames=None):
    """Return a profile for an empty or headerless CSV."""
    columns = []
    if fieldnames:
        for col_name in fieldnames:
            columns.append({
                "name": col_name,
                "inferred_type": "VARCHAR",
                "nullable": True,
                "unique": False,
                "sample_values": [],
                "distinct_count": 0,
                "null_count": 0,
                "max_length": 255,
            })
    return {
        "file": os.path.basename(filepath),
        "table_name": table_name,
        "row_count": 0,
        "columns": columns,
        "_rows": [],
    }


def profile_directory(dirpath, sample_rows=0):
    """Profile all CSV files in a directory."""
    profiles = []
    warnings = []
    csv_files = sorted(Path(dirpath).glob('*.csv'))

    for csv_file in csv_files:
        try:
            profile = profile_file(str(csv_file), sample_rows)
            profiles.append(profile)
            if profile["row_count"] == 0:
                warnings.append(f"{csv_file.name} has no data rows")
        except Exception as e:
            warnings.append(f"Error reading {csv_file.name}: {e}")

    return profiles, warnings
