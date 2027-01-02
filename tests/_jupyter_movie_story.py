"""Cells for the same molecular Movie story in a real notebook kernel."""

import hashlib
from pathlib import Path


def notebook_cells(output, expected):
    paths = {name: str(Path(path).resolve()) for name, path in expected.items()}
    fingerprints = {name: hashlib.sha256(Path(path).read_bytes()).hexdigest() for name, path in paths.items()}
    fixture = Path(__file__).with_name("_movie_story.py")
    return [
        f"""from contextlib import ExitStack
from pathlib import Path
import hashlib, importlib, json, runpy, sys
from IPython.display import display
import molsysviewer as msv
from molsysviewer.interactions import _to_plain

_output = Path({str(output / "notebooks")!r})
_evidence = Path({str(output)!r})
_fixture = runpy.run_path({str(fixture)!r})
_expected = {paths!r}
_fingerprints = {fingerprints!r}
_owner = ExitStack()

def _observe_identity(restored):
    origins = {{name: str(Path(importlib.import_module(name).__file__).resolve()) for name in _expected}}
    assert origins == _expected, (origins, _expected)
    hashes = {{name: hashlib.sha256(Path(path).read_bytes()).hexdigest() for name, path in origins.items()}}
    assert hashes == _fingerprints, (hashes, _fingerprints)
    result = {{'python': sys.version, 'executable': sys.executable, 'modules': origins,
              'module_sha256': hashes, 'native_sha256': hashes['molsysmt._rust'], 'restored': restored}}
    if 'molsysviewer.viewer._movie_playback' in origins:
        import os
        from importlib.metadata import version
        from packaging.version import Version
        units = msv.pyunitwizard.__version__
        if Version(units) != Version(version('pyunitwizard')) or Version(units) < Version('0.29.8'):
            raise ValueError('Inconsistent PyUnitWizard in the Movie kernel')
        result.update(pyunitwizard=units, pyunitwizard_metadata=version('pyunitwizard'),
                      runtime=view.widget.runtime_bundle_digest, pid=os.getpid())
    return result

def _receive(view, context, restored):
    _owner.enter_context(view)
    return _owner.enter_context(_fixture['receive_movie_story'](
        view, context, _output, _observe_identity(restored), evidence=_evidence))

def movie_story_widget():
    return {{'id': view.widget.runtime_viewer_id, 'atoms': view.molsys.get_n_atoms()}}

async def movie_story_call(event):
    # Printed specifically for the correlated Jupyter execute request.
    result = await _operation(event)
    print('MSV_CAPTURE_JSON '+json.dumps(_to_plain(result)))

view, context = _fixture['make_story_view']()
_operation = _receive(view, context, False)
display(view)
# Close the notebook collection first. Closing only its last member
# would deliberately mount a new welcome view in the same output.
_collection = _owner.enter_context(view.viewer)
""",
        """previous_view = view
_owner.close()
assert previous_view.closed
view = msv.load_session(_output/'story.msv')
assert view is not previous_view
context = view.trajectory_plot.records()[0]['series'][0]['observation']
_operation = _receive(view, context, True)
display(view)
_collection = _owner.enter_context(view.viewer)
""",
    ]
