# Developer setup

MolSysViewer has two toolchains:

1. Python (the `molsysviewer/` package, demos, and tests).
2. Node.js (the `molsysviewer/js/` TypeScript runtime and tests).

The maintained Conda recipes provide both toolchains. You can also use a
system Node.js installation when it meets the requirements below.

## Requirements

Use these tools (the Conda recipe supplies Python, Node.js and npm):

- Python 3.14 for development; the package supports Python 3.11–3.14
- Node.js >= 22 (use the qualified Node 22 line for builds and CI parity)
- npm >= 9
- Git

## Optional system Node installation (NVM)

### Linux / macOS arm64

```bash
# Install NVM
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash
source ~/.bashrc

# Select the qualified build-toolchain line
nvm install 22
nvm use 22
```

### Windows

Use nvm-windows:
`https://github.com/coreybutler/nvm-windows`

## Python environment

For local MolSysViewer development with the maintainer, activate the provisioned
MolI environment and check its scientific and test imports.

```bash
conda activate MolI_dev@3.14
python -c "import molsysmt, pytest_receptor"
```

For an isolated component environment, use the maintained Python 3.14 recipe:

```bash
conda env create -n molsysviewer-dev -f devtools/conda-envs/development_env.yaml
conda activate molsysviewer-dev
```

Install the checkout with Conda supplying dependencies:

```bash
python -m pip install --no-deps --editable .
python -m pip check
```

Use that interpreter for tests (`python -m pytest --receptor=llm`). The main
Linux/macOS matrix retains Python 3.11–3.13 comparison cells and adds 3.14;
JS/coverage, documentation and core browser jobs use 3.14. The exact-source
three-host 3.14 pair and experimental Qt lane keep their separate scopes.

### Checking the editable version before a review

Python picks up ordinary source edits through the editable installation.
The generated version file and installed metadata can still describe
earlier commits. The checkout's `.egg-info` can also hide older metadata
in `site-packages`. Before recording a development revision, run this
check from the checkout root. Python's `-I` option keeps the current
directory and `PYTHONPATH` out of the import search.

```bash
python -I -B devtools/check_editable_version.py
```

The check opens the bundled 181L example, saves a temporary MSV and
reopens it. It checks the module and distribution versions before
and after loading, the saved version and the recovered molecular
binding. If the version changes only after opening 181L, inspect
the [mmCIF reader's search path](../../../devguide/units_and_quantities.md#historical-source-check-on-ixtlilton)
and the active environment before reinstalling.

If the values differ, confirm the intended environment and commit.
An editable reinstall can leave an old `molsysviewer.egg-info` in place.
If it reports a stale version, check that it contains only ignored
build metadata for this clone and move it out of the checkout.
With the build requirements from `pyproject.toml` already installed,
refresh only MolSysViewer and repeat the check in a fresh process.

```bash
python -I -m pip install --no-deps --no-build-isolation --editable .
python -m pip check
```

Start a fresh notebook kernel after the refresh. A new commit can
change the version calculated by `versioningit` again. Repeat the
check before saving an MSV or MSVP for evidence. Each MSV manifest
records the version imported by the process that writes it.

### Notebook kernel baseline

The maintained notebook environments require **ipykernel >= 7.4.0**. With
7.3.0, interleaved Python execution and widget comms can stop reaching their
Python handlers while the kernel reports idle. MolSysViewer #396 reproduced
this independently of the viewer; upstream
[ipython/ipykernel#1529](https://github.com/ipython/ipykernel/pull/1529),
included in 7.4.0, routes shell replies through their owning ZMQ stream.
Keep the original operation deadlines; a longer wait or resending an unknown
operation is not the remedy.

This is a notebook-host requirement, not an additional runtime dependency for
headless Python or Qt. An already-running kernel keeps its loaded version;
changing an environment requires starting a new kernel. Shared-prefix changes
remain under the owning MolSysSuite workspace procedure and its current pause.
The component recipe does not authorize changing that shared environment.

### Standalone Qt host note

The final standalone packaging story is still open.

For current Qt-host development, use the working recipe recorded in:

- `devguide/standalone_supported_environment.md`

The current candidate is the official, matching conda-forge stack:

```bash
mamba install -c conda-forge \
  "pyside6=6.11.2" "qt6-webengine=6.11.2" "qt6-positioning=6.11.2"
```

Keep a clean derived environment for native Qt diagnosis. The UIBCDF Qt
family remains available for deliberate rollback with
`MOLSYSVIEWER_QT_BINDING=uibcdf`; it is no longer the default. See the linked
recipe for platform-specific evidence limits. macOS Intel is outside the
supported matrix (`uibcdf/molsyssuite#59`).

## TypeScript environment

All JS/TS work happens under `molsysviewer/js/`:

```bash
cd molsysviewer/js
npm ci
```

Build the widget bundle when you need to test TypeScript changes locally:

```bash
npm run build:runtime
```

This produces `molsysviewer/viewer.js` and `molsysviewer/viewer.js.map`.
Do not edit these generated files by hand.

See also

- {doc}`js_workflow`

## Typical dev loop

Python changes
- Edit Python code under `molsysviewer/`.
- Restart your kernel/session if needed (editable install picks up changes).

TypeScript changes
- Edit TypeScript under `molsysviewer/js/src/`.
- Run `npm run build:runtime` in `molsysviewer/js/` to test locally.
- Reload the Jupyter frontend to pick up the new bundle.

## Tests

Python
```bash
pytest
```

To test an already installed MolSysMT–MolSysViewer pair, install both packages
in a clean environment and run the integration tests from a directory outside
either checkout:

```bash
MOLSYSVIEWER_TEST_INSTALLED=1 python -m pytest --receptor=llm --import-mode=importlib /path/to/molsysviewer/tests/integration/test_molsysmt_integration.py
```

This mode retains the normal test fixtures but refuses to load either package
from a source checkout. Running the command from inside a checkout is an error;
that prevents a source import from masquerading as an installed-package result.

JS unit tests
```bash
cd molsysviewer/js
npm run test:js
```

JS E2E tests (Playwright)
```bash
cd molsysviewer/js
npm run test:e2e
```

E2E requires a local Chrome/Chromium with WebGL2. The default command runs the complete suite and
fails if the browser or WebGL2 is unavailable. Use `E2E_ALLOW_SKIP=1` only when intentionally
opting out of E2E validation.

On this workstation, the verified recipe is:

```bash
PW_CHROMIUM_BIN=/usr/bin/google-chrome npm --prefix molsysviewer/js run test:e2e
```

## Using Codex or other AI tools (optional)

If you want to use Codex CLI as a development assistant:

```bash
npm install -g @openai/codex
```

Launch it from the root of the repository:

```bash
cd /path/to/molsysviewer
codex
```

## Documentation workflow

Docs live under `docs/` and build with Sphinx + MyST.
Notebook execution is off during the Sphinx build.

See also

- {doc}`docs_workflow`

If you want frozen outputs in `.ipynb`, execute notebooks manually:

```bash
python docs/execute_notebooks.py -f -r docs/content/
```

For 3D visuals, prefer HTML lite exports:

- Export into `docs/_static/views/` as described in {doc}`../user/export/sphinx_html_embedding`.
- Embed via iframe or `molsysviewer.thirds.jupyter.load_html_in_notebook`.

## Troubleshooting

Node is not found
```bash
node --version
```

If you installed Node via NVM, re-load it:
```bash
source ~/.bashrc
nvm use --lts
```

Widget does not update in Jupyter
- Rebuild (`npm run build`).
- Restart the kernel and refresh the browser tab.
