"""INSERT/COPY statement generation with FK dependency ordering."""


def _topological_sort(table_names, fks):
    """Sort tables so parents come before children."""
    graph = {t: set() for t in table_names}
    for fk in fks:
        child = fk["child_table"]
        parent = fk["parent_table"]
        if child in graph and parent in graph:
            graph[child].add(parent)

    sorted_tables = []
    visited = set()
    in_progress = set()

    def visit(node):
        if node in visited:
            return
        if node in in_progress:
            return
        in_progress.add(node)
        for dep in graph.get(node, set()):
            visit(dep)
        in_progress.discard(node)
        visited.add(node)
        sorted_tables.append(node)

    for t in table_names:
        visit(t)

    return sorted_tables


def _escape_value(value, col_type):
    """Escape a value for SQL insertion."""
    if value is None or value.strip() == "":
        return "NULL"
    v = value.strip()
    if col_type in ("INTEGER", "FLOAT", "BOOLEAN"):
        if col_type == "BOOLEAN":
            lower = v.lower()
            if lower in ("true", "yes", "1"):
                return "1"
            return "0"
        return v
    escaped = v.replace("'", "''")
    return f"'{escaped}'"


def generate(profiles, fks, dialect, batch_size=100):
    """Generate INSERT statements for all tables in dependency order."""
    table_map = {p["table_name"]: p for p in profiles}
    table_names = list(table_map.keys())
    sorted_tables = _topological_sort(table_names, fks)

    output_parts = []

    for table_name in sorted_tables:
        profile = table_map[table_name]
        rows = profile.get("_rows", [])

        if not rows:
            output_parts.append(f"-- Table {table_name} has no data")
            continue

        col_names = [c["name"] for c in profile["columns"]]
        col_types = {c["name"]: c["inferred_type"] for c in profile["columns"]}
        col_list = ", ".join(col_names)

        if dialect == "sqlite":
            stmts = _generate_single_row_inserts(
                table_name, col_names, col_types, rows
            )
            output_parts.append("\n".join(stmts))
        else:
            stmts = _generate_batched_inserts(
                table_name, col_names, col_types, rows, batch_size
            )
            output_parts.append("\n".join(stmts))

    return "\n\n".join(output_parts)


def _generate_single_row_inserts(table_name, col_names, col_types, rows):
    """Generate one INSERT per row (for SQLite compatibility)."""
    col_list = ", ".join(col_names)
    stmts = []
    for row in rows:
        values = []
        for col in col_names:
            val = row.get(col, "")
            values.append(_escape_value(val, col_types.get(col, "VARCHAR")))
        vals_str = ", ".join(values)
        stmts.append(f"INSERT INTO {table_name} ({col_list}) VALUES ({vals_str});")
    return stmts


def _generate_batched_inserts(table_name, col_names, col_types, rows, batch_size):
    """Generate multi-row INSERT statements in batches."""
    col_list = ", ".join(col_names)
    stmts = []

    for i in range(0, len(rows), batch_size):
        batch = rows[i:i + batch_size]
        value_rows = []
        for row in batch:
            values = []
            for col in col_names:
                val = row.get(col, "")
                values.append(_escape_value(val, col_types.get(col, "VARCHAR")))
            value_rows.append(f"  ({', '.join(values)})")

        stmt = (
            f"INSERT INTO {table_name} ({col_list}) VALUES\n"
            + ",\n".join(value_rows)
            + ";"
        )
        stmts.append(stmt)

    return stmts
