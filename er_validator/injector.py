"""Error injector: plants ONE error per copy by editing the implementation only.

The declared layer is never touched, so the diagram and the keys now disagree.
Each injector returns a list of (mutated_schema, expected_errors, description).
Benign variants are acceptable designs: expected_errors is empty. Strict mode may
raise a false alarm on them, which is the strict-vs-lenient trade-off we measure.
"""
from .checks import MISSING_JUNCTION, CARDINALITY, FK_TARGET, find_junctions, links
from .model import clone, tables_by_name, pk, is_unique, column_names


def inject_missing_junction(schema):
    out = []
    for rel in schema["declared"]:
        if rel["cardinality"] != "M:N":
            continue
        a, b = rel["between"]
        cands = find_junctions(schema, a, b)
        if len(cands) != 1:
            continue
        j = cands[0]["name"]
        if any(fk["ref_table"] == j for t in schema["tables"] for fk in t["foreign_keys"]):
            continue
        s = clone(schema)
        s["tables"] = [t for t in s["tables"] if t["name"] != j]
        out.append((s, [{"type": MISSING_JUNCTION, "location": rel["name"]}], "drop table %s" % j))
    return out


def inject_missing_unique(schema):
    out = []
    for rel in schema["declared"]:
        if rel["cardinality"] != "1:1":
            continue
        ls = links(schema, rel)
        if len(ls) != 1 or not is_unique(ls[0][0], ls[0][1]["columns"]):
            continue
        tname, cols = ls[0][0]["name"], set(ls[0][1]["columns"])
        s = clone(schema)
        t = tables_by_name(s)[tname]
        for c in t["columns"]:
            if c["name"] in cols:
                c["unique"] = False
        t["unique"] = [u for u in t.get("unique", []) if not set(u) <= cols]
        if is_unique(t, cols):  # still unique because of the primary key: cannot remove cleanly
            continue
        out.append((s, [{"type": CARDINALITY, "location": rel["name"]}],
                    "remove UNIQUE on %s(%s)" % (tname, ",".join(sorted(cols)))))
    return out


def inject_wrong_side(schema):
    out = []
    for rel in schema["declared"]:
        if rel["cardinality"] != "1:N":
            continue
        one, other = rel["between"]
        ls = links(schema, rel)
        if one == other or len(ls) != 1 or ls[0][2] != "down":
            continue
        child, fk = ls[0][0], ls[0][1]
        if len(fk["columns"]) != 1 or len(pk(child)) != 1:
            continue
        col = fk["columns"][0]
        if col in pk(child) or is_unique(child, [col]):
            continue
        s = clone(schema)
        tbl = tables_by_name(s)
        c, p = tbl[other], tbl[one]
        pkcol = pk(child)[0]
        newname = "%s_%s" % (other, pkcol)
        if newname in column_names(p):
            continue
        ctype = next(x["type"] for x in child["columns"] if x["name"] == pkcol)
        c["columns"] = [x for x in c["columns"] if x["name"] != col]
        c["foreign_keys"] = [f for f in c["foreign_keys"] if f["columns"] != [col]]
        p["columns"].append({"name": newname, "type": ctype, "nullable": True, "unique": False})
        p["foreign_keys"].append({"columns": [newname], "ref_table": other, "ref_columns": [pkcol]})
        out.append((s, [{"type": CARDINALITY, "location": rel["name"]}],
                    "move FK of %s from %s to %s" % (rel["name"], other, one)))
    return out


def inject_bad_fk_target(schema):
    out = []
    tbl = tables_by_name(schema)
    for t in schema["tables"]:
        for i, fk in enumerate(t["foreign_keys"]):
            if len(fk["columns"]) != 1 or fk["ref_table"] not in tbl:
                continue
            ref = tbl[fk["ref_table"]]
            cands = [c["name"] for c in ref["columns"] if not is_unique(ref, [c["name"]])]
            if not cands:
                continue
            s = clone(schema)
            s_fk = tables_by_name(s)[t["name"]]["foreign_keys"][i]
            s_fk["ref_columns"] = [cands[0]]
            out.append((s, [{"type": FK_TARGET, "location": "%s(%s)" % (t["name"], fk["columns"][0])}],
                        "point %s.%s at non-key %s.%s" % (t["name"], fk["columns"][0], ref["name"], cands[0])))
    return out


def benign_junction_surrogate(schema):
    out = []
    for t in schema["tables"]:
        fks = t["foreign_keys"]
        cols = set()
        for fk in fks:
            cols |= set(fk["columns"])
        if len(fks) != 2 or not t["primary_key"] or cols != set(t["primary_key"]):
            continue
        idname = "%s_id" % t["name"]
        if idname in column_names(t):
            continue
        s = clone(schema)
        st = tables_by_name(s)[t["name"]]
        st["columns"].insert(0, {"name": idname, "type": "INT", "nullable": False, "unique": False})
        st["primary_key"] = [idname]
        fk_pair = sorted(cols)
        unique_lists = st.setdefault("unique", [])
        if fk_pair not in unique_lists:
            unique_lists.append(fk_pair)
        out.append((s, [], "give junction %s a surrogate primary key" % t["name"]))
    return out


def inject_junction_duplicate_pairs(schema):
    out = []
    for rel in schema["declared"]:
        if rel["cardinality"] != "M:N":
            continue
        a, b = rel["between"]
        cands = find_junctions(schema, a, b)
        if len(cands) != 1:
            continue
        junction = cands[0]
        if len(junction["foreign_keys"] ) != 2:
            continue
        if any(fk["ref_table"] == junction["name"]
               for t in schema["tables"] if t["name"] != junction["name"]
               for fk in t["foreign_keys"]):
            continue
        fk_cols = set()
        for fk in junction["foreign_keys"]:
            fk_cols |= set(fk["columns"])
        if set(pk(junction)) != fk_cols:
            continue
        s = clone(schema)
        st = tables_by_name(s)[junction["name"]]
        idname = "%s_id" % junction["name"]
        if idname in column_names(st):
            continue
        st["columns"].insert(0, {"name": idname, "type": "INT", "nullable": False, "unique": False})
        for c in st["columns"]:
            if c["name"] in fk_cols:
                c["unique"] = False
        st["primary_key"] = [idname]
        st["unique"] = [u for u in st.get("unique", []) if not set(u).issubset(fk_cols)]
        out.append((s, [{"type": MISSING_JUNCTION, "location": rel["name"]}],
                    "give junction %s a surrogate key and no UNIQUE on the FK pair" % junction["name"]))
    return out


def benign_fk_alternate_key(schema):
    out = []
    tbl = tables_by_name(schema)
    for t in schema["tables"]:
        for i, fk in enumerate(t["foreign_keys"]):
            if len(fk["columns"]) != 1 or fk["ref_table"] not in tbl:
                continue
            ref = tbl[fk["ref_table"]]
            if len(fk["ref_columns"]) != 1:
                continue
            referenced_name = fk["ref_columns"][0]
            referenced = next((c for c in ref["columns"] if c["name"] == referenced_name), None)
            if referenced is None:
                continue

            alternatives = set()
            for column in ref["columns"]:
                if (column["name"] != referenced_name
                        and column["name"] not in pk(ref)
                        and column.get("unique", False)
                        and column.get("type") == referenced.get("type")):
                    alternatives.add(column["name"])
            for unique_columns in ref.get("unique", []):
                if len(unique_columns) != 1:
                    continue
                alternative = unique_columns[0]
                column = next((c for c in ref["columns"] if c["name"] == alternative), None)
                if (alternative != referenced_name
                        and alternative not in pk(ref)
                        and column is not None
                        and column.get("type") == referenced.get("type")):
                    alternatives.add(alternative)

            for alternative in sorted(alternatives):
                s = clone(schema)
                s_fk = tables_by_name(s)[t["name"]]["foreign_keys"][i]
                s_fk["ref_columns"] = [alternative]
                out.append((s, [], "point %s.%s at alternate key %s.%s" %
                            (t["name"], fk["columns"][0], ref["name"], alternative)))
    return out


def benign_needless_unique(schema):
    out = []
    for rel in schema["declared"]:
        if rel["cardinality"] != "1:N":
            continue
        ls = links(schema, rel)
        if len(ls) != 1 or ls[0][2] != "down" or len(ls[0][1]["columns"]) != 1:
            continue
        child, col = ls[0][0], ls[0][1]["columns"][0]
        if is_unique(child, [col]):
            continue
        s = clone(schema)
        for c in tables_by_name(s)[child["name"]]["columns"]:
            if c["name"] == col:
                c["unique"] = True
        out.append((s, [], "add needless UNIQUE on %s.%s" % (child["name"], col)))
    return out


# name -> (function, category)
INJECTORS = {
    "drop_junction": (inject_missing_junction, "error"),
    "drop_unique": (inject_missing_unique, "error"),
    "wrong_side_fk": (inject_wrong_side, "error"),
    "bad_fk_target": (inject_bad_fk_target, "error"),
    "junction_duplicate_pairs": (inject_junction_duplicate_pairs, "error"),
    "junction_surrogate_key": (benign_junction_surrogate, "benign"),
    "fk_alternate_key": (benign_fk_alternate_key, "benign"),
    "needless_unique": (benign_needless_unique, "benign"),
}


def generate_cases(schema, base=None):
    """Clean copy plus every single-error / benign variant of one clean schema."""
    base = base or schema.get("name", "schema")
    cases = [{"id": "%s:clean" % base, "base": base, "category": "clean", "injection": "none",
              "description": "unchanged", "expected": [], "schema": clone(schema)}]
    for kind, (fn, category) in INJECTORS.items():
        for n, (s, expected, desc) in enumerate(fn(schema), 1):
            cases.append({"id": "%s:%s:%d" % (base, kind, n), "base": base, "category": category,
                          "injection": kind, "description": desc, "expected": expected, "schema": s})
    return cases