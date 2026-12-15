import molsysviewer._pyunitwizard  # noqa: F401 — configures puw
import pytest
import pyunitwizard as puw

from molsysviewer import MolSysView, demo, load_session

# Materialize the public view before importing the shape package.
# isort: split
from molsysviewer.shapes import PocketBlobs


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


def test_nonfinite_center_value_is_rejected_before_creating_a_layer():
    with MolSysView() as view:
        with pytest.raises(ValueError, match="values must be finite"):
            view.shapes.add_pocket_blob(
                centers=puw.quantity([[0, 0, 0]], "angstrom"),
                radii=puw.quantity([1], "angstrom"),
                values=[float("inf")],
            )
        assert not view.layers


def test_add_pocket_blob_message():
    view = DummyView()
    blobs = PocketBlobs(view)

    blobs.add_pocket_blob(
        centers=puw.quantity([(0, 0, 0), (1, 1, 1)], "nm"),
        radii=puw.quantity([1.0, 1.5], "nm"),
        radius_scale=1.1,
        resolution=0.5,
        iso_level=0.2,
        smoothing=1.2,
        values=[0.1, 0.9],
        color_map="viridis",
        alpha=0.4,
        tag="blob",
        name="demo",
    )

    assert view.messages == [
        {
            "op": "add_pocket_blob",
            "options": {
                "centers": [[0.0, 0.0, 0.0], [10.0, 10.0, 10.0]],
                "radii": [10.0, 15.0],
                "radius_scale": 1.1,
                "resolution": 0.5,
                "iso_level": 0.2,
                "smoothing": 1.2,
                "values": [0.1, 0.9],
                "color_map": "viridis",
                "alpha": 0.4,
                "tag": "blob",
                "layer_tag": "blob",
                "name": "demo",
            },
        }
    ]


def test_add_pocket_blob_wireframe_message():
    view = DummyView()
    blobs = PocketBlobs(view)

    blobs.add_pocket_blob(
        centers=puw.quantity([(0, 0, 0)], "nm"),
        radii=puw.quantity([1.0], "nm"),
        wireframe=True,
        wireframe_size=2.5,
        tag="wire",
    )

    options = view.messages[0]["options"]
    assert options["wireframe"] is True
    assert options["wireframe_size"] == 2.5


def test_add_pocket_blob_multi_iso_message():
    view = DummyView()
    blobs = PocketBlobs(view)

    blobs.add_pocket_blob(
        centers=puw.quantity([(0, 0, 0), (1, 1, 1)], "nm"),
        radii=puw.quantity([1.0, 1.5], "nm"),
        iso_levels=[0.08, 0.15],
        iso_colors=[0x44CCFF, 0x003366],
        iso_alphas=[0.35, 0.5],
        tag="multi-iso",
    )

    options = view.messages[0]["options"]
    assert options["iso_levels"] == [0.08, 0.15]
    assert options["iso_colors"] == [0x44CCFF, 0x003366]
    assert options["iso_alphas"] == [0.35, 0.5]
    assert "iso_level" not in options


def test_public_shapes_manager_accepts_pocket_blob_multi_iso_options():
    view = MolSysView()

    layer = view.shapes.add_pocket_blob(
        centers=puw.quantity([(0, 0, 0)], "nm"),
        radii=puw.quantity([1.0], "nm"),
        iso_levels=[0.08, 0.15],
        iso_colors=[0x44CCFF, 0x003366],
        iso_alphas=[0.35, 0.5],
        tag="multi-iso",
    )

    assert layer.tag == "multi-iso"


def test_pocket_style_edits_keep_logical_identity_and_survive_session(tmp_path):
    with demo["dialanine"] as view:
        with view.attributed_to("pocket-test"):
            shape = view.shapes.add_pocket_blob(
                centers=puw.quantity([[0, 0, 0]], "angstrom"),
                radii=puw.quantity([2.0], "angstrom"),
                iso_levels=[0.1, 0.2],
                iso_colors=[0x112233, 0x445566],
                iso_alphas=[0.3, 0.5],
                tag="pocket",
                layer_tag="cavities",
            )
        shape.hide()
        reference = shape.reference
        original = view.shapes.records()[0]["options"]
        with pytest.raises(ValueError, match="Expected 1 or 2 values"):
            shape.set_colors(["red", "blue", "green"])

        shape.set_colors(["#aa8844", "#336699"])
        assert view.shapes.resolve(reference) is shape
        assert view.shapes.records()[0]["options"]["iso_alphas"] == [0.3, 0.5]
        shape.set_alpha([0.15, 0.65])
        assert view.shapes.records()[0]["options"]["iso_alphas"] == [0.15, 0.65]
        assert shape.info()["alpha"] == 0.15
        shape.set_alpha(0.7)
        assert view.shapes.resolve(reference) is shape
        edited = view.shapes.records()[0]["options"]
        assert edited == {**original, "iso_colors": [0xAA8844, 0x336699], "alpha": 0.7, "iso_alphas": [0.7, 0.7]}
        assert (shape.owner, shape.layer_tag, shape.info()["visible"]) == ("pocket-test", "cavities", False)

        assert view.history.undo()
        assert view.shapes.resolve(reference) is view.shapes.get("pocket")
        assert view.shapes.records()[0]["options"]["iso_alphas"] == [0.15, 0.65]
        assert view.history.redo()
        assert view.shapes.resolve(reference) is view.shapes.get("pocket")
        path = tmp_path / "pocket.msv"
        view.save_session(path)
        with load_session(path) as restored:
            assert restored.shapes.records()[0]["options"] == edited
            assert not restored.shapes.get("pocket").info()["visible"]


@pytest.mark.parametrize(
    ("iso_options", "message"),
    [
        ({"iso_levels": []}, "iso_levels must not be empty"),
        ({"iso_level": 0.1, "iso_levels": [0.2]}, "cannot be used together"),
        ({"iso_levels": [0.1, 0.2], "iso_colors": [0xFF0000]}, "iso_colors must match"),
        ({"iso_levels": [0.1, 0.2], "iso_alphas": [0.5]}, "iso_alphas must match"),
    ],
)
def test_add_pocket_blob_rejects_inconsistent_multi_iso_options(iso_options, message):
    view = DummyView()
    blobs = PocketBlobs(view)

    with pytest.raises(ValueError, match=message):
        blobs.add_pocket_blob(
            centers=puw.quantity([(0, 0, 0)], "nm"),
            radii=puw.quantity([1.0], "nm"),
            **iso_options,
        )
    assert view.messages == []


def test_add_pocket_blob_validates_lengths():
    view = DummyView()
    blobs = PocketBlobs(view)

    try:
        blobs.add_pocket_blob(centers=puw.quantity([(0, 0, 0)], "nm"), radii=puw.quantity([1.0, 2.0], "nm"))
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError for mismatched lengths")


def test_add_scalar_isosurface_message():
    view = DummyView()
    blobs = PocketBlobs(view)

    blobs.add_scalar_isosurface(
        centers=puw.quantity([(0, 0, 0), (1, 1, 1)], "nm"),
        radii=puw.quantity([1.0, 1.5], "nm"),
        values=[0.2, 0.8],
        color_map="turbo",
        wireframe=True,
        tag="iso",
        name="generic iso",
    )

    assert view.messages[0]["op"] == "add_scalar_isosurface"
    options = view.messages[0]["options"]
    assert options["centers"] == [[0.0, 0.0, 0.0], [10.0, 10.0, 10.0]]
    assert options["radii"] == [10.0, 15.0]
    assert options["values"] == [0.2, 0.8]
    assert options["color_map"] == "turbo"
    assert options["wireframe"] is True
    assert options["tag"] == "iso"
    assert options["layer_tag"] == "iso"
    assert options["name"] == "generic iso"


def test_add_scalar_isosurface_multi_iso_message():
    view = DummyView()
    blobs = PocketBlobs(view)

    blobs.add_scalar_isosurface(
        centers=puw.quantity([(0, 0, 0)], "nm"),
        radii=puw.quantity([1.0], "nm"),
        iso_levels=[0.08, 0.15],
        iso_colors=[0x44CCFF, 0x003366],
        iso_alphas=[0.35, 0.5],
    )

    assert view.messages[0]["op"] == "add_scalar_isosurface"
    assert view.messages[0]["options"]["iso_levels"] == [0.08, 0.15]
    assert view.messages[0]["options"]["iso_colors"] == [0x44CCFF, 0x003366]
    assert view.messages[0]["options"]["iso_alphas"] == [0.35, 0.5]
