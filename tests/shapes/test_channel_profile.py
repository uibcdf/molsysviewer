"""A station keeps its input identity independently of the rendering style."""

from copy import deepcopy

import pytest

from molsysviewer import demo, load_session
from molsysviewer import pyunitwizard as puw


def _path():
    return dict(
        centers=puw.quantity([[0, 0, 0], [0.4, 0, 0], [0.8, 0, 0], [1.2, 0, 0]], "nm"),
        radii=puw.quantity([2, 0.5, 2, 1], "angstrom"),
        entity_refs=[{"station": i, "path": "A"} for i in (7, 4, 9, 1)],
    )


@pytest.mark.parametrize("style", ["smooth", "segments", "rings", "surface"])
def test_channel_station_order_survives_edits_and_session(tmp_path, style):
    with demo["dialanine"] as view:
        path = _path()
        refs = deepcopy(path["entity_refs"])
        shape = view.shapes.add_channel_tube(
            **path, tube_style=style, color_by="radius", palette=["red", "blue"], smoothing_subdivisions=2, tag="path"
        )
        path["entity_refs"][0]["station"] = -1
        before = view.export_state()
        options = before["shapes"][0]["options"]
        assert options["entity_refs"] == refs
        assert options["centers"][-1] == [12, 0, 0]
        assert options["radii"] == [2, 0.5, 2, 1]
        assert options["tube_style"] == style and options["color_by"] == "radius"
        with pytest.raises(ValueError):
            shape.set_radii(puw.quantity([1, -1, 2, 3], "angstrom"))
        with pytest.raises(ValueError):
            shape.set_coordinates(puw.quantity([[0, 0, 0], [1, 2, 3]], "angstrom"))
        assert view.export_state() == before
        shape.set_colors(["#1166aa", "#ff2244", "#1166aa", "#4488aa"])
        assert view.history.undo()
        assert view.export_state() == before
        assert view.history.redo()
        view.save_session(tmp_path / "channel.msv")
        saved = view.export_state()
    with load_session(tmp_path / "channel.msv") as restored:
        assert restored.export_state() == saved
        message = next(m for m in restored._build_export_messages() if m["op"] == "add_channel_tube")
        assert message["options"]["entity_refs"] == refs
        assert message["options"]["colors"][1] == 0xFF2244
        damaged = deepcopy(saved)
        damaged["shapes"][0]["options"]["entity_refs"].pop()
        with pytest.raises(ValueError, match="entity_refs"):
            restored.import_state(damaged)
        assert restored.export_state() == saved


def test_rings_and_mouth_keep_distinct_references(tmp_path):
    with demo["dialanine"] as view:
        view.shapes.add_rings(**_path(), normals=[[1, 0, 0]] * 4, tag="rings")
        view.shapes.add_triangle_faces(
            atom_triplets=[[8, 1, 4], [4, 1, 2]],
            entity_refs=[{"mouth": 1, "face": 19}, {"mouth": 1, "face": 2}],
            draw_edges=True,
            tag="mouth",
        )
        view.save_session(tmp_path / "mouth.msv")
    with load_session(tmp_path / "mouth.msv") as restored:
        rings, mouth = restored.export_state()["shapes"]
        assert rings["options"]["entity_refs"] == _path()["entity_refs"]
        assert mouth["options"]["entity_refs"][1] == {"mouth": 1, "face": 2}
        assert mouth["options"]["atom_triplets"][1] == [4, 1, 2]


def test_invalid_geometry_or_identity_never_registers_a_partial_shape():
    with demo["dialanine"] as view:
        before = view.export_state()
        path = _path()
        for key, value in (
            ("entity_refs", [{"station": 7}]),
            ("entity_refs", [{"id": float("nan")}] * 4),
            ("centers", puw.quantity([[0, 0, 0]] * 4, "angstrom")),
            ("structure_centers", puw.quantity([[[0, 0, 0], [1, 0, 0]]], "angstrom")),
            ("radii", puw.quantity([2, float("inf"), 2, 1], "angstrom")),
        ):
            with pytest.raises(ValueError):
                view.shapes.add_channel_tube(**{**path, key: value}, tag="bad")
        with pytest.raises(ValueError, match="nonzero normal"):
            view.shapes.add_rings(**path, normals=[[0, 0, 0]] * 4, tag="bad")
        assert view.export_state() == before


def test_coincident_stations_keep_both_identities_across_recovery(tmp_path):
    # Distinct tetrahedra can have the same center and clearance.
    path = _path()
    path["centers"] = puw.quantity([[0, 0, 0], [4, 0, 0], [4, 0, 0], [4, 5, 0]], "angstrom")
    with demo["dialanine"] as view:
        with pytest.raises(ValueError, match="same radius"):
            view.shapes.add_channel_tube(**path)
        path["radii"] = puw.quantity([2, 0.5, 0.5, 1], "angstrom")
        view.shapes.add_channel_tube(**path)
        view.save_session(tmp_path / "coincident.msv")
    with load_session(tmp_path / "coincident.msv") as view:
        (shape,) = view.export_state()["shapes"]
        assert shape["options"]["entity_refs"] == path["entity_refs"]
        first, second = shape["options"]["centers"][1:3]
        assert first == second
        assert first == pytest.approx([4, 0, 0])


def test_channel_adapter_carries_station_refs_to_the_displayed_profile():
    from molsysviewer import SphereGeometry, shape_adapters

    path = _path()
    geometry = SphereGeometry(
        centers=((0, 0, 0), (0.4, 0, 0), (0.8, 0, 0), (1.2, 0, 0)),
        radii=(0.2, 0.05, 0.2, 0.1),
        unit="nm",
        refs=tuple(path["entity_refs"]),
    )
    with demo["dialanine"] as view:
        shape_adapters.add_channel_tube(view, geometry, tube_style="rings")
        geometry.refs[1]["station"] = 100
        options = view.export_state()["shapes"][0]["options"]
        assert options["entity_refs"][1] == {"path": "A", "station": 4}
        assert options["radii"] == [2, 0.5, 2, 1]


def test_mouth_extraction_keeps_only_whole_faces_and_their_input_rows(tmp_path):
    with demo["dialanine"] as view:
        view.shapes.add_triangle_faces(
            atom_triplets=[[8, 1, 4], [4, 1, 2]],
            colors=[0x1166AA, 0xFF2244],
            labels=["outer", "inner"],
            alphas=[0.6, 0.4],
            entity_refs=[{"face": 19}, {"face": 2}],
            tag="mouth",
        )
        with view.extract(selection=[1, 2, 4]) as subset:
            options = subset.export_state()["shapes"][0]["options"]
            assert options["atom_triplets"] == [[2, 0, 1]]
            assert options["colors"] == [0xFF2244]
            assert options["labels"] == ["inner"]
            assert options["alphas"] == [0.4]
            assert options["entity_refs"] == [{"face": 2}]
            subset.save_session(tmp_path / "subset.msv")
        assert len(view.export_state()["shapes"][0]["options"]["atom_triplets"]) == 2
    with load_session(tmp_path / "subset.msv") as restored:
        assert restored.export_state()["shapes"][0]["options"] == options
        with restored.extract(selection=[0, 1]) as empty:
            assert empty.export_state()["shapes"] == []
