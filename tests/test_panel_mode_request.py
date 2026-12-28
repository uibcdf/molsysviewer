from molsysviewer import AddonPanelSpec, AddonSectionSpec, AddonSpec, AddonWorkspaceSpec, View, addons


def test_initial_workspace_panel_follows_catalog_once_on_the_primary():
    with View() as view:
        view.set_workspace("other")
        view.set_panel_mode("addons")
        view.set_workspace("topomt")
        view.set_workspace_panel("topo", workspace="topomt")
        view.set_workspace_panel("overview")
        sent = []
        send = view.widget.send

        def observe(message, buffers=None):
            sent.append(message)
            return send(message, buffers=buffers)

        view.widget.send = observe
        navigation = {"set_panel_mode", "set_workspace", "set_workspace_panel"}
        assert not any(message["op"] in navigation for message in view._build_static_export_snapshot())
        view._handle_frontend_event({"event": "ready", "canvas_mount_id": "retired"})
        assert sent == []
        view._handle_frontend_event({"event": "ready"})
        assert [message for message in sent if message["op"] in navigation] == [
            {
                "op": "set_workspace_panel",
                "workspace": "topomt",
                "panel": "overview",
                "target_endpoint_id": f"widget-host:{view._binary_session_id}",
            }
        ]
        ops = [message["op"] for message in sent]
        assert ops.index("set_addon_runtime_summary") < ops.index("set_workspace_panel")
        sent.clear()
        view._handle_frontend_event({"event": "ready"})
        assert not any(message["op"] in navigation for message in sent)


def test_panel_feedback_never_navigates_a_new_endpoint():
    with View() as view:
        for workspace, panel in (("core", None), ("topomt", "addons")):
            feedback = {
                "event": "panel_mode_state",
                "workspace": workspace,
                "panel": panel,
                "expanded": panel is not None,
                "workspace_panel": "topo" if panel else None,
            }
            view._handle_frontend_event(feedback)
            for snapshot in (
                view.build_popup_scene_snapshot("canvas"),
                view.build_popup_scene_snapshot("canvas", include_molecular=False),
                view.build_popup_scene_snapshot("panel"),
                view._build_embedded_runtime_snapshot(),
                view._build_static_export_snapshot(),
            ):
                ops = {message["op"] for message in snapshot}
                assert "set_addon_runtime_summary" in ops
                assert ops.isdisjoint({"set_panel_mode", "set_workspace", "set_workspace_panel"})
            assert view.get_panel_mode_state() == feedback


def test_initial_workspace_can_be_replaced_and_collapsed_before_ready():
    with View() as view:
        view.set_workspace_panel("topo", workspace="topomt")
        view.set_workspace("core")
        view.set_panel_mode("navigate")
        view.set_panel_mode(None, expanded=False)
        sent = []
        view.widget.send = sent.append
        view._handle_frontend_event({"event": "ready"})
        assert [message["op"] for message in sent if message["op"].startswith(("set_workspace", "set_panel_mode"))] == [
            "set_workspace",
            "set_panel_mode",
        ]
        assert next(message for message in sent if message["op"] == "set_workspace")["workspace"] == "core"
        assert next(message for message in sent if message["op"] == "set_panel_mode")["expanded"] is False


def test_set_panel_mode_sends_message():
    view = View(debug_js=True)
    view._ready = True  # noqa: SLF001
    sent = []

    view.widget.send = lambda msg: sent.append(msg)  # type: ignore[assignment]

    view.set_panel_mode("navigate")
    view.set_panel_mode("addons")
    view.set_panel_mode(None, expanded=False)

    assert sent == [
        {"op": "set_panel_mode", "panel": "navigate", "expanded": True},
        {"op": "set_panel_mode", "panel": "addons", "expanded": True},
        {"op": "set_panel_mode", "panel": None, "expanded": False},
    ]


def test_set_workspace_sends_message():
    view = View(debug_js=True)
    view._ready = True  # noqa: SLF001
    sent = []

    view.widget.send = lambda msg: sent.append(msg)  # type: ignore[assignment]

    view.set_workspace("core")
    view.set_workspace("topomt")

    assert sent == [
        {"op": "set_workspace", "workspace": "core"},
        {"op": "set_workspace", "workspace": "topomt"},
    ]


def test_set_workspace_panel_sends_message():
    view = View(debug_js=True)
    view._ready = True  # noqa: SLF001
    sent = []

    view.widget.send = lambda msg: sent.append(msg)  # type: ignore[assignment]

    view.set_workspace_panel("topo", workspace="topomt")
    view.set_workspace_panel("overview")

    assert sent == [
        {"op": "set_workspace_panel", "panel": "topo", "workspace": "topomt"},
        {"op": "set_workspace_panel", "panel": "overview", "workspace": None},
    ]


def test_set_panel_mode_is_kept_in_test_message_log():
    view = View(debug_js=True)

    view.set_panel_mode("navigate")
    view.set_panel_mode("addons")
    view.set_panel_mode(None, expanded=False)

    assert view._test_message_log[-3:] == [  # noqa: SLF001
        {"op": "set_panel_mode", "panel": "navigate", "expanded": True},
        {"op": "set_panel_mode", "panel": "addons", "expanded": True},
        {"op": "set_panel_mode", "panel": None, "expanded": False},
    ]


def test_set_workspace_is_kept_in_test_message_log():
    view = View(debug_js=True)

    view.set_workspace("core")
    view.set_workspace("topomt")

    assert view._test_message_log[-2:] == [  # noqa: SLF001
        {"op": "set_workspace", "workspace": "core"},
        {"op": "set_workspace", "workspace": "topomt"},
    ]


def test_set_workspace_panel_is_kept_in_test_message_log():
    view = View(debug_js=True)

    view.set_workspace_panel("topo", workspace="topomt")
    view.set_workspace_panel("overview")

    assert view._test_message_log[-2:] == [  # noqa: SLF001
        {"op": "set_workspace_panel", "panel": "topo", "workspace": "topomt"},
        {"op": "set_workspace_panel", "panel": "overview", "workspace": None},
    ]


def test_get_panel_mode_state_returns_last_frontend_state():
    view = View(debug_js=True)

    payload = {
        "event": "panel_mode_state",
        "panel": "addons",
        "expanded": True,
        "workspace": "topomt",
        "workspace_panel": "topo",
    }
    view._handle_frontend_event(payload)  # noqa: SLF001

    assert view.get_panel_mode_state() == payload


def test_get_panel_mode_state_pretty_returns_json():
    view = View(debug_js=True)
    view._handle_frontend_event(  # noqa: SLF001
        {
            "event": "panel_mode_state",
            "panel": "navigate",
            "expanded": True,
            "workspace": "core",
            "workspace_panel": "navigate",
        }
    )

    pretty = view.get_panel_mode_state(pretty=True)

    assert isinstance(pretty, str)
    assert '"workspace": "core"' in pretty


def test_workspace_catalog_and_panels_follow_effective_runtime():
    addons.clear()
    try:
        addons.register(
            AddonSpec(
                name="topomt",
                workspaces=(AddonWorkspaceSpec(id="topomt", title="TopoMT", entry_panel="topo"),),
                panels=(AddonPanelSpec(id="topo", title="Topo", entry="topomt.panel.topo"),),
                addon_sections=(AddonSectionSpec(id="summary", title="Summary", entry="topomt.section.summary"),),
            )
        )
        view = View(debug_js=True)

        assert view.workspace_catalog() == [
            {"id": "core", "title": "Core", "subtitle": "Navigate + Workbench", "active": False},
            {
                "id": "topomt",
                "title": "TopoMT",
                "entry_panel": "topo",
                "description": None,
                "order": 0,
                "meta": {},
                "addon": "topomt",
                "subtitle": "1 panel · 1 section",
                "active": False,
            },
        ]
        assert view.workspace_panels() == [
            {"id": "navigate", "title": "Navigate", "active": False},
            {"id": "addons", "title": "Add-ons", "active": False},
        ]
        assert view.workspace_panels("topomt") == [
            {
                "id": "topo",
                "title": "Topo",
                "description": None,
                "entry": "topomt.panel.topo",
                "addon": "topomt",
                "workspace": "topomt",
                "active": False,
            }
        ]
        assert view.workspace_sections("topomt") == [
            {
                "id": "summary",
                "title": "Summary",
                "entry": "topomt.section.summary",
                "target_panel": "addons",
                "order": 0,
                "meta": {},
                "addon": "topomt",
                "workspace": "topomt",
            }
        ]
        assert view.workspace_sections("core") == []
        assert view.workspace_panels("missing") == []
    finally:
        addons.clear()


def test_workspace_catalog_and_panels_reflect_active_runtime_state():
    addons.clear()
    try:
        addons.register(
            AddonSpec(
                name="topomt",
                workspaces=(AddonWorkspaceSpec(id="topomt", title="TopoMT", entry_panel="topo"),),
                panels=(AddonPanelSpec(id="topo", title="Topo", entry="topomt.panel.topo"),),
            )
        )
        view = View(debug_js=True)
        view._handle_frontend_event(  # noqa: SLF001
            {
                "event": "panel_mode_state",
                "panel": "addons",
                "expanded": True,
                "workspace": "topomt",
                "workspace_panel": "topo",
            }
        )

        assert view.workspace_catalog() == [
            {"id": "core", "title": "Core", "subtitle": "Navigate + Workbench", "active": False},
            {
                "id": "topomt",
                "title": "TopoMT",
                "entry_panel": "topo",
                "description": None,
                "order": 0,
                "meta": {},
                "addon": "topomt",
                "subtitle": "1 panel",
                "active": True,
            },
        ]
        assert view.workspace_panels("topomt") == [
            {
                "id": "topo",
                "title": "Topo",
                "description": None,
                "entry": "topomt.panel.topo",
                "addon": "topomt",
                "workspace": "topomt",
                "active": True,
            }
        ]
    finally:
        addons.clear()


def test_workspace_runtime_aggregates_state_catalog_and_current_panels():
    addons.clear()
    try:
        addons.register(
            AddonSpec(
                name="topomt",
                workspaces=(AddonWorkspaceSpec(id="topomt", title="TopoMT", entry_panel="topo"),),
                panels=(AddonPanelSpec(id="topo", title="Topo", entry="topomt.panel.topo"),),
            )
        )
        view = View(debug_js=True)
        view._handle_frontend_event(  # noqa: SLF001
            {
                "event": "panel_mode_state",
                "panel": "addons",
                "expanded": True,
                "workspace": "topomt",
                "workspace_panel": "topo",
            }
        )

        assert view.workspace_runtime() == {
            "state": {
                "event": "panel_mode_state",
                "panel": "addons",
                "expanded": True,
                "workspace": "topomt",
                "workspace_panel": "topo",
            },
            "current_workspace": "topomt",
            "current_workspace_record": {
                "id": "topomt",
                "title": "TopoMT",
                "entry_panel": "topo",
                "description": None,
                "order": 0,
                "meta": {},
                "addon": "topomt",
                "subtitle": "1 panel",
                "active": True,
            },
            "workspaces": [
                {"id": "core", "title": "Core", "subtitle": "Navigate + Workbench", "active": False},
                {
                    "id": "topomt",
                    "title": "TopoMT",
                    "entry_panel": "topo",
                    "description": None,
                    "order": 0,
                    "meta": {},
                    "addon": "topomt",
                    "subtitle": "1 panel",
                    "active": True,
                },
            ],
            "current_panels": [
                {
                    "id": "topo",
                    "title": "Topo",
                    "description": None,
                    "entry": "topomt.panel.topo",
                    "addon": "topomt",
                    "workspace": "topomt",
                    "active": True,
                }
            ],
            "current_panel": {
                "id": "topo",
                "title": "Topo",
                "description": None,
                "entry": "topomt.panel.topo",
                "addon": "topomt",
                "workspace": "topomt",
                "active": True,
            },
            "current_sections": [],
        }
    finally:
        addons.clear()


def test_workspace_runtime_includes_current_sections():
    addons.clear()
    try:
        addons.register(
            AddonSpec(
                name="topomt",
                workspaces=(AddonWorkspaceSpec(id="topomt", title="TopoMT", entry_panel="topo"),),
                panels=(AddonPanelSpec(id="topo", title="Topo", entry="topomt.panel.topo"),),
                addon_sections=(AddonSectionSpec(id="summary", title="Summary", entry="topomt.section.summary"),),
            )
        )
        view = View(debug_js=True)
        view._handle_frontend_event(  # noqa: SLF001
            {
                "event": "panel_mode_state",
                "panel": "addons",
                "expanded": True,
                "workspace": "topomt",
                "workspace_panel": "topo",
            }
        )

        runtime = view.workspace_runtime()

        assert runtime["current_workspace_record"] == {
            "id": "topomt",
            "title": "TopoMT",
            "entry_panel": "topo",
            "description": None,
            "order": 0,
            "meta": {},
            "addon": "topomt",
            "subtitle": "1 panel · 1 section",
            "active": True,
        }
        assert runtime["current_panel"] == {
            "id": "topo",
            "title": "Topo",
            "description": None,
            "entry": "topomt.panel.topo",
            "addon": "topomt",
            "workspace": "topomt",
            "active": True,
        }
        assert runtime["current_sections"] == [
            {
                "id": "summary",
                "title": "Summary",
                "entry": "topomt.section.summary",
                "target_panel": "addons",
                "order": 0,
                "meta": {},
                "addon": "topomt",
                "workspace": "topomt",
            }
        ]
    finally:
        addons.clear()


def test_workspace_runtime_pretty_returns_json():
    addons.clear()
    try:
        addons.register(
            AddonSpec(
                name="topomt",
                workspaces=(AddonWorkspaceSpec(id="topomt", title="TopoMT", entry_panel="topo"),),
                panels=(AddonPanelSpec(id="topo", title="Topo", entry="topomt.panel.topo"),),
                addon_sections=(AddonSectionSpec(id="summary", title="Summary", entry="topomt.section.summary"),),
            )
        )
        view = View(debug_js=True)
        view._handle_frontend_event(  # noqa: SLF001
            {
                "event": "panel_mode_state",
                "panel": "addons",
                "expanded": True,
                "workspace": "topomt",
                "workspace_panel": "topo",
            }
        )

        runtime = view.workspace_runtime(pretty=True)

        assert isinstance(runtime, str)
        assert '"current_workspace": "topomt"' in runtime
        assert '"workspace_panel": "topo"' in runtime
        assert '"current_sections"' in runtime
    finally:
        addons.clear()
