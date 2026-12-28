# Export & embedding

Export the current state of a viewer to share it or embed it in web documentation.

{doc}`html_export` produces a page that *shows* the
scene. {doc}`state` writes what you built to JSON so you can put it back on a viewer
later, without the molecular system. {doc}`session` writes the scene *and* the system into
one file that reopens on its own. Use {ref}`User_Export_Project` for a
collection of views.

If an HTML view was exported with a different MolSysViewer release from the
runtime that opens it, the view shows a version notice. You can dismiss the
notice for that view. Regenerate the export with the matching release to avoid
the notice on future loads.

If the input lacks an atom name or element, the HTML data keeps that
value as `null`. The drawing may show a temporary name such as `A1` and
uses `X` for an unknown element. Use the atom index to identify these
sites. A name supplied as the text `"nan"` stays a name. If an older
export shows that text for missing names, export again from the
original system and update the shared runtime with it.

If you want a workbench-oriented figure-export workflow, start with:

- {doc}`../cookbook/figure_export_workbench`

If you are trying to connect scripted export to the shared runtime, also see:

- {doc}`../viewer/panel_mode`
- {doc}`../cookbook/panel_mode_notebook`

```{toctree}
:hidden:
:maxdepth: 2

html_export
state
session
sphinx_html_embedding
```
