from __future__ import annotations

import json
import zipfile

import molsysmt as msm
import numpy as np
import pytest
from molsysmt.native import MolSys, Structures
from molsysviewer.session import SessionFormatError

import molsysviewer as msv


@pytest.fixture
def two_state_system():
    system = MolSys(n_atoms=4, n_groups=1, n_chains=1, n_molecules=1, n_entities=1)
    system.topology.atoms["atom_type"] = ["C", "N", "O", "C"]
    system.topology.atoms["atom_name"] = ["C1", "N1", "O1", "C2"]
    system.topology.atoms["group_index"] = [0] * 4
    system.topology.atoms["chain_index"] = [0] * 4
    system.topology.groups["group_name"] = ["LIG"]
    system.topology.groups["molecule_index"] = [0]
    system.topology.molecules["entity_index"] = [0]
    xyz = np.array([[0, 0, 0], [1.3, 0, 0], [0, 1.3, 0], [0, 0, 3]])
    system.structures = Structures(coordinates=msm.pyunitwizard.quantity([xyz, xyz + 1, xyz + 2], "angstrom"))
    states = system.chemical_states
    alternate = states.append_state()
    states.add_bonds([[0, 1]], chemical_state=0)
    states.add_bonds([[0, 2]], chemical_state=alternate)
    msm.set(system, element="atom", chemical_state=0, formal_charge=[0, 0, 0, 0])
    msm.set(system, element="atom", chemical_state=alternate, formal_charge=[0, 0, -1, 0])
    msm.set(system, element="system", structure_chemical_state_index=[0, 0, alternate])
    return system


def test_copy_figure_checks_projected_chemistry_before_changing_frame(two_state_system):
    from molsysviewer.viewer.panel_actions import dispatch_panel_action

    with (
        msv.new_view(two_state_system, chemical_state=1) as source,
        msv.new_view(two_state_system, chemical_state=0) as destination,
    ):
        source.player.go_to_structure(2)
        assert source.export_state()["sources"]["binding"] == destination.export_state()["sources"]["binding"]
        code = dispatch_panel_action(source, {"action": "copy_figure_python"})
        before = destination.export_state()
        with pytest.raises(ValueError, match="chemical state"):
            exec(code, {"view": destination})  # noqa: S102
        assert destination.export_state() == before


def _check_projected_chemistry(payload):
    assert payload["atoms"]["atom_name"] == ["C1", "N1", "O1"]
    assert payload["atoms"]["formal_charge"] == [0, 0, -1]
    assert list(zip(payload["bonds"]["indexA"], payload["bonds"]["indexB"])) == [(0, 2)]


def test_independent_presentation_uses_explicit_chemistry_in_both_transports(two_state_system):
    with msv.new_view(two_state_system) as reference:

        def initialize(child):
            msv.new_view(two_state_system, selection=[0, 1, 2], structure_indices=[2, 0], chemical_state=1, view=child)

        presentations = reference.addons.manager.presentations
        handle = presentations.prepare(initialize, title="Alternate pose")
        with presentations.get(handle) as child:
            assert reference.chemical_state_index == 0
            assert child.chemical_state_index == 1
            assert child.load_blocks[0]["atom_map"]["runs"] == [[0, 0, 3]]
            assert child.load_blocks[0]["structure_map"]["runs"] == [[2, 0, 1], [0, 1, 1]]
            assert list(msm.get(child.molsys, structure_chemical_state_index=True)) == [1, 0]

            sent = []
            child.widget.send = lambda message, buffers=None: sent.append(message)
            child._handle_frontend_event(
                {  # noqa: SLF001
                    "event": "ready",
                    "capabilities": {"binary_structure_data": [1], "max_buffer_bytes": 1024 * 1024},
                }
            )
            binary = next(message["metadata"] for message in sent if message["op"] == "structure_data_begin")
            _check_projected_chemistry(binary)
            json_payload = child._current_molecular_projection.materialize()["payload"]  # noqa: SLF001
            _check_projected_chemistry(json_payload)
            np.testing.assert_allclose(
                [frame["coordinates"] for frame in json_payload["structures"]],
                msv.pyunitwizard.get_value(two_state_system.structures.coordinates, to_unit="angstrom")[[2, 0], :3],
            )

        reference_payload = reference._current_molecular_projection.materialize()["payload"]  # noqa: SLF001
        assert reference_payload["atoms"]["formal_charge"] == [0, 0, 0, 0]
        assert reference_payload["bonds"]["indexB"] == [1]
        assert reference.molsys.chemical_states.reference_chemical_state_index == 0
    assert two_state_system.chemical_states.reference_chemical_state_index == 0
    assert list(msm.get(two_state_system, structure_chemical_state_index=True)) == [0, 0, 1]


def test_single_structure_reference_respects_the_tab_projection(two_state_system):
    with (
        msv.demo["dialanine"] as view,
        msv.new_view(two_state_system, selection=[0, 1, 2], chemical_state=1) as source,
    ):
        # Structure 0 is associated with state 0. The tab explicitly displays state 1.
        reference = view._prepare_comparison_reference(
            source.molsys, 0, source.title, "ball-and-stick", chemical_state=source.chemical_state_index
        )
        _check_projected_chemistry(reference["payload"])
        assert len(reference["payload"]["structures"]) == 1


def test_explicit_chemical_state_survives_extraction_and_session_roundtrip(two_state_system, tmp_path):
    path = tmp_path / "alternate.msv"
    legacy = tmp_path / "reference.msv"
    with msv.new_view(two_state_system, chemical_state=1) as view:
        view.annotations.add("Captured pose", atom_indices=[2], tag="pose")
        with view.extract(selection=[0, 1, 2], structure_indices=[2]) as result:
            assert result.chemical_state_index == 1
            result.save_session(path)
            _check_projected_chemistry(result._current_molecular_projection.materialize()["payload"])  # noqa: SLF001
            with msv.tools.basic.copy(result) as duplicate:
                assert duplicate.chemical_state_index == 1
                _check_projected_chemistry(duplicate._current_molecular_projection.materialize()["payload"])  # noqa: SLF001

        with zipfile.ZipFile(path) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            assert manifest["version"] == 2
            assert manifest["chemical_state_index"] == 1

        assert msv.load_session(path, view=view) is view
        assert view.chemical_state_index == 1
        assert view.molsys.chemical_states.reference_chemical_state_index == 0
        assert view.annotations["pose"].info()["text"] == "Captured pose"
        _check_projected_chemistry(view._current_molecular_projection.materialize()["payload"])  # noqa: SLF001
        view.apply_system_edit(view.molsys)
        assert view.chemical_state_index == 1
        _check_projected_chemistry(view._current_molecular_projection.materialize()["payload"])  # noqa: SLF001

        view.load(two_state_system, mode="replace")
        assert view.chemical_state_index == 0
        view.save_session(legacy)
    with zipfile.ZipFile(legacy) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        assert manifest["version"] == 1
        assert "chemical_state_index" not in manifest
    with msv.load_session(legacy) as recovered:
        assert recovered.chemical_state_index == 0


def test_project_keeps_explicit_chemical_state(two_state_system, tmp_path):
    path = tmp_path / "chemistry.msvp"
    with msv.new_view(two_state_system, chemical_state=1) as view, msv.Viewer(view) as owner:
        owner.save_project(path)
    with msv.load_project(path) as reopened, reopened.active_view as recovered:
        assert recovered.chemical_state_index == 1
        assert list(msm.get(recovered.molsys, structure_chemical_state_index=True)) == [0, 0, 1]


def test_rejected_chemical_state_preserves_the_live_view(two_state_system, tmp_path):
    with msv.new_view(two_state_system, chemical_state=1) as view:
        molsys = view.molsys
        shape = view.shapes.add_sphere(center="[1, 2, 3] nm", radius="0.2 nm")
        for invalid in (True, -1, "structure", 10):
            with pytest.raises(ValueError, match="chemical_state"):
                view.load(two_state_system, mode="replace", chemical_state=invalid)
        with pytest.raises(ValueError, match="explicit chemical-state view"):
            view.load(two_state_system)
        with pytest.raises(ValueError, match="choose a state in the new system"):
            view.apply_system_edit(msm.copy(molsys))
        with pytest.raises(ValueError, match="state correspondence"):
            msv.tools.basic.merge([view, view])
        with pytest.raises(ValueError, match="state correspondence"):
            msv.tools.basic.concatenate_structures([view, view])

        path = tmp_path / "valid.msv"
        damaged = tmp_path / "invalid.msv"
        view.save_session(path)
        with zipfile.ZipFile(path) as archive, zipfile.ZipFile(damaged, "w") as target:
            for name in archive.namelist():
                contents = archive.read(name)
                if name == "manifest.json":
                    manifest = json.loads(contents)
                    manifest["chemical_state_index"] = 10
                    contents = json.dumps(manifest).encode()
                target.writestr(name, contents)

        with pytest.raises(SessionFormatError, match="chemical_state_index"):
            msv.load_session(damaged, view=view)
        assert view.molsys is molsys
        assert view.chemical_state_index == 1
        assert view.shapes[shape.tag] is shape

        view.reset_viewer()
        assert view.chemical_state_index is None


def test_qt_array_reference_keeps_the_selected_chemical_state(two_state_system):
    from molsysviewer.standalone_qt.utils import QtMessageBridge
    from molsysviewer.standalone_qt.view_channel import QtViewChannel

    bridge = QtMessageBridge(None, None)
    bridge.payload_ref_threshold_bytes = 1
    with msv.View(transport=QtViewChannel(bridge)) as view:
        view.load(two_state_system, selection=[0, 1, 2], chemical_state=1)
        view._handle_frontend_event(
            {  # noqa: SLF001
                "event": "ready",
                "capabilities": {"array_native_molsys_ref": [1]},
            }
        )
        entry = next(item for item in bridge.queue if item["message"]["op"] == "load_molsys_array_payload_ref")
        assert entry["payload_id"] in bridge.binary_payload_ids
        _check_projected_chemistry(entry["message"]["metadata"])
