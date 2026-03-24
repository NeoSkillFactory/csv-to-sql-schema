#!/usr/bin/env python3
"""Orchestrator: CSV-to-SQL schema generation pipeline."""
import argparse
import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from csv_profiler import profile_directory
from fk_detector import detect_fks
from normalizer import suggest
from schema_generator import generate as generate_schema
from data_loader import generate as generate_inserts


def parse_args(argv=None):
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Analyze CSV files and generate SQL schema"
    )
    parser.add_argument("path", help="Directory or CSV file path")
    parser.add_argument(
        "--dialect", choices=["pg", "mysql", "sqlite"], default="pg",
        help="Target SQL dialect (default: pg)"
    )
    parser.add_argument(
        "--no-normalize", action="store_true",
        help="Skip normalization suggestions"
    )
    parser.add_argument(
        "--no-inserts", action="store_true",
        help="Skip INSERT statement generation"
    )
    parser.add_argument(
        "--batch-size", type=int, default=100,
        help="Rows per INSERT batch (default: 100)"
    )
    parser.add_argument(
        "--sample-rows", type=int, default=0,
        help="Max rows to sample (0 = all)"
    )
    return parser.parse_args(argv)


def run(args):
    """Execute the full pipeline and return the result dict."""
    path = os.path.abspath(args.path)

    if not os.path.exists(path):
        return {"error": f"Path does not exist: {path}"}

    if os.path.isfile(path):
        dirpath = os.path.dirname(path)
    else:
        dirpath = path

    ref_dir = os.path.join(os.path.dirname(__file__), '..', 'references')

    profiles, warnings = profile_directory(dirpath, args.sample_rows)

    if not profiles:
        return {"error": "No CSV files found", "warnings": warnings}

    fks = detect_fks(profiles, ref_dir)

    norm_suggestions = []
    if not args.no_normalize:
        norm_suggestions = suggest(profiles)

    ddl, indexes = generate_schema(
        profiles, fks, norm_suggestions, args.dialect, ref_dir
    )

    inserts = ""
    if not args.no_inserts:
        inserts = generate_inserts(
            profiles, fks, args.dialect, args.batch_size
        )

    clean_tables = []
    for p in profiles:
        clean_p = {k: v for k, v in p.items() if k != "_rows"}
        clean_tables.append(clean_p)

    return {
        "tables": clean_tables,
        "foreign_keys": fks,
        "normalization_suggestions": norm_suggestions,
        "ddl": ddl,
        "inserts": inserts,
        "indexes": indexes,
        "warnings": warnings,
    }


def main(argv=None):
    """Entry point."""
    args = parse_args(argv)
    result = run(args)

    if "error" in result:
        print(json.dumps(result, indent=2), file=sys.stderr)
        sys.exit(1)

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
