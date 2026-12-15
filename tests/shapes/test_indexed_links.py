"""Pair identity on the submitted and displayed axes (MolI/molsysviewer#397)."""

import pytest
from molsysviewer.shape_adapters import add_indexed_edges
from molsysviewer.tools.basic import extract

import molsysviewer as msv


def _options(view):
    (record,) = view.export_state()["shapes"]
    assert record["op"] == "add_network_links"
    return record["options"]


def test_reported_pairs_on_a_tctim_subset(tmp_path):
    geometry = msv.IndexedEdgeGeometry(
        coordinates=(),
        atom_pairs=((765, 2551), (603, 2713)),
        atom_index_space="source",
        unit="nm",
        refs=({"id": "example-1"}, {"id": "example-2"}),
    )
    with msv.demo["1TCD"] as seed, msv.MolSysView() as view:
        view.load(seed.molsys, selection=[603, 765, 2551, 2713])
        add_indexed_edges(view, geometry, radius="0.02 nm")
        path = tmp_path / "tctim.msv"
        view.save_session(path)
    with msv.load_session(path) as restored:
        options = _options(restored)
        assert options["atom_pairs"] == [[1, 2], [0, 3]]
        assert options["source_atom_pairs"] == [[765, 2551], [603, 2713]]
        assert options["entity_refs"] == list(geometry.refs)
        assert options["atom_index_space"] == "source"


def test_source_links_follow_surviving_pairs_and_reopen(tmp_path):
    source = {"model": {"id": "B", "roles": ["acceptor", "donor"]}}
    refs = ({"model": {"id": "A"}}, source)
    geometry = msv.IndexedEdgeGeometry(
        coordinates=(((0, 0, 0), (1, 0, 0)), ((2, 0, 0), (3, 0, 0))),
        atom_pairs=((2, 5), (12, 10)),
        atom_index_space="source",
        unit="nm",
        refs=refs,
    )
    source["model"]["roles"].clear()
    with msv.demo["dialanine"] as seed, msv.MolSysView() as view:
        view.load(seed.molsys, selection=[2, 5, 10, 12])
        add_indexed_edges(
            view,
            geometry,
            radius=msv.pyunitwizard.quantity([0.01, 0.02], "nm"),
            color=[0xFF0000, 0x00FF00],
            chain_ids=["A", "B"],
            pocket_ids=[3, 7],
            tag="contacts",
        )
        geometry.refs[1]["model"]["id"] = "changed"
        options = _options(view)
        assert options["atom_pairs"] == [[0, 1], [3, 2]]
        assert options["source_atom_pairs"] == [[2, 5], [12, 10]]
        assert options["atom_index_space"] == "source"
        second = {"model": {"id": "B", "roles": ["acceptor", "donor"]}}
        assert options["entity_refs"] == [refs[0], second]
        with extract(view, selection=[0, 2, 3]) as subset:
            surviving = _options(subset)
            assert surviving["atom_pairs"] == [[2, 1]]
            assert surviving["source_atom_pairs"] == [[12, 10]]
            assert surviving["entity_refs"] == [second]
            assert surviving["coordinate_pairs"] == [[[20, 0, 0], [30, 0, 0]]]
            assert surviving["radii"] == pytest.approx([0.2])
            assert surviving["colors"] == [0x00FF00]
            assert surviving["pocket_ids"] == [7]
            assert surviving["chain_ids"] == ["B"]
            path = tmp_path / "contacts.msv"
            subset.save_session(path)
        with msv.load_session(path) as restored:
            assert _options(restored) == surviving
            with extract(restored, selection=[1, 2]) as again:
                assert _options(again)["atom_pairs"] == [[1, 0]]
                assert _options(again)["source_atom_pairs"] == [[12, 10]]
            with extract(restored, selection=[0, 1]) as empty:
                assert empty.export_state()["shapes"] == []
        assert _options(view) == options


def test_links_reject_missing_or_ambiguous_endpoints_before_registration():
    with msv.demo["dialanine"] as seed, msv.MolSysView() as view:
        view.load(seed.molsys, selection=[2, 5, 10, 12])
        for space, pairs, reason in (
            ("source", [[2, 5], [1, 2]], "Source atom 1 is missing"),
            (msv.MESH_LOCAL, [[0, 1]], "Unsupported atom_index_space"),
            (msv.VIEWER_LOCAL, [[0, 4]], "outside the displayed"),
        ):
            geometry = msv.IndexedEdgeGeometry((), pairs, space, "nm")
            with pytest.raises(ValueError, match=reason):
                add_indexed_edges(view, geometry, radius="0.02 nm")
        with pytest.raises(ValueError, match="Expected 2 entity_refs"):
            view.shapes.add_links(atom_pairs=[[0, 1], [2, 3]], entity_refs=[{"model": "A"}])
        assert view.export_state()["shapes"] == []
        view.load(seed.molsys, mode="add")
        with pytest.raises(ValueError, match="exactly one source"):
            view.shapes.add_links(atom_pairs=[[2, 5]], atom_index_space="source")
        view.shapes.add_links(atom_pairs=[[0, 5]], atom_index_space=msv.VIEWER_LOCAL)
        assert _options(view)["atom_pairs"] == [[0, 5]]


def test_live_edit_preserves_distinct_observations_of_the_same_pair():
    with msv.demo["dialanine"] as view:
        view.shapes.add_links(
            atom_pairs=[[0, 1], [5, 2], [5, 2]],
            atom_index_space="source",
            entity_refs=[{"model": name} for name in ("lost", "A", "B")],
            color=[0xFF0000, 0x00FF00, 0x0000FF],
        )
        remaining = list(range(1, view.molsys.get_n_atoms()))
        with extract(view, selection=remaining) as subset:
            view.apply_system_edit(subset.molsys, atom_index_map={old: old - 1 for old in remaining})
        result = _options(view)
        assert result["atom_pairs"] == [[4, 1], [4, 1]]
        assert result["source_atom_pairs"] == [[5, 2], [5, 2]]
        assert result["entity_refs"] == [{"model": "A"}, {"model": "B"}]
        assert result["colors"] == [0x00FF00, 0x0000FF]


def test_explicit_source_axes_and_direct_links_leave_legacy_calls_local():
    with msv.demo["dialanine"] as seed, msv.MolSysView() as view:
        view.load(seed.molsys, selection=[2, 5, 10, 12])
        view.shapes.add_links(atom_pairs=[[2, 5]], atom_index_space=msv.MOLECULAR_SYSTEM)
        refs = [{"model": ["B"]}]
        view.shapes.links.add_links(atom_pairs=[[2, 1]], entity_refs=refs)
        refs[0]["model"].clear()
        view.shapes.add_links(atom_pairs=[[1, 2]])
        declared, local, legacy = [s["options"] for s in view.export_state()["shapes"]]
        assert declared["source_atom_pairs"] == [[2, 5]]
        assert declared["atom_pairs"] == [[0, 1]]
        assert declared["atom_index_space"] == "molecular_system"
        assert local["entity_refs"] == [{"model": ["B"]}]
        assert local["atom_index_space"] == "viewer_local"
        assert local["source_atom_pairs"] == local["atom_pairs"] == [[2, 1]]
        assert legacy["atom_pairs"] == [[1, 2]]
        assert {"atom_index_space", "source_atom_pairs", "entity_refs"}.isdisjoint(legacy)


def test_invalid_identity_cannot_replace_existing_scene():
    with msv.demo["dialanine"] as view:
        view.shapes.add_links(atom_pairs=[[2, 5]], entity_refs=[{"model": "A"}], tag="saved")
        original = _options(view)
        for field, value, reason in (
            ("entity_refs", [], "Expected 1 entity_refs"),
            ("source_atom_pairs", [], "source_atom_pairs"),
            ("atom_index_space", "unknown", "atom_index_space"),
            ("atom_pairs", [[2, 200]], "outside the displayed"),
        ):
            state = view.export_state()
            state["shapes"][0]["options"][field] = value
            with pytest.raises(ValueError, match=reason):
                view.import_state(state, clear_first=True)
            assert _options(view) == original


@pytest.mark.parametrize("endpoint", [True, -1, 1.5, 2**53])
def test_indexed_link_endpoints_are_never_silently_coerced(endpoint):
    with pytest.raises(ValueError, match="integers"):
        msv.IndexedEdgeGeometry((), ((endpoint, 2),), "source", "nm")
    with msv.demo["dialanine"] as view, pytest.raises(ValueError, match="integers"):
        view.shapes.add_links(atom_pairs=[[endpoint, 2]], entity_refs=[{"model": "A"}])
