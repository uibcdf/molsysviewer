(User_Viewer_Panel_Mode)=
# Panel mode and workspaces

Open **Studio** for the built-in controls or **Add-ons** to use a provider's
workspace. Each workspace has its own panels. Switching panels keeps the
molecular system in the same view.

## Open Studio

```python
import molsysviewer as msv

view = msv.demo["dialanine"]
view.set_workspace("core")
view.set_panel_mode("navigate", expanded=True)
view.show()
```

Read the runtime state after the frontend has reported its selection. Use
`expanded=False` to collapse the panel.

```python
view.get_panel_mode_state()
view.set_panel_mode(None, expanded=False)
```

## Choose an add-on panel

The built-in example has a workspace named `dummy`. Inspect its available
panels before choosing **Main Panel**.

```python
view = msv.addon_templates.build_reference_demo_view("dummy")
view.workspace_catalog()
view.workspace_panels("dummy")
view.workspace_sections("dummy")
view.set_panel_mode("addons")
view.set_workspace("dummy")
view.set_workspace_panel("main", workspace="dummy")
view.show()
```

After the panel opens, `view.workspace_runtime()` combines the catalog,
the current workspace, the active panel and its sections. See
{doc}`../cookbook/panel_mode_notebook` for a notebook walkthrough.

## Playback settings

When the view has at least two structures, open **Playback settings** beside
the trajectory buttons in Standard or Cinema mode. **Frames per second** sets
the target playback rate. **Structure stride** sets the number of stored
structures advanced by each playback step and by Previous or Next. For
example, a stride of 3 advances through indices 0, 3, 6, and so on. The slider
still lets you choose an exact structure. Select **Apply** to use the new values
from the current structure. If playback is paused, it stays paused.

## Canvas layout preferences

Two constructor arguments let you choose the controls and panel layout:

```python
view = msv.View(
    controls_mode="compact",
    panel_mode_style="floating",
)
```

`controls_mode`:

- `"compact"` — three SVG icons (panel / fullscreen / popup) plus a `?` help button.
  Scene actions (Reset Camera, background, spin, swing) are available under **View**
  in the context menu, including when you right-click an object.
  Keyboard shortcuts: `H` help overlay, `N` Navigate, `W` Workbench.
- `"cinema"` — the canvas alone, with the controls out of the way.

`panel_mode_style`:

- `"drawer"` — Navigate slides in from the left, Workbench from the right.
- `"floating"` — a centered overlay card that closes on backdrop click, with zero viewport shift.
- `"floating-unified"` — one shared shell instead of two separate panels.
- `"integrated"` — the unified shell, docked into the canvas rather than over it.
- `"ambient"` and `"split"` — the unified shell laid out beside the canvas.

**You rarely need either.** Both follow from `viewer_mode`, which is the one knob
worth knowing: `"standard"` (the default) gives `compact` + `integrated`,
and `"cinema"` gives `cinema` + `integrated`. Setting `controls_mode` or `panel_mode_style` overrides that pair
for one of the two.

To fix a preference for every view, set it in `molsysviewer.config`:

```python
msv.config.viewer_mode = "standard"     # or set the two below individually
msv.config.panel_mode_style = "drawer"
```

Leaving `controls_mode` or `panel_mode_style` as `None` means *follow the
viewer-mode preset*. Classic text controls and the Classic viewer preset are
retired before 1.0. New calls reject `"classic"`; historical UI projections and
stale configuration use the compact controls instead. The previous names
`viewer_mode="integrated"` and `controls_mode="minimal"` are also retired
for new calls. Stored UI projections and existing configuration normalize to
`standard` and `compact`. The separate `panel_mode_style="integrated"`
layout name is unchanged. Use
`panel_mode_style="drawer"` if you prefer drawers with the current controls.

## See also

- {doc}`ui`
- {doc}`camera_and_controls`
- {doc}`../cookbook/addon_workspace_workbench`
- {doc}`../cookbook/figure_export_workbench`
- {doc}`../cookbook/workbench_scientific_workflow`
