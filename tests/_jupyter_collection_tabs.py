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
    assert owner._presentation._cell_events is None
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
left.save_project('earlier.msvp')
B.movie.add_keyframe(0, structure_index=5)
B.movie.add_keyframe(100, structure_index=6)
print('INDEPENDENT_COPY')
B.show()
""",
        """
assert left.views == (A, left.active_view) and left.active_view.molsys is None
assert B.viewer is copy.viewer is None and not B.closed and not copy.closed
assert B.player.index == 5 and B.title == 'Peptide'
with msv.load_project('reviewed.msvp') as saved:
    assert [member.title for member in saved.views] == ['Peptide', 'Trial', 'Peptide copy']
    assert saved.active_view is saved.views[2]
    assert saved.views[0].movie.to_dict() == B.movie.to_dict()
    members = saved.views
for member in members:
    member.close()
assert right.views == originals[1] and right.active_view is D
empty = left.active_view
print('TAB_ACTIONS')
""",
        """
assert len(left.views) == 1 and left.active_view is not empty
assert left.active_view.molsys is None and empty.viewer is None and not empty.closed
assert A.viewer is None and not A.closed and A.molsys.get_n_atoms() == 22
welcome_view = left.active_view
print('FRESH_WELCOME')
""",
        """
assert left.closed and right.active_view is D and not right.closed
assert not A.closed and not B.closed and not copy.closed
print('PROJECT_CLOSED')
""",
        """
from contextlib import ExitStack
import warnings, zipfile
from molsysviewer.viewer.frontend_requests import FrontendRequestError

class ProjectLabels:
    version = 1
    label = "initial"
    def dump(self, view):
        if view.title == "Labels":
            return {"label": self.label}
    def restore(self, view, data):
        view.addons.review_labels.label = data["label"]

codec = ProjectLabels()
addon = msv.AddonSpec("review_labels", project_codec=codec)
msv.addons.register(addon)
labels = msv.View()
labels.title = "Labels"
labels.shapes.add_sphere(tag="marker")
right.add_view(labels)
right.add_view(msv.View())
live = Path("observations.msvp")
assert right.active_view is D and len(right.views) == 4
await right.save_project_async(live)
previous = live.read_bytes()
async def disrupt(operation):
    task = asyncio.create_task(right.save_project_async(live))
    await asyncio.sleep(0)
    assert not task.done() and D._frontend_requests._pending
    if operation == "movie":
        C.movie.add_keyframe(0, structure_index=1)
    elif operation == "frame":
        C.player.go_to_structure(3)
    elif operation == "provider":
        codec.label = "Updated label"
    else:
        task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        assert operation == "cancel"
    except FrontendRequestError as error:
        assert operation != "cancel" and "scene_changed" in str(error), error
    else:
        raise AssertionError(operation)
    assert not D._frontend_requests._pending and live.read_bytes() == previous and right.project_dirty

for operation in ("movie", "frame", "provider", "cancel"):
    await disrupt(operation)
await right.save_project_async(live)
assert not right.project_dirty
previous = live.read_bytes()
print("INTERRUPTIONS")
""",
        """
def payload(path):
    with zipfile.ZipFile(path) as archive:
        record, = [name for name in archive.namelist() if name.endswith('/review_labels.json')]
        return archive.read(record)

def open_study(stack, path):
    project = stack.enter_context(msv.load_project(path))
    for item in project.views:
        stack.callback(item.close)
    first, second, marker, welcome = project.views
    assert project.active_view is second and first.player.index == 3
    assert first.movie.to_dict() == C.movie.to_dict()
    assert marker.shapes.tags() == ["marker"] and welcome.molsys is None
    return project

assert b"Updated label" in payload(live)
msv.addons.unregister("review_labels")
resaved = Path("preserved.msvp")
with ExitStack() as stack, warnings.catch_warnings(record=True):
    missing = open_study(stack, live)
    assert any("review_labels" in warning for warning in missing.project_warnings)
    missing.save_project(resaved)
assert payload(live) == payload(resaved)
msv.addons.register(addon)
with ExitStack() as stack:
    restored = open_study(stack, resaved)
    assert restored.views[2].addons.review_labels.label == "Updated label"
    assert not restored.project_warnings
assert right._presentation._cell_events is not None and not right.project_dirty
codec.label = "Edited only in Python"
print("PROVIDER_RECOVERED")
""",
        """
codec.label = "Updated label"
assert not right.project_dirty
pending_save = asyncio.create_task(right.save_project_async(live))
await asyncio.sleep(0)
assert D._frontend_requests._pending and not pending_save.done()
print("CAPTURE_PENDING")
""",
        """
try:
    await asyncio.wait_for(pending_save, 8)
except FrontendRequestError as error:
    assert "endpoint_closed" in str(error), error
else:
    raise AssertionError("An unmounted renderer allowed publication")
assert live.read_bytes() == previous and not D._frontend_requests._pending
assert right.active_view is D and not D.closed
members = right.views
right.close()
for member in (*members, A, B, copy, empty, welcome_view):
    member.close()
msv.addons.unregister("review_labels")
print("RENDERER_LOST")
""",
    ]
