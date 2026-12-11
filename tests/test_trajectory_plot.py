import pytest
from molsysviewer._private.exceptions import ArgumentError

from molsysviewer import MolSysView, demo


@pytest.fixture
def molecular_plot():
    with demo["pentalanine"] as original, original.extract(structure_indices=[0, 8, 3]) as view:
        yield view


@pytest.mark.parametrize("method", ["show", "update"])
def test_plot_pixel_dimensions_keep_public_data_and_state(molecular_plot, tmp_path, method):
    view = molecular_plot
    getattr(view.trajectory_plot, method)([0.1, 0.2, 0.5], width=650, height=240, tag="pixel-control")
    record = view.trajectory_plot.records()[0]
    assert record["width"] == 650 and type(record["width"]) is int
    assert record["height"] == 240 and type(record["height"]) is int
    assert record["series"][0]["values"] == [0.1, 0.2, 0.5]
    path = tmp_path / "pixel-state.json"
    view.save_state(path)
    with demo["pentalanine"] as original, original.extract(structure_indices=[0, 8, 3]) as restored:
        restored.load_state(path)
        assert restored.trajectory_plot.records() == [record]


@pytest.mark.parametrize("method", ["show", "update"])
@pytest.mark.parametrize("dimension", ["width", "height"])
@pytest.mark.parametrize("value", [0, -1, True, 2.5, "650px", float("nan")])
def test_invalid_plot_pixel_dimensions_preserve_the_existing_card(molecular_plot, method, dimension, value):
    plot = molecular_plot.trajectory_plot
    plot.show([0.1, 0.2, 0.5], title="Keep this card")
    before = plot.records()
    with pytest.raises(ArgumentError):
        getattr(plot, method)([9, 9, 9], title="Must not replace", **{dimension: value})
    assert plot.records() == before


def _view_with_capture():
    view = MolSysView()
    sent: list = []
    view.widget.send = lambda msg, *a, **k: sent.append(msg)  # type: ignore[attr-defined]
    view._ready = True  # noqa: SLF001
    return view, sent


def test_show_sends_normalized_series_and_records_scene_look():
    view, sent = _view_with_capture()
    view.trajectory_plot.show({"rmsd": [0.1, 0.2, 0.3]}, y_label="RMSD (nm)", title="Run A")

    msg = sent[-1]
    assert msg["op"] == "set_trajectory_plot"
    opts = msg["options"]["cards"][0]
    assert opts["visible"] is True
    assert opts["n_frames"] == 3
    assert opts["series"] == [{"label": "rmsd", "values": [0.1, 0.2, 0.3]}]
    assert opts["y_label"] == "RMSD (nm)"
    assert opts["title"] == "Run A"
    # Recorded as part of the reproducible scene look (survives rebuild/export).
    assert "trajectory_plot" in view._scene_look  # noqa: SLF001


def test_show_accepts_multiple_series_as_list():
    view, sent = _view_with_capture()
    view.trajectory_plot.show([[0, 1, 2], [3, 4, 5]])
    series = sent[-1]["options"]["cards"][0]["series"]
    assert [s["label"] for s in series] == ["series 1", "series 2"]
    assert series[1]["values"] == [3.0, 4.0, 5.0]


def test_colors_by_cvd_safe_scheme_name():
    view, sent = _view_with_capture()
    view.trajectory_plot.show({"a": [1, 2], "b": [3, 4]}, colors="okabe_ito")
    series = sent[-1]["options"]["cards"][0]["series"]
    assert series[0]["color"] == 0xE69F00  # Okabe-Ito first colour
    assert series[1]["color"] == 0x56B4E9


@pytest.mark.parametrize("values", [[None, 1.0, None], [None, None, None]])
def test_gaps_keep_the_frame_axis_after_reopen(molecular_plot, tmp_path, values):
    from molsysviewer import load_session

    molecular_plot.trajectory_plot.show(values, x=[0, 8, 3], tag="source")
    session = tmp_path / "gaps.msv"
    molecular_plot.save_session(session)
    with load_session(session) as retrieved:
        record = retrieved.trajectory_plot.records()[0]
        assert record["series"][0]["values"] == values
        assert record["x"] == [0, 8, 3]


@pytest.mark.parametrize(
    "axis,value", [("x", None), ("x", float("nan")), ("series", float("inf")), ("series", float("nan"))]
)
def test_nonfinite_input_preserves_existing_plot(molecular_plot, axis, value):
    plot = molecular_plot.trajectory_plot
    plot.show([1, 2, 3])
    before = plot.records()
    args = {"series": [1, 2, 3], "x": [0, 1, 2]}
    args[axis][1] = value
    with pytest.raises(ArgumentError):
        plot.show(**args)
    assert plot.records() == before


def test_events_are_normalized_and_range_checked():
    view, sent = _view_with_capture()
    view.trajectory_plot.show([0, 1, 2, 3], events=[{"frame": 2, "label": "bind", "color": "red"}])
    assert sent[-1]["options"]["cards"][0]["events"] == [{"frame": 2, "label": "bind", "color": 0xFF0000}]

    with pytest.raises(ValueError):
        view.trajectory_plot.show([0, 1, 2, 3], events=[{"frame": 9}])


def test_series_length_mismatch_raises():
    view, _ = _view_with_capture()
    with pytest.raises(ValueError):
        view.trajectory_plot.show({"a": [0, 1, 2], "b": [0, 1]})


def test_clear_sends_hidden_state():
    view, sent = _view_with_capture()
    view.trajectory_plot.show([0, 1, 2])
    view.trajectory_plot.clear()
    assert sent[-1] == {"op": "set_trajectory_plot", "options": {"cards": []}}


def test_on_frame_change_callback_fires_and_unregisters():
    view = MolSysView()
    seen: list = []

    def cb(ev):
        seen.append(ev)

    view.on_frame_change(cb)
    view._handle_frontend_event({"event": "trajectory_frame_changed", "frame": 5, "is_playing": True})  # noqa: SLF001
    assert seen == [{"event": "frame_changed", "frame": 5, "is_playing": True}]

    view.off_frame_change(cb)
    view._handle_frontend_event({"event": "trajectory_frame_changed", "frame": 6, "is_playing": False})  # noqa: SLF001
    assert len(seen) == 1  # no further calls after unregister


def test_frame_change_callback_error_does_not_break_tracking():
    view = MolSysView()

    def boom(_ev):
        raise RuntimeError("bad callback")

    view.on_frame_change(boom)
    # Must not raise, and the frame index must still update.
    view._handle_frontend_event({"event": "trajectory_frame_changed", "frame": 4, "is_playing": False})  # noqa: SLF001
    assert view._current_structure_index == 4  # noqa: SLF001
