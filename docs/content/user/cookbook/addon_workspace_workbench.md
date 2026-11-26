(User_Cookbook_Addon_Workspace_Workbench)=
# Explore an add-on workspace in Studio

Use the bundled Dummy add-on to see how a toolkit's panels share a view with
the core tools. You can try the workbench before installing or writing a
scientific add-on.

## Open the reference workspace

```python
import molsysviewer as msv

view = msv.addon_templates.build_reference_demo_view("dummy")
view
```

This registers Dummy, opens the dialanine demo and selects its **Main Panel**
in **Add-ons**. The workspace and Studio share the same molecular system.

## Inspect the panels and sections

Choose **Secondary Panel** to see how the host changes panels within the
workspace. Switch back to **Main Panel** to continue using the same view.

You can inspect the available workspace metadata from Python:

```python
view.workspace_catalog()
view.workspace_panels("dummy")
view.workspace_sections("dummy")
view.workspace_runtime()
```

Use `view.get_panel_mode_state()` after the display has sent its current
panel state back to Python.

## Return to Studio

Choose **Studio** from the Add-ons header. This brings back the core
visualization tools. To return to the example workspace, open **Add-ons**,
then choose **Open** on the enabled Dummy entry in the manager. Use the
switch beside the entry if you want to disable the add-on for this view.

From Python you can make the same workspace selection:

```python
view.set_panel_mode(panel="addons", expanded=True)
view.set_workspace("dummy")
view.set_workspace_panel("main", workspace="dummy")
```

See {doc}`addon_development` to create a panel and
{doc}`../introduction/addons` for installation, discovery and activation.
