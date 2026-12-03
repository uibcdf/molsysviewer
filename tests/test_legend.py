from __future__ import annotations

from copy import deepcopy

import pytest

import molsysviewer as msv


class DummyView:
    def __init__(self):
        self.messages = []

    def _send(self, message):
        self.messages.append(message)


def test_set_legend_emits_items():
    from molsysviewer.scene import SceneManager

    view = DummyView()
    scene = SceneManager(view)

    scene.set_legend(
        [
            {"label": "pocket", "color": 0x0072B2},
            ("channel", 0xE69F00),  # tuple form
        ],
        position="bottom-left",
    )

    msg = view.messages[-1]
    assert msg["op"] == "set_legend"
    assert msg["options"]["position"] == "bottom-left"
    items = msg["options"]["items"]
    assert items == [
        {"label": "pocket", "color": 0x0072B2},
        {"label": "channel", "color": 0xE69F00},
    ]


def test_set_legend_empty_hides():
    from molsysviewer.scene import SceneManager

    view = DummyView()
    SceneManager(view).set_legend(None)
    msg = view.messages[-1]
    assert msg["op"] == "set_legend"
    assert msg["options"]["items"] == []


def test_legend_survives_session_and_old_state_respects_replace_or_merge(tmp_path):
    with msv.demo["dialanine"] as view:
        previous = view.export_state()
        view.scene.set_legend([("A ASN12", 0xD55E00), ("B ASN12", 0x0072B2)], position="bottom-left")
        expected = view.export_state()["legend"]
        path = tmp_path / "legend.msv"
        view.save_session(path)
    with msv.load_session(path) as view:
        assert view.export_state()["legend"] == expected
        view.import_state(previous, clear_first=False)
        assert view.export_state()["legend"] == expected
        damaged = {**previous, "legend": deepcopy(expected)}
        damaged["legend"]["items"][0]["color"] = -1
        with pytest.raises(ValueError, match="24-bit RGB"):
            view.import_state(damaged)
        assert view.export_state()["legend"] == expected
        view.import_state(previous)
        assert "legend" not in view.export_state()


def test_explicit_empty_legend_in_a_merge_clears_the_old_key():
    with msv.demo["dialanine"] as view:
        view.scene.set_legend()
        cleared = view.export_state()
        view.scene.set_legend([("site", 0x123456)])
        view.import_state(cleared, clear_first=False)
        assert view.export_state()["legend"]["items"] == []
