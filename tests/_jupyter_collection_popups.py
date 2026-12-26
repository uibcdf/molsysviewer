"""Notebook receiving for independent canvas and Studio targets."""


def notebook_cells(output, expected, *, mixed=False):
    systems = (
        """A = msv.demo['181L']
import molsysmt as msm
indices = msm.select(A.molsys, selection="group_name == 'BNZ'")
assert list(indices) == list(range(1299, 1305))
B = A.extract(selection=indices)"""
        if mixed
        else "A, B = msv.demo['dialanine'], msv.demo['pentalanine']"
    )
    frame = 0 if mixed else 2
    cells = [
        f"""
import asyncio
import hashlib
import importlib.util
from pathlib import Path
import molsysviewer as msv
for name, (origin, digest) in {expected!r}.items():
    path = Path(importlib.util.find_spec(name).origin).resolve()
    assert path == Path(origin).resolve() and hashlib.sha256(path.read_bytes()).hexdigest() == digest
msv.addons.register(msv.AddonSpec('dummy',
    workspaces=(msv.AddonWorkspaceSpec('dummy', 'Study tool', entry_panel='main'),),
    panels=(msv.AddonPanelSpec('main', 'Study panel'),)))
{systems}
B.addons.disable('dummy')
assert A.addons.is_enabled('dummy') and not B.addons.is_enabled('dummy')
A.title, B.title = 'A', 'B'
B.player.go_to_structure({frame})
owner = msv.Viewer(A, B, title='Study')
owner.show()
""",
        """
A.set_workspace('dummy')
A.set_workspace_panel('main', workspace='dummy')
print('TOOL')
""",
        f"""
assert owner.active_view is B
assert A.player.index == 0 and B.player.index == {frame}
assert A.viewer is owner and B.viewer is owner
try:
    owner.move_view(A, msv.Viewer())
except RuntimeError as error:
    assert 'pinned' in str(error)
else:
    raise AssertionError('A pinned window cannot move between notebook outputs')
A.title = 'Renamed'
print('PINNED')
""",
        """
assert owner.active_view is B
assert owner.views == (A, B)
assert not B.addons.is_enabled('dummy')
B.addons.enable('dummy')
print('FOLLOWED')
""",
        f"""
assert owner.active_view is A and owner.views == (A, B)
assert B.player.index == {frame}
import json, zipfile
path = Path({str(output / "study.msvp")!r})
await owner.save_project_async(path)
with zipfile.ZipFile(path) as archive:
    members = json.loads(archive.read('viewer.json'))['views']
    assert [item['snapshot'] for item in members] == ['renderer', 'renderer']
with msv.load_project(path) as reopened:
    assert reopened.active_view.title == 'Renamed'
    assert [item.player.index for item in reopened.views] == [0, {frame}]
    assert all(item.export_state()['view']['camera'] for item in reopened.views)
    assert not any(item._endpoint_transfers.popup_count for item in reopened.views)
    for item in reopened.views:
        item.close()
print('RETURNED')
""",
    ]
    if not mixed:
        cells.extend(
            [
                """
assert owner.active_view is B
assert owner.remove_view(A) is A
assert owner.views == (B,) and A.viewer is None and not A.closed
print('DETACHED')
""",
                """
assert not A._endpoint_transfers.popup_count
assert all(not client.pinned for client in owner._presentation._clients.values())
assert owner.active_view is B
owner.add_view(A)
await owner.activate_view_async(A)
assert A.viewer is owner and owner.active_view is A
print('REATTACHED')
""",
            ]
        )
    return cells
