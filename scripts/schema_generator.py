"""DDL generation module — CREATE TABLE, FKs, indexes for multiple dialects."""
import json
import os


def _load_type_mappings(ref_dir):
    """Load dialect type mappings from reference file."""
    path = os.path.join(ref_dir, "type_mappings.json")
    with open(path, 'r') as f:
        return json.load(f)


def _map_type(col, dialect, mappings):
    """Map a dialect-neutral type to a dialect-specific type string."""
    dialect_map = mappings["dialect_types"].get(dialect, mappings["dialect_types"]["pg"])
    raw_type = col["inferred_type"]

    if raw_type == "VARCHAR":
        length = col.get("max_length", 50) or 50
        if length > mappings.get("text_threshold", 500):
            return dialect_map.get("TEXT", "TEXT")
        template = dialect_map.get("VARCHAR", "VARCHAR({len})")
        return template.replace("{len}", str(length))

    return dialect_map.get(raw_type, "TEXT")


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


def _find_pk(columns):
    """Determine the primary key column."""
    for col in columns:
        if col["name"] == "id" and col.get("unique", False):
            return col["name"]
    for col in columns:
        if col["name"] == "id":
            return col["name"]
    for col in columns:
        if col.get("unique") and not col.get("nullable") and col["inferred_type"] == "INTEGER":
            return col["name"]
    return None


def generate(profiles, fks, suggestions, dialect, ref_dir=None):
    """Generate DDL, FK constraints, and indexes for the given dialect."""
    if ref_dir is None:
        ref_dir = os.path.join(os.path.dirname(__file__), '..', 'references')

    mappings = _load_type_mappings(ref_dir)
    table_map = {p["table_name"]: p for p in profiles}
    table_names = list(table_map.keys())
    sorted_tables = _topological_sort(table_names, fks)

    ddl_parts = []
    fk_parts = []
    index_parts = []
    indexed_cols = set()

    for table_name in sorted_tables:
        profile = table_map[table_name]
        pk = _find_pk(profile["columns"])
        lines = []

        for col in profile["columns"]:
            col_type = _map_type(col, dialect, mappings)
            parts = [f"  {col['name']} {col_type}"]
            if col["name"] == pk:
                parts.append("PRIMARY KEY")
            elif not col.get("nullable", True):
                parts.append("NOT NULL")
            if col.get("unique") and col["name"] != pk:
                parts.append("UNIQUE")

            if dialect == "sqlite":
                for fk in fks:
                    if fk["child_table"] == table_name and fk["child_column"] == col["name"]:
                        parts.append(
                            f"REFERENCES {fk['parent_table']}({fk['parent_column']})"
                        )
                        break

            lines.append(" ".join(parts))

        ddl_parts.append(
            f"CREATE TABLE {table_name} (\n" + ",\n".join(lines) + "\n);"
        )

        if dialect != "sqlite":
            for fk in fks:
                if fk["child_table"] == table_name:
                    constraint = (
                        f"ALTER TABLE {table_name} ADD CONSTRAINT "
                        f"fk_{table_name}_{fk['child_column']} "
                        f"FOREIGN KEY ({fk['child_column']}) "
                        f"REFERENCES {fk['parent_table']}({fk['parent_column']});"
                    )
                    fk_parts.append(constraint)

        for fk in fks:
            if fk["child_table"] == table_name:
                idx_key = (table_name, fk["child_column"])
                if idx_key not in indexed_cols:
                    index_parts.append(
                        f"CREATE INDEX idx_{table_name}_{fk['child_column']} "
                        f"ON {table_name}({fk['child_column']});"
                    )
                    indexed_cols.add(idx_key)

        for col in profile["columns"]:
            if col["name"] == pk:
                continue
            idx_key = (table_name, col["name"])
            if idx_key in indexed_cols:
                continue
            if col.get("unique") and col["name"] != pk:
                index_parts.append(
                    f"CREATE INDEX idx_{table_name}_{col['name']} "
                    f"ON {table_name}({col['name']});"
                )
                indexed_cols.add(idx_key)

    ddl = "\n\n".join(ddl_parts)
    if fk_parts:
        ddl += "\n\n" + "\n".join(fk_parts)

    indexes = "\n".join(index_parts)
    return ddl, indexes
