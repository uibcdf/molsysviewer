"""Notebook cells for installed HP35 section Movie receiving."""

import os
from pathlib import Path


def notebook_cells(output, expected):
    study = Path(os.environ["MOLSYSVIEWER_HP35_STUDY"]).resolve(strict=True)
    fixture = Path(os.environ["MOLSYSVIEWER_HP35_FIXTURE"]).resolve(strict=True)
    observer = Path(os.environ["MOLSYSVIEWER_INSTALLED_OBSERVER"]).resolve(strict=True)
    receipt = Path(os.environ["MOLSYSVIEWER_INSTALLED_PAIR_RECEIPT"]).resolve(strict=True)
    return [
        f"""from io import BytesIO
from pathlib import Path
from PIL import Image
from IPython.display import display
import asyncio, hashlib, json, os, runpy, zipfile
import numpy as np
import molsysviewer as msv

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
_coordinates = np.fromfile(_source, dtype='<f4').reshape(10, 3, 104856).transpose(0, 2, 1)
guard = runpy.run_path({str(observer)!r})
checker = guard['InstalledPair'](guard['read_pair_receipt'](Path({str(receipt)!r})))
_required = ('molsysmt', 'molsysmt._rust', 'molsysviewer', 'molsysviewer.widget')
def observe(phase, *, baseline=None):
    result = checker.record_loaded(_output / ('host-' + phase + '.json'),
                                     baseline=baseline, required_modules=_required)
    assert result['runtime']['sha256'] == _plan['runtime']['runtime_sha256']
    return result
def confirm_source(view):
    coordinates = msv.pyunitwizard.get_value(view.molsys.structures.coordinates, to_unit='angstrom')
    np.testing.assert_allclose(coordinates, _coordinates, atol=2e-5, rtol=0)
    assert list(view.active_selection.atom_indices) == _plan['active_selection']
def report(value):
    print('MSV_HP35 ' + json.dumps(value))

view = msv.load_session(_session)
_recipe = view.movie.to_dict()
confirm_source(view)
_baseline = observe('start')
print('MSV_OPEN ' + view.widget.runtime_viewer_id)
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
""",
        """view.close()
assert view.closed
restored = msv.load_session(_session)
assert restored.molsys is not view.molsys and restored.movie.to_dict() == _recipe
confirm_source(restored)
print('MSV_OPEN ' + restored.widget.runtime_viewer_id)
display(restored)
""",
    ]
