"""Helpers for the JSON schema model (the contract between both halves).

Schema layout:
{
  "name": "university",
  "tables": [
    {"name": "student",
     "columns": [{"name": "student_id", "type": "INT", "nullable": false, "unique": false}],
     "primary_key": ["student_id"],
     "foreign_keys": [{"columns": ["x"], "ref_table": "t", "ref_columns": ["y"]}],
     "unique": [["a", "b"]]}            # optional composite UNIQUE constraints
  ],
  "declared": [                          # the designer's intent
     {"name": "professor->course", "between": ["professor", "course"], "cardinality": "1:N"}
  ]
}

Conventions
- All identifiers are lowercase (the SQL converter lowercases them).
- For "1:N", between[0] is the "one" side and between[1] the "many" side
  (the many side should hold the foreign key).
- For "1:1" and "M:N" the order of `between` does not matter.
"""
import copy
import json


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(schema, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2)
        f.write("\n")


def clone(schema):
    return copy.deepcopy(schema)


def tables_by_name(schema):
    return {t["name"]: t for t in schema["tables"]}


def pk(table):
    return tuple(table.get("primary_key", []))


def column_names(table):
    return [c["name"] for c in table["columns"]]


def unique_sets(table):
    """Every column set that is guaranteed unique: the PK, UNIQUE columns, composite UNIQUEs."""
    sets = []
    if table.get("primary_key"):
        sets.append(frozenset(table["primary_key"]))
    for c in table["columns"]:
        if c.get("unique"):
            sets.append(frozenset([c["name"]]))
    for u in table.get("unique", []):
        if u:
            sets.append(frozenset(u))
    return sets


def is_unique(table, cols):
    """True if the columns `cols` can hold each value combination at most once."""
    s = set(cols)
    return any(u <= s for u in unique_sets(table))


def is_key(table, cols):
    """True if `cols` is exactly a PK or UNIQUE set (what a foreign key should reference)."""
    return frozenset(cols) in unique_sets(table)


def fks_to(table, ref_name):
    return [fk for fk in table.get("foreign_keys", []) if fk["ref_table"] == ref_name]
