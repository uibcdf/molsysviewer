"""Two independent collections with deliberately indistinguishable titles."""


def notebook_cells(output, expected):
    return [
        f"""
import asyncio
import hashlib
import importlib.util
from pathlib import Path
import molsysviewer as msv

for name, (origin, digest) in {expected!r}.items():
    observed = Path(importlib.util.find_spec(name).origin).resolve()
    assert observed == Path(origin).resolve()
    assert hashlib.sha256(observed.read_bytes()).hexdigest() == digest

A, D = msv.demo['dialanine'], msv.demo['dialanine']
B, C = msv.demo['pentalanine'], msv.demo['pentalanine']
for view in (A, B, C, D):
    view.title = 'Trial'
C.player.go_to_structure(1)
left = msv.Viewer(A, B, title='Study')
right = msv.Viewer(C, D, title='Study')
originals = (left.views, right.views)
assert left.views == (A, B) and right.views == (C, D)
assert len({{view.id for view in (A, B, C, D)}}) == 4
left.show()
""",
        "right.show()",
        """
assert left.show() is None and A.viewer.show() is None and right.show() is None
assert left.active_view is A and right.active_view is C
B.player.go_to_structure(5)
B.camera.set_snapshot({'position': [0, 0, 45], 'target': [0, 0, 0], 'up': [0, 1, 0]})
print('HIDDEN_EDIT')
""",
        """
assert left.active_view is B and right.active_view is C
assert B.player.index == 5 and C.player.index == 1
assert left.show() is None and right.show() is None
left.show(force=True)
""",
        """
assert left.active_view is B and right.active_view is D
assert B.camera.get_snapshot()['position'] == [0, 0, 45]
assert left.views == originals[0] and right.views == originals[1]
print('INDEPENDENT_SELECTION')
""",
        """
async with asyncio.timeout(10):
    while any(owner._presentation.requested for owner in (left, right)):
        await asyncio.sleep(0.05)
    while any(view.widget._canvas_mount_ids for view in (A, B, C, D)):
        await asyncio.sleep(0.05)
assert left.active_view is B and right.active_view is D
assert B.camera.get_snapshot()['position'] == [0, 0, 45]
for owner, members in zip((left, right), originals):
    assert all(a is b and a.viewer is owner for a, b in zip(owner.views, members, strict=True))
A.viewer.show()
""",
        "C.viewer.show()",
        """
assert left.active_view is B and right.active_view is D
assert left.show() is None and right.show() is None
assert B.player.index == 5 and C.player.index == 1
print('SAME_OBJECTS')
""",
        """
copy = left.active_view
assert left.views == (B, A, copy) and copy.title == 'Peptide copy'
assert B.player.index == copy.player.index == 5 and copy.molsys is not B.molsys
assert right.views == originals[1] and right.active_view is D
print('INDEPENDENT_COPY')
B.show()
""",
        """
assert left.views == (A, left.active_view) and left.active_view.molsys is None
assert B.viewer is copy.viewer is None and not B.closed and not copy.closed
assert B.player.index == 5 and B.title == 'Peptide'
assert right.views == originals[1] and right.active_view is D
empty = left.active_view
print('TAB_ACTIONS')
""",
        """
assert len(left.views) == 1 and left.active_view is not empty
assert left.active_view.molsys is None and empty.viewer is None and not empty.closed
assert A.viewer is None and not A.closed and A.molsys.get_n_atoms() == 22
print('FRESH_WELCOME')
""",
    ]
