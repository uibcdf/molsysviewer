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
await owner.move_view_async(B, destination)
assert owner.views == (A,) and owner.active_view is A
assert destination.views == (reference, B) and destination.active_view is B
assert B.viewer is destination and B.player.index == 2
print('TRANSFER_DRAW_CONFIRMED')
""",
        "B.show()",
        """
change = asyncio.create_task(destination.activate_view_async(reference))
print('REQUESTED')
""",
        """
assert not change.done() and destination.active_view is B
change.cancel()
try:
    await change
except asyncio.CancelledError:
    pass
assert destination.active_view is B and destination._presentation._pending is None
print('CANCELLED')
""",
        f"""
await destination.activate_view_async(B)
assert destination.active_view is B and B.player.index == 2
path = Path({str(output / "selected.png")!r})
await B.export.image_async(str(path), width_px=480, height_px=360, timeout=20)
from PIL import Image
with Image.open(path) as image:
    assert image.size == (480, 360)
    assert any(low != high for low, high in image.convert('RGB').getextrema())
print('CAPTURE_CONFIRMED')
""",
        """
from molsysviewer.viewer.frontend_requests import FrontendRequestError
reference.player.go_to_structure(5)
reference.camera.set_snapshot({'position': [0, 0, 45], 'target': [0, 0, 0], 'up': [0, 1, 0]})
try:
    await destination.activate_view_async(reference, timeout=10.0)
except FrontendRequestError as error:
    assert "renderer_refused" in str(error), str(error)
    assert destination._presentation._pending is None
    assert destination.active_view is B and B.player.index == 2
else:
    raise AssertionError('A lost canvas committed its switch')
print('RESTORE_REJECTED')
""",
        """
await destination.activate_view_async(reference)
assert destination.active_view is reference and reference.player.index == 5
assert B.player.index == 2
print('RESTORE_CONFIRMED')
""",
        """
await destination.activate_view_async(B)
B.player.go_to_structure(0)
B.player.play(fps=4, mode='loop')
print('PLAYING')
""",
        """
await destination.activate_view_async(reference)
assert B.player.is_playing
print('PINNED_PLAYBACK')
""",
        """
B.player.pause()
print('STOPPED')
""",
        """
owner.close()
destination.close()
for member in (A, B, reference):
    member.close()
assert owner.closed and destination.closed and all(v.closed for v in (A, B, reference))
print('OUTPUTS_RELEASED')
""",
    ]
