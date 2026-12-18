"""Validated still-image illumination and the renderer's completion record."""

from __future__ import annotations


def normalize_illumination(value: dict | None) -> dict | None:
    """Use a detached recipe with an exact, bounded number of tracing iterations."""
    if value is None:
        return None
    if not isinstance(value, dict) or value.keys() - {"mode", "iterations", "denoise"} or value.get("mode") != "ssgi":
        raise ValueError("Use illumination={'mode': 'ssgi', 'iterations': 64, 'denoise': True} or omit illumination.")
    iterations = value.get("iterations")
    if type(iterations) is not int or not 4 <= iterations <= 256 or iterations & (iterations - 1):
        raise ValueError("SSGI iterations must be a power of two from 4 to 256.")
    denoise = value.get("denoise", True)
    if type(denoise) is not bool:
        raise ValueError("SSGI denoise must be True or False.")
    return {"mode": "ssgi", "iterations": iterations, "denoise": denoise}


def illumination_record(requested, actual):
    """Fail before publication if an older or unsupported renderer returned an ordinary PNG."""
    if requested is None:
        if actual is not None:
            raise ValueError("Unexpected illumination on an ordinary PNG.")
        return None
    requested = normalize_illumination(requested)
    level = actual.get("sample_level") if isinstance(actual, dict) else None
    if (
        type(level) is not int
        or not 0 <= level <= 5
        or type(actual.get("iterations")) is not int
        or type(actual.get("denoise")) is not bool
        or actual != {**requested, "sample_level": level, "schedule": "ssgi-ramp-v1"}
    ):
        raise ValueError("The renderer did not confirm the requested SSGI illumination. Check the frontend version.")
    return {"requested": requested, "actual": actual}
