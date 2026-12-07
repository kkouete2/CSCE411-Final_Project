"""The three core checks. Each takes (schema, mode) and returns a list of error dicts.

mode is "strict" or "lenient". An error is {"type", "location", "message"}.
"""
from .model import tables_by_name, pk, is_unique, is_key, fks_to, column_names

MISSING_JUNCTION = "MISSING_JUNCTION"
CARDINALITY = "CARDINALITY"
FK_TARGET = "FK_TARGET"
ERROR_TYPES = (MISSING_JUNCTION, CARDINALITY, FK_TARGET)


def _err(type_, location, message):
    return {"type": type_, "location": location, "message": message}


def fk_location(table_name, fk):
    return "%s(%s)" % (table_name, ",".join(fk["columns"]))


# ---------------------------------------------------------------- check 1
def find_junctions(schema, a, b):
    """Tables that hold a foreign key to both a and b (two FKs to a if a == b)."""
    out = []
    for t in schema["tables"]:
        if t["name"] in (a, b):
            continue
        if a == b:
            ok = len(fks_to(t, a)) >= 2
        else:
            ok = bool(fks_to(t, a)) and bool(fks_to(t, b))
        if ok:
            out.append(t)
    return out


def strict_junction_ok(t, a, b):
    """Exactly two FKs (one per side) and together they form the table's primary key."""
    fks = t.get("foreign_keys", [])
    if len(fks) != 2:
        return False
    if sorted(fk["ref_table"] for fk in fks) != sorted([a, b]):
        return False
    cols = set()
    for fk in fks:
        cols |= set(fk["columns"])
    return cols == set(pk(t))


def lenient_junction_ok(t, a, b):
    """Exactly two FKs for a and b, with the FK pair guaranteed unique."""
    fks = t.get("foreign_keys", [])
    if len(fks) != 2:
        return False
    if sorted(fk["ref_table"] for fk in fks) != sorted([a, b]):
        return False
    cols = set()
    for fk in fks:
        cols |= set(fk["columns"])
    return is_unique(t, cols)


def check_junction(schema, mode):
    errors = []
    for rel in schema.get("declared", []):
        if rel["cardinality"] != "M:N":
            continue
        a, b = rel["between"]
        cands = find_junctions(schema, a, b)
        if not cands:
            errors.append(_err(MISSING_JUNCTION, rel["name"],
                               "%s and %s are declared M:N but no table holds foreign keys to both" % (a, b)))
        elif mode == "strict" and not any(strict_junction_ok(t, a, b) for t in cands):
            errors.append(_err(MISSING_JUNCTION, rel["name"],
                               "table(s) %s link %s and %s but do not have exactly two FKs forming the "
                               "composite primary key" % (", ".join(t["name"] for t in cands), a, b)))
        elif mode == "lenient" and not any(lenient_junction_ok(t, a, b) for t in cands):
            errors.append(_err(MISSING_JUNCTION, rel["name"],
                               "table(s) %s link %s and %s but the FK pair is not unique" %
                               (", ".join(t["name"] for t in cands), a, b)))
    return errors


# ---------------------------------------------------------------- check 2
def links(schema, rel):
    """FKs that implement a 1:1 or 1:N relationship: list of (table, fk, direction).

    direction "down": FK sits on between[1] (the "many" side) and points at between[0].
    direction "up":   FK sits on between[0] and points at between[1].
    """
    tbl = tables_by_name(schema)
    one, other = rel["between"]
    res = []
    if other in tbl:
        res += [(tbl[other], fk, "down") for fk in fks_to(tbl[other], one)]
    if one != other and one in tbl:
        res += [(tbl[one], fk, "up") for fk in fks_to(tbl[one], other)]
    return res


def check_cardinality(schema, mode):
    errors = []
    tbl = tables_by_name(schema)
    for rel in schema.get("declared", []):
        card = rel["cardinality"]
        if card not in ("1:1", "1:N"):
            continue
        one, other = rel["between"]
        if one not in tbl or other not in tbl:
            errors.append(_err(CARDINALITY, rel["name"], "relationship refers to a table that does not exist"))
            continue
        ls = links(schema, rel)
        down = [(t, fk) for t, fk, d in ls if d == "down"]
        up = [(t, fk) for t, fk, d in ls if d == "up"]
        if card == "1:N":
            if not down:
                if up:
                    errors.append(_err(CARDINALITY, rel["name"],
                                       "declared 1:N (%s one, %s many) but the FK is on the wrong side" % (one, other)))
                else:
                    errors.append(_err(CARDINALITY, rel["name"],
                                       "declared 1:N but no foreign key links %s and %s" % (one, other)))
            elif mode == "strict" and all(is_unique(t, fk["columns"]) for t, fk in down):
                errors.append(_err(CARDINALITY, rel["name"],
                                   "declared 1:N but the FK on %s is UNIQUE, so it enforces 1:1" % other))
        else:  # 1:1
            if not ls:
                errors.append(_err(CARDINALITY, rel["name"],
                                   "declared 1:1 but no foreign key links %s and %s" % (one, other)))
            elif not any(is_unique(t, fk["columns"]) for t, fk, _ in ls):
                errors.append(_err(CARDINALITY, rel["name"],
                                   "declared 1:1, enforced 1:N (FK column is not UNIQUE)"))
    return errors


# ---------------------------------------------------------------- check 3
def check_fk_target(schema, mode):
    errors = []
    tbl = tables_by_name(schema)
    for t in schema["tables"]:
        for fk in t.get("foreign_keys", []):
            loc = fk_location(t["name"], fk)
            ref = tbl.get(fk["ref_table"])
            if ref is None:
                errors.append(_err(FK_TARGET, loc, "references missing table %s" % fk["ref_table"]))
                continue
            missing = [c for c in fk["ref_columns"] if c not in column_names(ref)]
            if missing or len(fk["columns"]) != len(fk["ref_columns"]):
                errors.append(_err(FK_TARGET, loc, "references column(s) that do not match or do not exist in %s"
                                   % ref["name"]))
                continue
            if mode == "strict":
                ok = set(fk["ref_columns"]) == set(pk(ref))
                need = "a primary key"
            else:
                ok = is_key(ref, fk["ref_columns"])
                need = "a primary key or UNIQUE"
            if not ok:
                errors.append(_err(FK_TARGET, loc, "references %s(%s), which is not %s"
                                   % (ref["name"], ",".join(fk["ref_columns"]), need)))
    return errors