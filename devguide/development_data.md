# Shared development data

Keep code, documentation, tests and other inputs that are versioned with
MolSysViewer in the checkout and deliver them through Forgejo. Put reusable
development inputs and retained validation evidence managed outside Git in
the component's shared area.

On Ixtlilton, use `/fast_data_2/MolI/molsysviewer/local_data/`. The site alias
`/storage/ssd-work/MolI` reaches the same storage. Other hosts use their
configured shared-data root or a verified copy of the required files. Read
shared inputs in place so developer clones can reuse the same bytes. An
optional `local_data` link from a clone can point to that directory. Git
ignores the link and its contents. The regular test suite uses the tracked
fixtures and installed dependencies specified by each test.
[Ixtlilton site profile](https://git.uibcdf.org/MolI/MolI-git/src/branch/main/devguide/entornos/uibcdf/README.md#datos-de-desarrollo-compartidos)

The site grants access through `moli-users`. Use setgid directories (`2770`)
and `umask 0007` for collaborative creation. The top-level site directory
sets the group inherited by new files. Retained receipts go in shared data
or alongside the versioned record in Forgejo. Use temporary run workspaces
for browser profiles and credentials. Retain the useful, shareable parts of
diagnostics in the receipt. Regenerable, disposable files can remain in the
checkout while locally useful. Review them during
[task closeout](temporary_resource_lifecycle.md#disposable-environments-and-caches).
[Site permissions](https://git.uibcdf.org/MolI/MolI-Infraestructura/issues/2)

## Verify inputs from a clone

Run this from the MolSysViewer checkout. Set `data_root` to the shared root
for the host running the check. The [SHA-256 manifest](development_data.sha256)
lists paths relative to the component's `local_data` directory.

```bash
checkout=$(pwd)
data_root=/fast_data_2/MolI
(
    cd "$data_root/molsysviewer/local_data" || exit 1
    sha256sum --check "$checkout/devguide/development_data.sha256"
)
```

For an evidence directory, verify its manifest from inside that directory
with `sha256sum --check SHA256SUMS`. The checkout manifest records each
evidence manifest's hash.

Use a new path for a new revision of an already qualified input. Record the
producer and its revision, relative path and SHA-256 before replacing a local
copy with the verified shared input. Review active runs before retiring old
copies. A compatibility link can preserve a path named by a retained receipt.
[MolI data verification procedure](https://git.uibcdf.org/MolI/MolI-git/src/branch/main/MOLI_GIT_GUIDE.md#shared-development-data)

## MolSysViewer 0.25 rehearsal

The `qualification/0.25/visual/` directory contains the seven frozen MSV files
from the December 2026 visual rehearsal. They cover the pentalanine signed
torsion with a missing value, TcTIM contact persistence, TIM correspondence
and the four 181L cavity representations. These filenames identify this
reviewed set. The manifest identifies each exact MSV archive. The installed
Linux review used the following wheels from `qualification/0.25/wheels/linux-review/`.
[Review and fixture scope](next_tag_0_25.md#december-3-source-and-visual-review)

| Component | Wheel version | Producer revision |
| --- | --- | --- |
| MolSysViewer | `0.24.0+568.g3796c9e4` | `3796c9e4704f649fa1e0ea4be3eb365e31f184e8` |
| MolSysMT | `0.23.0+1123.g3b9ecaf4a` | `3b9ecaf4a2e8d21689384ab805c6717639fa7347` |
| OpenCASTp | `0.1.0+349.g169c15d` | `169c15db967fae8a329fb521c2b4198203da1df3` |

The MolSysViewer wheel `0.25.0+3.g2a85400f` from `2a85400f59aeff6d03586a5aa064d91b5709c5c9`
is in `qualification/0.25/wheels/installed-pair/`. The receiver used it for
the later exact Linux wheel-pair check with MolSysMT `600e76ad4`.
[Installed receiving record](pending_proposals/molsysmt_tools_addon_receiving.md#exact-development-wheels-in-jupyterlab)

### Validation evidence

The shared `qualification/0.25/evidence/` directory holds the following records.

| Directory | Evidence |
| --- | --- |
| `installed-600e76ad4-2a85400f/` | Original JUnit reports, import and kernel receipts, the seven continuous checks and the 30 recovery cycles. `pair-shared.json` selects the same wheel bytes at the shared paths. `pair.json` and `original.sha256` preserve the original run record. |
| `pocket-style-387/` | Tests and browser diagnostics for the `bf4785bf` rehearsal of [MolSysViewer #387](https://git.uibcdf.org/MolI/molsysviewer/issues/387). `evidence/review-source.bundle` preserves that revision for replay from MolSysViewer `4f11fb4c`. |
| `molsysmt-manual-697-701/` | Source integration receipts for MolSysMT #697 through #701 and the follow-up Build/signature checks. The review bundles use MolSysMT `a8bf1f17a` or its recorded descendants. The associated MolSysViewer revision is `4f11fb4c`. |
| `rehearsal-0.25/` | Review patches, scientific inputs, preflight JUnit and import reports, visual captures, and Linux/Python 3.14 qualification receipts for the `8d016bbc` source tag and its rehearsals. The archive preserves the original relative paths under `qualification/`. |
| `2026-12-15-recovery/` | Additional historical wheel inputs, five PNG/MSV pairs, selected test receipts, Movie diagnostics, Jupyter observations and three earlier source snapshots. |

The December 15 recovery completes the old rehearsal record. Read the files
in place after [checking the inventory](#verify-inputs-from-a-clone).
The original logs refer to temporary paths that have served their purpose.
The scripts record how those tests ran. Use the current guide for new runs.

* `figures/` keeps each PNG next to its session. The four existing shared
  MSVs use hard links. `legacy-tctim/` contains an earlier TcTIM pair with
  its own evidence format. All five session and decoded RGBA hashes matched
  the corresponding PNG metadata during transfer.
* `wheels/`, `wheels/expanded/` and `wheels/persistence/` retain the six
  recovered inputs from the [0.25 rehearsal](next_tag_0_25.md). The three
  MolSysViewer builds from the working tree based on `acf2edd2` share a
  filename. In directory order their SHA-256 prefixes are `53392c5b0df0`,
  `840ca14e3ea3` and `b379b427190b`. Their companions are MolSysMT
  `a176729c1`, OpenCASTp `0.1.0+unknown` and MolSysMT `1fbec0fa6`,
  respectively. Match the full path and SHA-256 to the run. The installed review
  wheels are [listed separately](#molsysviewer-025-rehearsal).
* `checkpoints.bundle` holds `38eeec22`, `68faef8d` and `ee7ae06e` for the
  corresponding Python logs in `qualification/`. Verify the bundle from
  a full MolSysViewer clone containing `3796c9e4`. The original
  [December 5 wheel sources](#december-5-installed-linux-preflight)
  keep their own bundle. Neither requires the old local worktrees.

```bash
recovery=/fast_data_2/MolI/molsysviewer/local_data/qualification/0.25/evidence/2026-12-15-recovery
(cd "$recovery" && sha256sum --check --quiet SHA256SUMS) &&
  git bundle verify "$recovery/checkpoints.bundle"
```

## Sabueso Qt add-on receiving

`qualification/issue-390/qt-3ptb-843b802f.json` records the original 3PTB
archive, imported modules and served runtime for the BindingMT Docking
Explorer review. The original client blocked the panel module. The fixed
client restored all five pose rows and `pose_1` at position 4 and frame 0
after closing and reopening the model. The native interaction filter
preserved the stored three hydrogen bonds and two hydrophobic observations.
[MolSysViewer #390](https://git.uibcdf.org/MolI/molsysviewer/issues/390) · [Sabueso #154](https://git.uibcdf.org/MolI/sabueso/issues/154)

## December 5 installed Linux preflight

`qualification/pre-1.0/2026-12-05-linux/` holds the three MolSysViewer wheels
used for the original and corrected observations on Ixtlilton. The common
MolSysMT wheel remains in that component's shared area. `receiving.json`
identifies each run's wheel, renderer, import hashes, media checks and scene
inventory. `pair-shared.json` selects the corrected wheels for MolSysMT's
installed Jupyter guard. `SHA256SUMS` covers the retained artifacts. The small source
bundle preserves the original comparison wheel's producer `092e10d0`;
the two subsequent producers `4b8c50ec` and `925b4d96` are on Forgejo.
[Checkpoint and remaining acceptance](checkpoints.md#december-5-installed-linux-preflight)

## December 11 installed integrity checks

`qualification/pre-1.0/2026-12-11-integrity/` contains the Linux development
wheel for MolSysViewer [61f37ee0](https://git.uibcdf.org/MolI/molsysviewer/src/commit/61f37ee0d3c3c11354144c2cdfc102944d06ae0f),
`pair-shared.json`, `verified.json` and `SHA256SUMS`. Check the outer manifest
above, then the inner one. Verify the MolSysMT wheel against the separate
digest in the pair receipt before reuse. It stays in MolSysMT's shared area.

The MolSysViewer wheel has SHA-256
`824212a35a04a67494db38a8db643279ffa7cfb98b4f9a1c0357c4ca78505d01`.
Its runtime matches the Git blob committed in
[30221296](https://git.uibcdf.org/MolI/molsysviewer/src/commit/302212969093085f325a5309e4576fc29a6a9ac9).
Build from an isolated source tree with dependencies directly under
`molsysviewer/js/node_modules`. A symlink to another checkout produced a
different bundle with the same embedded version. Byte equality was checked
again after rebuilding and repeating the tests.

The receipt lists the 43 passing cases, loaded module hashes and the two
[shared session checks](next_tag_0_26.md). The environment inherited
supporting packages from `MolI_dev@3.14`. Both scientific distributions
and the add-on loaded from the temporary environment's own site-packages.
The environment has been retired.

## December 11 embedded host checks

`qualification/pre-1.0/2026-12-11-embedding/` holds the rebuilt provider
wheel, `receiving.json`, the Qt screenshots, controller results and module
hashes from the window and Python service in each run. The first retained
3PTB attempt timed out on the 15-second CDP frame-tree query before
the table observation. It passed on eight CPUs with the same deadline.

For the [embedding example](remote_rendering_plan.md#embedding-a-live-client-in-another-application),
use the [development wheel pair](#december-11-installed-integrity-checks).
The Qt run used the following additional inputs. Paths are relative to
`/fast_data_2/MolI/` on Ixtlilton. Check each listed manifest and run
`sha256sum --check SHA256SUMS` in its directory before use.

| Input | Revision or SHA-256 of its manifest |
| --- | --- |
| Sabueso host and driver | [2bb4bcb5](https://git.uibcdf.org/MolI/sabueso/src/commit/2bb4bcb5124b333b2c83db92a1d766192441832b) |
| BindingMT provider and add-on | [a127e0db](https://git.uibcdf.org/MolI/bindingmt/src/commit/a127e0dbd6093691d5b00d4b976a26830c53624f) |
| `sabueso/local_data/bindingmt/h5bdm-viewer-390-controller-2026-12-05/` | `34b940b61877b6c4566dd2d4abc3cdf9f77dc6ea5983128da28befaa1706aebb` |
| `sabueso/local_data/bindingmt/h5bdm-receiving-2026-12-04/` | `3d60e7e2fde46eff9b4faca081ae5568e1c103502c2e488ae0e385bfeaa2a9f5` |

The [provider walkthrough](https://git.uibcdf.org/MolI/bindingmt/src/commit/9d248d422b61544fcfbd4eacd4768c036fadd9b0/devguide/validation/e4_qt_final_walkthrough.md)
gives the three original H5BDM hashes and expected tables. Follow the
controller README in a temporary directory. Place Sabueso's `sabueso/`
and `devtools/standalone_probe/cdp_driver.mjs` from that revision under
`source/`. Link `env` to the Python environment and `fixture` to
`fixtures/3ptb-reconstructed` in the second archive. Run the two
`qt-3ptb.mjs` commands and the `qt-181l.mjs` command from the README.

For this run the environment supplied the installed MolSysViewer and
MolSysMT wheels. Only a temporary observation directory and the separate
BindingMT installation were on `PYTHONPATH`. The locally rebuilt BindingMT
wheel has SHA-256 `4e6e39106c159b24bbba66c23dbd82e6064a52d67ebf07cb3f831a61ff02e171`.
All 103 installed provider and add-on files matched its archive. Of those,
102 matched the source files and one was the generated version module.
Use the process receipts for module origins. The base environment also
contains editable distributions whose metadata can refer to other revisions.

## December 11 installed Jupyter and documentation checks

`qualification/pre-1.0/2026-12-11-jupyter/` contains `receiving.json`,
JUnit results, kernel snapshots, selected decoded Movie frames and
the test overlays. The [linked-contact example](https://git.uibcdf.org/MolI/molsysviewer/src/commit/42fef8278ee623e40ea33e0e6793d29188337114/docs/content/user/cookbook/contact_timeline.py)
and [final browser tests](https://git.uibcdf.org/MolI/molsysviewer/src/commit/656f30397d8dce56114211b722b7ccfad436300d/molsysviewer/js/tests/e2e)
exercise the installed development pair. The receipt also identifies
the failed preparation attempts and a separate Mesa popup timeout.
The [30-cycle measurements](pending_bugs/recovered_canvas_initial_structure_observation.md#december-11-installed-development-pair)
cover the ordinary JupyterLab configuration.

Use the [December 11 integrity receipt](#december-11-installed-integrity-checks)
for both wheels. The Linux run used Python 3.14.10, JupyterLab 4.6.6,
Chrome 158.0.8127.88 with SwiftShader and Mol* 5.13.1. The server and
kernel used isolated Python. The temporary environment inherited supporting
dependencies from `MolI_dev@3.14` through `--system-site-packages`.

**Widget assets.** Python package discovery alone left the first canvas
unavailable in this environment. Make both `anywidget` and `@jupyter-widgets`
available under the environment's `share/jupyter/labextensions/`. This
run linked those directories from the base environment. Verify that
`jupyterlab_server.config.get_federated_extensions` on
`jupyter_core.paths.jupyter_path("labextensions")` finds `anywidget` and
`@jupyter-widgets/jupyterlab-manager` before starting the test server.

**Scientific sessions.** Extract `tests/__init__.py` and
`tests/molsysviewer_molsysmt/` from the [MolSysMT receiver](https://git.uibcdf.org/MolI/molsysmt/src/commit/45b0a46f3a8e6ba4c241d94c1d32cf507bbac8bc)
outside the checkout. Set `MOLSYSVIEWER_ROOT` to the MolSysViewer test
tree and `MOLSYSVIEWER_INSTALLED_PAIR_RECEIPT` to the verified
`2026-12-11-integrity/pair-shared.json`. Leave the source provider overlay
unset. Select the following pytest nodes in the extracted
`tests/molsysviewer_molsysmt/jupyter_receiving_guard.py`. The wrapper
passes `--installed-pair-receipt` to the launcher.

- `test_actual_continuous_scientific_session_and_recovery`
- `test_actual_jupyter_prolonged_memory_campaign`

**Movie and capture.** Start with the [MolSysViewer test tree](https://git.uibcdf.org/MolI/molsysviewer/src/commit/96a259011e0b3f249fd078675cde904fd0a3091c).
Copy the tests, their JS scenarios, documentation fixtures and pytest
configuration into a temporary workspace. Run `npm run build:harness`
under `molsysviewer/js`. Make `node_modules` and the resulting
`tests/e2e/harness.bundle.js` available at the corresponding paths in
the temporary JS tree. A Git archive alone omitted the harness and
stopped the first capture attempt after six stationary round trips.
Set `MOLSYSVIEWER_TEST_INSTALLED=1` and `MOLSYSVIEWER_JUPYTER_TEST=1`.
The receipt includes `launcher.patch`
and `host-observe.py.txt`. Apply the patch inside the temporary tree.
Set `work` to its parent directory, copy the observer to
`$work/host-observe.py` and use `$work/guards` for the extracted MolSysMT
test tree. The overlay used `-I -B` for the server and
kernel. It read the modules already present after the first cell and
again on kernel exit. It checked their bytes and the widget runtime
against the two wheels, allowing additional imports. The scientific
receiver above explicitly loads all six required modules. Keep those
coverage claims separate. The Movie encoder was the temporary
imageio-ffmpeg 0.6.0 binary identified in the receipt. The temporary
environment and browser profiles are disposable.

**Documentation.** Twelve Python generators produced 13 temporary
scenes. The strict Sphinx build included the downloadable contact
example with matching bytes. `npm run test:docs-scenes` exercised the
13 scenes and four embedded pages under the nested deployment path.
Some generators reported an unavailable optional `bindingmt.rigid_body`
module during add-on discovery in the base environment. These scenes
use no BindingMT data. The separate Qt checks pinned that provider.
Use the selected release runtime for the publication refresh.

## December 11 trajectory scale and kernel control

`qualification/pre-1.0/2026-12-11-scale/` contains the
[trajectory measurements and reproduction commands](performance/trajectory_scale_20261211.md).
Check its `SHA256SUMS` after checking the outer manifest. Each directory
in `fixtures/` also contains the checksums read by the benchmark. The
10-structure supercells take 24 and 72 copies of solvated HP35. Reuse
the stored v1 metadata and binary arrays for comparisons. The larger
fixture took 449.78 seconds to construct before serialization.

The `draw-received.jsonl` and `window-received.jsonl` records cover
independent browser runs. `inputs.sha256` identifies the source test
bundles with the full disposal controls. `pinned.sha256` identifies the
runner used for the first draw pair and window reads. `pilot.jsonl`
retains the original early-draw observation and is excluded from the
reported samples. Read `summary.json` for scope and arithmetic.

`kernel/` records a separate [headless kernel control](pending_bugs/recovered_canvas_initial_structure_observation.md#same-wheels-in-a-kernel-without-a-web-client)
on the [integrity pair](#december-11-installed-integrity-checks).
The scientific receiver from MolSysMT `45b0a46f3` checks the imported
modules and runtime at entry and exit. The diagnostic script is preserved
as text. Historical prefixes in the receipts identify disposable
environments. Use the shared pair receipt to recreate them.

`circular/` holds the separate geometry and Measures panel controls
for [MolSysMT #739](https://git.uibcdf.org/MolI/molsysmt/issues/739).
These use the updated MolSysViewer Python source. The source provider and
its argument digester match MolSysMT `0a6915c2f`. The existing local native
extension is identified by hash only. The compatibility check uses the
older MolSysMT wheel. Keep both distinct from the installed kernel pair.

## December 11 surface and comparison replay

The [source revision](https://git.uibcdf.org/MolI/molsysviewer/src/commit/d5c17383c4e43e1a1b27d8cb4eb477c0780f70e3)
uses the [fixture reader](../molsysviewer/js/tests/e2e/surface-replay-fixture.py)
and [Chromium probe](../molsysviewer/js/tests/e2e/surface-replay.probe.ts).
Use the development Python and the installed npm dependencies. From the
checkout root run the following command.

```bash
PYTHON="$(command -v python)" npm --prefix molsysviewer/js run probe:surface-replay -- \
  /fast_data_2/MolI/molsysviewer/local_data
```

The reader verifies the five archived MSVs against the shared manifest
before loading them. It writes only temporary copies. In
`qualification/pre-1.0/2026-12-11-surfaces/`, `replay.log` records the
source revision, Git blob ID of the rebuilt runtime, Python and Node
versions, Chrome version, per-scene checks and SHA-256 of both test
bundles. `checks.txt` retains the focused Python and JavaScript results.
The run used Linux, Python 3.14.10, Chrome 158 and WebGL2 through
SwiftShader. This checks the development source through the Mol* test
harness. Installed releases and visible Qt on physical hardware have their
own acceptance checks.

**181L.** Each archived OpenCASTp scene has one tagged channel, a region
with 53 lining atoms and two mouth groups on the wall. The saved tag
reports an MS area of 337.698 Å² and volume of 550.176 Å³. Those numbers
come from the provider. All coordinates, the source binding, region and
camera agree. The three fills share centers, radii and field parameters.
The reader adds a legend from each saved palette and an annotation for
chain A, group Asp10, atom O. It verifies full exported state after
reopening and checks the wire coordinates in Å. Chromium checks the
rendered legend and label loci, then clicks a visible point on the shape.
Solid and wireframe use level 0.25. The two levels retain opacity 0.45
and 0.60. The wall exposes the 53 atoms on click. Its two clip uniforms
match the mouth centroids and normals. A center pick on a fill has no atom
list. The fixture checks the associated region independently.

**TIM.** The live projection includes the independent Human TIM (1HTI)
reference. The probe applies the saved camera at the endpoint and checks
both panes. Of the 16 saved Cα pairs, the reference group containing
atom 6 maps to primary atom 10. A second visible group with no pair
reports zero paired atoms and emits no primary click or selection change.

**Boundaries.** The provider review used the OpenCASTp adapter at
`1e0a3775` and the TopoMT renderer at `483c8d9f`. Neither adapter was run.
The installed npm input was Mol* 5.13.1. The local Mol* checkout on
`master` at `3e4c9b42` was used for source inspection. Its tag `v5.13.1`
points to `a4e9cc79`. Compare `getStructureConformationAndRadius`,
`GaussianDensityCPU` and the marching cubes ID field to trace the native
subset serial index. Use `Clip.getPlane` and the common clipping shader
to verify the +Y reference axis.

## December 12 installed Studio and documentation checks

`qualification/pre-1.0/2026-12-12-studio/` holds a development wheel,
`pair-shared.json`, the relocated PNG and MSV, process observations and
the scene results. Verify both manifests before reuse. The original
paths in the observations identify the disposable processes. Use
`pair-shared.json` to locate the retained wheels.

| Input | Identity |
| --- | --- |
| MolSysViewer | `a0937942ed4e3d405c220fb905ddeb4052ea40d5`, Python `0.25.0+34.ga0937942` |
| Wheel SHA-256 | `700845a55bde0d2a55537461b56f3b56aa78c3bbfe5ec286e75cdaac697601ed` |
| Rebuilt runtime SHA-256 | `424aedd2d594bd268c8b7ff2d359c3874df2e8663ddd6cf0917c13d33beb1d99` |
| MolSysMT and its add-on | `600e76ad4f915fea9cdb9053eda03b170e16df09`, Python `0.23.0+1132.g600e76ad4` |
| MolSysMT wheel SHA-256 | `04ba05b4182d1e94125e7196df0dfd1adf1c30a5f41bebb18423bc9d26ac3e6d` |
| Installed observer | [MolSysMT 8f4fab983](https://git.uibcdf.org/MolI/molsysmt/src/commit/8f4fab9830828da93b0d611d2a4684c9b7e18dbb/tests/molsysviewer_molsysmt/installed_jupyter_inputs.py) |

The Linux build unpacked the clean sdist, restored the matching JS sources
from Git, copied the installed npm dependencies including Mol* 5.13.1 and
ran `npm run build:runtime` before building the wheel. The wheel runtime
validator checked the rebuilt source, packaged bytes and version. The
temporary Python 3.14.10 environment inherited supporting packages from
`MolI_dev@3.14` and used the [two lab extensions](#december-11-installed-jupyter-and-documentation-checks).
The [test scripts](https://git.uibcdf.org/MolI/molsysviewer/src/commit/d83354aeebaf770c75b2b411c4a8688ee5ff1895/tests)
include the new profile. The product came from the installed wheels.

**Metadata check.** On this host `mmcif` 1.1.1 lacks
`mmcif.core.mmciflib`. During import, `IoAdapterCore.py` prepended its
parent site directory to `sys.path` before the Python adapter took over.
After figure creation, distribution lookup found the base editable
packages even though loaded module hashes still matched the wheels.
The installed observer rejected that run. Copy the same `mmcif` package
and its distribution metadata into the disposable environment before
receiving, or use an environment with its own supporting dependencies.
The retained run used the copied Python adapter and rechecked distribution
versions and wheel ownership after creation and recovery. The receipt
includes the copied module hashes. Leave the shared environment unchanged.

**Fresh notebook.** Build the test harness in the temporary checkout.
The following invocation runs the [browser](../tests/_jupyter_studio_review.mjs)
and [notebook](../tests/_jupyter_studio_review.py) with a new output directory.
Use the installed Python and an available Chromium executable.

```bash
npm --prefix molsysviewer/js run build:harness
QT_QPA_PLATFORM=offscreen PW_CHROMIUM_BIN=/usr/bin/google-chrome \
  "$python" -I -B tests/_jupyter_live_capture.py --profile studio-review \
  --node "$(command -v node)" --output "$work/studio"
```

The command checks the live workflow and module locations. The retained
run verified 1,808 loaded modules in the figure producer. It observed
1,645 modules at notebook startup and 1,814 in the same kernel after
recovery. To reproduce the byte checks, apply the retained `launcher.patch`
to a disposable copy first. Export `B` as its absolute work directory,
place the verified `pair-shared.json` at `$B/pair.json` and extract the
observer under `$B/guards/tests/molsysviewer_molsysmt/`. The observer checks
the files already loaded at each boundary, allowing additional imports
in the same kernel. The separate preflight explicitly imports all six
modules.

The review uses JupyterLab 4.6.6, Node 24.22.3 and Chrome 158.0.8127.88
with SwiftShader. It opens the wheel's local 181L through **Load** with
Enter, docks the panel and visits **Structures → Measurements**.
The historical 256 values were unavailable. A separate result card uses
distances from atom 0 to atoms 1 through 256 in the loaded coordinates.
End and Enter must deliver the last key to Python. A visible native hit,
active selection, Python atom and annotation anchor must agree. The
[figure recipe](../docs/content/user/cookbook/tctim_interface_figure.py)
creates the TcTIM bundle before kernel startup. The kernel receives only
its new path and recomputes the observation.

**Documentation.** The receipt includes the generator and Sphinx observer,
browser results and command sequence. Generate all 13 scenes from the 12
scripts in a temporary tree, build with Sphinx 9.2.0 and `-W`, then use
`test:docs-scenes` with that site, Python version string and runtime hash.
The four embedded pages share the `/release-preview/molsysviewer/` prefix.
For `docs-commands.sh.txt`, provide the clean producer tree at `$B/source`,
installed environment at `$B/env`, the Python package version in `$B/version`
and the retained observer as `$B/observed.py`. Create `$B/receipt` and
export a separate log directory as `W`. Use the same pair and guard paths
as for the notebook. Retain the tracked exports until a release producer
is selected.

The workbench example combined inputs with different box information.
MolSysMT retained the target box and dropped `b_factor` and `occupancy`
during concatenation. The browser checks cover scene rendering and
interaction. They give no assurance about preservation of those fields.
The environment also reported missing optional `beartype` checks.
Qt reported an outstanding WebEngine page on shutdown. The launcher
tracked 17 processes and recorded no surviving child or cleanup error.
Visible Qt/GPU inspection remains separate.

## December 14 frame feedback and closed notebook views

`qualification/pre-1.0/2026-12-14-retention/` records the
[Python retention investigation](pending_bugs/recovered_canvas_initial_structure_observation.md#december-14-installed-frame-feedback-and-python-retention)
on Linux and Python 3.14.10. Check the outer and inner manifests before
reuse. The original pair comes from the [December 11 integrity receipt](#december-11-installed-integrity-checks).
Use the new `pair-shared.json` for the corrected wheel. Original process
observations refer to the disposable installation paths.

| Input | Identity |
| --- | --- |
| Original MolSysViewer | `61f37ee0d3c3c11354144c2cdfc102944d06ae0f` |
| Corrected MolSysViewer | `36765dd986234831fd6dafc314937b86d4e991cc`, `0.25.0+37.g36765dd9` |
| Corrected wheel SHA-256 | `ace9cf04261eac5ff24672f55ed2aae75f77d7231963056219f8419b20dcab0c` |
| Corrected runtime SHA-256 | `7bce2e43a86d92b66f55cdc5b8387da9f230c2331287aef12d7df70dda25ae38` |
| Both MolSysMT installations | `600e76ad4f915fea9cdb9053eda03b170e16df09` |
| MolSysMT test sources | [8f4fab9830828da93b0d611d2a4684c9b7e18dbb](https://git.uibcdf.org/MolI/molsysmt/src/commit/8f4fab9830828da93b0d611d2a4684c9b7e18dbb/tests/molsysviewer_molsysmt) |

The development build followed the [December 12 wheel procedure](#december-12-installed-studio-and-documentation-checks).
Both isolated environments inherited supporting packages from
`MolI_dev@3.14` and used their own copy of `mmcif` 1.1.1. JupyterLab
4.6.6, ipykernel 7.4.0, ipywidgets 8.1.9, AnyWidget 0.11.0, Node
24.22.3, Chrome 158.0.8127.88 with SwiftShader and Mol* 5.13.1 were
common to both runs.

Use the [installed scientific session procedure](#december-11-installed-jupyter-and-documentation-checks)
with the test revision above and the
`test_actual_jupyter_prolonged_memory_campaign` node. The original
workload used the retained `observer.patch` in a temporary test tree.
It called the file identified by `MSV_RETIRED_OBSERVER` only after
writing a ledger entry with a nonempty `retained_views`. Cycle 2 used
`trace_initial.py.txt`. Cycles 3–30 used `trace_view.py.txt` to also
compare traceback identity, exception type and event. The graph walk
was bounded to the first three distinct survivors and ran once. Its
allocations affect process memory, so comparing peak RSS between the
two arms cannot quantify the size of the closed view.

For the deterministic control, copy `kernel_race.py.txt` to a disposable
workspace. Set `G` to the extracted `tests/molsysviewer_molsysmt`
directory, `PAIR` to the selected verified receipt and `W` to a short
temporary directory for the kernel sockets. Run each installed Python
with `-I -B kernel_race.py <new-output-directory>`. Compare `result.json`
and the two installed snapshots from each process. The control uses a
real widget and kernel without starting Chromium.

For the short browser check, use the corrected wheel and a temporary
copy of its tests including `docs/content/user/export/state.md`. The
launcher reads this page during setup. Apply `lifetime/lifetime.patch`
in the copy to add passive checks at entry and exit. Set `G` and `PAIR`
as above, `LIFE` to the writable test directory and both
`MOLSYSVIEWER_JUPYTER_TEST` and `MOLSYSVIEWER_TEST_INSTALLED` to `1`.
Run `tests/test_jupyter_live_capture.py::test_live_jupyter_controller_release`
with the installed interpreter. The weak references to the closed view,
the independent witness and the restored session all cleared after their
respective closures. The corrected 30-cycle run used the unmodified
MolSysMT receiver.

The two `checks.json` files summarize the full campaigns. Each
`kernel-inputs.tar.gz` contains the initial snapshot and 30 recovery
snapshots. The source checks covered 451 cases, including one owner-loop
case enabled separately. This evidence covers local development wheels.
Hosted CI and visible Qt/GPU review remain separate.

## December 14 browser heap comparison

The [JupyterLab investigation](pending_bugs/recovered_canvas_initial_structure_observation.md#december-14-browser-retaining-paths)
uses `qualification/pre-1.0/2026-12-14-browser-retention/` with the
[corrected December 14 pair](#december-14-frame-feedback-and-closed-notebook-views).
Verify both directory manifests against `development_data.sha256`.
The server reported JupyterLab 4.6.6. The installed
`jlab_core.8811dd2733d03721.js` SHA-256 was
`055f66b454f5d7d6f30e9648127e9e74d72b291e9f9d127602b90d092f92d0ae`.

- `summary.json` collects the two scientific arms, two plain notebooks
  and one minimal AnyWidget notebook. Each arm has an independent server
  and browser. The three host controls check forbidden imports in their
  kernels. Only the scientific arms use installed-pair attribution.
- Each `diagnostic-*.json` records the served extension setting and live
  element counts. Each `paths-*.json` contains the snapshot hash,
  counts, numeric node IDs within that snapshot and hashed widget
  identities. The scientific receipts include the JUnit result, the
  native ledger inside `full-result.json` and four kernel input checks.
  Full V8 snapshots can contain session data and were discarded.
- `diagnostics/` holds the exact temporary observers, launch commands
  and checks. The graph reader targets this Chromium format and the
  JupyterLab 4.6.6 bundle. Review the property names, closure slots and
  expected counts before interpreting another build. An unmatched path
  does not establish collection.

For a replay on Ixtlilton use a task-owned, empty work directory `B`
and a short temporary directory `W`. Export both, the checkout `R`,
`D` for the active `MolI_dev@3.14` prefix, `DATA` for the shared data
root and `PAIR` for the earlier corrected `pair-shared.json`. Set
`diag` to the verified diagnostic directory. Keep the launch scripts
inside the task's CPU and memory limits. The original arms ran
sequentially with eight logical CPUs, one thread per numerical library
and a 12 GiB memory limit.

```bash
set -euo pipefail
umask 0077
export G="$B/tests/molsysviewer_molsysmt" TMPDIR="$W" MPLCONFIGDIR="$W/mpl"
export PATH="$D/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export NUMBA_NUM_THREADS=1 RAYON_NUM_THREADS=1
cd "$B"
git -C "$R/../molsysmt" archive 8f4fab9830828da93b0d611d2a4684c9b7e18dbb \
  tests/__init__.py tests/molsysviewer_molsysmt | tar -xf -
cp "$diag"/{setup.sh,graph.mjs,classify.mjs,pack.py,*.patch} .
cp "$diag"/{heap2,heap3,plain4}.sh "$W/"
cp "$diag/test_browser_profile.py" "$G/"
git apply --unidiff-zero heap.patch
git apply host.patch
mkdir -p default no-toolbar/labconfig minimal
cp "$diag/page_config.json" no-toolbar/labconfig/
cp -a tests minimal/
(cd minimal && git apply ../minimal.patch)
bash setup.sh
for run in heap2 heap3 plain4; do bash "$W/$run.sh"; done
export A="$B/default/working/test_three_cycles0/jupyter-prolonged-controls"
export Z="$B/no-toolbar/working/test_three_cycles0/jupyter-prolonged-controls"
for dir in "$A" "$Z" "$B"/plain-* "$B/minimal-no-toolbar"; do
    for snapshot in "$dir"/heap-*.heapsnapshot; do
        index=${snapshot##*/heap-}
        node classify.mjs "$snapshot" "$dir/paths-${index%.heapsnapshot}.json"
    done
done
env/bin/python -I -B pack.py
```

The final step checks fresh heap and MSV files before writing
`receipts/`. Rebuilding the observers in a second temporary tree and
checking the same raw measurements reproduced `summary.json` byte for
byte. A fresh browser run produces new identities and timing samples.

The two plain notebooks use unmodified kernel cells. The minimal
copy adds a render marker, a cleanup marker and a weak reference to
each Python widget. It deliberately imports AnyWidget. The regular
configuration remains the candidate target. Retain verified summaries
and remove both disposable directories after the last check.

## JupyterLab version comparison on December 14

The [host-only follow-up](pending_bugs/recovered_canvas_initial_structure_observation.md#jupyterlab-467-and-470)
uses `qualification/pre-1.0/2026-12-14-jupyterlab-versions/`. Verify the
manifest and the [previous diagnostic](#december-14-browser-heap-comparison).
The summary identifies both official PyPI wheels and the extra packages
in the temporary 4.7.0 environment. Before and after each control the
server identified its package and application directories. The check
matched 305 static files for 4.6.7 and 300 for 4.7.0 to the wheels and
checked the application version reported by the notebook page.

Use the earlier host and minimal patches with the same MolSysMT test
revision. For each version create a separate environment under
`$B/env` inheriting the base dependencies and link the same two widget
extensions. Install the verified JupyterLab wheel there. The 4.7.0
environment also needed jupyter-builder 1.4.0, jupyterlab-server
2.29.0 and httpx2 2.18.1 with their dependencies. Point
`JUPYTERLAB_DIR` to `$B/env/share/jupyter/lab`. Run only `plain4.sh`
with the two configurations and the minimal test copy. The three
controls use nine executions each. Classify the snapshots before
cleanup. Use the original reader for 4.6.7 and `classify470.mjs`
with the same graph module for 4.7.0. The latter maps the compiled
toolbar factory's cell and list variables to `n` and `c` in place of
`t` and `s`. The initial reader counted the detached elements but
could not follow the renamed variables. The version-specific check
requires a path to every toolbar and every command button.

The receipt includes the original verification script, input metadata,
observer results and per-snapshot path records. Raw heaps, wheels and
temporary environments were disposable. These runs did not exercise
MolSysViewer or establish scientific compatibility with either release.

## Minimal JupyterLab reproducers

The [cell toolbar](pending_bugs/recovered_canvas_initial_structure_observation.md#jupyterlab-report-on-detached-cell-toolbars)
and [kernel comm](pending_bugs/recovered_canvas_initial_structure_observation.md#jupyterlab-report-on-disposed-widget-comms)
examples are self-contained. Their exact snippets and verification
receipts are in `qualification/pre-1.0/2026-12-14-jupyterlab-minimal/`.
Verify the directory manifest before reuse.

The two `core*-only.json` results come from separate fresh JupyterLab
4.7.0 servers with the packages in `core-packages.json`. Each run used
two empty cells and a separate Chrome session. The driver evaluated
the console snippet with top-level await support, waited for two
DevTools Protocol collections and ran the count before and after a heap
snapshot. An earlier harness read the count before asynchronous cell
switching completed. The revised snippet explicitly awaits
completion. The independent runs also corrected a preliminary launcher
that had selected the toolbar snippet twice.

The corresponding path records use `verified.mjs` and `graph.mjs`.
With the application exposed, the signal table's traversal reached the
actual signal constructor via its prototype. The reader checks its
identity and the exception handler path, as well as the live WeakMap key.
The snapshots themselves were discarded. `core2.json` records the earlier
combined smoke check. `text1.json` and `widget1.json` record the previous
drafts' nine-execution controls with `watch.js` observing DOM changes.
Only the latter used the separate environment in `env-packages.json`.
Neither environment included molecular software.

## December 14 popup navigation, capture and Movie

The follow-up uses the [corrected installed pair](#december-14-frame-feedback-and-closed-notebook-views)
and its `pair-shared.json`. MolSysViewer `36765dd9` and MolSysMT
`600e76ad4` supplied the installed modules. The latter is the source
at the MolSysMT 0.24.0 tag. The wheel itself still carries development
version metadata. These are development checks on Linux with Python
3.14.10, Node 24.22.3, Chrome 158.0.8127.88 with SwiftShader,
JupyterLab 4.6.6 and Mol* 5.13.1.

Use `qualification/pre-1.0/2026-12-14-jupyter-followup/`. Check its
manifest and the two wheel hashes first. The receipt includes the
observations, selected decoded frames, test results, launch overlays
and compressed module records. Paths in those records identify the
original disposable installation.

`receiving.json` lists the tested inputs and records the initial
failures alongside their follow-ups. The separate `scope.xml` contains
261 passing checks on frame notifications, ownership of frame feedback,
live capture, Movie operations and codecs. The selection excluded the
four real Jupyter entries in `test_jupyter_live_capture.py`. Use the
individual notebook receipts for browser results.

### Repeating the notebook checks

Follow the [installed setup](#december-11-installed-jupyter-and-documentation-checks)
with the [December 12 mmcif preparation](#december-12-installed-studio-and-documentation-checks).
Use a disposable test tree with `pytest.ini`, `tests/`, the live state
documentation example and the JavaScript test sources. For
`npm run build:harness` include the performance helpers, scripts,
TypeScript source, package configuration, `molsysviewer/remote_protocol.json`
and `molsysviewer/runtime_actions.json`. The browser harness resolves
the installed npm dependencies. Keep the widget runtime from the wheel.

Use MolSysMT test tools at `8f4fab9830828da93b0d611d2a4684c9b7e18dbb`.
Export `G` pointing to their extracted `tests/molsysviewer_molsysmt` directory,
`PAIR` to the verified receipt and `work` to the disposable parent.
Copy `host-observe.py.txt` to `$work/host-observe.py` and apply
`observer.patch` in the test copy only. The observer calls
`InstalledPair.record_loaded` after the first cell and at kernel exit.
It requires MolSysMT, its Rust extension, MolSysViewer and its widget.
Compare the snapshots with `verify_installed_recovery(start, end, loaded_only=True)`.
This checks the files actually loaded and the runtime without forcing
the add-on to load. The scientific receiver checks the add-on separately.

With the two widget extensions available, set `PW_CHROMIUM_BIN` to
Chrome and `MOLSYSVIEWER_NODE` to Node. Set `MOLSYSVIEWER_TEST_INSTALLED`
and `MOLSYSVIEWER_JUPYTER_TEST` to `1`. Run the following pytest
selectors from the test copy using the installed Python with `-I -B`.

| Profile | Selector |
| --- | --- |
| `frame-authority` | `tests/test_jupyter_live_capture.py::test_live_popup_step_before_session_save` |
| `full` | `tests/test_jupyter_live_capture.py::test_live_jupyter_work_files` |
| `movie` | `tests/test_movie_studio.py::test_live_jupyter_movie_authoring` |
| `movie-story` | `tests/test_movie_story.py::test_live_jupyter_movie_story` |

The full capture used the test tree at `3f0442d0` before adding the
separate frame profile. The Movie checks used `imageio-ffmpeg` 0.6.0
in the disposable environment. The executable digest matched the
[December 11 receipt](#december-11-installed-jupyter-and-documentation-checks).

### Tracing a popup step

The initial control expected a single absolute frame message. Inspection
of the trace showed one projection per open renderer. The revised check
verifies both targets, a single Python change and the common revision.
`frame2` passed with those checks. `frame3` also records and checks the
intermediate indices while the outgoing command is held. Its two cases
are in `frame-authority.json`.

For the independent 5,000-structure check, extract a fresh copy of the
same MolSysMT tools and apply `step.patch` at its root. Export
`MOLSYSVIEWER_ROOT` pointing to the MolSysViewer test tree and
`MOLSYSVIEWER_INSTALLED_PAIR_RECEIPT` pointing to `PAIR`. Leave the
provider checkout unset. Run
`tests/molsysviewer_molsysmt/jupyter_receiving_guard.py::test_actual_jupyter_prolonged_popup_controls`
from that copy. The first diagnostic stopped before the step because
`window.jupyterapp` was unavailable. The patch enables
`LabApp.expose_app_in_browser` only on the disposable loopback server
so the observer can subscribe to the kernel connection.

The instrumented cycle (`diag2`) passed in 107.85 seconds. Run
`python -I -B verify-step.py.txt` from the receipt directory to compare
the two traces and the identities before and after recovery. Check the
sequence within each process and the shared revision across processes.
Browser timestamps use milliseconds and kernel timestamps use nanoseconds.
The installed observer verified 1,091 loaded modules at startup and 1,823
after recovery. The session hash matched the kernel ledger. The ten-second
playback interval included nine distinct frames. The 30-cycle result
belongs to the [earlier unmodified receiver](#december-14-frame-feedback-and-closed-notebook-views).

### Independent Movie browser check

The three files `test_movie_export.py`, `test_movie_studio.py` and
`test_movie_story.py` yielded 55 passes and one Chromium launch failure.
The failing node was `test_native_integrated_molecular_movie`. Both
actual notebook tests passed in that selection. A direct browser probe
reproduced Chrome's Unix socket path limit with the long scratch path.
Use a short task-owned `TMPDIR` for this Node entry. The notebook
launcher already does this.

The first two observer attempts checked imports too early, before the
Rust extension and widget were both loaded. Apply `movie-bridge.patch`
to the disposable test tree to observe imports after creating or
recovering the actual view. Build `movie-story.e2e.js`. Place the saved
`bridge-launch` and `bridge.py` scripts without their `.txt` suffixes in
the disposable workspace `W`, with the interpreter at `$W/env/bin/python`.
Make the launcher executable. From the test tree, with `G`, `PAIR`,
`W` and the short `TMPDIR` exported, use the following settings for
this entry only. The native hash applies to the recorded MolSysMT wheel.

```bash
(
    packages="$W/env/lib/python3.14/site-packages"
    export PYTHON="$W/bridge-launch" MOLSYSVIEWER_MOVIE_BROWSER_TEST=1
    export MOLSYSVIEWER_ROOT="$packages/molsysviewer"
    export MSV_RECEIVING_INNER_ROOT="$packages/molsysmt"
    export MOLSYSVIEWER_EXPECTED_NATIVE_SHA256=92075d18e0037f8f8e9ebc929d0c2afb7c68912f8c5c4c46834ad8f44cba89d9
    "$W/env/bin/python" -I -B -m pytest --receptor=llm -p no:cacheprovider \
        tests/test_movie_story.py::test_native_integrated_molecular_movie
)
```

The corrected single-node run passed in 246.23 seconds. Both Python
processes passed the loaded file checks at entry and exit. The original
selection and the targeted pass are recorded separately.

## December 14 documentation scene inventory

**Done for the development pair.** The [updated browser check](https://git.uibcdf.org/MolI/molsysviewer/src/commit/e972ec2055296ccde1a671fde9773659ae32f2da/molsysviewer/js/tests/e2e/docs-static-views.probe.ts)
verified every published scene directly and inside its host pages. The
[inventory](../devtools/e2e/docs_scene_inventory.py) compares the actual
iframe elements in the built pages with the reviewed host and scene pairs.
This catches a missing notebook output, an unexpected live example or a
duplicated placement even if the corresponding direct scene renders.

The first strict build at `55aae1d4` passed. The new check found a live
iframe on the [troubleshooting page](../docs/content/user/troubleshooting/docs_embeds.md).
The page returned HTTP 200 and requested a nonexistent `figure.html`
that returned 404. The corrected site displays the example as code.
Its text equals the markup printed by the installed `embed_iframe` for
the actual page and the 1TCD scene. The page has no live iframe.

**Inputs.** The 12 generators ran in an empty scene directory with the
[December 14 wheels](#december-14-frame-feedback-and-closed-notebook-views)
from MolSysViewer `36765dd9` and MolSysMT `600e76ad4`. Both Sphinx builds
used the same new exports. The reviewed pages and browser checks match
`e972ec20`. The exporter reported `0.25.0+37.g36765dd9`. The installed
runtime and the built site's shared runtime had SHA-256
`7bce2e43a86d92b66f55cdc5b8387da9f230c2331287aef12d7df70dda25ae38`.
The tracked exports were left unchanged for the
[producer decision](next_tag_0_26.md#proposed-inputs-for-0260).

| Check | Result |
| --- | --- |
| Strict Sphinx 9.2.0 | Both builds passed with warnings treated as errors. The historical `1l2y_trajectory.html` stayed outside the site. The downloadable contact timeline matched its source. |
| Chrome 158.0.8127.88 with SwiftShader | 13 direct scenes and 26 placements on 18 pages passed under `/release-preview/molsysviewer/`. All 39 loaded the local runtime with the expected version and transparency, drew molecular geometry and redrew after a camera drag. |
| Python 3.14.10 | 30 static export checks, 6 inventory checks, 17 executable page and documentation checks, 38 export runtime checks and 9 offline browser checks passed. The last selection verified visible and dismissible mismatch warnings and the matching-version control. |
| Installed origins | The MolSysMT observer at `8f4fab983` checked imports. The 18 process records covered 1,983 distinct module files. |

The workbench generator reported the [same concatenation limits](#december-12-installed-studio-and-documentation-checks).
The protein retains its box and the combined system drops `b_factor` and
`occupancy`. Optional Beartype checks were unavailable. This run covers
deployment and interaction. Visible Qt/GPU review remains separate.

**Reproduction.** Verify `qualification/pre-1.0/2026-12-14-docs-scenes/SHA256SUMS`
and the manifests for the installed pair. The directory contains the
before and after HTTP results, per-page browser results, JUnit files,
checksums of the tested pages and scenes, and compressed import records.
`receiving.json` maps them to the source revisions and wheel hashes.
`site.sha256` describes this particular build, including its generated IDs.

For a repeat on Ixtlilton, export the following absolute paths and run
`bash "$E/regenerate.sh.txt"` inside the bounded development job. The
script combines the tested generation and deployment steps for the
corrected source. Use the [general procedure](../docs/content/developer/documentation/web/build_and_layout.md#qualifying-the-published-scenes)
for a different producer.

| Variable | Path |
| --- | --- |
| `R` | MolSysViewer clone containing `e972ec20` and installed JS dependencies. The sibling MolSysMT clone supplies the observer. |
| `D` | The `MolI_dev@3.14` Conda environment prefix. |
| `E` | Shared `2026-12-14-docs-scenes` receipt directory. |
| `FIX14` | Sibling `2026-12-14-retention` directory with `pair-shared.json`. |
| `B` | New empty disposable directory for the installation, exports, Sphinx build and browser logs. |

## December 14 scope review

The [0.26.0 review](next_tag_0_26.md#scope-review-on-december-14) used the
tests at `703ac937dbd8f058cd3ffc7515285ab0b5924a24` with the
[December 14 development wheels](#december-14-frame-feedback-and-closed-notebook-views)
from MolSysViewer `36765dd9` and MolSysMT `600e76ad4`. The observer at
MolSysMT `8f4fab9830828da93b0d611d2a4684c9b7e18dbb` verified 1,091
loaded modules at entry and 1,848 at exit against the wheels.

All 241 cases in 11 files passed on Linux and Python 3.14.10 with zero
skips. They cover interactions, measurements, selections, events, scene
summaries, playback feedback, Movie rebasing and pocket geometry. The
recipe explicitly checks that weighted persistence, detached report
edits and the linked timeline all ran. It requires temporal presence and
atom map composition and exercises the older provider without circular
statistics. Browser and encoder results have separate receipts.

**Reproduction.** Verify `qualification/pre-1.0/2026-12-14-scope-review/SHA256SUMS`
and the sibling `2026-12-14-retention` manifest. The review directory
contains the recipe, pytest log, JUnit results, compressed import records
and `review.json` with both wheel digests and per-module counts.

Use a disposable checkout at the test revision with the sibling MolSysMT
clone providing the observer. In a bounded job on Ixtlilton, export
`R` as the checkout path, `D` as the `MolI_dev@3.14` prefix, `FIX14` as the
retention directory, `E` as the review directory and `B` as a new empty
temporary directory. Use absolute paths. The run used four CPUs, 12 GiB
and one thread per numerical library.

```bash
export PATH="$D/bin:$PATH" TMPDIR="$B" MPLCONFIGDIR="$B/mpl"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export NUMBA_NUM_THREADS=1 RAYON_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
export PYTHONDONTWRITEBYTECODE=1
bash "$E/scope.sh.txt"
```

## December 14 source tag for 0.26.0

[MolSysViewer 0.26.0](https://git.uibcdf.org/MolI/molsysviewer/src/tag/0.26.0)
points to `e84c372f32afcd83b8b1fedf2de20c59f82649a8`. The
[agreed scope](next_tag_0_26.md) covers a Forgejo source tag with local
Linux x86-64 checks on Python 3.14.10 and Mol* 5.13.1. The wheel is a
test input. Hosted CI, public releases, package publication and visible
Qt/GPU review remain separate.

Verify `qualification/0.26/2026-12-14-linux/SHA256SUMS` using the
[checkout manifest](#verify-inputs-from-a-clone). In that directory,
`pair-shared.json` selects the following exact artifacts.

| Input | SHA-256 |
| --- | --- |
| MolSysViewer 0.26.0 wheel | `efb7eff416313c063020f1be6972522bc9949255752cbac85173fe5d4cd7456b` |
| MolSysViewer runtime | `8775243723281ba6fcd07747c59e72d78d70d9635bb0e6fe0b86341328faa5f7` |
| MolSysMT `0.23.0+1132.g600e76ad4` development wheel from [0.24.0 source](https://git.uibcdf.org/MolI/molsysmt/src/commit/600e76ad4f915fea9cdb9053eda03b170e16df09) | `04ba05b4182d1e94125e7196df0dfd1adf1c30a5f41bebb18423bc9d26ac3e6d` |
| MolSysMT Rust extension | `92075d18e0037f8f8e9ebc929d0c2afb7c68912f8c5c4c46834ad8f44cba89d9` |

`wheel-inputs.json` distinguishes the local export input `51c0e9b5`,
the refreshed scenes in `ca58bd6b` and the two test corrections.
`40c878a7` isolates the failing add-on factory from installed providers.
`e84c372f` checks the explicit broken measurement status in Python and
Studio, the missing value and the absence of geometry. All four wheels
passed integrity checks and share the same 706 entries and RECORD digest.
The individual archive digests differ.

| Local check | Result |
| --- | --- |
| Python source at `40c878a7` | 4,969 passed and 45 skipped with `-m "not qt_runtime"`. Only the browser assertion changed afterwards. |
| Installed science at `e84c372f` | 241 passed with zero skips including all three TcTIM persistence tests. The receiver checked 1,091 loaded modules at entry and 1,848 at exit. |
| Frontend | TypeScript and 511 Node tests passed. Chrome 159 passed all 64 core suites across the runs listed in `browser-suites.json`. Installed persistence and keyboard timeline controls passed with `--contact-persistence`. |
| Documentation | The strict Sphinx build and 30 export checks passed. Chrome verified 13 direct scenes and 26 placements on 18 pages. |
| JupyterLab | Seven continuous checks passed on `ca58bd6b`. The popup step, Movie authoring, six stationary captures, eight moving captures, four Studio cases and decoded PNG archive, MP4 and WebM are recorded in `jupyter-checks.json` and the media receipts. |
| Prolonged recovery at `e84c372f` | All 30 cycles passed on one kernel. Each cycle left one open view and zero retained closed Python views. The final snapshot verified 1,823 modules. Browser retention in JupyterLab remains tracked in [#396](https://git.uibcdf.org/MolI/molsysviewer/issues/396). |

`checks.json` lists earlier failures and the corresponding corrections.
The site and browser checks resumed after a host restart. Separating
source and wheel imports, restoring Git tag history and correcting the
Movie test root resolved setup failures. Running the affected Studio and
notebook cases separately kept their original time limits.

To check the archived module hashes and kernel continuity offline, run
the following from the verified evidence directory with `MolI_dev@3.14`.
Set `MOLSYSMT_REPO` to a clone containing the
[receiver revision](https://git.uibcdf.org/MolI/molsysmt/src/commit/8f4fab9830828da93b0d611d2a4684c9b7e18dbb).
The check compares the archived paths and digests to both wheel records
without recreating the original temporary environments.

```bash
(
    set -eu
    sha256sum --quiet --check SHA256SUMS
    receiver=$(mktemp -d)
    trap 'rm -rf -- "$receiver"' EXIT
    git -C "$MOLSYSMT_REPO" archive 8f4fab9830828da93b0d611d2a4684c9b7e18dbb \
        tests/molsysviewer_molsysmt/installed_jupyter_inputs.py | tar -x -C "$receiver"
    python -I -B verify-recovery.py.txt "$receiver"
)
```

## December 15 channel and mouth picks

The two MSV files in `qualification/pre-1.0/2026-12-15-channel-picks/`
come from [MolSysViewer 2b91fa43](https://git.uibcdf.org/MolI/molsysviewer/commit/2b91fa43d1e47e07b81c3d20ac18e39ae58e881a)
with MolSysMT `26aa3071` on Linux and Python 3.14. The sessions store
their molecular systems and relative source names. The
[reader](../molsysviewer/js/tests/e2e/channel-picks-fixture.py) checks
both archives against [the manifest](development_data.sha256), compares
the complete recovered state to the saved records and exports the scene
messages. The add-ons are optional for replay.

Run the [Chromium probe](../molsysviewer/js/tests/e2e/channel-picks.probe.ts)
from the checkout with the development environment active and the npm
dependencies installed.

```bash
PYTHON="$(command -v python)" npm --prefix molsysviewer/js run probe:channel-picks -- \
  /fast_data_2/MolI/molsysviewer/local_data
```

| Archive | Input and producer | Checked groups |
| --- | --- | --- |
| `branched.msv` | [TopoMT f7d26bee](https://git.uibcdf.org/MolI/topomt/commit/f7d26beee02d6f29400e7013d9c754e2be8b295f) rendered `branched_tube_y.pdb` with `pipe`, `rings` and `mouth_rings`. | 25 primary stations, 14 secondary stations, 25 profile rings, one minimum-radius ring and three mouth rings |
| `181L.msv` | [OpenCASTp 40821ec](https://git.uibcdf.org/MolI/opencastp/commit/40821ecb0e5d3c18322a4d72cca560f4396c3188) analyzed `181l.bcif.gz` with the Python backend. The session shows Channel 1 with its wall, lining, supporting spheres and both openings. | 16 faces on Mouth 1 and 8 on Mouth 2, with Mouth 2 styled independently |

The source PDB and BCIF SHA-256 digests are
`d59b2c402f083010f4114caf10889013d1b4828e62ebec25c7b608a014fb4f3e` and
`d6390fe642fa865bb627635b5da136dacccc1b7ba85a331674d8ed86712344fc`,
respectively. The initial run checked the references against the provider
objects before saving. Replay compares click, hover and context references
against those saved records, plus atom triplets and colors on each face.
It resolves rendered groups directly. The [pointer test](../molsysviewer/js/tests/e2e/channel-profile.e2e.ts)
checks clicks on both sides of a repeated station in a smaller scene.

## December 15 rendering baseline

The [181L measurement](performance/rendering_181l_20261215.md) uses the
[December 11 replay inputs](#december-11-surface-and-comparison-replay).
MolSysViewer [2a8aa867](https://git.uibcdf.org/MolI/molsysviewer/commit/2a8aa8673a929895b62a07274f7e2b519252ac35)
produced the SwiftShader reference in
`qualification/pre-1.0/2026-12-15-rendering-181l/`. MolSysViewer
[8269af69](https://git.uibcdf.org/MolI/molsysviewer/commit/8269af69df9f09d86c4e33d5dee75510f47a9d98)
produced the headless RTX 2080 Ti reference in
`qualification/pre-1.0/2026-12-15-rendering-181l-egl/`. Check each directory's
`SHA256SUMS` against [the inventory](development_data.sha256) first.

`181L.png` and `181L.msv` form a single figure bundle. Keep their relative
names. `interactive.png` shows the live surface after the first orbit.
`measurements.json` holds all three launches, software versions, the
observed renderer, module fingerprints and hashes of the test bundles.
`summary.json` can be recomputed with the
[verification command](performance/rendering_181l_20261215.md#verify-from-a-fresh-clone).

## December 15 publication view

[MolSysViewer 0aba2098](https://git.uibcdf.org/MolI/molsysviewer/commit/0aba2098f23e93773d65c9f77093f0d382e8b7eb)
records the recipe for the
[publication comparison](performance/181l_publication_20261215.md).
The new evidence root is `qualification/pre-1.0/2026-12-15-181l-publication/`.
Verify [the inventory](development_data.sha256) and each directory's
`SHA256SUMS` before reading it.

| Subdirectories | Files and intended use |
| --- | --- |
| `ordinary-egl`, `ordinary-swift` | Repeated ordinary reference under the same CPU limits as the new variant. These use the original filenames. |
| `publication-egl`, `publication-swift` | Keep `181L-publication.png` beside `181L-publication.msv`. Compare `no-legend.png` for overlay changes. `interactive.png` shows the editable scene including the section disc. |
| `ordinary2-egl`, `publication2-egl` | Reverse the order for a second GPU pair. Verify the same decoded figures and compare per-stage timing. |
| `hover`, `hover60` | Three EGL launches each, with 100 wall entries after warm-up and five memory samples. Only the second series raises Mol* polling. |
| `hover-fixed` | Same default polling after the controller fix. Check the run-to-run variation before proposing a rate change. |
| `reopen`, `reopen-gc` | Original controller, 30 exports on one page. The separate GC diagnostic records heap, weak references and DOM counters. |
| `reopen-fixed2`, `reopen-gc-fixed` | Same two measurements after the tooltip correction. The first ordinary run failed at cycle 11 and produced no verified bundle. The retry is a separate result. |
| `reopen-confirmation` | Further ordinary replay with 30 matching publication images. |
| `stages` | Separate replay with 30 native, labelled and final RGBA digests plus the matching `native.png` control. |
| `polling`, `polling-repeat` | Two paired series of four launches each. Keep the raw event times, CPU and available GPU counters, and recovered TcTIM interface identities. |
| `tctim-orbit` | Three launches with both picks, 100 draws each, `interface.msv` and the native `interface.png`. Use the inputs receipt for the report. The image has no embedded evidence. |
| `movie-trace` | Four software ZIP traces with per-frame RGBA digests. The diagnostic allowed 55 s per request. Exclude it from registered test results. |
| `gallery` | Untouched 1920 and 600 px openings, matched structure exports and raw measurements for both hosts. |
| `gallery-rejected` | First attempt and native camera details. Exclude it from timing comparisons. |
| `live-png` | Source kernel `recovery.json`. Contains 60 reply observations, Movie progress, endpoint and job digests, frame and camera, decoded controls and cleanup result. |

Each ordinary and publication bundle contains raw `measurements.json` and
derived `summary.json`.
The input for the composition is the edited MSV above. Retain both original
[baseline directories](#december-15-rendering-baseline).

[68498a76](https://git.uibcdf.org/MolI/molsysviewer/commit/68498a76d0d4e0fa0813022aa52ba9c7acce3661)
records the browser protocol. The first probes used the pre-fix runtime
from the `0aba2098` recipe. Its test harness digest starts `1047108b1862`.
The [controller correction](https://git.uibcdf.org/MolI/molsysviewer/commit/88b918e61183f4779aa80067b6a3917bf6771aa5)
changes the harness digest to `b043844ce2ec`. The source notebook check
uses [17987d24](https://git.uibcdf.org/MolI/molsysviewer/commit/17987d24022f091dd71452b3f5bcc8c318c6ba87).
These revisions identify the relevant implementation changes. Each run
took place during development with the input digests in its own receipt.

The confirmation used the `5672f0ef` baseline. [86d3195c](https://git.uibcdf.org/MolI/molsysviewer/commit/86d3195cc8c5780b9698da1cf0049e08a1f6d0ea)
records the three-stage check, including the native digest from the
first matched cycle. The staged and subsequent GPU harness digest starts
`4f6a2de82442`. [34ccb83c](https://git.uibcdf.org/MolI/molsysviewer/commit/34ccb83c4577ad5321fb10771c26964e4dc04a04)
contains the paired measurement, TcTIM checks and consolidated Movie
trace. The first polling summary was derived from the raw records
after collection. The repeat produced it inline with identical inputs.

The [interaction study](performance/181l_interaction_20261215.md)
documents the physical GPU probes and the software notebook separately.
Each browser probe records the actual Python and harness fingerprints in
`inputs.json`. Verify nested manifests as well as the shared inventory.

```bash
base=/fast_data_2/MolI/molsysviewer/local_data/qualification/pre-1.0/2026-12-15-181l-publication
for set_dir in "$base"/*; do
    (cd "$set_dir" && sha256sum --check --quiet SHA256SUMS) || exit 1
done
```

## December 15 physical trajectory measurements

[The HP35 protocol](performance/trajectory_scale_20261211.md#physical-gpu-follow-up-on-december-15)
uses the [original inputs](#december-11-trajectory-scale-and-kernel-control).
Under `qualification/pre-1.0/` check the root inventory here, the
dated directories' manifests and all relevant fixture and result
subdirectory manifests. The original files remain unchanged.

* [e824797d](https://git.uibcdf.org/MolI/molsysviewer/commit/e824797d4513001a6e75012b2abae8f7504196c3)
  produced the `2026-12-15-scale-egl/` protocol. Its `large/` and
  `xlarge/` results each contain three raw browser reports, the device
  monitor readings and an independently recomputable `summary.json`.
  The root `inputs.json` identifies the harness, observer, compiled
  benchmark, hardware and software versions.
* [6d406e7d](https://git.uibcdf.org/MolI/molsysviewer/commit/6d406e7d95c08d15dcac880081c66bc591de850f)
  adds `2026-12-15-revisits-egl/` with three separate profiled runs of
  the 104,856-atom case. Keep the 10 warm-ups per run separate from the
  100 timed returns. Recheck identity, timings and draw witnesses with
  the [offline verifier](../devtools/benchmarks/trajectory_orbit.py).
  The optional trace changes the harness bytes. Use the input digest
  recorded in this directory for this series.
* [The state comparison](performance/hp35_state_updates_20261215.md)
  uses `qualification/pre-1.0/2026-12-15-hp35-state-egl/`. Check
  `SHA256SUMS` from each directory including the nested ones. The
  root `inputs.json` records full revisions and digests of the drivers,
  browser inputs and compiled test bundles. `control/` repeats
  `3bf1ec48`. `large/` and `xlarge/` use the December 11 fixtures and
  [819840b2](https://git.uibcdf.org/MolI/molsysviewer/commit/819840b2e8393c28e61b65a41dd40afdf9d8ce36).
  `cpu/` adds an independent Chrome sample on
  [29eb6cdd](https://git.uibcdf.org/MolI/molsysviewer/commit/29eb6cdd1160ce2b6847f05e41242f4db7971bcf).
  The CPU profiles use repository-relative script URLs.
* [45219683](https://git.uibcdf.org/MolI/molsysviewer/commit/452196832d72b935affc16787b24a71c1a85b29a)
  produced the comparison's `polymer/fixtures/{large,xlarge}/` with
  `emit_array_native_fixture` in the [scale driver](../devtools/benchmarks/representative_scale_gate.py).
  The two binary planes for each size agree with their December 11
  counterparts. Only the native entity indices and type table were
  added to the metadata. `polymer/large/`, `polymer/xlarge/` and
  `polymer/cpu/` use these inputs. `peptides/` holds the seven PNGs,
  the offline comparison, native selections, cameras and probe sources.
* [c893ccce](https://git.uibcdf.org/MolI/molsysviewer/commit/c893cccee1448c29b624142409889b659debac1c)
  uses the same `polymer/fixtures/` for `studio/{large,xlarge}/`.
  Compare `polymer/timeline/` and `studio/timeline/` separately from
  timings. `diagnostics/` holds the reversible layout controls, scripts,
  compilation hashes and the pentalanine mutation result. The first
  exploratory hide control retained references in its callback and
  is excluded from the retention evidence.
  `studio/181l-ordinary/` and `studio/181l-publication/` contain fresh
  three-launch EGL comparisons and independent verification on
  `c893ccce`. They use the unchanged 181L driver and the reviewed
  Studio harness. All six decoded digests match the corresponding
  [earlier images](performance/181l_publication_20261215.md).

## December 15 Studio and Movie software checks

Verify `qualification/pre-1.0/2026-12-15-studio-software/SHA256SUMS`
and the manifests in `studio-images/` and `movie-images/`.
[c893ccce](https://git.uibcdf.org/MolI/molsysviewer/commit/c893cccee1448c29b624142409889b659debac1c)
supplied the product and browser cases. The [eight-CPU record](performance/181l_interaction_20261215.md#software-checks-on-eight-cpus)
explains the runner and limits. `inputs.json` records them together
with the original ZIP and MP4 digests. Check `compiled.sha256.txt` from
`molsysviewer/js` after building. Direct controls have separate logs.

Studio keeps three PNG pairs and camera observations. Movie keeps the
four original PNG frames from the ZIP, its manifest and two decoded
samples per format with pixel observations. The raw ZIP and MP4 embed
the local source path. The stored manifest replaces the checkout parent
with `$REPOS`. The inner Python origin receipt uses `$REPOS` and
`$CONDA_PREFIX` and adds the checked module hashes. The stored images
are unchanged. Recreate the containers with the registered Movie case.

## December 15 HP35 water diagnostic

Verify `qualification/pre-1.0/2026-12-15-hp35-water-egl/SHA256SUMS`.
[fbdff68c](https://git.uibcdf.org/MolI/molsysviewer/commit/fbdff68c3a9e1db4b1c197c182f5f395064a858b)
supplied the [single diagnostic run](performance/hp35_state_updates_20261215.md#water-lines-and-points).
It uses the earlier `2026-12-15-hp35-state-egl/polymer/fixtures/xlarge/`
and checks draw witnesses against `studio/xlarge/run-1.json` there.
The build script pins the installed Mol* input. The directory contains
the monitor, service log, source and compiled hashes, GPU samples,
per-visual intervals and summary. Keep this separate from timing series.

## December 16 HP35 hierarchy and interaction

Verify the manifests in `qualification/pre-1.0/2026-12-16-hp35-studio-egl/`
and each immediate child directory. Also verify the [December 15 inputs](#december-15-physical-trajectory-measurements).
The [comparison](performance/hp35_studio_20261216.md) uses the unchanged
`2026-12-15-hp35-state-egl/polymer/fixtures/` and compares against
its sibling `studio/`. The new root's `inputs.json` lists the exact
product and test revisions.

* `mount-before/` and `mount-after/` compare `6674d415` and `6e7fc2a8`.
  Each contains a separate water and panel diagnostic with 110 returns.
* `click-before/` and `click-after/` compare `6e7fc2a8` and `267ec82b`.
  Each has two Studio screenshots and the native source indices.
* `large/` and `xlarge/` contain three standard EGL runs each on
  `267ec82b`, with summaries and device memory samples.
* `memory-large/` repeats the smaller case with the corrected graphics
  process monitor. Only this series and `xlarge/` have `graphics.json`.
  Keep these extra launches out of the timing comparison.
* `probes/` contains the isolated builders, monitors, source hashes,
  harness identities and selected software browser logs. The first
  attempt to attribute graphics memory did not match Chrome's command
  line. Keep the missing samples distinct from zero memory use.

Verify `qualification/pre-1.0/2026-12-16-hp35-selection-egl/` and its
immediate child manifests separately. Its `inputs.json` pins the Studio
root above. Each of `trace-1/` through `trace-3/` contains the filtered
page timeline, screenshots, memory samples, service log and summary.
The extra builder in `probes/` takes the preceding selection builder
as input. Run `python -B probes/measure.py.txt trace-1/run-1.json`
from this directory to recompute a summary. The [selection traces](performance/hp35_studio_20261216.md#what-takes-time-after-a-click)
are separate from the uninstrumented comparison.

## December 16 Studio layout and water edges

Check the root and each immediate child manifest under
`qualification/pre-1.0/2026-12-16-hp35-layout-egl/`. The
[comparison](performance/hp35_layout_20261216.md) reuses the polymer
fixtures and both [previous December 16 directories](#december-16-hp35-hierarchy-and-interaction).
Their root hashes and the revisions are in `inputs.json`.

* `reverse-1/` through `reverse-3/` use the earlier product with Ser3
  first. `replay-*/` repeats that order after the change. `forward-*/`
  repeats Met1 first for comparison with the previous
  `2026-12-16-hp35-selection-egl/trace-*/`. After indexing the groups,
  `indexed-1/` through `indexed-3/` start with Met1 and
  `indexed-reverse-*/` starts with Ser3.
* `isolate/`, `contain/`, `flex/` and `body/` are independent
  experiments. Counter suppression and temporary CSS apply only inside
  those probes. `dispatch-*/` contains separate method timings for
  the control, the layout change and the index.
* `edges-1/` and `edges-2/` record the full solvent update on the
  larger fixture. The geometry tuple and time origin are in `inputs.json`.
* `probes/` contains the incremental builders and source and harness
  digests. Use the earlier observers and builders as described in the
  [reproduction procedure](performance/hp35_layout_20261216.md#verification-and-reproduction).
  `browser/` holds the separate software checks, including the initial
  screenshot path failure and the subsequent compact and wide captures.

## December 16 HP35 marking and line writes

Verify `qualification/pre-1.0/2026-12-16-hp35-native-egl/` and all
immediate child manifests. The [comparison and procedure](performance/hp35_native_20261216.md)
use the same polymer fixtures and the previous three December 16
directories. The hashes for those inputs, host details, data fields
and program timings are in `inputs.json`.

* `native-base-*/` and `native-prepare-*/` use `b20d4a6f`. The latter
  starts linking before opening. `native-ready-*/` uses the rejected
  early placement from `probes/early.patch.txt` on that control.
  `native-settle-*/` uses `2974e437` at the last inset update.
  `direct-*/` replays the previous drivers against that source with
  the regular harness. A `reverse` token means Ser3 first.
* `water-1/` uses the control. `water-2/` uses `2974e437`.
  `bulk-1/` and `bulk-2/` add an experimental line writer to the
  latter in a disposable harness. Every folder includes a separate
  CPU profile and classification alongside the original run.
* `screen-control/` and `screen-bulk/` compare water bond picks on
  frames 6, 9 and 6 on the smaller fixture. `probes/boundaries.json`
  records the separate nine-style comparison.
* `probes/` holds incremental builders, hashes and analysis scripts.
  `browser/` holds the two software logs and the early Studio layout
  captures. The browser runs used reviewed local changes on the
  logged parent commit. Source digests identify the tested trees.

## December 16 HP35 pointer input

Verify `qualification/pre-1.0/2026-12-16-hp35-hover-egl/` and every
immediate child manifest. [Pointer measurements and reproduction](performance/hp35_hover_20261216.md)
use the same large polymer fixture. The root `inputs.json` links the
five prior inventories by digest and records versions, resource limits
and per-phase medians. Each run includes three PNGs, the raw observation,
GPU samples at 250 ms and a service log. Traced runs also have a summary.

* `hover-*/` uses `c1d4fced`. `final-*/` uses `0e80e42e` with the same
  driver. Each has two fresh launches per order. A `reverse` token puts
  Ser3 first. `ordinary-*/` uses the regular product harness once per
  order without a Chrome trace or native instrumentation.
* `probe-*/`, `sweep-1/` and `live-*/` isolate structure identity and
  hit testing on the control. The driver chooses the intervention by
  directory name. Retain those names for reproduction.
* `probes/` adds the drivers, source and build hashes and analysis
  script. `browser/` records the blocked pointer before welcome card
  cleanup, the successful rerun, five other suites and the JS unit run.
  The optional failure patch applies only in a disposable worktree.

## December 16 Studio PNG recovery

Verify `qualification/pre-1.0/2026-12-16-studio-png/SHA256SUMS` and
`live-png/SHA256SUMS` inside that directory. The [source kernel repeat](performance/hp35_hover_20261216.md#live-kernel-replay)
uses the previous `2026-12-15-181l-publication/live-png/recovery.json`
as its control. The new `sources.sha256` checks the driver and affected
TypeScript inputs from the repository root. The module fingerprints
in `live-png/recovery.json` were checked in the kernel. The MolSysMT
Python entry changed between runs. Its native extension hash matched.

Use `live-png/summarize.py.txt` with Python on a successful new
`live-png` test output directory before removing that workspace.
It produces the shareable JSON on standard output. Review it for
private data and verify the camera, frame and digest comparison before
retention. Keep notebooks, server logs and raw identifiers out of the
shared inventory.

## December 16 HP35 Studio reopening

Verify `qualification/pre-1.0/2026-12-16-hp35-open-egl/` and each
immediate child manifest. [Reopening Studio](performance/hp35_open_20261216.md)
uses the large polymer fixture. `inputs.json` records the six earlier
inventories, launch limits, versions, hashes of the two revisions
and medians. Each launch retains raw JSON, GPU samples, three captures
and a service log. Traces include per-action summaries.

* `base-[12]`, `layer-[12]`, `quiet-1` and `rest-1` use `d58b1e4f`.
  `final-[12]` uses `84c688db`. `row-[12]` omits the surface hint.
  Keep these names for the probe switches. The three `-gc` runs add
  a collection after the last image with the hierarchy mounted.
* `ordinary-1` and `ordinary-reverse-1` repeat the untraced pointer
  study with the product harness. `resize-1` and `resize-bound-1`
  measure width reads. Only the latter changes canvas containment.
* `probes/` adds source and build hashes, the fixed schedule and
  diagnostic drivers, a reversible patch and two analysis scripts.
  `browser/` records the first interaction suite on the isolated
  listener change and the product unit and six-suite browser checks.

## December 16 HP35 first hover

Verify `qualification/pre-1.0/2026-12-16-hp35-shade-egl/` and each
immediate child manifest. [First shaded hover](performance/hp35_shading_20261216.md)
uses the product at `84c688db` on checkpoint `cee0894b` with the same
large polymer fixture. `inputs.json` links the earlier inventories
by SHA-256. `probes/` adds the guarded builder, the timing script
and two build manifests. The instrumented runs use `shade.sha256`.
The ordinary harness uses `plain.sha256` for its driver.

Keep the folder names for reproduction. `ribbon`, `sticks` and `space`
select cartoon, ball-and-stick and spacefill respectively. `reverse`
starts with Ser3. The four `ordinary-*` runs complement the existing
ordinary spacefill captures in the reopening inventory. Each of the
ten launches retains raw results, three images, a summary with pixel
comparisons and timing, a service log and GPU samples.

## December 16 HP35 preparation and recovery

Verify `qualification/pre-1.0/2026-12-16-hp35-warm-egl/` and every child
manifest. The [measurement guide](performance/hp35_preparation_20261216.md)
covers 34 launches on the same ten-plane polymer fixture. Preserve the
folder names. The observer uses them to choose the style, order, context
losses and captures.

* Two controls repeat the previous shading study. Nine `cold-` and
  `warm-` pairs isolate early program acquisition at `f024f96b`.
  The initial restore captures include intermediate samples.
* Seven `original-` and `integrated-` pairs compare the standard harness
  at `f024f96b` and `75e92e40`. Repetitions 2 and 3 ran separately from
  the software suites. Each folder holds the raw trace, GPU samples,
  PNGs, timings and service log.
* `inputs.json` records the builds and the earlier manifest hashes.
  `probes/` holds the additional scripts and build inputs. Use
  `original.sha256` for the earlier harness and `normal.sha256` for the
  integrated one. `browser/` holds local validation logs.
  `package-review.json` records the 5.14.0 registry integrity and nine
  file comparisons without redistributing the package.

## December 16 HP35 canvas resize

Verify `qualification/pre-1.0/2026-12-16-hp35-resize-egl/` and each
child manifest. The [comparison](performance/hp35_resize_20261216.md)
uses the large HP35 polymer fixture. Keep the directory names.
Each of the 27 launches includes raw measurements, a summary, three
PNGs, a service log and device samples.

* Thirteen short probes use the previous build with isolated interventions.
  The `auto`, `flat` and `boxes` controls intentionally alter the hierarchy.
* Seven traced and seven ordinary longer runs cover a dozen reopenings
  each. `before-` uses `7cb50999`. `after-` is the discarded containment
  prototype. **Only `guard-` uses the final runtime.** `fractional`
  denotes 1.25 device pixels per CSS pixel. Compare PNGs at like scale.
* `inputs.json` links earlier inventories. `probes/` holds the extra
  builders, SHA-256 records, two experimental patches and the analysis
  script. `browser/` retains the baseline failure, intermediate attempts,
  intentional negative checks, candidate checks and final scoped validation.
  Keep the Jupyter observations separate from any installed qualification.

## December 16 water lines

Verify `qualification/pre-1.0/2026-12-16-water-lines-egl/` and all
18 child manifests. The [second GPU comparison](performance/water_lines_20261216.md)
uses the unchanged HP35 polymer fixtures and the five POPC planes
in `popc/`. Follow `inputs.json` to the earlier inventories. The
source PSF and DCD remain in MolSysMT. `probes/popc.sha256.txt` is
relative to its `molsysmt/data/` directory.

* `source.json`, `box-check.json` and `imports.json` record independent
  transfer checks and the modules loaded by the exporter.
* `device.json` records two texture allocation challenges. Eight
  `plain` launches contribute to `timings.json`. Six separate
  `inspect` launches include the three views, geometry and picks.
  `hp` uses 72 HP35 units and `large` uses 24. Each launch includes
  device samples and a service result.
* `standalone/` holds the official package input hashes and two series
  of six Node processes. `boundaries.json` repeats the 5.x style tests.
  The scripts and build fingerprints under `probes/` are inert text.
  Rebuild in a fresh workspace. Do not execute from shared storage.
* `diagnostics/` preserves the unsupported device paths, the first
  process identification failure and the automatic POPC view without
  water lines. Exclude those runs from the comparison.

## December 16 TcTIM cadence

Verify `qualification/pre-1.0/2026-12-16-tctim-cadence-egl/` and
its eight child manifests. The [study](performance/tctim_cadence_20261216.md)
uses the original December 15 `tctim-orbit` image and a separately
recovered `interface.msv`. Use the relative references in `inputs.json`.
The scene digest is unchanged. `imports.json` records the exporting
process and `cadence.json` summarizes three instrumented traces.

* `ordinary/` and `trace/` each cover three Chrome processes.
  `reuse/` covers 30 cycles and `gc/` six with explicit collection.
  `cache/` and `second/` each start with a fresh NVIDIA cache.
  `disabled/` is the intervening control. Retain the cache size
  records. The driver caches themselves are disposable.
* Each series retains raw measurements, memory samples, service status
  and the SHA-256 of each native capture in `images.json`. All 51
  match the existing PNG, so the inventory stores no duplicate images.
  `probes/` holds inert source text and input digests. Use an empty
  workspace for replay.

### 181L Studio rehearsal on December 16

Verify `qualification/pre-1.0/2026-12-16-181l-studio-egl/SHA256SUMS`
and `probes/SHA256SUMS`. The [study](performance/181l_trials_20261216.md)
used the original `2026-12-15-rendering-181l/181L.msv` and Chrome on GPU 1.
The two PNGs are automated Studio downloads. No participant data.

* `direct2.txt` records the intercepted click on the previous runtime.
  `query2.txt` records its independent selection control. `after.txt`
  and `wall.txt` record the corrected pointer routes. The SwiftShader
  regression appears in `red.txt` and `green.txt`.
* `replay.json` records the three live poses per route, ordered selections,
  independent reader hashes, state and PNG digests. The six temporary
  session archives inherited a producer path from the source MSV. Keep
  their digests here and use the registered original for new runs.
* `sources.json` identifies the final source inputs. The inert scripts
  under `probes/` use `control.mjs` for the query, `direct2.mjs` for
  the old menu, `oxygen.mjs` for the new menu and `driver.mjs` for
  the wall. Bundle each as stdin from `molsysviewer/js` with esbuild
  using `--bundle --platform=node --format=cjs --external:playwright`.
  Use a fresh scratch directory with `start.msv` and the Python environment
  of the checkout under test. Supply `W`, `ROOT`, `PYTHON` and the JS
  package's `node_modules` as `NODE_PATH`. Keep each run's outputs
  separate. The device wrapper and service limits are specific to
  Ixtlilton. Review the current allocation before using them.

Verify `qualification/pre-1.0/2026-12-16-181l-pick-replay/SHA256SUMS`
for the [six additional renders](performance/181l_trials_20261216.md#figure-regression-after-the-change).
The receipt contains the raw measurements, summaries and harness commands.
Use the corresponding `ordinary-egl` and `publication-egl` images from the
December 15 comparison. The six new RGBA hashes match those two files.
The wrapper used the current test harness and rebuilt the surface probe
without writing to the harness while the browser checks were running.

## December 16 installed rendering

Verify `qualification/pre-1.0/2026-12-16-installed-rendering/SHA256SUMS`
against the [inventory](development_data.sha256) and each file against
that manifest. The [181L and notebook report](performance/181l_installed_20261216.md)
covers this Linux development build on Python 3.14.10.

| Artifact | Source revision | SHA-256 |
| --- | --- | --- |
| MolSysViewer `0.26.0+77.ga47b4d93` | `a47b4d938a856de0f44d1689fc33fcae218cbb45` | `b9c2e4664fe2c180ecfbe4ac4db3be86ae58de6c7903027d576c15d17d645ad0` |
| Widget runtime in the wheel | Same source | `31932eccce5006cff87448f281eb7f8b72a3f0492f4e3c823610bc380376b179` |
| MolSysMT `0.23.0+1132.g600e76ad4` | `600e76ad4f915fea9cdb9053eda03b170e16df09` | `04ba05b4182d1e94125e7196df0dfd1adf1c30a5f41bebb18423bc9d26ac3e6d` |

`pair-shared.json` points to the retained MolSysViewer wheel and the
existing MolSysMT wheel in its owner's shared data. `installed.json`
reports scientific recovery and the four producer file comparisons.
`recovery.json` records decoded pixels and hashed identifiers.
`checks.json` covers the five live profiles. `module-checks.json.gz`
keeps the original module names, paths relative to the installation
and SHA-256 values. After the MolSysMT guard checked both snapshots
in each kernel we replaced process IDs with local ordinals, the private
prefix with `env` and the pair paths with the shared locations.

### Replay from the retained wheels

Run from the current MolSysViewer checkout in `MolI_dev@3.14`.
Set `MSM` to a MolSysMT repository containing the observer revision.
The offline step checks both archives, their RECORD entries and the
kernel snapshots before creating a separate environment for the reader.
The second installation reproduced the complete report byte for byte
with the recorded support packages. Module counts can depend on the
environment. The reader also verifies each of the eight original bundle
manifests against the checkout.

```bash
(
    set -eu -o pipefail
    checkout=$PWD
    data=/fast_data_2/MolI/molsysviewer/local_data
    e="$data/qualification/pre-1.0/2026-12-16-installed-rendering"
    (cd "$data" && sha256sum --quiet --check "$checkout/devguide/development_data.sha256")
    (cd "$e" && sha256sum --quiet --check SHA256SUMS)
    fresh=$(mktemp -d)
    trap 'rm -rf -- "$fresh"' EXIT
    export MPLCONFIGDIR="$fresh/mpl" PIP_CACHE_DIR="$fresh/pip"
    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
    observer=tests/molsysviewer_molsysmt/installed_jupyter_inputs.py
    git -C "$MSM" archive 8f4fab9830828da93b0d611d2a4684c9b7e18dbb "$observer" | tar -x -C "$fresh"
    python -I -B "$e/verify-recovery.py.txt" "$fresh"
    python -B -m venv --system-site-packages "$fresh/env"
    py="$fresh/env/bin/python"
    "$py" -I -B - "$e/pair-shared.json" <<'PY'
import json, subprocess, sys
from pathlib import Path
packages = json.loads(Path(sys.argv[1]).read_text())["packages"]
subprocess.run([sys.executable, "-I", "-B", "-m", "pip", "install", "--ignore-installed",
                "--no-index", "--no-deps", "--no-compile",
                *(item["path"] for item in packages.values())], check=True)
PY
    cp -a "$CONDA_PREFIX"/lib/python3.14/site-packages/mmcif{,-1.1.1.dist-info} \
        "$fresh/env/lib/python3.14/site-packages/"
    "$py" -I -B devtools/benchmarks/rendering_181l.py verify-installed "$data" \
        --pair "$e/pair-shared.json" --observer "$fresh/$observer" --output "$fresh/recovered.json"
    cmp "$fresh/recovered.json" "$e/installed.json"
)
```

For the [strict tests](../tests/test_181l_installed.py) set
`MOLSYSVIEWER_RENDERING_DATA`, `MOLSYSVIEWER_181L_WHEEL_PYTHON`,
`MOLSYSVIEWER_181L_PAIR` and `MOLSYSVIEWER_181L_OBSERVER` to the
data root, isolated interpreter, pair receipt and extracted observer.
Run them before removing the environment.

### Repeating the live checks

The receipt includes the command files as inert text. Read them before
reuse. Start with a clean clone with tags and `main` at `a47b4d93` and the
locked JS dependencies. Use the [wheel build procedure](#december-12-installed-studio-and-documentation-checks).
Verify the [retention](#december-14-frame-feedback-and-closed-notebook-views)
and [observer](#repeating-the-notebook-checks) receipts first. Use a fresh
private short directory for `work` and a separate directory for `W`.
Export the following paths with the variables from the example above.

```bash
export ROOT="$PWD" js="$PWD/molsysviewer/js" q="$data/qualification/pre-1.0"
export ret="$q/2026-12-14-retention" follow="$q/2026-12-14-jupyter-followup"
export rev=8f4fab9830828da93b0d611d2a4684c9b7e18dbb
export G="$work/guard/tests/molsysviewer_molsysmt" PAIR="$work/pair.json"
export t="$work/tree" py="$work/env/bin/python" MSM work W
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4 PW_CHROMIUM_BIN=/usr/bin/google-chrome
bash "$e/prepare.sh.txt"
bash "$e/install.sh.txt"
bash "$e/live.sh.txt" png
bash "$e/full.sh.txt" files
bash "$e/extra.sh.txt" extra
```

The preparation rebuilds the wheel from a clean sdist with matching JS
sources and checks its runtime. A rebuild can change archive bytes.
`install.sh.txt` records the actual wheel digest, builds the harness in
a test-only copy and applies the earlier notebook observer there. The
five tests use individual deadlines inside bounded user services.
Review available resources first. The services used CPUs 0–7, a 10 GiB
memory high threshold, a 12 GiB limit, no swap and 512 tasks.

Use `summarize.py.txt` on `$work/png` to produce a fresh `recovery.json`.
The installed observer precedes the unique PNG origin assignment.
`collect.py.txt` expects this file, the installed reader report and a
new shared pair receipt under `$W/evidence`. Review the reduced outputs
and verify the new inventory before removing both workspaces. Keep
the raw notebooks, logs and authentication material private and temporary.

## December 16 TcTIM hover

Verify the [inventory](development_data.sha256) and
`qualification/pre-1.0/2026-12-16-tctim-hover-egl/SHA256SUMS`
(SHA-256 `f2f9c5cb02511a69f207d68476d0c483d679e8eeac4c941564485a5466ba8647`).
The root manifest binds the child manifests. The [report](performance/tctim_hover_20261216.md)
covers MolSysViewer `ab1b851c` through
[`4ea4c07b`](https://git.uibcdf.org/MolI/molsysviewer/commit/4ea4c07be7998f49c0dd9acebeb66fc166e79895)
with installed Mol* 5.13.1. The source checkout of Mol* supplied
no browser code. Use `inputs.json` for the exact inputs of each series.

| Directory | Contents |
| --- | --- |
| `pilot`, `early`, `late`, `immediate` | Seven exploratory launches with different linking schedules. |
| `plainwait`, `linkwait`, `idle` | Six launches before the change, including two empty hits. |
| `steady`, `linked`, `quick` | Six corresponding launches with the new fence policy. |
| `pointer`, `repeat`, `replay` | Three fresh Chrome processes each. Pointer, orbit, memory and image measurements. The isolated replay includes its own recovered MSV. Use the [original TcTIM PNG](performance/181l_interaction_20261215.md#tctim-interface) for all nine identical exports. |
| `181l` | Six final EGL control renders. Compare the two measurement files with `2026-12-16-181l-pick-replay`. These services used CPUs 10–13, 5 GiB memory high and 6 GiB maximum. |
| `probes` | Reviewable scripts, native diagnostics and source and harness hashes. The two patches describe earlier test harnesses. Use `final.sha256.txt` for replay. |
| `support` | Two generated development version modules and the compressed Linux x86-64 MolSysMT extension. Its observed uncompressed SHA-256 starts `baf0ea84c0e5`. The original native build revision is unknown. |

The first attempt from a changing MolSysMT checkout stopped at the
import comparison. `rejected-imports.json` records the three different
hashes. The final replay extracted the Python package from MolSysMT
`805061b8b8762d397d2411d74d25ff0ca154052b` inside disposable storage.
Only the generated module and native extension came from `support`.
The script checks the files before and after the recipe and compares
the actual inner imports to `imports.json`. A fresh MSV may have a
different source ID and creation time. The recovered observation,
ordered coordinates, atom table and serialized browser scene must match.

### Repeat the pointer measurement

From the checkout in `MolI_dev@3.14`, verify the data and run the
offline tests first.

```bash
export data=/fast_data_2/MolI/molsysviewer/local_data
export MOLSYSVIEWER_RENDERING_DATA="$data"
export q="$data/qualification/pre-1.0" ROOT="$PWD"
export record="$q/2026-12-16-tctim-hover-egl"
(
    set -e
    cd "$data"
    sha256sum --check --quiet "$ROOT/devguide/development_data.sha256"
    cd "$record"
    sha256sum --check --quiet SHA256SUMS
    for manifest in */SHA256SUMS
    do
        (cd "${manifest%/*}" && sha256sum --check --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_tctim_hover.py
```

For the exact run on Ixtlilton, use the source at `4ea4c07b`, the locked
npm inputs and the sibling MolSysMT Git repository. Check the generated
MolSysViewer version module against the retained text. If it differs,
use a disposable source tree with the recorded module. Leave the active
checkout untouched. Check the [device mapping and memory headroom](performance/water_lines_20261216.md#device-identity-and-limits)
before starting. The GPU launcher expects PCI `03:00.0`, NVIDIA 1,
`card0` and `renderD129`. The observer samples every 250 ms.

```bash
export js="$ROOT/molsysviewer/js" PYTHON="$(command -v python)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export PW_CHROMIUM_BIN=/usr/bin/google-chrome
export pair="$q/2026-12-15-hp35-state-egl" prior="$q/2026-12-15-revisits-egl"
export old="$q/2026-12-15-hp35-water-egl" scale="$q/2026-12-11-scale"
export fixtures="$scale/fixtures" W="$(mktemp -d "$ROOT/.hover-XXXXXXXX")"
(cd "$js" && npm run build:harness)
bash "$record/probes/run.sh.txt"
```

Each run needs an empty `W`. Use `--prepare-only` to stop after the
input checks. The two services use CPUs 0–7 with four CPUs of quota,
10 GiB memory high, 12 GiB maximum, zero swap, 512 tasks and 610 s
each. Check `$W/scene.log`, `$W/repeat.log` and `$W/repeat/bundle`.
Retain relevant differences, then remove the disposable tree and its
driver cache.

For a new measurement on another RTX 2080 Ti, select an unused output
path under an existing directory and run the ordinary benchmark.
This route checks the model. The isolated device selection and
driver cache history above are specific to the Ixtlilton replay.

```bash
python -B devtools/benchmarks/rendering_181l_review.py tctim-hover "$data" "$newdir" --gpu "GeForce RTX 2080 Ti"
```

## December 16 TcTIM pick linking

Verify `qualification/pre-1.0/2026-12-16-tctim-linking-egl/SHA256SUMS`
against the [component inventory](development_data.sha256), then
verify the manifest in each child directory. The [measurements](performance/tctim_pick_linking_20261216.md)
use the [December 16 TcTIM hover](#december-16-tctim-hover) receiver.
The recipe reproduced its complete import list and browser scene.
The new `interface.msv` carries its own creation time. Keep the
December 15 PNG as the reference for all these exports.

| Inputs | Runs |
| --- | --- |
| `pilot.sha256.txt` | 24 exploratory launches from `a2879a48`. The first four schedules use the orbit in `orbit.js.txt`. The later `motion.js.txt` adds pointer schedules. `inputs.json` identifies each one. |
| `original.sha256.txt` | `reference`, `blankreference` and `second` use the new native test fixture with the compatibility scripts from `a2879a48ce5dccbf29ec625be8d86218af8a74ec`. |
| `product.sha256.txt` | `product`, `blankproduct`, `replica` and `repeat` use [`20c095ed`](https://git.uibcdf.org/MolI/molsysviewer/commit/20c095ed32c74c88ace7ae8d6a817d6b8e89581d). The first three retain WebGL traces. `repeat` uses the earlier driver without those traces. |
| `native.json` | Synchronous and asynchronous WebGL controls. The original EGL assertion failed with one link before lookup. The two SwiftShader controls exercised the fallback. |
| `181l` | Ordinary and publication EGL measurements with the product harness. The [earlier verification](#181l-studio-rehearsal-on-december-16) supplies the images and launch scripts. |

The launch directories include per-process GPU allocation, peak memory
and timings. Where present, each row of `cpu.json` records Unix time in
milliseconds, cumulative CPU microseconds, number of throttled periods
and cumulative throttled microseconds for the service. The observer
requests a sample every 25 ms. The graphics monitor uses 250 ms.
The first uses cgroup counters and the second uses `nvidia-smi`.
Use the same [device checks and limits](performance/water_lines_20261216.md#device-identity-and-limits).

### Replay with the updated build

Follow [the previous setup](#repeat-the-pointer-measurement) through
the environment exports, using the updated source for this run.
Keep `record` pointed at the previous hover study. Give `W` a fresh
empty directory. From the repository root in `MolI_dev@3.14`,
run the following.

```bash
export motion="$q/2026-12-16-tctim-linking-egl"
(
    set -e
    cd "$data"
    sha256sum --check --quiet "$ROOT/devguide/development_data.sha256"
    cd "$motion"
    sha256sum --check --quiet SHA256SUMS
    for manifest in */SHA256SUMS
    do
        (cd "${manifest%/*}" && sha256sum --check --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_tctim_hover.py
(cd "$js" && npm run build:harness)
bash "$motion/probes/replay.sh.txt"
```

Use `--prepare-only` for an input check without a browser. The full
command checks the original imports, runs the native EGL sphere and
line control, then starts three atom-first and two background-first
processes. Compare their `bundle` directories with `product` and
`blankproduct`. Check identities and measured orders independently of
elapsed time.

## December 16 TcTIM pointer movement

The [pointer study](performance/tctim_pointer_20261216.md) compares
`a01893c7` and `a77b1228`. The shared directory is
`qualification/pre-1.0/2026-12-16-tctim-pointer-egl`. Verify its
`SHA256SUMS` against [the component manifest](development_data.sha256)
and each child manifest before using any evidence.

The two `measurements.json` files contain the raw events. In
`motion.moves`, each row records elapsed milliseconds, x, y and
the trusted-input flag. In `motion.events`, the second value is
the one-based index of the last input. The next two values are
the event coordinates, followed by source indices. A clear on
exit has no coordinates. The two scripts differ only in how long
the WebGL observers stay installed. `make.py` also selects four
follow-up visits for `control` and 102 for `product`. The native
results compare the unmodified package and the revised harness.
The `181l` directory records the six independent image checks.

Use the [hover setup](#repeat-the-pointer-measurement) through the
environment exports. Use this inventory and tests with the runtime
and harness sources from `a77b1228`. Keep `W` empty and the original
`record` and `q` exports. From the repository root in
`MolI_dev@3.14`, run the following.

```bash
export motion="$q/2026-12-16-tctim-linking-egl"
export pointer="$q/2026-12-16-tctim-pointer-egl"
(
    set -e
    cd "$data"
    sha256sum --check --quiet "$ROOT/devguide/development_data.sha256"
    cd "$pointer"
    sha256sum --check --quiet SHA256SUMS
    for manifest in */SHA256SUMS
    do
        (cd "${manifest%/*}" && sha256sum --check --quiet SHA256SUMS)
    done
)
(cd "$js" && npm run build:harness)
bash "$pointer/probes/replay.sh.txt"
MOLSYSVIEWER_RENDERING_DATA="$data" python -B -m pytest --receptor=llm tests/test_tctim_hover.py
```

The script checks inputs, compiles the official Mol* control, compares
the consumed modules, runs the same browser probe with MolSysViewer,
and launches two independent EGL processes. Use `--prepare-only`
for the input checks. Compare `$W/product/bundle/analysis.json` with
the retained results and remove the disposable tree after review.

The separate `reverse.sh.txt` reconstructs the control harness with
the earlier scripts in a disposable directory. Only use it with an
exclusive test harness in a development checkout. It compares both
bundle hashes and rebuilds the product harness on exit. Supply the
saved `original.sha256.txt` and `product.sha256.txt` in `W` without
the `.txt` suffix and export
`tc="$q/2026-12-15-181l-publication/tctim-orbit"` before running it.
`wall.sh.txt` uses the same product hash and the isolated receiver.
The six 181L launches run on CPUs 10–13 with four CPUs of quota,
5 GiB memory high and 6 GiB maximum. Keep differences for review and
remove owned caches and the isolated package after verification.

## December 16 TcTIM first marking

The [first marking report](performance/tctim_marking_20261216.md)
uses `qualification/pre-1.0/2026-12-16-tctim-marking-egl` on Ixtlilton.
The root manifest covers the input session, provenance, native package
manifest, two backend comparisons and the child manifests. Each series
holds measurements, analysis, PNG digests, driver cache sizes, CPU and
memory samples and service completion. Compare the images with the
original `tctim-orbit/interface.png`. The input, device and provenance
rules of the [pointer study](#repeat-the-pointer-measurement) still apply.
Use the current inventory, the locked dependencies and the harness and
product sources at `c72fbdfa`. Start with its two blocks of environment
exports through creation of an empty `W`. Omit the earlier launch commands.
Check the GPU mapping and available memory before proceeding.

```bash
export motion="$q/2026-12-16-tctim-linking-egl"
export pointer="$q/2026-12-16-tctim-pointer-egl"
export marking="$q/2026-12-16-tctim-marking-egl"
(
    set -e
    cd "$data"
    sha256sum --check --quiet "$ROOT/devguide/development_data.sha256"
    cd "$marking"
    sha256sum --check --quiet SHA256SUMS
    for manifest in */SHA256SUMS
    do
        (cd "${manifest%/*}" && sha256sum --check --quiet SHA256SUMS)
    done
)
(cd "$js" && npm run build:harness)
bash "$marking/probes/replay.sh.txt"
MOLSYSVIEWER_RENDERING_DATA="$data" python -B -m pytest --receptor=llm tests/test_tctim_hover.py
```

The replay checks the isolated receiver, regenerates the scene, compares
inner imports, compiles the pristine Mol* probe and verifies its entire
native input set. It compares 18 images per backend and provider, then
runs three product processes with a new cache per series. Use
`--prepare-only` to stop after building the scripts and checking inputs.
Compare `$W/product/bundle/analysis.json` with the original. For the
six independent 181L checks, run `bash "$marking/probes/wall.sh.txt"`
in the same prepared workspace once the other GPU work exits.

The 14 series have their order, driver, mode, count and required
input hashes in `inputs.json`. In a separate prepared workspace, use
`bash "$W/run" NAME MODE COUNT` followed by
`"$PYTHON" -B "$W/analyze.py" NAME` after selecting the corresponding
harness and copying its verified manifest to `$W/current.sha256`.

- `initial` uses the earlier linking study's unmodified driver and
  generator. The other series use `create.py.txt`. For `stages`, `device`
  and `untouched`, substitute `trace.js` for `links.js` in the disposable
  generator and rerun it. The later driver adds shader observations
  for `source`, `together` and `delayed`.
- `static`, `staticgpu` and `freshstatic` used the intermediate harness
  with the new adapter and the previous native fixture. Recreate it
  by using the `5406bd44` harness and scenario sources with the
  `c72fbdfa` build scripts. Verify `pilot.sha256.txt` before use.
- `reference`, `product`, `replica` and `second` select `quiet` mode
  and three launches each. Both controls use `5406bd44`. For the reverse
  comparison we extracted `molsysviewer/js`, `molsysviewer/runtime_actions.json`
  and `molsysviewer/remote_protocol.json` from that revision to a disposable
  directory. Copy the locked dependency tree there, build its harness
  and check `original.sha256.txt` from that JS directory. An external
  symlink changes the esbuild paths and failed the digest check.
  Select the isolated JS directory with `js` only for that control.
  Verify `product.sha256.txt` before returning to the product.

The `181l` subdirectory preserves the timings and check summaries.
Keep the original controls unchanged. Remove the task-owned cache,
copy of the dependency tree and receiver after review.

## December 16 HP35 vertex variants

The [HP35 comparison](performance/hp35_variants_20261216.md) uses
`qualification/pre-1.0/2026-12-16-hp35-variants-egl` on Ixtlilton.
The 22 serial launches used source `e3586043` including the `c72fbdfa`
runtime, the `5406bd44` control and a disposable build for the experiment.
The full revisions, source inventories, execution order and the harness
selected for each process are in `inputs.json`. The `prior` and `current`
harness hashes match the [TcTIM manifests](#december-16-tctim-first-marking).
Two additional traces use the `pilot` hash. Its edit lives only in
`probes/pilot.sh.txt`. Use the recorded harness field for attribution.

Each launch preserves the browser report, device and cache observations,
service completion, image hashes and derived timings. The original PNGs
remain in [the preparation inventory](#december-16-hp35-preparation-and-recovery).
For the screen and moving cases compare the later Met1 hover with
`integrated-restore-ribbon-1/again.png`. For the other PNGs use the
folder indicated by `analysis.json`. The original ten-plane inputs
remain under `2026-12-15-hp35-state-egl/polymer/fixtures/large`.

From the checkout in `MolI_dev@3.14` verify the inventory before using
the shared probes. For a live replay use the locked package and JS
sources at `e3586043` and the current development inventory. The
generated drivers embed the local Playwright import. If its location
differs, review the differing driver hash separately.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" js="$ROOT/molsysviewer/js"
export hp="$q/2026-12-16-hp35-variants-egl"
export MOLSYSVIEWER_RENDERING_DATA="$data"
(
    set -e
    cd "$data"
    sha256sum --check --quiet "$ROOT/devguide/development_data.sha256"
    cd "$hp"
    sha256sum --check --quiet SHA256SUMS
    for f in */SHA256SUMS
    do
        (cd "${f%/*}" && sha256sum --check --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_hp35_animation_variants.py
```

Check [device identity and capacity](performance/water_lines_20261216.md#device-identity-and-limits).
The live procedure expects GPU 1 on PCI 03:00.0 and no other benchmark
on the same allocation. Select an empty task directory and keep one
bounded service per browser.

```bash
export PYTHON="$(command -v python)" PW_CHROMIUM_BIN=/usr/bin/google-chrome
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export W="$(mktemp -d "$ROOT/.hp-static-XXXXXXXX")"
(cd "$js" && npm run build:harness)
bash "$hp/probes/replay.sh.txt"
```

The default run rebuilds and verifies the drivers, then repeats the
moving-pointer case with the current harness and a fresh cache.
`--prepare-only` stops before Chrome. `--all` runs all 22 launches,
including two disposable copies built from Git archives. Use a new
`W` for each invocation. Check the raw observations and derived
`analysis.json` against the saved case. Remove owned copies, caches
and receiver outputs after inspection.

## December 16 shared programs

The [shared program comparison](performance/shared_programs_20261216.md)
uses `qualification/pre-1.0/2026-12-16-shared-programs-egl`. Product
sources and harness are from `24ea428b`. The [previous HP35 series](#december-16-hp35-vertex-variants)
provides the earlier product. The original npm module inventory and
animation controls are in [the marking study](#december-16-tctim-first-marking).
The [original image directory](#december-16-hp35-preparation-and-recovery)
owns the PNGs. Identical images are represented by their hashes.

* The root records provider and product outcomes per driver, four PNG
  hashes per case, inputs and parent manifests. `probes/` contains
  scripts stored as text, including the independent receiver check.
* Nine accepted HP35 launches keep raw measurements, GPU samples,
  cache sizes, service receipts and analyses. The four restoration
  cases distinguish panel layout and settled targets. The size case
  deliberately stages a pending resize. `transient-restore-ribbon`
  preserves the earlier failed memory comparison and eight image
  hashes. Exclude it from passing counts.
* `tctim/` contains the three same-interface controls, receiver
  comparison, timings and device checks. Generated MSV archives include
  a local reference. Read the embedded payload for comparison.
  `181l/` holds the ordinary and publication measurements from three
  fresh opens each.

From the checkout in `MolI_dev@3.14` with the current inventory, verify
every referenced directory before using its probes.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" js="$ROOT/molsysviewer/js"
export shared="$q/2026-12-16-shared-programs-egl"
export MOLSYSVIEWER_RENDERING_DATA="$data"
(
    set -e
    cd "$data"
    sha256sum --check --quiet "$ROOT/devguide/development_data.sha256"
    cd "$shared"
    sha256sum --check --quiet SHA256SUMS
    for f in */SHA256SUMS
    do
        (cd "${f%/*}" && sha256sum --check --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_hp35_animation_variants.py tests/test_tctim_hover.py
```

Use the locked npm package, Chrome 159 and [the original allocation](performance/water_lines_20261216.md#device-identity-and-limits).
The live script reconstructs the HP35 observers from verified inputs.
Driver hashes include the Playwright import path. Start in an empty
task directory for each mode. The native mode compares both providers
on SwiftShader and GPU 1. Preparation alone builds and checks the
drivers. The complete mode adds the nine accepted HP35 launches,
the [TcTIM receiver](#december-16-tctim-first-marking) and 181L.
It needs the recorded MolSysMT revision and native module. Run
services serially.

```bash
export PYTHON="$(command -v python)" PW_CHROMIUM_BIN=/usr/bin/google-chrome
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export W="$(mktemp -d "$ROOT/.shared-programs-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
(cd "$js" && npm run build:harness)
bash "$shared/probes/replay.sh.txt" --native
```

Select `--prepare-only` or `--all` for the other modes. After native
recovery, the following commands independently replay just the moving
pointer in the same workspace.

```bash
export pair="$q/2026-12-15-hp35-state-egl" scale="$q/2026-12-11-scale"
export fixtures="$scale/fixtures" prior="$q/2026-12-15-revisits-egl"
export old="$q/2026-12-15-hp35-water-egl" warm="$q/2026-12-16-hp35-warm-egl"
export MOLSYSVIEWER_SCALE_FIXTURES="$pair/polymer/fixtures"
bash "$W/new-run" current-moving-ribbon:moveb:movement
"$PYTHON" -B "$W/analyze.py" current-moving-ribbon
```

Compare the images in `analysis.json` and the hit witnesses in
`run-1.json` with their retained counterparts. Keep changed results
separate. Remove the owned workspace and caches after inspection.

## December 16 HP35 asynchronous effects

The [activation and interruption study](performance/hp35_async_20261216.md)
uses `qualification/pre-1.0/2026-12-16-hp35-async-egl`. It contains
`inputs.json`, 29 launches and `probes/` stored as text. Product code
is from `92518c1e`. The [shared program study](#december-16-shared-programs)
provides its pinned harness, drivers and earlier verification chain.
Keep both isolated builds outside the runtime and the npm installation.

* Each directory holds a browser record, GPU observations, cache sizes,
  service receipt and comparison with [the original Studio images](#december-16-hp35-preparation-and-recovery).
  PNG hashes stand in for duplicate files. Read `browser.dock.motion` for
  the inputs, program activity and frame witnesses.
* `probes/series.txt.txt` maps each directory to a launcher, raw run
  name, cache key and driver. The `prior-` prefix in a raw name selects
  a disposable harness. Only the `policy` field in `inputs.json` and the
  corresponding launcher distinguish the two experiments.
* The timed runs exclude PNG capture during asynchronous activation.
  Use `matched-pixels` for clock-matched images, `flow` for input bursts,
  `paused-moving` for molecular picking, and `passes` for the cost of
  activating each delayed variant. Never pool timings across these modes.

Use `MolI_dev@3.14` and the [shared program environment](#december-16-shared-programs)
with the same locked installation, checkout path and device allocation.
From the checkout, verify the data before running any probes.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" js="$ROOT/molsysviewer/js"
export asyncset="$q/2026-12-16-hp35-async-egl"
export MOLSYSVIEWER_RENDERING_DATA="$data"
(
    set -e
    cd "$data"
    sha256sum --check --quiet "$ROOT/devguide/development_data.sha256"
    cd "$asyncset"
    sha256sum --check --quiet SHA256SUMS
    for f in */SHA256SUMS
    do
        (cd "${f%/*}" && sha256sum --check --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_hp35_animation_variants.py
```

Use a fresh task directory for each live replay. The builder checks all
three harnesses and pins the drivers before launching a browser.

```bash
export PYTHON="$(command -v python)" PW_CHROMIUM_BIN=/usr/bin/google-chrome
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export W="$(mktemp -d "$ROOT/.hp-async-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
(cd "$js" && npm run build:harness)
bash "$asyncset/probes/replay.sh.txt" selective-passes
```

The default is `selective-matched-pixels`. A named series runs one case.
Use `--prepare-only` to check construction or `--all` for the serial
campaign. Compare `analysis.json` and `run-1.json` under the raw run
name in `$W` with the corresponding shared series. Compare asynchronous
image hashes to their own clock replay. Compare fixed times across
launches. Remove the owned workspace, dependency copies and driver caches
after inspection.

## December 16 opening 181L through the first pick

The [file-to-highlight benchmark](performance/181l_open_20261216.md)
starts at a verified local MSV. The input files remain in the
[ordinary](#december-15-rendering-baseline) and
[publication](#181l-studio-rehearsal-on-december-16) series. The new
`qualification/pre-1.0/2026-12-16-181l-open-egl` directory holds
measurements and reproduction scripts only.

* `points.json` records the two independent wall pixels. Directories
  ending in `-target` include the searches. The `ordinary-1` trio is the
  pilot with an extra scene transfer. Keep it out of the timed set.
* Each `a`, `b` or `c` trio has a separate Python service. Its first
  directory holds the service receipt. All three browsers start fresh.
  `-next` keeps Python, with a new driver cache. `-reuse` keeps Python
  and the `-next` cache. The root inventory lists every launch.
* `result.json` includes times in milliseconds, ordered indices,
  native clipping uniforms and device samples. `imports.json` records
  the shared inner reader files. The two profiled Python calls live
  in `profile.json` and use seconds. They are diagnostic.
* `probes/` holds the driver sources, builder, pinned manifests and
  commands as text. The [TcTIM receiver](#december-16-tctim-first-marking)
  supplies the isolated MolSysMT source and extension. The
  [shared program study](#december-16-shared-programs) supplies the
  harness inventory. The [HP35 study](#december-16-hp35-vertex-variants)
  supplies the GPU launcher.

Use `MolI_dev@3.14` with MolSysViewer `5731f33b` or identical input
files and a sibling MolSysMT clone containing `805061b8`. Verify the
site inventory and every nested manifest before using the probes.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" js="$ROOT/molsysviewer/js"
export open181="$q/2026-12-16-181l-open-egl" MOLSYSVIEWER_RENDERING_DATA="$data"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    cd "$open181"
    sha256sum -c --quiet SHA256SUMS
    for f in */SHA256SUMS
    do
        (cd "${f%/*}" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_rendering_181l.py -k msv_to_first_wall_highlight
```

Use a fresh task directory for each live run on the original GPU allocation.
The default repeats one publication opening from the saved target and
checks it against the retained publication control.

```bash
export PYTHON="$(command -v python)" PW_CHROMIUM_BIN=/usr/bin/google-chrome
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export W="$(mktemp -d "$ROOT/.msv-pick-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
(cd "$js" && npm run build:harness)
bash "$open181/probes/replay.sh.txt" --one
```

Other modes are `--calibrate` for the two pixel searches, `--pilot` for
the excluded trio, `--all` for the 18 measured openings, `--profile`
for the independent Python calls and `--prepare-only` for construction.
Remove the task directory with its MolSysMT copy and caches after review.

## December 16 181L startup costs

The [startup study](performance/181l_startup_20261216.md) uses
`qualification/pre-1.0/2026-12-16-181l-startup/`. It depends on the
[first wall study](#december-16-opening-181l-through-the-first-pick)
and its original inputs.

* `inputs.json` lists process order, source revisions, device, limits and
  reference hashes. `registry.json`, `plugins.json` and
  `pilot-plugins.json` capture declarations and loaded provider files.
* Each Python service has `result.json` with elapsed times in milliseconds.
  The three graphics services have `cost.json` with generation 2 collection
  events and `open-1.json` through `open-3.json` with the wall checks.
* `probes/` contains the drivers, source checks and construction scripts
  as text. The provider pilot applies only to an isolated archive.
  Use the same editable provider files and the sibling MolSysMT repository
  with both `805061b8` (reader) and `46de983b` (provider) available.

From MolSysViewer `26179289` or matching product files with this
inventory and test, use `MolI_dev@3.14` on Ixtlilton.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" js="$ROOT/molsysviewer/js"
export costs="$q/2026-12-16-181l-startup" MOLSYSVIEWER_RENDERING_DATA="$data"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    cd "$costs"
    sha256sum -c --quiet SHA256SUMS
    for f in */SHA256SUMS
    do
        (cd "${f%/*}" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_startup.py
```

For a live replay reserve the original resources. Start with an empty
directory. The default repeats the discovery-first ordinary case and
the publication control and pilot in separate processes.

```bash
export PYTHON="$(command -v python)" PW_CHROMIUM_BIN=/usr/bin/google-chrome
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export W="$(mktemp -d "$ROOT/.open-components-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
(cd "$js" && npm run build:harness)
bash "$costs/probes/replay36.sh.txt" --one
```

Use `--orders` for the 18 process comparisons, `--detail` for the three
timed discovery traces, `--pilot` for all provider pairs with their
ordinary control, `--graphics` for the nine browser launches and
`--all` for the complete sequence. `--prepare-only` builds the common
drivers. Remove the task directory and isolated copies after review.

## December 16 first applied draw of 181L

The [first draw study](performance/181l_draw_20261216.md) is in
`qualification/pre-1.0/2026-12-16-181l-draw-egl/`. Keep the
[first wall study](#december-16-opening-181l-through-the-first-pick),
[startup inventory](#december-16-181l-startup-costs) and their inputs.
The sibling MolSysMT checkout supplies two archived trees, `805061b8`
for the reader and `46de983b` for the provider. Keep the original native
extension, generated versions and other providers available.

* `inputs.json` gives the order of 14 pairs. In each pair, `-next`
  starts a fresh Python process with an empty driver cache. `-reuse`
  launches a new browser from the same process using that cache.
* Each case has `result.json`. The first directory in a pair carries
  its service log. Traced cases add `metrics.json`. Trace times use the
  page clock in milliseconds. Subtract `trace.zero` for the origin of
  `page`. The eight `draw.png` files are interactive framebuffers.
* `probes/` holds the builders, hooks, checks and their hashes as text.
  The batch pilot runs only in the experiment. It leaves both installed
  packages and the MolSysViewer runtime alone.

Use `MolI_dev@3.14` and the product inputs of MolSysViewer `1c230e39`
with the updated inventory and offline tests.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" js="$ROOT/molsysviewer/js"
export draw181="$q/2026-12-16-181l-draw-egl" MOLSYSVIEWER_RENDERING_DATA="$data"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    cd "$draw181"
    sha256sum -c --quiet SHA256SUMS
    for f in */SHA256SUMS
    do
        (cd "${f%/*}" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_first_draw.py
```

On the original GPU allocation start with a fresh directory. The
default replays the publication control twice, checks the pixels,
and repeats the first wall mark and click.

```bash
export PYTHON="$(command -v python)" PW_CHROMIUM_BIN=/usr/bin/google-chrome
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export W="$(mktemp -d "$ROOT/.draw-181l-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
(cd "$js" && npm run build:harness)
bash "$draw181/probes/replay.sh.txt" --one
```

Use `--images` for all eight readbacks, `--all` for the full series or
`--prepare-only` to verify the builders. Remove the task directory and
its isolated dependencies and caches after inspection.

## December 17 cylinder depth in 181L

The [depth comparison](performance/181l_depth_20261217.md) lives under
`qualification/pre-1.0/2026-12-17-181l-depth-egl/`. Use the same
providers, reader, toolchain and device as the [first applied
draw](#december-16-first-applied-draw-of-181l). The harness matches
MolSysViewer `f7b6a3a1` with installed Mol* 5.13.1. Use this inventory
and its offline tests.

* `inputs.json` records the order of 12 pairs. A new Python process
  and empty driver cache start each `-next` case. A fresh browser then
  reuses both in `-reuse`. Cases ending in `px` before the cache suffix
  include the first applied image. The other pairs isolate interaction.
* `base-inputs.json` and `depth-inputs.json` identify the native inputs,
  existing transformations and consumed bytes. `probes/` holds the
  isolated browser and native comparisons as text. No provider file
  gets replaced in the checkout or npm installation.
* `cpu-*` and `gpu-*` contain native cylinder controls on SwiftShader and
  physical EGL. The `first-` prefix identifies the earlier immediate
  captures. The later controls wait for SMAA textures and time the
  synchronous draws. Compare within each backend.

From the MolSysViewer checkout in `MolI_dev@3.14` run the checks below.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" js="$ROOT/molsysviewer/js"
export depth181="$q/2026-12-17-181l-depth-egl" MOLSYSVIEWER_RENDERING_DATA="$data"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    cd "$depth181"
    sha256sum -c --quiet SHA256SUMS
    for f in */SHA256SUMS
    do
        (cd "${f%/*}" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_depth.py
```

Reserve the original GPU and CPU allocation for live replay. Use
a fresh directory. The default rebuilds both providers, repeats the
settled SwiftShader pair and opens the publication pilot twice.

```bash
export PYTHON="$(command -v python)" PW_CHROMIUM_BIN=/usr/bin/google-chrome
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export W="$(mktemp -d "$ROOT/.depth-181l-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
(cd "$js" && npm run build:harness)
bash "$depth181/probes/replay-depth.sh.txt" --one
```

Use `--native` for both native series, `--images` for the eight full
181L captures, `--prepare-only` to check the builds or `--all` to
repeat all cases. Remove the scratch directory after checking results.

## December 17 orbits of both 181L cameras

The [orbit comparison](performance/181l_orbit_20261217.md) uses the
same recovered MSVs, local imports, harness and device as the
[first applied draw](#december-16-first-applied-draw-of-181l).
The [TcTIM cadence probes](#december-16-tctim-cadence) supply the
two timer hooks. The replay verifies the original and current driver
hashes separately and compares their orbit loops before use.

* `inputs.json` records the host, source, manifests and order of the
  12 pairs. Each `-next` directory holds the service log for the pair.
  Its `-reuse` partner uses a fresh browser in the same Python process
  with the same driver cache. Each case includes the raw intervals,
  poses and post-motion interaction in `result.json` and a derived
  `metrics.json`. Only `timed` cases include GPU queries.
* `draw_sha256` points to the byte-identical `draw.png` in the
  corresponding `{view}-priorpx-{next,reuse}` first draw directory.
  Compare the newly captured bytes on every live replay. The
  `probes/` directory retains the builders, exact build hashes, verifier
  and bounded launch commands as text.

From the checkout in `MolI_dev@3.14`, verify the site inventory and
the measurements before running the offline checks.

```bash
export ROOT="$PWD" js="$PWD/molsysviewer/js"
export data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export orbit181="$q/2026-12-17-181l-orbit-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    for folder in "$orbit181" "$q/2026-12-16-181l-draw-egl" \
        "$q/2026-12-16-181l-open-egl" "$q/2026-12-16-tctim-cadence-egl"
    do
        cd "$folder"
        sha256sum -c --quiet SHA256SUMS
        for f in */SHA256SUMS
        do
            (cd "${f%/*}" && sha256sum -c --quiet SHA256SUMS)
        done
    done
)
python -B -m pytest --receptor=llm tests/test_181l_orbit.py tests/test_181l_first_draw.py
```

Reserve GPU 1 and CPUs 0–7 on Ixtlilton for live replay. With the
[original toolchain](#december-16-first-applied-draw-of-181l) and
the same harness inputs, repeat the traced publication pair.

```bash
export PYTHON="$(command -v python)" PW_CHROMIUM_BIN=/usr/bin/google-chrome
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export W="$(mktemp -d "$ROOT/.orbit-181l-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
(cd "$js" && npm run build:harness)
bash "$orbit181/probes/replay-orbit.sh.txt" --one
```

Use `--prepare-only` to verify both builds or `--all` to repeat the
24 launches. Use a new empty directory each time. Review the PNGs
and traces, then remove the disposable workspace and driver caches.

## December 17 cylinder clipping and first interaction

The [cylinder study](performance/181l_clip_20261217.md) is under
`qualification/pre-1.0/2026-12-17-181l-clip-egl/`. It uses the
[orbit inputs](#december-17-orbits-of-both-181l-cameras) and a separate
in-memory build of three Mol* modules. Use the checkout at `21529400`
for the measured code and the same installed dependencies as the
[depth controls](#december-17-cylinder-depth-in-181l).

* `inputs.json` records the order and original manifests.
  `native-inputs.json` lists the installed Mol* sources for the small
  scene. The `native-control.js.json` and `native-single.js.json`
  inventories give the hashes of the three original and consumed
  modules. The real harness build checks the same three pairs.
* `gpu-{a,b,c}-{plain,plane}` starts with zero or one clip object.
  `gpu-single-{a,b,c}-plane` uses the isolated variant with the same
  plane. `-next` starts empty and `-reuse` retains the driver cache.
  The additional `{cpu,gpu}-{control,single}-next` runs change the
  clip type and restore the context twice. Each stage refers to
  `images/<sha256>.png`. Shared frames are stored once.
* Real MSV pairs use `ordinary` or `publication` followed by
  `plain-d` for the current renderer or `narrow-{a,b,c}` for the
  pilot. As in the orbit evidence, `draw_sha256` refers to the
  matching first draw. `probes/` holds the isolated build and replay
  scripts as text. Keep them outside the production build.

From the checkout in `MolI_dev@3.14`, check the files before use.

```bash
export ROOT="$PWD" js="$PWD/molsysviewer/js"
export data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export clip181="$q/2026-12-17-181l-clip-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    for folder in "$clip181" "$q/2026-12-17-181l-orbit-egl"
    do
        cd "$folder"
        sha256sum -c --quiet SHA256SUMS
        for f in */SHA256SUMS
        do
            (cd "${f%/*}" && sha256sum -c --quiet SHA256SUMS)
        done
    done
)
python -B -m pytest --receptor=llm tests/test_181l_clip.py
```

For live replay reserve GPU 1 and CPUs 0–7 on Ixtlilton. Use a
new directory with the original environment. The default repeats
the native pilot and publication pairs.

```bash
export PYTHON="$(command -v python)" PW_CHROMIUM_BIN=/usr/bin/google-chrome
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export W="$(mktemp -d "$ROOT/.clip-181l-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
(cd "$js" && npm run build:harness)
bash "$clip181/probes/replay.sh.txt" --one
```

Use `--prepare-only` to compare builds, `--matrix` for type changes
and context restoration, or `--all` for the full study. Review the
results before removing the disposable workspace.

## December 17 section motion and editing discs

The [motion study](performance/181l_section_motion_20261217.md)
uses `qualification/pre-1.0/2026-12-17-181l-section-motion-egl/`.
Use the current source with the matching `probes/product.sha256.txt`
and `probes/mesh-inputs.sha256.txt` to recover the updated build.
The [control](https://git.uibcdf.org/MolI/molsysviewer/commit/d6e27a6d35111aee1592295ac0507910b4b2f2c6)
uses `probes/original.sha256.txt`. Keep the same installed Mol*
5.13.1 and the frozen providers from the [camera study](#december-17-cylinder-camera-limits).
This replay builds the real test harness of the selected checkout.
It verifies the changed product inputs separately from the original
181L receiver and retains the original orbit driver hashes.

* `inputs.json` records pair order, reference digests and harness
  identities. `a` is the control, `b` is the change and `c` is the
  independent publication rebuild. Each `next` and `reuse` folder
  contains raw measurements and recomputable summaries. The first
  holds the service log for both browser launches.
* `base` has no timer interception. `trace` adds handler events,
  timer queries, fence status and draws. `sample` also records the
  temporal sampling sequence, live disc centres and object IDs.
  The nine image hashes per launch refer to the same bytes as the
  [moving sections](#december-17-moving-structural-sections-in-181l)
  study. No duplicate PNGs, driver caches or bundles are needed.

For offline validation from the current checkout in `MolI_dev@3.14` run

```bash
export ROOT="$PWD" js="$PWD/molsysviewer/js"
export data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export proxy181="$q/2026-12-17-181l-proxy-egl"
export sectionmotion="$q/2026-12-17-181l-section-motion-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    cd "$sectionmotion"
    sha256sum -c --quiet SHA256SUMS
    for f in */SHA256SUMS
    do
        (cd "${f%/*}" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_sections.py
```

For live replay reserve GPU 1 and CPUs 0–7 on Ixtlilton. Keep the
verified data variables and set the source paths again from the
selected checkout. Use a fresh disposable workspace for each run.

```bash
export ROOT="$PWD" js="$PWD/molsysviewer/js"
export PYTHON="$(command -v python)" PW_CHROMIUM_BIN=/usr/bin/google-chrome
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export W="$(mktemp -d "$ROOT/.motion-181l-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
bash "$sectionmotion/probes/replay-motion.sh.txt" --one
```

The default recreates the independent publication pair. Use
`--both` for both cameras with and without sample tracing or
`--prepare-only` to verify the updated builds. Use `--control`
in the separate `d6e27a6d` checkout. The probe stops if the
selected harness differs. Remove the workspace after review.

## December 17 cylinder camera limits

The [camera comparison](performance/181l_interior_20261217.md#tight-camera-limits)
adds `qualification/pre-1.0/2026-12-17-181l-proxy-egl/`.
It uses the preceding `interior-egl/sync` controls. The separate
archive keeps the 13-state recovery, six explicit near and far
checks per backend and build, the mixed clips, the two real 181L
views and an independent publication pair. New PNGs and lossless
depth arrays use the same naming in `buffers/`. Look up duplicates
in the interior `caps/` and section `images/` directories.
`probes/proxy-bundle.sha256.txt` identifies all eight builds.
The new adapter was checked with the original 4adcff45 harness
and scenarios to isolate renderer changes from new tests.

Use the same checkout, installed dependency, hardware allocation
and environment as for the [interior replay](#december-17-cylinder-interiors).
Verify the current development manifest first. From the historical
checkout with a newly built harness run

```bash
export proxy181="$q/2026-12-17-181l-proxy-egl"
export W="$(mktemp -d "$ROOT/.proxy-181l-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
bash "$proxy181/probes/replay-proxy.sh.txt" --one
```

The script first reconstructs the combined interior control.
Use `--prepare-only` to stop after verifying the programs, or
`--all` to include SwiftShader and both MSVs. The default exercises
EGL and publication. Use a separate fresh workspace for another
recovery. The offline checks in `tests/test_181l_sections.py`
use the current checkout and `MOLSYSVIEWER_RENDERING_DATA`.

The cylinder-only replay encountered an intermittent GL error at
removal. Its failed opening, the earlier completed opening, both
stress pairs and the integrated solution are under `sync/`. Use a
**fresh** disposable `W` in the same historical checkout for the
combined replay. The script restores all candidate scripts in the
temporary directory, checks the SHA-256 of the control and four
combined programs, then forces the intermediate draw.

```bash
export W="$(mktemp -d "$ROOT/.interior-sync-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
bash "$interior181/sync/probes/replay-sync.sh.txt" --one
```

Use `--prepare-only` to check the builds, or `--all` to exercise
both WebGL routes, both MSVs and 38 publication removals. Check
every nested `SHA256SUMS` under `sync/`. The `between-plain` cases
must detect the six empty uploads in the historical build.
`publication-trace-a` uses the cylinder backport alone and
`publication-trace-b` includes synchronization. Compare the
`service.log` files. The number of failures in the original
asynchronous study can vary. `publication-sync-b` records the
independent rebuild, including a second browser with a reused cache.

## December 17 cylinder interiors

The [interior comparison](performance/181l_interior_20261217.md)
uses `qualification/pre-1.0/2026-12-17-181l-interior-egl/` on
Ixtlilton. Use **MolSysViewer 4adcff45** to reproduce the original
side-by-side builds. Its native control predates the cylinder adapter.
Use the current checkout to check the receipts.

* `inputs.json` records the order of the successful runs, the failed
  publication control and six partial frames, the SHA-256 references,
  the Mol* revisions and the host. `failed.log` retains the error.
  The control and shared variants have separate module inventories
  for the native cylinders, depth cases and 181L browser harness.
  `probes/tested.sha256.txt` identifies the three experimental bundles
  checked against the integrated plugin. No bundles are stored.
* `{cpu,gpu}-body-*-{control,shared}-next` uses the 37 frames of the
  confirmed [section study](#december-17-moving-structural-sections-in-181l).
  Each MSV pair references the same nine frame images as that study.
  `publication-inspect-e` adds a GL error check before readback.
  `publication-control-f` repeats the uninstrumented control.
* `{cpu,gpu}-frustum-{control,shared}-next` refers to new images and
  depth buffers in `caps/`. PNG names use the encoded image SHA-256.
  Each `.rgba.gz` name uses the SHA-256 of the **uncompressed** 480 × 360
  RGBA8 buffer. Rows start at the bottom. The transparent step has
  a color image only. See `probes/caps.ts.txt` for the camera settings.

From the current checkout in `MolI_dev@3.14` verify the archive.

```bash
export ROOT="$PWD" js="$PWD/molsysviewer/js"
export data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export interior181="$q/2026-12-17-181l-interior-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    for dir in "$interior181" "$q"/2026-12-17-181l-{sections,intervals,clip,orbit}-egl
    do
        cd "$dir"
        sha256sum -c --quiet SHA256SUMS
        for f in */SHA256SUMS
        do
            (cd "${f%/*}" && sha256sum -c --quiet SHA256SUMS)
        done
    done
)
python -B -m pytest --receptor=llm tests/test_181l_sections.py
```

For live replay use a separate clean checkout of `4adcff45` with the
same installed dependencies as the [interval experiment](#december-17-ray-intervals-for-general-clipping).
Reserve GPU 1 and CPUs 0–9. Keep the verified `data`, `q` and
`interior181` variables above. From that checkout run

```bash
export ROOT="$PWD" js="$PWD/molsysviewer/js"
export PYTHON="$(command -v python)" PW_CHROMIUM_BIN=/usr/bin/google-chrome
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export W="$(mktemp -d "$ROOT/.interior-181l-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
(cd "$js" && npm run build:harness)
bash "$interior181/probes/replay-body.sh.txt" --one
```

The default replays the native EGL pilot, the publication pair and
the 13-state depth comparison for the pilot. Use `--prepare-only`
for builds, `--native` for the cold series, `--caps` for both depth
controls and pilots, or `--all` for the successful series. Retain
failures separately and remove the disposable workspace after review.

## December 17 moving structural sections in 181L

The [moving section study](performance/181l_sections_20261217.md)
uses `qualification/pre-1.0/2026-12-17-181l-sections-egl/` on
Ixtlilton. Start from the [cylinder study](#december-17-cylinder-clipping-and-first-interaction)
and the same dependencies. The measured checkout is `b1b181c6`.
Use the current review helpers and tests with those frozen inputs.

* `inputs.json` records the original manifests, case names and build
  hashes. The eight `*.js.json` inventories compare source bytes in the
  native cylinder and real browser builds. Only the `verified-` versions
  include the normalization fix. `early.log` records the rejected MSV run.
* `{gpu,cpu}-{control,section}-next` records the early native checks.
  The `gpu-section-next` removal PNG failed. The four
  `{gpu,cpu}-confirmed-{control,section}-next` cases add normalization,
  draw and corner checks. Each stage identifies its image by SHA-256.
  A new replay rejects any difference from the corresponding control.
* Each real pair has an empty driver cache (`-next`) and a fresh browser
  with the retained cache (`-reuse`). `result.json` stores nine frame
  hashes under `images`. Identical frames share one `images/<sha256>.png`.
  For the original cut use `{ordinary,publication}-priorpx-next/draw.png`
  from the [first draw](performance/181l_draw_20261216.md) evidence.
  `metrics.json` contains the orbit and two sets of translation timings.
  The probe sources and rebuild instructions are plain text in `probes/`.

From the checkout in `MolI_dev@3.14`, check the files before use.

```bash
export ROOT="$PWD" js="$PWD/molsysviewer/js"
export data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export section181="$q/2026-12-17-181l-sections-egl"
export clip181="$q/2026-12-17-181l-clip-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    for folder in "$section181" "$clip181" "$q/2026-12-17-181l-orbit-egl"
    do
        cd "$folder"
        sha256sum -c --quiet SHA256SUMS
        for f in */SHA256SUMS
        do
            (cd "${f%/*}" && sha256sum -c --quiet SHA256SUMS)
        done
    done
)
python -B -m pytest --receptor=llm tests/test_181l_sections.py -k 'not interval and not once'
```

For live replay reserve GPU 1 and CPUs 0–7 on Ixtlilton. Use a
new directory with the original environment. The default repeats
the publication pair with the corrected pilot.

```bash
export PYTHON="$(command -v python)" PW_CHROMIUM_BIN=/usr/bin/google-chrome
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export W="$(mktemp -d "$ROOT/.sections-181l-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
(cd "$js" && npm run build:harness)
bash "$section181/probes/replay-moving.sh.txt" --one
```

Use `--prepare-only` for the builds, `--types` for the four confirmed
native runs, `--early` for the original native controls and `--all`
for all eight native and eight real launches. Review the results
before removing the disposable workspace.

## December 17 cost of moving the 181L cut

The [component and input measurements](performance/181l_clip_cost_20261217.md)
use `qualification/pre-1.0/2026-12-17-181l-clip-cost-egl/`. Keep the
same installed Mol* 5.13.1, isolated receiver and GPU as for
[section motion](#december-17-section-motion-and-editing-discs).
The driver verifies the selected build and the earlier orbit inputs.

* `inputs.json` records the 21 pairs in execution order. Each pair
  starts with an empty driver cache in `next` and reopens in `reuse`.
  The log covers both launches. The nine PNG hashes per launch refer
  to the same controls as in [moving sections](#december-17-moving-structural-sections-in-181l).
* `a` uses [6e275fcb](https://git.uibcdf.org/MolI/molsysviewer/commit/6e275fcba92398d27ed7d64843a30f7ce3f938b1).
  The unsuccessful outer task in `b` is preserved as `probes/task.patch.txt`
  relative to that control. `c` uses the reviewed section progress
  adapter. `d` independently rebuilds `c` in an empty workspace.
  The separate source and harness checksums are in `probes/`.
* `base` keeps the original probe. `cost` records method spans,
  temporal passes, GL queries, pointer notifications and Chromium
  main thread intervals. `upload` adds the structural WebGL arguments.
  `stack` identifies the first progress context and scheduler call.
  `pace` schedules 60 moves per drag without waiting for each reply.
  `repeat` reruns the ordinary control after the resource count
  discrepancy in `ordinary-upload-a-next`. It uses the unchanged
  upload driver from the directory of the frozen harness.
  Resolve stack paths relative to the recorded harness. The stored
  summaries can be recomputed from the raw events in `result.json`.

For offline verification, use the same `ROOT`, `js`, `data`, `q` and
`MOLSYSVIEWER_RENDERING_DATA` as for [section motion](#december-17-section-motion-and-editing-discs).

```bash
export cost181="$q/2026-12-17-181l-clip-cost-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    cd "$cost181"
    sha256sum -c --quiet SHA256SUMS
    for f in */SHA256SUMS
    do
        (cd "${f%/*}" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_sections.py
```

For live recovery on Ixtlilton use the [same environment and CPU limits](#december-17-section-motion-and-editing-discs)
and a fresh workspace. Keep the control commit available locally.

```bash
export W="$(mktemp -d "$ROOT/.clipcost-181l-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
bash "$cost181/probes/replay-cost.sh.txt" --one
```

The default repeats both independent publication pairs. Use
`--prepare-only` to rebuild all drivers, `--both` for both cameras
and the stack trace or `--pace` to compare both publication builds at
60 Hz. The latter builds a disposable control with the original
handler and adapter list, then checks its bundle hash against `a`.
Use `--repeat` for the same rebuild and the ordinary control pair.
Use `--control` on the control checkout. Use `--task` only on a
disposable control checkout after reviewing and applying the saved
task patch there. Review the results before removing the workspace.

## December 17 waits after section updates

For the [CPU and GPU study](performance/181l_waits_20261217.md), use
`qualification/pre-1.0/2026-12-17-181l-waits-egl/`. The manifest
covers 12 launch records and six service time series. Each
`*-next/sampling.json` spans both browsers in that service.
Read the named column list before interpreting the raw counters.
The PNG hashes resolve to the [moving section archive](#december-17-moving-structural-sections-in-181l)
and the original orbits. The [offline tests](../tests/test_181l_sections.py)
also recompute the metrics from the clocks and raw counters.

Use the environment and paths from the [section motion checks](#december-17-section-motion-and-editing-discs).
From the current checkout run the following verification.

```bash
export waits181="$q/2026-12-17-181l-waits-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    cd "$waits181"
    sha256sum -c --quiet SHA256SUMS
    for f in */SHA256SUMS
    do
        (cd "${f%/*}" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_sections.py
```

For live replay use a checkout of `29bdf547` with the same locked
JS dependencies. Set `ROOT` and `js` to that checkout. This applies
to the earlier [section cost probes](#december-17-cost-of-moving-the-181l-cut)
as well. The original launcher hashes `surface-replay.probe.ts`.
The new lighting entry changes that hash. A preparation attempt
with the new entry stopped on line 4 of `inputs.sha256`. A fresh
preparation with the original entry reproduced both drivers. Keep
the input checks intact. Reserve CPU 8 for the external sampler
in addition to CPUs 0–7 and GPU 1 on Ixtlilton.

```bash
export W="$(mktemp -d "$ROOT/.cadence-181l-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
bash "$waits181/probes/replay-waits.sh.txt" --prepare-only
```

Use `--measure` in a fresh workspace to repeat all six pairs.
Review the outputs and remove the disposable directories after use.

## December 17 progressive lighting

The [PNG trial](performance/181l_lighting_20261217.md) uses
`qualification/pre-1.0/2026-12-17-181l-lighting/`. Each entry in
`final-sw`, `final-egl` and `reverse-egl` references ordinary, lit
and restored PNGs by SHA-256 in `images/`. The JSON records retain
camera, settings, per-iteration ray budgets, elapsed times and the
original MSV digest. All three services verified the same 645 loaded
MolSysViewer and 1,218 MolSysMT module hashes in the Python fixture
process. See `imports.json` and the [frozen receiver](#december-17-waits-after-section-updates).
The module comparison uses the earlier Python source subsets at
`5731f33b` and `805061b8`, plus the version files and native extension
from the receiver. The browser used the `29bdf547` harness and the
new [lighting probe](../molsysviewer/js/tests/perf/surface-lighting.ts).
`probes/lighting.sha256.txt` pins the test and installed Mol* inputs.

The separate `jupyter.json` records the final phase 0 source control.
It contains hashed request, endpoint, revision and job identifiers.
The two 160 × 120 controls and the two Movie frames matched the
December 16 `2026-12-16-studio-png/live-png/recovery.json` RGBA hashes.
All six notebook input hashes matched that record. Keep the notebook,
server logs, authentication material and local paths out of shared data.
For live review use `MOLSYSVIEWER_JUPYTER_TEST=1` and
`tests/test_image_export_request.py::test_live_jupyter_png_cancellation_and_recovery`
with working local sockets in `MolI_dev@3.14`.

For offline recovery use the following commands from the checkout.

```bash
export ROOT="$PWD" js="$PWD/molsysviewer/js"
export data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export lit181="$q/2026-12-17-181l-lighting"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    cd "$lit181"
    sha256sum -c --quiet SHA256SUMS
    for f in */SHA256SUMS
    do
        (cd "${f%/*}" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_lighting.py
```

For a local SwiftShader experiment pass the data root followed by
`--lighting` and a new output directory to `npm run probe:surface-replay`
from `molsysviewer/js` with `PYTHON` pointing to the selected interpreter.
An additional device substring selects EGL and requires that renderer.
This quick route uses the local receiver.

For the historical experiment use Ixtlilton and a clean checkout of
`011cdcce`. Reserve the same CPU and GPU
as for the [section measurements](#december-17-section-motion-and-editing-discs).
The archived launcher adds the frozen receiver, verifies the loaded
module hashes and keeps the two GPU caches independent.

```bash
export PYTHON="$(command -v python)" PW_CHROMIUM_BIN=/usr/bin/google-chrome
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export W="$(mktemp -d "$ROOT/.lighting-181l-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
bash "$lit181/probes/prepare-light.sh.txt" --all
```

Use a fresh directory for each invocation. Select `--prepare-only`
to check inputs and rebuild, `--software` for SwiftShader or
`--hardware` for the two GPU orders. Compare new records by renderer.
The adaptive trial can vary with timing. Remove disposable profiles,
caches and receiver copies after review.

## December 17 Python illumination

The [production comparison](performance/181l_illumination_api_20261217.md)
at [96469495](https://git.uibcdf.org/MolI/molsysviewer/commit/96469495629fffe3d78e10b3e30619db1b52c6d4)
uses `qualification/pre-1.0/2026-12-17-181l-illumination-api/`.
The `sw` and `egl` records reference the PNGs in the
[earlier experiment](#december-17-progressive-lighting) by SHA-256.
Keep the two directories together. The Qt and Jupyter files include the
new PNG metadata. The latter set excludes notebooks, credentials, raw
identifiers, job archives and local paths.

`inputs.json` records the benchmark controls, device, picks and recovery.
Both fixture processes matched `imports.json` for 647 MolSysViewer and
1,218 MolSysMT modules. Use the same [frozen receiver](#december-17-waits-after-section-updates)
for MolSysMT at `805061b8` with its pinned version and native extension.
For the local MolSysViewer `_version.py`, the matching input is
`2026-12-16-tctim-hover-egl/support/molsysviewer-version.py.txt`.
Use a disposable checkout for that input. The independent Jupyter
test used the local environment. Its six verified source hashes are
in `jupyter/receipt.json`. No installed-artifact qualification is implied.

For offline comparison use the current checkout and `MolI_dev@3.14`.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export api="$q/2026-12-17-181l-illumination-api" PYTHON="$(command -v python)"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    for folder in "$api" "$q/2026-12-17-181l-lighting"
    do
        (cd "$folder" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_lighting.py
```

For a fresh browser comparison use the product revision above, its locked
npm dependencies and the same device allocation on Ixtlilton. Keep the
current data manifest available for independent verification. Start a
new workspace for each invocation.

```bash
export W="$(mktemp -d "$ROOT/.illumination-181l-XXXXXXXX")"
bash "$api/prepare-api.sh.txt" --prepare-only
```

Select `--software` or `--hardware` to run the corresponding service.
The launcher rebuilds the harness and probe, checks the receiver
and compares the controlled triplets. The historical adaptive pair can
vary with timing. The Qt control uses `QT_QPA_PLATFORM=offscreen` and
`python -B "$api/qtprobe.py.txt" "$data/qualification/0.25/visual/181L-wall.msv" qt`
with the checkout on `PYTHONPATH`. Remove the disposable workspaces
after reviewing the results.

## December 17 ray intervals for general clipping

The [general clipping follow-up](performance/181l_sections_20261217.md#reusing-ray-intervals)
uses `qualification/pre-1.0/2026-12-17-181l-intervals-egl/`. The
source, dependencies and checks are the same as in the
[moving section study](#december-17-moving-structural-sections-in-181l).
Only the in-memory contents of `common-clip.glsl.js` change. The four
`interval-*.js.json` inventories record each build.

* `inputs.json` lists the native series and real pairs. `control` keeps
  the original shader. `once` calculates each eligible interval once
  per call to `clipExit`. The three native GPU pairs use separate empty
  caches. The CPU pair uses SwiftShader. Compare stage PNG hashes with
  the confirmed control of the same backend in the sections study.
* `ordinary-once-a` and `publication-once-a` use both cache states.
  All image hashes resolve to the same controls and files as above.
  No duplicate image archive is needed.

In the same environment, use the root and environment variables
from the preceding section with a new empty workspace.

```bash
export interval181="$q/2026-12-17-181l-intervals-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    cd "$interval181"
    sha256sum -c --quiet SHA256SUMS
    for f in */SHA256SUMS
    do
        (cd "${f%/*}" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_sections.py
export W="$(mktemp -d "$ROOT/.intervals-181l-XXXXXXXX")"
export MPLCONFIGDIR="$W/mpl"
bash "$interval181/probes/replay-interval.sh.txt" --one
```

The default checks the native GPU pilot and the publication pair.
Use `--prepare-only` to verify both builds, `--native` for eight
native launches or `--all` for the entire series. Review the
results before removing the disposable workspace.

## December 18 Studio lighting

The [Studio comparison](performance/studio_illumination_20261218.md)
uses `qualification/pre-1.0/2026-12-18-studio-illumination/`. The two
directories contain independent browser downloads, the corresponding
camera and pixel records, a screenshot during cancellation, a run log
and the hashes of the modules loaded by each Python bridge.
`inputs.json` identifies the reviewed product, the working base reported
by the browser runner, the test bundles and the original 181L wall.

For offline checks in `MolI_dev@3.14` use the current checkout.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export studio="$q/2026-12-18-studio-illumination" record="$q/2026-12-16-tctim-hover-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    for dir in "$studio" "$record" "$record/support" "$record/probes" \
        "$q/2026-12-17-181l-lighting" "$q/2026-12-17-181l-illumination-api"
    do
        (cd "$dir" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_lighting.py
```

For a new browser run on Ixtlilton use a disposable checkout of
`69d4f56e` with locked npm inputs and a sibling MolSysMT repository
containing `805061b8`. Set `ROOT` to that checkout. Use the matching
`$record/support/molsysviewer-version.py.txt` as its untracked
`molsysviewer/_version.py`. Retain the verified data variables above.

```bash
export W="$(mktemp -d "$ROOT/.studio-light-XXXXXXXX")"
bash "$studio/replay.sh.txt"
```

The launcher checks the inputs before receiving, builds the browser
harness and tests, then verifies the inner processes against the frozen
inputs. Use `--prepare-only` with a separate empty workspace to check
the source inputs alone. Review the receipts and remove the disposable
workspaces and checkout after use.

## December 18 181L print comparison

Use `qualification/pre-1.0/2026-12-18-181l-print-egl/` for the
[print comparison](performance/181l_print_20261218.md). The original
session remains in [the publication set](#december-15-publication-view).
In each background directory, compare `ordinary-figure.png` with
`denoised-figure.png`. The `native` and `withoutLegend` files isolate the
render and callouts. These benchmark PNGs use sidecar records. Keep
`print.json`, the real pick log and `identity.json` with them.
`control.json` and `control.txt` describe the three smaller reference
replays. `overview.png` and `detail.png` show the browser comparisons.

The experiment used MolSysViewer `5a1d966a` with the same frozen Python
inputs as [Studio](#december-18-studio-lighting). The Python receiver
matched the recorded bytes for 649 MolSysViewer and 1,218 MolSysMT
modules. Verify from the current clone in `MolI_dev@3.14` first.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export print181="$q/2026-12-18-181l-print-egl"
export MOLSYSVIEWER_PUBLICATION="$q/2026-12-15-181l-publication/publication-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    for dir in "$print181" "$MOLSYSVIEWER_PUBLICATION"
    do
        (cd "$dir" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_print.py
```

For fresh measurements use a disposable checkout of `5a1d966a` with
the Studio receiver prerequisites above and the same GPU allocation.
Update `ROOT` to that checkout. Start a new workspace per invocation.

```bash
export W="$(mktemp -d "$ROOT/.print-181l-XXXXXXXX")"
bash "$print181/replay.sh.txt" --prepare-only
```

The preparation checks the restored publication session, imports, probe
and harness against frozen hashes. Use `--hardware` to run all three
backgrounds and compare the PNGs on Ixtlilton. Review and remove the
temporary workspaces and disposable checkout afterwards.

## December 18 TcTIM scalar colours

The [scalar comparison](performance/tctim_scalar_20261218.md) uses
`qualification/pre-1.0/2026-12-18-tctim-scalar-egl/`. Open
`comparison.png` for the standard and two denoised results. Keep
`distances.msv` with `observation.json` for the original contacts,
per-site minima, units, partners and colour mapping. The two browser
records are `primary.json` and `independent.json`. The matching text
logs record service use. The original `interface.msv` stays in the
December 16 TcTIM directory. Check both sets from the current checkout
in `MolI_dev@3.14`.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export scalar="$q/2026-12-18-tctim-scalar-egl" record="$q/2026-12-16-tctim-hover-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    for dir in "$scalar" "$record"
    do
        (cd "$dir" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_tctim_scalar.py
```

The offline test reads the archived fixture identity from
`fixture.sha256.txt` and checks it against both archived browser records.
It checks the recovered coordinates, distances, assignments and images
separately. The full historical fixture hash includes the original
workspace's discovered add-ons. The [new illustration projection](#december-20-tctim-illustration)
carries only the messages needed for the scientific scene.

For fresh runs use an isolated checkout of MolSysViewer `1e35f113`
with the [Studio prerequisites](#december-18-studio-lighting) including
the matching version file, locked npm dependencies and sibling MolSysMT
revision. Point `ROOT` at that checkout and keep the verified data paths.

```bash
export W="$(mktemp -d "$ROOT/.scalar-XXXXXXXX")"
bash "$scalar/replay.sh.txt" --prepare-only
```

Preparation checks the actual imports, reopened scene, observation,
harness and probe against frozen hashes. The original writer and the
independent reader both loaded 647 MolSysViewer modules and respectively
1,207 and 1,205 MolSysMT modules. The two additional writer modules
were used only during production. For a full replay on Ixtlilton with
the same GPU allocation, use `--hardware` in a new empty workspace.
It compares all four PNGs and the comparison sheet byte for byte.
Review the results and remove the temporary checkouts and workspaces.

## December 18 181L presets

For the [reversible style experiment](performance/181l_preset_20261218.md)
use `qualification/pre-1.0/2026-12-18-181l-preset-egl/`. Read
`comparison.png` from left to right. The rejected fallback in `before.png`
and the two `before-*` records came from `bdfedebd`. The intermediate
`first-fix-live.json` documents the missing planes after correcting only
the preset parent. Keep this separate from the final `live.json`.
`auto.json` matches the [light print control](#december-18-181l-print-comparison).
`slate.msv`, `neutral.json` and `neutral/` preserve the experimental
colour and its six PNGs. The camera and section come from the original
publication file. The fixture SHA in each print record identifies the
projected messages. The wall source SHA identifies that original MSV.

Verify from the current checkout in `MolI_dev@3.14`.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export study="$q/2026-12-18-181l-preset-egl" record="$q/2026-12-16-tctim-hover-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    for dir in "$study" "$q/2026-12-18-181l-print-egl" "$q/2026-12-15-181l-publication/publication-egl"
    do
        (cd "$dir" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_print.py tests/test_styles.py
```

For fresh measurements use a disposable checkout of `9f38b76a` with
the [Studio prerequisites](#december-18-studio-lighting), matching
version file and GPU allocation. Update `ROOT` to that checkout.

```bash
export W="$(mktemp -d "$ROOT/.preset-XXXXXXXX")"
bash "$study/replay.sh.txt" --hardware
```

The launcher verifies the 647 MolSysViewer and 1,218 MolSysMT imports,
the original figure, both reopened projections and the browser inputs.
Use `--prepare-only` in another empty workspace to stop there.
Hardware replay compares both corrected variants, the live changes and
the sheet. Its left column uses the archived failure. Remove the temporary
workspaces and disposable checkout after review.

## December 18 181L Studio style

The [three Studio paths](performance/181l_studio_style_20261218.md)
use `qualification/pre-1.0/2026-12-18-181l-studio-style-egl/`.
Start with `create/work.msv`. Compare `studio.png` and `publication.png`
separately across `create/`, `reopen/` and `python/`. Each `studio.json`
contains the two clipboard results, camera samples, structural planes,
image sizes and timings. The import receipts record the actual Python
files. `before.json` retains the two original errors.

Verify the shared inputs and compare the figure with the earlier style
and print controls from the checkout in `MolI_dev@3.14`.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export trial="$q/2026-12-18-181l-studio-style-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    for dir in "$trial" "$q/2026-12-18-181l-preset-egl" "$q/2026-12-18-181l-print-egl" "$q/2026-12-15-181l-publication/publication-egl"
    do
        (cd "$dir" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_print.py tests/test_workbench_figure_state.py
```

For a new measurement, use the [Studio prerequisites](#december-18-studio-lighting)
and the [recorded source revision](performance/181l_studio_style_20261218.md)
in a disposable checkout. Set `ROOT` to that checkout. Use an empty
workspace for each run. The launcher rebuilds the runtime and probes.

```bash
export W="$(mktemp -d "$ROOT/.studio-style-XXXXXXXX")"
bash "$trial/prepare.sh.txt" --hardware
```

Use `--prepare-only` to stop after the input and build checks. The hardware
run checks the assigned RTX 2080 Ti, runs three independent authorities,
then compares the import digests, images and all recorded fields except
elapsed times. Compare the MSV contents through the state reader. Archive
bytes can differ between saves. Remove the workspaces and disposable
checkout after review.

## December 18 181L panels

The [overview and channel detail](performance/181l_panels_20261218.md)
use `qualification/pre-1.0/2026-12-18-181l-panels-egl/`. Start with
`preview.png`. Keep `bundle/181L-panels.png` and `bundle/181L-panels.msv`
together for a clean read. The first and second rendering receipts are
`panels.json` and `restored.json`. The three input receipts cover Python
scene preparation, figure publication and independent verification.

Use the [Studio input verification](#december-18-181l-studio-style)
in `MolI_dev@3.14`, then check the two panels.

```bash
export pair_dir="$q/2026-12-18-181l-panels-egl"
(cd "$pair_dir" && sha256sum -c --quiet SHA256SUMS)
python -B -m devtools.benchmarks.rendering_181l_panels verify "$trial/create/work.msv" "$pair_dir"
python -B -m pytest --receptor=llm tests/test_181l_print.py
```

For hardware reproduction, use the same prerequisites, a disposable
checkout of `3cc50bde` and an empty workspace. Set `ROOT` to that
checkout. The launcher compares the two cameras, all render passes,
the import paths and hashes, and the composite pixels. Use
`--prepare-only` to stop before running Chromium.

```bash
export W="$(mktemp -d "$ROOT/.panels-XXXXXXXX")"
bash "$pair_dir/replay.sh.txt" --hardware
(cd "$W" && sha256sum -c --quiet "$pair_dir/fixtures.sha256.txt")
```

Remove the temporary workspace and checkout after checking the receipts.


## December 18 TcTIM plot

The [quantitative proof](performance/tctim_plot_20261218.md) lives in
`qualification/pre-1.0/2026-12-18-tctim-plot-egl/`. Start with `preview.png`.
Keep the PNG, MSV, SVG and PDF together in each of `full/bundle/` and
`gap/bundle/`. The latter is an intentional omission control. The
`control/` and `full/` render receipts cover the original scalar session
and the session read from the new figure. The import receipts identify
the actual modules used by each receiving process.

In `MolI_dev@3.14`, verify the [181L inputs](#december-18-181l-panels)
and the [TcTIM scalar data](#december-18-tctim-scalar-colours). From the
checkout, verify the plot records and read both figures without a GPU.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export plots="$q/2026-12-18-tctim-plot-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    for dir in "$plots" "$q/2026-12-18-tctim-scalar-egl" "$q/2026-12-16-tctim-hover-egl"
    do
        (cd "$dir" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_tctim_plot.py tests/test_tctim_scalar.py tests/test_181l_print.py
```

For a full rebuild use a disposable checkout of `84c8505d`, the same
Studio and EGL prerequisites, DejaVu Sans, `rsvg-convert` 2.62.4 and
PySide6 with Qt PDF. Set `ROOT` to that checkout. Select `--rebuild` to
use the verified molecular PNG without launching Chromium. Use
`--hardware` to render the controls first and the recovered session last.
Each mode needs a new empty workspace.

```bash
export W="$(mktemp -d "$ROOT/.tctim-plot-XXXXXXXX")"
bash "$plots/replay.sh.txt" --hardware
```

The script checks source bytes, projections and import receipts. It
compares SVG and PDF bytes, PNG density and decoded pixels across saves.
A new MSV can have different ZIP metadata. Remove the disposable checkout
and workspace after reviewing the replay.


## December 18 181L vector proofs

The [print and alpha comparison](performance/181l_vector_20261218.md)
uses `qualification/pre-1.0/2026-12-18-181l-vector-egl/`. Preview the same
transparent sheet on `white.png` and `navy.png`. Keep all four
`181L-channel` files together in each of `300/` and `600/`. Each
SVG contains both native PNGs. The page PNG carries the observation
and points to the sibling MSV. `layers.json` records the cameras,
clip uniforms, anchor projections, margins and render passes.
`proof.txt` records the maximum RGB error over white and navy,
in that order, outside the vector marks.

In `MolI_dev@3.14` verify the [panel inputs](#december-18-181l-panels)
and the [TcTIM proofs](#december-18-tctim-plot), then read the new
sheets without a GPU. The PDF reader needs PySide6 with Qt PDF.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export board="$q/2026-12-18-181l-panels-egl"
export trial="$q/2026-12-18-181l-studio-style-egl"
export proof="$q/2026-12-18-181l-vector-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    for dir in "$board" "$trial" "$proof"
    do
        (cd "$dir" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m devtools.benchmarks.rendering_181l_vector verify "$trial/create/work.msv" "$board" "$proof"
python -B -m devtools.benchmarks.rendering_181l_pdf "$proof"
python -B -m pytest --receptor=llm tests/test_181l_vector.py tests/test_181l_print.py
```

For hardware replay use a disposable checkout of `f7d431f8` with
the Studio prerequisites, DejaVu Sans, librsvg 2.62.4, Qt PDF and
the recorded EGL device. Set `ROOT` to that checkout. The launcher
starts from the 600 ppi MSV, checks the original projection digest,
renders both densities and compares native PNGs, SVGs, PDFs, sheet
pixels, alpha, physical resolution and import receipts. It checks
for over 8500 MiB free on GPU 1 before starting Chromium. Choose
`--prepare-only` to stop before rendering.

```bash
export W="$(mktemp -d "$ROOT/.181l-vector-XXXXXXXX")"
bash "$proof/replay.sh.txt" --hardware
```

The separate Canvas2D diagnostic is optional. Run after preparing
the workspace above. Compare with `arc.json`. The edge colour may vary.

```bash
(
    cd "$ROOT/molsysviewer/js"
    export RESULT=point GLCASE=point PW_CHROMIUM_BIN="$W/gpu"
    mkdir -p "$W/point"
    node --input-type=module - "$board/panels.json" < "$proof/arc-probe.mjs.txt"
)
```

Remove the disposable workspace and checkout once the comparison is complete.

## December 18 181L gallery

The [matched comparison](performance/181l_gallery_20261218.md) is in
`qualification/pre-1.0/2026-12-18-181l-gallery-egl/`. Open `gallery.html` offline
or inspect `gallery.png`, `grey.png` and `deutan.png`. The latter two
show the channel detail over navy. For print use the PDFs in
`{auto,selective,carbon}/{300,600}/`. Keep each PDF alongside its SVG,
PNG and MSV. The neutral sheets live in the [original vector record](#december-18-181l-vector-proofs).
The gallery retains new neutral measurements and both unfiltered controls
for every style. Read `metrics.json` for the nominal ink contrast, alpha
differences and shaded atom samples. The corresponding camera, clip,
theme and pick records are in `layers.json` and `{A,B}-sites.json`.

Use `MolI_dev@3.14` with the [Studio inputs](#december-18-181l-studio-style)
and vector prerequisites. Check both new records and the controlling
inputs before using them. The following local tests need librsvg,
DejaVu Sans and PySide6 Qt PDF for full coverage.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export gallery="$q/2026-12-18-181l-gallery-egl" ensemble="$q/2026-12-18-tctim-persistence"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    for dir in "$q/2026-12-18-181l-panels-egl" "$q/2026-12-18-181l-studio-style-egl" \
        "$q/2026-12-18-181l-vector-egl" "$gallery" "$ensemble"
    do
        (cd "$dir" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_gallery.py tests/test_tctim_persistence_figure.py
```

For full reproduction use a disposable checkout of `126bd2b3` with the
previous hardware and Studio prerequisites. From that checkout set the
variables above. The gallery probe changed in `3e60db1b`. Use the original
checkout specified above for historical vector replay. Keep the two
sets of source checks separate.

```bash
export W="$(mktemp -d "$ROOT/.gallery-replay-XXXXXXXX")"
bash "$gallery/replay.sh.txt" --hardware
bash "$ensemble/replay.sh.txt"
```

The first command after workspace creation checks isolated sources and
the harness, then requires the recorded EGL device. Use `--prepare-only`
instead of `--hardware` to build and check the four fixtures without GPU
access. Both modes leave the isolated Python inputs ready for the next
comparison. Remove the disposable workspace and checkout when finished.

## December 18 TcTIM persistence

The [synthetic comparison](performance/tctim_persistence_20261218.md)
uses `qualification/pre-1.0/2026-12-18-tctim-persistence/`. Open `preview.png`
and keep the four files in `print/` together. Its input is the test
fixture on repeated 1TCD coordinates. The observations are independent
of the [measured interface](#december-18-tctim-plot). Use the manifest
verification and tests in the [gallery instructions](#december-18-181l-gallery).
After either gallery preparation mode, the ensemble replay uses fresh
processes on CPU. It verifies actual import receipts, regenerated marks,
text, pixels and scientific content. For a standalone check of the
stored bundle after verifying hashes, run the following.

```bash
python -B -m devtools.benchmarks.tctim_persistence verify "$ensemble/print"
python -B -m devtools.benchmarks.tctim_persistence_pdf "$ensemble/print"
```

## December 19 181L illustration

The [illustration comparison](performance/181l_illustration_20261219.md)
lives in `qualification/pre-1.0/2026-12-19-181l-illustration-egl/`. Open
`gallery.html` to compare the automatic and selective controls with
dark and light outlines. Open `outlines.html` to test inclusion of
transparent surfaces. Both work locally without a server. Use
`white-A.png`, `white-B.png`, `navy-A.png`, `navy-B.png`, `grey.png`
and `deutan.png` as previews. The two collections preserve the original
annotation geometry. See `leader.png` for a separate correction.

Keep the four companion files in each `300/` and `600/` directory
together. The main proofs live in `combined/`, `opaque/`, `pearl/` and
`pearl_opaque/`. The extra `routed/` proof uses the `pearl_opaque`
native layers and clears the water near Asp10 O. Each SVG embeds the
original native images. Three 300 ppi diagnostic runs keep raw PNGs.
`layers.json` records native settings and cold timings. `A-sites.json`
and `B-sites.json` retain the assignments and picks. The source MSV
is common to all treatments in the [previous gallery](#december-18-181l-gallery).

Verify the [original inputs](#december-18-181l-gallery) and the new
record before recovery with `MolI_dev@3.14`. These checks require no
GPU. Use PySide6 with Qt PDF and librsvg with DejaVu Sans.

```bash
export ROOT="$PWD" data=/fast_data_2/MolI/molsysviewer/local_data
export q="$data/qualification/pre-1.0" MOLSYSVIEWER_RENDERING_DATA="$data"
export gallery="$q/2026-12-18-181l-gallery-egl" art="$q/2026-12-19-181l-illustration-egl"
export board="$q/2026-12-18-181l-panels-egl"
(
    set -e
    cd "$data"
    sha256sum -c --quiet "$ROOT/devguide/development_data.sha256"
    for dir in "$gallery" "$art" "$board"
    do
        (cd "$dir" && sha256sum -c --quiet SHA256SUMS)
    done
)
python -B -m pytest --receptor=llm tests/test_181l_illustration.py tests/test_181l_gallery.py
python -B -m devtools.benchmarks.rendering_181l_vector verify \
    "$gallery/selective/style.msv" "$board" "$art/routed" --route-oxygen
python -B -m devtools.benchmarks.rendering_181l_pdf "$art/routed"
```

For native reproduction use a disposable checkout of `c6ac6d79` and
the same hardware, Chrome, Node dependencies and isolated Studio
inputs as the preceding gallery. From that checkout set the variables
above. Keep historical source checks at their recorded commits.

```bash
export W="$(mktemp -d "$ROOT/.illustration-replay-XXXXXXXX")"
bash "$art/replay.sh.txt" --hardware
```

Use `--prepare-only` instead of `--hardware` to stop after fixture and
module checks. Each invocation starts from an empty directory. The full
route checks 22 native hashes, restoration, picks, shader cache state,
print files, PDFium receipts, local HTML and metrics. Remove the
disposable directory and checkout after verification.

## December 20 TcTIM illustration

The [1TCD comparison](performance/tctim_illustration_20261220.md) lives in
`qualification/pre-1.0/2026-12-20-tctim-illustration-egl/`. View
`proofs/preview.png` for thumbnails and the 12 sheets there for the
unchanged measurement plot and full 300 ppi panel. The exact observations
are in the [original TcTIM bundles](#december-18-tctim-plot).
`scene.json` retains the fixed benchmark projection. Each browser receipt
records native colours, picks, settings and image hashes. The two
launches share the storage of identical PNG bytes. `producer.json`
records the MolSysViewer source revision, bundle hashes and device. Its
MolSysMT checkout and module hashes describe a subsequent Python replay
that regenerated the identical fixture. The initial preparation did not
retain an import inventory.

For the exact archived scene the [replay check](../devtools/benchmarks/tctim_illustration.py)
projects the two later summary fields `has_atom_colors=False` and
`system_revision=1` before comparing canonical bytes. Only the pinned
December input digest enables this step. A change to any other field
or to a current scene still fails the comparison. The retained native
observations remain tied to the original bytes.

Run from the checkout root in `MolI_dev@3.14`. This verification reads
the original and new evidence without a browser or GPU.

```bash
export MOLSYSVIEWER_RENDERING_DATA=/fast_data_2/MolI/molsysviewer/local_data
(
    set -e
    checkout="$PWD"
    cd "$MOLSYSVIEWER_RENDERING_DATA"
    sha256sum --check --quiet "$checkout/devguide/development_data.sha256"
    for run in 2026-12-16-tctim-hover-egl 2026-12-18-tctim-scalar-egl \
        2026-12-18-tctim-plot-egl 2026-12-20-tctim-illustration-egl
    do
        (cd "qualification/pre-1.0/$run" && sha256sum --check --quiet SHA256SUMS)
    done
) && python -B -m pytest --receptor=llm \
    tests/test_tctim_scalar.py tests/test_tctim_plot.py tests/test_tctim_illustration.py
```

To repeat the native runs, use the source revision and runtime identified
in `producer.json`, the lockfile, and the [Ixtlilton GPU preparation](#december-19-181l-illustration).
Use an empty disposable workspace and a confirmed GPU. Set
`work` to that workspace and `PW_CHROMIUM_BIN` to the checked hardware
Chromium launcher. The archived wrapper uses `W`, `RESULT` and `GLCASE`
to keep separate shader caches. Run with the development environment active.

```bash
study="$MOLSYSVIEWER_RENDERING_DATA/qualification/pre-1.0/2026-12-20-tctim-illustration-egl"
mkdir "$work/primary" "$work/independent"
python -B -m devtools.benchmarks.tctim_illustration prepare \
    "$MOLSYSVIEWER_RENDERING_DATA" "$work/scene.json"
cmp "$work/scene.json" "$study/scene.json"
W="$work" RESULT=primary GLCASE=primary npm --prefix molsysviewer/js run probe:surface-replay -- \
    --scalar-illustration "$work/scene.json" "$work/primary/images"
W="$work" RESULT=independent GLCASE=independent npm --prefix molsysviewer/js run probe:surface-replay -- \
    --scalar-illustration "$work/scene.json" "$work/independent/images"
python -B -m devtools.benchmarks.tctim_illustration review "$MOLSYSVIEWER_RENDERING_DATA" \
    "$work/scene.json" "$work/primary/images" "$work/proofs" --repeat "$work/independent/images"
```

Verify the replay image hashes and remove disposable caches and bundles
after review.

## December 20 portable 181L frame

The [phase 3 package](performance/181l_scene_package_20261220.md) lives in
`qualification/pre-1.0/2026-12-20-181l-scene-package/`.
MolSysViewer `51468b90` produced `181L-scene.zip` from the pinned
[publication EGL figure](#december-15-publication-view).
`producer.json` records the loaded scientific library hashes and both
Python versions. `offline-summary.json` is the common output from the
reference verifier and the standalone reader. The latter ran with
Python 3.14.4 on the relocated archive and reader only.

Run from the repository root. The first comparison uses only the
standard library. The second reopens the original figure and uses
`MolI_dev@3.14`. Both must match the same summary.

```bash
data=/fast_data_2/MolI/molsysviewer/local_data
study="$data/qualification/pre-1.0/2026-12-20-181l-scene-package"
checkout="$PWD"
(
    set -eo pipefail
    cd "$data"
    sha256sum --check --quiet "$checkout/devguide/development_data.sha256"
    cd "$study"
    sha256sum --check --quiet SHA256SUMS
    /usr/bin/python3 -I -B -S "$checkout/devtools/benchmarks/portable_scene.py" \
        "$study/181L-scene.zip" | cmp - "$study/offline-summary.json"
    cd "$checkout"
    python -B -m devtools.benchmarks.rendering_181l_scene_package verify \
        "$data" "$study/181L-scene.zip" | cmp - "$study/offline-summary.json"
)
```

For a new package, use the same source revision and replace `verify`
with `create`. Choose an unused destination in a scratch directory.
The two package files should match byte for byte. The reader and
archive alone suffice to recover the frozen frame. The original data
directory is needed for the independent source comparison.

## December 20 181L wall transfer

The [wall transfer experiment](performance/181l_wall_transfer_20261220.md)
lives in `qualification/pre-1.0/2026-12-20-181l-wall-transfer-egl/`.
MolSysViewer `3216be17` mounted the publication frame and captured
`primary/geometry/` and `independent/geometry/`. The two evidence trees
share the storage of byte-identical outputs. The cold shader cache
receipts and the renderer identity remain recorded for each launch.

Keep the native GLB together with its `native.json` node map and the
[portable frame](#december-20-portable-181l-frame). The direct wall
is stored as consecutive binary triples in `positions.f32le`,
`normals.f32le` and `triangles.u32le`. The PNG pair shows the native
draw with and without the structural cut. Both retain the same two
mouth clips. `comparison.json` records the independent geometry and
clip checks. `producer.json` records the scripts, bundles and device,
and the provider checkout used to regenerate and verify the fixture.

From the checkout root with `MolI_dev@3.14` active, verify the files
and reconstruct the comparison without Chromium or a GPU.

```bash
data=/fast_data_2/MolI/molsysviewer/local_data
base="$data/qualification/pre-1.0"
study="$base/2026-12-20-181l-wall-transfer-egl"
package="$base/2026-12-20-181l-scene-package/181L-scene.zip"
checkout="$PWD"
(
    set -eo pipefail
    (cd "$data" && sha256sum --check --quiet "$checkout/devguide/development_data.sha256")
    (cd "$study" && sha256sum --check --quiet SHA256SUMS)
    (cd "$base/2026-12-20-181l-scene-package" && sha256sum --check --quiet SHA256SUMS)
    python -B -m devtools.benchmarks.rendering_181l_wall_transfer compare \
        "$package" "$study/scene.json" "$study/primary/geometry" \
        --repeat "$study/independent/geometry" | cmp - "$study/comparison.json"
)
```

To repeat the capture at the producer revision, use the locked npm
dependencies and the [Ixtlilton GPU route](#december-19-181l-illustration).
Set `PW_CHROMIUM_BIN` to the checked hardware launcher. Start with a clean,
disposable build directory and keep the two shader caches separate. Use
the same variables as above.

```bash
work=$(mktemp -d "$PWD/molsysviewer/js/.wall-transfer.XXXXXXXX")
python -B -m devtools.benchmarks.rendering_181l_wall_transfer prepare \
    "$data" "$package" "$work/scene.json"
cmp "$study/scene.json" "$work/scene.json"
node molsysviewer/js/scripts/build-wall-transfer.mjs "$work"
for run in primary independent; do
    mkdir "$work/$run"
    W="$work" RESULT="$run" GLCASE="$run" node "$work/wall-transfer.probe.mjs" \
        "$work/scene.json" "$work/$run/geometry"
done
python -B -m devtools.benchmarks.rendering_181l_wall_transfer compare \
    "$package" "$work/scene.json" "$work/primary/geometry" \
    --repeat "$work/independent/geometry" | cmp - "$study/comparison.json"
```

The archived GPU wrapper uses `W`, `RESULT` and `GLCASE` to manage
the per-launch caches. Review the hashes of the three bundles in
`producer.json`. Remove the disposable bundles, caches and renders after
review.

## December 20 editable 181L Blender project

The [Blender experiment](performance/181l_blender_project_20261220.md)
lives in `qualification/pre-1.0/2026-12-20-181l-editable-blender/`.
The only scene artifact is `181L.blend`. The project carries its source
record, camera, uncropped meshes and the two structural cut variants.
`inspection.json` records the relocated reception. `producer.json`
identifies the official Blender 4.5.17 LTS archive, executable, source
checksums and MolSysViewer producer `c410dd72`.
[Official archives and checksums](https://download.blender.org/release/Blender4.5/)

Verify the shared manifests from a checkout with `MolI_dev@3.14`
active. Set `MSV_BLENDER_EXE` to the absolute path to the verified
Blender executable. The renderer, Chrome and an active display
are unnecessary for this check. The build below runs only if you
choose to regenerate the project. The receive procedure here opens
the preserved project using Blender with auto-execution disabled.

```bash
checkout="$PWD"
data=/fast_data_2/MolI/molsysviewer/local_data
base="$data/qualification/pre-1.0"
study="$base/2026-12-20-181l-editable-blender"
package="$base/2026-12-20-181l-scene-package"
native="$base/2026-12-20-181l-wall-transfer-egl"
(
    set -eu
    (cd "$data" && sha256sum --check --quiet "$checkout/devguide/development_data.sha256")
    for folder in "$study" "$package" "$native"; do
        (cd "$folder" && sha256sum --check --quiet SHA256SUMS)
    done
)
work=$(mktemp -d "${TMPDIR:-/tmp}/msv-181l-blender.XXXXXXXX")
python -B -m devtools.benchmarks.rendering_181l_blender prepare \
    "$package/181L-scene.zip" "$native/scene.json" "$native/primary/geometry" "$work/source"
mkdir "$work/receiver"
cp "$study/181L.blend" "$work/receiver/moved.blend"
cp devtools/benchmarks/blender_181l_project.py "$work/receiver/inspect_project.py"
(
    set -eu
    cd "$work/receiver"
    BLENDER_USER_RESOURCES="$work/receive-profile" "${MSV_BLENDER_EXE:?}" \
        --background --factory-startup --disable-autoexec --threads 2 --python-exit-code 1 \
        moved.blend --python inspect_project.py -- inspect receipt.json
)
cmp "$study/inspection.json" "$work/receiver/receipt.json"
python -B -m devtools.benchmarks.rendering_181l_blender verify \
    "$work/source/input.json" "$work/receiver/receipt.json"
```

To regenerate the project, run Blender with a separate empty profile
and pass `build "$work/source/input.json" "$work/181L.blend"` to
`devtools/benchmarks/blender_181l_project.py` after the `--`. For the
automated build and relocation, run this test with the same shared data
and executable. Evidence compares the inspection of regenerated
projects. A frozen binary project also has its own SHA-256.

```bash
MOLSYSVIEWER_RENDERING_DATA="$data" MOLSYSVIEWER_181L_BLENDER="$MSV_BLENDER_EXE" \
    python -B -m pytest --receptor=llm tests/test_181l_blender_project.py
```

Retire the task-owned Blender download, profiles and scratch after use.

## December 20 Cycles CPU still

The [first Cycles worker check](performance/181l_cycles_cpu_20261220.md)
lives in `qualification/pre-1.0/2026-12-20-181l-cycles-cpu/`.
The two independent runs produced identical `181L.png` and
`render.json`, so there is one shared copy of each. `producer.json`
binds these files to the official Blender 4.5.17 LTS build, the editable
181L input and MolSysViewer producer `f1f32663`.

From the checkout root with `MolI_dev@3.14` active, set
`MSV_BLENDER_EXE` to the absolute path of the verified Blender
executable. The SHA-256 for the official archive and its extracted
executable are in the producer receipt. Use the same Linux x86-64
build for a byte-for-byte replay.
[Official Blender archives](https://download.blender.org/release/Blender4.5/)

```bash
checkout="$PWD"
data=/fast_data_2/MolI/molsysviewer/local_data
base="$data/qualification/pre-1.0"
study="$base/2026-12-20-181l-cycles-cpu"
source_project="$base/2026-12-20-181l-editable-blender"
(
    set -eu
    (cd "$data" && sha256sum --check --quiet "$checkout/devguide/development_data.sha256")
    (cd "$study" && sha256sum --check --quiet SHA256SUMS)
    (cd "$source_project" && sha256sum --check --quiet SHA256SUMS)
    work=$(mktemp -d "${TMPDIR:-/tmp}/msv-181l-cycles.XXXXXXXX")
    trap 'rm -f -- "$work/181L.png" "$work/render.json"; rmdir -- "$work"' EXIT
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
        python -B -m devtools.benchmarks.cycles_cpu_worker "${MSV_BLENDER_EXE:?}" \
        "$source_project/181L.blend" "$work/181L.png" --width 800 --height 600 \
        --samples 24 --seed 181 --threads 4 > "$work/render.json"
    cmp "$study/181L.png" "$work/181L.png"
    cmp "$study/render.json" "$work/render.json"
)
```

The worker stages its own project copy, private Blender profile and
temporary PNG beside the requested output. A successful render validates
the PNG before publication. The selected integration checks the real
Blender process and preserves an existing destination on interruption.

```bash
MOLSYSVIEWER_RENDERING_DATA="$data" MOLSYSVIEWER_181L_BLENDER="$MSV_BLENDER_EXE" \
    python -B -m pytest --receptor=llm tests/test_cycles_cpu_worker.py
```

## December 20 portable Cycles 181L figure

The [figure comparison](performance/181l_cycles_figure_20261220.md)
lives in `qualification/pre-1.0/2026-12-20-181l-cycles-figure/`.
Open `comparison.png` to see the matched Mol* and Cycles images.
`181L-cycles.png` and its sibling `181L-cycles.msv` hold the portable
figure. `overlay.png` holds the labels and legend. `cycles-render.png`
preserves the original CPU PNG as a hard link to the previous evidence
while both directories share a filesystem. Keep the two original
layers with the bundle for a complete independent check.

In `MolI_dev@3.14`, verify the retained files and reopen the figure from
the checkout root. This step uses the published bundle and its
inspection. Blender, a browser and the external scene inputs are
needed only for their separate producer checks.

```bash
checkout="$PWD"
data=/fast_data_2/MolI/molsysviewer/local_data
study="$data/qualification/pre-1.0/2026-12-20-181l-cycles-figure"
(
    set -euo pipefail
    (cd "$data" && sha256sum --check --quiet "$checkout/devguide/development_data.sha256")
    (cd "$study" && sha256sum --check --quiet SHA256SUMS)
    python -B -m devtools.benchmarks.rendering_181l_cycles_figure receive "$study" | \
        cmp - "$study/inspection.json"
)
```

To reproduce the comparison from its frozen inputs, run the producer
at `c6a29109`. Use the recorded Pillow version when comparing the
regenerated label pixels. The rebuilt session is checked by its
scientific state. Each save has its own file SHA-256 and matching
embedded figure receipt.

```bash
(
    set -euo pipefail
    work=$(mktemp -d "${TMPDIR:-/tmp}/msv-cycles-figure.XXXXXXXX")
    trap 'rm -rf -- "$work"' EXIT
    export MPLCONFIGDIR="$work/mpl"
    python -B -m devtools.benchmarks.rendering_181l_cycles_figure build "$data" "$work/figure"
    python -B -m devtools.benchmarks.rendering_181l_cycles_figure receive "$work/figure" | \
        cmp - "$study/inspection.json"
)
```

## December 20 181L Cycles OptiX comparison

The [matched CPU and OptiX stills](performance/181l_cycles_optix_20261220.md)
live in `qualification/pre-1.0/2026-12-20-181l-cycles-optix/`.
`comparison.png` shows both images with the same 181L callouts.
`181L-optix.png` and `render.json` are the render observed through
the NVIDIA compute-process inventory in `physical-device.json`.
The second OptiX still and its receipt have their own hashes.
`producer.json` links the earlier CPU and figure manifests and the
Blender binary. The MolSysViewer producer is `853b81df`.

Verify both comparisons from the checkout root in `MolI_dev@3.14`.
This uses the archived images. The original scene and executables are
needed for a new render.

```bash
checkout="$PWD"
data=/fast_data_2/MolI/molsysviewer/local_data
base="$data/qualification/pre-1.0"
study="$base/2026-12-20-181l-cycles-optix"
(
    set -euo pipefail
    (cd "$data" && sha256sum --check --quiet "$checkout/devguide/development_data.sha256")
    (cd "$study" && sha256sum --check --quiet SHA256SUMS)
    python -B -m devtools.benchmarks.rendering_181l_cycles_gpu \
        "$data" "$study/181L-optix.png" "$study/render.json" | cmp - "$study/comparison.json"
    python -B -m devtools.benchmarks.rendering_181l_cycles_gpu \
        "$data" "$study/181L-optix-repeat.png" "$study/repeat-render.json" | cmp - "$study/repeat-comparison.json"
)
```

For a new render, set `MSV_BLENDER_EXE` to the verified Blender
executable and `MSV_OPTIX_UUID` to the available physical card's
complete NVIDIA UUID. The command verifies the selection in Blender.
Keep the new PNG and receipt in a disposable directory until their
comparison has passed. New launches can differ by a small number
of display levels. Compare them with the recorded tolerances.

```bash
work=$(mktemp -d "${TMPDIR:-/tmp}/msv-optix-replay.XXXXXXXX")
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
    python -B -m devtools.benchmarks.cycles_cpu_worker "${MSV_BLENDER_EXE:?}" \
    "$base/2026-12-20-181l-editable-blender/181L.blend" "$work/181L.png" \
    --samples 24 --threads 4 --seed 181 --gpu-uuid "${MSV_OPTIX_UUID:?}" > "$work/render.json"
python -B -m devtools.benchmarks.rendering_181l_cycles_gpu \
    "$data" "$work/181L.png" "$work/render.json" --comparison "$work/comparison.png"
```

The [hardware test](../tests/test_181l_cycles_gpu.py) also samples
the live NVIDIA compute inventory. Select it with
`MOLSYSVIEWER_181L_OPTIX_UUID`, `MOLSYSVIEWER_181L_BLENDER` and
`MOLSYSVIEWER_RENDERING_DATA`. Retire the task-owned artifacts and
the Blender download after review.

## December 20 Cycles still in Studio

The [Studio receiving control](performance/181l_studio_cycles_20261220.md)
lives in `qualification/pre-1.0/2026-12-20-181l-studio-cycles/`.
`studio-optix.png` shows the verified result alongside the live
Mol* canvas. `studio-receiving.json` records the captured and current
cameras, image hashes and the active-render witness. `producer.json`
binds the screenshot and receipt to MolSysViewer `5c998222` and its
generated runtime.

Verify the archived files from the repository root. To repeat the
probe, use `MolI_dev@3.14`, the locked JavaScript dependencies,
Chromium with WebGL2 and the verified Blender executable. The test
renders CPU locally and receives the archived OptiX image, so the
replay can run without a Cycles GPU. Use `5c998222` for this original
receiving-only control. The later probe at the same source path also
exercises direct Studio dispatch.

```bash
checkout="$PWD"
data=/fast_data_2/MolI/molsysviewer/local_data
study="$data/qualification/pre-1.0/2026-12-20-181l-studio-cycles"
(
    set -euo pipefail
    (cd "$data" && sha256sum --check --quiet "$checkout/devguide/development_data.sha256")
    (cd "$study" && sha256sum --check --quiet SHA256SUMS)
)
(
    cd molsysviewer/js
    npm run build:runtime
    ./node_modules/.bin/esbuild tests/e2e/studio-cycles-still.probe.ts \
        --bundle --platform=node --format=esm --outfile=tests/e2e/studio-cycles-still.probe.js \
        --external:playwright --external:chromium-bidi/'*'
)
MOLSYSVIEWER_RENDERING_DATA="$data" MOLSYSVIEWER_181L_BLENDER="${MSV_BLENDER_EXE:?}" \
    node molsysviewer/js/tests/e2e/studio-cycles-still.probe.js
```

Set `MSV_BLENDER_EXE` to the verified Blender binary. The optional
`MOLSYSVIEWER_STUDIO_CYCLES_EVIDENCE` directory receives a new
screenshot and inspection. The probe disposes its browser, Blender
child and temporary fixture. Retire the generated probe bundle after
the last check.

## December 20 Studio Cycles dispatch

The [prepared-scene control](performance/181l_studio_cycles_dispatch_20261220.md)
uses MolSysViewer `c84bd42f`. The shared directory
`qualification/pre-1.0/2026-12-20-181l-studio-cycles-dispatch/` holds
the CPU and archived OptiX screenshots, browser inspection, producer
identities, and test receipts. The browser inspection records the render
camera, the live camera, the terminated process and the earlier image
retained after cancellation and scene mismatch.

Check the manifest of the new directory and the three upstream manifests
before repeating the control. Use the [same build and probe command](#december-20-cycles-still-in-studio)
from the dispatch producer. Set `PYTHON` to the explicit Python 3.14
interpreter in `MolI_dev@3.14` and `MOLSYSVIEWER_STUDIO_CYCLES_EVIDENCE`
to a fresh output directory. The test invokes the real Blender
executable using the prepared CPU route and receives the archived
OptiX PNG. It runs on Linux and inspects the Blender child lifecycle
through `/proc`. The CPU gate can also be repeated with the focused
[worker test](#december-20-cycles-cpu-still).

```bash
checkout="$PWD"
data=/fast_data_2/MolI/molsysviewer/local_data
base="$data/qualification/pre-1.0"
(
    set -euo pipefail
    cd "$data"
    sha256sum --check --quiet "$checkout/devguide/development_data.sha256"
    for relative in \
        2026-12-15-181l-publication/publication-egl \
        2026-12-20-181l-editable-blender \
        2026-12-20-181l-cycles-optix \
        2026-12-20-181l-studio-cycles-dispatch
    do
        (cd "$base/$relative" && sha256sum --check --quiet SHA256SUMS)
    done
)
```

## December 20 native Jupyter Cycles

The [native notebook run](performance/181l_jupyter_cycles_20261220.md)
lives in `qualification/pre-1.0/2026-12-20-181l-jupyter-cycles/`.
`cycles-notebook.json` binds the tested input files and real kernel
imports. It carries the CPU and OptiX receipts, the NVIDIA observation
for the kernel's Blender child and the cancellation result. The
`181L-jupyter-*.png` files are the downloaded render bytes. The
`jupyter-*.png` files show the completed renders alongside Mol*.
`command-result.json` records the test outcome and process cleanup.

Verify this manifest and the original session and project manifests
listed in the [dispatch check](#december-20-studio-cycles-dispatch).
Use `d3dc083c`, the matching runtime, `MolI_dev@3.14` and the
verified Blender 4.5.17 executable. Select an available NVIDIA UUID
to exercise the physical route. The three CPU, cancellation and
unavailable-device cases also run with the GPU selector unset.

```bash
data=/fast_data_2/MolI/molsysviewer/local_data
study="$data/qualification/pre-1.0/2026-12-20-181l-jupyter-cycles"
(cd "$study" && sha256sum --check --quiet SHA256SUMS)

export MOLSYSVIEWER_RENDERING_DATA="$data"
export MOLSYSVIEWER_181L_BLENDER="${MSV_BLENDER_EXE:?}"
export MOLSYSVIEWER_181L_OPTIX_UUID="${MSV_OPTIX_UUID:-}"
export MOLSYSVIEWER_JUPYTER_TEST=1 PW_CHROMIUM_BIN=/usr/bin/google-chrome
export PYTHONPATH="$PWD"
work=$(mktemp -d "${TMPDIR:-/tmp}/msv-jupyter-cycles.XXXXXXXX")
python -B -m pytest --receptor=llm --basetemp "$work/test-results" \
    tests/test_jupyter_live_capture.py::test_live_jupyter_cycles \
    tests/test_cycles_cpu_worker.py tests/test_181l_cycles_gpu.py tests/test_studio_cycles_still.py
```

Retain the receipts, screenshots and render PNGs. The launcher retires
the server, kernel, Chromium and Blender descendants. The Jupyter
workspace and logs are disposable after extracting the checked record.

## December 20 editable TcTIM and Studio Cycles

The [measured 1TCD transfer](performance/tctim_blender_20261220.md) was
prepared with MolSysViewer `5e2d7dcf` and received in native Jupyter at
`a8551d5c`. Its shared directory is
`qualification/pre-1.0/2026-12-20-tctim-blender/`. The `native/`
subdirectory holds the Mol* cartoon GLB and the WebGL2 probe receipt.
`packet/` has the measured scene, transferred buffers and linked
plot SVG. `receiver/1TCD.blend` is the independently reopened
project and `receiver/reopened.json` is its readback. The `jupyter/`
subdirectory holds the downloaded CPU and OptiX stills, screenshots and
native kernel receipts. `regression-181l/` holds the compatibility
run on the same commit.

From the repository root, verify the shared manifest and the measured
TcTIM source and illustration manifests in the [quantitative comparison](#december-20-tctim-illustration).
Use `MolI_dev@3.14`, the locked npm inputs, Chrome with WebGL2 and the
same verified Blender 4.5.17 binary as the [181L notebook](#december-20-native-jupyter-cycles).

```bash
root="$PWD"
data=/fast_data_2/MolI/molsysviewer/local_data
base="$data/qualification/pre-1.0"
study="$base/2026-12-20-tctim-blender"
fixture="$base/2026-12-20-tctim-illustration-egl/scene.json"
(cd "$data" && sha256sum --check --quiet "$root/devguide/development_data.sha256")
(cd "$study" && sha256sum --check --quiet SHA256SUMS)
work=$(mktemp -d "${TMPDIR:-/tmp}/msv-tctim-blender.XXXXXXXX")
(
    cd molsysviewer/js
    npm run build:harness
    ./node_modules/.bin/esbuild tests/perf/tctim-blender-native.ts --bundle --platform=browser \
        --format=iife --global-name=TcTIMBlender --outfile=tests/perf/tctim-blender-native.js
    ./node_modules/.bin/esbuild tests/perf/tctim-blender.probe.ts --bundle --platform=node \
        --format=esm --external:playwright --external:chromium-bidi/'*' --outfile=tests/perf/tctim-blender.probe.js
    node tests/perf/tctim-blender.probe.js "$fixture" "$work/native"
)
python -B -m devtools.benchmarks.rendering_tctim_blender prepare \
    "$data" "$fixture" "$work/native" "$work/packet"
blender="${MSV_BLENDER_EXE:?}"
options=(--background --factory-startup --disable-autoexec --offline-mode --threads 4 --python-exit-code 71)
"$blender" "${options[@]}" --python devtools/benchmarks/blender_tctim_project.py \
    -- build "$work/packet/input.json" "$work/1TCD.blend"
mkdir "$work/receiver"
mv "$work/1TCD.blend" "$work/receiver/1TCD.blend"
cp devtools/benchmarks/blender_tctim_project.py "$work/receiver/inspect.py"
"$blender" "${options[@]}" "$work/receiver/1TCD.blend" \
    --python "$work/receiver/inspect.py" -- inspect "$work/receiver/reopened.json"
python -B -m devtools.benchmarks.rendering_tctim_blender verify \
    "$work/packet/input.json" "$work/receiver/reopened.json"
```

For native Jupyter, use the [same notebook procedure](#december-20-native-jupyter-cycles)
with these inputs for the verified archived project. For a newly built
project, select its path and compute its digest after the independent
inspection passes.

```bash
export MOLSYSVIEWER_JUPYTER_CYCLES_CASE=1TCD
export MOLSYSVIEWER_JUPYTER_CYCLES_PROJECT="$study/receiver/1TCD.blend"
export MOLSYSVIEWER_JUPYTER_CYCLES_PROJECT_SHA256="$(sha256sum "$MOLSYSVIEWER_JUPYTER_CYCLES_PROJECT" | cut -d' ' -f1)"
```

Retire the browser bundles, Blender download, launcher profiles and
the task workspace after saving the checked evidence.

## December 20 181L Cycles Movie

The [camera-only Movie benchmark](performance/181l_cycles_movie_20261220.md)
uses MolSysViewer `da06feb6`. Its shared directory is
`qualification/pre-1.0/2026-12-20-181l-cycles-movie/`.
`movie.msv` recovers the authored track. `plan.json` holds the six
exact samples, evaluated poses and expected Blender transforms.
`frames/` contains the transparent PNGs and native producer receipts.
`181L-cycles.mp4` is the encoded video. `video.json` retains the
decoded timestamps and comparisons. The receipts record the
interruption, corrupt-frame replacement, uninterrupted reproduction
and verification of the already published video. The source
publication, prepared project and native coordinate reference remain
in their existing shared directories.

From the repository root in `MolI_dev@3.14`, verify the published
manifests and select the verified Blender 4.5.17 executable. The
reference run used imageio-ffmpeg 0.6.0 installed into disposable
scratch. The pinned wheel receipt covers Linux x86-64. The Movie
encoder records the FFmpeg binary hash separately.

```bash
root="$PWD"
data=/fast_data_2/MolI/molsysviewer/local_data
study="$data/qualification/pre-1.0/2026-12-20-181l-cycles-movie"
(cd "$data" && sha256sum --check --quiet "$root/devguide/development_data.sha256")
(cd "$study" && sha256sum --check --quiet SHA256SUMS)
work=$(mktemp -d "${TMPDIR:-/tmp}/msv-181l-cycles-movie.XXXXXXXX")
python -B -m pip install --no-deps --only-binary=:all: --require-hashes \
    --target "$work/encoder" -r "$study/receipts/ffmpeg-requirement.txt"
export PYTHONPATH="$root:$work/encoder"
export IMAGEIO_FFMPEG_EXE="$work/encoder/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2"
python -B -m devtools.benchmarks.rendering_181l_cycles_movie \
    "$data" "${MSV_BLENDER_EXE:?}" "$work/uninterrupted"
cmp "$work/uninterrupted/181L-cycles.mp4" "$study/181L-cycles.mp4"
```

For the recovery control, use a fresh directory with `--interrupt-at 2`.
Exit 75 confirms that the selected Blender child exited after sampling
began. Check that only the first two PNGs exist. A request with
`--samples 25` must refuse that work directory. Replace the bytes of
`frames/00000001.png` there with invalid data, then rerun at the original
sample count. Compare the result with the clean sequence and verify the
reuse ledger. Close the temporary engine, encoder and replay workspace
after collecting the checked results.

## December 20 HED Cycles Movie

The [lysozyme and HED benchmark](performance/hed_cycles_movie_20261220.md)
uses MolSysViewer `2e89bbc1`. The shared directory is
`qualification/pre-1.0/2026-12-20-hed-cycles-movie/`.
`story/` contains the saved Movie, portable offline HTML, canonical
coordinates and the expected samples. Each numbered directory under
`native/` contains the geometry drawn by Mol*, the overlay raster and a
receipt for the source frame, ownership, plot and legend. `packets/`
contains the exact embedded inputs given to Blender. `video/` contains
the transparent films, composed frames, renderer receipts and verified
three-second MP4. The resume and independent timing ledgers and the focused
regressions are in `receipts/`. The editable projects can be rebuilt from
the frozen inputs.

From the repository root in `MolI_dev@3.14`, use the declared JavaScript
dependencies, the [pinned FFmpeg provider](#december-20-181l-cycles-movie),
Blender 4.5.17 and a local Chromium with WebGL2. The renderer runs with four
CPU threads. Replay starts from the retained Movie so the source and camera
identity remain fixed. Run `prepare` to author and recover another copy
of the same control.

```bash
root="$PWD"
data=/fast_data_2/MolI/molsysviewer/local_data
study="$data/qualification/pre-1.0/2026-12-20-hed-cycles-movie"
encoder_study="$data/qualification/pre-1.0/2026-12-20-181l-cycles-movie"
(cd "$data" && sha256sum --check --quiet "$root/devguide/development_data.sha256")
(cd "$study" && sha256sum --check --quiet SHA256SUMS)
work=$(mktemp -d "${TMPDIR:-/tmp}/msv-hed-cycles-movie.XXXXXXXX")
python -B -m pip install --no-deps --only-binary=:all: --require-hashes \
    --target "$work/encoder" -r "$encoder_study/receipts/ffmpeg-requirement.txt"
export PYTHONPATH="$root:$work/encoder"
export IMAGEIO_FFMPEG_EXE="$work/encoder/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2"
bench=devtools.benchmarks.rendering_hed_cycles_movie
python -B -m "$bench" transfer "$study/story" "$study/native" "$work/prepared"
BLENDER_USER_RESOURCES="$work/blender-profile" "${MSV_BLENDER_EXE:?}" \
    --background --factory-startup --disable-autoexec --offline-mode --threads 4 \
    --python-exit-code 71 --python devtools/benchmarks/blender_hed_movie.py -- "$work/prepared"
python -B -m "$bench" render "$study/story" "$work/prepared" "$MSV_BLENDER_EXE" \
    "$work/resumed" --stop-after 3
test ! -e "$work/resumed/HED-cycles.mp4"
python -B -m "$bench" render "$study/story" "$work/prepared" "$MSV_BLENDER_EXE" "$work/resumed"
```

To repeat the browser draw, build the two probes and run the offline story.
This exercises the six forward samples, then seeks through earlier states
in the same browser. To repeat the byte comparison, render to a second empty
directory from the same prepared projects and compare its MP4 and PNGs with
the resumed run. Remove the task's scratch and generated probe bundles once
the receipts have been collected.

```bash
(
    cd molsysviewer/js
    probe=tests/perf/hed-cycles
    ./node_modules/.bin/esbuild "${probe}-native.ts" --bundle --platform=browser \
        --format=iife --global-name=HedCycles --outfile="${probe}-native.js"
    ./node_modules/.bin/esbuild "${probe}.probe.ts" --bundle --platform=node \
        --format=esm --external:playwright '--external:chromium-bidi/*' --outfile="${probe}.probe.js"
    node "${probe}.probe.js" "$study/story" "$work/native"
)
```

## December 20 prepared Cycles Movie in Jupyter

`qualification/pre-1.0/2026-12-20-hed-cycles-jupyter/` contains the verified
MP4 from Studio, the sample and decoding observations, the kernel/module
and process cleanup receipts, and test verdicts from `78d70dec`. Reuse the
frozen source Movie and native draws from the
[HED benchmark](#december-20-hed-cycles-movie) to build the six `.blend`
projects. Use the same verified Blender 4.5.17 executable and FFmpeg
provider on the notebook host.

In a notebook in `MolI_dev@3.14`, set `source` to the frozen `story.msv`,
`prepared` to the directory built by `blender_hed_movie.py`, `blender` to
the selected executable, and `work` to a task-owned directory. The work
directory holds verified films and is reusable after cancellation.

```python
import molsysviewer as msv

view = msv.load_session(source)
view.movie.configure_prepared_cycles(
    prepared, session_path=source, blender_executable=blender, work_dir=work / "films"
)
view
```

Open Movie → Export and select **Blender Cycles · 2 fps**. Set the
path to an MP4 on the Python host. The same configured Movie can run via
`await view.movie.export_prepared_cycles_async(work / "HED.mp4")`.
Remove the task's work directory when its films are no longer needed.

The actual-kernel guard accepts the same prepared directory and the binaries
used by the benchmark. `PW_CHROMIUM_BIN` selects the local browser when the
Playwright-managed Chromium is absent. Run from the checkout root with a
runtime bundle built from this source and the [benchmark's FFmpeg environment](#december-20-181l-cycles-movie).

```bash
MOLSYSVIEWER_RENDERING_DATA="$data" \
MOLSYSVIEWER_CYCLES_MOVIE_PREPARED="$work/prepared" \
MOLSYSVIEWER_181L_BLENDER="$MSV_BLENDER_EXE" \
PW_CHROMIUM_BIN=/usr/bin/google-chrome \
python -B -m pytest --receptor=llm tests/test_movie_studio.py::test_live_jupyter_prepared_cycles_movie
```

## December 20 animated lighting in the HED Movie

`qualification/pre-1.0/2026-12-20-hed-cycles-lighting/` keeps the rendered MP4,
both isolated lighting films, their comparison sheet, the per-frame worker
and decoder receipts and the exact lighting packets from `4de46b94`. Reuse the saved MSV
from the [2 fps dataset](#december-20-hed-cycles-movie) and the native draws
and fixed-rig reference images from the [24 fps dataset](#december-20-hed-cycles-at-24-fps).
Rebuild Blender projects in a task-owned directory.

Follow the FFmpeg and Blender setup in the 24 fps recipe. The transfer
flag below freezes the observed lighting from the existing Movie track.
Use the same executable for the paired control and full prepared export.

```bash
base="$data/qualification/pre-1.0"
frozen="$base/2026-12-20-hed-cycles-movie/story"
fixed="$base/2026-12-20-hed-cycles-24fps"
bench=devtools.benchmarks.rendering_hed_cycles_movie
probe=devtools.benchmarks.motion_hed_lighting
python -B -m "$bench" resample "$frozen" "$work/story24"
python -B -m "$bench" transfer "$work/story24" "$fixed/native" "$work/prepared" --follow-movie-lighting
python -B -m "$probe" prepare-pair "$work/prepared" "$work/light-pair"
for projects in "$work/light-pair" "$work/prepared"; do
    BLENDER_USER_RESOURCES="$work/blender-profile" "${MSV_BLENDER_EXE:?}" \
        --background --factory-startup --disable-autoexec --offline-mode --threads 4 \
        --python-exit-code 71 --python devtools/benchmarks/blender_hed_movie.py -- "$projects"
done
python -B -m "$probe" control "$work/light-pair" "$MSV_BLENDER_EXE" "$fixed" "$work/control"
python -B -m "$probe" qualify "$frozen/story.msv" "$work/prepared" "$MSV_BLENDER_EXE" "$fixed" "$work/movie"
```

The full receiver uses two four-thread Blender processes. It keeps validated
films in its scratch directory and encodes them in presentation order.
Use the [shared-data checks](#verify-inputs-from-a-clone) before replaying
the frozen inputs. Retire the disposable projects and render caches after
collecting the verified outputs.

## December 20 HED Cycles at 24 fps

`qualification/pre-1.0/2026-12-20-hed-cycles-24fps/` keeps the encoded
MP4 and its decoding receipt, the sampled state and native draw records,
the frame and worker receipts, the presentation and denoising sheets,
and the motion metrics. `native/` uses shared file bytes for repeated
GLBs and overlay rasters. The original MSV, coordinates and HTML remain
in the [2 fps dataset](#december-20-hed-cycles-movie). Regenerate the
prepared Blender projects using the same verified executable and encoder.

In `MolI_dev@3.14`, follow the 2 fps recipe for the shared manifest check,
FFmpeg environment and two exact JavaScript probe builds. From the repo
root, use those probes with the resampled story. The `transfer` step also
accepts the archived `native/` directly, so a renderer-only replay can
start with the verified geometry and overlay files.

```bash
bench=devtools.benchmarks.rendering_hed_cycles_movie
base="$data/qualification/pre-1.0"
study="$base/2026-12-20-hed-cycles-24fps"
(cd "$study" && sha256sum --check --quiet SHA256SUMS)
python -B -m "$bench" resample "$base/2026-12-20-hed-cycles-movie/story" "$work/story24"
node molsysviewer/js/tests/perf/hed-cycles.probe.js "$work/story24" "$work/native24"
python -B -m "$bench" transfer "$work/story24" "$work/native24" "$work/prepared24"
BLENDER_USER_RESOURCES="$work/blender-profile" "${MSV_BLENDER_EXE:?}" \
    --background --factory-startup --disable-autoexec --offline-mode --threads 4 \
    --python-exit-code 71 --python devtools/benchmarks/blender_hed_movie.py -- "$work/prepared24"
python -B -m "$bench" render "$work/story24" "$work/prepared24" "$MSV_BLENDER_EXE" \
    "$work/movie24" --jobs 2 --stop-after 12
test ! -e "$work/movie24/HED-cycles.mp4"
python -B -m "$bench" render "$work/story24" "$work/prepared24" "$MSV_BLENDER_EXE" \
    "$work/movie24" --jobs 2
python -B -m devtools.benchmarks.review_hed_cycles_motion \
    "$work/prepared24" "$MSV_BLENDER_EXE" "$work/movie24" "$work/review24"
```

Each render child uses four CPU threads. `--jobs 1` selects serial film
production. The denoising comparison runs two four-thread children and
uses the qualified 24 fps output as its raw control. Remove regenerated
Blender projects, scratch and ignored probe bundles when they are no longer
needed. [Motion review and measured costs](performance/hed_cycles_motion_20261220.md)

## December 20 native Jupyter Cycles Movie at 24 fps

`qualification/pre-1.0/2026-12-20-hed-cycles-jupyter-24fps/` contains the
Studio MP4, the kernel and browser observations for both rates, the
render and decoder receipts, and the focused test verdict from `881209d9`. Reuse the
[original MSV](#december-20-hed-cycles-movie), the [72-sample sequence](#december-20-hed-cycles-at-24-fps)
and the same Blender and FFmpeg executables. Regenerate the `.blend`
projects under a task-owned work directory.

In the notebook, configure the 24 fps profile with `prepared24` pointing to
the new projects. The previously configured 2 fps profile remains available.
`workers=2` opts into two four-thread Blender processes. Omitting `workers`
selects one process. The work directory uses a separate film cache for each
prepared profile.

```python
view.movie.configure_prepared_cycles(
    prepared24, session_path=source, blender_executable=blender,
    work_dir=work / "films", fps=24, workers=2,
)
view
```

In Movie → Export, choose **Blender Cycles · 24 fps** and set an MP4 path
on the Python host. The Python equivalent is
`await view.movie.export_prepared_cycles_async(work / "HED24.mp4", fps=24)`.
Editing the timeline retires both prepared options. Rebuild and reconfigure
the projects for the edited Movie.

From the repository root, the guard uses both prepared directories if
both are supplied. Use the [2 fps test environment](#december-20-prepared-cycles-movie-in-jupyter)
with the exact widget runtime built from source and the pinned encoder.

```bash
MOLSYSVIEWER_RENDERING_DATA="$data" \
MOLSYSVIEWER_CYCLES_MOVIE_PREPARED="$work/prepared" \
MOLSYSVIEWER_CYCLES_MOVIE_PREPARED_24="$work/prepared24" \
MOLSYSVIEWER_181L_BLENDER="$MSV_BLENDER_EXE" \
PW_CHROMIUM_BIN=/usr/bin/google-chrome \
python -B -m pytest --receptor=llm tests/test_movie_studio.py::test_live_jupyter_prepared_cycles_movie
```

## December 20 linked Cycles Movie and GPU

`qualification/pre-1.0/2026-12-20-hed-cycles-linked-preview/` retains the
surface variant of the six-frame Movie, the Mol* GLB draws, the prepared
projects, the composed sequence and MP4, and the Jupyter and GPU receipts
from `15def45bbc7500c6dcbc68a6da43717098763342`. The archive's
`receipts/producer.json` identifies the Blender and encoder binaries,
widget runtime, benchmark code and native wgpu library.
[Measured scope](performance/hed_cycles_preview_and_webgpu_20261220.md)

Use the [pinned encoder environment](#december-20-181l-cycles-movie) and
verified Blender executable. Copy the prepared projects to task-owned
scratch for the deliberate changed-project test below. Normal notebook
use can read prepared projects directly from the shared directory.

```bash
study="$data/qualification/pre-1.0/2026-12-20-hed-cycles-linked-preview"
(cd "$study" && sha256sum -c SHA256SUMS)
cp -R --reflink=auto "$study/prepared" "$work/prepared"
MOLSYSVIEWER_RENDERING_DATA="$data" \
MOLSYSVIEWER_CYCLES_MOVIE_STUDY="$study" \
MOLSYSVIEWER_CYCLES_MOVIE_PREPARED="$work/prepared" \
MOLSYSVIEWER_CYCLES_MOVIE_EXTENDED=1 \
MOLSYSVIEWER_181L_BLENDER="$MSV_BLENDER_EXE" \
PW_CHROMIUM_BIN=/usr/bin/google-chrome \
python -B tests/_jupyter_live_capture.py --profile cycles-movie --output "$work/jupyter"
python -B -m devtools.benchmarks.rendering_hed_cycles_worker_lifetime \
    "$MSV_BLENDER_EXE" "$study/prepared" "$work/lifetime"
```

For the physical 181L comparison, run from the checkout root in an isolated
environment with wgpu 0.31.0. The windowless NVIDIA runner used its Vulkan
ICD and Chrome's ANGLE/EGL path. Verify the wall and HP35 input manifests
before running and retain the actual adapter and renderer from each receipt.

```bash
base="$data/qualification/pre-1.0"
WGPU_BACKEND_TYPE=Vulkan VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.json \
python -B -m devtools.benchmarks.rendering_181l_webgpu \
    "$base/2026-12-20-181l-wall-transfer-egl" "$work/gpu" --scale "$base/2026-12-11-scale/fixtures"
EGL_PLATFORM=surfaceless VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.json \
node molsysviewer/js/tests/perf/181l-webgpu.mjs "$work/gpu"
```

## December 21 181L linked Cycles and offscreen

`qualification/pre-1.0/2026-12-21-181l-linked-cycles-offscreen/` contains the
common offscreen geometry and Blender project, the four-sample-count
comparison matrix and PNGs, and the live Jupyter and physical Chrome
receipts from `2ef6f788d5d6f2a74dc1e8485ce288c2cc7e14ed`. Verify its
`SHA256SUMS` before using any artifact. The producer
receipt identifies the source revision, test environment, renderer
binaries and frozen inputs.
[Results](performance/181l_linked_cycles_and_offscreen_20261221.md)

In a notebook, configure the [prepared still](#december-20-native-jupyter-cycles),
display the view and then display the comparison widget.

```python
from IPython.display import display

display(view)
preview = view.export.open_linked_cycles_preview(reuse_worker=True)
display(preview.widget)
```

The receiver uses two independently displayed views and deliberately
closes their kernel WebSocket with Blender in flight.

```bash
MOLSYSVIEWER_RENDERING_DATA="$data" MOLSYSVIEWER_181L_BLENDER="$MSV_BLENDER_EXE" \
PW_CHROMIUM_BIN=/usr/bin/google-chrome \
python -B tests/_jupyter_live_capture.py --profile cycles-linked --output "$work/linked"
```

For the GPU route, use the [native comparison recipe](#december-20-linked-cycles-movie-and-gpu)
to produce the GPU input and native reference. Pass the HP35 fixture
directory as the third CLI argument to exercise browser-side trajectory
transport too.

```bash
base="$data/qualification/pre-1.0"
EGL_PLATFORM=surfaceless VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.json \
node molsysviewer/js/tests/perf/181l-webgpu.mjs "$work/gpu" "$base/2026-12-11-scale/fixtures"
```

For the matched still, use the saved `common` directory or reproduce it
with Blender in background mode using the original editable project and
`devtools/benchmarks/blender_181l_offscreen.py -- prepare <output>`.
Set `ospray` to the verified OSPRay 3.2.0 x86_64 distribution and
`gpu_uuid` to a free physical OptiX device.

```bash
study="$base/2026-12-21-181l-linked-cycles-offscreen"
g++ -std=c++17 -O2 -I"$ospray/include" -L"$ospray/lib" -Wl,-rpath,"$ospray/lib" \
    devtools/benchmarks/rendering_181l_ospray.cpp -lospray -o "$work/ospray-181l"
python -B -m devtools.benchmarks.rendering_181l_offscreen \
    "$MSV_BLENDER_EXE" "$study/common" "$work/ospray-181l" "$ospray/lib" "$gpu_uuid" "$work/offscreen"
```

## December 21 approved Cycles and publication rendering

`qualification/pre-1.0/2026-12-21-approved-cycles-publication/` contains
the approved 181L PNG, the two physical Jupyter receipts, all 30
publication-scale comparison images and their timings, and the full
181L browser evidence. The producer is
`02fb4475b2a9b883bbbe09a169c9e409105f8fc7`. Its manifest identifies the
consumed project, native GLB, renderer binaries and frozen kernel imports.
[Results](performance/181l_approved_cycles_and_publication_gpu_20261221.md)

The linked receiver accepts the exact Blender binary and rendering data
root described in the [live controls](#december-21-181l-linked-cycles-and-offscreen).
Select `1TCD` for the two-section TcTIM case. The physical profile uses
headless Chromium with ANGLE/EGL. Leave the desktop acceptance checks
for a visible Qt host.

```bash
export MOLSYSVIEWER_RENDERING_DATA="$data" MOLSYSVIEWER_181L_BLENDER="$MSV_BLENDER_EXE"
export PW_CHROMIUM_BIN=/usr/bin/google-chrome MOLSYSVIEWER_LINKED_PHYSICAL_GPU=1 EGL_PLATFORM=surfaceless
python -B tests/_jupyter_live_capture.py --profile cycles-linked --output "$work/approved"
MOLSYSVIEWER_LINKED_TEST_CASE=1TCD \
    python -B tests/_jupyter_live_capture.py --profile cycles-linked --output "$work/tctim"
```

Regenerate the browser fixture from the [frozen native wall-transfer inputs](#december-20-181l-wall-transfer)
and compare all native renderables. The CPU ray pass receives the two
screen readbacks and checks source triangle identity independently.

```bash
base="$data/qualification/pre-1.0"
wall="$base/2026-12-20-181l-wall-transfer-egl"
python -B -m devtools.benchmarks.rendering_181l_scene_gpu "$wall" "$work/browser"
EGL_PLATFORM=surfaceless node molsysviewer/js/tests/perf/181l-scene-gpu.mjs "$work/browser"
python -B -m devtools.benchmarks.rendering_181l_scene_gpu "$wall" "$work/browser" --check
```

Use the [shared offscreen recipe](#december-21-181l-linked-cycles-and-offscreen)
to prepare the original editable project for the 1600 × 1200 matrix.
Add the dimensions to the Blender preparation command and pass the
repeated counts to the Python receiver.

```bash
mkdir "$work/common1600"
"$MSV_BLENDER_EXE" --background --factory-startup --disable-autoexec --offline-mode --threads 2 \
    --python-exit-code 71 "$base/2026-12-20-181l-editable-blender/181L.blend" \
    --python devtools/benchmarks/blender_181l_offscreen.py -- prepare "$work/common1600" 1600 1200
python -B -m devtools.benchmarks.rendering_181l_offscreen "$MSV_BLENDER_EXE" "$work/common1600" \
    "$work/ospray-181l" "$ospray/lib" "$gpu_uuid" "$work/offscreen1600" --samples 4 16 32 --repeats 3 --reference 64
```

## December 21 native Mol* and approved figures

`qualification/pre-1.0/2026-12-21-native-molstar-and-approved-figures/`
contains 87 checksummed files. `native/` holds the independent Mol* 6
source-build receipt and browser bundle, the derived 181L PDB and separate
Vulkan and compatibility comparisons. `pentalanine/` holds the MSV,
three editable projects, native inspections and render receipts.
`figure/` holds the approved publication PNG, sibling MSV, overlay and
reproduced Cycles film. `installed/` holds the exact local MolSysViewer
wheel and the Jupyter receipts. The
[results](performance/native_molstar_and_approved_figures_20261221.md)
identify the experimental revisions and limitations.

Use the checked native bundle, the recorded PDB and the installed Chrome
from the receipt. The second browser route deliberately returns a failure
status if its picking assertion fails. Its actual image and recovery
evidence is written before this verdict.

```bash
qualified="$data/qualification/pre-1.0/2026-12-21-native-molstar-and-approved-figures"
(cd "$qualified" && sha256sum -c SHA256SUMS)
mkdir -p "$work/vulkan" "$work/compatibility"
EGL_PLATFORM=surfaceless node molsysviewer/js/tests/perf/181l-molstar-backends.mjs \
    "$qualified/native/provider" "$qualified/native/181L.pdb" "$work/vulkan" vulkan
EGL_PLATFORM=surfaceless node molsysviewer/js/tests/perf/181l-molstar-backends.mjs \
    "$qualified/native/provider" "$qualified/native/181L.pdb" "$work/compatibility" compatibility
python -B -m devtools.benchmarks.rendering_pentalanine_cycles "$qualified/pentalanine"
python -B -m devtools.benchmarks.rendering_181l_approved_figure receive "$qualified/figure"
```

With Blender, the pentalanine producer accepts `--blender "$MSV_BLENDER_EXE"`
and a new destination. The 181L receiver accepts the following independent
render from the recovered MSV. The sibling PNG and MSV must travel together.

```bash
project="$data/qualification/pre-1.0/2026-12-20-181l-editable-blender/181L.blend"
python -B -m devtools.benchmarks.rendering_181l_approved_figure replay \
    "$qualified/figure" "$project" "$MSV_BLENDER_EXE" "$work/181L-reproduced.png"
```

## December 21 rendering follow-up

`qualification/pre-1.0/2026-12-21-rendering-followup/` contains 80
checksummed files. The native directories hold the before-and-after
camera and image receipts for both WebGPU routes. The archive also
retains the reduced WGSL compilation results, the nonconsecutive
pentalanine picks and fallback, the 96-sample 181L figure and the
installed Qt and Jupyter receipts. It reuses the independent Mol* 6
bundle and science inputs from the
[earlier native comparison](#december-21-native-molstar-and-approved-figures).
[Results and review](performance/rendering_followup_20261221.md)

Verify the two manifests before running the probes on the recorded GPU
and browser. The compatibility shader cases use a browser and the
physical adapter with no Mol* inputs.

```bash
base="$data/qualification/pre-1.0"
prior="$base/2026-12-21-native-molstar-and-approved-figures"
follow="$base/2026-12-21-rendering-followup"
(cd "$prior" && sha256sum -c SHA256SUMS)
(cd "$follow" && sha256sum -c SHA256SUMS)
mkdir -p "$work/vulkan-surface" "$work/compatibility-surface"
for lane in vulkan compatibility; do
    EGL_PLATFORM=surfaceless node molsysviewer/js/tests/perf/181l-molstar-backends.mjs \
        "$prior/native/provider" "$prior/native/181L.pdb" "$work/$lane-surface" "$lane" surface
done
EGL_PLATFORM=surfaceless node molsysviewer/js/tests/perf/molstar-compatibility-shaders.mjs \
    "$work/compatibility-shaders.json"
EGL_PLATFORM=surfaceless node molsysviewer/js/tests/perf/molstar-trajectory-fallback.mjs \
    "$prior/native/provider" "$prior/pentalanine/source.json" "$work/trajectory.json"
python -B -m devtools.benchmarks.rendering_181l_approved_figure receive "$follow/181L-proof"
```

To reproduce the refined molecular film from the original approval, use
the same Blender executable and prepared scene. Supply the recorded
approval and new film to the same figure composition control.

```bash
project="$base/2026-12-20-181l-editable-blender/181L.blend"
python -B -m devtools.benchmarks.rendering_181l_approved_figure replay \
    "$prior/figure" "$project" "$MSV_BLENDER_EXE" "$work/181L-96.png" --samples 96 --denoise
python -B -m devtools.benchmarks.rendering_181l_approved_figure build \
    "$data" "$follow/181L-proof/refinement.json" "$work/181L-96.png" "$work/181L-proof"
```

The [native Qt instructions](standalone_supported_environment.md#linked-cycles-preview-in-native-qt)
select the same installed wheel for visible-window receiving. Its
offscreen receipt preserves the native drag, atom click, cancelled
worker and reopened prepared scene.

## December 21 Studio publication and Mol* compatibility

`qualification/pre-1.0/2026-12-21-publication-pilot/` retains the Studio
proofs and replay inputs, the reordered pentalanine receipt and editable
projects, the Mol* provider experiment and the two desktop preflights.
`native/provider.json` identifies both Mol* builds and compares the
native image pairs. The `studio/image-check.json` record identifies the
original 181L and TcTIM sources, the plot crop and its print-size math.
[Results](performance/publication_pilot_20261221.md)

Use `ad22dd61` for the original browser-only composition replay. Use
the [Python-backed replay below](#december-21-publication-api-and-matched-surface)
from the current checkout.

```bash
base="$data/qualification/pre-1.0"
pilot="$base/2026-12-21-publication-pilot"
prior="$base/2026-12-21-native-molstar-and-approved-figures"
follow="$base/2026-12-21-rendering-followup"
tctim="$base/2026-12-20-tctim-illustration-egl"
for entry in "$pilot" "$prior" "$follow" "$tctim"; do
    (cd "$entry" && sha256sum -c SHA256SUMS) || exit
done
mkdir -p "$work/proof-input" "$work/studio"
cp "$pilot/studio/inputs/"{messages.json,TcTIM-plot.png} "$work/proof-input/"
cp "$follow/181L-proof/cycles.png" "$work/proof-input/181L-film.png"
cp "$follow/181L-proof/overlay.png" "$work/proof-input/181L-overlay.png"
cp "$tctim/primary/images/baseline.png" "$work/proof-input/TcTIM-film.png"
(cd molsysviewer/js && npm run build:harness)
node molsysviewer/js/tests/perf/studio-publication-proof.mjs "$work/proof-input" "$work/studio"
python -B -m devtools.benchmarks.rendering_pentalanine_cycles "$work/pentalanine" \
    --blender "$MSV_BLENDER_EXE" --session "$prior/pentalanine/pentalanine.msv" --frames 0 8 3
```

Use a fresh Mol* checkout in scratch, Node 24 and pnpm 12.15.0 for the two
compatibility builds. Run the first build on `1e6fa68aaaf1c21d86a60fe18ef029024cadf560`
and repeat the build after applying the isolated `provider.patch`. The
first 181L probe is expected to fail and record diagnostics. The experiment
records the retained Asp10 O pick, six distinct frames and automatic fallback.

```bash
mkdir -p "$work/upstream" "$work/experiment"
(cd "$molstar_source" && corepack pnpm --filter @molstar/viewer-v5... \
    --filter @molstar/workspace install --frozen-lockfile --ignore-scripts \
    && node scripts/esbuild/app.mjs apps/viewer --prd)
EGL_PLATFORM=surfaceless node molsysviewer/js/tests/perf/molstar-compatibility-shaders.mjs "$work/shaders.json"
EGL_PLATFORM=surfaceless node molsysviewer/js/tests/perf/181l-molstar-backends.mjs \
    "$molstar_source/apps/viewer/build" "$prior/native/181L.pdb" "$work/upstream" compatibility \
    || test -s "$work/upstream/molstar-compatibility.json"
git -C "$molstar_source" apply "$pilot/native/experiment/provider.patch"
(cd "$molstar_source" && node scripts/esbuild/app.mjs apps/viewer --prd)
EGL_PLATFORM=surfaceless node molsysviewer/js/tests/perf/181l-molstar-backends.mjs \
    "$molstar_source/apps/viewer/build" "$prior/native/181L.pdb" "$work/experiment" compatibility
```

For the visible Vulkan control, return to the previously frozen provider
used for the headless Vulkan comparison. Use a physical graphical seat
with its display variables. Retain the screenshot pair, native pick,
and device-change receipt. Run the
[installed Qt exercise](standalone_supported_environment.md#linked-cycles-preview-in-native-qt)
on the same graphical seat.

```bash
mkdir -p "$work/vulkan-visible"
MSV_MOLSTAR_VISIBLE=1 node molsysviewer/js/tests/perf/181l-molstar-backends.mjs \
    "$prior/native/provider" "$prior/native/181L.pdb" "$work/vulkan-visible" vulkan
```

## December 21 publication API and matched surface

`qualification/pre-1.0/2026-12-21-publication-api/` retains the Python-backed
Studio outputs, the extracted PDF text witnesses and physical size, the
isolated Mol* surface comparisons and both visible preflights. The
payloads reuse earlier shared films and the verified editable TcTIM plot.
[Results](performance/publication_api_20261221.md)

```bash
base="$data/qualification/pre-1.0"
api="$base/2026-12-21-publication-api"
pilot="$base/2026-12-21-publication-pilot"
follow="$base/2026-12-21-rendering-followup"
tctim="$base/2026-12-20-tctim-illustration-egl"
vector="$base/2026-12-20-tctim-blender"
for entry in "$api" "$pilot" "$follow" "$tctim" "$vector"; do
    (cd "$entry" && sha256sum -c SHA256SUMS) || exit
done
mkdir -p "$work/proof-input" "$work/studio"
cp "$pilot/studio/inputs/messages.json" "$work/proof-input/"
cp "$follow/181L-proof/cycles.png" "$work/proof-input/181L-film.png"
cp "$follow/181L-proof/overlay.png" "$work/proof-input/181L-overlay.png"
cp "$tctim/primary/images/baseline.png" "$work/proof-input/TcTIM-film.png"
cp "$vector/packet/plot.svg" "$work/proof-input/TcTIM-plot.svg"
(cd molsysviewer/js && npm run build:harness)
node molsysviewer/js/tests/perf/studio-publication-proof.mjs "$work/proof-input" "$work/studio" "$(command -v python)"
```

Rebuild the [isolated compatibility provider](#december-21-studio-publication-and-mol-compatibility)
and run the matched mesh control with that bundle. Use the ordinary
`surface` scenario to inspect the default automatic extraction route.
It reports unequal object lists in the retained run. Keep the matched
and default receipts together.

```bash
prior="$base/2026-12-21-native-molstar-and-approved-figures"
mkdir -p "$work/surface-cpu"
EGL_PLATFORM=surfaceless node molsysviewer/js/tests/perf/181l-molstar-backends.mjs \
    "$molstar_source/apps/viewer/build" "$prior/native/181L.pdb" "$work/surface-cpu" compatibility surface-cpu
```

## December 21 installed publication and animated section

`qualification/pre-1.0/2026-12-21-installed-publication-and-movie-section/`
holds the installed publication wheel and receipts, and one copy of the
verified Movie sequence. The accompanying hashes bind the software,
figures, three-second MP4 and six pairs of bare and composed PNGs.
[Movie results](performance/181l_section_movie_20261221.md)

### Installed notebook replay

Run on Linux with Python 3.14 and the recorded MolSysMT provider. In a
new scratch directory install the retained MolSysViewer wheel without
altering the development prefix. `PATH` must expose `rsvg-convert` and the
selected Python interpreter. The replay compares against the earlier
publication archive for all generated downloads. It records the actual
kernel imports and reconstructs TcTIM from the downloaded JSON recipe.
The current guard also checks that the third widget draws all 3,983
atoms and downloads the same PDF from Studio.

```bash
base="$MOLSYSVIEWER_RENDERING_DATA/qualification/pre-1.0"
study="$base/2026-12-21-installed-publication-and-movie-section"
wheel="$study/installed/molsysviewer-0.26.0+176.gf7dd09cf-py3-none-any.whl"
(cd "$study" && sha256sum -c SHA256SUMS)
python -B -m pip install --no-deps --target "$work/publication-installed" "$wheel"
(
    cd "$work"
    PYTHONPATH="$work/publication-installed" python -B "$checkout/tests/_jupyter_publication.py" \
        "$wheel" "$work/publication-installed" f7dd09cfe0d7fc4d6b1321d268187792f497416d "$work/wheel.json"
    MOLSYSVIEWER_PUBLICATION_WHEEL_RECEIPT="$work/wheel.json" \
        python -B -m pytest --receptor=llm -p no:cacheprovider \
        "$checkout/tests/test_jupyter_live_capture.py::test_live_jupyter_publication_from_wheel"
)
```

### Section Movie replay

Use the recorded Blender 4.5.17 executable and `imageio-ffmpeg` 0.6.0.
The third frame interruption returns exit 75. The original plan resumes
in the same directory. The control without `--animate-section` is a
different plan and must be refused there.

```bash
bench=devtools.benchmarks.rendering_181l_cycles_movie
code=0
python -B -m "$bench" "$MOLSYSVIEWER_RENDERING_DATA" "$MSV_BLENDER_EXE" "$work/resumed" \
    --animate-section --interrupt-at 2 || code=$?
test "$code" -eq 75 || exit 1
python -B -m "$bench" "$MOLSYSVIEWER_RENDERING_DATA" "$MSV_BLENDER_EXE" "$work/resumed" --animate-section
python -B -m "$bench" "$MOLSYSVIEWER_RENDERING_DATA" "$MSV_BLENDER_EXE" "$work/continuous" --animate-section
diff -qr "$work/resumed/frames" "$work/continuous/frames"
cmp "$work/resumed/181L-cycles.mp4" "$work/continuous/181L-cycles.mp4"
```

## December 21 saved Movie section and third widget

`qualification/pre-1.0/2026-12-21-saved-movie-section-and-third-widget/`
records the source-qualified Movie and the installed publication regression.
The retained Movie MSV carries a `section.point` track. The native receipt
compares the plane's position, normal and inversion from nine Chromium
draws with the six Cycles inputs. The separate Studio receipt covers
key creation, editing, ten native seeks, export and session recovery in
Jupyter with the source checkout. The producer logs record the
interrupted, resumed, continuous and changed-plan runs. The new MP4 is retained.
`origins.json` binds the generating runtime and references the original
archive for the twelve identical PNGs and the identical TcTIM PDF.

Verify `SHA256SUMS` before using the evidence. For Cycles use the
[same verified executable and encoder](#section-movie-replay) and
repeat those commands with the current code and a fresh work directory.
The offline comparison can be regenerated from the retained MSV without
Blender. Use the exact source runtime recorded in `origins.json`.

```bash
base="$MOLSYSVIEWER_RENDERING_DATA/qualification/pre-1.0"
study="$base/2026-12-21-saved-movie-section-and-third-widget"
(cd "$study" && sha256sum -c SHA256SUMS)
mkdir "$work/cycles-resumed"
cp "$study/movie/plan.json" "$work/cycles-resumed/"
python -B - "$study/movie/movie.msv" "$work/181L-section.html" <<'PY'
import asyncio
import sys
import molsysviewer as msv

with msv.load_session(sys.argv[1]) as view:
    asyncio.run(view.movie.export_async(sys.argv[2], width_px=960, height_px=680))
PY
PW_CHROMIUM_BIN=/usr/bin/google-chrome \
    node "$study/movie/receive_sections.mjs" "$checkout" "$work"
```

Repeat the [installed notebook replay](#installed-notebook-replay)
with the verified archived wheel. The test compares three PDFs in memory
and leaves only one retained copy in the existing publication archive.

## December 21 official Mol* provider and two TcTIM cuts

`qualification/pre-1.0/2026-12-21-molstar-provider-and-tctim-movie/`
holds the stock and experimental Mol* receipts, selected native captures,
the TcTIM Movie MSV, six Cycles renders, and the native clip and camera
observations. Verify `SHA256SUMS`. The package, source and consumed
runtime digests are in `origins.json`.

For Mol*, follow the [isolated provider replay](#december-21-studio-publication-and-mol-compatibility)
with official commit `51e60324c52c8fddf0c14c9478e968078e8dfe81`. Verify
the original 181L input and archived patch in their respective manifests.
Run the stock `compatibility` probe, then apply the archived patch and
run the `compatibility` and `compatibility surface-cpu` probes. The stock
run retains its expected native pick failure. The released packages
were inspected from the npm tarballs recorded in `origins.json`.
[Provider check](performance/publication_api_20261221.md#maintained-provider-check)

For TcTIM, use the [verified Blender 4.5.17 executable](#december-20-editable-tctim-and-studio-cycles)
and Linux with Python 3.14. The benchmark verifies the original project
and MSV through their existing inventories, then creates a fresh output
directory. Chromium receives the HTML from the reopened Movie and
compares its native planes with the acknowledged Cycles inputs.

```bash
base="$MOLSYSVIEWER_RENDERING_DATA/qualification/pre-1.0"
study="$base/2026-12-21-molstar-provider-and-tctim-movie"
(cd "$study" && sha256sum -c SHA256SUMS)
python -B -m devtools.benchmarks.rendering_tctim_section_movie \
    "$MOLSYSVIEWER_RENDERING_DATA" "$MSV_BLENDER_EXE" "$work/tctim"
EGL_PLATFORM=surfaceless PW_CHROMIUM_BIN=/usr/bin/google-chrome \
    node molsysviewer/js/tests/perf/tctim-movie-sections.mjs "$work/tctim"
```

## December 21 Movie section orientation

`qualification/pre-1.0/2026-12-21-movie-section-orientation/` keeps
the rotating 181L and TcTIM Movie MSVs, frame inputs, Cycles receipts,
Mol* observations and the Jupyter editor receipt. The 181L MP4 is retained.
`origins.json` binds the runtime and lists unchanged images that can
be read from the [181L translation](#december-21-installed-publication-and-animated-section)
and [TcTIM translation](#december-21-official-mol-provider-and-two-tctim-cuts)
archives. Verify each manifest before using its files.

For 181L, repeat the [section Movie replay](#section-movie-replay) with
`--rotate-section` in place of `--animate-section`. The interrupted run
must return exit 75. The same plan reuses two finished frames and
reproduces the uninterrupted PNG sequence and MP4. Export the recovered
MSV and run the [offline comparison](#december-21-saved-movie-section-and-third-widget)
against the new `plan.json`. For TcTIM, repeat the
[two-cut replay](#december-21-official-mol-provider-and-two-tctim-cuts)
with `--rotate-sections`. The browser compares the two signed normals,
anchors and retained sides with the Cycles receipts.

In `MolI_dev@3.14`, run the current source Jupyter guard with the matching
runtime bundle. It verifies the creation and editing of the signed normal
in Studio, ten native previews, popup playback, export and MSV recovery.

```bash
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm \
    tests/test_movie_studio.py::test_live_jupyter_movie_authoring
```

## December 21 pentalanine Cycles Movie

`qualification/pre-1.0/2026-12-21-pentalanine-cycles-movie/` holds the
Movie MSV, H.264 video, the three annotated reference images and receipts
for the Cycles, Mol* and FFmpeg runs. Check `SHA256SUMS` and
`origins.json`. Byte-identical transparent Cycles films point to the
original prepared archive. The original three conformer projects and
source packet are read in place.

Use Blender 4.5.17 and the [same pinned encoder](#december-20-181l-cycles-movie)
in a disposable environment. The
[receiver](../devtools/benchmarks/rendering_pentalanine_movie.py) binds
the prepared projects to the reopened Movie samples. It checks the
decoded molecule and caption before publishing the MP4. The order and
scientific identity of every decoded sample are recorded in `video.json`.

```bash
base="$MOLSYSVIEWER_RENDERING_DATA/qualification/pre-1.0"
study="$base/2026-12-21-pentalanine-cycles-movie"
(cd "$study" && sha256sum -c SHA256SUMS)
bench=devtools.benchmarks.rendering_pentalanine_movie
python -B -m "$bench" "$MOLSYSVIEWER_RENDERING_DATA" "$MSV_BLENDER_EXE" "$work/resumed" --stop-after 1
mkdir "$work/continuous"
cp "$work/resumed/movie.msv" "$work/continuous/movie.msv"
python -B -m "$bench" "$MOLSYSVIEWER_RENDERING_DATA" "$MSV_BLENDER_EXE" "$work/resumed"
python -B -m "$bench" "$MOLSYSVIEWER_RENDERING_DATA" "$MSV_BLENDER_EXE" "$work/continuous"
cmp "$work/resumed/pentalanine-cycles.mp4" "$work/continuous/pentalanine-cycles.mp4"
packet="$base/2026-12-21-native-molstar-and-approved-figures/pentalanine/source.json"
EGL_PLATFORM=surfaceless PW_CHROMIUM_BIN=/usr/bin/google-chrome \
    node molsysviewer/js/tests/perf/pentalanine-movie.mjs "$work/resumed" "$packet"
```

Use the same saved MSV for both passes. A fresh save has a different archive
digest even when its Movie recipe and coordinates are equal. The digest is
part of the MP4 manifest.

## December 21 visible 181L on Nauta

`qualification/pre-1.0/2026-12-21-nauta-181l-desktop/` holds the installed
wheel pair, the Qt provenance and images, and the Chrome screenshots and
viewport readbacks from both visible adapter trials. The live Playwright
probe and the exact Mol* build are the ones used for the
[earlier Vulkan comparison](#december-21-studio-publication-and-mol-compatibility).
[Results](performance/181l_nauta_desktop_20261221.md)

Verify `SHA256SUMS` before staging the files. For Qt, install the two
wheels with `pip install --no-index --no-deps --target "$installed"` in a
disposable workspace with the recorded dependencies. Use the prepared
181L session and project with Blender 4.5.17 as in the
[installed Qt recipe](standalone_supported_environment.md#linked-cycles-preview-in-native-qt).
Use the active graphical seat's display variables. The first run used
`QT_QPA_PLATFORM=xcb`. The retained `qt/receive-qt.py` also verifies the
members of the two wheels in the same process as the Qt probe. Stage
the script alongside `_qt_linked_cycles.py` from `076fb2e0`, and run it
from the directory containing `wheels/` and `installed/` with
`PYTHONPATH="$installed"`.

For the second Chrome trial, set `PW_CHROMIUM_BIN` to a wrapper that
executes the same Chrome with `--ozone-platform=wayland` before passing
through the probe's arguments. Use the real display environment and
the GPU's PCI vendor and device ID. Verify the adapter in the JSON
receipt after the run.

```bash
prior="$data/qualification/pre-1.0/2026-12-21-native-molstar-and-approved-figures"
mkdir "$work/vulkan-pascal"
MESA_VK_DEVICE_SELECT='10de:1b80!' MSV_MOLSTAR_VISIBLE=1 \
    node molsysviewer/js/tests/perf/181l-molstar-backends.mjs \
    "$prior/native/provider" "$prior/native/181L.pdb" "$work/vulkan-pascal" vulkan
```

## December 21 installed Jupyter recovery and Movie

`qualification/pre-1.0/2026-12-21-installed-jupyter-recovery-movie/`
contains the verified imports, cycle ledger, capture and decoder
receipts, plus the saved Movie and its media. Verify `SHA256SUMS`
before using the evidence. `pair.json` points to the original wheels
in shared data.

The Ixtlilton replay uses the [two Nauta desktop wheels](#december-21-visible-181l-on-nauta).
The MolSysViewer test tree is `076fb2e0`. The MolSysMT observer and
scientific launcher are from the
[reviewed receiver revision](https://git.uibcdf.org/MolI/molsysmt/src/commit/8f4fab9830828da93b0d611d2a4684c9b7e18dbb).
The isolated reader and Jupyter kernels import the two installed wheels.
The browser profiles used JupyterLab 4.6.6, Python 3.14.10, Chrome
159.0.8154.58 with SwiftShader and Node 24.22.3.

The isolated reader verified all eight archived 181L figures and their
scientific witnesses. The four reader fingerprints differed from the
original producers. The live scientific receiver completed all 30
cycles on one kernel in 31.4 minutes. Each reopened pentalanine session
preserved 5,000 structures, the measured distances, the hydrogen-bond
observations and the selected structure. After each cycle the 1TCD
witness remained unchanged. The retired browser objects became
collectible in the two explicit collection passes, and Python retained
zero closed views. Kernel RSS ranged from 512.5 to 519.4 MiB. The
installed observer verified 1,143 modules at startup and 1,982 after
the last recovery. Offline verification matched 2,009 distinct files
across all 37 archived import snapshots to the two wheel archives.

The PNG profile completed 30 cancellation/retry pairs with 60 replies.
The independent canvas stayed usable during the held readback. The
detached Studio panel recovered after the competing Movie export and
downloaded its PNG on retry. Both control PNGs and both Movie samples
at 0 and 250 ms had the same decoded RGBA digests as the
[December 16 run](#december-16-installed-rendering).

The work-file profile independently reopened six stationary captures
and eight captures during playback. Four stationary cases used Studio.
The saved files preserved the source identity and coordinates. Timeout
and cancellation left no late writes. The receiver kept the original
capture deadlines and observed fresh draws on the retries.

The lysozyme/HED Movie passed authoring, session recovery and offline
HTML playback. The live receiver checked nine rendered scenes and
closed both original and restored views. The PNG archive, MP4 and WebM
each contained six verified samples at 1280 × 720 and 2 fps. Their
decoded images agreed with the reference and playback made no new
scientific calculations. The encoder and per-frame comparisons are in
`movie-story-media.json`.

Use a disposable Python 3.14 environment with the two verified wheels
and the recorded support packages, including `mmcif` 1.1.1. Expose the
`anywidget` and
`@jupyter-widgets/jupyterlab-manager` extensions as in the
[earlier installed notebook replay](#december-11-installed-jupyter-and-documentation-checks).
Use the JupyterLab application directory from `MolI_dev@3.14`.
Make the locked JS dependencies available to the copied MolSysViewer tree
and run `npm run build:harness` in its `molsysviewer/js` directory.
Set `MOLSYSVIEWER_ROOT` to that tree
and `MOLSYSVIEWER_INSTALLED_PAIR_RECEIPT` to the verified `pair.json`. The
scientific launcher checks both wheel records in the actual kernel on
startup and on every recovery.

```bash
guard="$receiver/tests/molsysviewer_molsysmt/jupyter_receiving_guard.py"
"$python" -I -B -m pytest --import-mode=prepend --receptor=llm \
    -p no:cacheprovider --basetemp "$work/recovery" \
    "$guard::test_actual_jupyter_prolonged_memory_campaign"
```

For the short native browser profiles, apply the retained
`observer-overlay.patch` to the disposable test tree. It installs the
passive observer using `work`, `G` (the directory containing
`installed_jupyter_inputs.py`) and `PAIR` (the path to `pair.json`).
Copy `host-observe.py.txt` to `$work/host-observe.py`.
Set `PW_CHROMIUM_BIN` and `MOLSYSVIEWER_NODE` to the recorded executables.
Make the pinned
[FFmpeg package](#december-20-181l-cycles-movie) visible to the isolated
interpreter for the `movie-story` profile.

```bash
for profile in png full movie-story; do
    "$python" -I -B "$MOLSYSVIEWER_ROOT/tests/_jupyter_live_capture.py" \
        --profile "$profile" --node "$MOLSYSVIEWER_NODE" --output "$work/$profile"
done
```

## December 21 isolated Mol* readback control

`qualification/pre-1.0/2026-12-21-molstar-readback-control/` contains
the instrumentation and its receipt. The frozen 181L scene and Mol*
`3e4c9b42` bundle are the same as in the
[Nauta comparison](#december-21-visible-181l-on-nauta).

On Ixtlilton, Chrome 159.0.8154.58 in headless WebGL2 with SwiftShader
produced 477,204 opaque pixels at each point from render-target
readback to `ImageData` and decoded PNG. Foreground coverage was
205,417 pixels with multisampling and 202,027 without it. Within
each trial the counts stayed equal through the three capture steps.
The archived Nauta readbacks were fully transparent in both WebGL2 and
WebGPU. Retain the three measurements for the next trial on a stable
physical desktop to identify the first stage that returns empty data.

Verify the receipt and the frozen provider inputs before reuse.
Patch only the disposable copy of the probe.

```bash
probe=molsysviewer/js/tests/perf/181l-molstar-backends.mjs
git show "470da1e1:$probe" > "$work/readback.mjs"
patch "$work/readback.mjs" < "$study/readback.patch"
ln -s "$PWD/molsysviewer/js/node_modules" "$work/node_modules"
MSV_MOLSTAR_VISIBLE=0 node "$work/readback.mjs" \
    "$prior/native/provider" "$prior/native/181L.pdb" "$work" core
```

## December 21 visible Vulkan on Ixtlilton

`qualification/pre-1.0/2026-12-21-ixtlilton-visible-vulkan/` holds
the Xorg configuration, PCI selection, browser captures, PNG readbacks
and instrumented results. Verify `SHA256SUMS` before replay. The monitor
ran at 1920 × 1080 and 60 Hz on the RTX 2080 Ti at `0000:03:00.0`.
Diego confirmed that 181L appeared on the monitor.

With the frozen Mol* `3e4c9b42` and Chrome `159.0.8154.58`, the
visible Vulkan probe passed on the physical Xorg display. The 181L
baseline had 98.2% foreground overlap between display and readback
in WebGL2 and 97.9% in WebGPU. After explicit device loss, automatic
WebGL2 recovery retained all eight Asp10 residue atoms and dropped zero
renderables. The fallback image met the comparison threshold with
91.9% foreground overlap.

The instrumented runs observed the Chromium GPU process on the HDMI RTX.
With NVIDIA verified at the WebGPU adapter boundary, the render target,
`ImageData` and decoded PNG had equal alpha and foreground counts across
visible and headless modes, with and without multisampling. The headless
native run used `--disable-vulkan-surface`. The first headless trial
without that flag selected SwiftShader for WebGPU even though Chromium
used the RTX elsewhere. The result qualifies the tested Ixtlilton
configuration. The cause of the earlier Nauta result remains open.

The [Ixtlilton infrastructure proposal](https://git.uibcdf.org/MolI/MolI-Infraestructura/pulls/18)
records the on-demand Xorg session. Use the frozen provider and 181L PDB from the
[native comparison](#december-21-studio-publication-and-mol-compatibility).
Verify the exposed Vulkan PCI device with `adapters.py.txt`, then run
the original MolSysViewer probe in the visible configuration.

```bash
export DRI_PRIME='pci-0000_03_00_0!'
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.json
python -B "$study/adapters.py.txt"
mkdir "$work/visible"
MSV_MOLSTAR_VISIBLE=1 node molsysviewer/js/tests/perf/181l-molstar-backends.mjs \
    "$prior/native/provider" "$prior/native/181L.pdb" "$work/visible" vulkan
```

For the instrumented readback, apply `readback.patch` to a scratch copy
of the probe from `5098b17b`. Use `native-headless.patch` over that copy
for the NVIDIA headless control.

`qualification/pre-1.0/2026-12-21-ixtlilton-deployed-xorg/` records
the rerun through the installed `moli-dev-xorg.service` from the
[infrastructure PR](https://git.uibcdf.org/MolI/MolI-Infraestructura/pulls/18).
`diego` started and stopped the unit with delegated permissions. The
visible Vulkan probe passed again. Stopping restored VT 1 and removed
the X11 socket and session cookie. Verify `SHA256SUMS` before reusing
the deployment receipt.

## December 21 publication review at 178 mm

`qualification/pre-1.0/2026-12-21-publication-print-review/` holds
`TcTIM-side-by-side.pdf` and `181L-channel-178mm.pdf`, both at 178 mm,
plus the PDF text measurements and the replay. The stacked TcTIM
reference remains in
`2026-12-21-publication-api/studio/TcTIM-stacked.pdf` in the same
pre-1.0 area. The two TcTIM layouts share the exact molecular image and
vector plot. The new side-by-side PNG replay matched the archived
Studio output byte for byte. The 181L file scales the routed overview
and detail to 178 mm, retaining their vector labels and leaders.

The TcTIM plot is 77.6 mm wide next to the molecule and 167.3 mm wide
below it. Qt PDF measured the selected site and distance text boxes
at 2–3 pt high side by side and 5–7 pt high when stacked. The
measurements describe the PDF text bounding boxes. In the
white-paper 120 ppi preview, both 181L mouths and the Asp10 O callout
were identifiable. The stacked TcTIM layout is the print candidate
for reading measurements. Review both layouts on paper at 100% before
selecting a public preset.

Verify the manifest and run the replay from the MolSysViewer checkout
in `MolI_dev@3.14` with Qt PDF and `rsvg-convert` available. The output
directory must be a disposable workspace.

```bash
base="$data/qualification/pre-1.0"
study="$base/2026-12-21-publication-print-review"
(cd "$study" && sha256sum -c SHA256SUMS)
QT_QPA_PLATFORM=offscreen PYTHONPATH="$PWD" \
    python -B "$study/compare.py.txt" "$base" "$work"
```

## December 21 sectioned Movie at 104,856 atoms

`qualification/pre-1.0/2026-12-21-hp35-section-movie/` holds the editable
`hp35-section.msv`, the beginning and ending screenshots, the native
observations, and the source and device receipts. The source is the
[tiled HP35 scale fixture](#december-15-physical-trajectory-measurements).
It retains 104,856 atoms and ten coordinate sets, with a synthetic rigid
drift. The cartoon represents the 24 protein copies. The benchmark
uses the source checkout of MolSysViewer at `e0bc5048` and MolSysMT at
`f2e0d988`. `authoring.json` records the imported module and runtime hashes.

Python matched all coordinates against the frozen fixture before saving and
after reopening. Reopening preserved the two selected atoms and the Movie
recipe. The offline Chromium control drove the sequence `0 → 5 → 9 → 2`,
including seeks across a step boundary, backward seeks, pause/resume, and
reload. In all 13 observations, the four atom witnesses exactly matched
the stored float32 coordinates. The controller retained atoms 5 and 15
in the selection. The 24 visible cartoon meshes all had the requested
native clip uniforms. The plane moved 20 Å and rotated 36.87°.

The Chromium GPU process ran on the HDMI RTX 2080 Ti at PCI `03:00.0`
with ANGLE/EGL. The opening and reload reached the first completed Movie
draw in 10.13 s and 10.32 s. The 11 seeks took 69 ms median and 205 ms
maximum, including the browser round trip and completed draw. These
measurements describe a single headless browser launch with the attached
GPU. The regenerable offline HTML was 78.6 MB. Keep installed Jupyter,
media encoding and Blender scale measurements as separate controls.

Activate `MolI_dev@3.14`, select the deployed
[Ixtlilton GPU session](#december-21-visible-vulkan-on-ixtlilton) for the
browser command, and run from the MolSysViewer checkout. `work` is a fresh
temporary directory. The authoring command rebuilds the fixture and
validates it against the existing coordinate bytes.

```bash
base=/fast_data_2/MolI/molsysviewer/local_data/qualification/pre-1.0
study="$base/2026-12-21-hp35-section-movie"
fixture="$base/2026-12-15-hp35-state-egl/polymer/fixtures/large"
(cd "$study" && sha256sum -c SHA256SUMS)
(cd "$fixture" && sha256sum -c SHA256SUMS)
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python -B -m \
    devtools.benchmarks.rendering_hp35_section_movie "$fixture" "$work"
DISPLAY=:42 XAUTHORITY=/run/moli-dev-xorg/Xauthority \
    node molsysviewer/js/tests/perf/hp35-section-movie.mjs "$work" "$fixture"
```

## December 21 installed HP35 Movie in Jupyter

`qualification/pre-1.0/2026-12-21-hp35-installed-jupyter/` retains the PNG
archive, native per-sample observations, the hardware and cleanup receipts,
and the same-kernel import snapshots. It reuses the original editable
HP35 MSV. The installed wheels are MolSysViewer `076fb2e0` and MolSysMT
`93532a1b`. The packaged frontend has the same SHA-256 as the offline
control. The passive MolSysMT observer verified 1,926 loaded modules on
opening and 1,934 after recovery, using their wheel records and bytes.

Chromium rendered through ANGLE/EGL on Ixtlilton's HDMI RTX 2080 Ti at
PCI `03:00.0`. Jupyter mounted the initial widget in 21.25 s and the new
widget in the same kernel in 12.32 s. The nine completed native seeks took
167 ms median and 834 ms maximum. Playback paused on structure 5 and
resumed to the final sample on structure 2. The native canvas preserved
the selected atoms, four coordinate witnesses and the clip position and
normal on all 24 cartoon meshes at the checked times.

The 640 × 480 PNG archive took 4.79 s at 2 fps. All 14 decoded images
were distinct, and the SHA-256 of each archive member matched the actual
Chromium readback at its independently verified pose. The reopened
widget recovered the original recipe and all ten coordinate sets. The
first probe paused while its observed frame still came from the previous
seek. The verified replay seeks to zero before starting the preview.
The receipt covers one headless Jupyter run. The
[video and Blender follow-up](#december-21-hp35-mp4-and-cycles) uses this
PNG archive as its reference.

Use the Linux wheels and observer from the
[earlier installed Jupyter replay](#december-21-installed-jupyter-recovery-and-movie).
Keep both wheel packages local to a disposable Python 3.14 environment.
Expose the base environment's JupyterLab app and both widget extensions
to that environment. Start the Ixtlilton Xorg service for the GPU run and
stop it at closeout. The launcher owns its loopback server and kernel.

```bash
base=/fast_data_2/MolI/molsysviewer/local_data/qualification/pre-1.0
result="$base/2026-12-21-hp35-installed-jupyter"
(cd "$result" && sha256sum -c SHA256SUMS)
export MOLSYSVIEWER_INSTALLED_PAIR_RECEIPT="$result/pair.json"
export MOLSYSVIEWER_INSTALLED_OBSERVER="$receiver/tests/molsysviewer_molsysmt/installed_jupyter_inputs.py"
export MOLSYSVIEWER_HP35_STUDY="$base/2026-12-21-hp35-section-movie"
export MOLSYSVIEWER_HP35_FIXTURE="$base/2026-12-15-hp35-state-egl/polymer/fixtures/large"
(cd "$MOLSYSVIEWER_HP35_STUDY" && sha256sum -c SHA256SUMS)
(cd "$MOLSYSVIEWER_HP35_FIXTURE" && sha256sum -c SHA256SUMS)
DISPLAY=:42 XAUTHORITY=/run/moli-dev-xorg/Xauthority \
    JUPYTERLAB_DIR="$dev_prefix/share/jupyter/lab" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 \
    "$python" -I -B tests/_jupyter_live_capture.py --profile scale-movie \
    --node "$dev_prefix/bin/node" --output "$work/jupyter"
```

## December 21 HP35 MP4 and Cycles

`qualification/pre-1.0/2026-12-21-hp35-mp4-cycles/` retains the H.264
MP4, decoder and kernel receipts, three native GLBs with their camera and
section observations, three Cycles PNGs and the editable Blender project
at 3.5 s. The original MSV, reference PNG archive and wheel pair stay in
their existing shared records. HP35 uses 104,856 atoms and ten structures
with synthetic translations for this scale check.

Installed Jupyter used MolSysViewer `076fb2e0`, MolSysMT `93532a1b` and
Ixtlilton's HDMI RTX 2080 Ti at PCI `03:00.0`. It completed nine seeks,
pause/resume and opening an independent widget in the same kernel.
All 14 Movie capture PNGs matched the original archived bytes before
encoding with the pinned FFmpeg 7.0.2. Independent decoding recovered all
14 images in order at 640 × 480, 2 fps, and presentation timestamps
0–6.5 s in 0.5 s steps. Each decoded image was closest to its own PNG
reference. The highest mean absolute RGB error was 1.027 on the 0–255
scale. The 6.8 s recipe produces a 7.0 s stream under half-open sampling.

At 0, 3.5 and 6.5 s, the native browser replay verified structures 0, 9
and 2, both selected atoms, four Cartesian coordinate witnesses and
clip uniforms, then transferred all 24 cartoon meshes at each sample.
Blender 4.5.17 LTS received the perspective camera and the same cut,
and each of the 72 cut mesh areas agreed with an independent triangle
clipping calculation. Cycles rendered three transparent 640 × 480 PNGs
on CPU with four threads and 16 samples. This qualification covers
cartoon geometry, camera and clipping at the three samples. The
[complete timeline](#december-21-complete-hp35-cycles-movie) extends
the check to all 14 samples.

Run the [installed Jupyter command](#december-21-installed-hp35-movie-in-jupyter)
in a fresh workspace with `MOLSYSVIEWER_HP35_MP4_REFERENCE` set to
`$result`. Set `IMAGEIO_FFMPEG_EXE` to the FFmpeg 7.0.2 executable from
the pinned `imageio-ffmpeg` 0.6.0 wheel listed in the
[181L Cycles Movie receipt](#december-20-181l-cycles-movie). The retained
receipts can also be checked directly and used to repeat the three CPU
renders. Set `$blender` to the binary matching
`toolchain.json` and use the relevant development Python environment.

```bash
study="$base/2026-12-21-hp35-mp4-cycles"
(cd "$study" && sha256sum -c SHA256SUMS)
"$python" -B -m devtools.benchmarks.verify_hp35_movie_mp4 \
    "$result" "$study" "$IMAGEIO_FFMPEG_EXE" "$work/decoded.json"
python -B -m devtools.benchmarks.rendering_hp35_cycles \
    "$study/native" "$study" "$blender" "$work/cycles"
```

To repeat native transfer, export the frozen MSV offline using the
installed Movie API at 640 × 480. Copy the original `authoring.json` to
the output directory and set its `offline_html_sha256` to the hash of
that `movie.html`. Build the explicit Mol* 5.13.1 probe using the
`build-molstar-probe.mjs` entry and run
`hp35-cycles-transfer.mjs` with the HTML directory, the frozen scale
fixture and the probe path on the qualified browser/GPU.

## December 21 complete HP35 Cycles Movie

`qualification/pre-1.0/2026-12-21-hp35-cycles-movie/` retains the Cycles
MP4, all 14 transparent PNGs, the geometry transfer, the render plan and
the continuity receipts. The editable MSV and native Jupyter reference
remain in their existing shared records. The three GLBs from the earlier
check match byte for byte and share the existing files.

The exact installed pair, MolSysViewer `076fb2e0` and MolSysMT
`93532a1b`, reopened HP35 with 104,856 atoms and the saved Movie recipe.
Chromium on Ixtlilton's HDMI RTX 2080 Ti replayed the offline export at
the exact 14 Jupyter sample times. All observed coordinates matched the
frozen witnesses, and the original active selection was preserved.
The 24 transferred cartoons per sample retained the saved structure
index, camera, and signed section position and normal. Blender 4.5.17
received the same perspective camera and verified the chosen side and
independent clipped area for all 336 meshes. Every residual vertex
distance on the discarded side was below 0.0000172 Å.

Cycles used CPU, four threads and 16 samples. A continuous run took
65.10 s, including geometry preparation and encoding. Rendering alone
took a median of 2.65 s per frame. Cancelling during Cycles sampling of
the eighth Movie frame retired Blender and left seven complete frames. The
34.78 s restart reused those seven PNGs and their receipts unchanged.
A separate restart replaced only a deliberately damaged PNG. Both
resulting sequences and MP4s matched the continuous run byte for byte.
A changed sample count was rejected for the existing render directory.

Independent decoding verified 14 H.264 frames at 640 × 480 and 2 fps,
with timestamps 0–6.5 s in 0.5 s steps and a 7.0 s duration. Each frame
matched its own Cycles PNG most closely after compositing over white.
The worst mean RGB error was 0.316 on the 0–255 scale. This is a
prepared scale benchmark with synthetic translations and the fixed
Cycles light rig. Publication lighting remains a separate review.

Verify both manifests. Use Blender 4.5.17 LTS and the pinned FFmpeg from
the [181L recipe](#december-20-181l-cycles-movie). The verified native
transfer can be reused directly for CPU replay.

```bash
previous="$base/2026-12-21-hp35-mp4-cycles"
study="$base/2026-12-21-hp35-cycles-movie"
(cd "$previous" && sha256sum --quiet -c SHA256SUMS)
(cd "$study" && sha256sum --quiet -c SHA256SUMS)
python -B -m devtools.benchmarks.rendering_hp35_cycles_movie \
    "$study/native" "$previous" "$blender" "$work/continuous"
cmp "$work/continuous/hp35-cycles.mp4" "$study/hp35-cycles.mp4"
```

For the cancellation control, use a fresh directory and pass
`--interrupt-at 7`. Expect exit 75 and seven frame directories. Rerun
without the interruption flag and compare the film and the transparent
frames with the continuous run. To regenerate the native inputs, follow
the earlier [three-sample recipe](#december-21-hp35-mp4-and-cycles) and
pass `"$previous"` as the fourth argument to `hp35-cycles-transfer.mjs`
to select the full Jupyter sampling.

## December 21 HP35 Cycles lighting comparison

`qualification/pre-1.0/2026-12-21-hp35-cycles-lighting/` retains six
transparent variant PNGs, three comparison sheets and the applied light
settings and pixel measurements. The reference images are the original
Cycles Movie frames at 0, 3.5 and 6.5 s.
[Reference frames](#december-21-complete-hp35-cycles-movie)

The comparison uses the same 24 cartoons, structural cut,
camera, material colours, 640 × 480 film, AgX transform and 16-sample
CPU render at each time. Both variants preserve the reference alpha
channel exactly. Every panel in the sheets uses a common crop.
Two separate runs reproduced all six variant PNGs and three sheets
byte for byte. The scoped tests passed all 458 cases.

The brighter rig uses the existing Movie mapping with ambient 0.75 and
diffuse 0.90. Soft fill uses world strength 0.70 and key, fill and rim
energies 1.45, 1.35 and 1.10, with wider angular sizes of 0.55, 0.58 and
0.42 radians. The worker records the actual light energies, angles and
camera-relative directions that Blender applied.

| Rig | Foreground median luminance | Edge contrast on white | Edge contrast on navy |
| --- | ---: | ---: | ---: |
| Reference | 0.125 | 3.65 | 1.39 |
| Brighter | 0.184 | 2.82 | 1.72 |
| Soft fill | 0.139 | 3.50 | 1.72 |

The table shows medians across three times. Foreground luminance uses
opaque pixels. Edge contrast is the tenth percentile of the relative
sRGB luminance ratio at opaque pixels within one pixel of the alpha
boundary. The sheets use white and navy `#132239`. The third shows the
comparison on white in greyscale. The reference keeps the strongest contours
on white. Soft fill improves the navy result and retains most of the
reference contrast on white. The brighter variant gives a higher median
foreground luminance with a larger contrast loss on white. Use the sheets
to judge the treatment at its intended display or print size.

Verify both source manifests and use Blender 4.5.17 LTS with the binary
hash recorded in `toolchain.json`. The comparison runs against the current
benchmark in the development environment.

```bash
prototype="$base/2026-12-21-hp35-mp4-cycles"
movie="$base/2026-12-21-hp35-cycles-movie"
study="$base/2026-12-21-hp35-cycles-lighting"
(cd "$prototype" && sha256sum --quiet -c SHA256SUMS)
(cd "$movie" && sha256sum --quiet -c SHA256SUMS)
(cd "$study" && sha256sum --quiet -c SHA256SUMS)
python -B -m devtools.benchmarks.rendering_hp35_lighting \
    "$prototype" "$movie" "$blender" "$work/lighting"
cmp "$work/lighting/navy.png" "$study/navy.png"
```

## December 21 HP35 Jupyter mount breakdown

`qualification/pre-1.0/2026-12-21-hp35-jupyter-mount/` retains the three
mount pairs, the separate browser diagnostics, the timing summary and
the wheel, GPU and cleanup receipts. The profile uses the same editable
MSV, installed wheels and Ixtlilton HDMI RTX 2080 Ti as the
[installed Movie receiving](#december-21-installed-hp35-movie-in-jupyter).
Each launch creates a fresh Jupyter kernel and a new browser. In that
kernel it mounts HP35 once, closes the widget and opens an independent
copy. The completed draw must have frame 0, matching coordinate witnesses,
the same two selected atoms and all 24 clipped cartoon meshes with a
settled native commit queue.

Times below are seconds. The three launches shared the installed files
and OS caches. Opening includes notebook setup and receipt verification.
Reopening retains the Python imports and widget runtime in the same kernel.

| Milestone | Opening median | Reopening median |
| --- | ---: | ---: |
| Cell dispatch to first confirmed draw | 19.40 | 10.66 |
| Python imports and preparation before `load_session` | 3.40 | 0.003 |
| `load_session` | 5.77 | 3.16 |
| ZIP extraction within `load_session` | 0.15 | 0.20 |
| H5MSM conversion within `load_session` | 1.63 | 0.77 |
| Widget display request to frontend ready | 1.58 | 0.03 |
| Frontend ready to receipt of final array buffer | 2.29 | 2.22 |
| Python array serialization within that interval | 1.52 | 1.50 |
| Final array buffer to first confirmed draw | 5.51 | 5.03 |
| Native load within that last interval | 4.71 | 4.40 |

The opening range was 19.21–20.32 s and the reopening range was
10.47–10.70 s. Each widget sent and received 12,583,080 bytes of typed
arrays. The last buffer reached the browser in about 0.26 s on opening
and 0.23 s on reopening. These handoff measurements include Jupyter
dispatch. The cross-process intervals use wall-clock timestamps on the
same host. In-process durations use monotonic clocks. The summary checks
clock consistency against the raw timestamps.

The separate browser breakdown spent 4.00 s on opening and 3.86 s on
reopening in [`GroupPanel.setStructure`](../molsysviewer/js/src/ui/group-panel.ts).
That method synchronously sets the System panel structure and updates its
availability. The default
Mol* hierarchy preset took 0.43 s and 0.40 s, respectively. It built
cartoon, line and ball-and-stick representations before the saved cartoon
was restored. The measured priority is the System panel's eager strip
construction. Test deferring its DOM work while the panel is hidden and
measure the first visit to System as well as the first canvas draw.
Keep the saved selection, current structure, clipped representations
and the behavior of an already visible System panel in the comparison.

Use the same environment and data variables as the installed Movie
replay above. Run `--profile scale-movie-mount` with a fresh `--output`
directory for each launch. Set `MOLSYSVIEWER_HP35_MOUNT_DETAIL=1` for a
separate diagnostic. The observer records actual comms and passive draw
events. The separate `movie-replay` run also passed the nine interactive
seeks, pause/resume, 14 PNG captures and independent recovery.

```bash
study="$base/2026-12-21-hp35-jupyter-mount"
(cd "$study" && sha256sum -c SHA256SUMS)
python -B "$study/summarize.py.txt" "$study"/launch-{1,2,3}/observations.json
```

## December 21 deferred System panel in Jupyter

`qualification/pre-1.0/2026-12-21-hp35-deferred-system/` holds the wheel,
the browser traces, the installed import receipts and the comparison script.
Both runs use the same HP35 MSV and MolSysMT `93532a1b`. The baseline
MolSysViewer wheel comes from `076fb2e0` and the candidate from `a67cc372`.
Each lane uses three fresh kernels and browsers with a second widget in the
same kernel. Both lanes open System after the first verified canvas draw.
The browser checks all 48 chain strips and the two selected residues, then
closes Studio and verifies the same native frame and clip again.

The [experimental branch](https://git.uibcdf.org/MolI/molsysviewer/src/branch/experiments/hp35-deferred-system)
defers strip creation until Studio is expanded and System is selected.
Hierarchy availability, badge counts, selection, marks and labels follow
scene state while the controls are absent. A hidden structure replacement
retires the previous controls and preserves their chain collapse settings.

| Median in seconds | Baseline opening | Deferred opening | Baseline reopening | Deferred reopening |
| --- | ---: | ---: | ---: | ---: |
| First verified canvas draw | 20.80 | 17.54 | 11.36 | 7.55 |
| First System visit through two animation callbacks | 6.29 | 9.78 | 5.87 | 10.88 |
| Sum of the two measured intervals in each launch | 27.09 | 27.32 | 17.35 | 18.43 |

The candidate leaves the collapsed panel with zero chain controls and
constructs all 48 on first use. The synchronous System opening call took
4.16 s on initial mount and 4.12 s after recovery. Deferral saves time
for the canvas and transfers the DOM construction to System's first
visit. The experimental branch retains this original comparison. The
[viewport follow-up](#december-21-system-chains-mounted-on-demand)
also reduces the DOM needed for first use. The complete
installed Movie replay passed the nonconsecutive seeks, pause/resume,
14 PNG captures and recovery. All 14 decoded images matched the earlier
installed Movie receipt pixel for pixel.

Use the installed Jupyter environment and fixture variables from the
[mount profile](#december-21-hp35-jupyter-mount-breakdown). Install one
wheel pair per run and point `MOLSYSVIEWER_INSTALLED_PAIR_RECEIPT` at its
matching receipt. Set `MOLSYSVIEWER_HP35_SYSTEM_VISIT=baseline` for the
original wheel. Use `candidate` and the recorded
`MOLSYSVIEWER_HP35_RUNTIME_SHA256` for the candidate. Run `scale-movie-mount`
in a fresh output directory. For the full Movie replay run `scale-movie`
with the candidate hash and without the System visit flag.

```bash
study="$base/2026-12-21-hp35-deferred-system"
(cd "$study" && sha256sum -c SHA256SUMS)
python -B "$study/summarize.py.txt" "$study"
```

## December 21 System chains mounted on demand

`qualification/pre-1.0/2026-12-21-hp35-system-viewport/` retains the
development wheel, the three baseline and three candidate launches,
the separate navigation and Movie runs, and the import and GPU receipts.
The comparison used MolSysViewer `076fb2e0` and `f8ec69fe`, MolSysMT
`93532a1b`, the same 104,856-atom MSV, and Ixtlilton's RTX 2080 Ti at
PCI `03:00.0`. Each launch used a fresh Jupyter kernel and an independent
second widget in that kernel.

Medians in seconds across three launches per wheel.

| Milestone | Baseline opening | Viewport opening | Baseline reopening | Viewport reopening |
| --- | ---: | ---: | ---: | ---: |
| First verified canvas draw | 20.03 | 16.68 | 11.35 | 7.62 |
| First System visit through two animation callbacks | 5.56 | 0.47 | 5.83 | 0.33 |
| Sum of the two measured intervals in each launch | 25.59 | 17.17 | 17.18 | 7.95 |

All 48 chain headings are present on opening System. Only the five
chains needed for the initial viewport have residue controls in these
runs. The remaining chains keep their scroll offsets and mount when
they enter view or receive keyboard focus. Once mounted, controls stay
attached until the hierarchy changes or the widget is disposed. The
separate navigation pass moved forward and backward through unloaded
chains in both widgets and checked an annotation added before its
chain was mounted. The first attempt displayed that annotation twice.
The controller had delivered the same label through the annotation
handler and through a second overlay callback. The annotation handler
is now the sole sender for additions. The ordinary Studio browser test
also checks the single badge and its text.

The scoped TypeScript check, 50 Node cases, and the browser entries
for GroupPanel interactions, detached Studio, range selection and
hierarchy selection passed. The installed Movie replay passed nine
seeks, pause/resume, all 14 native captures and recovery. Each capture
matched the earlier PNG archive by SHA-256.

For replay, use the [installed Jupyter recipe](#december-21-installed-hp35-movie-in-jupyter)
and verify the hashes of the evidence and the two wheel pairs.
Use the `scale-movie-mount` profile and a fresh output directory for
each launch. Set `MOLSYSVIEWER_HP35_SYSTEM_VISIT=baseline` with
`baseline-pair.json`, or `viewport` with `viewport-pair.json`. For
the viewport wheel, use the runtime hash in `receipts/toolchain.json`.
Set `MOLSYSVIEWER_HP35_SYSTEM_NAVIGATION=1` in a separate launch to
exercise keyboard and annotation behavior outside the timed comparison.
Then unset both System variables and run `scale-movie` to reproduce
the full Movie check.

```bash
study="$base/2026-12-21-hp35-system-viewport"
(cd "$study" && sha256sum -c SHA256SUMS)
python -B "$study/summarize.py.txt" "$study"
```

## December 21 development documentation preflight

`qualification/pre-1.0/2026-12-21-docs-development-preflight/` holds the
reviewable Sphinx site, exact development wheel, site hashes and browser,
Python and kernel receipts. This is the preliminary documentation pass
for [Forgejo #353](https://git.uibcdf.org/MolI/molsysviewer/issues/353).

The new user guide sections explain the prepared 181L/HED Movie and
the prepared 181L and TcTIM stills. The Movie section covers available
rates, cache reuse, the linked Jupyter preview and the two export paths.
The Studio section covers captured perspective cameras, CPU and OptiX
selection, and the optional linked still preview. The developer
reference names all six corresponding methods. The installed API
signature receipt records the methods in the wheel.

The build used the local MolSysViewer `cc4fccbd` wheel and the verified
MolSysMT `93532a1b` wheel on Python 3.14.10. The 12 generators created
13 scenes from an empty directory. Sphinx 9.2.0 succeeded with warnings
treated as errors. The shared runtime is identical to the installed
`viewer.js` at SHA-256
`9eaec1a5bf41fe8f13cf480c61385ee7fbbc49f9113e45813951db8f736df69c`.
The workbench generator retained the documented protein box and reported
discarding occupancy and B factors, as in the earlier rehearsal.

Chromium 159 with SwiftShader verified all 13 scenes directly and all
26 placements on 18 pages under `/release-preview/molsysviewer/`.
Each case loaded the local runtime, drew the molecule on a transparent
canvas and redrew after a
camera drag. The documentation and export suite passed 96 tests. Three
independent installed kernels executed all 28 code cells in the
installation, molecular workbench and HTML export notebooks.
The optional Beartype dependency was absent in this installation.

Verify `SHA256SUMS` and unpack `docs-preview.tar.gz` into an empty
directory to review the same site. `site.sha256` verifies the unpacked
files. Use the [published-scenes recipe](../docs/content/developer/documentation/web/build_and_layout.md#qualifying-the-published-scenes)
to repeat the build and browser check. `pair.json` selects the development
wheels and `receiving.json` records the authored page hashes and import
receipts. The release rehearsal still requires the coordinated 1.0 pair
and freshly generated scenes on its exact runtime.

## December 21 installed Qt workbench and capture

`qualification/pre-1.0/2026-12-21-ixtlilton-installed-qt/` holds the
workbench, capture and Echo add-on results. The review used development
wheels MolSysViewer `cc4fccbd` and MolSysMT `93532a1b` on Linux x86_64
with Python 3.14.10, Qt and Qt WebEngine 6.11.2, and embedded Chromium
140.0.7339.225. The test revision `a548e509` reports the observed Qt window
platform in the background-capture receipt. The MolSysViewer package
and runtime are unchanged between the wheel producer and that revision.
The installed Qt processes verified each loaded MolSysViewer and MolSysMT
file against its wheel. The same process identifiers appear in NVIDIA's
monitor on the HDMI RTX 2080 Ti at PCI `0000:03:00.0`. Qt reported WebGL2
through ANGLE on that NVIDIA device. The three native tests and the
headless collection guard passed in 133.84 s with Pytest Receptor 1.2.2.

The file chooser cancelled once and opened the typed H5MSM file once.
The workbench alternated 22- and 62-atom scenes through ten binary
replacements, received a camera snapshot and a native image, produced
three Movie frames, and closed the independent window while the original
view continued to respond. The Echo add-on returned results during
startup and after the first scene settled. Returning to its workspace
created a new panel and received another result.

The capture run recovered the correlated camera and frame in four
stationary and four moving cases across Studio and Python. On minimize
or hide, all four background requests reached the five-second deadline.
Each preserved the existing destination, and drawing again left that
file intact. A new request after remapping saved a file that reopened
independently. The capture process left zero survivors.
[Qt host tracking](https://git.uibcdf.org/MolI/molsysviewer/issues/23)

The first capture attempt omitted the tracked moving-scene helper when
copying the tests. The next Xorg setup stopped before pytest because
the temporary window manager could not load its default fonts. The
completed run built the harness with the helper present and used twm
with the X server's `fixed` font. The failure logs, completed runs,
GPU samples and test process cleanup are in the same evidence directory.

Verify `SHA256SUMS` and use the [native recipe](standalone_supported_environment.md#ixtlilton-visible-window-review).
The shared record includes the pinned wheel pair, test bundle hashes,
the disposable setup and run scripts, and the window manager configuration.
The replay starts and stops the deployed Xorg display. Run from the
repository root with its locked Node dependencies available, a fresh
writable `work` directory and the approved Ixtlilton display available.

```bash
study="$base/2026-12-21-ixtlilton-installed-qt"
(cd "$study" && sha256sum -c SHA256SUMS)
bash "$study/replay/prepare.sh.txt" "$work"
MSV_TEST_WM=twm bash "$study/replay/run-visible.sh.txt" "$work" verified \
    tests/test_qt_live_workbench.py::test_qt_live_workbench_full_render_gpu \
    tests/test_qt_live_capture.py::test_qt_capture_child_collects_without_optional_dependencies \
    tests/test_qt_live_capture.py::test_qt_live_capture_full_render_gpu \
    tests/test_qt_live_workbench.py::test_qt_addon_panel_lifecycle_full_render_gpu
```

This evidence covers the automated development replay on the Ixtlilton
display. Keep the human Qt workflow, hosted checks and receiving of the
coordinated 1.0 pair open.

## December 22 installed HP35 Movie at 314,568 atoms

`qualification/pre-1.0/2026-12-22-hp35-314568-movie/` holds the editable
MSV, the large Movie PNG archive, the observations and the replay
scripts. The ten [frozen HP35 structures](#december-15-physical-trajectory-measurements)
use synthetic drift for a scale control. The original authoring process
saved the MSV before reaching its seven-minute limit. The
`--reuse-session` run verified that same archive, compared all coordinates
and the Movie tracks to the frozen inputs and generated the offline HTML
without rebuilding the system. The result holds one animated cut and the
original two selected atoms.

Both Jupyter launches used Python 3.14.10, JupyterLab 4.6.6, Chromium
159.0.8154.58 and the HDMI RTX 2080 Ti at PCI `0000:03:00.0`. The kernel
loaded the MolSysViewer `cc4fccbd` and MolSysMT `93532a1b` wheels.
The passive observer verified 1,926 loaded modules at opening and 1,934
after recovery in each kernel. Tests used the lifetime receiver from
`862ba3f0`. The archived authoring and replay receipts identify the
original producer and recovery separately.

| Measurement, one Jupyter launch per size | 104,856 atoms | 314,568 atoms |
| --- | ---: | ---: |
| Opening to verified draw | 16.06 s | 30.58 s |
| Reopening to verified draw in the same kernel | 7.69 s | 21.16 s |
| Median of nine seeks | 176 ms | 257 ms |
| Slowest seek | 807 ms | 1,994 ms |
| 14 PNGs at 640 × 480 and 2 fps | 2.84 s | 3.04 s |
| Kernel RSS after reopening / close | 693 / 685 MiB | 1,165 / 1,091 MiB |
| Browser page JS heap after reopening / close and GC | 141 / 70 MiB | 237 / 71 MiB |

Each launch passed pause and resume and verified the original selection,
nonconsecutive frame order and native clip point and normal. All 14
archive PNGs matched the corresponding browser readbacks by SHA-256.
The 314,568-atom run observed 72 clipped cartoon meshes and exactly
matched the four float32 coordinate witnesses at the checked times.
The earlier 104,856-atom archive also matches the new 14 PNGs byte for
byte, so the original remains the reference. In a separate offline
Chromium launch the larger scene passed all 13 native checks across
playback and reload, with a first verified draw at 11.29 s and reload
at 9.78 s.

The two notebook canvases closed in each run, and their process trees
left zero survivors. The JS heap fell after both closes. In each kernel
the reopened Python view still had references in the first idle sample
after closure. The original Python view had cleared. In a separate
104,856-atom launch, the retained inbound frame was in
`sys.last_traceback`. It was handling a `camera_snapshot` event when
`SystemEditPendingError` escaped from scene-lock acquisition. The
[earlier frame-feedback finding](pending_bugs/recovered_canvas_initial_structure_observation.md#december-14-installed-frame-feedback-and-python-retention)
reports the same traceback ownership for a different event. Camera
telemetry has a separate [correction and receiving record](#december-22-camera-feedback-and-kernel-recovery).

Verify `SHA256SUMS`. Use the [installed Jupyter recipe](#december-21-installed-hp35-movie-in-jupyter)
with `MOLSYSVIEWER_HP35_STUDY` set to the new directory's `author-xlarge`
and `MOLSYSVIEWER_HP35_FIXTURE` set to
`2026-12-15-hp35-state-egl/polymer/fixtures/xlarge` under the same
pre-1.0 area. The HTML is regenerable. For an offline replay, copy
`hp35-section.msv` to an empty disposable directory, run
`devtools.benchmarks.rendering_hp35_section_movie` with the verified
fixture and `--reuse-session`, then run `hp35-section-movie.mjs` on
that directory with the same fixture and the physical NVIDIA display.

## December 22 camera feedback and kernel recovery

`qualification/pre-1.0/2026-12-22-camera-feedback/` holds both
development wheels, test receipts and replay commands. Verify its
`SHA256SUMS` before selecting the pair in `pair.json`.

The [camera correction](../molsysviewer/viewer/camera.py) lets a contended
`camera_snapshot` wait for the scene to unlock. The pending observation
owns a copy of its payload. A molecular replacement retires it, as does
closure. An explicit camera intent and a newer applied primary observation
can supersede the pending primary snapshot. Comparison camera updates use
their own arrival order and continue to validate the comparison revision
and structure. Correlated live capture uses its existing request broker.

In the forced regression, a worker delivers the snapshot while a second
thread holds the scene lock. The previous source raises
`SystemEditPendingError` from that delivery. The
[regression tests](../tests/test_frame_feedback_ownership.py) also exercise
an explicit snapshot request with a waiting caller, a replacement, a close
and independently ordered comparison feedback. A separate connector
control delivers an observation as soon as it registers its callback.
Camera feedback is initialized before registration. The focused selection
passed 176 Python tests against the final installed wheel.

The final installed replay uses MolSysViewer `4d646400` and MolSysMT
`93532a1b`. Its bundled runtime hash remains
`9eaec1a5bf41fe8f13cf480c61385ee7fbbc49f9113e45813951db8f736df69c`.
Both HP35 sizes passed nine seeks, pause and resume, and recovery with
zero coordinate error at the checked atoms. All 28 PNGs match the prior
native images by SHA-256. No closed Python views were recorded at either
close or at the next idle observation. Kernel RSS after close was 572.2
MiB at 104,856 atoms and 734.6 MiB at 314,568. The preceding single
launches measured 685.4 and 1,090.6 MiB after close, respectively.

The intermediate wheel at `6ce584b3` also passed both HP35 controls.
Its prolonged run was stopped after four cycles so the complete campaign
could use the revision with initialization before callback registration.
The four cycles retained zero closed Python views. Keep that interruption
as evidence for the intermediate inputs.

The long profile passed 30 of 30 cycles in one kernel in 30 minutes and
30 seconds. All cycles preserved the 5,000 pentalanine structures,
distance series, hydrogen-bond observations and independent 1TCD witness.
The two collection passes after each cycle retired both native canvases.
The Python ledger recorded one open witness and zero retained closed
views in every cycle. Kernel RSS ranged from 504.8 to 516.5 MiB.
Offline verification checked the SHA-256 of all 30 sessions and matched
the 31 kernel import snapshots to the two wheel archives, covering
1,983 distinct wheel members. The receiver was the
[reviewed MolSysMT receiver](https://git.uibcdf.org/MolI/molsysmt/src/commit/8f4fab9830828da93b0d611d2a4684c9b7e18dbb)
with the [existing 30-cycle protocol](#december-21-installed-jupyter-recovery-and-movie).

From the checkout, use a fresh writable `work` on Ixtlilton and stage
the verified inputs in an isolated environment.

```bash
base=/fast_data_2/MolI/molsysviewer/local_data/qualification/pre-1.0
study="$base/2026-12-22-camera-feedback"
prior="$base/2026-12-22-hp35-314568-movie"
fixture="$base/2026-12-15-hp35-state-egl/polymer/fixtures"
(cd "$study" && sha256sum -c SHA256SUMS)
bash "$study/replay/replay.sh.txt" "$work"
bash "$prior/replay/receive.sh.txt" "$work" camera-large scale-movie \
    "$fixture/large" "$base/2026-12-21-hp35-section-movie"
bash "$prior/replay/receive.sh.txt" "$work" camera-xlarge scale-movie \
    "$fixture/xlarge" "$prior/author-xlarge"
"$work/env/bin/python" -I -B "$study/replay/check-hp35.py.txt" "$work" "$prior"
bash "$study/replay/long.sh.txt" "$work"
"$work/env/bin/python" -I -B "$study/replay/check-recovery.py.txt" "$work"
```

## December 22 contended camera replies in installed Qt

`qualification/pre-1.0/2026-12-22-qt-camera-contention/` holds the native
workbench, capture and add-on receipts for MolSysViewer `4d646400` with
MolSysMT `93532a1b`. The earlier MolSysViewer `cc4fccbd` wheel is the
negative control. Both use the same bundled runtime bytes. The test
source is `1787bf99`. PySide6 and Qt WebEngine 6.11.2 ran under Xorg
(`xcb`) on Ixtlilton's HDMI RTX 2080 Ti at PCI `0000:03:00.0`.

The [native workbench guard](../tests/test_qt_live_workbench.py) requests
a camera reading through the active Qt WebEngine canvas while a worker
holds the scene lock. It observes the actual incoming event through the
ordinary Qt bridge. While the worker holds the lock, Python still has
its previous snapshot. After release the synchronous request completes
and Python's camera equals the reply. The preceding wheel raises
`SystemEditPendingError` in the same Qt callback and the request times
out. The first negative run recorded the event and timeout. The final
receipt also identifies the exception type caught by the bridge.

The patched wheel also passed the normal synchronous camera request,
PNG capture, ten molecular replacements, the three-frame Movie and the
independent-window lifetime control. The full capture test verified
four stationary and four moving work-file cases across Studio and
Python. The four background attempts preserved their destinations
through the deadline and recovered after showing the window again.
The Echo add-on still opens, closes and reopens. All four selected tests
passed with Pytest Receptor 1.2.2. NVIDIA sampled the actual Qt test
processes and their loaded files matched the two wheels.

Verify `SHA256SUMS` and use the stored replay scripts from a checkout on
Ixtlilton. Supply a fresh writable `work` and an unused path `before`
as the two temporary roots. The deployed [Xorg recipe](standalone_supported_environment.md#ixtlilton-visible-window-review)
starts and stops the HDMI session and uses the pinned temporary window
manager.

```bash
base=/fast_data_2/MolI/molsysviewer/local_data/qualification/pre-1.0
study="$base/2026-12-22-qt-camera-contention"
(cd "$study" && sha256sum -c SHA256SUMS)
bash "$study/replay/prepare.sh" "$work"
MSV_TEST_WM=twm bash "$study/replay/run-visible.sh.txt" "$work" camera-fixed \
    tests/test_qt_live_workbench.py::test_qt_live_workbench_full_render_gpu \
    tests/test_qt_live_capture.py::test_qt_capture_child_collects_without_optional_dependencies \
    tests/test_qt_live_capture.py::test_qt_live_capture_full_render_gpu \
    tests/test_qt_live_workbench.py::test_qt_addon_panel_lifecycle_full_render_gpu
bash "$study/replay/prepare-before.sh" "$work" "$before"
MSV_TEST_WM=twm bash "$study/replay/run-visible.sh.txt" "$before" camera-before \
    tests/test_qt_live_workbench.py::test_qt_live_workbench_full_render_gpu
```

The last invocation is expected to exit 1. Run `replay/verify.py` with
the prepared interpreter and arguments `work`, `before` and a fresh
evidence directory to verify the exact failure and the four passes.
Manual Qt review and the coordinated 1.0 installed pair keep their own
acceptance.

## December 22 core browser source preflight

`qualification/pre-1.0/2026-12-22-core-browser/` records two local
Linux source runs in Chrome 159.0.8154.58 with WebGL2 through ANGLE
SwiftShader, Python 3.14.10 and Mol* 5.13.1. The Python environment used
the MolSysMT `93532a1b` wheel and the previously pinned FFmpeg package.
The MolSysMT Python, Rust and add-on entry files matched their wheel
members. The running Studio capture bridge also mapped the verified
Rust extension. Each run used a single shared browser with isolated
suite contexts and the registered per-suite deadlines.
[MolSysMT wheel](#december-21-visible-181l-on-nauta) ·
[FFmpeg input](#december-20-181l-cycles-movie)

The ordinary `npm run test:e2e:core` run at `48ee8d1b` passed its first
52 suites, then stopped at `scene-contracts`. The test expected a strip
mark in a collapsed System panel. Since `f8ec69fe`, the chain strip
mounts when the panel opens. `eb3f373a` opens System in the tested canvas
before reading its rows. The correction keeps the native region checks
and still requires the marks for each frame. The corrected test observed
the expected native populations `1 → 2 → 1`, retained their representation
and rejected stale frame updates.

All 14 suites in the selected follow-up passed in 16 minutes. The only
source difference was the corrected test. `browser-suites.json` matches
all 66 required suites to their passing invocation and revision. The
follow-up includes the Movie story with independent session recovery,
reference pixels in PNG, MP4 and WebM, and offline playback. The
[1.0 candidate checklist](checkpoints.md#candidate-acceptance-checklist)
still requires the covering run with the frozen producer pair.

Verify `SHA256SUMS` before reading the original failure, the selected
follow-up, and the exact tool and import provenance. The scripts in
`replay/` accept a disposable Ixtlilton workspace. Run `prepare.sh` with
the workspace, checkout, `MolI_dev@3.14` prefix and shared
`qualification/pre-1.0` directory as absolute paths. It prepares the
original revision and the fixed MolSysMT and FFmpeg inputs. Use `run.sh`
with the workspace, MolSysMT wheel and Conda prefix. Save `e2e.log` and
the first run's receipts before switching the prepared worktree to
`eb3f373a` for `run-followup.sh`, which takes the same arguments. Run
each in a bounded local unit with eight CPUs and a 12 GiB memory cap.
Remove the temporary worktree and its environment after retaining the
useful receipts.

## December 22 complete core browser run with MolSysMT 0.25

`qualification/pre-1.0/2026-12-22-core-molsysmt025/` receives all 66
suites in one `npm run test:e2e:core` invocation. It took 68 minutes and
30 seconds on Ixtlilton with Python 3.14.10, Chrome 159.0.8154.58,
WebGL2 through ANGLE SwiftShader and Mol* 5.13.1. The clean MolSysViewer
source is `a102f7fe41174105d9311e326b1a30a9e9184924`. The MolSysMT wheel
is `0.25.0+16.g3cf36e507`, built from `3cf36e50708daccca259695228a323f1c5ecfa9c`.
[MolSysMT producer](https://git.uibcdf.org/MolI/molsysmt/src/commit/3cf36e50708daccca259695228a323f1c5ecfa9c)

Verify `SHA256SUMS` and the MolSysMT wheel hash in `provenance.json`.
`bridge-processes.json` records the matching Rust bytes mapped in the
live Studio capture bridge. `result.json` lists all passing suites and
the four Studio lighting hashes that match the [earlier run](#december-22-core-browser-source-preflight).
The corrected `scene-contracts` case passed in the covering run with
dynamic populations `1 → 2 → 1`. The Movie story recovered into a fresh
authority and passed playback offline and the decoded PNG, MP4 and
WebM pixel comparisons.

For a replay, run `replay/prepare.sh` with a fresh workspace, repository
path, `MolI_dev@3.14` prefix, the recorded MolSysMT wheel path and the
FFmpeg requirement from the [181L Cycles Movie](#december-20-181l-cycles-movie).
Use `replay/run.sh` with the workspace, wheel and Conda prefix in an
Ixtlilton unit with an eight-CPU quota, a 12 GiB memory cap and a bounded
wall time. Keep the receipt and remove the temporary worktree and environment.

This development pair advances source receiving. The 1.0 producer pair
and its hosted execution are still due. The staged core workflow now
selects the precise Linux MolSysMT build and requires an attempt-scoped
archive receipt. [Hosted evidence contract](release_gate_evidence.md#acquisition-and-integrity)

## December 22 installed Jupyter with MolSysMT 0.25

`qualification/pre-1.0/2026-12-22-jupyter-molsysmt025/` holds the
MolSysViewer wheel built from `6ac025e2` and the receipts for the pair
with MolSysMT `3cf36e507`. Verify `SHA256SUMS` and use
`receipts/pair-shared.json` to locate both wheels. The tests used Linux,
Python 3.14.10, JupyterLab 4.6.6, anywidget 0.11.0 and Chrome
159.0.8154.58 in Ixtlilton. The detached MolSysViewer test tree had one
observer overlay to record imports in the real notebook kernel.

The six Jupyter profiles in `CI_e2e.yaml` passed. The work-file profile
reopened six stationary captures and eight captures during playback.
The result-plot, site-pick and work-plane profiles checked three
activations, four native picks and five placements. Movie authoring
passed eight controls. The complete story recovered into a fresh view
and played offline. Its PNG archive, MP4 and WebM each delivered six
1280 × 720 frames at 2 fps. Their measured decoder errors matched the
[previous trial](#december-21-installed-jupyter-recovery-and-movie).
The additional PNG profile completed 30 cancel and retry pairs, with
60 replies and a successful Studio download after Movie contention.

The prolonged receiver passed 30 cycles in one kernel in 30 minutes
and 20 seconds. Every recovery preserved the 5,000 pentalanine structures,
distance and hydrogen-bond observations and the independent 1TCD witness.
The kernel retained zero closed views in every cycle. Its resident
memory ranged from 449.0 to 508.1 MiB. Offline verification checked all
30 session digests and 31 import snapshots against the two wheels.
The seven shorter profiles also passed their startup and shutdown
checks, with 1,972 distinct wheel members verified by SHA-256.

For a replay, pass a fresh workspace, the MolSysViewer checkout and the
retained MolSysViewer wheel as absolute paths to `replay/prepare.sh`.
Run `replay/run.sh` in a bounded Ixtlilton unit with the workspace as
its argument. This run used a quota of eight CPUs, a 12 GiB memory cap
and a wall limit of 85 minutes. The three `check-*.py` scripts verify
the short profiles, the native work-file and media observations and
the same-kernel recovery. Run them with the prepared interpreter in
isolated mode. `check-native-outputs.py` also takes the shared December 21
receipt directory. Use the [reviewed MolSysMT observer](https://git.uibcdf.org/MolI/molsysmt/src/commit/8f4fab9830828da93b0d611d2a4684c9b7e18dbb)
identified by `receipts/receiver-sha.txt`.

The [1.0 candidate checklist](checkpoints.md#candidate-acceptance-checklist)
still governs the final producer pair and its hosted qualification.

## December 22 installed MolSysMT add-on and H5MSM column order

`qualification/pre-1.0/2026-12-22-addon-molsysmt025/` retains the first
attempt with [the installed development wheels](#december-22-installed-jupyter-with-molsysmt-025).
The provider selection passed 19 cases, including the four atom-map
cases and the native composition, edit and correspondence prefix.
The MolSysViewer selection passed 85 cases, including ten H5MSM
migration cases. Its legacy-entry-point check skipped because that
entry point is absent. Five provenance snapshots matched 2,064 distinct
files from the two wheels, including the Jupyter kernel at startup.

The [continuous receiver](https://git.uibcdf.org/MolI/molsysmt/src/commit/8f4fab9830828da93b0d611d2a4684c9b7e18dbb)
completed the first five browser steps, including composition, native
editing, scientific measurements and both popups. The first Python
failure occurred during the public H5MSM round trip for the composed
system, before the MSV save and recovery. The reader put
`bond_order_evidence` at the end of the bond table. The notebook had
already raised `DataFrame.columns are different` when the browser timed
out waiting for a recovered canvas.

The separate caffeine check reproduced the reordering in H5MSM 1.0 on
25 bond rows. All values, dtypes, null masks and row positions agreed
when compared by column name. The receipt keeps the strict continuous
failure, the composed H5MSM and the small caffeine reproducer. The
provider receives the serialization issue in
[MolSysMT #43](https://git.uibcdf.org/MolI/molsysmt/issues/43).

Verify `SHA256SUMS` from the shared directory. Use `replay/prepare.sh`
with a fresh workspace and the checkout path, then run `replay/run.sh`
with that workspace in a bounded Ixtlilton unit. `replay/check-attempt.py`
verifies the passing headless cases and the original failure. See the
[repeat with the corrected provider](#december-22-installed-add-on-after-the-h5msm-correction)
for the completed recovery and continuation.

## December 22 installed add-on after the H5MSM correction

`qualification/pre-1.0/2026-12-22-addon-h5msm-6b3d4bc76/` retains the
repeat on Linux and Python 3.14.10. The MolSysViewer wheel stays at
`6ac025e2`. The corrected MolSysMT wheel comes from
`6b3d4bc7613e207f33ad2bf2ce722864b8dca0dd` and preserves the complete
bond column order. `receipts/pair.json` identifies both wheels and their
SHA-256 digests. The isolated caffeine round trip now preserves the order,
values, dtypes and null masks of all 25 bond rows.

The provider selection passed 19 headless cases, including atom
correspondence and native edits. MolSysViewer passed 85 cases, including
ten H5MSM migrations, with one expected skip for the absent legacy entry
point. The continuous notebook passed all seven browser checks and nine
scientific phases with the original strict table comparison. It exercised
both popups, saved and recovered the composed and ensemble scenes in one
kernel, and resumed analysis with the original source IDs and selective
invalidation after an append. The archive retains each scene's MSV and
H5MSM 1.0 files, JUnit and the scientific ledger.

The kernel provenance recorded 1,145 loaded modules at startup and
2,128 after recovery. Six snapshots from the notebook and the headless
selections matched 2,141 distinct wheel members. Verify the archive with
its `SHA256SUMS` and use a fresh, empty workspace. The retained scripts
use the Ixtlilton Chrome binary and the original `MolI_dev@3.14` prefix.
The MolSysMT checkout must be adjacent to MolSysViewer and contain the
two commits named in the receipts. Pass the absolute paths of the
workspace, MolSysViewer checkout and retained `receipts/pair.json` to
`replay/prepare.sh` using Bash. Run the generated `replay/run.sh` with
the workspace in a bounded Ixtlilton unit. For a different Conda prefix,
adjust the local copy of `prepare.sh` and the generated `run.sh`.
This run used a quota of eight CPUs and a 12 GiB memory cap. Pass the
workspace to `replay/check.py` with `env/bin/python -I -B` from the
prepared workspace. The [candidate checklist](checkpoints.md#candidate-acceptance-checklist)
still governs the definitive pair and its hosted qualification.

## December 22 frozen structural still and installed hosts

`qualification/pre-1.0/2026-12-22-frozen-still-and-installed-hosts/`
holds the structural Blender pilot and the installed Linux host checks
with MolSysViewer `6ac025e2` and MolSysMT `6b3d4bc76`. Verify
`SHA256SUMS` before replay and read the exact package and runtime hashes
from the pair and process receipts.

To try the still workflow, save a paused molecular scene in Studio as
an MSV session. Use the perspective camera and supported structural
representations. Run the following command from the repository root in
the development environment with the JS dependencies already installed.
Use the Blender 4.5 LTS executable and Node from your development host.

```bash
python -m devtools.benchmarks.rendering_frozen_blender \
  "$SESSION" "$NEW_OUTPUT_DIR" --node "$NODE" --blender "$BLENDER"
```

The command reopens the MSV, waits for the replayed canvas to finish
drawing, and reads the visible native structural meshes through Mol*.
The new output directory holds the editable `scene.blend`, the
Cycles CPU image `still.png` and `render.json`. The receipt binds the
original session, active structure, perspective camera, selected atom
identities, structural cuts, runtime and worker inputs. Selection is
available as metadata. The pilot exports the structural geometry and
applies cuts in Å. It rejects unsupported overlays, dynamic regions
and comparison canvases. Use the normal Mol* capture for those scenes.

The two scene examples use dialanine and pentalanine. The separate
[regression](../tests/test_frozen_blender_scene.py) sets a perspective
camera, selects three atoms on pentalanine structure 3 and inverts a
structural plane. A new Blender process opens the relocated project and
verifies the camera projection, selection and retained half-space.
Set `MSV_BLENDER_EXE` to run that test. The pilot keeps Blender external
and supplies no new runtime dependency.

The four installed Jupyter profiles passed. They cover eight Movie
authoring cases, the scientific Movie story with three decoded export
formats, eight moving work-file captures, and 30 PNG cancel-and-retry
pairs. They retain the previously evaluated analysis results after
reopening. The eight kernel snapshots match 1,975 distinct wheel
members. The native Qt window pass on the RTX 2080 Ti exercised the
file chooser, scene replacement, camera reply during an owned edit
and capture during playback. Its two process snapshots match 1,950
distinct wheel members. The dedicated Xorg session was retired afterwards.

For a notebook replay, pass a fresh workspace, this repository and the
MolSysViewer wheel from `pair.json` to `replay/prepare-jupyter.sh`.
Run `replay/run-jupyter.sh` and `replay/run-jupyter-full.sh` separately
with that workspace in bounded Ixtlilton units. Both runs used a quota of
eight CPUs and a 12 GiB memory cap. Append the `full` result from
`full-status.tsv` to `run-status.tsv`, keeping a single header, before using the
[verification scripts](#december-22-installed-jupyter-with-molsysmt-025)
for the short profiles and native outputs. For Qt, pass a fresh workspace and
`6ac025e2ce24107f56cc4724c929180683efd3a8` to `replay/prepare-qt.sh`
from the checkout root. The [visible-window recipe](standalone_supported_environment.md#ixtlilton-visible-window-review)
names the two pytest selectors used with `replay/run-visible.sh.txt`.
Keep the exact 1.0 pair, the human Qt observations and the
[178 mm print review](#december-21-publication-review-at-178-mm) in the
candidate checklist.

## December 22 Cycles Studio admission

`qualification/pre-1.0/2026-12-22-cycles-studio-admission/` retains the
checks for MolSysViewer source `59231e80`, the installed MolSysMT wheel
from `6b3d4bc76` and Blender 4.5.17. Verify `SHA256SUMS`.
`summary.json` records the exact source and wheel identities. The
kernel receipts match the checked-out MolSysViewer modules, the installed
MolSysMT wheel and the shared widget runtime.

The frozen pentalanine test used the saved structure 3, selection and
inverted cut from the [editable still](#december-22-frozen-structural-still-and-installed-hosts).
It configured Studio with `frozen_geometry=True` and rendered from a new
perspective camera. A second camera move during rendering stayed in the live
canvas. Cancellation and a missing GPU preserved the previous still. A
request after changing to structure 4 was rejected before starting Blender.
The legacy 181L profile passed its three existing checks.

To repeat either notebook, use the [native Cycles recipe](#december-20-native-jupyter-cycles)
with this source and the provider in `summary.json`. Set
`MOLSYSVIEWER_JUPYTER_CYCLES_CASE=frozen` for the pentalanine scenario or
`181L` for the legacy control. The frozen scenario uses the retained MSV
and project in `blender/inverted/` from the earlier still study.

The prepared HED Movie rejected a fractional rate before configuration.
Its valid 2 fps export produced six frames at 0 to 2.5 seconds, and a retry
reused all six films. The decoded frame hashes and timestamps match the
earlier Studio export. The MP4 container retains the current job, renderer
and frame receipts. `movie/check-movie.py` uses the verified encoder and
the six projects from the [HED preparation recipe](#december-20-hed-cycles-movie).
Pass the work directory, the shared HED study, Blender and the previously
qualified `HED-cycles-studio.mp4`.

The focused suite passed 485 checks. Reviewing the API snapshot accounted
for seven experimental Cycles declarations and six compatible extensions
to figure and image signatures. The reviewed inventory has no undigested
public callables. The [admission review](pre_1_0_expansion_work_plan.md#candidate-scope-and-qualification)
records what still has to happen before the final documentation pass.

## December 22 live structural Blender preparation

`qualification/pre-1.0/2026-12-22-live-structural-blender/` retains
the two output ZIPs and the Jupyter receipts. Verify the directory's
`SHA256SUMS` against the [component inventory](development_data.sha256).
`summary.json` records MolSysViewer source `27f1b778`, the installed
MolSysMT wheel from `6b3d4bc76` and the external Blender executable.

This check starts with the saved inverted-section pentalanine MSV.
Studio prepares and renders the current scene from the notebook. The
checker opens the resulting session and independently reopens the
extracted Blender project on CPU. It measures the camera projection
and retained half-space and verifies the PNG and session bindings.
Cancellation preserves the completed still and retires the new job
before publication. The Movie samples at 0 and 500 ms reopen as
different structures and cameras while retaining the same inverted
section. The source MSV carries the authored Movie recipe.

To repeat, use the [native Cycles recipe](#december-20-native-jupyter-cycles)
with the input identities in `summary.json`. Set
`MOLSYSVIEWER_JUPYTER_CYCLES_CASE=live` and run
`tests/test_jupyter_live_capture.py::test_live_jupyter_cycles`.
The `frozen` case continues to exercise the flow with a supplied
`.blend`. These are Jupyter source checks with an installed MolSysMT
wheel, using Blender 4.5.17 on CPU. The live project preparation path
still needs exact-candidate installed receiving if it enters that scope.
The final focused suite passed 532 checks and skipped six optional
ImageIO FFmpeg checks. The wider run also passed eight native Movie
authoring cases. Both Cycles notebook profiles retired all owned processes.

## December 22 structural Cycles Movie to MP4

`qualification/pre-1.0/2026-12-22-structural-cycles-video/` retains
the pentalanine project ZIP, the rendered MP4, encoding and notebook
receipts, and the test result. Verify `SHA256SUMS` against the
[component inventory](development_data.sha256). `summary.json` records
MolSysViewer source `1b87cf90`, the MolSysMT wheel from `6b3d4bc76`,
the Blender executable and the FFmpeg wheel.

The notebook authored six samples across 0 to 2500 ms at 2 fps.
The extracted Blender projects reopen with structures 3, 4, 5, 3,
4 and 5, different camera positions and an inverted structural cut
translated at each sample. The Movie exporter runs on the recovered
source MSV without a live canvas. It pads the 641 × 481 molecular
film to 642 × 482 on white for H.264. The decoded frame timestamps,
duration, identity and MP4 metadata bind the result to the samples.

Cancellation while Blender renders the third project preserves the
destination and the first two films. A retry reuses those two and
renders the remaining four. A separate uninterrupted export produces
the same decoded frames. Damaging one cached PNG causes only that
sample to be rendered again. An edited Movie rejects the old project
ZIP and preserves the MP4. Studio video controls and scientific
overlays are outside this received structural scope.
The focused regression passed 576 checks. The six-sample test was
repeated on the final source and verified the MP4 after repair.

To repeat, use the [native Cycles recipe](#december-20-native-jupyter-cycles)
with the identities in `summary.json`. Enable
`MOLSYSVIEWER_JUPYTER_TEST=1` and run
`tests/test_structural_cycles_video.py::test_author_structural_movie_then_render_decode_and_resume`
with Blender 4.5.17 and the recorded `imageio-ffmpeg` wheel.

## December 22 Studio structural Cycles Movie and atom callouts

`qualification/pre-1.0/2026-12-22-studio-structural-callouts/` retains
the annotated project ZIP, the MP4 produced by Studio, the notebook
receipt and the decoded-video witness. Verify its `SHA256SUMS` against
the [component inventory](development_data.sha256). The check runs
MolSysViewer source `b53c6234`, MolSysMT wheel `6b3d4bc76`, and the
recorded Blender 4.5.17 and FFmpeg binaries.

The check authors the six-sample pentalanine Movie in Jupyter and adds
a callout to ALA 2 HB1 (atom index 11). Each visible callout is checked
against the independently received coordinates of structures 3, 4
and 5. The decoded H.264 frames show the marker and label at the
projected positions. Both disappear at 1500 ms, when the Movie hides
the callout. Studio uses the same CPU export and leaves the live canvas
at structure 5. An edit retires its configured render choice.

To repeat, use the [native Cycles recipe](#december-20-native-jupyter-cycles)
with the identities in `summary.json`. Enable
`MOLSYSVIEWER_JUPYTER_TEST=1` and run
`tests/test_structural_cycles_video.py::test_studio_structural_cycles_movie_tracks_one_atom_in_the_decoded_video`.
The test launches the notebook, prepares the trusted ZIP, selects the
structural renderer in Studio, and independently decodes the resulting
MP4. Scientific plots and scene lighting tracks retain their existing
support scopes. Exact-candidate installed receiving is separate.
Both native structural Movie cases passed, along with 622 focused
regression tests. The TypeScript type check and JS unit bundle passed.

## December 22 structural CPU Cycles admission

`qualification/pre-1.0/2026-12-22-structural-cycles-admission/` retains
the 181L still ZIP, project ZIP, Studio MP4, browser capture and receipts
for 181L and pentalanine. The recorded Linux development pair uses
MolSysViewer source `7aa3fa669b0be887cfd7026c18dc4bb71fd3938f` with the
installed MolSysMT wheel from `6b3d4bc76`, Python 3.14.10, Blender 4.5.17
and the `imageio-ffmpeg` wheel with FFmpeg 7.0.2. Verify `SHA256SUMS`
against the [component inventory](development_data.sha256). The artifact
and executable identities are in `summary.json`.

The 181L structural scene keeps the publication camera and `open-channel`
cut on an opaque cartoon. The original overlapping OpenCASTp region
uses a Mol* transparency mask on the cartoon. The structural exporter
rejects that mask to keep the archived native geometry faithful. The
structural test also excludes publication shapes, annotations and the legend.
Studio prepared one still and three Movie projects at 0, 500 and 1000 ms.
Blender reopened all four editable projects and verified their cameras,
baked cut and self-contained geometry. The MP4 at 480 × 360 contains three
distinct frames with the corresponding presentation timestamps. Reopening
`source.msv` in Python reused all three films and reproduced those decoded
frames. A rejected Blender executable left the canvas and the destinations
untouched. A rejected FFmpeg executable left both the cache and MP4 absent.

The pentalanine controls passed live still cancellation, six-sample video
recovery and single-frame cache repair, and the in-Studio atom callout.
The independent `replay-historical.py` check reopened the earlier
[pentalanine project ZIP](#december-22-structural-cycles-movie-to-mp4)
and verified six cached films and six decoded frame hashes on the new source.
It takes the same `MOLSYSVIEWER_RENDERING_DATA` and `MOLSYSVIEWER_181L_BLENDER`
settings as the notebook recipe. Set `MSV_CYCLES_RECEIVING_ROOT` to an
existing disposable directory without a `historical-replay` child, then
run the script with the receiving interpreter and the recorded FFmpeg.

The six scoped checks and strict Sphinx build passed. The focused regression
passed 875 tests with 14 skips. For the installed candidate, follow the
[Cycles selectors and acceptance scope](pre_1_0_expansion_work_plan.md#selectors-for-the-agreed-installed-pair).
Receive the same cases against the agreed artifacts before updating the
public stability record.

## December 22 human review preflight

`qualification/pre-1.0/2026-12-22-human-review-preflight/` keeps the
automated preflight for the [human review](pre_1_0_human_review.md).
Verify `SHA256SUMS` against the [inventory](development_data.sha256).
The checkout sources were MolSysViewer `ca4bfe861fa01697508bb2d513a541b5cf0d6113`
and MolSysMT `eb3afa878471cc301a7fd75f856b8b6f81f68331` in
`MolI_dev@3.14`. The actual JupyterLab and Chromium run passed 181L load,
docking, keyboard activation of the last of 256 points, atom picking and
annotation. It recovered the relocated TcTIM figure with 103 contacts
and 68 residues. `tctim-interface.png` and its sibling MSV are the replayed
figure bundle. The run retired its owned processes and recorded no
unexpected page errors.

The notebook preparation cells also passed from those sources. Headless
controls opened all four shared 181L cavity files, reopened the same-trajectory
pentalanine comparison with left frame 1 and right frame 2, and verified
the four saved TcTIM contact states and both persistence fractions. The
automated receipts and print proof hashes identify the inputs for the human
walkthrough and its layout decisions.

## December 24 collection renderer comparison

`qualification/pre-1.0/2026-12-24-collection-181l/` contains the
three-launch 181L reference, six controller comparisons, a restored
surface pick and a nonconsecutive pentalanine trajectory. Verify the
root `SHA256SUMS` against the [inventory](development_data.sha256).
`comparison.json` recomputes the switch counts and budget decisions
from the individual measurements, records the development source hashes
and includes the two JupyterLab observations and process cleanup.
Each GPU run also has its original manifest. See the
[decision and bounds](view_and_viewer_implementation.md#collection-renderer-decision).

From the checkout root with the development environment active, set
`MSV_DATA` to the verified MolSysViewer shared root and `MSV_RUN` to a
fresh destination under task scratch. Use the qualified physical GPU
and verify the browser PID and memory reserve before the comparison.

```bash
receipt="${MSV_DATA:?}/qualification/pre-1.0/2026-12-24-collection-181l"
(cd "$receipt" && sha256sum --check SHA256SUMS)
python -B devtools/benchmarks/rendering_181l.py verify "$receipt/reference" --same-inputs
python -B devtools/benchmarks/rendering_181l.py collection "$receipt/reference" "${MSV_RUN:?}" \
    --gpu "GeForce RTX 2080 Ti" --strategy restore --count 10 --cycles 30
```

Use separate destinations for `resident` with one and two views,
`cache` with two, `restore` with two and `reopen` with ten. The two-view
restore also checks the cavity pick after the last switch. Add
`--trajectory` for pentalanine. The notebook checks run independently
with the [collection receiver](view_and_viewer_implementation.md#collection-draw-and-recovery).

## December 24 collection windows and projects

`qualification/pre-1.0/2026-12-24-collection-windows/` contains the two
MSVP files, the mixed window and lifetime results, 30 GPU switch samples,
the physical Qt display record and the 3PTB client receipt. The
[implementation record](view_and_viewer_implementation.md#current-handoff)
identifies the source revisions and scope. `inputs.json` records the
temporary Sabueso change. Verify the nine files against `SHA256SUMS`
after checking its digest in the [inventory](development_data.sha256).

From the checkout with `MolI_dev@3.14` active, the mixed notebook uses
the development MolSysMT tools and OpenCASTp modules. The budget profile
requires the RTX 2080 Ti and the verified 181L reference above. Choose
a new scratch directory for each run.

```bash
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm tests/test_viewer_collection.py::test_collection_mixed_in_jupyterlab
python -B tests/_jupyter_live_capture.py --profile collection-budget --output "$MSV_RUN"
```

## December 25 collection integration

Verify `qualification/pre-1.0/2026-12-25-collection-integration` as
[described above](#verify-inputs-from-a-clone). The [client inventory](view_and_viewer_implementation.md#development-reception-on-december-25)
identifies the owners and remaining checks. The six files record the
development results on Ixtlilton.

- `source-pair.json` records the two Git trees, native wheel and
  extension digests and 44 test outcomes from the MolSysMT shared
  checker. For a repeat run from MolSysMT, use a fresh receipt path.
- `client-results.json` lists the selected tests and counts for the four
  temporary migrations. `client-changes.json` lists every substituted
  file with its original and resulting hashes. Use `git archive` at each
  indicated revision in its own directory. Replace the Python name
  `MolSysView` with `View` and the DepDigest key `molsysviewer_MolSysView`
  with `molsysviewer_View` in the listed files. Run the tests with that
  client's directory first on the import path, followed by the two
  providers. For PharmacophoreMT include `phmt_test_support` and use its
  own `tests` namespace. The development extension digest here belongs to
  the local checkout. The isolated pair checker uses its own verified wheel.
- Run `client-probes.py` from the MolSysViewer checkout with the same
  import path and one client name at a time. It exercises Python
  event handling and checks callback counts, ownership and cancellation.
- `sketcher.json` preserves the atom correspondence and message sidecar
  digest. `187l.json` includes the topology, coordinate witnesses,
  navigation order and errors from Chromium. Both adapters used
  `cc5dbd34` with the same package tree as `f91a6164`.

```bash
python -B devtools/scripts/check_viewer_pair.py \
  4c120436103b1086668e751b2431c5b71cadd73a \
  f91a6164a9f23205e59bba85f8cd427e498fc652 --receipt "$MSV_RUN"
```

## December 25 collection source checks

Verify `qualification/pre-1.0/2026-12-25-collection-source-checks` against
the [component inventory](development_data.sha256). The [integration record](view_and_viewer_implementation.md#integrated-source-checks)
explains the corrections. `python.json` records the initial JUnit counts,
failing cases and the two focused reruns. `pair.json` records the corrected
source pair. `browser.json` lists every core suite once and records
interrupted attempts, checkout identities and log digests by group.
`encoder.json` identifies the disposable wheel and executable. The
executable digest matches the [181L Movie receipt](#december-20-181l-cycles-movie).
For the Movie selection use `imageio-ffmpeg==0.6.0` on the Python
import path. The compact receipts retain the results and hashes of the
original diagnostics.

## December 25 collection human review

The directory `qualification/pre-1.0/2026-12-25-collection-human-review`
contains `181L.ipynb` and `preflight.json`. Verify its manifest against
the [inventory](development_data.sha256). The review uses development
sources MolSysViewer `aad47820d0c361ee38925f691ab9079102545ac3` and
MolSysMT `bde4e73bb815dc70d7a1ef562ee9b2fd79409fbe` in
`MolI_dev@3.14`. The notebook checks the Python module hashes at startup.

The JupyterLab preflight used Python to create the independent translation
and set the camera. It checked all 1,441 coordinates, the active
pentalanine tab, structure 2 and the live project save. A new kernel
reopened the project and checked the titles, benzene label, translated
coordinates and camera vectors. The [human walkthrough](pre_1_0_human_review.md#tabs-independent-windows-and-project-recovery)
still needs the Studio action, keyboard, window targets and visual recovery.

This revision expects an earlier Rust build. The earlier session used a
disposable copy in `/tmp/msv-181l-review-twgg4hzi`. Preserve any ongoing
review there until Diego has recorded the observations and stopped that
session. Use the following notebook for a new review.

## December 26 collection review

Use `qualification/pre-1.0/2026-12-26-collection-review` on Ixtlilton.
Verify the [inventory](development_data.sha256) before copying the notebook
into a new working directory visible to JupyterLab.

```bash
checkout="$PWD"
data=/fast_data_2/MolI/molsysviewer/local_data
review=qualification/pre-1.0/2026-12-26-collection-review
(
    set -eo pipefail
    cd "$data"
    grep -F "  $review/SHA256SUMS" "$checkout/devguide/development_data.sha256" | sha256sum --check -
    cd "$review"
    sha256sum --check SHA256SUMS
)
```

Open a copy of `181L.ipynb` with the `MolI_dev@3.14` kernel and follow
the [walkthrough](pre_1_0_human_review.md#tabs-independent-windows-and-project-recovery).
Use an empty directory because the recovery cell expects one project.
The last cell removes the temporary project and receipt. Both kernels
check eleven module digests, including the verified extension from the
MolSysMT wheel produced at `3cf36e507`. The December 25 notebook expected
the previous binary. Keep the two receipts with their respective inputs.

`preflight.json` records the two JupyterLab kernels, saved frame, camera,
translation and restored label. This automated run used Python for the
independent translation and camera. Visible Studio, keyboard and window
observations remain with the reviewer. `checks.json` records overlapping
development selections, original result hashes and browser cleanup.
MolSysMT's local checkout advanced during those selections. Use
`source-pair.json` for the separate 44-test run against immutable Git
exports. To repeat from the MolSysMT checkout, choose a new receipt path.

```bash
python -B devtools/scripts/check_viewer_pair.py \
  bde4e73bb815dc70d7a1ef562ee9b2fd79409fbe \
  58d7d5cf72bad8e95f6933f8ba7b7d3bb6a3dcff --receipt "${MSV_RUN:?}"
```

## December 26 project close review

Use the new `181L.ipynb` for [tabs and recovery](pre_1_0_human_review.md#tabs-independent-windows-and-project-recovery).
The [previous notebook](#december-26-collection-review) pins five
MolSysViewer modules that changed during consolidation. Keep its
receipts with their original inputs.

```bash
checkout="$PWD"
data=/fast_data_2/MolI/molsysviewer/local_data
review=qualification/pre-1.0/2026-12-26-close-review
(
    set -eo pipefail
    cd "$data"
    grep -F "  $review/SHA256SUMS" "$checkout/devguide/development_data.sha256" | sha256sum --check -
    cd "$review"
    sha256sum --check SHA256SUMS
)
```

Work on a copy in a **new** directory visible to JupyterLab.
The preflight used MolSysViewer `e9f598acdb826457f5aed6105fd321cbba3e5a70`,
a Git export of MolSysMT `865997f7a502a827929e5162f396be34a285c35a`
and the unchanged Rust extension from `3cf36e507`. Both kernels checked
15 module digests. If a check fails on a later revision, compare the
changed module with these inputs before preparing a new notebook.
Do not remove the assertions. The copy saved by **Save and close**
is `before-close.msvp`. Keep it through the next cell, which verifies
that it contains both views. Remove the copy after inspection.

The two-kernel preflight in `preflight.json` exercised the notebook
cells with real JupyterLab and headless Chrome. The controller renamed
and moved the empty tab, cancelled its removal, discarded it and saved
the duplicate before removal. Python supplied the independent translation
and the camera. The previous check used cached camera feedback while a
new camera was being applied. The revised notebook takes an independent
live state capture before saving. Keep the camera still during the two
captures. The browser verified frame 2 and the requested orientation
on the active canvas before saving and after recovery.

`checks.json` reports separate [B3 and B4 checks](pre_1_0_consolidation_plan.md#project-close-and-recovery-b3-and-b4)
against the active development environment. MolSysMT had local work in
progress during those runs. The clean export above applies only to the
notebook preflight. Human review and installed release checks remain open.

## December 26 opening baseline

The Linux [opening and tab measurements](performance/opening_baseline_20261226.md)
for [C1](pre_1_0_consolidation_plan.md#c-measure-and-accelerate-large-systems)
are in `qualification/pre-1.0/2026-12-26-opening-baseline/`. The measured
MolSysViewer code is `24522853806405e48ec45eb6e0fe899cdbf8c0c9` with MolSysMT
`865997f7a502a827929e5162f396be34a285c35a` exported from Git and the
unchanged native extension from `3cf36e507`. These are development inputs.

Verify and replay from the MolSysViewer checkout with Python 3.14.
The [top-level inventory](development_data.sha256) pins the receipt.
The reducer only needs the standard library and the retained files.

```bash
set -euo pipefail
checkout=$PWD
data=/fast_data_2/MolI/molsysviewer/local_data
study=qualification/pre-1.0/2026-12-26-opening-baseline
(
    cd "$data"
    grep -F "  $study/SHA256SUMS" "$checkout/devguide/development_data.sha256" | sha256sum --check -
    cd "$study"
    sha256sum --quiet --check SHA256SUMS
)
python -B -m devtools.benchmarks.opening_baseline "$data/$study" |
    cmp - "$data/$study/summary.json"
```

`metadata.json` identifies inputs, receiver hashes and execution order.
The top-level trial directories contain the final runs. They retain native
events, module checks, process outcomes, memory samples and both HP35
captures. Module paths are relative to the verified source roots.
`diagnostics/` preserves the earlier failures and intermediate runtimes
separately. Never pool those runs with the final series. Raw JupyterLab
settings, private connection details and scratch workspaces are excluded.

## December 26 typed topology

[Typed topology and session recovery](performance/typed_topology_20261226.md)
uses `qualification/pre-1.0/2026-12-26-typed-topology/`. The seven
development launches ran MolSysViewer
`b7ba1ffd3d0881afe3763ffeda79bc8f2460ae32` with the C1 MolSysMT archive
and Rust bytes. The receipt retains 39 files. The six HP35 trials and
the 181L tab trial use the same layout as C1. The two `*-codec.json`
reports record the isolated topology checks, including normalized
module origins. Their shared inputs remain under the C1 inventory.
The [manifest](development_data.sha256) pins the entire receipt.
Verify the inputs and replay the original and experimental series from
the checkout containing the C2 report.

```bash
set -euo pipefail
checkout=$PWD
data=/fast_data_2/MolI/molsysviewer/local_data
for case in opening-baseline typed-topology; do
    study=qualification/pre-1.0/2026-12-26-$case
    (
        cd "$data"
        grep -F "  $study/SHA256SUMS" "$checkout/devguide/development_data.sha256" | sha256sum --check -
        cd "$study"
        sha256sum --quiet --check SHA256SUMS
    )
    python -B -m devtools.benchmarks.opening_baseline "$data/$study" | cmp - "$data/$study/summary.json"
done
sha256sum --check "$data/qualification/pre-1.0/2026-12-26-typed-topology/sources.sha256"
```

The last check compares the source files as they stood when the C2
report was recorded. Later edits require the corresponding revision.
No kernel connection files, server logs, uncompressed systems or
temporary copies of either wire format are retained.

## December 26 BindingMT notebook receiving

For [#413](https://git.uibcdf.org/MolI/molsysviewer/issues/413) use
`qualification/pre-1.0/2026-12-26-bindingmt-413/`. Check the
[outer manifest](development_data.sha256) and run
`sha256sum --check SHA256SUMS` inside that directory. Keep the wheel
through BindingMT's [private tag decision](https://git.uibcdf.org/MolI/bindingmt/issues/7).

The [merge](https://git.uibcdf.org/MolI/molsysviewer/commit/d46fdabf18400a2fcbad2790ff2d3695d21b061e)
joins `1eb7608a` and [PR #412](https://git.uibcdf.org/MolI/molsysviewer/pulls/412)
at `3cd17c6d`. On the clean merge run `python -m versioningit --write`,
then `npm run build:runtime` from `molsysviewer/js` with dependencies
installed there. The runtime stamp is `0.26.0+300.gd46fdabf`. A second
build at that source matched the bundle committed at
[8e7f336a](https://git.uibcdf.org/MolI/molsysviewer/commit/8e7f336a7bb4768bcbdaa6d757ba9ba91a8ee020).
An editable version stamp or a symlink to a different checkout's
`node_modules` gave different bytes. Build the wheel at the latter
commit with `python -m build --no-isolation --wheel`. For exact bytes
reuse the retained wheel. Its RECORD and the live widget agreed on
`82fa9bfa62f9ef5f3c5e0404920def48dd47c7163653bf21122801ff785b0be0`
for the runtime.

Follow [BindingMT's six saved selections](https://git.uibcdf.org/MolI/bindingmt/src/commit/4bcdfd642b80b3f917153f496e4558cd59d5c76b/devguide/validation/data/candidate_2026-12-26/README.md#private-viewer-wheels)
with its `3611a93c` wheel, MolSysMT source `942c8483c` and the same
Rust bytes. The unstamped MolSysMT archive reports `0+unknown`.
`kernel.json` records wheel and input identities. Check `origins-*.json`
for the 1,233 initial and 2,028 final files verified inside the kernel.
`provenance.json` includes the scope, driver adjustments and failed
attempts. We stopped an inherited editable stamp before display. On CPU
13 the 23.5 s table deadline elapsed before the controls appeared. That
attempt yielded no mount count. The fresh one-core run on CPU 19 took
12.52 s from canvas to table with the same deadline, JupyterLab 4.6.6,
Chrome 159, WebGL2 via llvmpipe and Python 3.14.10.

In `receipt.json`, compare `trace` and `initial` with
[the first-display guard](archive/initial_workspace_navigation.md).
Compare `editing`, `filter.json`, `xylene-back.json` and
`afterReplacement` with [the editor guard](archive/interaction_editor_replacement.md).
Both checks passed without page errors. The run covers the development
notebook path. Qt receiving and BindingMT's release decision remain with
the consumer.

## December 26 topology reuse

[Bounded topology reuse](performance/topology_reuse_20261226.md) used
`c93b5dfc3e96040c1803e037f088c2a213268560` and the same MolSysMT inputs
as the [opening baseline](#december-26-opening-baseline). The 21 listed
files include the six HP35 process records, four live notebook launches,
metadata, measured source hashes and a reduced summary. Each notebook
directory retains the command outcome, input identities and observations
with the kernel record embedded. Paths are relative to the respective
package roots. Raw Jupyter workspaces and credentials are disposable.

```bash
set -euo pipefail
data=/fast_data_2/MolI/molsysviewer/local_data
study=qualification/pre-1.0/2026-12-26-topology-reuse
grep "  $study/SHA256SUMS$" devguide/development_data.sha256 |
    (cd "$data" && sha256sum --check -)
(cd "$data/$study" && sha256sum --check SHA256SUMS)
python -B -m devtools.benchmarks.opening_baseline --reuse "$data/$study" |
    cmp - "$data/$study/summary.json"
```

On the measured revision also run
`sha256sum --check "$data/$study/sources.sha256"` at the checkout root.
The [C4 recipe](performance/topology_reuse_20261226.md#reproduce)
gives the display profile, switches and serializer inputs.

## December 27 named publication panels

Use `qualification/pre-1.0/2026-12-27-publication-panels/` for
[F3](pre_1_0_consolidation_plan.md#named-publication-panels-f3) at
`f28e4488928c08a5723e8334477df39e2efea6e2`. Verify `SHA256SUMS` in the
directory and `sources.sha256` from the checkout at that revision.
The [print checklist](pre_1_0_human_review.md#print-proofs) covers
`pair.png`, `grid.png` and `peptides.png`. The last image has the
publication settings in `peptides.json`. The temporary session hashes
identify that run. The sessions are regenerated from the demo inputs.

The two JUnit and pytest-receptor pairs cover 207 tests on Linux.
The [source selection](performance/opening_baseline_20261226.md) used
MolSysMT `865997f7`. The five Python processes included Qt WebEngine
6.11.2 offscreen with software rendering and Pillow 13.0.0. The module
observations in `inputs.json` cover 2,136 distinct import paths.
The source, Rust extension and editable version files were checked
separately. The human, optional Playwright and Cycles checks remain open.

**Renderer clarification, December 30.** The software description
above reflects the requested Qt configuration. The original records
lack a WebGL renderer observation. The [P7 repeats](performance/publication_panels_20261230.md)
reproduced `pair.png` with ANGLE on the RTX 2080 Ti. Forcing Mesa
gave a different image with llvmpipe. The original renderer remains
unverified.

## December 27 portable publication figures

Use `qualification/pre-1.0/2026-12-27-publication-replay/` for
[F4 and F5](pre_1_0_consolidation_plan.md#portable-publication-figures-f4-and-f5)
at [7664847c](https://git.uibcdf.org/MolI/molsysviewer/commit/7664847c928f1cb5f9ea04824777ce4a94819e67).
Check `SHA256SUMS` inside the directory and `sources.sha256` at the
matching checkout root. Open the embedded `figure.png` for
[print review](pre_1_0_human_review.md#print-proofs). Regenerate
`native/pair.zip`, `native/plate.zip` or `peptides.zip` with
`msv.PublicationSpec.replay_views(path)`. For the other pair and plate
in `cycles/`, supply the local `blender_executable` matching the
4.5.17 Linux CPU build in the receipt. The ZIPs contain full molecular
sessions. The plate uses illustrative pLDDT values.

The [development source selection](performance/opening_baseline_20261226.md)
used MolSysMT `865997f7`. The 14 process observations in `inputs.json`
cover 2,829 distinct module paths including the temporary read-only
package. The Qt backend used SwiftShader. The separate Playwright
1.57.0 test used Chromium headless shell build 1200 with the Ubuntu
24.04 download on Ubuntu 26.04. No installed release claim follows.

The three test receipts cover 257 distinct passing Python cases.
`f4-hosts` includes both 181L worker tests omitted or skipped by
`f4-regression`. The 18 selected Node tests, runtime build and
TypeScript checks passed. Keep `f4-cut` and `f4-detect` separate.
They document the initial viewport failure and six expected failures
after checks were removed from a disposable copy.

## December 27 source notebook checks

Verify `qualification/pre-1.0/2026-12-27-source-notebooks/SHA256SUMS`
against [the shared manifest](development_data.sha256) before checking
`receiving.json` in that directory. It records the
[G4 controls](pre_1_0_consolidation_plan.md#notebook-and-scientific-controls-g4)
on Linux with Chrome and SwiftShader. Use the input revisions in the
record to repeat them. The source checks compared 2,193 distinct module
paths observed across the live runs against the selected inputs.
The summary contains timings, failures, browser cleanup, frame steps,
media checks and capture outcomes. Raw notebooks, session credentials,
browser profiles and ephemeral server logs are excluded.

The final successful invocations are spread across runs. Read the
individual selector results. In particular, `g4-serial` passed Movie
but failed moving setup. Only `g4-capture` covers the complete work-file
test. These are source checks before the release pair is selected.

## December 28 source checks

Use `qualification/pre-1.0/2026-12-28-g5-source-checks/` for the
[consolidation checks](pre_1_0_consolidation_plan.md#development-checks-g5).
Validate its `SHA256SUMS` against [the manifest](development_data.sha256)
before checking individual files. The records cover source revisions
`0334ce2d6177bc026c064301695519f1e1ed6096`,
`e3694c24b754840b9172aa1a8dec3b9faabb3d71` and
`1e47857e47e99492111d869a52bf37373da3aa71`. Use the individual run identities
in `browser.json` and the three import inventories. For each complete
Python run use `imports-initial.json` or `imports-e3694.json` respectively.
The last `imports.json` covers the revised runtime. Each launch of the
core browser runner started with a clean checkout. The native resize
experiment and keyboard traces are isolated reproductions.

To repeat in `MolI_dev@3.14` on Linux, start from the indicated revision
with the locked npm dependencies. Set up a temporary Python import path
with the MolSysMT and add-on sources from
`764046b687c9ae7124a448ce241abd938f4fb54b`, followed by the verified
`imageio-ffmpeg` 0.6.0 wheel contents and the MolSysViewer source root.
Use `snapshot` and `native_extension` from that MolSysMT revision's
`devtools/scripts/check_viewer_pair.py` and its shared
`qualification/cif-collection-771-20261222-3cf36e507/` wheel. Check
the wheel, Rust member and FFmpeg executable hashes in `imports-e3694.json`.
The input wheel for the encoder had SHA-256
`c7e46fcec401dd990405049d2e2f475e2b397779df2519b544b8aab515195282`.
Use a short, task-owned temporary directory for Chrome, at least 256
available tasks for the selected repeats and single-threaded native
math libraries. From the MolSysViewer root the second Python selection was

```bash
export MOLSYSVIEWER_RENDERING_DATA=/fast_data_2/MolI/molsysviewer/local_data
export MOLSYSVIEWER_PUBLICATION="$MOLSYSVIEWER_RENDERING_DATA/qualification/pre-1.0/2026-12-15-181l-publication/publication-egl"
export MOLSYSVIEWER_MOVIE_TYPES_TEST=1
python -B -m pytest -m "not qt_runtime" -n 2 --dist=loadfile --max-worker-restart=0 \
  --receptor=llm --receptor-events="$TMPDIR/events.jsonl" --junitxml="$TMPDIR/results.xml" \
  --cov-config=.coveragerc --cov=molsysviewer --cov-report="xml:$TMPDIR/coverage.xml"
```

Keep `full2.json` with `resources.json`. Each retains native pytest
counts, event and JUnit digests. The passive exit observer used
`_record_molecular_imports` from MolSysMT's
`tests/molsysviewer_molsysmt/system_panel_jupyter.py`. Compare loaded
files with their frozen bytes. Processes that skip site initialization
or do not reach normal exit are outside that observation.

From `molsysviewer/js` use `npm run build:runtime`, `npm run coverage:js`
and `npm run test:e2e:core` with Chrome and without skip overrides.
For the narrower repeats use the recorded suite lists with the harness
and entries built from the matching revision. `plot-navigation.json`
records real keyboard events in a previously exported file and
`pick-resize.json` compares native reads across layouts.
Raw browser profiles, absolute module paths and transient logs are
excluded. These summaries do not qualify an installed pair.

## December 28 P1 startup

`qualification/pre-1.0/2026-12-28-p1-startup/` contains the
[first-pick measurements and P2 profile](performance/startup_20261228.md).
MolSysViewer `4f8cda106fb67dc0d2e15b0bac0d03db545c85b8` ran with the
G5 MolSysMT source `764046b687c9ae7124a448ce241abd938f4fb54b`.
`identity.json` records the runtime and probe hashes. `origins.json`
maps the 30 measured Python processes to 2,057 distinct source and native
files checked in MolSysViewer, MolSysMT and the MolSysMT add-on. It also
records the selected dependency module digests. Other add-ons reflect
the local development environment.

Check the root digest and all 76 files before reusing the results. From
the repository root in `MolI_dev@3.14` run

```bash
data=/fast_data_2/MolI/molsysviewer/local_data
study=qualification/pre-1.0/2026-12-28-p1-startup
grep -F "  $study/SHA256SUMS" devguide/development_data.sha256 | (cd "$data" && sha256sum -c -)
(cd "$data/$study" && sha256sum -c --quiet SHA256SUMS)
python -B -m devtools.benchmarks.startup_receiving "$data/$study"/{jupyter,qt}-*/
```

The 12 launch directories include the source and native atom witnesses,
timing events, memory samples and sanitized provenance. `trials.json`
summarizes the 24 openings. `preparation.json`, `providers.json` and
`empty-control.json` cover the independent Python controls.
`session-stages.json` preserves six HP35 reconstructions and the two
separate object checks. `history.json`, `dispatch.json` and
`attempts.json` cover C5 replay, paused-canvas preflights and excluded
attempts. Keep browser profiles, connection settings and raw logs out
of this shared area.

## December 28 H5MSM reader

`qualification/pre-1.0/2026-12-28-h5msm-806/` records the
[standalone conversion check](performance/startup_20261228.md#independent-h5msm-conversion)
for [MolSysMT #806](https://git.uibcdf.org/MolI/molsysmt/issues/806).
Check the directory manifest against [the inventory](development_data.sha256)
and verify the three JSON files. `inputs.json` identifies MolSysMT
`673ea04666748dedeb780a40927e18adf67f7839`, the original HP35 archives,
the extracted H5MSM files and the independent coordinate fixtures.
`files.json` contains the 906 loaded MolSysMT file hashes common to
all nine processes. The Rust extension was available and remained
unloaded. In `runs.json`, the six `main-` records are reference timings.
The three `probe-` records add Python monitoring to the second call
only. Stage times are inclusive and recorded in milliseconds.

## December 28 ordered identity

`qualification/pre-1.0/2026-12-28-p2-identity/` contains the
[P2 comparison](performance/startup_20261228.md#ordered-atom-identity).
Verify its manifest against [the inventory](development_data.sha256)
and check all nine JSON files before use. `inputs.json` separates the
pilot, paired revisions, native producer, observation scripts, fixture
hashes and integration tree. `sessions.json` lists twelve timed launches
in order. `files.json` holds the verified module inventories referenced by
the launches and `queries.json`. Use `encoding.json` for the separate six
JSON timing controls. `checks.json` records the focused test results and
`notes.json` identifies excluded attempts. Times inside a stage overlap.

### Length conversions

The two `puw-*.json` files cover [PR #429](https://git.uibcdf.org/MolI/molsysviewer/pulls/429)
independently. The registered guide matched PyUnitWizard
`7f46e4ce76243870e4bd065e0ff78ef5d03f864c` byte for byte. The source
control at `e26492d6eace02d64307b99e214d533be41fffe6` converted an integer
array entry of 250 pm to just below 0.25 nm. The newer source kept the
strict comparison consistent for signed, unsigned and floating arrays.
Both versions placed the tested section points correctly in dialanine.
Inputs that lose integer precision followed Pint's conversion path.
The controls used isolated source trees with version stamps checked
against Git after an initial run picked up stale editable metadata.
The guide update leaves runtime pins unchanged.

## December 28 HP35 lifetime

`qualification/pre-1.0/2026-12-28-p2-lifetime/` holds the
[interruption and delivery trials](performance/opening_lifetime_20261228.md).
Verify its manifest against [the inventory](development_data.sha256)
and check every file from inside the receipt. The three MolSysViewer
sources are `68bdd4aa`, `7aec0ddd` and `0d3b06df`. All use the MolSysMT
development source `d484bc257`. See `inputs.json` for full revisions,
native provenance, fixture hashes, order and units.

`kernels.json` covers six independent IPython kernels. The 24 sender
trials in `delivery.json` alternate binary and fallback routes. The
twelve fallback trials in `paired.json` alternate source revisions.
`stages.json` contains the two separate timing probes. `kernel-files.json`
and `delivery-files.json` retain the verified inventory for each measured
revision. `frozen.json` restricts the original
input inventories to observed modules for replay. The `*.py.txt`
files record the exact one-off observers. Review them before copying
them to scratch. `checks.json` records the targeted regression runs,
including intentional failures before each fix. The independent `receive`
run used the integrated MolSysMT source `d02ab624`. Its file inventory
and tree are in `integrated-files.json`.

## December 29 HP35 sender

`qualification/pre-1.0/2026-12-29-p2-sender/` holds the
[session and transfer comparison](performance/hp35_sender_20261229.md).
Verify the manifest against [the inventory](development_data.sha256)
and run `sha256sum --check SHA256SUMS` inside that directory. Also
verify the [December 28 receipt](#december-28-hp35-lifetime) before
reusing its unchanged `delivery.py.txt` observer. Use scratch copies of
the reviewed observers and read the molecular inputs in place.

The original MolSysViewer source was `8e67b59b`. The updated sender
was `665d8dbf`. The MolSysMT revisions were `d02ab624` and `77bb6c10`.
`inputs.json` records full revisions, observers, limits and exclusions.
`frozen.json` records the verified inputs and hashes for the files
actually loaded in the exported revisions. `recovery.json` lists the
twelve session trials. `sender.json` lists the 24 deliveries and
`diagnostics.json` keeps the separate stage and release profiles.
The two exploratory runs marked `probe` used an intermediate working
tree. They are excluded from the comparisons. The `*-files.json`
inventories identify imports by path within their source exports.
`checks.json` separates the overlapping pytest selections, including
the deliberate regression check for the original duplicate read.

## December 29 cold tabs and HP35 projections

`qualification/pre-1.0/2026-12-29-tabs-and-819/` retains the
[181L switches](performance/cold_tabs_20261229.md) and the
[HP35 projection repeat](performance/hp35_sender_20261229.md#receiving-the-faster-projections).
Verify `SHA256SUMS` against [the inventory](development_data.sha256)
and run `sha256sum --check SHA256SUMS` in that directory.

`inputs.json` records the revisions, driver files and limits.
`tabs.json` preserves the six browser runs, including the four
exploratory probes, the original summary status and the corrected
offline summary. Tab IDs use A and B after checking the actual
controllers. `baseline-inputs.json` replaces local paths with module
names and retains their hashes. The four `*.mjs.txt` files are isolated
test observers. Review them before copying to scratch. The notebook
export used MolSysMT `77bb6c10` without a generated version file.

`frozen.json` holds the HP35 source and input inventories.
`sender.json` records the six trials and two profiles in order.
`sender-files.json` records the per-side hashes observed in all four
processes on each side. Verify the [earlier receipts](#december-29-hp35-sender)
before reusing the same Python observers. `checks.json` includes the
guide sync and overlapping targeted test runs. Private test parameter
values are omitted. The installed pair remains a separate decision.

## December 29 picking and camera controls

`qualification/pre-1.0/2026-12-29-p3-interaction/` retains the
[181L JupyterLab observations and replay](performance/interaction_181l_20261229.md#repeat).
Check `SHA256SUMS` against [the inventory](development_data.sha256)
before verifying the individual files. Each of `steady1`, `steady2`
and `steady3` contains the command outcome, module hashes, source
structure, browser events and two kernel selections. Paths and process
IDs were removed. Each launch has its own view label after verifying
identity in the original records. `summary.json` is reproducible
from these three directories.

`inputs.json` identifies the production and observer revisions.
`excluded.json` keeps setup attempts and failures outside the
statistics. `close.json` covers two isolated close sequences and
the standard startup check. `checks.json` records the focused tests.
`steps.json` and `steps_modules.json` record two exported-page runs,
including the popup, warning scope, relative timings and file hashes.
Review the scripts stored as text before using them in fresh scratch.
The recorded performance applies only to development on software.

## December 29 Studio hierarchy

`qualification/pre-1.0/2026-12-29-p3-studio/` contains the
[nine Studio runs and replay](performance/studio_181l_20261229.md#repeat-the-studio-observation).
Verify `SHA256SUMS` against [the inventory](development_data.sha256)
and check the member hashes before opening the data. Keep the
[previous receipt](#december-29-picking-and-camera-controls)
available to reproduce the frozen environment.

Each `series*`, `layers*` or `comparison*` directory contains kernel
and browser observations, module hashes, the selection witness and
the command outcome. A launch label replaces IDs after checking
ownership and uniqueness. `summary.json`, `layers-summary.json`
and `comparison-summary.json` hold separate statistics. `pressure.json`
records host CPU and memory pressure before and after each run.
`inputs.json` and `variants.json` identify revisions, probe hashes,
the launch order and reference errors. `checks.json` records focused
tests. Overlapping test runs share cases.

`units.json` identifies the development wheel built from PyUnitWizard
tag `0.29.7` at `9438a918b25ea453e5ccfd63a9b161aa2bf9f1c7`.
Its hash is `1e5d8cb7d09db6abaa4978e4c5a409cdede220a308d7e17a4ce44707e6a1e260`.
For the [isolated setup](units_and_quantities.md#isolated-source-check-on-ixtlilton)
inspect the reader copy script `cohost.py.txt`. The optional
`quantities` backend was used only for unit checks. The
`*challenge.json` files describe rejected copies of accepted runs.
Inspect `mutations.py.txt` before replay in fresh scratch.

Treat all of `prior/` as excluded evidence. It includes earlier
calibrations, a control lookup timeout, an observer expecting the
wrong label representation, six older complete launches and one
operator interruption. `metadata-drift.json` records a closing check
failure with inconsistent module and distribution versions.

## December 29 loaded canvas

`qualification/pre-1.0/2026-12-29-p3-canvas/` holds the
[six canvas runs and replay](performance/canvas_181l_20261229.md#repeat-on-ixtlilton).
Verify `SHA256SUMS` against [the inventory](development_data.sha256)
before checking its 79 members. The driver at
`e3cee304785327e37a731eccc5b5b7bd0bd14a12` preserves the package at
`733b9b231b34ad100ad5a171635e4e1e3a30e234`. Keep both the
[Studio receipt](#december-29-studio-hierarchy) and the
[initial canvas receipt](#december-29-picking-and-camera-controls)
for their frozen inputs. The PyUnitWizard wheel remains in the Studio
directory.

`inputs.json` records revisions, hashes and limits. `variants.json`
records launch order and reference errors. Each of `layers1` through
`layers3` and `comparison1` through `comparison3` retains seven records
including the two kernel selections and the browser observations.
Launch labels replace the original IDs after ownership checks.
Use the two separate summaries, `pressure.json` and `checks.json` to
review timings, host conditions and focused tests. `challenges.json`
records 62 rejected mutations and one rejected mix of scenes.

Exclude `diagnostics/` from the timings. It holds the two Studio
calibrations, their event traces and two short canvas checks.
`exposure.patch.txt` and `short.patch.txt` apply independently to the
test drivers at `733b9b23` in scratch. Review the scripts and patches
before replaying them.

## December 29 trajectory and Movie

The [P4 study](performance/trajectory_20261229.md#replay) uses
`qualification/pre-1.0/2026-12-29-p4-trajectory/`. Check the
[manifest](development_data.sha256) and all 29 files before replay.
The [Studio receipt](#december-29-studio-hierarchy) supplies the
isolated unit provider. The initial Movie package is `8407a860`.
The driver is `237d506c` and the corrected runtime is `b2337c7f`.
The two `movie-launcher.*.txt` patches reproduce the exact launchers
before the plot profile was added. Apply them only to scratch copies.

The six directories retain the raw timings and command outcomes.
Use `summary.json` for Movie and `plot-summary.json` for the slider.
`inputs.json` records revisions and hashes. `diagnostics.json` records
excluded pilots. `checks.json` includes the initial test failure and
the passing repeat. `challenges.json` holds 22 rejected alterations.
The three cache records, their summary and `cache_probe.py.txt`
document eviction and return. `transport.json` holds nine Python
preparation runs.

## December 29 scientific operations

The [P5 study](performance/scientific_20261229.md#replay) uses
`qualification/pre-1.0/2026-12-29-p5-science/`. Verify the
[inventory](development_data.sha256) and all 21 members.
The [Studio receipt](#december-29-studio-hierarchy) supplies the
isolated provider. The driver at `36d240bd` uses the package at
`da461b64`. The exporter change is `43fcc9ec`.

The three `live*` directories hold the notebook observations and
outcomes. Use `summary.json` and `challenges.json` for the verified
measurements and twelve rejected changes. The detector and residency
records are `buch.json`, `reuse.json` and `churn.json`.
Both history cases have three initial samples and three repeats with
the `new-` prefix. The two `history-*` records and `history.py.txt`
describe the stage profiles. See `inputs.json` for hashes and
`checks.json` for the focused tests.

### December 29 wide queries and OpenCASTp

The [P5 follow-up](performance/wide_queries_20261229.md#replay) uses
`qualification/pre-1.0/2026-12-29-p5-query/`. Check the
[inventory](development_data.sha256) and all 24 entries.
The `reuse*` and `churn*` records contain the profiles.
The `control*` and `final*` records compare the two MolSysMT
trees. Each `live*` directory contains one JupyterLab observation
and the process outcome. See `inputs.json` for source and module
hashes and `checks.json` for test counts and setup exclusions.
Run `python -B verify.py.txt` to reproduce `summary.json`.

## December 29 Vulkan tabs and windows

The [P6 observation](performance/vulkan_tabs_20261229.md#replay)
uses `qualification/pre-1.0/2026-12-29-p6-tabs/`. Verify the
[inventory](development_data.sha256) and all 30 entries. The
directories `tabs`, `trace` and `prefix` hold three independent
30-switch observations. The last two include the draw request
timestamp and the last includes individual operation intervals.
The inputs record the driver, package and provider revisions.
Stable A and B labels replace the verified host identifiers.

The window records cover both popup combinations, independent
collections and recovery. The lifetime record covers 60 controllers.
See `checks.json` for the setup exclusions and test counts.
Run `verify.py.txt` with MolSysViewer on the Python path to repeat
the three reductions and verify the window and lifetime summaries.

## December 29 selection and section timing

The [P5 and P6 follow-up](performance/selection_section_20261229.md#repeat)
uses `qualification/pre-1.0/2026-12-29-selection-section/`.
Check the [inventory](development_data.sha256) and all 51 entries.
The `reverse*`, `warm*` and `active*` folders hold the nine
OpenCASTp observations. The `control` and `motion` folders
hold the first comparison. Their counterparts with suffix `2`
include the two pointer gestures. `inputs.json` records image
digests after the original PNG comparisons, module hashes and
the source revisions. The archived observers are scratch scripts.
Review them before use. Run `verifyS.py.txt` with MolSysViewer
on the Python path to reproduce `summary.json`.

## December 30 first mark

The [selection and context loss report](archive/first_selection_vulkan_context_loss.md)
uses `qualification/pre-1.0/2026-12-30-first-mark/`. Check the
[inventory](development_data.sha256) and the 28 entries. The
three `warm*` folders contain the successful software observations.
The remaining six folders contain Vulkan failure summaries, including
the original browser control, the bare 181L control and the guard.
The receipts omit paths, kernel IDs and request identifiers.
The scratch scripts for bare selection, disabled occlusion and program
inspection are text files. Review them before reuse. Verify the data
and reproduce `summary.json` from the receipt directory.

```bash
sha256sum --check --quiet SHA256SUMS
python -B verify.py.txt
```

## December 30 minimal marking case

The [one-atom reduction](archive/first_selection_vulkan_context_loss.md#minimal-reproduction)
uses `qualification/pre-1.0/2026-12-30-minimal-mark/`.
Check the [inventory](development_data.sha256) and all 36 entries.
The six notebook folders contain the selection and context
observations. The native records include the original comparison,
antialiasing and compositor controls, the pass and mask probes,
the trace and the checked guard. `inputs.json` includes the
native source hashes, the bundle identities and GPU samples.
The diagnostic scripts are text files. Review them before reuse.
Run `python -B verify.py.txt` in the receipt directory to reproduce
`summary.json`. A true value records context loss.

## December 30 marking depth

The [#433 resolution](archive/first_selection_vulkan_context_loss.md#resolution)
uses `qualification/pre-1.0/2026-12-30-mask-depth/`. Check the
[inventory](development_data.sha256) and all 31 entries. Run
`python -B verify.py.txt | cmp - summary.json` in that directory.
The verifier checks the native trials, the four notebooks with
OpenCASTp, pixel hashes and focused tests. Inspect `bare.json`
for the two further notebooks with the original bare 181L driver
from [the first study](#december-30-first-mark). The two runs in
`camera.json` use the extended guard. That file records the
updated driver hashes, three camera snapshots per run and the
process cleanup results.

For a fresh run, use the [device and browser setup](performance/vulkan_tabs_20261229.md#replay)
and the [notebook guard](archive/first_selection_vulkan_context_loss.md#reproduction-and-acceptance).
The receipt identifies the runtime, imported files and 1,034
native modules in `inputs.json`. The installed npm package is
Mol* 5.13.1. The local source checkout on `master` at `3e4c9b428`
and tag `v5.13.1` at `a4e9cc79415213263090ee47bf380d2a33e0118e`
serve as references.

For the pixel comparison, review the text probes first. From the
checkout, copy `occlusion.ts.txt` and `occlusion.mjs.txt` into
`$W/native` without the final `.txt`, in a fresh scratch directory.
Use the verified software environment for both reference captures.
The second launch uses the dedicated GPU with the Vulkan device
settings above. Check the process and PCI device for that launch.

```bash
export W PW_CHROMIUM_BIN=/usr/bin/google-chrome
node molsysviewer/js/scripts/build-molstar-probe.mjs \
    "$W/native/occlusion.ts" "$PWD/molsysviewer/js/node_modules/molstar" \
    "$W/native/stock.js" 5.13.1 iife Native
node --input-type=module <<'JS'
import { build } from './molsysviewer/js/node_modules/esbuild/lib/main.js';
import { molstarCompatibilityPlugin } from './molsysviewer/js/scripts/molstar-compatibility.mjs';
const root = process.env.W + '/native';
await build({
    entryPoints: [root + '/occlusion.ts'], outfile: root + '/patched.js',
    nodePaths: [process.cwd() + '/molsysviewer/js/node_modules'],
    bundle: true, format: 'iife', globalName: 'Native',
    plugins: [molstarCompatibilityPlugin()],
});
JS
node "$W/native/occlusion.mjs"
```

Run `MSV_NATIVE_GPU=1 node "$W/native/occlusion.mjs"` with the
GPU environment. Compare decoded RGBA hashes within the software
pair and compare each GPU marking with the initial image. The
receipt retains the hashes and changed pixel counts in
`pixels.json`. The diagnostic scripts in the receipt use fresh
browsers, including deliberate losses on the original provider.
Run them only with isolated graphics resources.

## December 30 cold tab work

The [P6 measurements](performance/cold_tab_work_20261230.md)
use `qualification/pre-1.0/2026-12-30-cold-work/`. Check the
[inventory](development_data.sha256) and all 54 entries. The
six folders contain 30 switches each. `control` uses the standard
observer. `trace1` through `trace3` include incoming messages and
scene witnesses. `detail` and `commit` isolate the synchronous
work during the initial fit. The original host identifiers were
checked and replaced with A and B.

The receipt records input and observer hashes, GPU sample counts,
image digests, verified camera and clip states, controller release
and process cleanup. The scratch observers are text files.
From the checkout, set `R` to the verified directory and run
`PYTHONPATH="$PWD" python -B "$R/verify.py.txt" | cmp - "$R/summary.json"`.
The verifier repeats both reductions and checks the reference
images by digest. Read the [replay instructions](performance/cold_tab_work_20261230.md#replay)
for live measurements.

## December 30 tab programs

The [native program study](performance/cold_tab_programs_20261230.md)
uses `qualification/pre-1.0/2026-12-30-tab-programs/`. Check the
[inventory](development_data.sha256) and all 68 entries. The two
native probes and three paired comparisons cover 240 switches.
The record includes the two observers, the isolated build recipe,
the activation check, the native picking result and the input,
reference image and driver hashes. The proposed adapter is
stored as text for replay outside the product runtime.

From the checkout, set `R` to the verified directory and run
`PYTHONPATH="$PWD" python -B "$R/verify.py.txt" | cmp - "$R/summary.json"`.
The verifier checks the native program counts, geometry witnesses,
both reductions, the paired differences and the separate software
control. Read the [live replay](performance/cold_tab_programs_20261230.md#replay)
before building the experiment.

## December 30 session and project recovery

The [P7 recovery study](performance/session_project_20261230.md)
uses `qualification/pre-1.0/2026-12-30-p7-project/`. Check the
[inventory](development_data.sha256) and all 22 entries. The
six Python runs and three JupyterLab runs include raw timing,
camera, frame, selection and coordinate witnesses. The original
files come from [the 181L reference](#december-24-collection-renderer-comparison)
and [the mixed project](#december-24-collection-windows-and-projects).
The new archives and
PNGs are represented by hashes. The records include changed
pixel counts and the failed publication checks.

Review the three diagnostic drivers before running them.
Set `R` to the verified directory and run
`python -B "$R/verify.py.txt" | cmp - "$R/summary.json"`.
Each timing series lists three observations followed by the
median. The [live replay](performance/session_project_20261230.md#replay)
uses fresh output folders.

## December 30 standalone HTML

The [P7 HTML study](performance/standalone_html_20261230.md)
uses `qualification/pre-1.0/2026-12-30-p7-html/`. Check the
[inventory](development_data.sha256) and all 21 entries. The
three original and three corrected exports have separate Python
and browser records. The files retain page and image hashes,
pixel counts, the device samples, the failed write and retry,
and the focused test results. The [session study](#december-30-session-and-project-recovery)
supplies the reference state and images.

Set `R` to the verified directory and run
`python -B "$R/verify.py.txt" | cmp - "$R/summary.json"`.
Review the [replay](performance/standalone_html_20261230.md#replay)
before running the drivers in fresh scratch space.

## December 30 marked PNG

The [P7 PNG study](performance/marked_png_20261230.md) uses
`qualification/pre-1.0/2026-12-30-p7-png/`. Verify the
[inventory](development_data.sha256) and all 20 entries. The
original `03e5d303` records include the repeat, render-target
checksums and texture trace. The three `4174c981` runs retain
kernel and browser timings, camera, frame, coordinates, marker
and image hashes, cancellation and failed publication checks.
The preliminary probe contributes only image hashes.

Set `R` to the verified directory and run
`python -B "$R/verify.py.txt" | cmp - "$R/summary.json"`.
The [replay](performance/marked_png_20261230.md#replay) uses
the [session inputs](#december-30-session-and-project-recovery).

## December 30 publication panels

The [P7 panel study](performance/publication_panels_20261230.md)
uses `qualification/pre-1.0/2026-12-30-p7-panels/`. Verify the
[inventory](development_data.sha256) and all 30 entries. The
`ref1` through `ref3` and `one` through `three` records include
composition, replay, camera, panel and bundle hashes. The separate
probes identify the renderer and the environment variable that
changes the output. Use the [December 27 PNG](#december-27-named-publication-panels)
as the reference. The figures and ZIPs are represented by hashes.

Set `R` to the verified directory and run
`python -B "$R/verify.py.txt" | cmp - "$R/summary.json"`.
Review the [replay](performance/publication_panels_20261230.md#replay)
before running the drivers in fresh scratch space.

## December 30 vector publication

The [P7 vector study](performance/publication_vectors_20261230.md)
uses `qualification/pre-1.0/2026-12-30-p7-vector/`. Verify the
[inventory](development_data.sha256) and all 18 entries. The
three runs per revision cover both TcTIM layouts. The records
include timings, output hashes, PDF text boxes, image hashes
and release of the proof. The large-output control records
the uncached path. The [print review](#december-21-publication-review-at-178-mm)
supplies the reference PDFs and input paths.

Set `R` to the verified directory and run
`python -B "$R/verify.py.txt" | cmp - "$R/summary.json"`.
Review the [replay](performance/publication_vectors_20261230.md#replay)
before running the drivers in fresh scratch space.

## December 31 video and recovery

The [P7, P8 and P4 study](performance/movie_recovery_20261231.md)
uses `qualification/pre-1.0/2026-12-31-p7-movie/`. Verify the
[inventory](development_data.sha256) and all 115 entries. The record
contains native Movie observations, structural Cycles inputs and
receipts, camera and heap histories, device samples, keyboard trials,
the public contract check and disposable maintenance rehearsals.
The `exact` series is the automatic camera check on `78a1a98e`.
The `fixed` keyboard series uses `b227bd9c`.

Set `R` to the verified directory and run
`python -B "$R/verify.py.txt" | cmp - "$R/summary.json"`.
Read the [replay](performance/movie_recovery_20261231.md#replay)
before using the recorded launchers in fresh scratch space.

## December 31 navigation and recovery

The [navigation study](performance/navigation_recovery_20261231.md)
uses `qualification/pre-1.0/2026-12-31-navigation-recovery/`.
Verify its `SHA256SUMS` against the tracked manifest, then all
listed files from the receipt directory. From this checkout set
`R` to that verified directory, activate `MolI_dev@3.14` and run

```bash
PYTHONPATH="$PWD" python -B "$R/verify.py.txt" | cmp - "$R/summary.json"
```

The receipt keeps the measured data, source identities, observer
copies, local checks, failure witnesses and bounded launch recipes.
Follow the [replay notes](performance/navigation_recovery_20261231.md#replay)
before using the scripts. Browser profiles, environments, temporary
builds and Jupyter server files are disposable.

## December 31 transfer ownership

The [transfer and Studio study](performance/transfer_ownership_20261231.md)
uses `qualification/pre-1.0/2026-12-31-transfer-ownership/`. It covers
the 181L tab, camera and selection probes, six ordinary HP35 launches,
interrupted delivery and JSON recovery, 30 JupyterLab recovery cycles
and the maintenance controls. Run from this checkout in `MolI_dev@3.14`.

```bash
set -eo pipefail
root=/fast_data_2/MolI/molsysviewer/local_data
rel=qualification/pre-1.0/2026-12-31-transfer-ownership
R="$root/$rel"
grep -F "  $rel/SHA256SUMS" devguide/development_data.sha256 | (cd "$root" && sha256sum -c -)
(cd "$R" && sha256sum -c --quiet SHA256SUMS)
PYTHONPATH="$PWD" python -B "$R/verify.py.txt" | cmp - "$R/summary.json"
```

See the [replay](performance/transfer_ownership_20261231.md#replay)
for fresh runs. The receipt keeps two diagnostics without positive
SM samples separate from their qualified repeats.

## December 31 structure replacement

The [replacement and interaction study](performance/replacement_20261231.md)
compares HP35 under interruption, 181L cold tabs, sustained camera
input and retained objects after closing notebook outputs. The 388
files include failed launches and deliberately failing regression
checks. Use Linux and `MolI_dev@3.14` with the observer at
`c451f33b2251d2b1ef58c8982e1af7b34c76b1cf` and product code at
`c4b205332da8c56b8a824a1c7f4b6fc44c425773`.

```bash
set -eo pipefail
root=/fast_data_2/MolI/molsysviewer/local_data
rel=qualification/pre-1.0/2026-12-31-replacement
R="$root/$rel"
grep -F "  $rel/SHA256SUMS" devguide/development_data.sha256 | (cd "$root" && sha256sum -c -)
(cd "$R" && sha256sum -c --quiet SHA256SUMS)
PYTHONPATH="$PWD" python -B "$R/verify.py.txt" | cmp - "$R/summary.json"
```

Follow the [replay](performance/replacement_20261231.md#replay) for
fresh trials. Driver paths point to temporary directories that were
retired after verification. Keep raw JupyterLab heaps and browser
profiles out of shared data.

## December 31 tab recovery

The [cold tab recovery study](performance/tab_recovery_20261231.md)
uses product `351ed8fff8850bb2d66167f5e35416079dffed4a` and receiver
`1b20396341618f928d8725478e802c188c3ea02c`. Its 214 files include
successful and failed launches, program analysis, controlled context
loss and weak references. Replay in `MolI_dev@3.14` from the checkout.
The two earlier series supply the original program traces and 181L
reference packets.

```bash
set -eo pipefail
root=/fast_data_2/MolI/molsysviewer/local_data
for name in 2026-12-30-tab-programs 2026-12-31-replacement 2026-12-31-tab-recovery; do
    rel=qualification/pre-1.0/$name
    grep -F "  $rel/SHA256SUMS" devguide/development_data.sha256 | (cd "$root" && sha256sum -c -)
    (cd "$root/$rel" && sha256sum -c --quiet SHA256SUMS)
done
R="$root/qualification/pre-1.0/2026-12-31-tab-recovery"
PYTHONPATH="$PWD" python -B "$R/verify.py.txt" | cmp - "$R/summary.json"
```

Use the [replay procedure](performance/tab_recovery_20261231.md#replay)
for fresh trials. Driver copies document the run settings and refer
to retired scratch directories. Keep raw JupyterLab and browser logs
out of the shared receipt.

## January 1 speed and maintenance

The [development report](performance/speed_decisions_20270101.md) uses
`qualification/pre-1.0/2027-01-01-speed-maintenance/`. MolSysViewer
`70d4aaf5bf6f1aade61ca369e1c0dba426e6b9a8` is the baseline and
`d019f7aec15ef6762bc14f275f1abe8f79861e95` the final package tree.
`9d03d56f8c5bfcd373f026d5e615ad46971e4b5b` fixes the notebook guard.
MolSysMT `9c8625639843ccdc9ae5f2f5db2f957a5487ef1a`, Recorda
`90017534c0d4019111f143f5b25c0301a901bb5a` and PyUnitWizard 0.29.7
stay fixed. The new runtime SHA-256 is
`4ebbfd12af1e618ebfc402eecc9b1d806947cbda7c7c41da50277cf8002e4425`.

The 159 files include 47 process witnesses, HP35 observations, scope
and failure records, the original driver copies and an offline verifier.
The source exports use explicit version stamps. Both sides carry the
same baseline MolSysViewer stamp. Use the loaded file hashes and Git
trees in `provenance.json` to identify the code. The packet witnesses
refer to existing shared sessions. No journals or server profiles are
required. The sensitivity replay also reads the December 31 tab data.

Run from the checkout with `MolI_dev@3.14` and shell pipeline failure
propagation enabled.

```bash
root=/fast_data_2/MolI/molsysviewer/local_data
rel=qualification/pre-1.0/2027-01-01-speed-maintenance
R="$root/$rel"
grep -F "  $rel/SHA256SUMS" devguide/development_data.sha256 | (cd "$root" && sha256sum -c -)
(cd "$R" && sha256sum -c --quiet SHA256SUMS)
python -B "$R/verify.py.txt" | cmp - "$R/summary.json"
PYTHONPATH="$PWD" python -B "$R/sensitivity.py.txt" | cmp - "$R/sensitivity.json"
python -B "$R/history.py.txt" | cmp - "$R/history.txt"
```

## January 1 tab activation

The [181L diagnostic](performance/tab_activation_20270101.md) uses
`qualification/pre-1.0/2027-01-01-tab-activation/` and the verified
[December 31 controls](#december-31-tab-recovery). Each scene has six
switches. The receipt includes the two-canvas software control, the
source and driver recipes, browser and kernel results, and the reducer.
The paths in the receipts identify the retired scratch directory.
Run from the checkout in `MolI_dev@3.14`.

```bash
set -o pipefail
root=/fast_data_2/MolI/molsysviewer/local_data
rel=qualification/pre-1.0/2027-01-01-tab-activation
R="$root/$rel"
rg -F "  $rel/SHA256SUMS" devguide/development_data.sha256 | (cd "$root" && sha256sum -c -)
(cd "$R" && sha256sum -c --quiet SHA256SUMS)
PYTHONPATH="$PWD" python -B "$R/verify.py.txt" | cmp - "$R/summary.json"
```

## January 1 ownership review

Use `qualification/pre-1.0/2027-01-01-ownership-review/` for the
[collection review](performance/ownership_review_20270101.md).
The summary lists every passing pytest case, the three browser results,
the recorded module origins and the hashes of the receiving scripts.
The original paths identify retired scratch. Check the manifest before
using the text recipes.

```bash
root=/fast_data_2/MolI/molsysviewer/local_data
rel=qualification/pre-1.0/2027-01-01-ownership-review
R="$root/$rel"
rg -F "  $rel/SHA256SUMS" devguide/development_data.sha256 | (cd "$root" && sha256sum -c -)
(cd "$R" && sha256sum -c --quiet SHA256SUMS)
```

## January 1 Chrome 159.0.8154.112 on the RTX

The [headless repeat](pending_bugs/vulkan_collection_activation.md#january-1-headless-repeat)
uses `qualification/pre-1.0/2027-01-01-vulkan-chrome112/`.
The four small controls and four notebooks retain their individual
outcomes. The preparation and launch scripts refer to retired scratch.
Run the offline check from this checkout in `MolI_dev@3.14`.

```bash
set -o pipefail
root=/fast_data_2/MolI/molsysviewer/local_data
rel=qualification/pre-1.0/2027-01-01-vulkan-chrome112
R="$root/$rel"
rg -F "  $rel/SHA256SUMS" devguide/development_data.sha256 | (cd "$root" && sha256sum -c -)
(cd "$R" && sha256sum -c --quiet SHA256SUMS)
PYTHONPATH="$PWD" python -B "$R/verify.py.txt" | cmp - "$R/summary.json"
```

## January 1 HP35 on ANGLE

The [HP35 study](performance/hp35_angle_20270101.md) uses
`qualification/pre-1.0/2027-01-01-hp35-angle/`. The receipt includes
six independent launches, the original and fixed-camera PNGs, graphics
process samples, two Python profiles and four discovery observations.
Verify the manifest and replay from the checkout in `MolI_dev@3.14`.

```bash
set -o pipefail
root=/fast_data_2/MolI/molsysviewer/local_data
rel=qualification/pre-1.0/2027-01-01-hp35-angle
R="$root/$rel"
rg -F "  $rel/SHA256SUMS" devguide/development_data.sha256 | (cd "$root" && sha256sum -c -)
(cd "$R" && sha256sum -c --quiet SHA256SUMS)
PYTHONPATH="$PWD" python -B "$R/verify.py.txt" | cmp - "$R/summary.json"
```

## January 1 first scientific use

The [first-use study](performance/first_scientific_use_20270101.md)
uses `qualification/pre-1.0/2027-01-01-first-scientific-use/`.
The 12 records contain stage clocks, registration order, module
origins and hashes. The text recipes refer to retired scratch paths.
Run the offline reducer from the checkout in `MolI_dev@3.14`.

```bash
set -o pipefail
root=/fast_data_2/MolI/molsysviewer/local_data
rel=qualification/pre-1.0/2027-01-01-first-scientific-use
R="$root/$rel"
rg -F "  $rel/SHA256SUMS" devguide/development_data.sha256 | (cd "$root" && sha256sum -c -)
(cd "$R" && sha256sum -c --quiet SHA256SUMS)
python -B "$R/verify.py.txt" | cmp - "$R/summary.json"
```

## January 2 integrated first use

The [integrated study](performance/integrated_first_use_20270102.md)
uses `qualification/pre-1.0/2027-01-02-integrated-first-use/`.
The receipt contains 14 Python observations, two scientific records,
two JupyterLab comparisons, JUnit results, logs and text recipes.
Run the offline reducer from the checkout in `MolI_dev@3.14`.

```bash
set -o pipefail
root=/fast_data_2/MolI/molsysviewer/local_data
rel=qualification/pre-1.0/2027-01-02-integrated-first-use
R="$root/$rel"
rg -F "  $rel/SHA256SUMS" devguide/development_data.sha256 | (cd "$root" && sha256sum -c -)
(cd "$R" && sha256sum -c --quiet SHA256SUMS)
python -B "$R/verify.py.txt" | cmp - "$R/summary.json"
```

## January 2 startup palettes

The [startup study](performance/startup_palettes_20270102.md) uses
`qualification/pre-1.0/2027-01-02-startup-palettes/`. The receipt
contains 36 startup observations, six form checks, four colour
catalogues, the tested modules, recipes and three summaries.

```bash
set -o pipefail
root=/fast_data_2/MolI/molsysviewer/local_data
rel=qualification/pre-1.0/2027-01-02-startup-palettes
R="$root/$rel"
rg -F "  $rel/SHA256SUMS" devguide/development_data.sha256 | (cd "$root" && sha256sum -c -)
(cd "$R" && sha256sum -c --quiet SHA256SUMS)
for suffix in '' _batch _form; do
    python -B "$R/verify$suffix.py.txt" | cmp - "$R/summary$suffix.json" || exit 1
done
```

## January 2 media and discovery

The [discovery study](performance/media_discovery_20270102.md)
retains nine automatic starts and six preload observations under
`qualification/pre-1.0/2027-01-02-media-discovery/`.

```bash
set -o pipefail
root=/fast_data_2/MolI/molsysviewer/local_data
rel=qualification/pre-1.0/2027-01-02-media-discovery
R="$root/$rel"
rg -F "  $rel/SHA256SUMS" devguide/development_data.sha256 | (cd "$root" && sha256sum -c -)
(cd "$R" && sha256sum -c --quiet SHA256SUMS)
python -B "$R/verify.py.txt" | cmp - "$R/summary.json"
```

## January 2 TopoMT discovery

The [first pocket comparison](performance/topomt_discovery_20270102.md)
uses MolSysViewer `6ee5b9af`, MolSysMT `cdeb956ec` and TopoMT
`70572838`. The receipt retains six kernel observations, the public
surface comparison, two focused test reports and the replay scripts.
`topomt.patch` is the measured change. Use `delivery.patch` for review
in TopoMT. The only difference is one blank line in `payloads.py`.

```bash
set -o pipefail
root=/fast_data_2/MolI/molsysviewer/local_data
rel=qualification/pre-1.0/2027-01-02-topomt-discovery
R="$root/$rel"
rg -F "  $rel/SHA256SUMS" devguide/development_data.sha256 | (cd "$root" && sha256sum -c -)
(cd "$R" && sha256sum -c --quiet SHA256SUMS)
python -B "$R/verify.py.txt" | cmp - "$R/summary.json"
```

## January 2 PharmacophoreMT discovery

The [aromatic match study](performance/pharmacophore_discovery_20270102.md)
uses MolSysViewer `9b49270d`, MolSysMT `cdeb956ec` and PharmacophoreMT
`12dd65fc`. The receipt includes the four-file `candidate.patch` for
provider review, 24 Python probes, four live draw observations, the
placement and comparison controls, focused test reports and scripts.

```bash
set -o pipefail
root=/fast_data_2/MolI/molsysviewer/local_data
rel=qualification/pre-1.0/2027-01-02-pharmacophore-discovery
R="$root/$rel"
rg -F "  $rel/SHA256SUMS" devguide/development_data.sha256 | (cd "$root" && sha256sum -c -)
(cd "$R" && sha256sum -c --quiet SHA256SUMS)
python -B "$R/verify.py.txt" | cmp - "$R/summary.json"
```
