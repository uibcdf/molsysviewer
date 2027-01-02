"""Live scientific work and cancellation with the OpenCASTp add-on."""

import hashlib
from pathlib import Path


def notebook_cells(output, expected):
    hashes = {k: hashlib.sha256(Path(v).read_bytes()).hexdigest() for k, v in expected.items()}
    return [
        f"""
import asyncio, hashlib, importlib, json, os, threading, time
from pathlib import Path
from importlib.metadata import version
from packaging.version import Version
import numpy as np
import molsysviewer as msv
import molsysmt as msm
import molsysviewer_opencastp._runtime as provider
from molsysviewer.viewer.visual_capture import prepare_live_capture, send_live_capture, finish_live_capture

def origins():
    paths = {{k: str(Path(importlib.import_module(k).__file__).resolve()) for k in {expected!r}}}
    assert paths == {expected!r}
    observed = {{k: hashlib.sha256(Path(p).read_bytes()).hexdigest() for k,p in paths.items()}}
    assert observed == {hashes!r}
    assert Version(msv.pyunitwizard.__version__) == Version(version('pyunitwizard')) >= Version('0.29.8')
    return observed

origins()
path = Path(msm.systems["T4 lysozyme L99A"]["181l.bcif.gz"])
if 'opencastp' not in msv.addons.available():
    msv.addons.register_module('molsysviewer_opencastp')
view = msv.new_view(str(path))
view.addons.enable('opencastp')
addon = view.addons.opencastp
assert addon.summary()['count'] == 0
def subscriptions():
    return [view._frame_change_callbacks.count(addon._frame_changed),
            view._molecular_change_callbacks.count(addon._molecular_changed)]
assert subscriptions() == [1,1], subscriptions()
native = provider.analyze_molecular_system
def source():
    return dict(pid=os.getpid(), id=view.id, runtime=view.widget.runtime_bundle_digest,
        hashes=origins(), source=hashlib.sha256(path.read_bytes()).hexdigest(), atoms=view.molsys.get_n_atoms(),
        initial=subscriptions(), pyunitwizard=msv.pyunitwizard.__version__, pyunitwizard_metadata=version('pyunitwizard'))

async def draw(timings=None):
    stamp = time.perf_counter_ns
    start = stamp()
    state, req = prepare_live_capture(view, timeout=30)
    try:
        prepared = stamp()
        send_live_capture(view, req, protocol_version=state.protocol_version)
        sent = stamp()
        reply = await view._frontend_requests.wait(req)
        received = stamp()
        finish_live_capture(view,state,reply)
        if timings is not None:
            timings.update(prepare_ms=(prepared-start)/1e6, send_ms=(sent-prepared)/1e6,
                           wait_ms=(received-sent)/1e6, finish_ms=(stamp()-received)/1e6)
        assert reply['structure_index'] == 0
    finally:
        view._frontend_requests.cancel(req)

async def calculate(cancel):
    started = asyncio.Event()
    release = threading.Event()
    active = os.getenv('MOLSYSVIEWER_ADDON_ACTIVE') == '1'
    previous = addon.result
    loop = asyncio.get_running_loop()
    stamp = time.perf_counter_ns
    timings = {{}}
    def delayed(*args, **kwargs):
        if not active:
            loop.call_soon_threadsafe(started.set)
        if not active and not release.wait(60):
            raise TimeoutError('Provider gate expired')
        begin = stamp()
        timings['started_ns'] = begin
        if active:
            loop.call_soon_threadsafe(started.set)
        result = native(*args, **kwargs)
        timings['ended_ns'] = stamp()
        timings['worker_ms'] = (timings['ended_ns']-begin)/1e6
        return result
    provider.analyze_molecular_system = delayed
    task = asyncio.create_task(addon.calculate())
    try:
        await asyncio.wait_for(started.wait(), 20)
        assert addon.summary()['busy'] and addon.result is previous
        job = addon._job
        selection_start = stamp()
        view.active_selection.set([0 if cancel else 1])
        selected = stamp()
        await draw(timings)
        selection_end = stamp()
        timings['set_ms'] = (selected-selection_start)/1e6
        timings['draw_ms'] = (selection_end-selected)/1e6
        timings['busy_selection_ms'] = (selection_end-selection_start)/1e6
        assert not job.done() and addon.summary()['busy']
        if cancel:
            begin = stamp()
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                timings['cancel_ms'] = (stamp()-begin)/1e6
            else:
                raise AssertionError('Missing cancellation')
            assert not job.done() and addon.result is previous
        begin = stamp()
        release.set()
        result = await asyncio.wait_for(asyncio.shield(job if cancel else task), 90)
        await asyncio.sleep(0)
        timings['release_to_return_ms'] = (stamp()-begin)/1e6
        assert not addon.summary()['busy'] and addon._job is None
        assert addon.result is (previous if cancel else result)
        started_ns, ended_ns = timings.pop('started_ns'), timings.pop('ended_ns')
        if active:
            assert started_ns <= selection_start < selection_end <= ended_ns
        else:
            assert selection_end <= started_ns
        assert len(result.features) == 17
        return dict(cancelled=cancel, active=active, kept_previous=cancel and previous is not None,
                    timings=timings, count=len(result.features),
                    attached=addon.result is not None, selected=view.active_selection.atom_indices,
                    subscriptions=subscriptions(), busy=addon.summary()['busy'])
    finally:
        release.set()
        provider.analyze_molecular_system = native

async def project():
    start = time.perf_counter_ns()
    region = addon.show_region('opencastp:void:1', spheres=True)
    duration = (time.perf_counter_ns()-start)/1e6
    await draw()
    data = view.export_state()['shapes'][0]['options']['alpha_spheres']
    mesh = addon.result.geometry.mesh
    support = addon.result.region('opencastp:void:1')['tetrahedron_indices']
    np.testing.assert_allclose(data['centers'], mesh.simplex_centers[support])
    np.testing.assert_allclose(data['radii'], np.sqrt(mesh.simplex_power_values[support]))
    return dict(ms=duration, atoms=list(region.atom_indices), tag=region.tag,
                centers=data['centers'], radii=data['radii'], shape=view.export_state()['shapes'][0]['tag'])

def retire():
    view.addons.disable('opencastp')
    assert subscriptions() == [0,1]
    assert not view.regions.tags() and not view.shapes.tags()

async def reactivate():
    await draw()
    assert not view.regions.tags() and not view.shapes.tags()
    view.addons.enable('opencastp')
    assert subscriptions() == [1,1]
    return subscriptions()

view.show()
"""
    ]
