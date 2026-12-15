import pytest
from molsysviewer.shapes import PocketSurfaces

from molsysviewer import demo, load_session


class DummyView:
    def __init__(self) -> None:
        self.messages = []
        self._layers = {}
        self._layer_counter = 0

    def _send(self, message):
        self.messages.append(message)

    def _next_layer_tag(self):
        self._layer_counter += 1
        return f"shape-{self._layer_counter}"

    def _next_shape_tag(self):
        self._layer_counter += 1
        return f"shape-{self._layer_counter}"


def test_add_pocket_surface_basic_message():
    view = DummyView()
    pockets = PocketSurfaces(view)

    pockets.add_pocket_surface(atom_indices=[1, 2, 3], scalars=[0.1, 0.2, 0.3], alpha=0.5)

    assert view.messages == [
        {
            "op": "add_pocket_surface",
            "options": {
                "atom_indices": [1, 2, 3],
                "scalars": [0.1, 0.2, 0.3],
                "alpha": 0.5,
                "tag": "shape-1",
                "layer_tag": "shape-1",
            },
        }
    ]


def test_mouth_indices_override_clip():
    view = DummyView()
    pockets = PocketSurfaces(view)

    pockets.add_pocket_surface(
        atom_indices=[1, 2],
        mouth_atom_indices=[[4, 5], [6]],
        clip_plane={"point": [0, 0, 0], "normal": [0, 0, 1]},
    )

    # clip_plane is ignored when mouths are provided
    options = view.messages[0]["options"]
    assert "clip_plane" not in options
    assert options["mouth_atom_indices"] == [[4, 5], [6]]


def test_requires_atom_indices():
    view = DummyView()
    pockets = PocketSurfaces(view)
    with pytest.raises(ValueError):
        pockets.add_pocket_surface(atom_indices=[])


@pytest.mark.parametrize(
    ("options", "reason"),
    [
        ({"scalars": [0.2]}, "one finite"),
        ({"scalars": [0.2, float("nan")]}, "one finite"),
        ({"atom_indices": [4, 4], "scalars": [1, 2]}, "unique"),
        ({"iso_levels": []}, "empty"),
        ({"iso_levels": [0.2, 0.4], "iso_colors": [0]}, "iso_colors"),
        ({"iso_alphas": [0.25, 0.75]}, "iso_alphas"),
        ({"clip_plane": {"point": [1, 2, 3], "normal": [0, 0, 0]}}, "nonzero normal"),
    ],
)
def test_invalid_wall_does_not_create_a_layer(options, reason):
    with demo["dialanine"] as view:
        before = view.export_state()
        with pytest.raises(ValueError, match=reason):
            view.shapes.add_pocket_surface(**{"atom_indices": [4, 1], **options})
        assert view.export_state() == before


def test_wall_scalar_order_legend_and_atom_anchor_survive_session(tmp_path):
    path = tmp_path / "wall.msv"
    with demo["dialanine"] as view:
        view.shapes.add_pocket_surface(atom_indices=[8, 1], scalars=[-1, 1], color_map=[0x440154, 0xFDE725], tag="wall")
        view.annotations.add("Low", atom_indices=[8], tag="sample")
        view.scene.set_legend([("Low", 0x440154), ("High", 0xFDE725)])
        before = view.export_state()
        view.save_session(path)
    with load_session(path) as view:
        after = view.export_state()
        for key in ("sources", "annotations", "legend", "shapes"):
            assert after[key] == before[key]
        options = after["shapes"][0]["options"]
        assert options["atom_indices"] == [8, 1]
        assert options["scalars"] == [-1, 1]
        assert after["annotations"][0]["anchor"]["indices"] == [8]


def test_edit_wall_levels_retains_mapping_and_hidden_layer_through_history_and_session(tmp_path):
    with demo["dialanine"] as view:
        with view.attributed_to("pocket-test"), view.shapes.derived_from([0]):
            wall = view.shapes.add_pocket_surface(
                atom_indices=[8, 1, 4],
                scalars=[-1, 1, 0],
                color_map="viridis",
                mouth_atom_indices=[[8, 4], [1]],
                iso_levels=[0.25, 0.5],
                iso_alphas=[0.45, 0.6],
                tag="wall",
                layer_tag="channel",
            )
        wall.hide()
        reference = wall.reference
        before = view.export_state()["shapes"][0]
        view.history.clear()
        for invalid in ([0.5, -0.2], [0.3, float("nan")], [0.1, 0.2, 0.3]):
            with pytest.raises(ValueError):
                wall.set_alpha(invalid)
        with pytest.raises(ValueError, match="Expected 1 or 2"):
            wall.set_colors(["red", "blue", "green"])
        assert view.export_state()["shapes"][0] == before
        wall.set_colors(["#ffcc00", "#1166aa"])
        wall.set_alpha([0.2, 0.8])
        edited = view.export_state()["shapes"][0]
        assert edited["options"] == {
            **before["options"],
            "iso_colors": [0xFFCC00, 0x1166AA],
            "alpha": 0.2,
            "iso_alphas": [0.2, 0.8],
        }
        assert view.shapes.resolve(reference) is wall
        assert (wall.owner, wall.layer_tag, wall.info()["visible"]) == ("pocket-test", "channel", False)
        wall.set_alpha(0.35)
        assert view.shapes.records()[0]["options"]["iso_alphas"] == [0.35, 0.35]
        assert view.history.undo() and view.export_state()["shapes"][0] == edited
        assert view.history.undo() and view.history.undo()
        assert view.export_state()["shapes"][0] == before
        assert view.history.redo() and view.history.redo()
        assert view.shapes.resolve(reference) is view.shapes.get("wall")
        path = tmp_path / "styled-wall.msv"
        view.save_session(path)
    with load_session(path) as restored:
        assert restored.export_state()["shapes"][0] == edited
        assert not restored.shapes.get("wall").info()["visible"]


def test_extract_keeps_scores_and_annotations_bound_to_surviving_atoms(tmp_path):
    path = tmp_path / "subset.msv"
    with demo["dialanine"] as view:
        view.shapes.add_pocket_surface(
            atom_indices=[8, 4, 1], scalars=[-1, 0, 1], mouth_atom_indices=[[4], [1, 8]], tag="wall"
        )
        view.annotations.add("Low", atom_indices=[8], tag="sample")
        with view.extract(selection=[1, 8]) as subset:
            state = subset.export_state()
            options = state["shapes"][0]["options"]
            assert options["atom_indices"] == [1, 0]
            assert options["scalars"] == [-1, 1]
            assert options["mouth_atom_indices"] == [[0, 1]]
            assert state["annotations"][0]["anchor"]["indices"] == [1]
            subset.save_session(path)
        assert view.export_state()["shapes"][0]["options"]["scalars"] == [-1, 0, 1]
    with load_session(path) as restored:
        assert restored.export_state()["shapes"] == state["shapes"]
