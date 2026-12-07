# Beyond PK/FK: Automated Validation of ER Design

CSCE 411 Final Project

Team: Kenneth and Bradley

This project validates whether a relational implementation actually enforces the relationships declared for an entity-relationship design. It checks structural mismatches beyond basic SQL syntax, including missing M:N junction tables, incorrect cardinalities, and foreign keys that do not target valid keys.


## What It Detects

| Error type | Meaning | Example |
|---|---|---|
| `MISSING_JUNCTION` | A declared M:N relationship has no valid junction table | `Person` and `Course` are declared M:N, but no junction table links both |
| `CARDINALITY` | Foreign keys or UNIQUE constraints enforce a different cardinality | A declared 1:1 relationship has a non-UNIQUE foreign key |
| `FK_TARGET` | A foreign key references a non-key column | An FK targets a regular column instead of a PK or UNIQUE column |

## Schema Model

Each schema has two layers:

- **Declared layer:** intended relationships, including `1:1`, `1:N`, and `M:N`
- **Implementation layer:** tables, columns, primary keys, UNIQUE constraints, and foreign keys

The validator checks that the implementation actually enforces the declared relationships. Nothing is hard-coded to a dataset: all decisions come from schema structure.

## Strict and Lenient Modes

| Check | Strict | Lenient |
|---|---|---|
| M:N junction | Exactly two FKs form the junction table's primary key | The union of the FK columns is guaranteed UNIQUE |
| 1:N cardinality | A UNIQUE foreign key is reported as enforcing 1:1 | A UNIQUE foreign key is accepted |
| 1:1 cardinality | The foreign key must be UNIQUE | The foreign key must be UNIQUE |
| FK target | Referenced columns must be the primary key | Referenced columns may be the primary key or a UNIQUE set |

Trade-off: strict follows conventional design but raises false alarms on valid unconventional designs. Lenient accepts more implementation choices while reducing false alarms.

## Project Layout

`er_validator/`
- `model.py`: schema format and key helpers
- `checks.py`: junction, cardinality, and FK-target checks
- `validator.py`: validation dispatch and mode handling
- `sql_converter.py`: SQL-to-JSON conversion and relationship derivation
- `injector.py`: schema-driven error and benign case generation
- `evaluate.py`: JSONL I/O, metrics, and report output
- `cl.py`: command-line interface

`data/` contains the SQL and JSON datasets. `results/` contains generated evaluation output.

## Requirements

- Python 3.8 or newer
- No third-party Python packages

Run commands from the repository root.

## How to Run

Run all commands from the repository root (the folder that contains er_validator/).

### Validate a Schema

Validate both modes or select one mode:

```bash
python3 -B -m er_validator.cl validate data/library.sql --mode both
python3 -B -m er_validator.cl validate data/library.sql --mode lenient
python3 -B -m er_validator.cl validate data/library.sql --mode strict --json
```

Exit code is `0` when valid and `1` when errors are found.

### Convert SQL to JSON

```bash
python3 -B -m er_validator.cl convert data/library.sql -o library.json
python3 -B -m er_validator.cl convert data/library.sql --no-derive -o library.json
```

### Generate Test Cases

```bash
python3 -B -m er_validator.cl make-tests \
  data/library.sql \
  data/university.sql \
  data/surrogate_junction.json \
  data/self_referencing.sql \
  -o cases.jsonl
```

### Evaluate Both Modes

```bash
python3 -B -m er_validator.cl evaluate cases.jsonl --out-dir results
```

Evaluation creates CSV, JSON, JSONL, and Markdown output under `results/`.

## Test Generation

The injector takes a clean schema and edits only the implementation. Each case is labeled `clean`, `error`, or `benign`.

| Injector | Category | Mutation |
|---|---|---|
| `drop_junction` | Error | Removes an M:N junction table |
| `drop_unique` | Error | Removes UNIQUE from a declared 1:1 foreign key |
| `wrong_side_fk` | Error | Moves a 1:N foreign key to the wrong table |
| `bad_fk_target` | Error | Repoints an FK at a non-key column |
| `junction_duplicate_pairs` | Error | Adds a surrogate junction key without UNIQUE on the FK pair |
| `junction_surrogate_key` | Benign | Adds a surrogate junction key while preserving UNIQUE on the FK pair |
| `fk_alternate_key` | Benign | Repoints an FK at a same-type, UNIQUE, non-PK column |
| `needless_unique` | Benign | Adds UNIQUE to a 1:N foreign key |

Every injector returns a mutated schema, an expected error list, and a description.

## Metrics

- `accuracy`: whether the actual verdict matches the expected verdict
- `exact_match`: whether the set of `(type, location)` error pairs exactly equals the expected set
- `recall_error`: whether each injected error case detects at least one expected error pair
- `false_alarm_clean`: proportion of clean cases incorrectly flagged
- `false_alarm_benign`: proportion of benign cases incorrectly flagged

## Evaluation Results

The four-dataset run produced 39 cases:

| mode | cases | accuracy | exact_match | recall_error | false_alarm_clean | false_alarm_benign |
|---|---:|---:|---:|---:|---:|---:|
| strict | 39 | 0.7436 | 0.6923 | 1.0 | 0.25 | 1.0 |
| lenient | 39 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |

Strict mode is more likely to flag valid surrogate junctions and alternate UNIQUE targets. Lenient mode accepts these implementations and also identifies the planted errors in this dataset set.

Full tables are available in `results/report.md`, `results/overall.csv`, and `results/by_injection.csv`.

## `needless_unique` Sensitivity

A 1:N foreign key that is changed to UNIQUE is a valid design difference: it now enforces 1:1. Labeled as benign, it is a strict-mode false alarm and a lenient-mode pass. Labeled as error, strict catches the more restrictive implementation and lenient misses it.

Strict is therefore more sensitive to conventional junction and cardinality patterns, while lenient is better at recognizing valid surrogate keys, alternate keys, and existing UNIQUE structures.

## Datasets

- `data/library.sql`: library entities, M:N, 1:N, 1:1, and an integer alternate UNIQUE key.
- `data/university.sql`: university entities, M:N, 1:N, and 1:1 relationships.
- `data/surrogate_junction.json`: M:N junction with a surrogate primary key and UNIQUE FK pair.
- `data/self_referencing.sql`: self-referencing M:N relationship through `Colleague`.

## Limitations

- One mutation is injected per case; combinations of multiple errors are not generated.
- The declared layer is derived from the original keys and may not represent intent for an already-modified implementation.
- The dataset set is small and does not cover every valid SQL dialect or constraint syntax.
- Self-referencing and alternate-key behavior depends on the available schema structure.

## Team

- Kenneth
- Bradley