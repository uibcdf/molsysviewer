"""Format portable Python literals for the public operations shown in Studio."""

import json
from keyword import iskeyword


def python_data(value):
    """Return plain literal data without calling repr on application objects."""
    return json.loads(json.dumps(value, allow_nan=False))


def python_call(target, args=(), kwargs=None):
    arguments = [repr(value) for value in python_data(args)]
    remaining = {}
    for name, value in python_data(kwargs or {}).items():
        if name.isascii() and name.isidentifier() and not iskeyword(name):
            arguments.append(f"{name}={value!r}")
        else:
            remaining[name] = value
    if remaining:
        arguments.append(f"**{remaining!r}")
    return f"{target}({', '.join(arguments)})"
