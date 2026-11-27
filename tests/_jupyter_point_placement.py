"""Receive work-plane gestures with and without a molecular system."""


def notebook_cells(output, expected):
    return [
        f"""
import asyncio
import importlib.util
import json
from pathlib import Path

import molsysviewer as msv
import molsysmt as msm
import numpy as np

for name, origin in {expected!r}.items():
    assert Path(importlib.util.find_spec(name).origin).resolve() == Path(origin).resolve()

puw = msv.pyunitwizard
addon = "point-placement-receiving"
msv.addons.register(msv.AddonSpec(name=addon))
view = msv.MolSysView()
view.addons.enable(addon)
placement = view.addons.manager.point_placement
hits = []
view
""",
        """
origin = puw.quantity([0., 0., 0.], "nm")
empty_state = view.export_state()
empty = placement.arm(addon, origin, [0, 0, 1], hits.append)
""",
        """
assert len(hits) == 1
first_position = puw.get_value(hits[0]["position"], "angstrom")
np.testing.assert_allclose(first_position[2], 0., atol=1e-7)
assert abs(first_position[0]) > 0.01
assert hits[0]["placement_id"] == empty and hits[0]["canvas"] == "primary"
assert hits[0]["view"] is view and hits[0]["structure_index"] is None
assert view.export_state() == empty_state
cancelled = placement.arm(addon, origin, [0, 0, 1], hits.append)
""",
        """
assert len(hits) == 1 and view._point_placement._draft is None
with msv.demo["pentalanine"] as donor_view:
    view.load(donor_view.molsys)
view.player.go_to_structure(2)
centers = msm.get(view.molsys, coordinates=True)
xyz = np.asarray(puw.get_value(centers, "angstrom"))
plane_point = xyz[2].mean(axis=0)
coordinates = xyz.copy()
print("PLACEMENT_LOADED")
""",
        """
loaded = placement.arm(addon, puw.quantity(plane_point, "angstrom"), [0, 0, 1], hits.append, canvas="popup")
""",
        """
assert len(hits) == 2
second = hits[1]
assert second["placement_id"] == loaded and second["canvas"] == "popup"
assert second["view"] is view and second["structure_index"] == 2
np.testing.assert_allclose(puw.get_value(second["position"], "angstrom")[2], plane_point[2], atol=1e-7)
retired = placement.arm(addon, puw.quantity(plane_point, "angstrom"), [0, 0, 1], hits.append, canvas="popup")
""",
        """
assert view._point_placement._draft is None and len(hits) == 2
primary = placement.arm(addon, puw.quantity(plane_point, "angstrom"), [0, 0, 1], hits.append)
""",
        f"""
for _ in range(100):
    if view._point_placement._draft is None:
        break
    await asyncio.sleep(0.02)
assert view._point_placement._draft is None and len(hits) == 2
current = puw.get_value(msm.get(view.molsys, coordinates=True), "angstrom")
np.testing.assert_array_equal(current, coordinates)
Path({str(output / "placement-kernel.json")!r}).write_text(json.dumps({{
    "confirmed": len(hits), "structures": [item["structure_index"] for item in hits],
}}))
print("PLACEMENT_DONE")
""",
    ]
