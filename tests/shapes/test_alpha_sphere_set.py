import molsysviewer._pyunitwizard  # noqa: F401 — configures puw
import pyunitwizard as puw
from molsysviewer.shapes import SphereShapes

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


def test_add_set_alpha_spheres_message():
    view = DummyView()
    spheres = SphereShapes(view)

    centers = puw.quantity([(0, 0, 0), (1, 1, 1)], "nm")
    radii = puw.quantity([1.0, 1.5], "nm")
    atom_centers = puw.quantity([(2, 2, 2)], "nm")

    spheres.add_set_alpha_spheres(
        centers=centers,
        radii=radii,
        atom_centers=atom_centers,
        atom_radius=puw.quantity(0.8, "nm"),
        color_alpha_spheres=0x111111,
        color_atoms=0x222222,
        alpha_alpha_spheres=0.2,
        alpha_atoms=0.6,
        tag="group-1",
    )

    assert view.messages == [
        {
            "op": "add_alpha_sphere_set",
            "options": {
                "alpha_spheres": {
                    "centers": [[0.0, 0.0, 0.0], [10.0, 10.0, 10.0]],
                    "radii": [10.0, 15.0],
                    "color": 0x111111,
                    "alpha": 0.2,
                },
                "atom_spheres": {
                    "centers": [[20.0, 20.0, 20.0]],
                    "radius": 8.0,
                    "color": 0x222222,
                    "alpha": 0.6,
                },
                "tag": "group-1",
                "layer_tag": "group-1",
            },
        }
    ]


def test_add_set_alpha_spheres_requires_matching_lengths():
    view = DummyView()
    spheres = SphereShapes(view)
    try:
        spheres.add_set_alpha_spheres(
            centers=puw.quantity([(0, 0, 0)], "nm"),
            radii=puw.quantity([1.0, 2.0], "nm"),
        )
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError for mismatched lengths")


def test_edit_supporting_spheres_preserves_contact_spheres(tmp_path):
    with demo["dialanine"] as view:
        shape = view.shapes.add_set_alpha_spheres(
            centers=puw.quantity([[0, 0, 0]], "angstrom"),
            radii=puw.quantity([2.0], "angstrom"),
            atom_centers=puw.quantity([[3, 0, 0]], "angstrom"),
            color_atoms=0x556677,
            alpha_atoms=0.6,
            tag="support",
            layer_tag="support-overlay",
        )
        before = view.shapes.records()[0]["options"]
        assert before["layer_tag"] == "support-overlay"
        original = view.export_state()
        view.save_session(tmp_path / "before.msv")
        with load_session(tmp_path / "before.msv") as restored:
            assert restored.export_state() == original
        shape.set_colors("#113355")
        assert view.shapes.resolve(shape.reference) is shape
        shape.set_alpha(0.0)
        assert view.shapes.resolve(shape.reference) is shape
        after = {
            **before,
            "alpha_spheres": {**before["alpha_spheres"], "color": 0x113355, "alpha": 0.0},
        }
        assert view.shapes.records()[0]["options"] == after
        assert (shape.info()["color"], shape.info()["alpha"]) == ("#113355", 0.0)

        reference = shape.reference
        assert view.history.undo()
        assert view.shapes.resolve(reference) is view.shapes.get("support")
        assert view.shapes.records()[0]["options"]["alpha_spheres"]["alpha"] == before["alpha_spheres"]["alpha"]
        assert view.history.redo()
        redone = view.shapes.records()[0]["options"]
        assert redone == after
        assert view.shapes.get("support").layer_tag == "support-overlay"

        path = tmp_path / "support.msv"
        view.save_session(path)
        with load_session(path) as restored:
            recovered = restored.shapes.records()[0]["options"]
            assert recovered == after
            assert restored.shapes.get("support").layer_tag == "support-overlay"
