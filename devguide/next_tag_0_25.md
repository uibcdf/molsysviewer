# MolSysViewer 0.25.0 work plan

**Source tag published.** Forgejo `0.25.0` points to `8d016bbc`.
This document preserves the plan and evidence for that rehearsal.
Use the [current checkpoint](checkpoints.md#resume-in-one-page) for new work.

**Proposed on 2026-12-02.** Aim for an installable pre-1.0 release with which a scientist can follow a result through a trajectory, compare structures, and hand a colleague a figure that leads back to the underlying calculation. Use the previously selected minor version `0.25.0`. Select the producer after reviewing the implementation and its dependencies. The November joint 1.0 checklist remains the reference for that later release. [Version decision](stabilization_025_preparation_20261009.md) · [Expansion work and source evidence](pre_1_0_expansion_work_plan.md) · [Joint checklist](checkpoints.md#candidate-acceptance-checklist)

The shared development data holds the rehearsal and source tag receipts in
`qualification/0.25/evidence/rehearsal-0.25/` and the seven frozen sessions in
`qualification/0.25/visual/`.
[Paths and SHA-256 manifests](development_data.md#validation-evidence)

## Maintainer decision for the 0.25.0 tag

Publish the annotated source tag `0.25.0` on the authoritative Forgejo
repository after Linux x86-64/Python 3.14 validation. The checkout, package
version, runtime and citation metadata must identify the tagged source.
Distribution artifacts, public GitHub release and DOI, macOS and Windows CI,
and visible Qt/GPU acceptance fall outside this source checkpoint. The
release workflows and their distribution plans remain available for a later
package release. Keep MolSysMT `0.23.0` as the declared dependency floor.
The enhanced contact persistence route is conditional on a MolSysMT provider
with `Interactions.temporal_presence()`. The reviewed pre-integration wheel
is development evidence for that route.

## Implementation and receiving on 2026-12-02

The maintainer brought the optional comparison, persistence map and cavity
displays into the 0.25.0 work plan. The release scope tracks each promotion
against its own validation and scientific provider contract.

The development implementation has installable Linux/Python 3.14 wheels. The
maintainer still needs to select the release source and provider. The rehearsal
used the working tree based on `acf2edd2`, including uncommitted changes, in
`MolI_dev@3.14`. The workflow outcomes below qualify the stated inputs and
surfaces.

| Research workflow | Observed outcome |
| --- | --- |
| Measurements over a trajectory | A signed pentalanine dihedral on source frames 0, 8 and 3 yielded 43.210564°, an undefined value and 55.699174°. Both neighbouring values agree with an independent projected-bond calculation. The dense API, per-frame read, active value, Studio table, plot gaps and MSV recovery have regression coverage, including distinct missing coordinates, repair and repeated extraction. [Geometry tests](../tests/test_measurement_geometry_integrity.py) · [Public API](../docs/content/user/overlays/measurements.md) |
| Return from a figure to its data | The public exporter writes a sibling MSV and a PNG carrying the session digest, pixel digest and producer's observation. An independent receiver reopened relocated files, recalculated all 103 TcTIM pairs at 8 Å (34 residues per chain, maximum discrepancy 6.3 × 10⁻¹⁵ Å or less), and reproduced the gapped torsion. Changed pixels, a wrong session and an altered scientific observation have negative controls. Two rows from the recovered interface table now produce editable residue labels, a matching legend and a two-second Movie. A failed reopen exposed a missing legend in state and MSV. The reader and writer now round-trip its labels, colours and corner, including explicit clearing and legacy states. [Downloadable workflows](../docs/content/user/cookbook/figure_export_workbench.md) · [Receiving tests](../tests/test_tctim_figure_evidence.py) |
| Follow a contact | Studio can revisit the source frames of an inspected observation. With the MolSysMT #665 review implementation, Studio also shows a selectable residue-pair map and a persistence column. The Python and browser paths expose the evaluated denominator, retain source indices and distinguish observed, evaluated-absent, unevaluated and excluded structures. Selecting a structure restores the exact participant atoms for that pair and structure. [Interaction API](../docs/content/user/overlays/interactions.md) · [Reference cases](../tests/test_interactions_scene.py) |
| Compare and select | The installed widget and popup recovered independent cameras for two frames of one trajectory. Native Chromium picks resolved different atoms in both panes and preserved representation and colours. Studio supports keyboard-accessible atom/group picking and copying its figure recipe to Python. The source now also draws independent systems on the same WebGL context. Explicit atom pairs connect selections across the two namespaces, and an unmatched right-side pick stays local. The two TIM reference inputs, 16 Cα pairs and 1.4917 Å fitted RMSD are recorded in the new live comparison MSV. [Comparison test](../molsysviewer/js/tests/e2e/trajectory-comparison.e2e.ts) · [Homolog recipe](../docs/content/user/cookbook/tim_homolog_figures.py) |
| Inspect an OpenCASTp cavity | The 181L channel and mouth exercised fill, supporting spheres, in-place style changes, preserved shape identity, Undo/Redo, a fixed camera, a separate region and an independent measurement through MSV recovery. This received the installed MolSysViewer and MolSysMT with the local OpenCASTp add-on at `ced98cb` plus working changes, with SHA-256 `35043abf1dd9362eb33b27b41bea7f4dd79d38ff31bbebb1b09c9b0e009270ea` for its `_runtime.py`. The broader envelope, clipping, isosurface and channel-tube modes await their owner's packaged receiving. [MolSysViewer shape controls](../docs/content/user/overlays/shapes/pockets.md) · [OpenCASTp #22](https://git.uibcdf.org/MolI/opencastp/issues/22) |
| Receive downstream scene contracts | With the installed pair, scene handles returned their inspection data and one Python navigation produced one frame notification. DockingMT's own private application composition requires a separate downstream run. The live Jupyter lifecycle probe also reopened the active selection, released its retired native controller and kept a second independent viewer operational. [DockingMT report](pending_proposals/public_artifact_current_scene_contracts.md) · [Jupyter tests](../tests/test_jupyter_live_capture.py) |

The promoted comparison API accepts an independent reference snapshot. Its
single-frame topology and coordinates travel with an MSV. A changed primary
atom axis retires the comparison. Studio can close the comparison or
synchronize its cameras. Alignment and correspondence come from the caller's
recipe. Layouts with more than two panes remain future work.
[Studio comparison](../docs/content/user/viewer/studio.md#comparing-two-independent-systems)

OpenCASTp's development panel offers four displays for the same cavity:
solid fill, wireframe, two Gaussian isosurfaces with independent colour and
opacity, and a lining surface clipped using mapped mouth atoms. A native
Chromium control for 181L drew both isosurfaces independently at opacities
0.45 and 0.60, and the lining surface received two clipping planes. Each
display reopened with its saved geometry settings and camera. The locally
built OpenCASTp Python wheel, SHA-256
`4993c132c0707927f53b5cd0fa7c6cebf2581fada8c90770198d9e5bbb7d29b8`,
passed its installed shape and Studio action checks alongside the expanded
MolSysViewer wheel. The channel tube still needs an ordered centreline and radii
from its scientific producer.
[OpenCASTp #22](https://git.uibcdf.org/MolI/opencastp/issues/22)

The complete installed OpenCASTp adapter suite passed all 23 tests in
53.00 s with the three verified wheels. The Studio calculation case
previously hit its deadline in the agent sandbox. A Python-only control
received `PermissionError: [Errno 1] Operation not permitted` when sending
over the local socket pair that wakes the asyncio loop. The same control
received the executor result and completed shutdown in the local execution
environment. The standalone OpenCASTp calculation test then passed in
10.05 s with its original deadline. The installed suite used Qt offscreen.

The provider review commit `1fbec0fa6` is based on MolSysMT `37c92ff17`.
It adds `Interactions.temporal_presence()` for filtered relations and group
pairs. The TcTIM control returned 1/2 with uniform weights and 2/3 with
weights 2 and 1 on the two evaluated structures. Three parallel or distinct
observations in one structure contributed one presence. A larger weight on an
unevaluated structure and another on a filter-excluded structure contributed
zero to the denominator. Reopening an MSV and extracting source frames 18, 4,
25 and 9 in that order preserved the weighted result. The provider tests also
cover H5MSM and frame replacement without packing a complete analysis. The
scoped source runs passed 78 MolSysMT tests, 561 MolSysViewer tests and 498 JavaScript
unit tests. Chromium exercised the weighted cell, frame selection and response
ordering through the live Python bridge. The internal Python worker confirmed
the frozen provider, MolSysViewer and native-extension bytes. The review patch and
the TcTIM review session are in the shared rehearsal directory. MolSysViewer gates the control
on the provider capability. [MolSysMT #665](https://git.uibcdf.org/MolI/molsysmt/issues/665)

The development wheels for `molsysmt-0.23.0+1115.g1fbec0fa6` and
`molsysviewer-0.24.0+567.gacf2edd2.dirty` passed 79 installed interaction and
panel-dispatch tests on Linux/Python 3.14. Chromium 158 loaded the JavaScript
from the MolSysViewer wheel. It displayed 50% and 66.67%, navigated to the empty and
observed structures, then selected atoms 0, 1 and 1912 on the observed one.
The bridge loaded the six checked Python and native modules from the wheels.
The installed file hashes and browser receipt are under
`qualification/` in the shared rehearsal directory. The final candidate still needs the
owner-reviewed MolSysMT artifact, candidate-specific receiving and the
visible Studio review.

On December 3, the provider patch applied cleanly on the current MolSysMT
`main` at `b322cbd72`. The review commit `3b9ecaf4a` preserves the scientific
implementation and adds the weighted Cookbook example and links from the
Foundations and course. The full source interaction suite passed 1,665 tests
with two optional-unit skips. The Cookbook example ran and the Sphinx HTML
build passed with warnings treated as errors. The MolSysMT wheel
`0.23.0+1123.g3b9ecaf4a` passed 79 installed MolSysViewer tests, the weighted map
in Chromium using the installed MolSysViewer runtime, and all 23 installed
OpenCASTp adapter tests in the same Python 3.14 environment. The test cell
selected atoms 0, 1 and 1912 after returning to the observed structure.
The wheel hashes, import receipts and prepared review patch are under
the shared rehearsal directory. This is a tested development combination for the
MolSysMT owner to review. [MolSysMT #665](https://git.uibcdf.org/MolI/molsysmt/issues/665)

The tested commit `3b9ecaf4a` is open for owner review against MolSysMT
`main` in PR #716. A merge preview with the published `main` at `cc7242edd`
completed without conflicts. The Conda and suite-policy checks reported failure
at zero seconds, matching the pattern recorded for PR #701. The main CI
matrix was pending at the initial check. [PR #716](https://git.uibcdf.org/MolI/molsysmt/pulls/716) · [Conda run 90](https://git.uibcdf.org/MolI/molsysmt/actions/runs/90) · [Policy run 93](https://git.uibcdf.org/MolI/molsysmt/actions/runs/93) · [Forgejo workflow evidence](checkpoints.md#molsysmt-add-on-review-and-forgejo-checks)

The same installation also passed four native site picks across JupyterLab
and its canvas popup. The first attempt showed the presentation as plain
text. The kernel had emitted the widget MIME payload, but the isolated
JupyterLab had no federated widget extensions on its data path. Exposing the
existing `anywidget` and Jupyter widget manager extensions to that environment
restored the canvas. The unmodified check then passed in 30.13 seconds.

Two actual Sabueso Explorer web hosts loaded 1TCD with the installed MolSysViewer.
A native pick selected atoms 1127–1135. Resizing the first host and hiding and
showing its iframe preserved the selection, iframe and registration count.
Sabueso's **Close model** action retired that viewport. Its independent peer
kept its renderer, registration and canvas. The host reported no Card/model
correspondence. This was Chromium with the existing Sabueso development
checkout based on `7be8e899`, including local changes. Its molecular adapter
had SHA-256 `a9ded2e47fad16cc83af3f5f78e5463334357e84f82d4c4da0dc24692f607c72`.
The native Sabueso desktop has a separate receiving scope.

The MolSysSketcher 1BRS embedding control ran 18 reopens after two warmups
with a second live viewer of the same 48 atoms. Each cycle verified frame 0,
atom 29, and clearing selection and model on close. Chrome 158 collected
garbage and released the inspector's node bindings after each count. With
all 22 original messages, the hidden frame had 70, 70, 57 and 70 detached
nodes at cycles 0, 6, 12 and 18. With model and frame alone it had 54 each
time. Disposal with the frame still mounted produced 622 and 24 respectively.
Removing the iframe returned both runs to their own peer-only baseline of
2,824 DOM nodes and 677 listeners, including 36 or 23 detached nodes from
the host with its peer. That peer retained its coordinates, selection and
a fresh native draw. Neither run enabled DevTools Network recording.
The results apply to this isolated web embedding. The installed Card/Deck
and visible Qt desktop have their own lifetime checks.
[MolSysViewer #386](https://git.uibcdf.org/MolI/molsysviewer/issues/386) · [Owner's 1BRS fixture](https://git.uibcdf.org/MolI/molsyssketcher/src/branch/main/devguide/evidence/restored_linked_1brs_20261130.zip)

The source Jupyter moving-capture run initially refused the eighth capture
as a scene edit. The two conflicting scene hashes differed only in the visible
atom identity of a dynamic index-based region. Its membership legitimately
varied between the notebook and popup frames. State and MSV now use the
identity at the acknowledged frame. All eight capture cases then passed in
the same-kernel notebook/popup workflow. Chromium also received the integrated
Movie through native playback, independent session recovery, PNG/MP4/WebM
reference pixels and offline HTML playback with the optional Movie encoder.
The fifth MolSysViewer wheel and its provider repeated all eight moving captures, four Studio
cases and six independent restores through the live Jupyter kernel. They also
passed the complete Movie story, including closing the authoring viewer,
opening a second viewer from the MSV and playing the exported story offline.
Six other live Jupyter profiles passed on the same installed wheels. They
covered two background capture/restores, viewport disposal with an independent
peer, three result-plot activations, four site picks, five point placements
and eight Movie authoring cases. The fresh prefix used the provisioned
JupyterLab widget extensions and the isolated encoder.
[Capture guard](../tests/test_moving_state_capture.py) · [Jupyter receiving](../tests/test_jupyter_live_capture.py) · [Movie receiving](../molsysviewer/js/tests/e2e/movie-story.e2e.ts)

The recovery campaign in #36 repeats 30 load, save, reopen and close cycles
in a single Jupyter kernel. Its November 26 source run passed 30/30 with
MolSysViewer `e78aac65`. The December 2 wheel passed the eight MolSysViewer profiles
described above. The 30-cycle run on the selected, installed 0.25.0 pair
remains open. [30-cycle source result](pending_bugs/recovered_canvas_initial_structure_observation.md#thirty-cycles-on-one-kernel) · [Forgejo #36](https://git.uibcdf.org/MolI/molsysviewer/issues/36)

### Topology transport decision

Keep protocol v1 for this tag. The experimental Python writer and reader
reconstruct every v1 topology field on all four workloads. At 314,568 atoms
they reduced wire size by **3.46×** and encoding time by **1.72×**. The
proposal requires 4× and 3× respectively before adopting a production reader.
The benchmark uses dictionary codes, typed integer columns and selected group
and chain lookups. Coordinates, box and time continue to use the v1 structural
arrays. [Runnable benchmark](../devtools/benchmarks/topology_projection.py) · [Acceptance criteria](pending_proposals/post_1.0/representative_scale_followups.md)

| Atoms | Frames | Topology bytes, v1 → prototype | Python encode ms, v1 → prototype | Python decode ms, v1 → prototype |
| ---: | ---: | ---: | ---: | ---: |
| 2,882 | 1 | 297,153 → 58,772 | 61.2 → 36.1 | 4.2 → 1.2 |
| 2,882 | 100 | 297,153 → 58,772 | 55.9 → 36.3 | 4.5 → 1.1 |
| 104,856 | 1 | 9,605,973 → 2,360,335 | 1,524 → 870 | 156 → 41 |
| 314,568 | 1 | 30,121,829 → 8,708,739 | 4,856 → 2,816 | 537 → 136 |

Times are medians of five alternating encoder/reader passes per workload with
fixture construction outside the timer on a shared Linux x86-64 Xeon E5-2630 v4.
The largest case's encoding ranges were 4,799–5,011 ms and 2,677–2,942 ms.
The process reached 739 MiB with both readers and retained 9 MiB over the
post-fixture baseline after their outputs were released. End-to-end renderer
timing, cancellation and a frame-residency policy remain separate experiments.

### Package inputs and remaining release evidence

| Artifact | Identity and scope |
| --- | --- |
| MolSysViewer rehearsal wheels | All used the local version `0.24.0+567.gacf2edd2.dirty`. SHA-256 `d3322077a23859ae46d0b67ae7d1512f9903f06395d75b1e2ec614153e352fb7` produced the initial receiving. SHA-256 `3cac05688bcf40576ce033d17ab13c5f2565b9ba8fb3dddbc411c57920dafc82` includes the legend fix and passed 206 installed scientific, state and timeline checks plus three figure tests. SHA-256 `e994b19e554a6c785ab98136c7508a62d3cd5ec45ce4462b441311959dd971e3` includes the moving-region fix, passed 301 installed checks and independently reopened the interface, trajectory and homolog figures. |
| MolSysMT rehearsal wheel | `0.23.0+1104.ga176729c1`, SHA-256 `aa358564743ccf271aba027549245ec16abdca63ec7f5d62955ad41c19302e08`, built from `a176729c112206bd9249e07daee3fe6e34d1f217`. Fresh process checks verified MolSysViewer module and bundled runtime bytes, provider import paths and the native binary against the specified wheels. The test environments inherited supporting packages from `MolI_dev@3.14`. |
| Fourth MolSysViewer wheel | SHA-256 `042f3f232bbe066023fd2190e8ebfbd166899b0679c2fb67c6ddc5faab460d49`, with the same development version. Full-source testing found that a replay record could exist before its annotation handle. State export now accepts that case and the analogous measurement record. This installation passed 271 scientific, scene, legacy-file and figure checks, and repeated the public provider floor checks in a separate interpreter. |
| Fifth MolSysViewer wheel | SHA-256 `53392c5b0df080f34e82f3e6e4ecbd65dafd50d20ba2f94555f93818ddac17e4`, with the same development version. A byte comparison with the fourth wheel found only the Python view controller and its wheel checksum record changed. This installation passed 336 scientific, region, Movie, scene, legacy-file and figure checks. It also passed the public provider floor checks. |
| MolSysViewer wheel with independent comparisons | SHA-256 `840ca14e3ea3ef9c693151351847455ec654a90510f70a0a3e9c1d122886397e`. The isolated installation reopened the 3,983-atom and 3,745-atom TIM systems through the comparison MSV. The reference retained all 16 atom pairs, input hashes and the alignment observation. The installed runtime SHA-256 is `9c64c02a13a51fc96528bda76b297f47a6bc737c25e1c07b5bf1f2fe0618ee87`. |
| Previous public writer | MolSysViewer `0.24.0` noarch build 1 and MolSysMT `0.23.0` Linux build 0 wrote a reference MSV with SHA-256 `6464683fe29bcb17083b11d31743f38f246784683819bd85963737169cae1a98`. Its ordered quartet 0, 5, 9, 18 stored three negative dihedrals. The new reader recalculated +43.210564°, +134.604767° and +55.699174° from the saved coordinates, matching the MolSysMT signed convention. [Preserved session](../tests/fixtures/pentalanine-0.24.0.msv) · [User-facing compatibility note](../docs/content/user/overlays/measurements.md#reading-the-values) |
| Current MolSysViewer with the published provider floor | The installed rehearsal MolSysViewer with MolSysMT `0.23.0` Linux build 0 read the previous writer, emitted one notification for one navigation and followed a calculated pentalanine contact through source frames 0, 8 and 3, with counts 1, 0 and 1. A second control reopened an MSV, distinguished all four coverage states, preserved parallel occurrences and verified the distinct residue-pair denominators. [Geometry and contact controls](../tests/test_interactions_scene.py) |

Review of the public contract found nine additive routes across 997
declarations. The lockfile audit found three affected coverage packages.
After updating four development dependencies, a clean npm install with Mol*
5.13.1 passed all 498 unit tests, measured 121 production source files and
returned zero registry advisories. The performance gate loaded 95,000 atoms
in 3.85 s and confirmed 1,000 frame requests at 0.0075 ms per request. Its
request probe now acknowledges the actual emitted identifier.
[Dependency review](dependency_contract.md#javascript-registry-advisories) · [Performance probe](../molsysviewer/js/tests/perf/dynamic-region-frame.perf.ts)

After the region fix, the full source Python run in `MolI_dev@3.14` passed
4,898 tests on Linux with the optional Movie encoder available. Pytest
reported 45 skips and 54 warnings. The selection excluded 18 native Qt tests.
The real Jupyter and Chromium runs have their own results. The browser widget transport check now
drags the widget's resize handle and verifies that exactly one addressed
message carries its measured width and height.
[Widget transport test](../molsysviewer/js/tests/e2e/widget-seam.e2e.ts)

Movie baseline reset exposed a delayed canvas deletion confirmation for a
region that Python had already restored with the same tag. Its molecular
system, scientific results and edit revision were intact, but the confirmation
removed the replacement region. Canvas creation and deletion confirmations
now leave the Python-owned region registry intact. Studio deletion continues
to use the Python command. The native reset recovered the original region,
appearance and boundary bonds on the primary and popup canvases. Two
regressions cover reordered confirmations from both endpoints. The same
browser workflow passed independently against the fifth installed wheel.
All 64 registered core Chromium suites completed locally, in successive
groups of 23, 36 and 5 after the widget test and region fixes. This includes
offline Movie playback, decoded PNG/MP4/WebM and the composition checks.
[Region lifecycle tests](../tests/test_region_recipes.py) · [Native Movie test](../molsysviewer/js/tests/e2e/movie-appearance.e2e.ts)

The fifth MolSysViewer wheel and its provider regenerated all 13 documentation scenes in a
temporary checkout of the documentation sources. Sphinx completed with zero
warnings. Chromium opened each scene, rotated its camera and exercised the
four real page embeds under `/release-preview/molsysviewer/`. All 17 checks
received the installed runtime SHA-256
`4cc2982b8e95cc9fd8a5aa44b4adcf0d11b2517fb6f534b950c5666508c9b230`.
The public cookbook and its three downloadable recipes also opened under a
nested site path. [Documentation qualification procedure](../docs/content/developer/documentation/web/build_and_layout.md#qualifying-the-published-scenes)

The tag decision requires a reviewed clean commit and the applicable Linux
source checks. Set the npm manifest, runtime and citation version on that
commit. The three experimental Build routes stay with the MolSysMT add-on
owner. [Qualification sequence](#from-working-tree-to-tag)

## December 3 source and visual review

The local `review/0.25.0-scope` snapshot `3796c9e4` contains 161 changed paths
from `acf2edd2`. It includes the MolSysViewer code and guards for measurement gaps
and figure recovery, contact persistence, comparison and selection, and cavity
rendering. Shared session, region and widget changes are included, along with
the release documentation and the exploratory topology benchmark.
[Forgejo #400](https://git.uibcdf.org/MolI/molsysviewer/issues/400) tracks the
separate native viewport experiment at `789ba7bc` and removal of its temporary
branch after review. The source patch is `viewer-0.25-review-source.patch`
in the shared rehearsal directory.
The runtime rebuilt with the recorded development version matched the earlier
bundle byte for byte.

The scoped validation on Linux/Python 3.14 passed 996 Python tests, all 498
JavaScript unit tests, TypeScript checking, and seven core Chromium suites
covering independent comparison, widget transport, measurements, interactions,
regions, shapes and trajectory plots. Logs are under
`qualification/` in the shared rehearsal directory with the `viewer-review-` prefix.

The first pass found two figure checks that loaded the installed MolSysViewer in
their child process. The launcher's search order put the MolSysMT installation
prefix ahead of the reviewed MolSysViewer source. The corrected launcher preserves
the parent interpreter's import precedence and still verifies origins and file
hashes in the child. The three figure checks passed with the corrected route.
A separate control with a provider without temporal aggregation exercised
ordinary interaction inspection and the capability-specific diagnostic.

The following seven sessions reopened against the review snapshot and the
MolSysMT wheel from PR #716. Their observed values and SHA-256 are in
`qualification/viewer-review-visual-fixtures.json` in the shared rehearsal directory.
Use the sessions to review Jupyter, its popup, and the native Qt/GPU host.

| Session under `qualification/0.25/visual/` | Visible acceptance |
| --- | --- |
| `trajectory-gap/signed-torsion.msv` | The plot shows 43.210564°, a gap and 55.699174° for source structures 0, 8 and 3. The Studio table labels the equivalent values 0.754 and 0.972 rad and marks the middle geometry as undefined. |
| `tctim-contact-persistence.msv` | On the `interface` interaction set, the pair `[0, 249]` shows 50% with uniform weights and 66.67% with `2,1,50,100`. The four source structures show observed, evaluated-absent, unevaluated and excluded. |
| `tim-comparison.msv` | Both TIM systems retain their pane and camera. The saved mapping has 16 pairs. A mapped pick links the panes and an unmapped pick stays in its pane. |
| `181L-solid.msv`, `181L-wireframe.msv`, `181L-levels.msv`, `181L-wall.msv` | Compare the same pocket at its saved pose. The two isosurfaces keep independent opacities and the clipped lining shows the mouth. |

### Installed Linux rehearsal from the clean MolSysViewer source

The MolSysMT review recommends `Interactions.temporal_presence()` for 0.24.0
and supplied the wheel from PR #716 at `3b9ecaf4a` for the Linux rehearsal.
MolSysViewer `3796c9e4` produced `0.24.0+568.g3796c9e4`. The build pinned the clean
source's development version before regenerating the runtime. OpenCASTp
`169c15d`, reconstructed from the retained build inputs on top of `ced98cb`,
produced `0.1.0+349.g169c15d`. All 100 compared OpenCASTp product and license
files matched the earlier wheel. The three exact wheel hashes and source
identities are in `qualification/linux-review-wheels.json` in the shared rehearsal directory.
[MolSysMT PR #716](https://git.uibcdf.org/MolI/molsysmt/pulls/716)

In a fresh Linux x86-64/Python 3.14 environment, the three wheels passed 82
installed MolSysViewer tests and 23 installed OpenCASTp tests. Chromium used the
MolSysViewer runtime from the wheel and reproduced 50% and 66.67% for the TcTIM
contact, the four coverage states on source structures 4, 9, 18 and 25, and
selection of atoms 0, 1 and 1912 in both Python and the browser. The Python
worker verified the origins and hashes of the eight modules in that run.
`qualification/linux-review-receipt.json` in the shared rehearsal directory binds the
results to these development artifacts. An eventual package release uses
artifacts from the integrated MolSysMT commit and its accepted MolSysViewer
producer.

The same installed MolSysViewer and MolSysMT wheels passed the real JupyterLab
guards on Linux with headless Chromium and SwiftShader. They exercised six
save-and-restore cases at rest, eight during trajectory playback, four
molecular picking cases and three plot activations across the notebook and
its popup. Each inner kernel reported import origins and hashes matching the
wheel inputs and the installed MolSysViewer runtime. The three isolated server,
kernel and browser groups shut down without surviving processes. See
`qualification/linux-review-jupyter-receipt.json` in the shared rehearsal directory.

All seven scientific sessions reopened in the installed JupyterLab widget and
its canvas popup. The remote screenshot review confirmed the torsion gap, the
TcTIM residue pair and the four distinct 181L renderings at their saved camera
pose. The live controls confirmed the two TIM atom counts, the synchronized
camera positions and the 16 saved correspondence pairs. The TcTIM timeline
uses text to identify each coverage state. The floating Studio panel can
cover the torsion plot, so the captures show the table and plot separately.
All seven self-contained HTML exports opened with network access disabled.
The torsion plot's Home and End keys moved the actual molecular frame and
updated the readout. The rehearsal also showed an incorrect Python-session
warning. The MolSysViewer correction limits the plot's Python intent to connected
hosts. The Chromium guard checks real coordinates after a plot click and
keyboard navigation, the absence of the warning in static HTML and the
existing Python callbacks in the live viewer and popup. The local log is
`qualification/offline-trajectory-e2e.log` in the shared rehearsal directory. The static export
projects the primary TIM pane by design. The `.msv` session carries both TIM
panes for live review. Evidence and screenshot hashes are in
`qualification/linux-review-visual/receipt.json` in the shared rehearsal directory.
Visible Qt/GPU acceptance still requires an active desktop. The SSH host had
accessible GPUs with their displays disabled and no active X11 or Wayland
desktop.

## Baseline before implementation

The last public release was `0.24.0` on October 7. Its noarch build 1 was qualified with MolSysMT `0.23.0` build 0. DockingMT found two concrete gaps in that package, scene handle inspection and notifications after Python frame changes. Both have positive source checks. Delivering those contracts in an installable package is a reason to tag even if a larger experiment takes another cycle. [Public release](https://github.com/uibcdf/molsysviewer/releases/tag/0.24.0) · [Distribution contract](public_distribution_contract.md) · [DockingMT receiving](pending_proposals/public_artifact_current_scene_contracts.md)

On December 2 the complete Forgejo traversal returned **385 issues, 46 open**. Nine have the pre-1.0 milestone, 22 have post-1.0 and 15 have no milestone. The separate public GitHub traversal returned 348 issues, 42 open, after excluding 26 pull requests. All 42 public open reports have a Forgejo import. Three of those imports are already closed internally (#8, #31 and #42). Use Forgejo for current dispositions and preserve original references. Its `main` was `3d817eae`. The reviewed checkout was at `acf2edd2` with further uncommitted work. The only newer-looking archive tag, `archive/pre-0.24.1-20261008`, preserves source. [Forgejo issues](https://git.uibcdf.org/MolI/molsysviewer/issues) · [Public issues](https://github.com/uibcdf/molsysviewer/issues) · [Issue mapping](ISSUE_TRACKING.md)

| Working development capability | Remaining gap that matters to a researcher |
| --- | --- |
| Selections, regions and measurements can follow reordered atoms. Ambiguous restored anchors are reported. | One undefined angle or torsion can make the whole measurement series unavailable. A scientist needs the other frames and the reason for the gap. [Identity checks](../tests/test_state_structure_identity.py) · [Geometry checks](../tests/test_measurement_geometry_integrity.py) |
| A named interaction set yields a navigable interface report for the active frame and filter. | A trajectory needs a distinction between observed, evaluated-empty, unevaluated and excluded frames before a frequency has a scientific meaning. [Report API](../molsysviewer/interactions.py) · [MolSysMT #665](https://git.uibcdf.org/MolI/molsysmt/issues/665) |
| Studio and its popup can compare two frames on the same atom axis and recover both cameras from a session. | Comparing homologs introduces two atom namespaces, an optional alignment and residues without partners. The native two-model probe used separate models, while the integrated comparison still shares one trajectory. [Comparison evidence](pre_1_0_expansion_work_plan.md#comparison) |
| A relocated TcTIM PNG leads to its MSV and a fresh calculation of all 103 interchain Cα pairs within 8 Å, covering 34 residues in each chain at frame 0 with PBC off. | The return path is specific to the cookbook. Another producer or a second kind of figure needs a reusable way to identify the session, result and observation. [Executable recipe](../docs/content/user/cookbook/figure_export_workbench.md#verifying-the-tctim-dimer-interface-from-a-figure) · [Figure observation contract](figure_observation_contract.md) |

## Delivery order

Use the provisioned `MolI_dev@3.14` environment for local development.
On December 2 its Python interpreter imported both `molsysmt` and
`pytest_receptor` from their development checkouts.

### 1. Preserve valid measurements and make figures independently verifiable

**Required for the proposed tag.** Begin with a three-frame angle and a signed torsion. Make the middle frame degenerate and keep independent expected values for its neighbours. Expose source frame identity, unit, value when defined and reason when unavailable through an additive public read. Preserve the existing dense-series behaviour for existing callers. Have the current value, plot, Studio table and export use the same frame reading. Plot a gap at the middle frame. Reordering, repeated extraction, Undo of a supported edit, and reopening an old and a new MSV must recover the correct values and identities. Repairing the middle frame must restore its value. [Measurements](../molsysviewer/measurements.py) · [Session contract](session_reproducibility.md)

Extend the existing figure exporter with the optional recovery information demonstrated by the TcTIM recipe. Reuse `FigureSpec`, named results and producer-owned observations. Carry a relative session reference and digest, result revision, original frame or row map, method, parameters and units where supplied. Keep scientific interpretation and recalculation with the producer.

Use **two** independently verifiable figures, the TcTIM interface and a trajectory measurement with a missing value. In a fresh installed process, move the files together, start from each figure and compare the recovered observations with a fresh calculation. Also exercise a wrong sibling session and an altered result. MolI can use that reference in a briefing and retain ownership of its conclusions. [Figure workflow](../docs/content/user/cookbook/figure_export_workbench.md) · [MolI scientific communication](https://git.uibcdf.org/MolI/MolI/src/branch/main/devguide/SCIENTIFIC_COMMUNICATION.md)

### 2. Explore a trajectory from a contact to its frames

**Required slice.** Starting from a named result, link a bounded table of observed pairs or residues to its source frames and the 3D selection. Selecting a row focuses the correct participants. Selecting a frame shows its occurrences and evaluation status. Retain the method, units, periodic-boundary setting where applicable, frame filter and source identities on export and reopen. Use a short real trajectory with a recorded provider calculation, plus the small reference below for edge cases. Keep the 1TCD dimer as the independent single-frame control. [Interactions #9](https://git.uibcdf.org/MolI/molsysviewer/issues/9) · [Studio #17](https://git.uibcdf.org/MolI/molsysviewer/issues/17)

**First promotion from the post-1.0 queue.** The source implementation adds a selectable residue-pair map and persistence column using the MolSysMT aggregate. The receiving cases exercise uniform and explicit weights, a fourth evaluated structure excluded by the query, and extraction of nonconsecutive source structures. Qualify the final installed pair and visible Studio layout before advertising this capability in a package release. [Provider reference and review](https://git.uibcdf.org/MolI/molsysmt/issues/665) · [Interaction ownership](core_and_addon_boundary.md)

### 3. Compare homologs and inspect cavities

| Target | Proposed scope and acceptance |
| --- | --- |
| **Two frames of one system — required** | Receive the implemented comparison from an installed widget. Pick different atoms in both panes, move the primary frame, toggle camera sync, save from the popup, reopen and verify both poses, source indices and selections. Document which representations and overlays appear on the reference side. [Comparison #10](https://git.uibcdf.org/MolI/molsysviewer/issues/10) |
| **Two independent models — preferred promotion** | Start with a reordered control and a partial map, then use versioned TcTIM and HsTIM inputs with a reviewed set of corresponding residues. Keep picks local to each pane. Link selections only through the explicit map and identify unmapped residues. Record both sources and any owner-supplied alignment, atom subset and transform. Check independent reload, remove and restore, and survival of another viewer. If live routing or restoration fails, deliver a comparison recipe with two matched-camera figures, both input identities and the same explicit correspondence. [Split-screen design](pending_proposals/post_1.0/multiview_split_screen.md) · [MolI comparison use case](https://git.uibcdf.org/MolI/MolI/src/branch/main/devguide/SCIENTIFIC_COMMUNICATION.md) |
| **Cavity inspection — required MolSysViewer capability, joint modes preferred** | Receive in-place fill and sphere styling against 181L. Check the same shape handle, cavity identity, measurements, camera and unrelated layers through Undo/Redo and session recovery. With OpenCASTp, advance the solid or wireframe envelope, multiple isosurfaces, clipped lining wall, mouths and supporting spheres. Expose a channel tube when the producer supplies ordered centres and radii. OpenCASTp owns the geometry, meaning and controls for its modes. Qualify the exact add-on before advertising them. [MolSysViewer #387](https://git.uibcdf.org/MolI/molsysviewer/issues/387) · [Representations #20](https://git.uibcdf.org/MolI/molsysviewer/issues/20) · [OpenCASTp #22](https://git.uibcdf.org/MolI/opencastp/issues/22) |

Move two Studio improvements forward alongside these workflows. First deliver a persistent atom/group picking choice with a visible active level and keyboard access. Keep measurement endpoint selection exact. Then extend the existing **Copy Python** coverage for Whole, regions and labels to the style or figure recipe used in these examples. Replay it in a fresh view and check selection, camera and representation. Chain/entity picking, range drag in the GroupStrip and demo/recent loading follow once the first two levels work in the widget and popup. [Picking #6](https://git.uibcdf.org/MolI/molsysviewer/issues/6) · [Copy Python #26](https://git.uibcdf.org/MolI/molsysviewer/issues/26) · [Shared loading #29](https://git.uibcdf.org/MolI/molsysviewer/issues/29)

### 4. Measure scale and receive downstream workflows

The existing 314,568-atom benchmark measured about 25.3 MiB of JSON topology and 3.6 MiB of typed coordinates for one frame. The first visit to another frame can instead spend seconds inside Mol* building its model and representation. Measure the two costs independently. [Scale measurements](pending_proposals/post_1.0/representative_scale_followups.md#2-what-the-measurements-say)

| Work to advance before 1.0 | Decision for 0.25.0 |
| --- | --- |
| **Topology transport** | Run the existing and prototype readers on the same 104,856- and 314,568-atom workloads, a small control and a many-frame case. The proposal targets **4× fewer topology bytes and 3× faster Python topology preparation** at the larger size. Agree a small-system regression tolerance from repeated baseline runs before changing the reader. Compare first native draw, decode, peak/retained memory and first visit/revisit. Admit production v2 only on exact topology, coordinates, units and missing fields, with fallback, cancellation and a measured benefit. Decide partial frame residency separately with MolSysMT. [Scale #15](https://git.uibcdf.org/MolI/molsysviewer/issues/15) · [Benchmark criteria](pending_proposals/post_1.0/representative_scale_followups.md) · [Residency #16](https://git.uibcdf.org/MolI/molsysviewer/issues/16) |
| **DockingMT and embedded viewers** | Include installed handle inspection and one notification per Python navigation in the release checks for DockingMT. Offer MolSysSketcher or Sabueso one bounded selection, resize, hide/show and disposal test. Investigate the remaining detached nodes with an independent viewer as a control. The 15,659,008-byte buffer was attributed to DevTools Network recording. Claim embedded-host support only for a fully received host. MolSysSketcher owns reusable 2D chemical depiction. [DockingMT #357](https://git.uibcdf.org/MolI/molsysviewer/issues/357) · [Embedding #358](https://git.uibcdf.org/MolI/molsysviewer/issues/358) · [Lifetime #386](https://git.uibcdf.org/MolI/molsysviewer/issues/386) · [Depiction #359](https://git.uibcdf.org/MolI/molsysviewer/issues/359) |
| **Data-linked annotations and Movie** | Try one source-mapped residue table as labels/tooltips, then reuse a named observation, figure or frame in an authored Movie. Verify a row edit, selection, legend and recovery. Receive the existing PNG/MP4/WebM and offline Movie story in the installed candidate before expanding authoring. This supplies MolI an inspectable timeline and gives advanced annotations a concrete use case. [Annotations #5](https://git.uibcdf.org/MolI/molsysviewer/issues/5) · [Movie #34](https://git.uibcdf.org/MolI/molsysviewer/issues/34) |

### Scope for a subsequent 0.x

First candidates are unfinished promotions above, a versioned external interaction table with explicit atom/frame maps, and richer chemical metadata once MolSysMT supplies the SDF/MOL2 contract. Candidate-review scenes from #32 can reuse the homolog workflow. Revisit an endpoint-owned structure barrier when two independent senders need ordering, and a shared offline runtime when a consumer needs multiple local files to share one bundle. The relocated single-file export already has a browser check. [Remaining proposals](pending_proposals/post_1.0/README.md) · [Chemistry #7](https://git.uibcdf.org/MolI/molsysviewer/issues/7) · [Candidate review #32](https://git.uibcdf.org/MolI/molsysviewer/issues/32) · [Shared runtime #1](https://git.uibcdf.org/MolI/molsysviewer/issues/1) · [Relocated export #8](https://git.uibcdf.org/MolI/molsysviewer/issues/8)

A terminal snapshot and a single-frame Blender handoff can be explored separately with a consumer fixture. Mol* v6, new desktop hosts, remote GPU sessions, simulation streaming, collaborative editing, natural-language direction and WebXR each require separate runtime or product decisions. Use the locked Mol* 5.13.1 for this release so differences in the science or the two-pane renderer can be attributed. [Mol* #25](https://git.uibcdf.org/MolI/molsysviewer/issues/25) · [Remote rendering #22](https://git.uibcdf.org/MolI/molsysviewer/issues/22) · [Rendering vision](render_quality_vision.md) · [Longer-term vision](future_vision_beyond_1_0.md)

## From working tree to tag

1. **Establish the baseline.** Review the five local commits and subsequent working-tree changes by feature. Record the tested revisions, actual imports in the kernel and nested workers, and the installed Mol* 5.13.1 bytes. Produce a reference MSV with the public `0.24.0` pair. Select the next compatible MolSysMT build with its owner. Exercise the advertised dependency floor and either expose a capability-specific diagnostic or update the floor when a newer provider is essential. The three experimental Build routes remain in the owner's add-on 1.0 review. [MolSysMT #695](https://git.uibcdf.org/MolI/molsysmt/issues/695) · [Add-on #27](https://git.uibcdf.org/MolI/molsysviewer/issues/27) · [Atom maps #356](https://git.uibcdf.org/MolI/molsysviewer/issues/356)
2. **Work in parallel after the baseline.** Start with per-frame measurement validity and the second figure verifier. In parallel, receive the interaction reference, prepare the two-model correspondence, and exercise the 181L and DockingMT consumer cases. Reuse these fixtures in the public cookbook and the visual review. Record for each promotion its owner, supported surfaces and a passed or deferred decision before fixing the release scope.
3. **Review the scientific workflows.** In Jupyter and its popup, inspect the measurement gap and contact coverage, the selected chain/residue in each pane, and cavity fill, wall and mouth at a fixed camera. Read legends and active selections using keyboard navigation and cues beyond colour. Verify what an offline HTML recipient can replay. Keep native Qt/GPU observations with the actual host. A wrong molecular identity, a spurious scientific value, unreadable earlier sessions, or a regression on an advertised surface blocks the affected release scope. Move a conditional feature to the next 0.x if its published owner dependency or acceptance case is missing.
4. **Validate the clean source.** Run the applicable Python, JavaScript,
   TypeScript, core Chromium and Jupyter checks on Linux x86-64/Python 3.14
   during the coordinated Ixtlilton turn. Retain the exact source, runtime and
   provider inputs alongside the results. The recovery and documentation
   inventories retain their existing evidence and owners. [Jupyter #35](https://git.uibcdf.org/MolI/molsysviewer/issues/35) · [Recovery #36](https://git.uibcdf.org/MolI/molsysviewer/issues/36) · [Documentation #353](https://git.uibcdf.org/MolI/molsysviewer/issues/353)
5. **Publish the source tag.** Reconcile Python, JavaScript runtime and
   citation metadata on the clean candidate, then push the reviewed commit
   and the annotated `0.25.0` tag to Forgejo. Verify both remote refs. Treat
   the distribution and archival procedures as separate publication work.
   [Citation and publication](release_and_citation.md)
