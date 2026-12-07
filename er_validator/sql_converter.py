"""Convert SQL CREATE TABLE statements into the JSON schema model."""

import re

from .model import is_unique, pk, tables_by_name


_NAME = r"[`\"\[\]\w.]+"
_CREATE_RE = re.compile(
    r"CREATE\s+(?:TEMPORARY\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(" + _NAME + r")\s*",
    re.I,
)
_FK_RE = re.compile(
    r"FOREIGN\s+KEY\s*(?:[\`\"\w]+\s*)?\(([^)]*)\)\s*"
    r"REFERENCES\s+(" + _NAME + r")\s*(?:\(([^)]*)\))?",
    re.I,
)
_INLINE_REF_RE = re.compile(
    r"REFERENCES\s+(" + _NAME + r")\s*(?:\(([^)]*)\))?",
    re.I,
)
_ALTER_FK_RE = re.compile(
    r"ALTER\s+TABLE\s+(?:ONLY\s+)?(" + _NAME + r")\s+ADD\s+(?:CONSTRAINT\s+\S+\s+)?"
    r"FOREIGN\s+KEY\s*\(([^)]*)\)\s*REFERENCES\s+(" + _NAME + r")\s*(?:\(([^)]*)\))?",
    re.I | re.S,
)
_COMMENT_RE = re.compile(r"(?:--[^\n]*|/\*.*?\*/)", re.S)
_SKIP_PREFIXES = (
    "KEY", "INDEX", "FULLTEXT", "SPATIAL", "CHECK",
    "EXCLUDE", "PERIOD", "CONSTRAINT",
)


def _identifier(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "`\"":
        return value[1:-1]
    if len(value) >= 2 and value[0] == "[" and value[-1] == "]":
        return value[1:-1]
    return value


def _list(value):
    if not value:
        return []
    return [_identifier(item) for item in value.split(",") if item.strip()]


def _create_blocks(sql_text):
    for match in _CREATE_RE.finditer(sql_text):
        open_index = sql_text.find("(", match.end())
        if open_index < 0:
            continue
        depth = 0
        quote = None
        for index in range(open_index, len(sql_text)):
            char = sql_text[index]
            if quote:
                if char == quote:
                    quote = None
                continue
            if char in "`\"":
                quote = char
            elif char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0:
                    yield _identifier(match.group(1)), sql_text[open_index + 1:index]
                    break


def _split_items(body):
    items = []
    start = 0
    depth = 0
    quote = None
    for index, char in enumerate(body):
        if quote:
            if char == quote:
                quote = None
            continue
        if char in "`\"":
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char == "," and depth == 0:
            items.append(body[start:index].strip())
            start = index + 1
    tail = body[start:].strip()
    if tail:
        items.append(tail)
    return items


def _column_name(item):
    match = re.match(r"\s*((?:[`\"\[][^`\"\]]+[\]`\"])|(?:[\w.]+))", item)
    return _identifier(match.group(1)) if match else ""


def _column_type(item):
    name_match = re.match(r"\s*((?:[`\"\[][^`\"\]]+[\]`\"])|(?:[\w.]+))\s*(.*)$", item, re.S)
    if not name_match:
        return ""
    rest = name_match.group(2)
    constraint_match = re.search(
        r"\b(PRIMARY\s+KEY|UNIQUE|NOT\s+NULL|REFERENCES|CHECK|DEFAULT|COLLATE)",
        rest,
        re.I,
    )
    if constraint_match:
        rest = rest[:constraint_match.start()]
    return rest.strip()


def _parse_alter_foreign_keys(sql_text, tables):
    by_name = tables_by_name({"tables": tables})
    for match in _ALTER_FK_RE.finditer(sql_text):
        table_name = _identifier(match.group(1))
        columns = _list(match.group(2))
        ref_table = _identifier(match.group(3))
        ref_columns = _list(match.group(4))
        if not ref_columns:
            ref = by_name.get(ref_table)
            if ref:
                ref_columns = list(pk(ref))
        table = by_name.get(table_name)
        if table is not None:
            table["foreign_keys"].append({
                "columns": columns,
                "ref_table": ref_table,
                "ref_columns": ref_columns,
            })


def sql_to_schema(sql_text, name, derive=True):
    """Parse SQL CREATE TABLE statements into a schema model."""
    sql_text = _COMMENT_RE.sub("", sql_text)
    tables = []

    for table_name, table_body in _create_blocks(sql_text):
        table = {
            "name": table_name,
            "columns": [],
            "primary_key": [],
            "unique": [],
            "foreign_keys": [],
        }

        for item in _split_items(table_body):
            if not item:
                continue
            upper = item.upper().lstrip()

            table_match = re.match(r"PRIMARY\s+KEY\s*\(([^)]*)\)", item, re.I)
            if table_match:
                table["primary_key"] = _list(table_match.group(1))
                continue

            unique_match = re.match(r"(?:CONSTRAINT\s+\S+\s+)?UNIQUE\s*(?:KEY\s+\S+)?\s*\(([^)]*)\)", item, re.I)
            if unique_match:
                columns = _list(unique_match.group(1))
                if columns:
                    table["unique"].append(columns)
                continue

            foreign_item = item
            named_fk_match = re.match(r"CONSTRAINT\s+\S+\s+(.*)", item, re.I | re.S)
            if named_fk_match:
                foreign_item = named_fk_match.group(1)

            foreign_match = _FK_RE.match(foreign_item)
            if foreign_match:
                table["foreign_keys"].append({
                    "columns": _list(foreign_match.group(1)),
                    "ref_table": _identifier(foreign_match.group(2)),
                    "ref_columns": _list(foreign_match.group(3)),
                })
                continue

            if upper.startswith(_SKIP_PREFIXES):
                continue

            column_name = _column_name(item)
            if not column_name:
                continue

            column_upper = item.upper()
            column = {
                "name": column_name,
                "type": _column_type(item),
                "nullable": not bool(re.search(r"\bNOT\s+NULL\b", column_upper)),
                "unique": bool(re.search(r"\bUNIQUE\b", column_upper)),
            }

            if re.search(r"\bPRIMARY\s+KEY\b", column_upper):
                table["primary_key"] = [column_name]
            if re.search(r"\bUNIQUE\b", column_upper):
                column["unique"] = True

            inline_reference = _INLINE_REF_RE.search(item)
            if inline_reference:
                ref_columns = _list(inline_reference.group(2))
                table["foreign_keys"].append({
                    "columns": [column_name],
                    "ref_table": _identifier(inline_reference.group(1)),
                    "ref_columns": ref_columns,
                })

            table["columns"].append(column)

        tables.append(table)

    by_name = tables_by_name({"tables": tables})
    for table in tables:
        for foreign_key in table["foreign_keys"]:
            if foreign_key["ref_columns"]:
                continue
            ref = by_name.get(foreign_key["ref_table"])
            if ref:
                foreign_key["ref_columns"] = list(pk(ref))

    _parse_alter_foreign_keys(sql_text, tables)

    schema = {"name": name, "tables": tables, "declared": []}
    if not derive:
        return schema

    by_name = tables_by_name(schema)
    declared = []

    def add_declared(rel_name, between, cardinality):
        relationship = {
            "name": rel_name,
            "between": between,
            "cardinality": cardinality,
        }
        if relationship not in declared:
            declared.append(relationship)

    junction_tables = set()
    for table in tables:
        foreign_keys = table["foreign_keys"]
        fk_columns = set()
        for foreign_key in foreign_keys:
            fk_columns.update(foreign_key["columns"])

        if (len(foreign_keys) == 2
                and fk_columns == set(pk(table))
                and len(pk(table)) == len(fk_columns)):
            references = [foreign_key["ref_table"] for foreign_key in foreign_keys]
            if len(references) == 2:
                add_declared(table["name"], references, "M:N")
                junction_tables.add(table["name"])

    for table in tables:
        if table["name"] in junction_tables:
            continue
        for foreign_key in table["foreign_keys"]:
            if len(foreign_key["columns"]) == 1:
                if is_unique(table, foreign_key["columns"]):
                    add_declared(
                        "%s->%s" % (foreign_key["ref_table"], table["name"]),
                        [foreign_key["ref_table"], table["name"]],
                        "1:1",
                    )
                else:
                    add_declared(
                        "%s->%s" % (foreign_key["ref_table"], table["name"]),
                        [foreign_key["ref_table"], table["name"]],
                        "1:N",
                    )

    for relationship in declared:
        if relationship["cardinality"] == "M:N":
            continue
        one, other = relationship["between"]
        if relationship["cardinality"] == "1:N":
            relationship["name"] = "%s->%s" % (one, other)

    schema["declared"] = declared
    return schema
