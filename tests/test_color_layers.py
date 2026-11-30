from __future__ import annotations

import json

import pytest
from molsysviewer._private.exceptions import ArgumentError
from molsysviewer.demo import demo


def _constant_values(view):
    return [0.0] * int(view.molsys.get_n_atoms())


def test_whole_set_color_replaces_only_the_base_layer():
    view = demo["dialanine"]
    region = view.regions.add(atom_indices=[0, 1], tag="A", skip_digestion=True)
    region.set_color("#112233")

    view.whole.set_color("red")

    n_atoms = int(view.molsys.get_n_atoms())
    assert view._atom_color_layers["whole"] == {  # noqa: SLF001
        atom_index: 0xFF0000 for atom_index in range(n_atoms)
    }
    assert view._atom_color_layers["A"] == {0: 0x112233, 1: 0x112233}  # noqa: SLF001
    assert view._atom_color_map[0] == 0x112233  # noqa: SLF001
    assert view._atom_color_map[2] == 0xFF0000  # noqa: SLF001


def test_region_set_color_works_without_an_own_representation():
    view = demo["dialanine"]
    region = view.regions.add(atom_indices=[0, 2], tag="base-only", skip_digestion=True)

    assert region.representation is None
    assert region.preset is None

    region.set_color([0, 255, 0])

    assert view._atom_color_layers["base-only"] == {0: 0x00FF00, 2: 0x00FF00}  # noqa: SLF001
    assert set(view._atom_color_layers["base-only"]) == {0, 2}  # noqa: SLF001
    assert region.representation is None
    assert region.preset is None


def test_set_color_rejects_invalid_color_at_the_public_boundary():
    view = demo["dialanine"]
    region = view.regions.add(atom_indices=[0, 1], tag="A", skip_digestion=True)

    with pytest.raises(ArgumentError):
        view.whole.set_color("not-a-color")
    with pytest.raises(ArgumentError):
        region.set_color([0xFF0000, 0x00FF00])


def test_region_color_layer_overrides_whole_only_on_region_atoms():
    view = demo["dialanine"]
    view.widget.send = lambda _msg: None  # type: ignore[attr-defined]
    n_atoms = int(view.molsys.get_n_atoms())

    view.whole.set_color_by_values(
        _constant_values(view),
        element="atom",
        palette=[0x111111, 0x111111],
        skip_digestion=True,
    )
    region = view.regions.add(atom_indices=[0, 1], tag="A", skip_digestion=True)
    region.set_color_by_values(
        [0.0, 0.0],
        element="atom",
        palette=[0x222222, 0x222222],
        replace=True,
        skip_digestion=True,
    )

    assert view._atom_color_layers["whole"][2] == 0x111111  # noqa: SLF001
    assert view._atom_color_layers["A"] == {0: 0x222222, 1: 0x222222}  # noqa: SLF001
    assert view._atom_color_map[0] == 0x222222  # noqa: SLF001
    assert view._atom_color_map[1] == 0x222222  # noqa: SLF001
    assert view._atom_color_map[2] == 0x111111  # noqa: SLF001
    assert set(view._atom_color_map) == set(range(n_atoms))  # noqa: SLF001


def test_region_scalar_colors_survive_html_export(tmp_path):
    with demo["dialanine"] as view:
        region = view.regions.add(atom_indices=[0, 2], tag="mapped-response")
        region.set_color_by_values([0.0, 1.0], palette=[0x112233, 0xDDEEFF])
        output = tmp_path / "mapped-response.html"
        view.export.html(str(output))

    marker = '<script id="molsysviewer-messages" type="application/json">'
    _, _, scene = output.read_text(encoding="utf-8").partition(marker)
    messages = json.loads(scene.split("</script>", 1)[0])
    assert {
        "op": "set_atom_colors",
        "atom_indices": [0, 2],
        "colors": [0x112233, 0xDDEEFF],
        "replace": True,
    } in messages


def test_region_reset_colors_reveals_whole_layer_underneath():
    view = demo["dialanine"]
    view.widget.send = lambda _msg: None  # type: ignore[attr-defined]

    view.whole.set_color_by_values(
        _constant_values(view),
        element="atom",
        palette=[0x111111, 0x111111],
        skip_digestion=True,
    )
    region = view.regions.add(atom_indices=[0, 1], tag="A", skip_digestion=True)
    region.set_color_by_values([0.0, 0.0], element="atom", palette=[0x222222, 0x222222], skip_digestion=True)

    region.reset_colors(skip_digestion=True)

    assert view._atom_color_layers["A"] == {}  # noqa: SLF001
    assert view._atom_color_map[0] == 0x111111  # noqa: SLF001
    assert view._atom_color_map[1] == 0x111111  # noqa: SLF001
    assert view._test_message_log[-1] == {  # noqa: SLF001
        "op": "set_atom_colors",
        "atom_indices": [0, 1],
        "colors": [0x111111, 0x111111],
        "replace": False,
    }


def test_whole_reset_colors_preserves_region_layer_and_delete_reveals_beneath():
    view = demo["dialanine"]
    view.widget.send = lambda _msg: None  # type: ignore[attr-defined]

    view.whole.set_color_by_values(
        _constant_values(view),
        element="atom",
        palette=[0x111111, 0x111111],
        skip_digestion=True,
    )
    region = view.regions.add(atom_indices=[0, 1], tag="A", skip_digestion=True)
    region.set_color_by_values([0.0, 0.0], element="atom", palette=[0x222222, 0x222222], skip_digestion=True)

    view.whole.reset_colors(skip_digestion=True)

    assert view._atom_color_layers["whole"] == {}  # noqa: SLF001
    assert view._atom_color_map == {0: 0x222222, 1: 0x222222}  # noqa: SLF001

    region.delete(skip_digestion=True)

    assert "A" not in view._atom_color_layers  # noqa: SLF001
    assert view._atom_color_map == {}  # noqa: SLF001
    assert view._test_message_log[-1] == {  # noqa: SLF001
        "op": "clear_atom_colors",
        "atom_indices": [0, 1],
    }


def test_overlapping_region_color_layers_follow_latest_order():
    view = demo["dialanine"]
    view.widget.send = lambda _msg: None  # type: ignore[attr-defined]

    a = view.regions.add(atom_indices=[0, 1], tag="A", skip_digestion=True)
    b = view.regions.add(atom_indices=[1, 2], tag="B", skip_digestion=True)

    a.set_color_by_values([0.0, 0.0], element="atom", palette=[0x111111, 0x111111], skip_digestion=True)
    b.set_color_by_values([0.0, 0.0], element="atom", palette=[0x222222, 0x222222], skip_digestion=True)
    assert view._atom_color_map[1] == 0x222222  # noqa: SLF001

    a.set_color_by_values([0.0, 0.0], element="atom", palette=[0x333333, 0x333333], replace=True, skip_digestion=True)
    assert a.order > b.order
    assert view._atom_color_map[1] == 0x333333  # noqa: SLF001


def test_region_raise_to_front_reorders_color_and_notifies_frontend():
    view = demo["dialanine"]
    view.widget.send = lambda _msg: None  # type: ignore[attr-defined]

    a = view.regions.add(atom_indices=[0, 1], tag="A", skip_digestion=True)
    b = view.regions.add(atom_indices=[1, 2], tag="B", skip_digestion=True)
    a.set_color_by_values([0.0, 0.0], element="atom", palette=[0x111111, 0x111111], skip_digestion=True)
    b.set_color_by_values([0.0, 0.0], element="atom", palette=[0x222222, 0x222222], skip_digestion=True)
    assert view._atom_color_map[1] == 0x222222  # noqa: SLF001

    a.raise_to_front(skip_digestion=True)

    assert a.order > b.order
    assert view._atom_color_map[1] == 0x111111  # noqa: SLF001
    assert view._test_message_log[-1] == {"op": "set_region_order", "tag": "A", "order": a.order}  # noqa: SLF001


def test_regions_manager_send_to_back_reorders_color_and_notifies_frontend():
    view = demo["dialanine"]
    view.widget.send = lambda _msg: None  # type: ignore[attr-defined]

    a = view.regions.add(atom_indices=[0, 1], tag="A", skip_digestion=True)
    b = view.regions.add(atom_indices=[1, 2], tag="B", skip_digestion=True)
    a.set_color_by_values([0.0, 0.0], element="atom", palette=[0x111111, 0x111111], skip_digestion=True)
    b.set_color_by_values([0.0, 0.0], element="atom", palette=[0x222222, 0x222222], skip_digestion=True)

    view.regions.send_to_back("B", skip_digestion=True)

    assert b.order < a.order
    assert view._atom_color_map[1] == 0x111111  # noqa: SLF001
    assert view._test_message_log[-1] == {"op": "set_region_order", "tag": "B", "order": b.order}  # noqa: SLF001


def test_region_rename_and_duplicate_preserve_color_layer_lifecycle():
    view = demo["dialanine"]
    view.widget.send = lambda _msg: None  # type: ignore[attr-defined]

    region = view.regions.add(atom_indices=[0, 1], tag="A", skip_digestion=True)
    region.set_color_by_values([0.0, 0.0], element="atom", palette=[0x111111, 0x111111], skip_digestion=True)

    region.rename("renamed", skip_digestion=True)
    duplicate = region.duplicate(tag="copy", skip_digestion=True)

    assert "A" not in view._atom_color_layers  # noqa: SLF001
    assert view._atom_color_layers["renamed"] == {0: 0x111111, 1: 0x111111}  # noqa: SLF001
    assert view._atom_color_layers["copy"] == {0: 0x111111, 1: 0x111111}  # noqa: SLF001
    assert duplicate.order > region.order
