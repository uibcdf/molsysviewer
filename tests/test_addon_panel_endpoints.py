"""Independent windows own addon widgets while sharing the scientific scene."""

import gc
from weakref import ref

import pytest
from molsysviewer.addons import AddonPanelSpec, AddonPanelWidget, AddonSpec
from molsysviewer.remote import RemoteViewChannel

from molsysviewer import View, addons


class EndpointPanel(AddonPanelWidget):
    _esm = "export function render() {}"

    def on_mount(self, view, *, skip_digestion=False):
        self.push_state({"initial": True})

    def handle_action(self, view, action_id, payload, *, skip_digestion=False):
        if action_id == "render":
            view.shapes.add_sphere(center="[0,0,0] nm", radius="0.3 nm", tag=payload["tag"])


class SuspendablePanel(EndpointPanel):
    def on_mount(self, view, *, skip_digestion=False):
        self.draft = {"radius": 0.3, "unit": "nm"}
        self.events = ["mount"]
        self.handle = None
        super().on_mount(view)

    def on_suspend(self, view, *, reason, skip_digestion=False):
        self.events.append(("suspend", reason))
        return self.draft

    def on_resume(self, view, state, *, reason, skip_digestion=False):
        self.events.append(("resume", reason))
        self.draft = state
        self.push_state({"resumed": True})

    def on_unmount(self, view, *, skip_digestion=False):
        self.events.append("discard")
        if self.handle is not None:
            view.addons.manager.presentations.close(self.handle)


class SubscribedPanel(SuspendablePanel):
    fail_resume = False
    fail_suspend = False

    def consume(self, frame):
        self.events.append(frame)

    def on_mount(self, view, *, skip_digestion=False):
        super().on_mount(view)
        view.on_frame_change(self.consume)

    def on_suspend(self, view, *, reason, skip_digestion=False):
        view.off_frame_change(self.consume)
        if self.fail_suspend:
            raise RuntimeError("failed to suspend")
        return super().on_suspend(view, reason=reason)

    def on_resume(self, view, state, *, reason, skip_digestion=False):
        super().on_resume(view, state, reason=reason)
        view.on_frame_change(self.consume)
        if self.fail_resume:
            self.draft["radius"] = 99
            raise ValueError("failed after subscribing")

    def on_unmount(self, view, *, skip_digestion=False):
        view.off_frame_change(self.consume)
        super().on_unmount(view)


class FailedMountPanel(SubscribedPanel):
    def on_mount(self, view, *, skip_digestion=False):
        super().on_mount(view)
        raise ValueError("failed after subscribing")


class RedirectPanel(SubscribedPanel):
    def on_mount(self, view, *, skip_digestion=False):
        super().on_mount(view)
        view._mount_addon_panel("endpoint-review", "one")
        raise ValueError("redirected during mount")


@pytest.fixture
def panel_view():
    addons.register(
        AddonSpec(
            name="endpoint-review",
            panels=(
                AddonPanelSpec(id="one", title="one", widget_class=f"{__name__}.EndpointPanel"),
                AddonPanelSpec(id="two", title="two", widget_class=f"{__name__}.SuspendablePanel"),
                AddonPanelSpec(id="frames", title="frames", widget_class=f"{__name__}.SubscribedPanel"),
                AddonPanelSpec(id="failed", title="failed", widget_class=f"{__name__}.FailedMountPanel"),
                AddonPanelSpec(id="redirect", title="redirect", widget_class=f"{__name__}.RedirectPanel"),
            ),
        )
    )
    view = View()
    view.addons.enable("endpoint-review")
    view._endpoint_transfers.register("canvas-peer", "canvas")
    view._endpoint_transfers.register("panel-peer", "panel")
    yield view
    view.close()
    addons.unregister("endpoint-review")


def event(view, kind, endpoint=None, panel="one", **extra):
    view._handle_frontend_event(
        {"event": kind, "addon": "endpoint-review", "panel": panel, "_panel_endpoint_id": endpoint, **extra}
    )


def test_failed_mount_retires_only_its_panel_and_subscription(panel_view):
    from ipywidgets.widgets.widget import _instances

    view = panel_view
    event(view, "panel_navigate", "panel-peer", panel="frames")
    peer = view._active_panel_widgets["panel-peer"][2]
    sent = []
    view.widget.send = lambda message, buffers=None: sent.append(message)
    view._ready = True
    before = set(_instances)
    with pytest.raises(ValueError, match="failed after subscribing"):
        view._mount_addon_panel("endpoint-review", "failed")
    assert view._active_panel_widget is None
    assert set(view._active_panel_widgets) == {"panel-peer"}
    assert view._frame_change_callbacks == [peer.consume]
    assert set(_instances) == before
    assert not [message for message in sent if message.get("panel") == "failed"]
    event(view, "panel_navigate", panel="frames")
    event(view, "panel_unmount", panel="frames")
    assert view._frame_change_callbacks == [peer.consume]
    view.close()
    assert not view._frame_change_callbacks
    assert peer.events.count("discard") == 1


def test_failed_reentrant_mount_leaves_its_replacement_in_charge(panel_view):
    view = panel_view
    with pytest.raises(ValueError, match="redirected during mount"):
        view._mount_addon_panel("endpoint-review", "redirect")
    assert view._active_panel_widget[:2] == ("endpoint-review", "one")
    assert not view._frame_change_callbacks
    assert view._active_panel_widget[2]._view is view


def test_failed_resume_rollback_requires_explicit_discard(panel_view):
    view = panel_view
    event(view, "panel_navigate", panel="frames")
    widget = view._active_panel_widget[2]
    mount_id = widget._mount_id
    event(view, "panel_suspend", panel="frames", mount_id=mount_id, reason="workspace")
    widget.fail_resume = widget.fail_suspend = True
    with pytest.raises(ExceptionGroup, match="Panel mount and cleanup failed") as caught:
        view._mount_addon_panel("endpoint-review", "frames")
    assert [str(e) for e in caught.value.exceptions] == ["failed after subscribing", "failed to suspend"]
    widget.fail_resume = False
    with pytest.raises(RuntimeError, match="Discard"):
        view._mount_addon_panel("endpoint-review", "frames")
    assert not view._frame_change_callbacks
    event(view, "panel_unmount", panel="frames", mount_id=mount_id)
    assert widget._view is None
    assert widget.events.count("discard") == 1


def test_failed_resume_stops_callbacks_and_can_retry_original_draft(panel_view):
    view = panel_view
    event(view, "panel_navigate", panel="frames")
    widget = view._active_panel_widget[2]
    service = view.addons.manager.presentations
    widget.handle = service.prepare(lambda child: None)
    result = service.get(widget.handle)
    for _ in range(3):
        assert view._frame_change_callbacks == [widget.consume]
        event(view, "panel_suspend", panel="frames", mount_id=widget._mount_id, reason="workspace")
        assert not view._frame_change_callbacks
        widget.fail_resume = True
        with pytest.raises(ValueError, match="failed after subscribing"):
            view._mount_addon_panel("endpoint-review", "frames")
        assert not view._frame_change_callbacks
        assert view._active_panel_widget is None and widget._mount_id is None
        assert not result.closed
        widget.fail_resume = False
        event(view, "panel_navigate", panel="frames")
        assert widget.draft == {"radius": 0.3, "unit": "nm"}
        assert service.get(widget.handle) is result
    event(view, "panel_unmount", panel="frames")
    assert not view._frame_change_callbacks
    assert result.closed and widget.events.count("discard") == 1


def test_retained_send_does_not_keep_a_closed_view_or_panel_alive(panel_view):
    with View() as view:
        view.addons.enable("endpoint-review")
        event(view, "panel_navigate")
        owner = ref(view)
        panel = ref(view._active_panel_widget[2])
        send = panel().send
        event(view, "panel_unmount")
    del view
    gc.collect()
    assert owner() is None
    assert panel() is None
    send({"type": "state", "state": {"late": True}})


def test_navigation_and_close_preserve_other_windows(panel_view):
    from ipywidgets.widgets.widget import _instances

    view = panel_view
    for endpoint in (None, "canvas-peer", "panel-peer"):
        event(view, "panel_navigate", endpoint)
    owned = dict(view._active_panel_widgets)
    assert len({id(entry[2]) for entry in owned.values()}) == 3

    event(view, "panel_navigate", panel="two")
    assert owned[None][2]._view is None
    assert view._active_panel_widgets["canvas-peer"] == owned["canvas-peer"]
    event(view, "panel_unmount", panel="one")  # delayed unmount of old host panel
    assert view._active_panel_widget[:2] == ("endpoint-review", "two")

    view._handle_frontend_event({"event": "popup_endpoint_closed", "popup_endpoint_id": "panel-peer"})
    assert owned["panel-peer"][2]._view is None
    event(
        view,
        "addon_panel_action",
        "canvas-peer",
        content={"type": "action", "id": "render", "payload": {"tag": "peer-shape"}},
    )
    assert view.shapes.contains("peer-shape")
    event(view, "panel_navigate", "panel-peer")  # late event cannot recreate a closed popup
    assert "panel-peer" not in view._active_panel_widgets

    remaining = [entry[2] for entry in view._active_panel_widgets.values()]
    registered = [identifier for widget in remaining for identifier in (widget.model_id, widget.layout.model_id)]
    view.close()
    assert not view._active_panel_widgets
    assert all(widget._view is None for widget in remaining)
    assert all(identifier not in _instances for identifier in registered)


def test_actions_require_the_endpoint_and_panel_owner(panel_view):
    view = panel_view
    event(view, "panel_navigate", "canvas-peer")
    action = {"type": "action", "id": "render", "payload": {"tag": "wrong-owner"}}
    event(view, "addon_panel_action", content=action)
    event(view, "addon_panel_action", "canvas-peer", panel="two", content=action)
    assert not view.shapes.contains("wrong-owner")
    event(view, "addon_panel_action", "canvas-peer", content=action)
    assert view.shapes.contains("wrong-owner")


def test_suspend_restores_the_draft_and_keeps_the_result_bound_to_its_source(panel_view):
    view = panel_view
    sent = []
    view.widget.send = lambda message, buffers=None: sent.append(message)
    view._ready = True
    for endpoint in ("canvas-peer", "panel-peer"):
        event(view, "panel_navigate", endpoint, panel="two")
    widget = view._active_panel_widgets["canvas-peer"][2]
    peer = view._active_panel_widgets["panel-peer"][2]
    service = view.addons.manager.presentations
    widget.handle = service.prepare(lambda child: None)
    result = service.get(widget.handle)
    old_mount = widget._mount_id
    old_send = widget.send

    event(view, "panel_suspend", "canvas-peer", panel="two", mount_id=old_mount, reason="workspace")
    assert widget.events == ["mount", ("suspend", "workspace")]
    assert "canvas-peer" not in view._active_panel_widgets
    assert service.get(widget.handle) is result and not result.closed
    assert view._active_panel_widgets["panel-peer"][2] is peer
    widget.draft["radius"] = 99
    before = len(sent)
    widget.push_state({"late": True})
    assert len(sent) == before
    event(view, "panel_navigate", "canvas-peer", panel="two")
    assert view._active_panel_widgets["canvas-peer"][2] is widget
    assert widget._mount_id != old_mount
    assert widget.draft == {"radius": 0.3, "unit": "nm"}
    assert widget.events == ["mount", ("suspend", "workspace"), ("resume", "workspace")]
    before = len(sent)
    old_send({"type": "state", "state": {"late": True}})
    assert len(sent) == before

    action = {"type": "action", "id": "render", "payload": {"tag": "new-sphere"}}
    event(view, "panel_unmount", "canvas-peer", panel="two", mount_id=old_mount)
    event(view, "addon_panel_action", "canvas-peer", panel="two", mount_id=old_mount, content=action)
    assert not view.shapes.contains("new-sphere")
    event(view, "addon_panel_action", "canvas-peer", panel="two", mount_id=widget._mount_id, content=action)
    assert view.shapes.contains("new-sphere")

    event(view, "panel_suspend", "canvas-peer", panel="two", mount_id=widget._mount_id, reason="workspace")
    view._handle_frontend_event({"event": "popup_endpoint_closed", "popup_endpoint_id": "canvas-peer"})
    assert result.closed and widget.events.count("discard") == 1
    assert view._active_panel_widgets["panel-peer"][2] is peer


def test_legacy_panel_refuses_suspension_without_terminal_cleanup(panel_view):
    view = panel_view
    event(view, "panel_navigate", "canvas-peer")
    widget = view._active_panel_widgets["canvas-peer"][2]
    event(view, "panel_suspend", "canvas-peer", mount_id=widget._mount_id, reason="workspace")
    assert view._active_panel_widgets["canvas-peer"][2] is widget
    assert widget._view is view
    event(view, "panel_unmount", "canvas-peer", mount_id=widget._mount_id)
    assert widget._view is None


def test_disable_retires_suspended_panel_and_unpresented_result_once(panel_view):
    view = panel_view
    event(view, "panel_navigate", "canvas-peer", panel="two")
    widget = view._active_panel_widgets["canvas-peer"][2]
    service = view.addons.manager.presentations
    widget.handle = service.prepare(lambda child: None)
    child = service.get(widget.handle)
    event(view, "panel_suspend", "canvas-peer", panel="two", mount_id=widget._mount_id, reason="workspace")
    assert not child.closed
    view.addons.disable("endpoint-review")
    view._handle_frontend_event({"event": "popup_endpoint_closed", "popup_endpoint_id": "canvas-peer"})
    assert child.closed
    assert widget.events.count("discard") == 1
    assert not view._suspended_panel_widgets


def test_invalid_draft_leaves_a_suspended_result_available_for_explicit_discard(panel_view):
    view = panel_view
    event(view, "panel_navigate", panel="two")
    widget = view._active_panel_widget[2]
    service = view.addons.manager.presentations
    widget.handle = service.prepare(lambda child: None)
    result = service.get(widget.handle)
    mount_id = widget._mount_id
    widget.draft = {"oversize": "a" * 65536}

    event(view, "panel_suspend", panel="two", mount_id=mount_id, reason="workspace")
    event(view, "panel_navigate", panel="two")
    assert view._active_panel_widget is None
    assert service.get(widget.handle) is result
    assert not result.closed and "discard" not in widget.events

    event(view, "panel_unmount", panel="two", mount_id=mount_id)
    assert result.closed and widget.events.count("discard") == 1


def test_shared_state_merges_window_updates_and_rejects_a_retired_mount(panel_view):
    view = panel_view
    sent = []
    view.widget.send = lambda message, buffers=None: sent.append(message)
    view._ready = True
    event(view, "panel_navigate")
    event(view, "panel_navigate", "panel-peer")

    def binding():
        return [message["mount_id"] for message in sent if message["op"] == "mount_addon_panel"][-1]

    def update(endpoint, mount, **values):
        event(
            view,
            "addon_panel_action",
            endpoint,
            content={"type": "set_shared_state", "mount_id": mount, "updates": values},
        )

    first_peer = binding()
    primary = view._active_panel_widgets[None][2]
    peer = view._active_panel_widgets["panel-peer"][2]
    primary.set_state({"selection": {"atom": 1}})
    update("panel-peer", first_peer, score=3)
    assert primary.state == peer.state == {"selection": {"atom": 1}, "score": 3}
    assert [
        message["target_endpoint_id"] for message in sent if message.get("content", {}).get("type") == "shared_state"
    ][-2:] == [f"widget-host:{view._binary_session_id}", "panel-peer"]
    assert view.widget.addon_states["endpoint-review"] == primary.state

    event(view, "panel_unmount", "panel-peer")
    event(view, "panel_navigate", "panel-peer")
    current = binding()
    assert current != first_peer
    update("panel-peer", first_peer, score=-1)
    update(None, current, score=-2)
    assert primary.state["score"] == 3
    update("panel-peer", current, score=4)
    assert primary.state["score"] == 4
    raw = primary.state
    raw["selection"]["atom"] = 99
    assert primary.state["selection"]["atom"] == 1

    with View() as other:
        other.addons.enable("endpoint-review")
        event(other, "panel_navigate")
        unrelated = other._active_panel_widgets[None][2]
        assert unrelated.state == {}
        unrelated.set_state({"score": 8})
        assert other._widget is None
        assert primary.state["score"] == 4
        assert other.widget.addon_states["endpoint-review"] == {"score": 8}


@pytest.mark.parametrize("endpoint", [None, "canvas-peer", "panel-peer"])
def test_initial_state_follows_mount_and_is_addressed_to_its_owner(panel_view, endpoint):
    view = panel_view
    sent = []
    view.widget.send = lambda message, buffers=None: sent.append(message)
    view._ready = True
    event(view, "panel_navigate", endpoint)
    # Runtime-only deliveries use the widget transport, without persistence.
    messages = [message for message in sent if message.get("op") in {"mount_addon_panel", "addon_panel_message"}]
    assert [message["op"] for message in messages] == [
        "mount_addon_panel",
        "addon_panel_message",
        "addon_panel_message",
    ]
    owner = f"widget-host:{view._binary_session_id}" if endpoint is None else endpoint
    assert all(message["target_endpoint_id"] == owner for message in messages)
    assert messages[1]["content"] == {"type": "state", "state": {"initial": True}}


def test_primary_widget_emissions_remain_local_with_other_mounted_windows(panel_view):
    view = panel_view
    sent = []
    view.widget.send = lambda message, buffers=None: sent.append(message)
    view._ready = True
    event(view, "panel_navigate")
    primary = view._active_panel_widgets[None][2]
    event(view, "panel_navigate", "canvas-peer")
    peer = view._active_panel_widgets["canvas-peer"][2]
    assert primary is not peer

    sent.clear()
    primary.push_state({"primary": True})
    assert sent == [
        {
            "op": "addon_panel_message",
            "addon": "endpoint-review",
            "panel": "one",
            "mount_id": primary._mount_id,
            "target_endpoint_id": f"widget-host:{view._binary_session_id}",
            "content": {"type": "state", "state": {"primary": True}},
        }
    ]
    sent.clear()
    peer.push_state({"peer": True})
    assert len(sent) == 1
    assert sent[0]["target_endpoint_id"] == "canvas-peer"
    assert sent[0]["content"] == {"type": "state", "state": {"peer": True}}


def test_primary_addon_uses_the_remote_connectors_default_route(panel_view):
    # The real connector/router owns its recipient identity and has no widget-host
    # endpoint. A payload must not invent one inside its valid remote envelope.
    del panel_view  # The fixture owns registration of the real test panel type.
    sent = []
    channel = RemoteViewChannel(sent.append, render_on="client")
    with View(transport=channel) as view:
        endpoint = "browser-client:owner"
        channel.router.register_endpoint(
            endpoint,
            "browser-client",
            {"command-origin", "input-send", "workbench", "render", "structure-receive"},
            actor_id=endpoint,
            actor_kind="human",
        )
        view.addons.enable("endpoint-review")
        view._ready = True
        event(view, "panel_navigate")
        messages = [item for item in sent if item["action"] in {"mount_addon_panel", "addon_panel_message"}]
        assert [item["action"] for item in messages] == [
            "mount_addon_panel",
            "addon_panel_message",
            "addon_panel_message",
        ]
        assert channel.router.projection_endpoint_ids() == (endpoint,)
        assert all("targetEndpointId" not in item for item in messages)
        assert all("target_endpoint_id" not in item["payload"] for item in messages)
        assert messages[1]["payload"]["content"] == {"type": "state", "state": {"initial": True}}


def test_late_retired_widget_messages_do_not_reach_its_replacement(panel_view):
    view = panel_view
    sent = []
    view.widget.send = lambda message, buffers=None: sent.append(message)
    view._ready = True
    event(view, "panel_navigate", "canvas-peer")
    retired = view._active_panel_widgets["canvas-peer"][2]
    event(view, "panel_navigate", "canvas-peer", panel="two")
    sent.clear()
    retired.push_state({"late": True})
    assert sent == []
    current = view._active_panel_widgets["canvas-peer"][2]
    current.push_state({"current": True})
    assert sent[-1]["content"] == {"type": "state", "state": {"current": True}}
