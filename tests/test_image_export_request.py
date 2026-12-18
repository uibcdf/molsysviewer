from pathlib import Path

import pytest

from molsysviewer import FigureSpec, MolSysView
from tests._png_samples import chunk, png_uri, rgb_png


def _capture_request(view, **kwargs):
    sent = []
    view.widget.send = sent.append
    with pytest.raises(TimeoutError):
        view._request_image_export(**kwargs, timeout_s=0.01)
    request, cancel = sent
    assert cancel["op"] == "cancel_visual_state"
    for key in ("request_id", "capture_revision"):
        assert cancel[key] and request.pop(key) == cancel[key]
    return [request]


def test_request_image_export_sends_message_when_ready():
    view = MolSysView(debug_js=True)
    view._ready = True  # noqa: SLF001
    sent = _capture_request(view, width_px=640, height_px=480, scale=2.0, transparent=True)
    assert sent == [
        {
            "op": "request_image_export",
            "transparent": True,
            "scale": 2.0,
            "preset": "current",
            "width": 640,
            "height": 480,
        }
    ]


@pytest.mark.parametrize(
    "invalid",
    [
        "ssgi",
        {},
        {"mode": "unknown", "iterations": 4},
        {"mode": "ssgi"},
        {"mode": "ssgi", "iterations": 4, "denoise": 1},
        {"mode": "ssgi", "iterations": 4, "targetFps": 30},
        *({"mode": "ssgi", "iterations": n} for n in (False, 0, 2, 4.0, 5, 512)),
    ],
)
def test_illumination_rejects_invalid_recipes_before_dispatch(invalid, tmp_path):
    with MolSysView() as view:
        view._ready = True
        sent = []
        view.widget.send = sent.append
        with pytest.raises(ValueError):
            view.export.image(str(tmp_path / "invalid.png"), illumination=invalid)
        with pytest.raises(ValueError):
            FigureSpec(illumination=invalid)
        assert not sent and not list(tmp_path.iterdir())


def test_ssgi_png_requires_a_matching_render_record_and_preserves_image_data(tmp_path):
    import asyncio
    import json

    from molsysviewer._private.png import chunks
    from molsysviewer.demo import demo
    from PIL import Image

    request = {"mode": "ssgi", "iterations": 4, "denoise": False}
    actual = {**request, "schedule": "ssgi-ramp-v1", "sample_level": 2}
    path = tmp_path / "lit.png"
    path.write_bytes(b"existing")
    with demo["dialanine"] as view:
        view._ready = True
        records = []

        def reply(message):
            if message["op"] != "request_image_export":
                return
            assert message["illumination"] == request
            view._handle_frontend_event(
                dict(
                    event="image_export",
                    format="png",
                    data_uri=png_uri(16, 16),
                    rendered_width=16,
                    rendered_height=16,
                    request_id=message["request_id"],
                    capture_revision=message["capture_revision"],
                    **records.pop(0),
                )
            )

        view.widget.send = reply
        for mismatch in (
            None,
            request,
            {**actual, "iterations": 8},
            {**actual, "iterations": 4.0},
            {**actual, "mode": "ordinary"},
            {**actual, "denoise": 0},
            {**actual, "schedule": "adaptive"},
            {**actual, "sample_level": False},
        ):
            records.append({} if mismatch is None else {"illumination": mismatch})
            with pytest.raises(ValueError, match="confirm"):
                view.export.image(str(path), illumination=request)
            assert path.read_bytes() == b"existing"
        records.append({"success": False, "error_type": "SSGI_UNSUPPORTED", "message": "Lighting unavailable"})
        with pytest.raises(ValueError, match="Lighting unavailable"):
            asyncio.run(view.export.image_async(str(path), illumination=request))
        assert path.read_bytes() == b"existing"
        for export in (
            lambda: view.export.image(str(path), illumination=request),
            lambda: asyncio.run(view.export.image_async(str(path), illumination=request)),
            lambda: view.export.figure(str(path), figure_spec=FigureSpec(illumination=request)),
        ):
            records.append({"illumination": actual})
            export()
            with Image.open(path) as image:
                assert json.loads(image.info["MolSysViewer illumination"]) == {"requested": request, "actual": actual}
            assert [bytes(c) for tag, c in chunks(path.read_bytes()) if tag == b"IDAT"] == [
                bytes(c) for tag, c in chunks(rgb_png(16, 16)) if tag == b"IDAT"
            ]
        assert not records and not view._image_requests._pending


def test_illumination_figure_recipe_and_headless_checks(tmp_path):
    import json

    original = {"mode": "ssgi", "iterations": 64}
    normalized = dict(original, denoise=True)
    with MolSysView() as view:
        spec = FigureSpec.from_view(view, illumination=original, include_camera=False)
        original["iterations"] = 32
        assert spec.illumination == normalized
        assert FigureSpec(**spec.info()) == spec
        assert "illumination" not in FigureSpec().info()
        assert all(s.illumination == normalized for s in spec.build_publication_variants().values())
        assert spec.with_overrides(illumination=original).illumination == dict(original, denoise=True)
        view.set_figure_spec(spec)
        assert view._current_figure_spec["figure_illumination"] == normalized
        view._ready = True
        assert _capture_request(view, illumination=original)[0]["illumination"] == dict(original, denoise=True)
        out = tmp_path / "headless.png"
        with pytest.raises(ValueError, match="confirm"):
            view._publish_headless_png(out, png_uri(), 1, 1, 1, normalized, None)
        assert not out.exists()
        actual = dict(normalized, sample_level=4, schedule="ssgi-ramp-v1")
        view._publish_headless_png(out, png_uri(), 1, 1, 1, normalized, json.dumps(actual))
        assert b"MolSysViewer illumination" in out.read_bytes()


def test_request_image_export_includes_camera_snapshot_when_provided():
    view = MolSysView(debug_js=True)
    view._ready = True  # noqa: SLF001
    snapshot = {"target": [0, 0, 0], "position": [10, 5, 3], "up": [0, 1, 0]}
    sent = _capture_request(view, camera_snapshot=snapshot)
    assert sent == [
        {
            "op": "request_image_export",
            "transparent": False,
            "scale": 1.0,
            "preset": "current",
            "camera_snapshot": snapshot,
        }
    ]


def test_request_image_export_includes_preset_when_provided():
    view = MolSysView(debug_js=True)
    view._ready = True  # noqa: SLF001
    sent = _capture_request(view, preset="publication-light")
    assert sent == [{"op": "request_image_export", "transparent": False, "scale": 1.0, "preset": "publication-light"}]


def test_export_image_writes_png_bytes(monkeypatch, tmp_path: Path):
    view = MolSysView(debug_js=True)

    fake_png = png_uri(1280, 960)

    def fake_request(**_kwargs):
        return {"event": "image_export", "format": "png", "data_uri": fake_png}

    monkeypatch.setattr(view, "_request_image_export", fake_request)

    outfile = tmp_path / "scene.png"
    view.export.image(str(outfile), width_px=640, height_px=480, scale=2.0, transparent=True)

    assert outfile.read_bytes() == rgb_png(1280, 960)


def test_export_image_forwards_camera_snapshot(monkeypatch, tmp_path: Path):
    view = MolSysView(debug_js=True)
    fake_png = png_uri()
    calls = []
    snapshot = {"target": [0, 0, 0], "position": [1, 1, 1], "up": [0, 1, 0]}

    def fake_request(**kwargs):
        calls.append(kwargs)
        return {
            "event": "image_export",
            "format": "png",
            "rendered_width": 1,
            "rendered_height": 1,
            "data_uri": fake_png,
        }

    monkeypatch.setattr(view, "_request_image_export", fake_request)

    outfile = tmp_path / "camera-scene.png"
    view.export.image(str(outfile), camera_snapshot=snapshot)

    assert outfile.read_bytes() == rgb_png()
    assert calls == [
        {
            "width_px": None,
            "height_px": None,
            "scale": 1.0,
            "transparent": False,
            "preset": "current",
            "camera_snapshot": snapshot,
        }
    ]


def test_export_image_forwards_preset(monkeypatch, tmp_path: Path):
    view = MolSysView(debug_js=True)
    fake_png = png_uri()
    calls = []

    def fake_request(**kwargs):
        calls.append(kwargs)
        return {
            "event": "image_export",
            "format": "png",
            "rendered_width": 1,
            "rendered_height": 1,
            "data_uri": fake_png,
        }

    monkeypatch.setattr(view, "_request_image_export", fake_request)

    outfile = tmp_path / "publication-scene.png"
    view.export.image(str(outfile), preset="publication-dark")

    assert outfile.read_bytes() == rgb_png()
    assert calls == [
        {
            "width_px": None,
            "height_px": None,
            "scale": 1.0,
            "transparent": False,
            "preset": "publication-dark",
            "camera_snapshot": None,
        }
    ]


def test_export_figure_uses_figure_defaults(monkeypatch, tmp_path: Path):
    view = MolSysView(debug_js=True)
    calls = []

    def fake_export_image(output_filename, **kwargs):
        calls.append(kwargs)
        outfile = Path(output_filename)
        outfile.write_bytes(b"\x89PNG\r\n\x1a\n")

    monkeypatch.setattr(view, "_export_image_impl", fake_export_image)

    outfile = tmp_path / "figure-defaults.png"
    view.export.figure(str(outfile))

    assert outfile.read_bytes() == b"\x89PNG\r\n\x1a\n"
    assert calls == [
        {
            "width_px": None,
            "height_px": None,
            "scale": 2.0,
            "transparent": False,
            "preset": "publication-light",
            "camera_snapshot": None,
            "skip_digestion": True,
        }
    ]


def test_export_figure_transparent_background_uses_current_preset(monkeypatch, tmp_path: Path):
    view = MolSysView(debug_js=True)
    calls = []

    def fake_export_image(output_filename, **kwargs):
        calls.append(kwargs)
        outfile = Path(output_filename)
        outfile.write_bytes(b"\x89PNG\r\n\x1a\n")

    monkeypatch.setattr(view, "_export_image_impl", fake_export_image)

    outfile = tmp_path / "figure-transparent.png"
    view.export.figure(str(outfile), background="transparent")

    assert outfile.read_bytes() == b"\x89PNG\r\n\x1a\n"
    assert calls[0]["transparent"] is True
    assert calls[0]["preset"] == "current"


def test_export_figure_dark_background_maps_to_publication_dark(monkeypatch, tmp_path: Path):
    view = MolSysView(debug_js=True)
    calls = []

    def fake_export_image(output_filename, **kwargs):
        calls.append(kwargs)
        outfile = Path(output_filename)
        outfile.write_bytes(b"\x89PNG\r\n\x1a\n")

    monkeypatch.setattr(view, "_export_image_impl", fake_export_image)

    outfile = tmp_path / "figure-dark.png"
    view.export.figure(str(outfile), background="dark")

    assert outfile.read_bytes() == b"\x89PNG\r\n\x1a\n"
    assert calls[0]["transparent"] is False
    assert calls[0]["preset"] == "publication-dark"


def test_export_figure_uses_figure_spec_defaults(monkeypatch, tmp_path: Path):
    view = MolSysView(debug_js=True)
    calls = []
    spec = FigureSpec(width_px=1200, height_px=900, scale=3.0, background="dark", preset="publication-dark")

    def fake_export_image(output_filename, **kwargs):
        calls.append(kwargs)
        outfile = Path(output_filename)
        outfile.write_bytes(b"\x89PNG\r\n\x1a\n")

    monkeypatch.setattr(view, "_export_image_impl", fake_export_image)

    outfile = tmp_path / "figure-spec.png"
    view.export.figure(str(outfile), figure_spec=spec)

    assert outfile.read_bytes() == b"\x89PNG\r\n\x1a\n"
    assert calls == [
        {
            "width_px": 1200,
            "height_px": 900,
            "scale": 3.0,
            "transparent": False,
            "preset": "publication-dark",
            "camera_snapshot": None,
            "skip_digestion": True,
        }
    ]


def test_export_figure_allows_explicit_overrides_over_figure_spec(monkeypatch, tmp_path: Path):
    view = MolSysView(debug_js=True)
    calls = []
    spec = FigureSpec(width_px=1200, height_px=900, scale=3.0, background="dark", preset="publication-dark")

    def fake_export_image(output_filename, **kwargs):
        calls.append(kwargs)
        outfile = Path(output_filename)
        outfile.write_bytes(b"\x89PNG\r\n\x1a\n")

    monkeypatch.setattr(view, "_export_image_impl", fake_export_image)

    outfile = tmp_path / "figure-spec-override.png"
    view.export.figure(str(outfile), figure_spec=spec, width_px=800, background="transparent")

    assert outfile.read_bytes() == b"\x89PNG\r\n\x1a\n"
    assert calls == [
        {
            "width_px": 800,
            "height_px": 900,
            "scale": 3.0,
            "transparent": True,
            "preset": "current",
            "camera_snapshot": None,
            "skip_digestion": True,
        }
    ]


def test_figure_spec_from_view_captures_current_camera_snapshot(monkeypatch):
    view = MolSysView(debug_js=True)
    snapshot = {"target": [0, 0, 0], "position": [5, 5, 5], "up": [0, 1, 0]}

    monkeypatch.setattr(view, "get_camera_snapshot", lambda **kwargs: snapshot)

    spec = FigureSpec.from_view(
        view,
        width_px=1600,
        height_px=1200,
        scale=2.5,
        background="dark",
        preset="publication-dark",
    )

    assert spec.info() == {
        "width_px": 1600,
        "height_px": 1200,
        "scale": 2.5,
        "background": "dark",
        "preset": "publication-dark",
        "camera_snapshot": snapshot,
    }


def test_figure_spec_from_view_can_skip_camera_capture(monkeypatch):
    view = MolSysView(debug_js=True)
    monkeypatch.setattr(view, "get_camera_snapshot", lambda **kwargs: {"target": [1, 2, 3]})

    spec = FigureSpec.from_view(view, include_camera=False)

    assert spec.camera_snapshot is None


def test_figure_spec_with_overrides_returns_new_recipe():
    spec = FigureSpec(
        width_px=1200,
        height_px=900,
        scale=3.0,
        background="dark",
        preset="publication-dark",
        camera_snapshot={"target": [0, 0, 0]},
    )

    updated = spec.with_overrides(width_px=1800, background="white", include_camera_snapshot=False)

    assert updated is not spec
    assert updated.info() == {
        "width_px": 1800,
        "height_px": 900,
        "scale": 3.0,
        "background": "white",
        "preset": "publication-dark",
        "camera_snapshot": None,
    }
    assert spec.info()["camera_snapshot"] == {"target": [0, 0, 0]}


def test_export_figure_uses_camera_from_view_derived_figure_spec(monkeypatch, tmp_path: Path):
    view = MolSysView(debug_js=True)
    calls = []
    snapshot = {"target": [0, 0, 0], "position": [9, 4, 1], "up": [0, 1, 0]}

    monkeypatch.setattr(view, "get_camera_snapshot", lambda **kwargs: snapshot)

    spec = FigureSpec.from_view(view, width_px=1400, height_px=1000)

    def fake_export_image(output_filename, **kwargs):
        calls.append(kwargs)
        outfile = Path(output_filename)
        outfile.write_bytes(b"\x89PNG\r\n\x1a\n")

    monkeypatch.setattr(view, "_export_image_impl", fake_export_image)

    outfile = tmp_path / "figure-from-view.png"
    view.export.figure(str(outfile), figure_spec=spec)

    assert outfile.read_bytes() == b"\x89PNG\r\n\x1a\n"
    assert calls[0]["camera_snapshot"] == snapshot
    assert calls[0]["width_px"] == 1400
    assert calls[0]["height_px"] == 1000


def test_figure_spec_build_variants_derives_named_recipes():
    spec = FigureSpec(width_px=1200, height_px=900, scale=3.0, background="white", preset="publication-light")

    variants = spec.build_variants(
        {
            "dark": {"background": "dark", "preset": "publication-dark"},
            "transparent": {"background": "transparent", "preset": "publication-light"},
        }
    )

    assert list(variants) == ["dark", "transparent"]
    assert variants["dark"].background == "dark"
    assert variants["dark"].preset == "publication-dark"
    assert variants["dark"].width_px == 1200
    assert variants["transparent"].background == "transparent"
    assert variants["transparent"].scale == 3.0


def test_export_figure_variants_writes_named_png_batch(monkeypatch, tmp_path: Path):
    view = MolSysView(debug_js=True)
    calls = []

    def fake_export_image(output_filename, **kwargs):
        calls.append((output_filename, kwargs))
        outfile = Path(output_filename)
        outfile.write_bytes(b"\x89PNG\r\n\x1a\n")

    monkeypatch.setattr(view, "_export_image_impl", fake_export_image)

    base = FigureSpec(width_px=1200, height_px=900, scale=2.5, background="white", preset="publication-light")
    variants = base.build_variants(
        {
            "dark": {"background": "dark", "preset": "publication-dark"},
            "transparent": {"background": "transparent"},
        }
    )

    outdir = tmp_path / "figures"
    written = view.export.figure_variants(str(outdir), variants=variants, stem="pocket")

    assert written == [
        str(outdir / "pocket-dark.png"),
        str(outdir / "pocket-transparent.png"),
    ]
    assert (outdir / "pocket-dark.png").read_bytes() == b"\x89PNG\r\n\x1a\n"
    assert (outdir / "pocket-transparent.png").read_bytes() == b"\x89PNG\r\n\x1a\n"
    assert calls[0][1]["preset"] == "publication-dark"
    assert calls[1][1]["preset"] == "current"


def test_figure_spec_build_publication_variants_returns_standard_bundle():
    base = FigureSpec(width_px=1200, height_px=900, scale=2.5, background="white", preset="publication-light")

    variants = base.build_publication_variants(include_current=True)

    assert list(variants) == ["light", "dark", "transparent", "current"]
    assert variants["light"].background == "white"
    assert variants["light"].preset == "publication-light"
    assert variants["dark"].background == "dark"
    assert variants["dark"].preset == "publication-dark"
    assert variants["transparent"].background == "transparent"
    assert variants["current"].background == "current"
    assert variants["current"].preset == "current"


def test_export_figure_publication_set_writes_standard_bundle(monkeypatch, tmp_path: Path):
    view = MolSysView(debug_js=True)
    calls = []

    def fake_export_image(output_filename, **kwargs):
        calls.append((output_filename, kwargs))
        outfile = Path(output_filename)
        outfile.write_bytes(b"\x89PNG\r\n\x1a\n")

    monkeypatch.setattr(view, "_export_image_impl", fake_export_image)

    base = FigureSpec.from_view(view, width_px=1600, height_px=1200)
    outdir = tmp_path / "publication-set"
    written = view.export.figure_publication_set(
        str(outdir),
        figure_spec=base,
        stem="binding-site",
        include_current=True,
    )

    assert written == [
        str(outdir / "binding-site-light.png"),
        str(outdir / "binding-site-dark.png"),
        str(outdir / "binding-site-transparent.png"),
        str(outdir / "binding-site-current.png"),
    ]
    assert calls[0][1]["preset"] == "publication-light"
    assert calls[1][1]["preset"] == "publication-dark"
    assert calls[2][1]["preset"] == "current"
    assert calls[3][1]["preset"] == "current"
    assert all(call[1]["camera_snapshot"] == base.camera_snapshot for call in calls)


def test_frontend_image_export_event_is_recorded():
    view = MolSysView(debug_js=True)
    event = {
        "event": "image_export",
        "format": "png",
        "data_uri": "data:image/png;base64,iVBORw0KGgo=",
        "width": 640,
        "height": 480,
        "scale": 2.0,
        "preset": "publication-light",
    }

    view._handle_frontend_event(event)  # noqa: SLF001

    assert view._last_image_export_event == event  # noqa: SLF001


def test_export_image_frontend_gpu_limit_error_raises_valueerror(monkeypatch, tmp_path: Path):
    view = MolSysView(debug_js=True)

    def fake_request(**_kwargs):
        return {
            "event": "image_export",
            "success": False,
            "error_type": "GPU_LIMIT_EXCEEDED",
            "message": "Requested image export size 6000x4000px exceeds WebGL GPU limits.",
        }

    monkeypatch.setattr(view, "_request_image_export", fake_request)

    with pytest.raises(ValueError, match="6000x4000px exceeds WebGL GPU limits"):
        view.export.image(str(tmp_path / "too-large.png"), width_px=3000, height_px=2000, scale=2.0)


def test_set_figure_spec_sends_correct_op():
    view = MolSysView(debug_js=True)
    view._ready = True  # noqa: SLF001
    sent = []
    view.widget.send = lambda msg: sent.append(msg)  # type: ignore[assignment]

    spec = FigureSpec(preset="publication-dark", scale=3.0)
    view.set_figure_spec(figure_spec=spec)

    assert len(sent) == 1
    msg = sent[0]
    assert msg["op"] == "set_figure_spec"
    assert msg["figure_preset"] == "publication-dark"
    assert msg["figure_scale"] == 3.0
    assert set(msg["figure_variants"]) == {"light", "dark", "transparent"}


def test_set_figure_spec_stored_and_included_in_export_messages():
    view = MolSysView(debug_js=True)
    sent = []
    view.widget.send = lambda msg: sent.append(msg)  # type: ignore[assignment]

    spec = FigureSpec(preset="publication-light", scale=2.0)
    view.set_figure_spec(figure_spec=spec)

    msgs = view._build_export_messages()  # noqa: SLF001
    ops = [m["op"] for m in msgs]
    assert "set_figure_spec" in ops
    figure_msg = next(m for m in msgs if m["op"] == "set_figure_spec")
    assert figure_msg["figure_preset"] == "publication-light"
    assert figure_msg["figure_scale"] == 2.0


def test_set_figure_spec_cleared_after_reset_viewer():
    view = MolSysView(debug_js=True)

    view.set_figure_spec(figure_spec=FigureSpec(preset="publication-light", scale=2.0))
    assert view._current_figure_spec is not None  # noqa: SLF001

    view.reset_viewer()

    # _current_figure_spec is cleared so no figure spec is appended at export time.
    assert view._current_figure_spec is None  # noqa: SLF001
    msgs = view._build_export_messages()  # noqa: SLF001
    # The last message in export should NOT be a set_figure_spec (it was cleared).
    if msgs:
        assert msgs[-1]["op"] != "set_figure_spec"


def test_late_reply_cannot_complete_next_python_png(tmp_path):
    from molsysviewer.demo import demo

    with demo["dialanine"] as view:
        view._ready = True
        sent = []
        view.widget.send = sent.append
        out = tmp_path / "second.png"
        out.write_bytes(b"original")
        with pytest.raises(TimeoutError):
            view._request_image_export(width_px=16, height_px=16, timeout_s=0.02)
        first, abort = sent
        assert abort == {
            "op": "cancel_visual_state",
            "request_id": first["request_id"],
            "capture_revision": first["capture_revision"],
        }

        def deliver():
            second = sent[-1]
            assert first["request_id"] != second["request_id"]
            assert first["capture_revision"] != second["capture_revision"]
            valid = dict(
                event="image_export",
                format="png",
                request_id=second["request_id"],
                capture_revision=second["capture_revision"],
                data_uri=png_uri(16, 16, red=2),
            )
            stale = dict(valid, data_uri=png_uri(16, 16, red=1))
            for change in (
                {"request_id": first["request_id"], "capture_revision": first["capture_revision"]},
                {"request_id": first["request_id"]},
                {"capture_revision": first["capture_revision"]},
                {"_capture_endpoint_id": "popup"},
                {"studio_image_request_id": "detached"},
                {"request_id": None},
                {"request_id": first["request_id"], "success": False, "message": "too late"},
            ):
                view._handle_frontend_event({**stale, **change})
            assert out.read_bytes() == b"original"
            view._handle_frontend_event(valid)
            view._handle_frontend_event(stale)  # duplicate with different pixels

        view._qt_process_events = deliver
        view.export.image(str(out), width_px=16, height_px=16)
        assert out.read_bytes() == rgb_png(16, 16, red=2)
        assert not view._image_requests._pending


def test_wrong_size_and_damaged_png_preserve_destination(tmp_path):

    out = tmp_path / "saved.png"
    out.write_bytes(b"original")
    with MolSysView() as view:
        view._ready = True
        for uri in (png_uri(1, 1), png_uri(16, 16, raw=b"short"), "data:image/png;base64,iVBORw0KGgo="):

            def reply(msg, uri=uri):
                view._handle_frontend_event(
                    dict(
                        event="image_export",
                        format="png",
                        data_uri=uri,
                        request_id=msg.get("request_id"),
                        capture_revision=msg.get("capture_revision"),
                    )
                )

            view.widget.send = reply
            with pytest.raises(ValueError, match="PNG"):
                view.export.image(str(out), width_px=16, height_px=16)
            assert out.read_bytes() == b"original"
            assert list(tmp_path.iterdir()) == [out]


@pytest.mark.qt_runtime
def test_late_real_png_reply_full_render_gpu(tmp_path):
    import hashlib
    import os
    import subprocess
    import sys

    if os.environ.get("MOLSYSVIEWER_QT_GPU_TEST") != "1":
        pytest.skip("Set MOLSYSVIEWER_QT_GPU_TEST=1 on the selected Qt/WebGL2 host.")

    import molsysmt as msm
    import molsysviewer.viewer.core as core

    command = [sys.executable, str(Path(__file__).with_name("_qt_png_correlation.py"))]
    for module in (core, msm):
        path = Path(module.__file__).resolve()
        command.extend([str(path), hashlib.sha256(path.read_bytes()).hexdigest()])
    result = subprocess.run(
        command,
        env={
            **os.environ,
            "PYTHONPATH": os.pathsep.join(dict.fromkeys(str(Path(path or ".").resolve()) for path in sys.path)),
            "TMPDIR": str(tmp_path),
        },
        cwd=tmp_path,
        text=True,
        capture_output=True,
        timeout=110,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_closing_one_view_retires_only_its_own_pending_png():
    from molsysviewer.viewer.frontend_requests import FrontendRequestError

    with MolSysView() as first, MolSysView() as other:
        first._ready = other._ready = True
        sent = []
        first.widget.send = sent.append
        first._qt_process_events = first.close
        pending = other._image_requests.begin(
            endpoint_id="primary", reply_event="image_export", revision="other", timeout=5
        )
        with pytest.raises(FrontendRequestError):
            first._request_image_export(timeout_s=2)
        assert not first._image_requests._pending
        assert any(m.get("op") == "cancel_visual_state" and m["request_id"] == sent[0]["request_id"] for m in sent)
        assert not pending.future.done()
        other._handle_frontend_event(
            dict(
                event="image_export",
                request_id=pending.request_id,
                capture_revision="other",
                success=False,
                message="Renderer unavailable",
            )
        )
        assert pending.future.result(timeout=1)["success"] is False


def test_transport_failure_retires_pending_png_and_allows_retry(tmp_path):
    with MolSysView() as view:
        view._ready = True
        out = tmp_path / "output.png"
        sent = []

        def fail(msg):
            sent.append(msg)
            if msg["op"] == "request_image_export":
                raise OSError("Broken connection")

        view.widget.send = fail
        with pytest.raises(OSError, match="Broken connection"):
            view.export.image(str(out))
        assert not out.exists() and not view._image_requests._pending
        assert sent[-1]["op"] == "cancel_visual_state"

        def reply(msg):
            view._handle_frontend_event(
                dict(
                    event="image_export",
                    format="png",
                    data_uri=png_uri(17, 18),
                    rendered_width=17,
                    rendered_height=18,
                    request_id=msg["request_id"],
                    capture_revision=msg["capture_revision"],
                )
            )

        view.widget.send = reply
        view.export.image(str(out))
        assert out.read_bytes() == rgb_png(17, 18)


def test_canvas_png_checks_full_stream_and_rounds_like_the_browser(tmp_path):
    from molsysviewer._private.png import write_canvas_png

    out = tmp_path / "output.png"
    # 11 * 1.5 = 16.5 rounds to 17 in the browser.
    good = rgb_png(17, 18)
    write_canvas_png(out, good, 11, 12, 1.5)
    for broken in (
        good[:-1],
        good[:-1] + b"x",
        good + b"x",
        good[:33] + chunk(b"FAKE", b"") + good[33:],
        rgb_png(17, 18, raw=bytes([5]) + bytes(52 * 18 - 1)),
        rgb_png(17, 18, raw=bytes(52 * 18 + 1)),
    ):
        with pytest.raises(ValueError, match="PNG"):
            write_canvas_png(out, broken, 11, 12, 1.5)
        assert out.read_bytes() == good


def test_async_live_png_cancellation_scene_change_and_recovery(tmp_path):
    import asyncio

    from molsysviewer.demo import demo
    from molsysviewer.viewer.frontend_requests import FrontendRequestError

    async def exercise(view):
        out = tmp_path / "live.png"
        out.write_bytes(b"existing")
        with pytest.raises(FrontendRequestError):
            await view.export.image_async(out)
        view._ready = True
        queue = asyncio.Queue()
        view.widget.send = queue.put_nowait

        def response(msg):
            view._handle_frontend_event(
                dict(
                    event="image_export",
                    format="png",
                    request_id=msg["request_id"],
                    capture_revision=msg["capture_revision"],
                    data_uri=png_uri(32, 32),
                )
            )

        async def request():
            return await view.export.image_async(out, width_px=16, height_px=16, scale=2)

        with pytest.raises(FrontendRequestError):
            await view.export.image_async(out, timeout=0.03)
        expired, abort = queue.get_nowait(), queue.get_nowait()
        assert abort["op"] == "cancel_visual_state" and abort["request_id"] == expired["request_id"]
        task = asyncio.create_task(request())
        cancelled = await asyncio.wait_for(queue.get(), 1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        abort = queue.get_nowait()
        assert abort["op"] == "cancel_visual_state" and abort["request_id"] == cancelled["request_id"]
        response(cancelled)
        assert out.read_bytes() == b"existing"
        task = asyncio.create_task(request())
        pending = await asyncio.wait_for(queue.get(), 1)
        view.player.go_to_structure(1)
        response(pending)
        with pytest.raises(FrontendRequestError):
            await task
        assert out.read_bytes() == b"existing"
        while not queue.empty():
            assert queue.get_nowait()["op"] != "request_image_export"
        task = asyncio.create_task(request())
        fresh = await asyncio.wait_for(queue.get(), 1)
        response(expired)
        response(fresh)
        await task
        assert not view._image_requests._pending
        assert out.read_bytes() == rgb_png(32, 32)

    with demo["pentalanine"] as view:
        asyncio.run(exercise(view))


def test_concurrent_views_reject_misrouted_and_invalid_png_then_recover(tmp_path):
    import asyncio

    from molsysviewer.demo import demo

    async def exercise(first, second):
        paths = [tmp_path / "one.png", tmp_path / "two.png"]
        queues = [asyncio.Queue(), asyncio.Queue()]
        for view, path, queue in zip((first, second), paths, queues, strict=True):
            path.write_bytes(b"previous")
            view._ready = True
            view.widget.send = queue.put_nowait

        def deliver(view, message, uri):
            view._handle_frontend_event(
                dict(
                    event="image_export",
                    format="png",
                    request_id=message["request_id"],
                    capture_revision=message["capture_revision"],
                    data_uri=uri,
                )
            )

        def start(view, path):
            return asyncio.create_task(view.export.image_async(path, width_px=32, height_px=32, timeout=2))

        a, b = start(first, paths[0]), start(second, paths[1])
        left, right = await asyncio.wait_for(asyncio.gather(*(q.get() for q in queues)), 1)
        deliver(first, right, png_uri(32, 32, red=99))
        deliver(second, left, png_uri(32, 32, red=99))
        await asyncio.sleep(0)
        assert not a.done() and not b.done()
        deliver(first, left, png_uri(32, 32, raw=b"short"))
        with pytest.raises(ValueError, match="PNG"):
            await a
        assert paths[0].read_bytes() == paths[1].read_bytes() == b"previous"
        retry = start(first, paths[0])
        fresh = await asyncio.wait_for(queues[0].get(), 1)
        deliver(first, left, png_uri(32, 32, red=99))
        deliver(second, right, png_uri(32, 32, red=22))
        await b
        assert paths[0].read_bytes() == b"previous" and not retry.done()
        deliver(first, fresh, png_uri(32, 32, red=11))
        await retry
        assert [path.read_bytes() for path in paths] == [rgb_png(32, 32, red=i) for i in (11, 22)]
        assert set(tmp_path.iterdir()) == set(paths)
        assert not first._image_requests._pending and not second._image_requests._pending

    with demo["dialanine"] as first, demo["pentalanine"] as second:
        asyncio.run(exercise(first, second))


@pytest.mark.jupyter_runtime
def test_live_jupyter_png_cancellation_and_recovery(tmp_path):
    import json
    import os
    import runpy

    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for the live widget PNG control.")
    output = tmp_path / "live-png"
    run = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    assert run(output, profile="png") == 0, f"PNG diagnostics in {output}"
    receipt = json.loads((output / "command-result.json").read_text())
    assert receipt["process_cleanup"]["survivors"] == receipt["process_cleanup"]["errors"] == []
    result = json.loads((output / "observations.json").read_text())
    assert result["png_recovered"] and result["png_cycles"] == 30
    assert result["illumination"]["actual"]["iterations"] == 4
    assert result["panel_busy_then_recovered"] and len(result["movie_progress"]) >= 2


def test_recorded_png_retries_match_across_studio_updates():
    import json
    import os

    if not (data := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the source and installed kernel PNG receipts")
    root = Path(data) / "qualification/pre-1.0"
    before = json.loads((root / "2026-12-15-181l-publication/live-png/recovery.json").read_text())
    after = json.loads((root / "2026-12-16-studio-png/live-png/recovery.json").read_text())
    installed = json.loads((root / "2026-12-16-installed-rendering/recovery.json").read_text())
    for record in (before, after, installed):
        assert record["png_recovered"] and record["png_cycles"] == 30
        replies = record["png_replies"]
        assert [r["action"] for r in replies] == ["hold", "retry"] * 30
        for key in ("id_sha256", "revision_sha256"):
            assert len({r[key] for r in replies}) == 60
        assert all(r["camera"] == before["png_replies"][0]["camera"] for r in replies)
        passes = record["shared_passes"]
        assert all(r["frame"] == 2 for r in replies + passes)
        assert len({r["endpoint_sha256"] for r in replies + passes}) == 1
        assert [(r["width"], r["height"]) for r in passes] == [(160, 120), (160, 120), (1008, 480)]
        assert [r["camera"] for r in passes] == [r["camera"] for r in before["shared_passes"]]
        progress = record["movie_progress"]
        assert [(p["frame_index"], p["frames_written"], p["time_ms"]) for p in progress] == [(0, 1, 0), (1, 2, 250)]
        assert len({p["job_id_sha256"] for p in progress}) == 1
        assert record["panel_busy_then_recovered"] and record["retry_clicked"]
        assert record["control"] != record["witness"] and len(record["movie_frames"]) == 2
        assert not record["unexpected_page_errors"]
        assert record["process_cleanup"]["survivors"] == record["process_cleanup"]["errors"] == []
        for key in ("control", "witness", "movie_frames"):
            assert record[key] == before[key]
