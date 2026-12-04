"""The three core checks. Each takes (schema, mode) and returns a list of error dicts.

mode is "strict" or "lenient". An error is {"type", "location", "message"}.
"""
from .model import tables_by_name, pk, is_unique, is_key, fks_to, column_names

MISSING_JUNCTION = "MISSING_JUNCTION"
CARDINALITY = "CARDINALITY"
FK_TARGET = "FK_TARGET"
ERROR_TYPES = (MISSING_JUNCTION, CARDINALITY, FK_TARGET)