# Add-On Panel Widget Contract

Last update: 2026-12-26

This document defines the architectural decision and implementation contract for
**interactive add-on panels** in MolSysViewer.

It is the answer to the question: *how does an add-on contribute a real
interactive panel — with sliders, inputs, plots, and domain controls — that
works identically from the Python API and from the canvas panel mode?*

## Status

- **Architecture**: decided and stable.
- **Contract**: defined and implemented.
- **Implementation**: complete. All three host requirements below are done and
  tested as of 2026-04-17.
- **First proof**: `ElastNetMTModelPanel` in `molsysviewer_elastnetmt/panels/model.py`
  is the first `AddonPanelWidget` subclass in production. 12 integration tests pass.

## Navigation before first display

Python can select a workspace or panel before a live canvas attaches. The
first primary mount receives the latest destination after the add-on catalog
and the molecular projection. A relative panel request uses the preceding
workspace. A later visibility request can collapse the destination.
For an explicit add-on panel, the frontend resolves the destination before
requesting a widget. It asks for the selected widget once, even when that
panel is also the workspace entry point. An unknown panel keeps the usual
workspace fallback.
This request belongs to the initial live display. It does not override
subsequent user navigation on reconnect, in popups or in static exports.

## Workspace availability without a molecular system

Studio and Add-ons are reachable on an empty canvas, a shape-only scene and a
molecular scene. Registration and `view.addons.enable(name)` use the existing
public lifecycle. The user opens the panel control, selects Add-ons and then the
registered workspace; an add-on can render absolute geometry before any `view.load`.
There is no host-wide molecular prerequisite and no dummy MolSys requirement.
Individual operations that require atoms retain their own disabled state/reason.

The welcome card is quick-start guidance for a genuinely empty, closed canvas.
It is absent while a workspace is open or loading is pending, and when molecular
data or live scene geometry exists. Hidden representations still belong to the
scene. Deleted cells and registry metadata alone do not count as geometry.
Closing the workspace restores guidance only if the scene is genuinely empty.
This rule is identical in the original and canvas popup; a panel-only popup
never displays a welcome card. Clearing an add-on's output must use its owned
tags and preserve caller-owned shapes, as in the existing public ownership contract.

The bounded guard is `molsysviewer/js/tests/e2e/panel-popup-welcome.e2e.ts`:
a real public add-on sends Render/Clear through Python, remounts after workspace
navigation, preserves an unrelated sphere and works in both popup types before
loading real dialanine. Its notebook transport is adapted for Playwright; this
is not a claim about every third-party provider or every live Jupyter host.

### Independent window ownership

Canonical canvas and panel bootstrap projections carry the current addon
catalogue and selection-dependent context items. A canvas opened after discovery
must offer the same registered addons without forcing rediscovery. This metadata
is defensively copied and does not contain another endpoint's live widget or
confirmation state. Static export builds the shared addon projection once.
`tests/test_popup_snapshot.py::test_canvas_popup_inherits_current_addon_catalogue_without_replaying_widgets`
guards this boundary; actual Jupyter receiving is recorded separately.

Each live window owns its mounted Python addon widget. Navigating or closing a
panel in one window tears down only that window's instance. Actions must match
both its endpoint and its addon/panel identifiers; late events from a closed
popup cannot recreate it. Popup endpoint identity comes from the existing
validated host channel, not a client-supplied owner identifier.

Each ESM mount and panel-local message is addressed to its owning window
and excluded from shared scene replay. ESM render completes before the
initial `on_mount` message is consumed. Scientific mutations use the shared
Python view and its public API. Shared add-on state is projected separately
to every current mount of that add-on on the same view.

An add-on can opt into workspace suspension by implementing both
`on_suspend(view, reason=...)` and `on_resume(view, state, reason=...)`.
The first hook retires panel-local subscriptions and reviews and saves a
JSON draft of up to 64 KiB. The host detaches its browser binding and keeps
the Python widget on the original view. The second hook receives a copy
of the draft and current view. Its messages go out after the new mount.

Mounted browser controls carry the mount ID on panel actions and unmounts.
The host checks it together with the endpoint and panel name. An earlier
binding cannot deliver an action or replace the current panel state.
Discarding a suspended panel, disabling the add-on, or closing its endpoint
runs terminal cleanup. If suspension fails, the host holds the result and
reports the failure. The panel can still be discarded explicitly.

`view.close()` releases all window-owned widgets and layouts. These rules are
guarded by `tests/test_addon_panel_endpoints.py`, the popup replay unit test and
the real Render/Clear/navigation/closing browser scenario above.

### Client-rendered remote sessions

`RemoteSessionService(render_on="client")` serves the ESM for each registered
panel mount as an authenticated JavaScript resource on the session origin.
The client keeps `script-src 'self'`. Each mount receives a fresh module URL,
so module state follows the panel instance. The service keeps a bounded set
of recent mounts for in-flight imports and clears it when the client detaches.
The add-on uses the ordinary `AddonPanelWidget` contract. Gateway tests cover
access and retirement. `npm run test:e2e:remote-client-rendering -- --addon-panel`
covers initial Python state, cleanup and remount in Chromium.
[MolSysViewer #390](https://git.uibcdf.org/MolI/molsysviewer/issues/390)

## Context

### Render content, diagnostics and managed synchronization

The host mounts `_css` in its own wrapper outside the replaceable ESM render
element. Initial or later content replacement must preserve the stylesheet;
normal widget teardown removes it after ESM cleanup. Selectors remain scoped
by the addon author, without a shadow-root isolation promise.

Inherited host `push_state`/`set_state` transport helpers can publish metadata
during pending/failed synchronization or a foreign molecular read. The exemption
identifies the host implementation, not a consumer method name. Scene commands
and addon actions retain their managed-edit pause and endpoint lifetime checks.

`viewer:system-sync-changed` publishes immutable scalar status metadata to
mounted panels: state, operation_id, target_revision, integration_revision,
pending_operations and reason. Consumers dispose subscriptions, invalidate
transient reviews and requery as needed. This is managed-state notification,
not automatic observation of arbitrary molecular writes. The frontend event
never replaces an atomic Python precondition. See the maintained
[authoring reference](../docs/content/developer/addons.md#3-panel-state-isolation).

The CSS replacement and notification guard is
`molsysviewer/js/tests/unit/addon-panel-lifecycle.test.ts`; metadata recovery is
guarded by `tests/test_addon_panel_pending_state.py`.

## Original design context

The current add-on host (`molsyssuite_addon_direction.md`) supports workspaces,
panel specs, context actions, workbench sections, and lifecycle hooks. Panel
specs register a name and an `entry` string, but the host does not yet render
their content as interactive UI. The `elastnetmt_addon_follow_up.md` already
flags "a richer parameter-editing surface" as the next open item.

This document closes that gap.

## The Core Decision: anywidget-Based Panel Embedding

Add-on panels use **anywidget** as the embedding mechanism.

Each panel contributed by an add-on is an `AddonPanelWidget` — a thin anywidget
subclass. The add-on author writes HTML/CSS/JS for the panel UI. MolSysViewer
embeds that widget in its panel host area when the user navigates to that panel.

**Why anywidget:**

- MolSysViewer is already anywidget. Same technology, no new dependencies.
- The same communication channel (JSON messages over the widget protocol)
  already exists between Python and the canvas. Panel ↔ Python uses the same
  model.

*Clarification (2026-07-31):* "the same model" means the same anywidget
transport, **not** the same wire format. Since the runtime envelope landed, the
viewer's own channel wraps every message in a `RuntimeEnvelope` and routes it
through `WidgetRuntimeRouter`, which owns identity, direction and command
deduplication. The add-on panel channel is deliberately **not** enveloped: it
carries a small `{type: "action" | "query"}` vocabulary and terminates in
`handle_action(view, ...)`, which calls the **public Python API**. Authority is
preserved for the reason `engineering_rules.md` §1 gives — a capability is a
public Python method first — so an add-on mutates the viewer the same way a user
does in a cell, and inherits history and checkpoints for free. Do not "upgrade"
this channel to envelopes: enveloping exists to arbitrate a channel with several
endpoints (canvas, popups, Qt) competing to mutate one viewer. A panel widget is
a single endpoint talking to Python, and the envelope would buy it nothing.
- Notebook hosts and their connected popups route panel actions to the same
  Python authority. Standalone Qt remains experimental and has separate
  qualification; source browser guards do not certify that host.
- Add-on authors only need HTML/CSS/JS — no MolSysViewer TypeScript knowledge
  required.
- Python stays the owner of all scientific logic and viewer state. The panel is
  UI only.
- The model is sandboxed and testable independently of the canvas.

**Why not a declarative schema:**

A declarative schema (describing UI as a dict/dataclass from Python) becomes a
DSL bottleneck. Every new UI pattern requires extending the schema in
MolSysViewer core. anywidget gives full expressiveness without core changes.

**Future extension — bundle JS panels:**

anywidget covers the ecosystem use case (Python developers, Jupyter context).
For future add-ons that need richer frontend integration (e.g. a 3D renderer
inside the panel), the host can later support registered JS bundles through the
same panel slot. anywidget panels and JS-bundle panels are not in conflict; the
host dispatches based on panel type. Add-ons written for anywidget panels do not
need to change. See the "Future Extension" section below.

## The AddonPanelWidget Base Class

MolSysViewer provides a base class:

```python
from molsysviewer.addons import AddonPanelWidget

class MyDomainPanel(AddonPanelWidget):
    # Standard anywidget fields
    _esm: str   # the JS module (ESM format)
    _css: str   # optional CSS

    def handle_action(self, view, action_id: str, payload: dict) -> None:
        """Called when the panel sends an action message to Python."""
        ...

    def on_mount(self, view) -> None:
        """Called when the panel is embedded in the canvas panel area."""
        ...

    def on_unmount(self, view) -> None:
        """Called when the user navigates away from this panel."""
        ...
```

`AddonPanelWidget` is a thin anywidget subclass that:

- handles the message routing from JS to `handle_action`
- holds a reference to the current `view` after mounting
- exposes the `state` property and `set_state(updates: dict)` for two-way synchronized state management (recommended)
- exposes `push_state(state: dict)` to push legacy one-way state updates to the JS side
- exposes `request_context()` to request the current viewer context snapshot

## Communication Protocol

MolSysViewer supports two communication patterns between the Python backend and the JavaScript frontend panel:
1. **Two-Way State Synchronization (Recommended)**: A reactive, Backbone-like state sync model where properties are automatically shared and synchronized, allowing direct gets, sets, and property-specific change listeners.
2. **Message-Driven Actions (Legacy / Direct)**: A message-passing model where the frontend sends explicit action intents to Python, and Python can optionally push state snapshots back.

---

### 1. Two-Way State Synchronization (Recommended)

This pattern provides a modern, reactive programming model similar to standard `anywidget` state synchronization, but with automatic namespace isolation and environment fallback.

#### The State Synchronization Mechanism

Each view owns a dictionary per add-on. A panel reads a detached snapshot
and merges changes by key. The first mount receives the current snapshot.
Later updates are sent to the live mounts of that add-on with their
mount identity and the current state revision. A retired panel's write
cannot change the view, even after the same panel reopens in the same window.

The widget's `addon_states` trait remains a read projection for existing
consumers. Scientific results and persistent work files have their own
contracts. A connected popup uses the same view-owned state as the primary
panel. A browser-only export can keep local UI values for its own display.
Standalone Qt qualification remains separate.

#### Python API (Backend)
The Python panel class can read, update, and react to state changes using the `state` property and `set_state` method:

```python
# Reading state
current_cutoff = self.state.get("cutoff", 7.0)

# Updating state (triggers automatic synchronization and reactive JS listeners)
self.set_state({
    "cutoff": 7.5,
    "n_nodes": 247,
    "active_mode_index": 2
})
```

#### JavaScript/TypeScript API (Frontend)
The frontend receives a mock Backbone `model` proxy that matches standard `anywidget` syntax. Panel developers can use `get`, `set`, and reactive `on("change:key")` listeners:

```js
// Inside the ESM render function
export function render({ model, el }) {
    // 1. Read state
    const currentCutoff = model.get("cutoff") || 7.0;

    // 2. React to specific state changes (from Python or JS)
    model.on("change:cutoff", (model, value) => {
        console.log("Cutoff changed to:", value);
        updateCutoffUI(value);
    });

    // 3. Update state (synchronizes back to Python automatically)
    el.querySelector("input.cutoff").addEventListener("input", (e) => {
        model.set("cutoff", parseFloat(e.target.value));
    });
}
```

#### 1.1 Local Frontend Event Bus (Zero-Latency Notifications)

For high-frequency or interactive synchronization (such as updating an energy plot during trajectory playback or coordinate displays on camera movement), panels can subscribe directly to the local event bus of the viewer without going through Python.

The proxy `model` forwards the following local event triggers under the `"viewer:"` namespace:

- `"viewer:frame-changed"`: Fired when the active conformation structure/frame changes. Receives the `frameIndex` (number) as the argument.
- `"viewer:selection-changed"`: Fired when the active selection changes. Receives the list of selected atom indices (number[]) as the argument.
- `"viewer:camera-moved"`: Fired when the camera position, focus, or zoom changes. Receives the camera state object (snapshot).

```js
export function render({ model, el }) {
    // Zero-latency local subscription (runs in the browser at 60 FPS, < 1ms latency)
    model.on("viewer:frame-changed", (frameIndex) => {
        updateInteractivePlot(frameIndex);
    });

    model.on("viewer:camera-moved", (cameraState) => {
        updateCameraCoordinateDisplay(cameraState.position);
    });
}
```

> [!IMPORTANT]
> **Automatic Cleanup**: To prevent memory leaks in persistent Jupyter environments, the MolSysViewer controller automatically purges all `"viewer:*"` subscriptions registered on the proxy `model` when the panel is unmounted or the active workspace is switched. Panel developers do not need to manually write clean-up logic for these local event listeners.

---

### 2. Message-Driven Actions & Message Passing

For explicit operations or calling specific scientific methods in Python, the message-driven pattern is highly appropriate.

#### Panel → Python: Actions
The panel sends a standardized action message using the model proxy:

```js
// Inside _esm
model.send({
    type: "action",
    id: "compute-gnm",           // action identifier
    payload: { cutoff: 7.5 }    // action-specific data
});
```

MolSysViewer routes this to `handle_action(view, "compute-gnm", {"cutoff": 7.5})`.

The action handler calls viewer APIs and/or add-on runtime methods directly:

```python
def handle_action(self, view, action_id, payload):
    if action_id == "compute-gnm":
        from molsysviewer_elastnetmt.adapters.contacts import render_contact_network
        render_contact_network(view, cutoff=f"{payload['cutoff']} angstroms")
        
        # Synchronize new state to the frontend
        self.set_state({
            "cutoff": payload["cutoff"],
            "contacts_rendered": True
        })
```

#### Python → Panel: Legacy State Updates (One-way)
For backward compatibility, Python can push state snapshots directly via `push_state`:

```python
self.push_state({
    "model_kind": "gnm",
    "cutoff": "7.5 angstroms",
})
```

In the frontend, these are received as custom messages:

```js
model.on("msg:custom", (msg) => {
    if (msg.type === "state") {
        render(msg.state);
    }
});
```

The state schema is owned by the add-on. MolSysViewer does not inspect it.

### Viewer Context Bridge

The panel can request a minimal viewer context snapshot:

```js
model.send({ type: "query", id: "viewer.context" });
```

Python responds with a standardized context dict:

```python
{
    "has_system": True,
    "n_structures": 1,
    "active_selection": {
        "n_atoms": 43,
        "target_level": "group"
    },
    "workspace": "elastnetmt"
}
```

The context bridge is intentionally narrow. It answers "what is loaded and
selected" without exposing MolSysViewer internals to the add-on panel.

MolSysViewer also pushes context automatically on mount so the panel can
initialize correctly without an explicit request.

## Panel Lifecycle

```
user navigates to panel
        ↓
MolSysViewer resolves AddonPanelSpec.entry
        ↓
instantiates AddonPanelWidget bound to current view
        ↓
on_mount(view) called → Python can pre-populate state
        ↓
push_state() sends initial state to JS
        ↓
MolSysViewer embeds widget in panel host area
        ↓
[user interacts — action ↔ state cycle]
        ↓
user navigates away
        ↓
on_unmount(view) called → Python can clean up
        ↓
widget removed from panel host
```

Panels are instantiated per navigation, not per session. If the add-on needs to
cache expensive computation across panel navigations, it should store that in
the `ElastNetMTAddonRuntime` (or equivalent runtime object on the view), not
inside the panel widget itself.

## Relationship with Context Actions

Context actions (`on_context_action`) and panel actions (`handle_action`) are
two independent paths to the same Python logic.

Best practice: implement the science in a shared adapter function, and call it
from both paths:

```python
# adapter function — shared
def _do_show_contact_network(view, cutoff):
    render_contact_network(view, cutoff=cutoff)

# context action path
def on_context_action(view, action_id, payload):
    if action_id == "show-contact-network":
        _do_show_contact_network(view, cutoff=runtime.cutoff)

# panel action path
def handle_action(self, view, action_id, payload):
    if action_id == "compute-gnm":
        _do_show_contact_network(view, cutoff=payload["cutoff"])
        self.push_state(self._build_state(view))
```

This ensures that the API, context actions, and the panel all produce the same
result and that the viewer state remains reproducible regardless of how the
action was triggered.

## AddonPanelSpec Changes

The existing `AddonPanelSpec` gains one new optional field:

```python
AddonPanelSpec(
    id="model",
    title="Model",
    entry="molsysviewer_elastnetmt.panels.model",   # existing
    widget_class="molsysviewer_elastnetmt.panels.ElastNetMTModelPanel",  # new
    description="Model parameters and node selection.",
    order=10,
)
```

- `entry` continues to resolve to Python callables for workbench section helpers
  (existing behavior).
- `widget_class` is the new field: a dotted path to the `AddonPanelWidget`
  subclass for this panel. When present, MolSysViewer instantiates and embeds
  that widget when the user navigates to the panel.
- `widget_class` is optional. A panel without it continues to behave as before
  (workbench section summary only).

## Host Requirements (MolSysViewer side)

The following work has been fully implemented in MolSysViewer to support this contract:

1. **`AddonPanelWidget` base class** in `molsysviewer/addons.py`: ✓
   - Subclass of anywidget's `AnyWidget`.
   - `state` property and `set_state(updates: dict)` for namespace-isolated synchronized state.
   - `push_state(state: dict)` method (legacy one-way).
   - `request_context()` method.
   - Message routing to `handle_action`.
   - `on_mount` / `on_unmount` hooks.

2. **Panel widget resolver** `ViewAddonsManager.resolve_panel_widget(addon, panel)`: ✓
   - Imports and instantiates the `widget_class` bound to the current view when a user navigates to the panel.

3. **Panel host embedding and state proxy** in the TS canvas: ✓
   - `workspaceAddonWidgetHost` div inside `WorkbenchPanel`.
   - Dynamic ESM import in `viewer-controller.ts`. Client-rendered remote sessions use a same-origin module URL. Local widget transports use a Blob URL.
   - Backbone-compatible model proxy simulating `model.get()`, `model.set()`, and `model.on("change:key")` listeners.
   - State updates use the current mount and send changed keys through
     the active panel route. View-owned snapshots drive the panel listeners.
   - Browser-only exports retain a local state store. A mount without the
     current shared-state fields uses the legacy state proxy.
   - Clean unmount on panel navigation or workspace switch.

4. **Viewer context response** in `viewer/core.py`: ✓
   - `panel_navigate` event → `_mount_addon_panel`
   - `panel_unmount` event → `_unmount_addon_panel`
   - `addon_panel_action` event → routes to active widget.
   - Context pushed automatically on mount.

5. **View-owned panel state** in `molsysviewer/addons.py`: ✓
   - Stores state by add-on and publishes a revisioned snapshot to each
     current mount. The main widget receives a compatibility projection.

## Add-On Author Requirements

To contribute an interactive panel, the add-on author:

1. Subclasses `AddonPanelWidget` from `molsysviewer.addons`
2. Writes `_esm` (and optionally `_css`) for the panel UI
3. Implements `handle_action(view, action_id, payload)` (if message-driven actions are needed)
4. Uses `self.state` and `self.set_state(...)` in Python, and standard Backbone `model.get()`, `model.set()`, and `model.on("change:key")` in JavaScript to read, write, and react to state changes in a fully synchronized manner.
5. Optionally implements `on_mount` to send initial state or configure the panel
6. Registers the class via `widget_class` in `AddonPanelSpec`

No TypeScript or MolSysViewer-internal knowledge is required. The add-on author works entirely in Python + HTML/CSS/JS.

## Future Extension: Bundle JS Panels

Once the anywidget path is stable, the host can add support for panels backed by a registered JS bundle. The extension is additive:

```python
AddonPanelSpec(
    id="modes",
    title="Modes",
    entry="molsysviewer_elastnetmt.panels.modes",
    widget_class="molsysviewer_elastnetmt.panels.ElastNetMTModesPanel",  # anywidget
    # future:
    # js_bundle="molsysviewer_elastnetmt/panels/modes.js",  # JS bundle alternative
)
```

The host dispatches based on which field is present. anywidget panels and JS-bundle panels coexist without conflict. Add-ons using `widget_class` do not need changes when JS-bundle support is added.

## Design Constraints

- **Python owns the logic.** The panel sends intents (actions or state changes), never commands to the viewer directly. Python is the orchestrator.
- **State is synchronized and namespace-isolated.** Connected panels share
  state within the same add-on and view. Save scientific inputs and results
  through their owning reproducibility APIs.
- **The panel must not access MolSysViewer internals directly.** All viewer interaction goes through the public Python API (`view.shapes`, `view.regions`, etc.) or through the context bridge.
- **Actions must be reproducible.** Any action a panel can trigger must also be callable from the Python API with the same effect.
- **The panel body is the only add-on-owned UI area.** Add-ons do not get permanent canvas chrome, toolbar buttons, or new context menu families outside of what `AddonContextActionSpec` already supports.

## Relationship with Other Devguide Documents

- `molsyssuite_addon_direction.md` — top-level add-on architecture and
  registration model. This document extends it with the panel widget layer.
  Several open questions listed there are answered here:
  - "when should the first add-on contribution become visibly real in the
    runtime?" → when `widget_class` is resolved and embedded by the host.
  - "should large add-ons contribute primarily as their own workspaces?" →
    yes, and this contract is how those workspaces get interactive panel content.
- `canvas_minimal_ux.md` — panel mode UX contract. The add-on panel widget is
  embedded in the same panel area described there. The UX constraints (clean
  canvas, one panel at a time, panel mode open/close) apply equally to add-on
  panels. The architectural requirement "host-agnostic panel concepts" from
  `standalone_direction.md` is satisfied by anywidget panels, which are
  host-independent by design.
- `path_to_1_0.md` — The unified release plan requires ElastNetMT to "use the workspace
  panel host" as a condition for the stable 1.0.0 release. This
  contract is the implementation path for that gap.
- `archive/elastnetmt_addon_plan.md` — completed ElastNetMT add-on plan. The "richer
  parameter-editing surface" flagged there is implemented through this contract.
- `elastnetmt_addon_follow_up.md` — explicitly names "a richer
  parameter-editing surface" as the next open item. This document is the answer.
- `standalone_direction.md` — requires "host-agnostic panel concepts". anywidget
  panels satisfy this: the panel author writes HTML/CSS/JS that runs identically
  in Jupyter, JupyterLab, VS Code, and Qt WebEngine (standalone).
