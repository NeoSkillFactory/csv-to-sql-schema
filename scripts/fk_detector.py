"""Foreign key relationship detection module."""
import json
import re
import os

DEFAULT_PATTERNS = [
    {"regex": r"^(.+)_id$", "parent_table_rule": "{match}s", "parent_column": "id"},
    {"regex": r"^(.+)_ref$", "parent_table_rule": "{match}s", "parent_column": "id"},
    {"regex": r"^(.+)_fk$", "parent_table_rule": "{match}s", "parent_column": "id"},
    {"regex": r"^fk_(.+)$", "parent_table_rule": "{match}s", "parent_column": "id"},
]

DEFAULT_IGNORE = {"id", "pk", "uid", "uuid", "created_at", "updated_at"}


def _load_patterns(ref_dir):
    """Load FK patterns from reference file or use defaults."""
    fk_path = os.path.join(ref_dir, "fk_patterns.json")
    if os.path.exists(fk_path):
        with open(fk_path, 'r') as f:
            data = json.load(f)
        return (
            data.get("patterns", DEFAULT_PATTERNS),
            data.get("value_overlap_threshold", 0.8),
            set(data.get("ignore_columns", DEFAULT_IGNORE)),
        )
    return DEFAULT_PATTERNS, 0.8, DEFAULT_IGNORE


def _get_column_values(profile, col_name):
    """Extract distinct non-empty values for a column from profile rows."""
    values = set()
    for row in profile.get("_rows", []):
        val = row.get(col_name, "").strip()
        if val:
            values.add(val)
    return values


def _find_table(profiles, table_name):
    """Find a profile by table name."""
    for p in profiles:
        if p["table_name"] == table_name:
            return p
    return None


def _compute_overlap(child_values, parent_values):
    """Compute the fraction of child values found in parent values."""
    if not child_values:
        return 0.0
    overlap = child_values & parent_values
    return len(overlap) / len(child_values)


def detect_fks(profiles, ref_dir=None):
    """Detect foreign key relationships across profiled tables."""
    if ref_dir is None:
        ref_dir = os.path.join(os.path.dirname(__file__), '..', 'references')

    patterns, overlap_threshold, ignore_cols = _load_patterns(ref_dir)
    candidates = []
    seen = set()

    for profile in profiles:
        for col in profile["columns"]:
            col_name = col["name"]
            if col_name in ignore_cols:
                continue

            for pattern in patterns:
                m = re.match(pattern["regex"], col_name)
                if not m:
                    continue

                match_str = m.group(1)
                parent_table_name = pattern["parent_table_rule"].replace(
                    "{match}", match_str
                )
                parent_col = pattern["parent_column"]
                parent_profile = _find_table(profiles, parent_table_name)

                if not parent_profile:
                    continue

                parent_has_col = any(
                    c["name"] == parent_col for c in parent_profile["columns"]
                )
                if not parent_has_col:
                    continue

                key = (profile["table_name"], col_name,
                       parent_table_name, parent_col)
                if key in seen:
                    continue
                seen.add(key)

                child_vals = _get_column_values(profile, col_name)
                parent_vals = _get_column_values(parent_profile, parent_col)
                overlap = _compute_overlap(child_vals, parent_vals)

                if overlap >= overlap_threshold:
                    confidence = 0.95
                    reason = "naming_pattern + value_overlap"
                elif overlap > 0:
                    confidence = 0.7
                    reason = "naming_pattern"
                else:
                    confidence = 0.7
                    reason = "naming_pattern"

                candidates.append({
                    "child_table": profile["table_name"],
                    "child_column": col_name,
                    "parent_table": parent_table_name,
                    "parent_column": parent_col,
                    "confidence": confidence,
                    "match_reason": reason,
                })
                break

    return candidates
