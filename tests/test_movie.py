"""Unit tests for MovieManager (Phase 1 — Python data model).

These tests exercise the timeline construction, serialization, and
convenience builders without requiring a live viewer or JS runtime.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from contextlib import ExitStack

import pytest
from molsysviewer.viewer.movie import _MOLSYSMOVIE_VERSION

import molsysviewer as msv


@pytest.fixture
def sent_messages():
    return []


@pytest.fixture
def make_movie(sent_messages):
    """Use the real project lifecycle and record only outgoing widget messages."""
    with ExitStack() as stack:

        def create(n_structures=None, camera_snapshot=None):
            if n_structures is None:
                view = stack.enter_context(msv.View())
            else:
                source = stack.enter_context(msv.demo["pentalanine"])
                view = stack.enter_context(msv.new_view(source.molsys, structure_indices=list(range(n_structures))))
            view.camera.set_snapshot(camera_snapshot or SNAP_A)
            view.widget.send = sent_messages.append
            view._ready = True
            return view.movie

        yield create


SNAP_A = {"position": [10.0, 0.0, 0.0], "target": [0.0, 0.0, 0.0], "up": [0.0, 1.0, 0.0]}
SNAP_B = {"position": [0.0, 10.0, 0.0], "target": [0.0, 0.0, 0.0], "up": [0.0, 0.0, 1.0]}


# ── add_keyframe ───────────────────────────────────────────────────────────────


def test_add_keyframe_basic(make_movie):
    m = make_movie()
    m.add_keyframe(0.0, camera=SNAP_A)
    m.add_keyframe(3000.0, camera=SNAP_B)

    assert len(m.keyframes) == 2
    assert m.keyframes[0]["time_ms"] == 0.0
    assert m.keyframes[1]["time_ms"] == 3000.0
    assert m.keyframes[0]["camera"]["position"] == [10.0, 0.0, 0.0]


def test_add_keyframe_structure_index(make_movie):
    m = make_movie()
    m.add_keyframe(0.0, structure_index=0)
    m.add_keyframe(5000.0, structure_index=9)

    assert m.keyframes[0]["structure_index"] == 0
    assert m.keyframes[1]["structure_index"] == 9


def test_add_keyframe_layer_visibility(make_movie):
    m = make_movie()
    m.add_keyframe(0.0, layer_visibility={"pocket": True, "solvent": False})

    lv = m.keyframes[0]["layer_visibility"]
    assert lv["pocket"] is True
    assert lv["solvent"] is False


def test_add_keyframe_easing_stored(make_movie):
    m = make_movie()
    m.add_keyframe(0.0)
    m.add_keyframe(1000.0, easing="ease-in-out")

    assert m.keyframes[1]["easing"] == "ease-in-out"


def test_add_keyframe_invalid_easing(make_movie):
    m = make_movie()
    with pytest.raises(ValueError, match="easing"):
        m.add_keyframe(0.0, easing="bounce")


def test_add_keyframe_non_increasing_time(make_movie):
    m = make_movie()
    m.add_keyframe(0.0)
    m.add_keyframe(1000.0)
    with pytest.raises(ValueError, match="strictly greater"):
        m.add_keyframe(500.0)


def test_add_keyframe_equal_time_rejected(make_movie):
    m = make_movie()
    m.add_keyframe(0.0)
    with pytest.raises(ValueError, match="strictly greater"):
        m.add_keyframe(0.0)


def test_add_keyframe_invalid_camera_missing_key(make_movie):
    m = make_movie()
    with pytest.raises(ValueError, match="missing required key"):
        m.add_keyframe(0.0, camera={"position": [0, 0, 0], "target": [1, 0, 0]})


def test_add_keyframe_no_fields_is_valid(make_movie):
    m = make_movie()
    m.add_keyframe(0.0)
    assert m.keyframes[0] == {"time_ms": 0.0, "easing": "linear"}


# ── add_visibility_transition ──────────────────────────────────────────────────


def test_visibility_transition_inserts_new_keyframe(make_movie):
    m = make_movie()
    m.add_keyframe(0.0)
    m.add_keyframe(5000.0)
    m.add_visibility_transition("pocket", True, at_time_ms=2500.0)

    times = [kf["time_ms"] for kf in m.keyframes]
    assert 2500.0 in times
    middle = next(kf for kf in m.keyframes if kf["time_ms"] == 2500.0)
    assert middle["layer_visibility"]["pocket"] is True


def test_visibility_transition_merges_into_existing_keyframe(make_movie):
    m = make_movie()
    m.add_keyframe(0.0, layer_visibility={"A": True})
    m.add_visibility_transition("B", False, at_time_ms=0.0)

    lv = m.keyframes[0]["layer_visibility"]
    assert lv["A"] is True
    assert lv["B"] is False
    assert len(m.keyframes) == 1  # no new keyframe added


def test_visibility_transition_sorted_insertion(make_movie):
    m = make_movie()
    m.add_keyframe(0.0)
    m.add_keyframe(4000.0)
    m.add_visibility_transition("X", True, at_time_ms=1000.0)
    m.add_visibility_transition("Y", True, at_time_ms=3000.0)

    times = [kf["time_ms"] for kf in m.keyframes]
    assert times == sorted(times)


# ── clear / duration_ms ────────────────────────────────────────────────────────


def test_clear_resets_timeline(make_movie):
    m = make_movie()
    m.add_keyframe(0.0)
    m.add_keyframe(3000.0)
    m.clear()

    assert m.keyframes == []
    assert m.duration_ms == 0.0


def test_duration_ms_empty(make_movie):
    m = make_movie()
    assert m.duration_ms == 0.0


def test_duration_ms_reflects_last_keyframe(make_movie):
    m = make_movie()
    m.add_keyframe(0.0)
    m.add_keyframe(7500.0)
    assert m.duration_ms == 7500.0


# ── info ───────────────────────────────────────────────────────────────────────


def test_info_empty(make_movie):
    m = make_movie()
    i = m.info()
    assert i["n_keyframes"] == 0
    assert i["duration_ms"] == 0.0
    assert i["has_camera"] is False
    assert i["has_structure_sweep"] is False
    assert i["has_visibility_transitions"] is False


def test_info_populated(make_movie):
    m = make_movie()
    m.add_keyframe(0.0, camera=SNAP_A, structure_index=0)
    m.add_keyframe(5000.0, camera=SNAP_B, structure_index=9, layer_visibility={"pocket": True})
    i = m.info()
    assert i["n_keyframes"] == 2
    assert i["duration_ms"] == 5000.0
    assert i["has_camera"] is True
    assert i["has_structure_sweep"] is True
    assert i["has_visibility_transitions"] is True


# ── serialization ──────────────────────────────────────────────────────────────


def test_to_dict_round_trip(make_movie):
    m = make_movie()
    m.add_keyframe(0.0, camera=SNAP_A, structure_index=0)
    m.add_keyframe(5000.0, camera=SNAP_B, layer_visibility={"X": False})
    data = m.to_dict()

    assert data["molsysmovie_version"] == _MOLSYSMOVIE_VERSION
    assert len(data["keyframes"]) == 2

    m2 = make_movie()
    m2.from_dict(data)
    assert m2.keyframes == m.keyframes


def test_from_dict_wrong_version(make_movie):
    m = make_movie()
    with pytest.raises(ValueError, match="molsysmovie_version"):
        m.from_dict({"molsysmovie_version": 99, "keyframes": []})


def test_from_dict_missing_time_ms(make_movie):
    m = make_movie()
    with pytest.raises(ValueError, match="missing 'time_ms'"):
        m.from_dict(
            {
                "molsysmovie_version": _MOLSYSMOVIE_VERSION,
                "keyframes": [{"easing": "linear"}],
            }
        )


def test_from_dict_non_increasing_times(make_movie):
    m = make_movie()
    with pytest.raises(ValueError, match="strictly greater"):
        m.from_dict(
            {
                "molsysmovie_version": _MOLSYSMOVIE_VERSION,
                "keyframes": [
                    {"time_ms": 0.0, "easing": "linear"},
                    {"time_ms": 0.0, "easing": "linear"},
                ],
            }
        )


def test_save_and_load(tmp_path, make_movie):
    m = make_movie()
    m.add_keyframe(0.0, camera=SNAP_A)
    m.add_keyframe(3000.0, camera=SNAP_B, structure_index=5)
    path = tmp_path / "timeline.json"
    m.save(path)

    assert path.exists()
    raw = json.loads(path.read_text())
    assert raw["molsysmovie_version"] == _MOLSYSMOVIE_VERSION

    m2 = make_movie()
    m2.load(path)
    assert m2.keyframes == m.keyframes


def test_to_dict_is_json_serializable(make_movie):
    m = make_movie()
    m.add_keyframe(0.0, camera=SNAP_A, structure_index=0, layer_visibility={"r": True})
    m.add_keyframe(2000.0, camera=SNAP_B)
    # Should not raise
    json.dumps(m.to_dict())


# ── add_camera_orbit ───────────────────────────────────────────────────────────


def test_add_camera_orbit_produces_keyframes(make_movie):
    m = make_movie()
    m.add_camera_orbit(duration_ms=5000.0, n_turns=1, n_keyframes=36)

    # total_kf = 36 * 1 + 1 = 37
    assert len(m.keyframes) == 37
    assert m.duration_ms == 5000.0


def test_add_camera_orbit_first_last_positions_close(make_movie):
    """A full orbit should return to (approximately) the starting position."""
    snap = {
        "position": [10.0, 0.0, 0.0],
        "target": [0.0, 0.0, 0.0],
        "up": [0.0, 1.0, 0.0],
    }
    m = make_movie(camera_snapshot=snap)
    m.add_camera_orbit(duration_ms=5000.0, n_turns=1, n_keyframes=36)

    first_pos = m.keyframes[0]["camera"]["position"]
    last_pos = m.keyframes[-1]["camera"]["position"]
    dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(first_pos, last_pos)))
    assert dist < 1e-6


def test_add_camera_orbit_constant_radius(make_movie):
    snap = {
        "position": [10.0, 0.0, 0.0],
        "target": [0.0, 0.0, 0.0],
        "up": [0.0, 1.0, 0.0],
    }
    m = make_movie(camera_snapshot=snap)
    m.add_camera_orbit(duration_ms=5000.0, n_turns=1, n_keyframes=12)

    radii = [
        math.sqrt(sum((p - t) ** 2 for p, t in zip(kf["camera"]["position"], kf["camera"]["target"])))
        for kf in m.keyframes
    ]
    assert all(abs(r - radii[0]) < 1e-9 for r in radii)


def test_add_camera_orbit_appends_after_existing(make_movie):
    m = make_movie()
    m.add_keyframe(0.0, camera=SNAP_A)
    m.add_camera_orbit(duration_ms=3000.0, n_turns=1, n_keyframes=6)

    # First orbit keyframe merges camera into the existing t=0 keyframe
    assert m.keyframes[0]["time_ms"] == 0.0
    # Last keyframe at t=3000
    assert m.keyframes[-1]["time_ms"] == pytest.approx(3000.0)


def test_add_camera_orbit_invalid_easing(make_movie):
    m = make_movie()
    with pytest.raises(ValueError, match="easing"):
        m.add_camera_orbit(easing="wobble")


# ── add_structure_sweep ────────────────────────────────────────────────────────


def test_add_structure_sweep_basic(make_movie):
    m = make_movie(n_structures=10)
    m.add_structure_sweep(from_index=0, to_index=9, duration_ms=5000.0)

    assert len(m.keyframes) == 10
    assert m.keyframes[0]["structure_index"] == 0
    assert m.keyframes[-1]["structure_index"] == 9
    assert m.duration_ms == pytest.approx(5000.0)


def test_add_structure_sweep_uses_player_n_structures(make_movie):
    m = make_movie(n_structures=5)
    m.add_structure_sweep(duration_ms=2000.0)

    indices = [kf["structure_index"] for kf in m.keyframes]
    assert indices == [0, 1, 2, 3, 4]


def test_add_structure_sweep_end_time_ms(make_movie):
    m = make_movie()
    m.add_keyframe(0.0)
    m.add_structure_sweep(
        from_index=0,
        to_index=4,
        start_time_ms=1000.0,
        end_time_ms=6000.0,
    )
    last = m.keyframes[-1]
    assert last["time_ms"] == pytest.approx(6000.0)
    assert last["structure_index"] == 4


def test_add_structure_sweep_from_gt_to_raises(make_movie):
    m = make_movie()
    with pytest.raises(ValueError, match="from_index"):
        m.add_structure_sweep(from_index=5, to_index=2, duration_ms=1000.0)


def test_add_structure_sweep_negative_duration_raises(make_movie):
    m = make_movie()
    with pytest.raises(ValueError, match="positive"):
        m.add_structure_sweep(from_index=0, to_index=4, duration_ms=-100.0)


def test_add_structure_sweep_both_duration_and_end_raises(make_movie):
    m = make_movie()
    with pytest.raises(ValueError, match="not both"):
        m.add_structure_sweep(
            from_index=0,
            to_index=4,
            duration_ms=1000.0,
            end_time_ms=2000.0,
        )


def test_add_structure_sweep_neither_duration_nor_end_raises(make_movie):
    m = make_movie()
    with pytest.raises(ValueError, match="duration_ms or end_time_ms"):
        m.add_structure_sweep(from_index=0, to_index=4)


# ── play / stop ────────────────────────────────────────────────────────────────


def test_play_sends_message(make_movie, sent_messages):
    m = make_movie()
    m.add_keyframe(0.0, camera=SNAP_A)
    m.add_keyframe(3000.0, camera=SNAP_B)
    m.play()
    msgs = sent_messages
    assert len(msgs) == 1
    assert msgs[0]["op"] == "play_movie"
    assert len(msgs[0]["keyframes"]) == 2
    assert msgs[0]["loop"] is False


def test_play_loop_flag(make_movie, sent_messages):
    m = make_movie()
    m.add_keyframe(0.0)
    m.add_keyframe(1000.0)
    m.play(loop=True)
    assert sent_messages[-1]["loop"] is True


def test_play_start_time_ms(make_movie, sent_messages):
    m = make_movie()
    m.add_keyframe(0.0, camera=SNAP_A)
    m.add_keyframe(3000.0, camera=SNAP_B)

    # 1. Default value check
    m.play()
    assert sent_messages[-1]["start_time_ms"] == 0.0

    # 2. Explicit valid value
    m.play(start_time_ms=1500.0)
    assert sent_messages[-1]["start_time_ms"] == 1500.0

    # 3. Explicit valid boundary value
    m.play(start_time_ms=3000.0)
    assert sent_messages[-1]["start_time_ms"] == 3000.0

    # 4. Negative value raises ValueError
    with pytest.raises(ValueError, match="must be positive or zero"):
        m.play(start_time_ms=-10.0)

    # 5. Exceeding duration raises ValueError
    with pytest.raises(ValueError, match="cannot be greater than movie duration"):
        m.play(start_time_ms=3001.0)


def test_play_requires_two_keyframes(make_movie):
    m = make_movie()
    with pytest.raises(ValueError):
        m.play()
    m.add_keyframe(0.0)
    with pytest.raises(ValueError):
        m.play()


def test_stop_sends_message(make_movie, sent_messages):
    m = make_movie()
    m.stop()
    msgs = sent_messages
    assert len(msgs) == 1
    assert msgs[0]["op"] == "stop_movie"


# ── export ────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(("backend", "suffix"), [("imageio", ".gif"), ("imageio_ffmpeg", ".mp4"), ("PIL", ".gif")])
def test_missing_export_backend_preserves_output_and_movie(tmp_path, backend, suffix):
    code = """
import asyncio
import sys
from pathlib import Path

import molsysviewer as msv
from molsysviewer._private.exceptions import LibraryNotFoundError
from molsysviewer.viewer._movie_encoder import encoder

backend, path = sys.argv[1], Path(sys.argv[2])
sys.modules[backend] = None
with msv.demo["dialanine"] as view:
    view.movie.add_keyframe(0)
    view.movie.add_keyframe(1000)
    original = view.movie.to_dict()
    try:
        view.movie.export(path)
    except ImportError as error:
        assert isinstance(error.__cause__, LibraryNotFoundError)
    else:
        raise AssertionError("Export accepted a missing backend")
    assert view.movie.to_dict() == original
    assert view._movie_export_frames is None
    assert path.read_bytes() == b"previous"
    if backend == "imageio_ffmpeg":
        assert asyncio.run(encoder("pngs", 1))[0] is None
    else:
        view.movie.clear()
        view.movie.set_baseline(1000, camera={"position": [0, 0, 30], "target": [0, 0, 0], "up": [0, 1, 0]})
        try:
            asyncio.run(view.movie.export_async(path, format="pngs", overwrite=True))
        except LibraryNotFoundError:
            pass
        else:
            raise AssertionError("PNG export accepted a missing backend")
        assert view.movie._export_job is None
        assert path.read_bytes() == b"previous"
        html = path.with_suffix(".html")
        asyncio.run(view.movie.export_async(html, format="html"))
        assert html.stat().st_size > 10000
"""
    path = tmp_path / ("out" + suffix)
    path.write_bytes(b"previous")
    subprocess.run([sys.executable, "-B", "-c", code, backend, str(path)], check=True, timeout=60)


def test_export_requires_two_keyframes(make_movie):
    pytest.importorskip("imageio")  # the call skips; the name was never used
    m = make_movie()
    with pytest.raises(ValueError):
        m.export("out.mp4")
    m.add_keyframe(0.0)
    with pytest.raises(ValueError):
        m.export("out.mp4")


def test_export_sends_correct_message(tmp_path, make_movie, sent_messages):
    """export() sends play_movie with mode=export and correct total_frames."""
    import base64
    import threading

    imageio = pytest.importorskip("imageio")
    import numpy as np

    m = make_movie()
    m.add_keyframe(0.0, camera=SNAP_A)
    m.add_keyframe(1000.0, camera=SNAP_B)

    # 1 000 ms at 4 fps → floor(1000/1000*4)+1 = 5 frames
    fps = 4
    total_frames = 5

    # Build a tiny 1×1 PNG encoded as a data URI
    fake_png = imageio.imwrite("<bytes>", np.zeros((1, 1, 3), dtype="uint8"), format="png")
    data_uri = "data:image/png;base64," + base64.b64encode(fake_png).decode()

    def simulate_js():
        """Wait until the play_movie message is sent, then feed frames."""
        import time

        deadline = time.monotonic() + 5.0
        while not sent_messages:
            if time.monotonic() > deadline:
                return
            time.sleep(0.01)
        m._view._movie_export_frames = [
            {"data_uri": data_uri, "frame_index": i, "total_frames": total_frames} for i in range(total_frames)
        ]
        m._view._movie_export_done = True

    t = threading.Thread(target=simulate_js, daemon=True)
    t.start()
    out = m.export(tmp_path / "out.gif", fps=fps)
    t.join(timeout=5)

    # Verify the message
    msg = sent_messages[0]
    assert msg["op"] == "play_movie"
    assert msg["mode"] == "export"
    assert msg["fps"] == fps
    assert msg["total_frames"] == total_frames

    # Verify the output file was written
    assert out.exists()


def test_export_decode_frame_helper():
    """_decode_frame round-trips a tiny PNG correctly."""
    import base64

    imageio = pytest.importorskip("imageio")
    import numpy as np
    from molsysviewer.viewer.movie import _decode_frame

    arr = np.zeros((2, 2, 3), dtype="uint8")
    arr[0, 0] = [255, 0, 0]
    png_bytes = imageio.imwrite("<bytes>", arr, format="png")
    uri = "data:image/png;base64," + base64.b64encode(png_bytes).decode()
    result = _decode_frame(uri)
    assert result.shape[:2] == (2, 2)
    assert result[0, 0, 0] == 255


def test_the_writer_gets_the_frame_rate_argument_it_accepts(tmp_path):
    """Pillow dropped `fps` for `duration`; the video writers kept `fps`.

    Passing `fps` to both is what made every GIF export emit a deprecation warning -- seven
    of them across the suite, counting the `imread` one that came with the bare `imageio`
    module. Choosing by suffix is what keeps both quiet and correct.
    """
    from molsysviewer.viewer.movie import _frame_rate_kwargs

    assert _frame_rate_kwargs(tmp_path / "out.gif", 25) == {"duration": 40.0}
    assert _frame_rate_kwargs(tmp_path / "out.GIF", 25) == {"duration": 40.0}
    assert _frame_rate_kwargs(tmp_path / "out.mp4", 25) == {"fps": 25}


def test_writing_a_gif_emits_no_deprecation(tmp_path):
    """The behaviour the helper exists for, checked where a user meets it."""
    import warnings

    import imageio.v2 as imageio
    import numpy as np
    from molsysviewer.viewer.movie import _frame_rate_kwargs

    path = tmp_path / "probe.gif"
    frame = np.zeros((8, 8, 3), dtype=np.uint8)
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        imageio.mimwrite(str(path), [frame, frame], **_frame_rate_kwargs(path, 25))

    deprecations = [w for w in recorded if issubclass(w.category, DeprecationWarning)]
    assert deprecations == [], [str(w.message) for w in deprecations]
