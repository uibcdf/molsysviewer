"""Notebook cells for installed HP35 section Movie receiving."""

import os
from pathlib import Path


def notebook_cells(output, expected, *, trace_mount=False, source=False):
    study = Path(os.environ["MOLSYSVIEWER_HP35_STUDY"]).resolve(strict=True)
    fixture = Path(os.environ["MOLSYSVIEWER_HP35_FIXTURE"]).resolve(strict=True)
    if source:
        # Separate development profile. Never silently relax the installed-pair receiver.
        guard = """
import sys
def observe(phase, *, baseline=None):
    spec = json.loads((_output / 'baseline-inputs.json').read_text())
    for name, (origin, checksum) in spec["modules"].items():
        module = sys.modules.get(name)
        if module is None and phase == "start" and name.endswith("collection_presentation"):
            continue
        assert module is not None, name
        actual = Path(object.__getattribute__(module, '__dict__')['__file__']).resolve()
        assert actual == Path(origin).resolve() and digest(actual) == checksum, (name, actual)
    from molsysviewer.widget import MolSysViewerWidget
    assert spec["runtime"] == MolSysViewerWidget._viewer_js_digest
    return spec
"""
    else:
        observer = Path(os.environ["MOLSYSVIEWER_INSTALLED_OBSERVER"]).resolve(strict=True)
        receipt = Path(os.environ["MOLSYSVIEWER_INSTALLED_PAIR_RECEIPT"]).resolve(strict=True)
        guard = f"""
guard = runpy.run_path({str(observer)!r})
checker = guard['InstalledPair'](guard['read_pair_receipt'](Path({str(receipt)!r})))
_required = ('molsysmt', 'molsysmt._rust', 'molsysviewer', 'molsysviewer.widget')
def observe(phase, *, baseline=None):
    result = checker.record_loaded(_output / ('host-' + phase + '.json'),
                                     baseline=baseline, required_modules=_required)
    expected_runtime = os.environ.get('MOLSYSVIEWER_HP35_RUNTIME_SHA256', _plan['runtime']['runtime_sha256'])
    assert result['runtime']['sha256'] == expected_runtime
    return result
"""
    return [
        f"""from time import perf_counter_ns, time_ns
_cell_start = dict(event='cell_start', ms=perf_counter_ns()/1e6, epoch_ms=time_ns()/1e6)
from io import BytesIO
from pathlib import Path
from PIL import Image
from IPython.display import display
import asyncio, hashlib, json, os, runpy, zipfile
import gc
import weakref
import numpy as np
import molsysviewer as msv
_imports_ready = dict(event='imports_ready', ms=perf_counter_ns()/1e6, epoch_ms=time_ns()/1e6)
_trace_mount = {trace_mount!r}
_mount_traces = {{}}

_output = Path({str(output)!r})
_study = Path({str(study)!r})
_fixture = Path({str(fixture)!r})
_session = _study / 'hp35-section.msv'
_plan = json.loads((_study / 'authoring.json').read_text())
_artifacts = dict((name, checksum) for checksum, name in
    (line.split(maxsplit=1) for line in (_study / 'SHA256SUMS').read_text().splitlines()))
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
assert digest(_study / 'authoring.json') == _artifacts['authoring.json']
assert digest(_session) == _artifacts[_session.name] == _plan['session_sha256']
assert digest(_fixture / 'SHA256SUMS') == _plan['fixture_manifest_sha256']
_source = _fixture / 'array-0.bin'
_inputs = dict((name, checksum) for checksum, name in
    (line.split(maxsplit=1) for line in (_fixture / 'SHA256SUMS').read_text().splitlines()))
assert digest(_source) == _inputs[_source.name]
_metadata = _fixture / 'metadata.json'
assert digest(_metadata) == _inputs[_metadata.name]
_descriptor = json.loads(_metadata.read_text())['structural_arrays'][0]
_coordinates = np.fromfile(_source, dtype='<f4').reshape(_descriptor['shape']).transpose(0, 2, 1)
{guard}
def confirm_source(view):
    coordinates = msv.pyunitwizard.get_value(view.molsys.structures.coordinates, to_unit='angstrom')
    np.testing.assert_allclose(coordinates, _coordinates, atol=2e-5, rtol=0)
    assert list(view.active_selection.atom_indices) == _plan['active_selection']
def report(value):
    print('MSV_HP35 ' + json.dumps(value))

def close_status():
    gc.collect()
    retained = {{}}
    for label, reference in _closed_views.items():
        widget_view = reference()
        if widget_view is None:
            continue
        retained[label] = []
        for owner in gc.get_referrers(widget_view):
            kind = type(owner)
            entry = dict(type=kind.__module__ + '.' + kind.__qualname__)
            if kind is dict:
                entry['keys'] = sorted(key for key, value in owner.items()
                    if isinstance(key, str) and value is widget_view)
            retained[label].append(entry)
    return retained

def release_movie_views():
    global _closed_views, view, restored
    restored.close()
    closed = view.closed and restored.closed
    _closed_views = dict(original=weakref.ref(view), recovered=weakref.ref(restored))
    del view, restored
    return closed

def open_scale_movie(trace):
    if not _trace_mount:
        return msv.load_session(_session)
    import shutil
    from unittest.mock import patch
    import molsysmt as msm
    from molsysviewer.viewer import core, state
    from molsysviewer.loaders import array_native_molsys as wire

    def note(event, **fields):
        trace.append(dict(event=event, ms=perf_counter_ns()/1e6, epoch_ms=time_ns()/1e6, **fields))

    copy = shutil.copyfileobj
    convert = msm.convert
    def copy_structure(source, target, *args, **kwargs):
        if getattr(source, 'name', None) != 'structure.h5msm':
            return copy(source, target, *args, **kwargs)
        note('structure_extract_start')
        try:
            return copy(source, target, *args, **kwargs)
        finally:
            note('structure_extract_end')
    def convert_structure(source, *args, **kwargs):
        if not isinstance(source, str) or Path(source).name != 'structure.h5msm':
            return convert(source, *args, **kwargs)
        note('h5msm_start')
        try:
            return convert(source, *args, **kwargs)
        finally:
            note('h5msm_end')

    def timed(name, fn):
        def run(*args, **kwargs):
            note(name + '_start')
            try:
                return fn(*args, **kwargs)
            finally:
                note(name + '_end')
        return run

    note('session_load_start')
    with (patch.object(shutil, 'copyfileobj', copy_structure), patch.object(msm, 'convert', convert_structure),
          patch.object(state, '_structure_identity', timed('identity', state._structure_identity))):
        opened = msv.load_session(_session)
    note('session_load_end')
    _mount_traces[opened.widget.runtime_viewer_id] = trace
    send = opened.widget.send
    def track_send(content, buffers=None):
        op = content.get('op') if isinstance(content, dict) else None
        if op not in {{'structure_data_begin', 'structure_data_chunk'}}:
            return send(content, buffers=buffers)
        version = content.get('metadata', {{}}).get('topology', {{}}).get('version', 1)
        note(op + '_send', bytes=sum(memoryview(item).nbytes for item in (buffers or ())), topology=version)
        result = send(content, buffers=buffers)
        note(op + '_sent')
        return result
    opened.widget.send = track_send

    # The real ready callback serializes the current projection before sending
    # it. Restore the serializer immediately after that one observed call.
    serialize = core.serialize_array_native_molsys
    def serialize_structure(*args, **kwargs):
        note('serialize_start')
        try:
            if not {source!r}:
                return serialize(*args, **kwargs)
            with (patch.object(wire, 'project_topology', timed('project', wire.project_topology)),
                  patch.object(wire, 'encode_topology', timed('encode', wire.encode_topology))):
                return serialize(*args, **kwargs)
        finally:
            core.serialize_array_native_molsys = serialize
            note('serialize_end')
    core.serialize_array_native_molsys = serialize_structure
    return opened

def before_display(opened):
    if _trace_mount:
        _mount_traces[opened.widget.runtime_viewer_id].append(
            dict(event='display', ms=perf_counter_ns()/1e6, epoch_ms=time_ns()/1e6))

view = open_scale_movie([_cell_start, _imports_ready])
_recipe = view.movie.to_dict()
confirm_source(view)
_baseline = observe('start')
print('MSV_OPEN ' + view.widget.runtime_viewer_id)
before_display(view)
display(view)

async def capture():
    from time import monotonic
    archive = _output / 'hp35-section.zip'
    progress = []
    started = monotonic()
    result = await view.movie.export_async(archive, fps=2, width_px=640, height_px=480,
        sample_level=0, include_overlays=False, on_progress=progress.append)
    seconds = monotonic() - started
    assert result['manifest']['recipe'] == _recipe
    frames = []
    with zipfile.ZipFile(archive) as contents:
        for name in sorted(n for n in contents.namelist() if n.endswith('.png')):
            png = contents.read(name)
            with Image.open(BytesIO(png)) as image:
                pixels = np.asarray(image.convert('RGBA'))
                assert image.size == (640, 480)
                assert np.count_nonzero(np.any(pixels[:, :, :3] != pixels[0, 0, :3], axis=2)) > 500
                frames.append(dict(file=name, png_sha256=hashlib.sha256(png).hexdigest(),
                    rgba_sha256=hashlib.sha256(pixels.tobytes()).hexdigest()))
    assert len(frames) == len(progress) == 14
    assert len({{frame['rgba_sha256'] for frame in frames}}) > 10
    assert not view._frontend_requests._pending and not view._image_requests._pending
    confirm_source(view)
    return dict(frames=frames, progress=progress, seconds=seconds, archive_sha256=digest(archive))

async def capture_mp4():
    from time import monotonic
    video = _output / 'hp35-section.mp4'
    progress = []
    started = monotonic()
    result = await view.movie.export_async(video, fps=2, width_px=640, height_px=480,
        codec='h264', sample_level=0, include_overlays=False, on_progress=progress.append)
    seconds = monotonic() - started
    assert result['manifest']['recipe'] == _recipe
    assert len(progress) == 14 and result['bytes'] == video.stat().st_size
    assert not view._frontend_requests._pending and not view._image_requests._pending
    confirm_source(view)
    return dict(manifest=result['manifest'], progress=progress, seconds=seconds,
                bytes=result['bytes'], video_sha256=digest(video))
""",
        """_recovery = [dict(event='cell_start', ms=perf_counter_ns()/1e6, epoch_ms=time_ns()/1e6)]
view.close()
assert view.closed
restored = open_scale_movie(_recovery)
assert restored.molsys is not view.molsys and restored.movie.to_dict() == _recipe
confirm_source(restored)
print('MSV_OPEN ' + restored.widget.runtime_viewer_id)
before_display(restored)
display(restored)
""",
    ]
