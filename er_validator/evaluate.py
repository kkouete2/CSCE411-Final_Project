"""Compare validator results with injected cases and compute evaluation metrics."""

import csv
import json
import os

from .validator import MODES, validate


def load_cases(path):
    """Load JSON Lines cases from *path*."""
    cases = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                cases.append(json.loads(line))
    return cases


def save_cases(cases, path):
    """Save cases as one JSON object per line."""
    with open(path, "w", encoding="utf-8") as handle:
        for case in cases:
            handle.write(json.dumps(case, sort_keys=True) + "\n")


def run(cases):
    """Validate every case in every configured mode."""
    rows = []
    for case in cases:
        expected = case.get("expected", [])
        for mode in MODES:
            result = validate(case["schema"], mode)
            rows.append({
                "id": case["id"],
                "category": case.get("category", ""),
                "injection": case.get("injection", ""),
                "mode": mode,
                "expected": expected,
                "errors": result["errors"],
            })
    return rows


def _pairs(items):
    return {(item.get("type"), item.get("location")) for item in items}


def _metric_row(rows):
    cases = len(rows)
    exact = 0
    binary_correct = 0
    for row in rows:
        expected_pairs = _pairs(row.get("expected", []))
        actual_pairs = _pairs(row.get("errors", []))
        if expected_pairs == actual_pairs:
            exact += 1
        if bool(expected_pairs) == bool(actual_pairs):
            binary_correct += 1

    error_rows = [row for row in rows if row.get("category") == "error"]
    recalled = sum(
        bool(_pairs(row.get("expected", [])) & _pairs(row.get("errors", [])))
        for row in error_rows
    )

    clean_rows = [row for row in rows if row.get("category") == "clean"]
    benign_rows = [row for row in rows if row.get("category") == "benign"]

    return {
        "cases": cases,
        "accuracy": binary_correct / cases if cases else 0.0,
        "exact_match": exact / cases if cases else 0.0,
        "recall_error": recalled / len(error_rows) if error_rows else 0.0,
        "false_alarm_clean": (
            sum(bool(row.get("errors")) for row in clean_rows) / len(clean_rows)
            if clean_rows else 0.0
        ),
        "false_alarm_benign": (
            sum(bool(row.get("errors")) for row in benign_rows) / len(benign_rows)
            if benign_rows else 0.0
        ),
    }


def metrics(rows):
    """Return overall and per-injection metrics for each validation mode."""
    overall = []
    for mode in MODES:
        mode_rows = [row for row in rows if row["mode"] == mode]
        summary = {"mode": mode}
        summary.update(_metric_row(mode_rows))
        overall.append(summary)

    by_injection = []
    injections = []
    for row in rows:
        injection = row.get("injection", "")
        if injection not in injections:
            injections.append(injection)
    for injection in injections:
        for mode in MODES:
            grouped = [row for row in rows
                       if row.get("injection", "") == injection and row["mode"] == mode]
            summary = {"injection": injection, "mode": mode}
            summary.update(_metric_row(grouped))
            by_injection.append(summary)

    return {"overall": overall, "by_injection": by_injection}


def _write_csv(path, rows):
    if not rows:
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write("")
        return
    fieldnames = list(rows[0].keys())
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_outputs(rows, res, out_dir):
    """Write evaluated rows and metric tables below *out_dir*."""
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(out_dir, "rows.jsonl"), "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")

    _write_csv(os.path.join(out_dir, "rows.csv"), rows)
    _write_csv(os.path.join(out_dir, "overall.csv"), res["overall"])
    _write_csv(os.path.join(out_dir, "by_injection.csv"), res["by_injection"])

    with open(os.path.join(out_dir, "metrics.json"), "w", encoding="utf-8") as handle:
        json.dump(res, handle, indent=2)
        handle.write("\n")

    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as handle:
        handle.write(_md_table(res["overall"], [
            "mode", "cases", "accuracy", "exact_match", "recall_error",
            "false_alarm_clean", "false_alarm_benign",
        ]))
        handle.write("\n\n")
        handle.write(_md_table(res["by_injection"], [
            "injection", "mode", "cases", "accuracy", "exact_match", "recall_error",
            "false_alarm_clean", "false_alarm_benign",
        ]))
        handle.write("\n")


def _md_table(rows, cols):
    """Render a Markdown table from dictionaries and an ordered column list."""
    def text(value):
        if value is None:
            return ""
        return str(value).replace("|", "\\|").replace("\n", "<br>")

    header = "| " + " | ".join(text(col) for col in cols) + " |"
    separator = "| " + " | ".join("---" for _ in cols) + " |"
    body = ["| " + " | ".join(text(row.get(col, "")) for col in cols) + " |"
            for row in rows]
    return "\n".join([header, separator] + body)
