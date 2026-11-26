# Develop a minimal add-on

This recipe shows the current minimal contract for developing an add-on for
MolSysViewer.

It is aimed at developers extending the viewer with domain-specific MolSysSuite
capabilities.

## Goal

Build a tiny add-on that contributes one panel and can be registered either:

- directly as an `AddonSpec`
- or through an importable module

If it is a larger add-on, it may also declare a workspace.

For real MolSysSuite teams, a better first milestone is:

- one workspace if the add-on is large enough
- one panel
- one addon section
- one context action
- optional minimal lifecycle hooks

## 1. Create the spec and panel

Save this example as `molsysviewer_myaddon.py` in an importable directory.
The panel's `widget_class` names its Python widget, which supplies the ESM
renderer to the host.

```python
from molsysviewer import AddonPanelSpec, AddonPanelWidget, AddonSpec, AddonWorkspaceSpec


class MyPanel(AddonPanelWidget):
    _esm = """
    export function render({ el }) {
        el.textContent = "Hello from My Add-on";
    }
    """


addon = AddonSpec(
    name="myaddon",
    package="molsysviewer-myaddon",
    version="0.1.0",
    description="Minimal example add-on.",
    workspaces=(
        AddonWorkspaceSpec(
            id="myaddon",
            title="My Add-on",
            entry_panel="my-panel",
        ),
    ),
    panels=(
        AddonPanelSpec(
            id="my-panel",
            title="My Panel",
            widget_class="molsysviewer_myaddon.MyPanel",
        ),
    ),
)
```

If you prefer to start from the bundled reference example instead of from
scratch, use:

- [`dummy_addon.py`](https://github.com/uibcdf/molsysviewer/blob/main/molsysviewer/addon_templates/dummy_addon.py)

That template is now more than declarative and more than single-panel:

- its lifecycle leaves visible markers on the `view`
- its context action records the last handled payload
- it models a small but credible workspace:
  - multiple panels
  - multiple addon sections
  - more than one context action
  - one export helper

That makes it useful as an end-to-end starter, not only as a static spec sample.

You can also activate that bundled reference without memorizing module names:

```python
import molsysviewer

molsysviewer.addon_templates.list_reference_addons()
molsysviewer.addon_templates.register_reference_addon("dummy")
```

If you want the shortest end-to-end smoke path for a downstream team demo, use:

```python
import molsysviewer

view = molsysviewer.addon_templates.build_reference_demo_view("dummy")
view
```

That helper currently does three things for you:

- registers the bundled reference add-on
- opens the `dialanine` demo system
- opens the shared `Add-ons` panel so the reference workspace is visible

## 2. Register it directly during development

```python
import molsysviewer
from molsysviewer_myaddon import addon

molsysviewer.addons.register(addon)
```

New views now inherit that host-level add-on availability:

```python
view = molsysviewer.new_view()
view.addons.available()
view.addons.panel_specs()
view.set_panel_mode(panel="addons", expanded=True)
view.set_workspace("myaddon")
view
```

## 3. Turn it into an importable add-on module

Recommended package split:

- scientific/domain package:
  - `myaddon`
- MolSysViewer integration package:
  - `molsysviewer-myaddon`

Recommended import name:

- `molsysviewer_myaddon`

The module should expose one of:

- `addon`
- `ADDON`
- `get_addon()`

If the add-on needs lifecycle hooks, it may also expose:

- `lifecycle`
- `LIFECYCLE`
- or plain functions:
  - `on_enable`
  - `on_disable`
  - `on_context_action`

The file in step 1 already exposes `addon` and `MyPanel`. If you split it
into a package, update the panel's dotted `widget_class` to match its module.

## 4. Register the module explicitly

On a fresh kernel, use module registration as an alternative to the direct
registration in step 2:

```python
import molsysviewer

molsysviewer.addons.register_module("molsysviewer_myaddon")
```

If you want a concrete reference inside MolSysViewer itself, inspect:

- `molsysviewer.addon_templates.dummy_addon`

That module exists only to demonstrate the add-on contract in a stable,
importable form.

## 5. Discovery

MolSysViewer also has a simple discovery path:

```python
import molsysviewer

molsysviewer.addons.discover()
```

Installed add-ons can advertise an entry point in `molsysviewer.addons`:

```toml
[project.entry-points."molsysviewer.addons"]
myaddon = "molsysviewer_myaddon"
```

The target can also name an add-on object or factory with `module:attribute`.
The host discovers installed entry points on first use of the registry or when
creating a view. Registration and activation are separate; see the
[Developer Add-ons Guide](../../developer/addons.md) for the activation policy.
For development without installed metadata, use `register_module(...)` or pass
the module names explicitly to `discover(modules=[...])`.

## 6. Optional minimal lifecycle

If your add-on needs small Python-side setup or teardown when it becomes active
in a view, you can provide:

- `on_enable(view)`
- `on_disable(view)`

either through an explicit lifecycle object at registration time or directly in
the add-on module.

This lifecycle is intentionally minimal.
It is not yet a broad runtime hook system.

Recommended use:

- `on_enable(view)`:
  - prepare small per-view state
- `on_disable(view)`:
  - clean it up
- `on_context_action(view, action_id, payload)`:
  - connect one visible context-menu action back to Python-side behavior

## Contract summary

The important pieces to keep stable are:

- host registry:
  - `molsysviewer.addons`
- per-view projection:
  - `view.addons`
- add-on object:
  - `AddonSpec`
- optional workspace:
  - `AddonWorkspaceSpec`
- optional lifecycle:
  - `AddonLifecycleSpec`
- importable module contract:
  - `addon`
  - `ADDON`
  - or `get_addon()`
- reference smoke helper:
  - `molsysviewer.addon_templates.build_reference_demo_view(...)`

## Project defaults during development

If you want a local project to enable or disable add-ons by default, define in
`_molsysviewer.py`:

```python
ADDONS_ENABLED = ["dummy"]
ADDONS_DISABLED = ["pharmacophoremt"]
```

and apply those defaults explicitly:

```python
import molsysviewer

molsysviewer.addons.load_project_config("_molsysviewer.py")
```

New views will inherit that host-level baseline, while `view.addons` can still
override it locally for debugging.

## What not to assume yet

Do not assume that `1.0` already standardizes:

- persisted add-on preferences
- frontend runtime lifecycle hooks
- complex automatic loading of arbitrary packages

The current goal is a small, explicit, stable extension contract.

## Recommended checklist before sharing your add-on with the MolSysViewer team

1. the package imports as `molsysviewer_<name>`
2. it exposes `addon`, `ADDON`, or `get_addon()`
3. if it exposes lifecycle, the hooks are small and explicit
4. if it is a large add-on, it defines a workspace
5. it can be registered both:
   - manually via `molsysviewer.addons.register_module(...)`
   - and through discovery using its installed `molsysviewer.addons` entry point

For the more normative version of this contract, also see:

- [Developer Add-ons Guide](../../developer/addons.md) — the normative contract.
