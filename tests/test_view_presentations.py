"""Real View ownership and the notebook half of the presentation handshake."""

import asyncio
import gc
import weakref

import molsysmt as msm
import numpy as np
import pytest
from ipywidgets.widgets.widget import _instances
from molsysviewer.presentations import _OPEN_PRESENTATIONS, _PresentationSurface

import molsysviewer as msv


def test_collection_readiness_is_sent_after_opening_the_presentation(monkeypatch):
    events = []
    open_surface = _PresentationSurface.open
    send_state = _PresentationSurface.send_state

    def record_open(surface):
        events.append(("open", surface.get_state()["collection_ready"]))
        return open_surface(surface)

    def record_update(surface, key=None):
        state = surface.get_state(key)
        if "collection_ready" in state:
            events.append(("update", state["collection_ready"]))
        return send_state(surface, key)

    monkeypatch.setattr(_PresentationSurface, "open", record_open)
    monkeypatch.setattr(_PresentationSurface, "send_state", record_update)
    with msv.demo["dialanine"] as view:
        service = view.addons.manager.presentations
        surface = service._surface()
        assert surface.source_id == view.widget.model_id
        assert service._surface() is surface
        assert events == [("open", False), ("update", True)]


def test_preparation_is_headless_independent_and_keeps_native_return_types():
    with msv.demo["pentalanine"] as source:
        service = source.addons.manager.presentations
        handle = service.prepare(
            lambda child: msv.new_view(source.molsys, selection=[0, 1, 2], structure_indices=[2, 0], view=child)
        )
        result = service.get(handle)
        assert isinstance(result, msv.View)
        assert result.molsys.get_n_atoms() == 3
        assert result.molsys.structures.n_structures == 2
        assert source.molsys.get_n_atoms() == 62
        original = msm.pyunitwizard.get_value(source.molsys.structures.coordinates, to_unit="nm")
        extracted = msm.pyunitwizard.get_value(result.molsys.structures.coordinates, to_unit="nm")
        assert not np.shares_memory(original, extracted)
        np.testing.assert_equal(extracted, original[[2, 0], :3])
        source.player.go_to_structure(2)
        result.player.go_to_structure(1)
        assert source.player.index == 2
        assert result.player.index == 1
        assert service.records()[0]["state"] == "prepared"
        assert service._output is None
        assert handle not in _OPEN_PRESENTATIONS
        assert not source.widget.presentation_host_id
        service.close(handle)
        service.close(handle)
        assert result.closed
        assert service.records() == []


def test_failed_initializer_releases_every_partial_widget():
    with msv.demo["dialanine"] as source:
        baseline = set(_instances)

        def fail(child):
            msv.new_view(source.molsys, view=child)
            raise ValueError("Provider initialization failed")

        with pytest.raises(ValueError, match="Provider initialization failed"):
            source.addons.manager.presentations.prepare(fail)
        assert set(_instances) == baseline
        assert source.addons.manager.presentations.records() == []


def test_show_reuses_notebook_output_and_can_retry_after_last_mount_retires():
    with msv.demo["dialanine"] as view:
        with view.show()._owner as owner:
            assert owner.active_view is view
            assert view.show() is None
        with msv.Viewer(view) as owner:
            _assert_pinned_output_can_be_redisplayed(view, owner)


def _assert_pinned_output_can_be_redisplayed(view, owner):
    surface = view.show()
    assert owner._presentation is None
    assert surface is view.addons.manager.presentations._output
    assert view.show() is None
    assert view.show(force=True) is surface
    bundle = view._repr_mimebundle_()
    if isinstance(bundle, tuple):
        bundle = bundle[0]
    assert bundle["application/vnd.jupyter.widget-view+json"]["model_id"] == surface.model_id

    def notify(kind, client_id):
        surface._route(surface, {"type": kind, "client_id": client_id}, [])

    notify("mounting", "A")
    notify("mounting", "B")
    notify("unmounted", "A")
    notify("unmounted", "A")
    assert view.show() is None
    notify("unmounted", "B")
    assert view.show() is surface
    notify("mounting", "failed")
    notify("unmounted", "failed")
    assert view.show() is surface


def test_browser_ack_and_retry_reuse_result_and_source_close_preserves_it():
    baseline = set(_instances)
    source = msv.demo["dialanine"]
    source_ref = weakref.ref(source)
    service = source.addons.manager.presentations
    handle = service.prepare(lambda child, system=source.molsys: msv.new_view(system, view=child))
    result = service.get(handle)
    source._display_output()
    surface = service._output
    surface._route(surface, {"type": "show", "id": handle, "destination": "window", "request_id": 1}, [])
    assert service.records()[0]["state"] == "opening"
    surface._route(surface, {"type": "shown", "id": handle, "request_id": 0}, [])
    assert service.records()[0]["state"] == "opening"
    surface._route(surface, {"type": "shown", "id": handle, "request_id": 1, "error": "Popup blocked"}, [])
    assert service.get(handle) is result
    assert service.records()[0]["destination"] is None
    surface._route(surface, {"type": "show", "id": handle, "destination": "notebook", "request_id": 2}, [])
    service._show(handle, "notebook", request=2, client_id="another-output")
    surface._route(surface, {"type": "shown", "id": handle, "request_id": 2}, [])
    assert service.records()[0]["state"] == "opening"
    surface._route(surface, {"type": "shown", "id": handle, "request_id": 2, "client_id": "another-output"}, [])
    assert service.records()[0]["state"] == "shown"
    source.close()
    assert not result.closed
    assert surface.source_closed
    del source
    gc.collect()
    assert source_ref() is None
    assert service.get(handle) is result
    result.close()
    assert handle not in _OPEN_PRESENTATIONS
    assert set(_instances) == baseline


def test_close_while_opening_retires_the_window_reservation():
    with msv.demo["dialanine"] as source:
        service = source.addons.manager.presentations
        handle = service.prepare(lambda child: None)
        result = service.get(handle)
        service._show(handle, "window", request=1, client_id="notebook")
        surface = service._output
        messages = []
        surface.send = messages.append

        service.close(handle)
        assert result.closed
        assert service.records() == []
        assert not surface.items
        assert messages == [{"type": "response", "request_id": 1, "client_id": "notebook", "closed": handle}]


def test_only_current_browser_binding_can_close_a_moved_result():
    with msv.demo["dialanine"] as source:
        service = source.addons.manager.presentations
        handle = service.prepare(lambda child: msv.new_view(source.molsys, view=child))
        result = service.get(handle)
        closed = []
        result._close_callbacks.append(lambda: closed.append(handle))
        surface = service._surface()

        def route(kind, client, request, **payload):
            surface._route(
                surface, {"type": kind, "id": handle, "client_id": client, "request_id": request, **payload}, []
            )

        try:
            route("show", "A", 1, destination="notebook")
            route("shown", "A", 1)
            route("show", "B", 1, destination="notebook")
            route("shown", "B", 1)
            route("close", "A", 1)
            assert not result.closed
            assert service.get(handle) is result

            surface._route(surface, {"type": "close", "id": handle}, [])
            assert not result.closed
            route("show", "B", 2, destination="window")
            route("close", "B", 1)
            assert service.records()[0]["state"] == "opening"
            route("close", "B", 2)
            route("shown", "B", 2)
            route("close", "B", 2)
            assert closed == [handle]
            assert service.records() == []
        finally:
            service.close(handle)


def test_source_closure_discards_unpresented_result_and_refuses_new_work():
    with msv.demo["dialanine"] as source:
        service = source.addons.manager.presentations
        handle = service.prepare(lambda child: msv.new_view(source.molsys, view=child))
        result = service.get(handle)
        source.close()
        assert result.closed
        assert service.records() == []
        with pytest.raises(RuntimeError, match="closed view"):
            service.prepare(lambda child: None)


def test_tab_requires_the_live_source_collection_and_recovers_the_same_child_on_failed_draw():
    async def exercise():
        with msv.demo["dialanine"] as source, msv.Viewer(source) as owner:
            service = source.addons.manager.presentations
            handle = service.prepare(lambda child: msv.new_view(source.molsys, view=child), title="Copy")
            child = service.get(handle)
            try:
                output = owner.show()
                binding = {
                    "collection_id": output.collection_id,
                    "client_id": "cell",
                    "generation": output.state["generation"],
                    "mount_id": "source",
                }
                with pytest.raises(RuntimeError, match="live collection"):
                    service._show(handle, "tab", tab=binding)
                assert owner.views == (source,) and child.viewer is None
                initial = {**binding, "view_id": source.id, "ticket": "initial"}
                for kind in ("mounting", "bind", "mounted"):
                    output._route(output, {"type": kind, **initial}, [])
                assert service.destinations == ("tab", "notebook", "window")
                with pytest.raises(RuntimeError, match="changed"):
                    service._show(handle, "tab", tab={**binding, "collection_id": "unrelated"})
                assert service.records()[0]["state"] == "prepared"
                service._show(handle, "tab", tab=binding)
                assert owner.views == (source, child) and owner.active_view is source
                failed = {**binding, "ticket": output._pending.request.request_id, "view_id": child.id}
                output._route(output, {"type": "failed", **failed}, [])
                assert service.records()[0]["state"] == "ready"
                assert service.get(handle) is child and owner.active_view is source
                service._show(handle, "tab", tab=binding)
                assert owner.views == (source, child)
                assert output._pending.view is child
                with pytest.raises(RuntimeError, match="already in a tab"):
                    service._show(handle, "window")
            finally:
                service.close(handle)

    asyncio.run(exercise())


@pytest.mark.parametrize("destination", [None, "other", [], 42])
def test_invalid_destination_cannot_publish_or_recompute(destination):
    with msv.demo["dialanine"] as source:
        service = source.addons.manager.presentations
        handle = service.prepare(lambda child: None)
        with pytest.raises((ValueError, TypeError)):
            service._show(handle, destination)
        assert service.records()[0]["state"] == "prepared"
