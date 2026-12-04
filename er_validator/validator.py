"""Validator entry point: runs the independent checks in a chosen mode."""
from .checks import check_junction, check_cardinality, check_fk_target

MODES = ("strict", "lenient")
CHECKS = {
    "junction": check_junction,
    "cardinality": check_cardinality,
    "fk_target": check_fk_target,
}


def validate(schema, mode="strict", checks=None):
    """Return {"mode", "verdict", "valid", "errors"}.

    verdict "YES" means the diagram is valid (no errors found); "NO" means errors were found.
    """
    if mode not in MODES:
        raise ValueError("mode must be one of %s" % (MODES,))
    errors = []
    for name in (checks or CHECKS):
        errors.extend(CHECKS[name](schema, mode))
    return {"mode": mode, "verdict": "NO" if errors else "YES", "valid": not errors, "errors": errors}
