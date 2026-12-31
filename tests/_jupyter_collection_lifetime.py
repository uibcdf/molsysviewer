"""Exercise collection ownership, native drawing and cleanup in one real kernel."""


def notebook_cells(output, expected):
    return [
        f"""
import asyncio
import gc
import hashlib
import importlib
import weakref
from pathlib import Path
from IPython.display import display, clear_output
from ipywidgets.widgets.widget import _instances
import molsysviewer as msv

for name, (origin, digest) in {expected!r}.items():
    observed = Path(importlib.import_module(name).__file__).resolve()
    assert observed == Path(origin).resolve()
    assert hashlib.sha256(observed.read_bytes()).hexdigest() == digest

async def cycle():
    with msv.demo['dialanine'] as first, msv.demo['pentalanine'] as seed:
        with seed.extract(structure_indices=[0, 8, 3]) as second, msv.Viewer(first, second) as owner:
            second.player.go_to_structure(1)
            # The first molecular fit can arrive after the collection bind.
            second.camera.set_snapshot(dict(
                mode="perspective", fov=0.7853981633974483,
                position=[8.84, 10.48, 26.68], target=[8.84, 10.48, -0.67], up=[0, 1, 0],
                radius=7.0, radiusMax=8.0, fog=15, clipFar=True, minNear=1, minFar=0,
            ))
            display(owner.show())
            async with asyncio.timeout(15):
                while not owner._presentation.has_renderer:
                    await asyncio.sleep(0.02)
            await owner.activate_view_async(second)
            assert owner.active_view is second and second.player.index == 1
            assert second.player.n_structures == 3
            clear_output(wait=False)
            async with asyncio.timeout(15):
                while owner._presentation.has_clients or first.widget._canvas_mount_ids or second.widget._canvas_mount_ids:
                    await asyncio.sleep(0.02)
            return tuple(weakref.ref(item) for item in (owner, first, second))

baseline = set(_instances)
retired = []
for number in range(1, 31):
    retired.extend(await cycle())
    gc.collect()
    assert set(_instances) == baseline, number
    assert all(item() is None for item in retired), number
print('COLLECTION_LIFETIME_DONE')
"""
    ]
