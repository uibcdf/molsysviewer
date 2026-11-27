"""An add-on can track the exact site picked inside a batched glyph shape."""

import json
import os
import runpy
from copy import deepcopy
from pathlib import Path

import pytest

from molsysviewer import MolSysView, demo, load_session


def draw(view, keys=("saved:a", "saved:b"), *, skip_digestion=False):
    return view.shapes.add_interaction_sites(
        centers="[[-2,0,0],[2,0,0]] nm",
        kinds=["donor", "donor"],
        radii="0.45 nm",
        alphas=[1, 1],
        site_keys=keys,
        tag="sites",
        skip_digestion=skip_digestion,
    )


def projection(messages):
    return next(message["options"] for message in messages if message["op"] == "add_pharmacophore_features")


def event(options, index, **overrides):
    return {
        "event": "interaction_click",
        "kind": "shape",
        "tag": options["tag"],
        "atom_indices": [],
        "entity_ref": options["site_keys"][index],
        "site_pick": {**options["site_pick"], "index": index},
        **overrides,
    }


@pytest.mark.parametrize("factory", [MolSysView, lambda: demo["dialanine"]], ids=["empty", "loaded"])
def test_glyph_picks_preserve_keys_and_reject_old_renderers(factory):
    with factory() as view:
        received = []
        view.on_click(received.append)
        keys = ["saved:a", "saved:b"]
        shape = draw(view, keys)
        keys[0] = "mutated by producer"
        notebook = projection(view._build_embedded_runtime_snapshot())
        popup = projection(view.build_popup_scene_snapshot("canvas"))
        assert notebook == popup
        assert "site_pick" not in projection(view._build_static_export_snapshot())
        assert "site_pick" not in view.export_state()["shapes"][0]["options"]
        assert notebook["site_keys"] == ["saved:a", "saved:b"]
        assert notebook["site_pick"]["shape_reference"] == shape.reference

        for surface in (notebook, popup):
            for index in (0, 1):
                hit = event(surface, index)
                view._handle_frontend_event(hit)
                assert received[-1]["pick_status"] == "current"
                assert received[-1]["entity_ref"] == ("saved:a", "saved:b")[index]
                assert received[-1]["shape_reference"] == shape.reference
                assert "site_pick" not in received[-1]
                assert "site_pick" in hit

        view._handle_frontend_event(event(notebook, 0, entity_ref="saved:b"))
        assert received[-1]["pick_status"] == "invalid_site"
        assert "entity_ref" not in received[-1] and "tag" not in received[-1]
        hit = event(notebook, 0)
        hit["site_pick"]["index"] = 2
        view._handle_frontend_event(hit)
        assert received[-1]["pick_status"] == "invalid_site"
        assert "entity_ref" not in received[-1]

        shape.set_tag("renamed")
        view._handle_frontend_event(event(notebook, 0))
        assert received[-1]["tag"] == "renamed"
        shape.delete()
        view._handle_frontend_event(event(popup, 0))
        assert received[-1]["pick_status"] == "stale_shape"
        assert "entity_ref" not in received[-1] and "tag" not in received[-1]

        assert view.history.undo()
        restored = projection(view.build_popup_scene_snapshot("canvas"))
        assert restored["site_pick"]["shape_reference"] == shape.reference
        assert restored["site_pick"]["token"] != notebook["site_pick"]["token"]
        view._handle_frontend_event(event(notebook, 1))
        assert received[-1]["pick_status"] == "stale_shape"
        view._handle_frontend_event(event(restored, 1))
        assert received[-1]["entity_ref"] == "saved:b"

        view.shapes.resolve(shape.reference).set_tag("sites")
        view.shapes.delete("sites")
        replacement = draw(view)
        assert replacement.reference != shape.reference
        view._handle_frontend_event(event(notebook, 0))
        assert received[-1]["pick_status"] == "stale_shape"


def test_pick_keys_are_validated_before_creation_and_when_importing_state():
    with MolSysView() as view:
        state = view.export_state()
        for keys in (["one"], ["one", "one"], ["one", "  "], ["one", 1], "ab"):
            with pytest.raises(ValueError):
                draw(view, keys, skip_digestion=True)
            assert view.export_state() == state
            assert not view.history.can_undo()
        original = draw(view)
        saved = view.export_state()
        invalid = deepcopy(saved)
        invalid["shapes"][0]["options"]["site_keys"] = ["invalid"]
        with pytest.raises(ValueError, match="one site key"):
            view.import_state(invalid)
        assert view.shapes.resolve(original.reference) is original
        view.import_state(saved)
        assert view.shapes.resolve(original.reference) is None
        assert projection(view.build_popup_scene_snapshot("canvas"))["site_keys"] == ["saved:a", "saved:b"]


def test_session_recovers_site_keys_with_a_new_shape_reference(tmp_path):
    with demo["dialanine"] as view:
        shape = draw(view)
        original = projection(view.build_popup_scene_snapshot("canvas"))
        path = tmp_path / "keyed.msv"
        view.save_session(path)
        with load_session(path) as reopened:
            restored = projection(reopened.build_popup_scene_snapshot("canvas"))
            current = reopened.shapes.get("sites")
            assert current.reference != shape.reference
            assert restored["site_keys"] == original["site_keys"]
            received = []
            reopened.on_click(received.append)
            reopened._handle_frontend_event(event(original, 1))
            reopened._handle_frontend_event(event(restored, 1))
            assert [pick["pick_status"] for pick in received] == ["stale_shape", "current"]
            assert received[1]["entity_ref"] == "saved:b"
            assert received[1]["shape_reference"] == current.reference


@pytest.mark.jupyter_runtime
def test_live_glyph_picks(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live site pick receiving.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "jupyter-site-picks"
    assert runner(output, profile="site-picks") == 0, f"Private site pick diagnostics: {output}"
    observed = json.loads((output / "observations.json").read_text())
    assert observed == {"outcome": "passed", "site_pick_cases": 4}
