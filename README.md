# MolSysViewer

[![MolSysSuite: Scientific Component](https://img.shields.io/badge/MolSysSuite-scientific%20component-0b7285?labelColor=24292f)](https://github.com/uibcdf/molsyssuite/blob/main/devguide/repository_badges.md#scientific-component)
[![MolSysSuite policy](https://github.com/uibcdf/molsysviewer/actions/workflows/molsyssuite-policy.yml/badge.svg?branch=main)](https://github.com/uibcdf/molsysviewer/actions/workflows/molsyssuite-policy.yml)
[![Python 3.11 | 3.12 | 3.13 | 3.14](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-3776AB?logo=python&logoColor=white)](https://github.com/uibcdf/molsyssuite/blob/main/devguide/python_policy.md)
[![License](https://img.shields.io/github/license/uibcdf/molsysviewer)](https://github.com/uibcdf/molsysviewer/blob/main/LICENSE)
[![Tests](https://github.com/uibcdf/molsysviewer/actions/workflows/CI.yaml/badge.svg?branch=main)](https://github.com/uibcdf/molsysviewer/actions/workflows/CI.yaml)
[![Codecov](https://codecov.io/gh/uibcdf/molsysviewer/branch/main/graph/badge.svg)](https://app.codecov.io/gh/uibcdf/molsysviewer)
[![Documentation](https://github.com/uibcdf/molsysviewer/actions/workflows/sphinx_docs_to_gh_pages.yaml/badge.svg)](https://www.uibcdf.org/molsysviewer/)
[![GitHub release](https://img.shields.io/github/v/release/uibcdf/molsysviewer)](https://github.com/uibcdf/molsysviewer/releases/latest)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.18072956.svg)](https://doi.org/10.5281/zenodo.18072956)
[![Conda](https://img.shields.io/conda/vn/uibcdf/molsysviewer)](https://anaconda.org/uibcdf/molsysviewer)

Coverage: Python tests plus JavaScript unit tests, uploaded by the Linux/Python 3.14 CI lane on eligible full runs; weekly and conditional nightly recovery retain the existing cadence. This report does not cover all browser, GUI or GPU behavior. The badge reflects the last uploaded report, which may lag later direct or skip-CI commits; it does not certify a full matrix or scientific correctness.

*A Mol\*-powered interactive molecular viewer for Jupyter, built around the idea that
exploratory science should become reproducible science.*

MolSysViewer displays structures, trajectories and scientific overlays in
Jupyter using [Mol\*](https://molstar.org). You can build a scene from
Python, inspect it in Studio and save it for another session.

Documentation: https://www.uibcdf.org/molsysviewer

---

## Quick start

Use **PyUnitWizard 0.29.8 or later** with every unit backend. Before
reusing results made with earlier versions and `form="quantities"`,
check their scale against the original inputs. See [Installation](#installation).

Start with a local example from the MolSysMT catalog. Put `view.show()`
last in the cell so Jupyter displays the canvas.

```python
import molsysviewer as msv

view = msv.demo["181L"]
view.show()
```

For a PDB entry, use `msv.new_view("1TRS")` with network access.
You can also pass a local path or a compatible molecular object.

### Open a trajectory from memory

```python
import mdtraj as md
import molsysmt as msm
import molsysviewer as msv

traj = md.load(msm.systems["pentalanine"]["traj_pentalanine.h5"])
view = msv.new_view(traj)           # an mdtraj.Trajectory: 62 atoms, 5000 structures
```

[MolSysMT](https://github.com/uibcdf/MolSysMT) converts the input for
visualization. To draw a structure, supply coordinates as well as topology.

### Compare two views in one output

The coordinated **development versions** of MolSysViewer and MolSysMT
use `View` for one molecular scene and `Viewer` for a collection of tabs.
These names are newer than the public Conda builds described below.
See [working with several views](docs/content/user/viewer/collections.md)
for migration, independent windows and project recovery.

```python
view_A = msv.demo["dialanine"]
view_B = view
view_A.title = "Dialanine"
view_B.title = "Pentalanine"
viewer = msv.Viewer(view_A, view_B, title="Peptides")
viewer.show()
```

### Regions: named subsets that keep their own appearance

```python
view = msv.demo["1TCD"]                  # triosephosphate isomerase, a dimer
view.make_regions_by(element="chain")    # -> "A", "B", and the waters "A__2", "B__2"

view.regions["A"].set_representation("cartoon")
view.regions["A"].set_color("teal")
view.regions["B"].set_representation("spacefill")
view.regions["B"].hide()                 # also masks chain B on the baseline
view.show()
```

### Scientific overlays

```python
import numpy as np
import pyunitwizard as puw

atom_indices = view.regions["A"].atom_indices
# Synthetic displacements for a repeatable illustration.
rng = np.random.default_rng(42)
view.shapes.add_displacement_vectors(
    origins=None,                        # None -> use the current atom positions
    vectors=puw.quantity(rng.normal(0, 0.5, (len(atom_indices), 3)), "angstroms"),
    atom_indices=atom_indices,
    tag="example-displacements",
)
```

Magnitudes carry units throughout the suite: a bare array is refused rather than
silently assumed to be in Å.

### Export and Studio

```python
view.export.html("my_scene.html", title="TIM — chain A")
```

```python
view.set_panel_mode("navigate", expanded=True)  # native molecular tools
```

### Reopen the scene

Save the scene as JSON and apply it to the same molecular system.

```python
view.save_state("scene-state.json")

# later, on another machine, or as a paper's supplementary material
restored = msv.demo["1TCD"]
restored.load_state("scene-state.json")
```

`restored` now carries the same regions, colours, representations, visibility and
overlays. The [state file](docs/content/user/export/state.md) leaves out the
system, named interaction analyses, Movie recipes and Undo history. For the
current live camera, use `await view.save_state_async("scene-state.json")`
in a later cell with the canvas visible. To include the molecular system,
[save a session or a multi-view project](docs/content/user/export/session.md).

---

## Features

### Interactive 3D visualisation
- Load PDB/mmCIF strings, remote PDB IDs, URLs, or native MolSysMT systems
- High-quality Mol\* rendering: cartoon, surface, ball-and-stick, spacefill, and more
- Built-in representation styles and publication-ready presets
- Multi-structure trajectory playback with configurable frame rate

### Python-driven scene management
- **Regions** — named atom subsets with independent visibility, colour, and representation
- **Layers** — non-structural visual groups (shapes, overlays) with tag-based lifecycle
- **Styles** — reusable scene recipes applied globally or per region
- `view.whole`, `view.regions`, `view.layers` as first-class Python objects

### Scientific overlays (shapes)
- Displacement vectors, link shapes, H-bond overlays, anisotropy ellipsoids
- Pocket blobs, pocket surfaces, channel tubes
- Pharmacophore glyphs (donors, acceptors, hydrophobic patches, aromatic rings)
- Sphere and triangle-face primitives

### Annotations and measurements
- Persistent labels anchored to atom selections (`view.annotations`)
- Interactive distance, angle, and dihedral measurements (`view.measurements`)
- Canvas pickability: hover and click events on labels and measurements
- [Scene state](docs/content/user/export/state.md) records persistent annotations and measurements

### Canvas interaction and callbacks
- Click, hover, and context-menu events forwarded to Python
- `region_tags` enrichment on every interaction payload
- `view.on_hover(fn)` / `view.on_click(fn)` reactive callbacks
- Active selection bridge: canvas selection → named region/selection/label

### Export and embedding
- `view.export.html(...)` writes interactive HTML. It embeds its runtime by
  default and can share a runtime across views.
- `view.export.figure(...)` writes a PNG with publication presets.
  `view.export.figure_publication_set(...)` writes light, dark and transparent
  PNG variants.
- `view.movie.export(...)` exports a version-1 keyframe timeline to MP4, GIF or
  WebM. See the [Movie guide](docs/content/user/movie/index.md) for experimental
  version-2 exports and host requirements.
- `view.export_state()` and `view.import_state()` transfer scene state.
  `view.save_session(...)` and `molsysviewer.load_session(...)` preserve the scene
  with its molecular system.

### Addon system
MolSysViewer has a first-class addon API that lets external packages add
workspaces, panels, context actions, and shape providers without modifying the core:

Optional MolSysSuite integrations are owned and distributed by their toolkit.
Availability depends on the toolkit version; follow its installation instructions.
The table below lists optional module names known to the host.

| Import as | Shipped by | What it adds | Maturity |
|---|---|---|---|
| `molsysviewer_topomt` | TopoMT | Pocket detection and topography visualisation | undeclared |
| `molsysviewer_elastnetmt` | ElastNetMT | GNM/ANM elastic network modes and contact network overlays | development |
| `molsysviewer_pharmacophoremt` | PharmacophoreMT | Structure-based pharmacophore glyph overlays | undeclared |

**Maturity is what each add-on declares about itself**, so the column reports rather than
grades. The shared vocabulary is `experimental`, `development`, `beta` and `stable`, decided in
[`devguide/archive/addon_maturity_and_ownership.md`](devguide/archive/addon_maturity_and_ownership.md);
each toolkit adopts it when it re-declares.
`undeclared` indicates that the add-on supplies no status.

MolSysMT is a required backend of MolSysViewer. Loading, selection and interaction
calculations use it through the core API; you do not need a MolSysMT addon. Check the
[add-on catalogue](docs/content/showcase/addons.md) for availability and
follow each provider’s compatibility guidance.

The experimental MolSysMT tools add-on is available in compatible source
checkouts through `molsysviewer_molsysmt.tools`. Automatic discovery skips the
retired `molsysviewer_molsysmt` root entry point. The
[add-on catalogue](docs/content/showcase/addons.md) links to the provider guide
for availability and supported tools.

### Canvas controls
- `viewer_mode="standard"` uses compact canvas controls and the integrated
  Studio layout by default.
- `viewer_mode="cinema"` keeps the canvas clear and provides keyboard access to
  the panels and Help.
- `panel_mode_style="floating"` places Studio over the canvas without shifting it.

See [canvas layout preferences](docs/content/user/viewer/panel_mode.md#canvas-layout-preferences)
for constructor options.

---

## Installation

Check the [public channel](https://anaconda.org/uibcdf/pyunitwizard/files)
for PyUnitWizard 0.29.8 or later. On December 29, 2026 the latest
available build was 0.29.5. Wait for a compatible build before using
the Conda commands below. Developers can use the
[verified source setup](devguide/units_and_quantities.md#checking-the-unit-provider).

```bash
conda create -n molsysviewer-env -c uibcdf -c conda-forge -c ambermd \
    python=3.14 molsysviewer jupyterlab "ipykernel>=7.4.0" "uibcdf::pyunitwizard>=0.29.8"
conda activate molsysviewer-env
jupyter lab
```

Check `pyunitwizard.__version__` and `pyunitwizard.__file__` in your
notebook kernel after importing `pyunitwizard`. Earlier versions could
interpret 2 nm as 2 m when given separate values and units with
`form="quantities"`. Through 0.29.7, numeric text paired with a native
unit could also change 2 nm into 2 nm². Check saved measurements
against the original inputs before reuse.

Conda installs the required MolSysMT backend and widget dependencies. The public
installation route is Conda; MolSysViewer is not distributed through PyPI.
An editable source installation is a developer workflow with its dependencies
already provisioned, as described below.

| Capability | Platform and Python scope |
| --- | --- |
| Core Python API, Jupyter widget and interactive HTML | Linux x86_64/ARM64, macOS Apple Silicon, Windows x86_64; Python 3.11–3.14 |
| Local standalone launchers and Qt desktop host | Experimental for 1.0; native Qt dependencies and visible rendering require separate qualification |
| Remote sessions | Unsupported preview; supported workflows remain post-1.0 |

MolSysViewer 0.24.0 build 1 and MolSysMT 0.23.0 build 0 passed all sixteen public
installed platform/Python cells. The three Windows console commands are present
and their `--help` checks pass; this repairs the missing launchers in the older
0.23.4 package ([#101](https://github.com/uibcdf/molsysviewer/issues/101)).
Command availability does not certify the experimental desktop or remote host.

Central admission of the public core package for Python 3.11–3.14 is frozen in
[MolSysSuite policy-v1.5.10](https://github.com/uibcdf/molsyssuite/tree/policy-v1.5.10);
[#93](https://github.com/uibcdf/molsysviewer/issues/93) records local adoption.
New candidates and optional hosts retain their own qualification. Intel-based
macOS is outside the current matrix. For experimental Qt work,
see the [separate development recipe](devguide/standalone_supported_environment.md).
That recipe preserves Linux transport evidence and Windows/macOS solver-only
observations; neither a successful solve nor the core noarch package certifies
native Qt rendering. Interactive HTML export remains a supported output.

---

## Development

MolSysViewer uses Python for the API and widget layer, TypeScript + Mol\* for
rendering, and esbuild for bundling.  The JS bundle (`viewer.js`) is tracked in
the repository and ships inside the wheel/conda package so that users never need
a Node.js toolchain.

```bash
# Use the provisioned MolI development environment
conda activate MolI_dev@3.14
python -m pip install --no-deps -e .

# Rebuild the JS bundle (only needed when editing TypeScript sources)
cd molsysviewer/js
npm install
npm run build:runtime
cd ../..

# Run the test suites
pytest tests/                              # Python
npm --prefix molsysviewer/js run test:js   # JS unit tests
```

Developer guide: https://www.uibcdf.org/molsysviewer/content/developer/

See the [roadmap](docs/content/developer/roadmap.md) for the scope under
review for 1.0 and the [development checkpoint](devguide/checkpoints.md)
for current verification and remaining work.
The [pre-1.0 action ledger](devguide/pending_proposals/pre_1_0_robustness_audit_and_action_plan_20261106.md#current-dashboard) tracks the broader release work.

---

## Ecosystem

MolSysViewer is the visualisation engine for the **UIBCDF MolSys ecosystem**:

- **MolSysMT** — molecular systems and trajectories
- **TopoMT** — cavity and topography analysis
- **PharmacophoreMT** — pharmacophore modelling
- **ElastNetMT** — elastic network models

---

## Citation

Use the stable concept DOI [10.5281/zenodo.18072956](https://doi.org/10.5281/zenodo.18072956)
when citing MolSysViewer generally. For reproducible work, cite the distinct version DOI
shown by Zenodo for the exact release you used. GitHub also renders the repository's
`CITATION.cff` through **Cite this repository**.

---

## License

MIT License.

MolSysViewer uses the [Mol\*](https://molstar.org) engine developed by the Mol\* team and RCSB PDB.
