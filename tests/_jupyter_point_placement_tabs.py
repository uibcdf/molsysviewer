"""Receive automatic cancellation across tabs with the real PharmacophoreMT add-on."""


def notebook_cells(output, expected):
    return [
        f"""
import asyncio
import hashlib
import json
import sys
from pathlib import Path

import molsysviewer as msv
import molsysmt
import molsysmt._rust
from molsysviewer_pharmacophoremt import get_addon, lifecycle

def check_origins():
    for name, (path, digest) in {expected!r}.items():
        module = Path(sys.modules[name].__file__).resolve()
        assert module == Path(path).resolve(), name
        assert hashlib.sha256(module.read_bytes()).hexdigest() == digest, name

msv.addons.register(get_addon(), lifecycle=lifecycle)
A, B = msv.View(), msv.View()
A.title, B.title = "A", "B"
owner = msv.Viewer(A, B)
for view in owner.views:
    view.addons.enable("pharmacophoremt")
source, target = A.addons.pharmacophoremt, B.addons.pharmacophoremt
commits = []
# On the empty canvas the origin is inside the visible clipping interval.
plane = dict(plane_point="[0, 0, 0] angstrom", plane_normal=[0, 0, 1])
check_origins()
print("PLACEMENT_TABS")
owner.show()
""",
        """
assert owner.active_view is A
first = source.models.place_site("point", "hb donor", on_commit=commits.append, **plane)
assert A._point_placement._draft.identifier == first
print("PLACEMENT_ARMED")
""",
        """
assert owner.active_view is B
for _ in range(100):
    if A._point_placement._draft is None:
        break
    await asyncio.sleep(0.02)
assert A._point_placement._draft is None, "Switching tabs must retire A's unconfirmed point"
second = target.models.place_site("point", "hb donor", on_commit=commits.append, **plane)
assert second != first
# Replay a delayed confirmation against both endpoints while B is armed.
for view in (A, B):
    view._handle_frontend_event(dict(
        event="point_placement_confirmed", placement_id=first, structure_index=None,
        position=[3.0, -4.0, 0.0], unit="angstrom",
    ))
assert not commits and not source._models and not target._models
assert B._point_placement._draft.identifier == second
print("PLACEMENT_SWITCHED")
""",
        """
assert owner.active_view is B
assert len(commits) == 1 and list(target._models) == commits
assert not source._models
model = target.models.get(commits[0])
assert model.n_interaction_sites == 1
xyz = msv.pyunitwizard.get_value(model.interaction_sites[0].center, to_unit="angstrom")
assert abs(xyz[2]) < 1e-6 and abs(xyz[0]) > 0.01, xyz
print("PLACEMENT_COMMITTED")
""",
        f"""
assert owner.active_view is A
assert len(commits) == 1 and list(target._models) == commits and not source._models
assert all(view._point_placement._draft is None for view in owner.views)
check_origins()
Path({str(output / "placement-kernel.json")!r}).write_text(json.dumps({{
    "revisions": [len(source._models), len(target._models)], "commits": len(commits),
}}))
owner.close()
A.close()
B.close()
print("PLACEMENT_DONE")
""",
    ]
