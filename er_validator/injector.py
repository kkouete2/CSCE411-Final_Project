"""Error injector: plants ONE error per copy by editing the implementation only.

The declared layer is never touched, so the diagram and the keys now disagree.
Each injector returns a list of (mutated_schema, expected_errors, description).
Benign variants are acceptable designs: expected_errors is empty. Strict mode may
raise a false alarm on them, which is the strict-vs-lenient trade-off we measure.
"""
from .checks import MISSING_JUNCTION, CARDINALITY, FK_TARGET, find_junctions, links
from .model import clone, tables_by_name, pk, is_unique, column_names