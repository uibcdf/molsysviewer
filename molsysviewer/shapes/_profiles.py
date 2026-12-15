"""Station order is shared by a channel's geometry, colors and pick references."""

import json
from math import isfinite


def validate_profile(options, *, rings=False):
    centers = options["centers"]
    n = len(centers)
    if n < (1 if rings else 2) or len(options["radii"]) != n:
        raise ValueError("Expected one radius per profile center.")
    if any(not isfinite(r) or r < 0 for r in options["radii"]):
        raise ValueError("Profile radii must be finite and nonnegative.")

    def check_path(points):
        if len(points) != n or any(len(p) != 3 or not all(map(isfinite, p)) for p in points):
            raise ValueError("Expected one finite 3D point per profile center in each structure.")
        if not rings and options.get("tube_style") != "surface":
            if all(point == points[0] for point in points):
                raise ValueError("A channel path needs at least two distinct centers.")
            for i, (a, b) in enumerate(zip(points, points[1:])):
                if a == b and options["radii"][i] != options["radii"][i + 1]:
                    raise ValueError("Coincident consecutive stations must have the same radius.")

    check_path(centers)
    for points in options.get("structures_coords", ()):
        if points is not None:
            check_path(points)
    if rings:
        normals = options["normals"]
        if len(normals) != n or any(len(v) != 3 or not all(map(isfinite, v)) or not any(v) for v in normals):
            raise ValueError("Each ring requires a finite, nonzero normal.")
        if any(not isfinite(x) or x <= 0 for x in options.get("thickness", ())):
            raise ValueError("Ring thickness must be positive and finite.")
    for key in ("values", "solvent_distances"):
        if key in options and (len(options[key]) != n or not all(map(isfinite, options[key]))):
            raise ValueError(f"Expected one finite {key} value per center.")
    if "entity_refs" in options:
        refs = list(options["entity_refs"])
        if len(refs) != n:
            raise ValueError(f"Expected {n} entity_refs, got {len(refs)}")
        if not all(isinstance(ref, dict) for ref in refs):
            raise TypeError("Each station reference must be a JSON object.")
        options["entity_refs"] = json.loads(json.dumps(refs, allow_nan=False))
