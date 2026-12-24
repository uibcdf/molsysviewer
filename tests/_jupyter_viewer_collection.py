"""Notebook cells for the first collection display and owned-view outputs."""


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

A = msv.demo['dialanine']
B = msv.demo['pentalanine']
B.player.go_to_structure(2)
A.title, B.title = 'Dialanine', 'Pentalanine'
assert A.viewer is None
first = A.show()
owner = A.viewer
assert A.show() is None and owner.show() is None
owner.add_view(B)
first
""",
        "A.show(force=True)",
        "owner.show(force=True)",
        """
await owner.activate_view_async(B)
assert owner.active_view is B and B.player.index == 2
assert owner.views == (A, B) and A.player.index == 0
print('PENTALANINE_DRAW_CONFIRMED')
""",
        """
assert owner.active_view is A
assert A.molsys.get_n_atoms() == 22 and B.molsys.get_n_atoms() == 62
assert A.player.index == 0 and B.player.index == 2
print('DIALANINE_TAB_CONFIRMED')
""",
        """
async with asyncio.timeout(10):
    while owner._presentation.requested:
        await asyncio.sleep(0.05)
assert owner.views == (A, B) and owner.active_view is A
owner.show()
""",
        """
reference = msv.demo['pentalanine']
reference.player.go_to_structure(1)
reference.title = 'Reference'
destination = msv.Viewer(reference)
destination.show()
""",
        """
owner.move_view(B, destination)
await destination.activate_view_async(B)
assert owner.views == (A,) and owner.active_view is A
assert destination.views == (reference, B) and destination.active_view is B
assert B.viewer is destination and B.player.index == 2
print('TRANSFER_DRAW_CONFIRMED')
""",
    ]
