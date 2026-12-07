"""Command-line interface: convert, validate, make-tests, evaluate."""
import argparse
import json
import os
import sys

from . import model
from .evaluate import load_cases, save_cases, run, metrics, write_outputs, _md_table
from .injector import generate_cases
from .sql_converter import sql_to_schema
from .validator import validate, MODES


def load_any(path):
    """Load a .json schema, or convert a .sql file on the fly."""
    if path.lower().endswith(".sql"):
        with open(path, encoding="utf-8") as f:
            return sql_to_schema(f.read(), name=os.path.splitext(os.path.basename(path))[0])
    return model.load(path)


def cmd_convert(a):
    with open(a.sql, encoding="utf-8") as f:
        schema = sql_to_schema(f.read(), name=os.path.splitext(os.path.basename(a.sql))[0], derive=not a.no_derive)
    out = a.output or os.path.splitext(a.sql)[0] + ".json"
    model.save(schema, out)
    print("wrote %s (%d tables, %d declared relationships)" % (out, len(schema["tables"]), len(schema["declared"])))
    return 0


def cmd_validate(a):
    schema = load_any(a.schema)
    modes = MODES if a.mode == "both" else (a.mode,)
    results = [validate(schema, m) for m in modes]
    if a.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            print("[%s] %s (%d error%s)" % (r["mode"], r["verdict"], len(r["errors"]),
                                            "" if len(r["errors"]) == 1 else "s"))
            for e in r["errors"]:
                print("  - %s at %s: %s" % (e["type"], e["location"], e["message"]))
    return 0 if all(r["valid"] for r in results) else 1


def cmd_make_tests(a):
    cases = []
    for path in a.schemas:
        schema = load_any(path)
        base = os.path.splitext(os.path.basename(path))[0]
        cases.extend(generate_cases(schema, base))
    save_cases(cases, a.output)
    counts = {}
    for c in cases:
        counts[c["category"]] = counts.get(c["category"], 0) + 1
    print("wrote %d cases to %s %s" % (len(cases), a.output, counts))
    return 0


def cmd_evaluate(a):
    rows = run(load_cases(a.cases))
    res = metrics(rows)
    write_outputs(rows, res, a.out_dir)
    print(_md_table(res["overall"], ["mode", "cases", "accuracy", "exact_match",
                                     "false_alarm_clean", "false_alarm_benign"]))
    print("\nfull tables written to %s/" % a.out_dir)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="er_validator", description="ER diagram validator")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("convert", help="SQL CREATE TABLE file -> JSON model")
    c.add_argument("sql")
    c.add_argument("-o", "--output")
    c.add_argument("--no-derive", action="store_true", help="leave the declared layer empty")
    c.set_defaults(fn=cmd_convert)
    v = sub.add_parser("validate", help="validate a schema (.json or .sql)")
    v.add_argument("schema")
    v.add_argument("--mode", choices=["strict", "lenient", "both"], default="both")
    v.add_argument("--json", action="store_true")
    v.set_defaults(fn=cmd_validate)
    g = sub.add_parser("make-tests", help="inject errors into clean schemas -> labeled cases (.jsonl)")
    g.add_argument("schemas", nargs="+")
    g.add_argument("-o", "--output", default="cases.jsonl")
    g.set_defaults(fn=cmd_make_tests)
    e = sub.add_parser("evaluate", help="run both modes on labeled cases and compute metrics")
    e.add_argument("cases")
    e.add_argument("--out-dir", default="results")
    e.set_defaults(fn=cmd_evaluate)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())