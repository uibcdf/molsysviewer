"""Reopen both project files in a second, isolated IPython kernel."""

import json
import os
import shutil
import tempfile
from pathlib import Path


def check_recovery(output):
    from jupyter_client import KernelManager

    with tempfile.TemporaryDirectory(prefix="msv-recovery-") as directory:
        folder = Path(directory)
        for name in ("mixed.msvp", "mixed-live.msvp"):
            shutil.copyfile(output / name, folder / name)
        kernel = KernelManager(
            connection_file=str(folder / "connection.json"), transport="ipc", ip=str(folder / "sock")
        )
        sources = os.pathsep.join(filter(None, (str(Path.cwd()), os.environ.get("PYTHONPATH"))))
        kernel.start_kernel(cwd=directory, env={**os.environ, "PYTHONPATH": sources, "PYTHONDONTWRITEBYTECODE": "1"})
        client = kernel.client()
        client.start_channels()
        try:
            client.wait_for_ready(timeout=20)
            origins = json.loads((output / "mixed-origins.json").read_text(encoding="utf-8"))
            result = client.execute_interactive(f"expected = {origins!r}\n" + _CHECKS, timeout=60)
            assert result["content"]["status"] == "ok"
        finally:
            client.stop_channels()
            kernel.shutdown_kernel(now=True)


_CHECKS = """
import io, json, zipfile, numpy as np, molsysviewer as msv
from molsysmt import pyunitwizard as puw
from contextlib import ExitStack
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path

def check_inputs():
    for module, (origin, digest) in expected.items():
        path = Path(find_spec(module).origin).resolve()
        assert path == Path(origin).resolve() and sha256(path.read_bytes()).hexdigest() == digest, module

check_inputs()
with ExitStack() as stack:
    original = stack.enter_context(msv.demo['181L'])
    xyz = puw.get_value(original.get_coordinates(), to_unit='nm')
    ids = set()
    for name in ('mixed.msvp','mixed-live.msvp'):
        owner = stack.enter_context(msv.load_project(name))
        a,b,t,p,empty = owner.views
        for member in owner.views:
            stack.callback(member.close)
            assert member.id not in ids
            ids.add(member.id)
            assert not member._endpoint_transfers.popup_count
        assert owner.active_view is a and not owner.project_dirty
        assert [v.title for v in owner.views][:4] == ['Renamed','B','Translated 181L','Trajectory']
        assert empty.molsys is None and p.player.n_structures == 3
        assert p.player.index == (2 if name=='mixed-live.msvp' else 0)
        np.testing.assert_array_equal(puw.get_value(a.get_coordinates(), to_unit='nm'), xyz)
        np.testing.assert_array_equal(puw.get_value(b.get_coordinates(), to_unit='nm'), xyz[:,1299:1305,:])
        np.testing.assert_allclose(puw.get_value(t.get_coordinates(), to_unit='nm'), xyz+[0,0,1])
        with zipfile.ZipFile(name) as archive:
            members = json.loads(archive.read('viewer.json'))['views']
            for member, view in zip(members[:4], owner.views):
                with zipfile.ZipFile(io.BytesIO(archive.read('views/' + member['id'] + '.msv'))) as saved:
                    state = json.loads(saved.read('state.json'))
                    assert view.export_state().get('sources') == state.get('sources')
                    assert view.export_state().get('view',{}).get('camera') == state.get('view',{}).get('camera')
        assert a.addons.opencastp._job is None
        assert not owner.project_warnings
        assert owner._presentation is None
        if name=='mixed-live.msvp':
            assert a.export_state()['view']['camera'] and p.export_state()['view']['camera']
    assert len(ids)==10
check_inputs()
print('Fresh kernel: two projects, ten distinct views. Verified.')
"""
