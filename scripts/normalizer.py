"""Normalization suggestion module — detects denormalized column groups."""
from collections import Counter
from itertools import combinations


def _find_covarying_groups(profile, min_rows=5):
    """Find groups of 2-4 columns that always co-vary."""
    rows = profile.get("_rows", [])
    if len(rows) < min_rows:
        return []

    col_names = [c["name"] for c in profile["columns"]]
    results = []

    for size in (2, 3, 4):
        for group in combinations(col_names, size):
            tuples = []
            for row in rows:
                t = tuple(row.get(c, "") for c in group)
                tuples.append(t)

            distinct = set(tuples)
            ratio = len(distinct) / len(rows)

            if ratio < 0.5 and len(distinct) >= 2:
                results.append({
                    "columns": list(group),
                    "distinct_combos": len(distinct),
                    "row_count": len(rows),
                    "ratio": ratio,
                })

    filtered = _remove_subsets(results)
    return filtered


def _remove_subsets(groups):
    """Remove smaller groups that are subsets of larger ones."""
    if not groups:
        return []

    groups.sort(key=lambda g: len(g["columns"]), reverse=True)
    kept = []
    for g in groups:
        col_set = set(g["columns"])
        is_subset = any(col_set < set(k["columns"]) for k in kept)
        if not is_subset:
            kept.append(g)
    return kept


def _pick_table_name(columns):
    """Derive a suggested table name from columns in the group."""
    candidates = []
    for col in columns:
        clean = col.replace("_id", "").replace("_code", "").replace("_ref", "")
        if clean:
            candidates.append(clean)

    if not candidates:
        return "extracted_table"

    longest = max(candidates, key=len)
    if not longest.endswith("s"):
        longest += "s"
    return longest


def _pick_pk(columns, profile):
    """Pick the shortest unique column as the suggested primary key."""
    col_data = {c["name"]: c for c in profile["columns"]}
    sorted_cols = sorted(columns, key=len)

    for col in sorted_cols:
        cd = col_data.get(col)
        if cd and cd.get("unique", False):
            return col

    return sorted_cols[0]


def suggest(profiles):
    """Analyze profiles and return normalization suggestions."""
    suggestions = []

    for profile in profiles:
        groups = _find_covarying_groups(profile)

        for group in groups:
            table_name = _pick_table_name(group["columns"])
            pk = _pick_pk(group["columns"], profile)
            reduction = (1 - group["distinct_combos"] / group["row_count"]) * 100

            suggestions.append({
                "source_table": profile["table_name"],
                "columns": group["columns"],
                "suggested_table": table_name,
                "suggested_pk": pk,
                "reason": (
                    f"{len(group['columns'])} columns co-vary perfectly "
                    f"across {group['row_count']} rows with only "
                    f"{group['distinct_combos']} distinct combinations"
                ),
                "row_reduction_pct": round(reduction, 1),
            })

    return suggestions
