"""Exercise the molecular form across both fresh import orders."""

import hashlib
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("first", ["molsysmt", "molsysviewer"])
def test_181l_view_form_and_session_in_a_fresh_process(first, tmp_path):
    expected = {}
    for name in ("molsysviewer", "molsysmt", "molsysmt._rust", "molsysviewer_molsysmt.tools"):
        origin = Path(importlib.util.find_spec(name).origin).resolve()
        expected[name] = (str(origin), hashlib.sha256(origin.read_bytes()).hexdigest())
    code = f"""
import hashlib
import importlib
from pathlib import Path

importlib.import_module({first!r})
import molsysmt as msm
import molsysviewer as msv
from molsysmt._private.smonitor import NotSupportedFormError
from molsysviewer.tools.embed import IframeMarkup
from molsysviewer import viewer
from molsysviewer.viewer import View

for name, (path, digest) in {expected!r}.items():
    origin = Path(importlib.import_module(name).__file__).resolve()
    assert origin == Path(path), (name, origin, path)
    assert hashlib.sha256(origin.read_bytes()).hexdigest() == digest, name

form = "molsysviewer.View"
assert msv.View is View
assert not hasattr(msv, "MolSysView") and not hasattr(viewer, "MolSysView")
assert (View.__module__, View.__name__) == ("molsysviewer.viewer", "View")
assert msm.get_form(IframeMarkup("<iframe></iframe>")) == form
msv.addons.discover(modules=["molsysviewer_molsysmt.tools"])
assert msv.addons.contains("molsysmt"), msv.addons.discovery_failures()
source = msm.systems["T4 lysozyme L99A"]["181l.bcif.gz"]
with msm.view(source) as view, msv.Viewer(view) as owner:
    assert type(view) is View and msm.get_form(view) == form
    try:
        msm.get_form(owner)
    except NotSupportedFormError:
        pass
    else:
        raise AssertionError("A collection was accepted as a molecular form")
    assert msm.get(view, n_atoms=True) == 1441
    indices = msm.select(view, selection="group_name == 'BNZ'")
    assert list(indices) == [1299, 1300, 1301, 1302, 1303, 1304]
    with msm.extract(view, selection=indices) as ligand:
        assert type(ligand) is View and msm.get_form(ligand) == form
        molecule = msm.convert(ligand, to_form="molsysmt.MolSys")
        assert molecule.get_n_atoms() == 6
        with msm.convert(molecule, to_form=form) as converted:
            assert type(converted) is View
            assert converted.molsys.get_n_atoms() == 6
        with View() as supplied:
            assert msv.new_view(molecule, view=supplied) is supplied
            assert supplied.molsys.get_n_atoms() == 6
        path = Path({str(tmp_path / "ligand.msv")!r})
        ligand.save_session(path)
        with msv.load_session(path) as restored:
            assert type(restored) is View and msm.get_form(restored) == form
            assert msm.get(restored, n_atoms=True) == 6
    assert msm.get(view, n_atoms=True) == 1441
    view.addons.enable("molsysmt")
    assert view.addons.is_enabled("molsysmt")
"""
    completed = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=90)
    assert completed.returncode == 0, completed.stdout + completed.stderr


def test_molsysmt_tools_diagnose_the_previous_form_before_registration(monkeypatch):
    from molsysmt.form import catalogue
    from molsysviewer.addons import GlobalAddonsRegistry

    addons = GlobalAddonsRegistry()
    # Use the installed provider and change only the declared form catalogue.
    # The older distribution is also checked separately in development.
    target = "molsysviewer_molsysmt.tools"
    current = catalogue.form_names()
    previous = tuple(name for name in current if name != "molsysviewer.View") + ("molsysviewer.MolSysView",)
    with monkeypatch.context() as patch:
        patch.setattr(catalogue, "form_names", lambda: previous)
        with pytest.raises(ValueError, match=r"MolSysMT.*molsysviewer\.View.*restart"):
            addons.register_module(target)
        assert not addons.contains("molsysmt")
        assert addons.discover(modules=[target]) == []
        (failure,) = addons.discovery_failures()
        assert failure["source"] == target
        assert "molsysviewer.MolSysView" in failure["reason"]
        assert "molsysviewer.View" in failure["reason"]
        assert "restart" in failure["reason"]
    (installed,) = addons.discover(modules=[target])
    assert installed.name == "molsysmt"
    assert addons.discovery_failures() == []
