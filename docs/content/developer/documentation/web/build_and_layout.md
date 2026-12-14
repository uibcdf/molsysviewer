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

### Qualifying the published scenes

Use the same verified MolSysViewer installation to export the scenes and build
the site. Export `PYTHON` with the absolute path to that installation's
interpreter. Use a disposable checkout with an empty scene directory and a
fresh absolute path for `BUILT_SITE`. This prevents a previous export from
masking a missing generator output. Keep the tracked scene names in the Git
index. Run these commands from the checkout root.

```bash
(
  cd docs/generate_static_views
  for generator in *.py; do
    "$PYTHON" -I "$generator" || exit
  done
)
SPHINXWORKING=True "$PYTHON" -I -m sphinx -b html -j 1 -W docs "$BUILT_SITE"
```

Run the browser check from the checkout root with the intended exact version
and the SHA-256 of `viewer.js` from the verified installation. Use the runtime
version already checked for the candidate. Obtain the comparison hash from
the installation.

```bash
runtime_sha=$("$PYTHON" -I -c 'import hashlib; from importlib.resources import files; print(hashlib.sha256(files("molsysviewer").joinpath("viewer.js").read_bytes()).hexdigest())')
npm --prefix molsysviewer/js run test:docs-scenes -- \
  --site "$BUILT_SITE" --version "$EXPECTED_VERSION" --runtime-sha256 "$runtime_sha"
```

The check compares the built pages with the reviewed iframe placements in
`devtools/e2e/docs_scene_inventory.py`. Update `PAGES` when you intentionally
add, move or remove an example. Run
`"$PYTHON" -I devtools/e2e/docs_scene_inventory.py "$BUILT_SITE"` to check
the placements alone. Use a fenced `html` code block when showing markup
for readers to copy. A MyST raw HTML directive creates a live iframe.

The browser check serves the site on loopback under a nested path. It opens
every tracked scene directly and inside each page that embeds it. Each must
load the same local runtime, preserve its transparent background, draw
molecular geometry and draw a changed camera after a mouse drag. A missing
asset, a version mismatch or a failed interaction makes the check fail.
Set `PW_CHROMIUM_BIN` to select the local Chromium executable.
The site remains intact so the receipt applies to the exact bytes checked.
