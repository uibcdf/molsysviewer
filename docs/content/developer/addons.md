(Developer_Addons)=
# Add-ons

MolSysViewer exposes an explicit add-on platform aimed at the broader MolSysSuite ecosystem.

This page is the centralized source of truth for downstream teams implementing MolSysViewer add-ons.

## Documentation responsibilities

Use this guide to create an add-on against the public host API. MolSysViewer
documents the shared concepts, discovery, registration, activation,
configuration, lifecycle and extension contracts. The user introduction is
{doc}`../user/introduction/addons`.

Use the {doc}`add-on validation guide <addon_validation>` to test your
integration in Jupyter and experimental Qt. You can also
{download}`download the Markdown guide <addon_validation.md>`.

Keep documentation of your add-on's capabilities and use in its owning project:
the Python API, graphical tools, installation requirements, scientific methods,
examples and limitations. Link to that reference from the Viewer catalogue;
avoid maintaining a second copy of signatures and scientific options here.

Independent authors can request inclusion in the
{doc}`../showcase/addons` catalogue through a MolSysViewer issue. Catalogue
inclusion is separate from package discovery: prefer the entry-point mechanism
below for installed discovery, or document explicit registration.

## Core and add-on responsibilities

The core serves molecular visualization and exploration. It may offer qualified
scientific calculations directly to create or configure visual content, such as
displaying calculated hydrogen bonds. Additional analysis, molecular preparation
and editing tools, and specialized scientific models belong to the owning
add-on/library. Classify by user intent and scientific effects, rather than by
which provider module contains an algorithm or whether its output can be plotted.

Keep scientific options explicit and reuse public provider tools. A visual action
must not silently repair, protonate or transform a molecular system. Results and
representations retain separate lifetimes; removing a visual object must not
implicitly delete scientific data. Python remains the headless, composable
foundation shared by Studio and add-on panels. The user explanation is
{doc}`../user/introduction/what`.

---

## Mental Model: Host vs View

The add-on model is split into two levels:

- `molsysviewer.addons`: Host-level registry.
- `view.addons`: Per-view projection of the host registry.

Add-ons belong to the MolSysViewer host, not to a single view instance. Each view inherits what the host knows and can still enable or disable add-ons locally.

---

## Public Vocabulary

Use **add-on** consistently. The public API avoids parallel terminology such as `plugin`.

Current public surfaces include:
- `molsysviewer.addons`
- `view.addons`
- `AddonSpec`
- `AddonWorkspaceSpec`
- `AddonPanelSpec`
- `AddonContextActionSpec`
- `AddonSectionSpec`
- `AddonShapeProviderSpec`
- `AddonStyleHelperSpec`
- `AddonExportHelperSpec`
- `AddonToolModeSpec`
- `AddonLifecycleSpec`

---

## Where an add-on lives

**MolSysViewer owns the host contract; each scientific toolkit owns its own integration.**
The integration is a top-level package inside the toolkit's repository, not a separate
distribution:

| Toolkit repository | Ships | Imported as |
|---|---|---|
| `topomt` | `molsysviewer_topomt/` | `molsysviewer_topomt` |
| `elastnetmt` | `molsysviewer_elastnetmt/` | `molsysviewer_elastnetmt` |
| `pharmacophoremt` | `molsysviewer_pharmacophoremt/` | `molsysviewer_pharmacophoremt` |

There is no `molsysviewer-topomt` distribution to install. Installing the toolkit installs
its integration, which is the point: the team that owns the science owns the panel that
presents it, and MolSysViewer never has to be edited to add one.

An external add-on is free to be its own distribution. The pattern above is what the
MolSysSuite toolkits do, not a requirement of the host contract.

MolSysMT is the required native backend. The former
`molsysviewer_molsysmt` root entry point is ignored before loading and explicit
registration of its legacy modules is rejected. The redesigned source integration
uses `molsysviewer_molsysmt.tools`, with `molsysmt` as its view namespace. Native loading,
selection, interactions and H5MSM workflows remain available without registration.
Optional domain extensions keep this addon contract. See uibcdf/molsysviewer#186.

When loading the tools, MolSysViewer checks the form declared by MolSysMT.
If the installed build only recognises the previous class, install a build
with `molsysviewer.View` support and restart Python or the notebook kernel.
Check `msv.addons.discovery_failures()` for the provider and reason.
Discovery skips absent optional modules and reports missing dependencies
of installed providers without interrupting discovery of the others.

The experimental source integration provides qualified bound queries,
independent molecular outputs and retained-axis edits with synchronization
controls. The provider owns the exact capability inventory and usage reference.
Broader scientific coverage, other edit families, panels and installed-package
compatibility remain pending. The new route does
not enable retired packages. General automatic observation of arbitrary
external molecular edits is not required; integrated tools coordinate their own
edits through the shared Viewer reconciliation boundary.

A `state_factory` failure is recorded in `view.addons.manager.lifecycle_failures()`
and its original exception propagates. It does not produce an empty cached
namespace. A later access retries initialization; successful creation clears
that failure record. Addons without a factory still receive an empty namespace.
Use `view.closed` to reject bound operations after explicit view closure;
closing a popup alone does not close the view.

### Coordinating scientific edits

`view.addons.manager.system_edits` is a host integration service shared by
addons. A reviewed provider adapter passes `execute(callback, name=...,
update_view=True, rejection_check=None, axis_growth=None)` a read-only preparation callback on the bound target. Its
plan declares the native `run` callable, whether science changes the target,
operation-relative retained atom/structure correspondence, interaction validity
and any qualified atomic-rejection guarantee. Scientific semantics and map
correctness remain the provider's responsibility. `read(callback)` serializes
readers against managed writes while preserving native values and aliasing.

A preparation callback that starts with a synchronized scene can revalidate
saved membership through the host selection readers (`get`, `contains`, `info`,
`records` and `Selection.info`) and active membership through
`get_last_active_selection_event`. The permission is restricted to those host
methods under the edit lock. It ends before `run`, does not admit scene edits,
and does not expose stale selection records during deferred synchronization.
Bind confirmation to the target/revision and actual selected indices; a GUI
review token alone does not establish current membership.

`update_view=False` defers projection only. Compatible edits compose their maps;
old-index scene actions are rejected at Python and paused in live windows.
`get_status()` returns detached metadata. `synchronize()` rebuilds from retained
scene metadata without repeating science. A synchronization failure after
science exposes `SystemEditSyncError.science_completed`, `operation_id` and
`scientific_result`; providers should propagate it and instruct callers to retry
synchronization. A potentially partial scientific write instead needs explicit
recovery through `replace(molecular_system)`, which discards pending scene
reconciliation without undoing the scientific mutation.

For a reviewed independent result, `replace(prepared_molsys,
expected_target=reviewed_molsys, expected_revision=reviewed_revision)` checks
both preconditions under the same lock as replacement. Obtain the target from
`view.molsys` and the revision from `get_status()` when reviewing the operation;
keep them in the provider's bounded server-side review, not in a browser packet.
A nonnegative integer revision enables the condition. In that mode an expected
target of None means an empty view. A nonempty expected target without a revision
is invalid. Stale/uncertain/closed/busy reviews reject before load and leave
data, scene, history and revision unchanged. The stale-state guard also applies
with `skip_digestion=True`. Unconditional explicit recovery remains available.

Revisions belong to this view's coordinator. Writes through another owner or
raw arrays still require explicit reconciliation. The provider retains
scientific copying, result ownership and explicit consent for the normal scene
reset; the host does not infer correspondence or copy the independent output.
A failed subsequent native load retains the existing uncertain recovery
semantics, rather than promising rollback. The read callback must not be used
to wrap a mutation or perform a caller-side check followed by replacement.
This source capability needs its own host qualification; an older public
dependency floor does not imply support for the new keyword arguments.

Receiving supports retained nonempty axes and qualified native prefix additions.
The explicit axis_growth="atoms" or "structures" keyword requires a plan
added_count; old hosts reject the keyword before executing science. Providers
declare retained prefix identities; counts only check that declaration. This
does not certify arbitrary provider mutators, raw external writes or molecular
Undo. Coordinate/analysis arrays and arbitrary user extension attributes are not
copied into its scene checkpoint. Ordinary `view.load` cannot discard unresolved
managed edits silently. Scientific usage belongs in the provider documentation.

For nested writes, a provider may supply `rejection_check(target)` as a read-only
immutable token reader. The host compares before/after-error tokens in addition
to target/state identity; unchanged counts alone cannot certify rejection. This
is an explicit executor keyword, so an old host fails before executing science.
It does not make multi-attribute scientific operations atomic. Source receiving
of geometry setting presently rebuilds the scene on synchronization; do not
promise bounded or incremental trajectory transfer for that route.

## How the host finds it

Workspace and panel `order` values control navigation, with IDs as deterministic
tie-breakers. A workspace's valid `entry_panel` selects its initial panel when
there is no valid remembered user choice. Runtime refresh preserves an existing
choice; a missing entry falls back to the first ordered available panel.

Three routes, in decreasing order of preference. They are not equivalent, and the
MolSysSuite add-ons do not all use the same one:

1. **An entry point** in the toolkit's `pyproject.toml` — installed means discovered:

   ```toml
   [project.entry-points."molsysviewer.addons"]
   topomt = "molsysviewer_topomt"
   ```

2. **`KNOWN_ADDON_MODULES`** in `molsysviewer/addons.py`, which names the optional domain
   modules explicitly. This is a courtesy for known siblings, not a mechanism external
   add-ons should rely on: it requires editing MolSysViewer.
3. **`molsysviewer.addons.register_module("…")`**, always available, always explicit.

An add-on that offers only route 3 works; it just will not appear until someone asks for
it by name.

---

## Importable Module Contract

An importable add-on module must expose one of:
- `addon`
- `ADDON`
- `get_addon()`

and it must resolve to an `AddonSpec`.

---

## Contribution Types

An add-on may currently declare:
- **workspaces** (`AddonWorkspaceSpec`): Defines a top-level workspace with sidebar tabs.
- **panels** (`AddonPanelSpec`): Subpaneles rendered inside the workspace.
- **context_actions** (`AddonContextActionSpec`): Injects items into the 3D context menu (right click) for specific kinds (e.g. `structure`, `shape`).
- **addon_sections** (`AddonSectionSpec`): Injects cards into the workbench sidebar.
- **shape_providers** (`AddonShapeProviderSpec`): Adds custom 3D geometries to the renderer.
- **export_helpers** (`AddonExportHelperSpec`): Provides export formats (e.g. PNG, HTML).

---

## Workspace Guidance

- `Core` is the native workspace.
- Large add-ons may define one or more workspaces.
- Small add-ons should remain lighter and not define a workspace (they only contribute sections or context actions).
- Do not treat "every add-on" and "workspace" as synonyms.

---

## Discovery and Registration

There are two supported paths:

### 1. Manual Coupling
For local development or unpublished add-ons, register the module explicitly:
```python
import molsysviewer

molsysviewer.addons.register_module("molsysviewer_topomt")
```

### 2. Discovery
For known packages added to MolSysViewer's entry points group `molsysviewer.addons`:
```python
import molsysviewer

molsysviewer.addons.discover(include_known_modules=True)
```

Importing public `AddonSpec`, panel/widget specs or `View` declares types
without discovering providers. Automatic discovery happens on first use of
`molsysviewer.addons` or construction of a view. A provider still initializing
is deferred and retried on subsequent registry/view use, preserving its exact
entry point and lifecycle. Completed invalid contracts retain load diagnostics.
Explicit `discover()` remains available after installing providers. Replacing
an already registered contract requires unregistering its namespace first.
`addons.clear()` preserves an empty registry across reads and view construction;
only explicit discovery or registration restores providers afterward.

---

## Python Lifecycle Contract

If per-view behavior is needed, the module may expose a lifecycle object `AddonLifecycleSpec` or plain functions:
- `on_enable(view)`: Executed when the add-on is enabled on a view.
- `on_disable(view)`: Executed when disabled.
- `on_context_action(view, action_id, payload)`: Handles Python-side execution of 3D context-menu clicks.

---

## Add-on State and Public API Namespace

MolSysViewer provides a dedicated namespace for each enabled add-on at `view.addons.<addon_name>` (e.g., `view.addons.dummy` or `view.addons.topomt`). This namespace should hold all runtime parameters, data models, and analytical results generated by the add-on for that specific view.

To implement this:

1.  **Define a State Dataclass:**
    Define a dataclass to store the view's add-on state. For backward compatibility with dict-based lookups, implement `__getitem__`:
    ```python
    @dataclass
    class MyAddonRuntime:
        enabled: bool = False
        workspace: str = "my_workspace"
        my_data: Any = None

        def __getitem__(self, key: str) -> Any:
            return getattr(self, key)
    ```

2.  **Define a State Factory:**
    Create a factory function that takes the `view` and returns the state object. It is recommended to check if a private attribute already exists to avoid overwriting state initialized during early lifecycle hooks:
    ```python
    def create_my_addon_state(view: Any) -> MyAddonRuntime:
        runtime = getattr(view, "_my_addon_runtime", None)
        if isinstance(runtime, MyAddonRuntime):
            return runtime
        state = MyAddonRuntime()
        try:
            view._my_addon_runtime = state
        except Exception:
            pass
        return state
    ```

3.  **Register `state_factory` in Python:**
    Pass the factory function to `AddonSpec`:
    ```python
    addon = AddonSpec(
        name="my_addon",
        state_factory=create_my_addon_state,
        ...
    )
    ```

4.  **Resolve State Safely (`ensure_runtime`):**
    Use a helper function inside your panels and python functions to resolve the runtime state safely:
    ```python
    def ensure_runtime(view: Any) -> MyAddonRuntime:
        addons = getattr(view, "addons", None)
        if addons is not None:
            try:
                namespace = getattr(addons, "my_addon", None)
                if isinstance(namespace, MyAddonRuntime):
                    return namespace
            except Exception:
                pass
        # Fallback for mock environments / test doubles
        ...
    ```

### Reference Implementation
Refer to the **`dummy`** reference add-on (`view.addons.dummy`) or **`topomt`** add-on (`view.addons.topomt`) for a complete, fully tested example of this state factory pattern.

`state_factory` creates live, per-view runtime state; it does not by itself make
that arbitrary state serializable or part of static HTML export. Static export
preserves add-on output registered through core scene domains (regions, layers,
shapes, annotations, and measurements) and materialized runtime/export-helper
specifications. Add-ons must not claim persistence for other runtime fields
until a versioned opt-in projection/state contract is introduced.

---

## Frontend Panel Guidelines

Add-on panels are loaded dynamically by the frontend as ES modules.

### Presenting an independent result View

The source integration under Viewer #301 provides
`view.addons.manager.presentations`. This is a live-View host service, separate
from scientific calculation and storage. Public calls use ArgDigest validation
and `skip_digestion=False`.

```python
import molsysviewer as msv

presentations = view.addons.manager.presentations
handle = presentations.prepare(
    lambda view_B: msv.new_view(molsys, view=view_B),
    title="Independent result",
)
view_B = presentations.get(handle)
```

`prepare` initializes the supplied empty View synchronously using the correct
host transport. Return that View or `None`; do not create another transport,
display implicitly or start an event loop. Failure closes partial resources.
Native scientific wrappers keep their return types; `view.extract` continues
returning a View with its scene-transfer policy.
Initialize from an already calculated, independently owned result; this host
service does not serialize arbitrary scientific inputs or observe external edits.
Preparing a notebook result leaves its scene in Python until presentation.
An add-on can post to the source View's owner loop before a notebook widget
exists. That loop can deliver the callback and retire queued work on View close.

After calculation, a panel can read `model.presentation_destinations()`
for the current output. Offer the returned choices in order. The first
is the default. A collection offers `tab`, `notebook` and `window`.
An independent notebook output offers `notebook` and `window`. A native
desktop panel offers `window`. Recheck on each render. An empty list
means there is no supported destination on that output.

Use `await model.present_view(handle, "tab")`,
`await model.present_view(handle, "notebook")` or
`await model.present_view(handle, "window")`. A successful promise acknowledges presentation, not scientific
qualification. A fresh browser click reserves the external window; failure
retains the result and permits retry. Reopening or changing destination reuses
the View. Moving back to the notebook closes its external presentation and
preserves the scientific data. Its ordinary canvas popup is also available.
An optional resolved string explains delivery hidden by fullscreen; a panel
should display that notice instead of claiming that the result is visible.

The tab destination adds the prepared view once to its source collection.
The initiating selection must still be current to activate the result.
If the user switched tabs meanwhile, the result is available for selection
and the newer tab retains focus. Jupyter can also display results below
the output that initiated the action or use an
independent View's popup transport. Repeated displays of the same source each
have their own presenter. A result moved between outputs keeps its Python
identity. Its **Close view** button and browser window close act on the current
presentation, so a delayed close from its former output leaves the new
presentation open. Both presentations depend on the same kernel. Qt creates
another native window on the existing QApplication's GUI thread.

`records()` lists handles and presentation state; `get(handle)` recovers the
View and `close(handle)` releases it. Providers must close unpresented handles
when discarding a task or unmounting its panel. Presented Views survive source
closure and panel navigation. They consume data/rendering resources until
closed. Removing a notebook output removes its visual presentations; retain or
recover Python references when needed. Kernel restart ends the live connection.
Handles and live presentation state are not serialized scientific results or
session-file promises. Ordinary loading preserves its independent-copy behavior;
no zero-copy or universal RAM bound is promised.

This is source functionality. Published package-pair compatibility, human
visible Qt observations and installed qualification retain separate gates.

### Floating plots for independent results

Use `view.addons.manager.result_plots` when a point identifies a saved result,
such as a ranked pose or an evaluation round. Each row has a unique string
`key`, a finite numeric `value` and a user-facing `label`. The plot fits up
to `result_plots.max_points` points in input order. Supply optional `x_tick`
labels on the points and an `x_label` to identify the horizontal axis.
Pointer activation and Enter or Space send
the exact key, including when scores are equal. Arrow keys move focus.

```python
presentations = view.addons.manager.presentations

def inspect_result(event):
    result = saved_results[event["key"]]
    if result.molsys is None:
        return {"message": result.availability_reason}
    handle = presentations.prepare(
        lambda child: msv.new_view(result.molsys, view=child),
        title=result.label,
    )
    return {"presentation_id": handle}

card = view.addons.manager.result_plots.show(
    addon_name,
    [{"key": key, "value": result.score, "label": result.label}
     for key, result in saved_results.items()],
    inspect_result,
    title="Saved result scores",
)
```

Register and enable `addon_name` on the view first. The synchronous callback
receives `card_id` and `key`. It can return `None`, a plain-text `message`,
or a `presentation_id` created by this view's presentation service. The browser
uses the plot's **Result destination** selector. The desktop
route uses a new native window. The add-on owns saved-result lookup, status
and scientific inputs. An observed score with unavailable geometry can still
be selected; report its availability through `message`.

Use `show` again with the same `tag` to replace the card for this add-on and
receive a new card ID. Old IDs stop accepting events. `close(card)` or the
card's Close button retires that card, along with its callback and any returned
presentation that is still unpresented. Presented results have independent
lifetimes. Disabling the owner on the view or closing the view retires its cards. This is
an experimental live service. Its callbacks and cards are outside scene
history, sessions and portable HTML. Use the existing `view.trajectory_plot`
for series linked to a molecular trajectory.

### Delivering worker completions

Use the experimental `view.addons.manager.post_to_owner(callback)` to deliver
one completed worker job on the View's existing Jupyter or Qt event loop.
The callback takes no arguments and runs synchronously when dispatched.
Submission queues the work even from the owner thread. A `True` result means
it was queued. A closed View rejects a submission with `False` and retires
its queued callbacks. An open View with no supported event loop raises
`RuntimeError`.

Keep the scientific calculation on detached input and pass only its completed
future to the callback. Check that the result still belongs to the current
molecular input before updating the scene or panel.

```python
def completed(future):
    def receive():
        if not binding_is_current():
            return
        try:
            result = future.result()
        except Exception as error:
            show_job_error(error)
            return
        with view.attributed_to(addon_name):
            show_result(result)

    view.addons.manager.post_to_owner(receive)

future.add_done_callback(completed)
```

The add-on supplies the executor, completion handlers and current-binding
check. Apply any attribution scope inside the callback. The host loop remains
available for input while the worker is doing scientific work.

### Tracking shapes through scene history

Save `shape.reference` when your add-on draws a shape. Resolve it immediately
before an action that consumes the handle.

```python
shape = view.shapes.add_sphere(tag="candidate-site")
site_reference = shape.reference

# Later, including after a Studio Undo or Redo
current = view.shapes.resolve(site_reference)
if current is not None:
    current.focus()
```

The opaque reference follows the shape through tag and layer changes. Deletion
returns `None` until the same shape is restored by Undo or Redo. A new shape
gets its own reference even when it reuses the tag, layer and geometry. A
history restore can rebuild the handles of other shapes too, so resolve each
one before use. The restored handle carries the layer and owner of the restored
scene. Retired handles retain their existing edit restrictions.

This experimental reference is scoped to the live View and its scene history.
Public state import, session recovery and copying construct new shapes with
new identities. Replacing the molecular system through Load → Replace, clearing
the view or closing it ends the old references. Add-ons should keep their own
scientific object keys in files and acquire fresh references when drawing them.
An entire shape has one reference. A batch drawn as one shape can track its
individual scientific items separately.

### Drawing results derived from molecular coordinates

Use the experimental `view.shapes.derived_from(structure_indices)` context
when drawing a result whose inputs you have checked against the current View.
Use local frame indices even if the source trajectory used a different order.
Pass `"all"` for a result that depends on every frame.

```python
with view.attributed_to(addon_name), view.shapes.derived_from([0, 4]):
    cavity = view.shapes.add_sphere(tag="cavity", center=center, radius=radius)
cavity_reference = cavity.reference

# After a molecular edit, check before acting on the overlay.
live_cavity = view.shapes.resolve(cavity_reference)
```

The context declares scientific inputs for each new shape. Frame visibility is
configured separately. An accepted coordinate or box edit retires the whole
shape if any of its input frames was edited. A general `apply_system_edit()`
retires every declared shape. A managed edit with `update_view=False` applies
that rule when its scene synchronizes. Rejected edits leave the declarations
and shape references intact. Frame navigation leaves shapes in place.
Independent shapes follow the existing scene policy for each operation.

This applies even when the add-on panel is closed. Retired shapes disappear
from the scene, new popup projections and new exports. Scene Undo and Redo
carry the declaration within the same live View. State exports and sessions
capture geometry as a snapshot. When an add-on resumes ownership of a restored
result, it should check the molecular input and draw fresh declared shapes.

Keep the scientific result in the add-on so it can still be inspected or used
to produce a fresh overlay. Creating a new shape requires inputs checked
against the current system. For direct edits on `view.molsys`, explicitly
reconcile the View with `view.apply_system_edit(view.molsys)`.

To update an add-on's own result or retire its derived region after an edit,
register a callback with `view.on_molecular_change(callback)`. The experimental
event's `structure_indices` contains the affected local frames for coordinate and box
edits. A load, reset or general edit sends `None`. The callback runs after
successful Python scene reconciliation, including a later synchronization of a
deferred managed edit. Rejected requests, frame navigation and scene-only
Undo/Redo do not call it. Remove the callback with
`view.off_molecular_change(callback)`, including during a deferred edit.
Closing the view also releases it.

When removing derived regions in a callback, use `with view.history.suspended():`
so the edit cannot create a scene checkpoint that restores old geometry.

### Picking individual interaction sites

Pass one unique, non-empty string per glyph to `site_keys`. The keys follow the
order of the supplied centers. Use the add-on's own site identifiers so two
glyphs of the same kind can open different results.

```python
sites = view.shapes.add_interaction_sites(
    centers="[[-2, 0, 0], [2, 0, 0]] nm",
    kinds=["donor", "donor"],
    radii="0.45 nm",
    site_keys=["pose-a:donor-1", "pose-a:donor-2"],
)
sites_reference = sites.reference

def inspect_site(event):
    if event.get("pick_status") == "current" and event.get("shape_reference") == sites_reference:
        print(event["entity_ref"])

view.on_click(inspect_site)
# When the add-on unmounts
view.off_click(inspect_site)
```

This experimental contract delivers the exact `entity_ref` and the shape's
current tag from either live canvas. `pick_status` is `stale_shape` when the
rendered shape has been retired and `invalid_site` if the hit does not match
the shape's keys. Both diagnostics omit the site key. Undo or Redo renews the
renderer and preserves the logical shape reference. Keys are stored with the
geometry in state and sessions. On ordinary restore, find the new shape by its
tag, take its new reference and register the callback in the destination view.

### Placing a point on a work plane

Choose a point with length units and a dimensionless normal in the molecular
coordinate system. The plane stays fixed when the camera changes. The canvas
projects the pointer onto that plane and shows a moveable preview marker.
Click or drag where the plane is within the camera's visible depth, then
choose **Confirm point**.

```python
from molsysviewer import pyunitwizard as puw

placement = view.addons.manager.point_placement

def confirm_site(event):
    position = event["position"]
    structure_index = event["structure_index"]
    # Validate and apply the position to the add-on's own model here.

draft_id = placement.arm(
    "my-addon",
    plane_point=puw.quantity([1.0, 0.0, 2.0], "nm"),
    normal=[0, 0, 1],
    callback=confirm_site,
)
```

Arm after the live canvas is ready and the add-on is enabled. By default the
primary canvas owns the gesture. Select `canvas="popup"` for the currently
open canvas popup. An empty canvas is supported and returns
`structure_index=None`. A loaded canvas returns the zero-based structure
index. The callback also receives the live `view`, the selected `canvas`
and the `placement_id`.

Confirm consumes the draft and calls the callback once. Each view has one
draft. A new arm replaces it. Cancel or Escape, a structure change, disabling
the add-on, or closing the owning canvas ends the draft. Call
`placement.cancel(draft_id)` when leaving the add-on's placement workflow.
An earlier draft ID cannot cancel its replacement. The preview and its
callback are live-only. The add-on owns scientific validation and any change
to its model or persistent scene.

### 1. ESM Signature
The panel entry script must export a `render` function:
```javascript
export function render({ model, el }) {
    el.innerHTML = `<div>Hello from my Add-on Panel</div>`;
    
    // Optional: Return a cleanup callback
    return () => {
        console.log("Unmounting panel...");
    };
}
```

### 2. Frontend Cleanup (Critical)
Always return a cleanup function from `render` if you register window event listeners, intervals, secondary canvas contexts, or subscriptions. MolSysViewer executes this callback before removing the panel element from the DOM.

Python cleanup hooks and widget `close()` should tolerate already released
resources. When the owning View closes, the host retires it immediately and
attempts independent cleanup even if a hook or transport raises. It surfaces
the error, and another `view.close()` retries failed actions without repeating
successful actions. A panel is no longer mounted between attempts; its retired
View context is available while that panel's cleanup executes. Cleanup must not
start new scientific or scene operations. A persistent provider failure remains
pending rather than being bypassed or silently declared successful.

### 3. Panel State Isolation

Use `model.get()` and `model.set()` for values shared between the live
panels of one add-on on one view. Use `model.send()` to send an action to
the mounted Python panel. The view retains shared values when its panels
close. A new mount receives those values even in a separate window.

`AddonPanelWidget.state` returns a detached snapshot. Call `set_state()`
to merge updates and notify the other live panels of the same add-on.
Use `push_state()` for an individual panel's messages. Keep local drafts
and scientific results in the owners appropriate to their lifetimes.

### Suspending a workspace panel

Override both `on_suspend(view, reason=...)` and
`on_resume(view, state, reason=...)` to keep a panel's work when its
workspace temporarily goes out of view. On suspension, stop panel-local
subscriptions and retire review tokens. Return an input draft as a JSON
dictionary of at most 64 KiB, with units where applicable. The source view
retains prepared results and accepted calculations.

On resume, the host supplies the saved draft to the same Python panel
and creates a fresh browser binding. Recheck current molecular inputs,
units and edit status before restoring controls or offering a review.
Reopen each subscription once. The terminal `on_unmount()` hook still
releases abandoned results when a panel is discarded, its endpoint closes
or its provider is disabled. Panels without both hooks continue using their
existing workspace navigation lifecycle.

Make cleanup safe after a partial start. If `on_mount` raises after
subscribing, MolSysViewer retires the binding and calls `on_unmount`.
If `on_resume` raises, the host calls `on_suspend` again to stop any
subscriptions already reopened. It keeps the previous accepted draft for
retry. If that cleanup also fails, discard the suspended panel before
starting again. A saved `send` callable loses its authority when its
mount ends and cannot keep a closed view alive.

The host owns the stylesheet declared by `AddonPanelWidget._css` outside the
replaceable element passed to `render`. Using `el.innerHTML` or
`el.replaceChildren()` does not remove that stylesheet. Scope selectors to the
add-on; CSS remains document CSS rather than a shadow-root sandbox. Unmounting
removes the stylesheet with its owning widget after ESM cleanup.

Inherited `push_state` and `set_state` may deliver bounded diagnostic/draft
metadata while molecular synchronization is pending, failed or busy. This does
not permit scientific actions, old-index scene commands or bypasses through
same-named consumer overrides. Existing endpoint and widget lifetimes still
apply. After completed science with projection failure, use the host's
synchronization recovery; do not repeat the scientific operation.

An interactive panel may declare `read_only_actions = ("inspect", "page")` on
its `AddonPanelWidget` subclass. The default is empty. While the molecular scene
is `pending` or `sync_failed`, the host routes only exact declared action IDs
from that mounted panel and its authenticated endpoint. The payload must be a
dictionary. Direct widget comms use the same classification. Other action IDs,
navigation, context queries and result presentation gain no exemption; editing,
syncing, uncertain, unmounted and closed states remain guarded.

Use `view.addons.manager.system_edits.read(callback)` inside a reader to inspect
the current primary. Never reuse indices from the old scene while its update is
pending. The declaration admits the handler only; nested scene methods remain
blocked even with `skip_digestion=True`. It grants no internal edit privilege.
The provider is responsible for declaring genuine readers and bounded outputs;
addon Python is trusted code rather than a security sandbox. Check host
capability availability before offering a panel that depends on this route,
and retain separate source and installed-package qualification.

During `pending`/`sync_failed`, the recovery sheet temporarily hosts the same
already mounted reader content. It does not create another widget or grant
Studio navigation. Its inputs, buttons and bounded results remain usable;
background scene controls remain inert. Keyboard and pointer events from the
sheet do not reach scene shortcuts or Mol*. Synchronization returns the same
DOM content to its original Studio host and restores each original inert state.
Closing/unmounting releases that reader. Other synchronization states show no
interactive reader. Panels without a declaration keep the full recovery guard.

The frontend also filters undeclared requests, trait writes and result
presentation while paused; the Python owner/endpoint checks remain authoritative.
Providers should retire stale in-flight requests when synchronization state
changes. Do not issue a refresh during editing/syncing/uncertain/closed: those
states have no reader admission or promised response. Start a fresh read after
entering synchronized/pending/sync_failed. See `uibcdf/molsysviewer#304` for
exact-source receiving and remaining qualification; this source capability is
not an installed-package or human visible-host claim.

Subscribe to `model.on("viewer:system-sync-changed", callback)` to invalidate
reviews and refresh bounded context after managed edits. The immutable event
contains `state`, `operation_id`, `target_revision`, `integration_revision`,
`pending_operations` and `reason`, without molecular arrays. Remove the listener
with `model.off` in ESM cleanup. This event reports the host's managed state;
it does not observe arbitrary edits to `view.molsys` or raw arrays, and frontend
revision checks do not replace serialized Python preconditions.

### 4. Panel Subsections and Tab Navigation (Nivel 3)
Add-ons can organize panels into multiple sub-sections or tabs. MolSysViewer automatically renders tab buttons and manages visibility transitions when the following rules are met:

1.  **Define Sections in Python:**
    Register sections via `addon_sections` (using `AddonSectionSpec` with `target_panel="addons"`).
2.  **Target Specific Panels:**
    To display a section only when a particular panel is active, set the panel ID in the section's metadata:
    ```python
    AddonSectionSpec(
        id="interactive",
        title="Interactive Controls",
        entry="...",
        target_panel="addons",
        meta={"panel": "main"},  # Only visible when panel 'main' is selected
    )
    ```
3.  **Decorate HTML Elements in JavaScript:**
    Inside your panel's ESM `render` function, assign the matching `data-molsysviewer-addon-section` attribute to the container element of that subsection. The attribute value must follow the format `<addon_name>:<section_id>`:
    ```html
    <div data-molsysviewer-addon-section="my-addon:interactive" style="...">
        <!-- Interactive content here -->
    </div>
    ```
    Any elements without this attribute will remain visible at all times (like headers or shared controls).

### 5. Aesthetics and CSS Guidelines
*   **Color Palette**: Use CSS variables or coordinate with the dark mode system. Avoid hardcoded light backgrounds. Use `rgba(255, 255, 255, 0.08)` for borders/hover, and `#f4f4f5` for primary text.
*   **Typography**: Use inherited IBM Plex Sans / system sans-serif fonts. Do not override global fonts.
*   **CSS Isolation**: Write scoped classes or prefix selectors to avoid style leakages into the core viewer chrome.

---

## Reference Implementation: Add-on Tester

MolSysViewer ships a complete reference add-on called **`dummy_addon`** for testing and illustration purposes:

- Code: [`dummy_addon.py`](https://github.com/uibcdf/molsysviewer/blob/main/molsysviewer/addon_templates/dummy_addon.py)

You can load and inspect it immediately using the development helpers:
```python
import molsysviewer

# List bundled references
molsysviewer.addon_templates.list_reference_addons()

# Launch a ready-made demo with the dummy addon active
view = molsysviewer.addon_templates.build_reference_demo_view("dummy")
```

---

## First Milestone for Downstream Teams

To build a new add-on, follow these initial steps:
1. Define one workspace if your add-on represents a complete analytics studio.
2. Contribute one panel.
3. Contribute one workbench section.
4. Contribute one context action.
5. Implement at least one Python lifecycle callback to handle context clicks.


### Prefix additions and new structure origins

A reviewed provider may use `axis_growth="atoms"` or `"structures"` with an
integer nonnegative `added_count` in its execution plan. Native prefix identity
is an explicit provider declaration; matching counts are not identity evidence.
The other axis must remain unchanged. New atoms have unmapped upstream origins.
`structure_index_map` entries may be `None` to declare new positions explicitly;
known source runs remain sparse and retain their original indices. Composed
pending edits may subsequently retain, remove or reorder those positions.

Per-structure shapes and trajectory cards reject new origins before scientific
execution because the host cannot invent their new values. Static atom-anchored
shapes and explicit existing-structure filters retain their meaning. Source
analyses, evaluated universes and newly unevaluated structures remain the
scientific owner's responsibility. The host neither merges nor recalculates them.

Live adoption checks coordinate presence with one atom/structure query before
creating a lazy projection, without scanning a complete edited trajectory. A
valid native coordinate-free result remains available independently; an in-place
operation that drops coordinates can complete science but fail synchronization.
`SystemEditSyncError` preserves that distinction. Expert callers can supply the
missing scientific data and retry synchronization, or explicitly replace the
system. A potentially partial native write remains uncertain and requires
replacement; retry must not rerun science. This source capability does not change
published package floors or qualify every scientific mutation.
