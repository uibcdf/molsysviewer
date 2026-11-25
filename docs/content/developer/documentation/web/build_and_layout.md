# Web docs build & layout

Use this page when you need to change the documentation build, the Sphinx configuration, or the docs layout.

## Objectives

- Reuse the MolSysMT documentation layout (Sphinx + pydata-sphinx-theme + MyST + notebooks) with minimal friction.
- Keep tone and narrative consistent: short, action-oriented sentences in the second person, “why” before “how”, and API-accurate terminology.
- Make pages scannable: headings + lists, small code/examples, consistent capitalization.
- Build cleanly locally and on Read the Docs; keep assets organized in `_static/` and `_templates/`.

## Build & tooling

- Sphinx with `pydata_sphinx_theme`.
- Extensions: autodoc, autosummary, napoleon, viewcode, intersphinx, mathjax, todo, bibtex, extlinks, copybutton, remove_toctrees, sphinx_design, sphinx_favicon, myst_nb.
- Tabs come from `sphinx_design` (`tab-set` / `tab-item`), matching MolSysMT. `sphinx-tabs` was removed on 2026-08-03; do not reintroduce it.
- MyST config: `dollarmath`, `amsmath`, `colon_fence`, `deflist`; heading anchors to level 3.
- Notebook execution: `nb_execution_mode = "off"` (do not run during build).
- When you want frozen outputs, execute notebooks manually with `docs/execute_notebooks.py` (see {doc}`editorial_guidelines`).
- Sources: `.md`, `.rst`, `.ipynb`; `master_doc`/`root_doc` = `index`.
- Theme options: GitHub icon link; no edit button; no source link in HTML; favicons/logo from `_static/`.
- Custom assets: `_static/custom.css` (sidebar widths, colors, Jupyter cell styling), `_templates/` overrides.

Commands
- `make html` (and `make clean` if needed).

## Directory layout

- `docs/`
  - `index.ipynb` landing page.
  - `content/` for authored pages.
  - `api/` for autosummary-generated reference.
  - `_static/` for assets and `_static/views/` for exported HTML lite views.
  - `_templates/` for layout overrides.
  - Utility scripts: `execute_notebooks.py`, `clean_api.py`.

## Assets and hygiene

- Place reusable assets in `_static/` or `_templates/`.
- Do not edit generated artifacts under `_build/`.
- Do not edit or read exported HTML under `_static/views/` (treat them as build artifacts).
- Generate HTML lite views via scripts in `docs/generate_static_views/` (do not generate them inside notebooks).

For a release site, use the same verified MolSysViewer installation to export
the scenes and build the documentation. Run the generators from
`docs/generate_static_views/` so their relative output paths resolve correctly.
Check the registered HTML files against the generator targets, including the two
workbench scenes produced by `molecular_workbench.py`. Serve the built site under
its deployment path and check that the embedded viewers load the local shared
runtime, render, and respond to input. The version-mismatch notice remains
available to detect a scene left over from another release.
