"""Real provider work held across two independent popup target changes."""

import json
import runpy
from pathlib import Path


def notebook_cells(output, expected):
    (output / "mixed-origins.json").write_text(json.dumps(expected), encoding="utf-8")
    cells = runpy.run_path(str(Path(__file__).with_name("_jupyter_collection_popups.py")))["notebook_cells"](
        output, expected, mixed=True
    )
    cells[1] = """
import threading
import numpy as np
import molsysviewer_opencastp._runtime as provider
import molsysviewer_molsysmt.tools
from molsysmt import pyunitwizard as puw
A.addons.enable('opencastp')
A.addons.enable('molsysmt')
runtime = A.addons.opencastp
service = A.addons.manager.presentations
original = puw.get_value(A.get_coordinates(), to_unit='nm').copy()
def translated(child):
    result = A.addons.molsysmt.structure.translate(translation='[0,0,1] nm', in_place=False)
    return msv.new_view(result, view=child)
handle = service.prepare(translated, title='Translation')
T = service.get(handle)
assert T.viewer is None
np.testing.assert_allclose(puw.get_value(T.get_coordinates(), to_unit='nm'), original + [0, 0, 1])
np.testing.assert_array_equal(puw.get_value(A.get_coordinates(), to_unit='nm'), original)
analyze = provider.analyze_molecular_system
async def start_job():
    ready, release = asyncio.Event(), threading.Event()
    loop = asyncio.get_running_loop()
    def delayed(*args, **kwargs):
        loop.call_soon_threadsafe(ready.set)
        assert release.wait(90)
        return analyze(*args, **kwargs)
    provider.analyze_molecular_system = delayed
    task = asyncio.create_task(runtime.calculate(profile='native', probe_radius=1.4))
    await asyncio.wait_for(ready.wait(), 15)
    return task, release
job, release = await start_job()
revision = runtime._revision(A)
""" + cells[1]
    cells[2] += """
assert not job.done() and service.get(handle) is T and T.viewer is None
assert B.addons.opencastp.result is None and runtime._revision(A) == revision
"""
    cells[3] += """
assert not job.done() and service.get(handle) is T and T.viewer is None
"""
    cells[4] = """
from IPython.display import display

# Give each completed operation its own output, even when the kernel
# coalesces consecutive stream messages. The browser checks their order.
def checkpoint(name):
    display({'text/plain': name}, raw=True)

assert owner.active_view is A and service.get(handle) is T
client, binding = next(iter(owner._presentation._clients.items()))
ticket = service._show_tab(handle, dict(collection_id=owner._presentation.collection_id,
    client_id=client, mount_id=binding.visible[1], generation=binding.visible[0]))
await owner._presentation.requests.wait(ticket)
assert owner.active_view is T and owner.views == (A, B, T)
checkpoint('TRANSLATION_OPENED')
T.title = 'Translated 181L'
detached = msv.Viewer()
welcome = detached.active_view
await owner.move_view_async(T, detached)
assert detached.active_view is T and owner.views == (A, B)
release.set()
checkpoint('TRANSLATION_MOVED')
result = await asyncio.wait_for(job, 45)
assert runtime.result is result and len(result.features) == 17
assert owner.active_view is B and B.addons.opencastp.result is None
checkpoint('ORIGINAL_FEATURES_READY')
await detached.rejoin_view(T)
assert owner.active_view is T and owner.views == (A, B, T)
assert service.get(handle) is T and len(service.records()) == 1
checkpoint('TRANSLATION_REJOINED')
detached.close()
welcome.close()
await owner.activate_view_async(A)
print('RETURNED')
"""
    cells.append(f"""
with msv.demo['pentalanine'] as seed:
    P = seed.extract(structure_indices=[0, 8, 3])
P.title = 'Trajectory'
owner.add_view(P)
empty = msv.View()
owner.add_view(empty)
path = Path({str(output / "mixed.msvp")!r})
owner.save_project(path)
await owner.activate_view_async(P)
P.player.go_to_structure(2)
P.camera.set_snapshot(dict(position=[0, 0, 45], target=[0, 0, 0], up=[0, 1, 0]))
print('TRAJECTORY')
""")
    cells.append(f"""
import json, zipfile
assert owner.active_view is A and P.player.index == 2
live = Path({str(output / "mixed-live.msvp")!r})
await owner.save_project_async(live)
with zipfile.ZipFile(live) as archive:
    members = json.loads(archive.read('viewer.json'))['views']
    assert [item['snapshot'] for item in members] == ['renderer', 'python', 'python', 'renderer', 'python']
assert [item['title'] for item in members] == [item.title for item in owner.views]
print('SAVED')
""")
    cells.append("""
await owner.activate_view_async(B)
runtime.clear_layers()
job, release = await start_job()
previous = runtime._epoch
coords = A.get_coordinates(selection=[0], structure_indices=0)
A.partial_coordinates_update(coords + puw.quantity(np.array([1., 0., 0.]), 'angstrom'), selection=[0])
release.set()
assert runtime._epoch > previous
stale = await asyncio.wait_for(job, 45)
assert len(stale.features) == 17 and stale is not result
assert runtime.result is result and not runtime._current(A) and owner.active_view is B
assert not runtime._overlay_tags
assert B.addons.opencastp.result is None
provider.analyze_molecular_system = analyze
print('STALE_REJECTED')
""")
    return cells
