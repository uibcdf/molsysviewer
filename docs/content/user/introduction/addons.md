(User_Addons)=
# Add-ons

MolSysViewer can grow with optional **add-ons**.

The core viewer provides visualization and exploration without add-ons:

- molecular systems and trajectories
- navigation and workbench state
- shapes, annotations, measurements, and styles
- reproducible scene/export behavior

It can also calculate supported scientific results directly for visual use,
such as hydrogen bonds in experimental Interactions. Selection, structure scope and method
remain explicit. Scientific results can outlive their representations; hiding
an overlay does not remove its data.

Add-ons extend this with additional analysis, molecular preparation and editing
tools, and specialized scientific models. The distinction follows your intent:
coloring a system by a calculated property is visual; changing its chemical
composition or fitting its coordinates is a molecular operation. Being able to
draw a result does not move an entire specialized workflow into the core.
See {doc}`what` for the product boundary.

Domain extensions include tools for:

- topography and cavities
- pharmacophores
- elastic networks
- allostery-related overlays

## Installation model

MolSysSuite toolkits normally ship their MolSysViewer integration inside their own
package, for example the `molsysviewer_pharmacophoremt` module supplied by
PharmacophoreMT. Follow that toolkit's installation instructions. External
add-ons can also use a separate distribution. The scientific library remains
usable independently of its MolSysViewer panels.

MolSysMT itself remains a required backend even when you use no add-ons.
An optional tools interface and the backend dependency have different roles.

## Finding tools and their documentation

Browse the {doc}`../../showcase/addons` catalogue to find an add-on and its
owning project. That project's documentation explains what the add-on offers,
how to use its Python API and graphical tools, installation requirements and
scientific limits.

The MolSysViewer guide explains the shared host: discovery, registration,
activation, configuration and lifecycle. If you want to create your own add-on,
start with {doc}`../../developer/addons`.

## Discovering installed add-ons

MolSysViewer looks for installed add-ons on first use of the registry or when
you create a view. To refresh installed entry points after adding a package
to your environment, use:

```python
import molsysviewer

molsysviewer.addons.discover()
```

Automatic discovery also checks recognized MolSysSuite integration modules.
To include them in an explicit refresh, pass `include_known_modules=True`.
For an importable development module without installed entry-point metadata,
use `molsysviewer.addons.register_module(module_name)`. Missing optional
modules are skipped. Check `molsysviewer.addons.discovery_failures()` if an
installed provider could not be loaded.

## Enabling an add-on in a view

Open **Add-ons** from the Studio header. In **Registered Add-ons**, use the
switch to enable or disable the add-on in this view. Choose **Open** if it
provides a workspace. Use **Studio** in the Add-ons header to return to the
core tools.

The host registry supplies the available names. The view keeps its own
enable and disable choices. This example uses the bundled reference:

```python
import molsysviewer as msv

msv.addon_templates.register_reference_addon("dummy")
with msv.demo["dialanine"] as view:
    assert "dummy" in view.addons.available()
    view.addons.enable("dummy")
    assert "dummy" in view.addons.enabled()
    view.addons.disable("dummy")
```

## Setting project defaults

Save the example from {doc}`project_configuration` as `_molsysviewer.py`
beside your notebook. Then load its add-on defaults.

```python
import molsysviewer

molsysviewer.addons.load_project_config("_molsysviewer.py")
```

That lets a project declare which add-ons should be enabled or disabled by
default before new views are created.

## What a user should expect

Available add-ons normally contribute:

- optional new panels
- optional workbench contributions
- optional context actions

The resting viewer should remain clean.
Add-ons should mostly extend the structured workspace, not add permanent visual
noise to the canvas.

## Current status

The add-on platform is implemented. Each toolkit documents the availability and
limits of its integration; a generic shape renderer does not imply a complete
scientific workflow. The {doc}`../../showcase/addons` catalogue records current
provider status.

The experimental MolSysMT tools add-on is available in compatible source
checkouts. It supplies an expert Python API, managed molecular edits, and
selected graphical tools. The host discovers the new package entry point
automatically when it is installed. The legacy root declaration is retired.
Use the provider guide in the {doc}`../../showcase/addons` catalogue to check
which tools and package versions are available.
