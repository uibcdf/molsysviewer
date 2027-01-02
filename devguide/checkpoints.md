# Development checkpoint

## Resume in one page

**2027-01-01 — [Consolidation before 1.0](pre_1_0_consolidation_plan.md).**
All 31 consolidation tasks are verified in development.
The [C5 comparison](performance/opening_decision_20261226.md) keeps
typed topology and [tab reuse](performance/topology_reuse_20261226.md)
opt-in. The first-draw and one-second tab goals remain open.
[D4](pre_1_0_consolidation_plan.md#comparison-recovery-and-export-d4)
covers MSV, MSVP, interactive HTML, remapping and picks in JupyterLab
and native Qt.
[E1](pre_1_0_consolidation_plan.md#copying-studio-operations-to-python-e1)
covers Copy Python for selections, styling, measurements and a live
camera. [E2](pre_1_0_consolidation_plan.md#replaying-studio-operations-against-a-declared-input-e2)
adds guarded replay of comparisons, interaction filters, figures and Movie.
[E3](pre_1_0_consolidation_plan.md#linking-contact-observations-in-studio-e3)
links contact IDs, the residue matrix, plots and canvas inspection.
[E4](pre_1_0_consolidation_plan.md#comparing-stored-interfaces-e4)
compares explicitly mapped interchain pairs and exports CSV and JSON.
The reopened TcTIM controls covered 50% and 66.67%, all four coverage
states and a changed reference filter in a live notebook.
[F1](pre_1_0_consolidation_plan.md#mapped-scalar-properties-f1)
keeps supplied measurements, units and source indices with mapped
Whole and region colours across edits and MSV/MSVP recovery.
[F2](pre_1_0_consolidation_plan.md#scalar-scales-in-studio-f2)
adds editable Studio legends, separate per-canvas colour tables and a
test of native RGB updates across two controllers.
[F3](pre_1_0_consolidation_plan.md#named-publication-panels-f3)
composes two or four offline project views from paused frames with shared
or saved cameras. The [print proofs](development_data.md#december-27-named-publication-panels)
include independent and shared colour keys.
[F4 and F5](pre_1_0_consolidation_plan.md#portable-publication-figures-f4-and-f5)
add content checks, structural Cycles rendering, portable ZIPs and
replay in fresh processes. Both engines reproduced their pair and
property plate byte for byte. The [shared files](development_data.md#december-27-portable-publication-figures)
include the four ZIPs and their verification records.
[G3](pre_1_0_consolidation_plan.md#provider-lifetime-and-project-validation-g3)
separates registered scenarios from [recorded renders](capability_audit.md#recorded-rendering-checks-by-host).
Failed mounts retire their subscriptions and project recovery checks every
provider envelope before the first restore callback.
[G4](pre_1_0_consolidation_plan.md#notebook-and-scientific-controls-g4)
covers live popup, tab, recovery, Movie and work-file checks. The
[notebook records](development_data.md#december-27-source-notebook-checks)
include failed attempts. [G5](pre_1_0_consolidation_plan.md#development-checks-g5)
records 6,207 distinct Python passes with 72 skips, 560 JS unit passes
and all 66 core browser scenarios across the documented runs. Read the
[scope and limitations](pre_1_0_consolidation_plan.md#supported-scope-for-review)
and [source results](development_data.md#december-28-source-checks)
before reusing them.

**Next.** The [speed checks](pre_1_0_speed_and_maintenance_plan.md#how-to-start-and-judge-a-result)
have started. C5 replay and the message preflights passed. Use the
[P1 first-pick study](performance/startup_20261228.md) to repeat the
dialanine and 181L runs on the dedicated display. Confirm which GPU owns
each rendering process. Agree on startup time and memory targets before
changing defaults. [P2 recovery and delivery](performance/hp35_sender_20261229.md)
cover MolSysMT `77bb6c10` and the larger binary sender with
[`9c862563`](performance/hp35_sender_20261229.md#receiving-the-faster-projections).
Keep both [identity checks](performance/startup_20261228.md#ordered-atom-identity)
and [release controls](performance/opening_lifetime_20261228.md).
The [181L software profile](performance/cold_tabs_20261229.md)
isolates draw and disposal. Keep drawing available to Movie during
staging. [P3 on software](performance/interaction_181l_20261229.md)
now covers 181L residue and atom picking, orbit and zoom with Studio
closed. Use [PyUnitWizard 0.29.8 or later](units_and_quantities.md#checking-the-unit-provider).
The [Studio study](performance/studio_181l_20261229.md)
adds nine launches with System, overlapping regions, geometric contacts,
a surface, a label, a colour scale and explicit reference pairs.
The [six loaded canvas runs](performance/canvas_181l_20261229.md)
verified the changed hit targets, synchronized camera draws and
atom centres in the frustum. On software, zoom spent most of its
time waiting for event delivery. Keep P3 open for sustained input,
physical presentation, dropped frames and pixel review. While the
display is disconnected, use the [P4 study](performance/trajectory_20261229.md)
for trajectory transport and Movie. The corrected runtime opens the
dynamic region and comparison together. Follow up the 25 ms fallback,
keyboard input and the two intermediate states skipped in all three
software previews. Repeat with a physical display for presentation.
The [P5 study](performance/scientific_20261229.md) checks the
scientific edit, stale publication, group selection, contacts and
Undo/Redo. The exporter reduced median history time by 34.4% on
104856 coloured atoms. The [P5 follow-up](performance/wide_queries_20261229.md)
records the integrated MolSysMT query change and three OpenCASTp
sessions. The [selection and section follow-up](performance/selection_section_20261229.md)
reversed the order, warmed capture and measured active calculation.
The [first selection study](archive/first_selection_vulkan_context_loss.md)
measured 1,021 ms between application and first marked draw on
llvmpipe and 1.8 ms from that draw to the outgoing capture reply.
MolSysViewer `00050869` resolves [#433](archive/first_selection_vulkan_context_loss.md#resolution)
on headless ANGLE Vulkan. The mask samples depth before the branch.
The Jupyter guard and three repetitions passed. The unmodified
[one-atom control](archive/first_selection_vulkan_context_loss.md#minimal-reproduction)
still reproduces the loss. Preserve both controls when changing Mol*.
The [P6 Vulkan comparison](performance/vulkan_tabs_20261229.md)
records 90 cold switches, docking, pinned and following windows,
redisplay and recovery. All 60 lifetime controllers were released.
The section experiment saved about 170 ms in the handler. The
complete cold switch p95 stayed near 1.5 s. The [December 30 study](performance/cold_tab_work_20261230.md)
separates the verified draw from activation, disposal and
sampling. The three trace p95 values through draw were 1.17–1.22 s.
The [program study](performance/cold_tab_programs_20261230.md)
traced 240 switches. Deferring emissive and tracing shaders
saved 44 compilations per switch. The p95 still exceeded one
second in every pair. Keep the current runtime. Repeat presentation
checks with the display attached.
The [P7 recovery study](performance/session_project_20261230.md)
verified sessions and projects, failed publication, live cameras
and the first selection after recovery. The [P7 HTML study](performance/standalone_html_20261230.md)
verified offline interaction and fixed truncation on a failed write.
The [P7 PNG study](performance/marked_png_20261230.md) verified
first-use marking, cancellation and retry in JupyterLab.
The [P7 panel study](performance/publication_panels_20261230.md)
verified the paired figure, bundle replay and failed publication.
The [P7 vector study](performance/publication_vectors_20261230.md)
verified SVG, PDF, PNG and preview and reduced repeated assembly.
The [December 31 study](performance/movie_recovery_20261231.md)
covers P7 native video and structural Cycles on CPU, P8 JupyterLab
recovery and P4 keyboard input. Thirty MSVP recoveries matched all
camera fields and pixels. All 306 first accepted keyboard draws matched
the native component and kernel. Two sessions still froze the region
above 25 ms. The [follow-up](performance/navigation_recovery_20261231.md)
verified [MolSysMT #829](https://git.uibcdf.org/MolI/molsysmt/issues/829)
with the default budget and fixed rapid returns in
[#439](archive/rapid_plot_returns.md) on `c8b9d592`. The three GPU
Movie runs showed both intermediate states. The nested widget
control reproduced the DOM growth of 60 recoveries. Keep the JS
heap investigation open in [#396](https://git.uibcdf.org/MolI/molsysviewer/issues/396).
The [cold switch trial](performance/navigation_recovery_20261231.md#p6-pausing-the-incoming-tab)
missed the one-second p95 target in all six launches. Keep the
existing replay. The [transfer and Studio study](performance/transfer_ownership_20261231.md)
reduced redundant Studio updates, isolated binary transfers in
[#440](archive/binary_transfer_ownership.md) and verified cancellation,
retry and JSON delivery on HP35. The last 181L activation p95 was
1.092 s. The full check took 1.476 s at p95. Restoring the saved
camera was necessary on 29 of 30 switches.
The [replacement study](performance/replacement_20261231.md) fixed
[#441](archive/python_transfer_replacement.md). Cancelling the old
HP35 transfer reached the browser in 141 ms at the median, down from
3,543 ms. The six 181L cold activation p95 values were 1.15–1.35 s.
All 330 paced camera changes matched, with draw intervals of 21.6–23.1 ms
at p95. JupyterLab retained disposed comms and detached outputs even in
the nested control without MolSysViewer. The 50 molecular controllers
and sampled coordinate buffers were released. Keep #396 open.
The [tab recovery study](performance/tab_recovery_20261231.md) fixed
[#443](archive/collection_draw_context.md) and verified disposal of
all three rejected canvases. Five first-switch failures involved GPU
process replacement. A two-canvas control also failed without Mol*
or JupyterLab. Both browser routes remain affected in the notebook.
The [current decisions](performance/speed_decisions_20270101.md#decisions-to-review-before-10)
cover P1–P8 and M1–M5. The first Python selection improved at both
HP35 sizes. Guard the shared Studio owner and the release of derived
indices on close. Jupyter passed 30 recoveries with 5,000 structures.
The capture guard now identifies the independent tab indicator.
Keep #35, #36 and #396 open for their remaining scopes.
Start with the [physical display checklist](performance/display_checks_20270101.md)
and repeat [#442](pending_bugs/vulkan_collection_activation.md) on the
connected display. The [181L activation study](performance/tab_activation_20270101.md)
checked load, clipping, surface creation and disposal. The new Chrome
build passed the two-canvas software control. The [headless RTX repeat](pending_bugs/vulkan_collection_activation.md#january-1-headless-repeat)
lost the compositor context before the first clear. Three ANGLE
notebooks completed 90 switches with verified GPU processes.
Keep the cold activation
target open and measure both activation and retirement on the RTX.
The [collection ownership review](performance/ownership_review_20270101.md)
verified reversed 181L pairs, independent windows and 30 release
cycles. Repeat changed paths after the physical speed decisions.
The [HP35 ANGLE diagnostic](performance/hp35_angle_20270101.md)
verified six headless openings and the first native hit. Both sizes
missed the targets. The [first scientific use study](performance/first_scientific_use_20270101.md)
measured both import orders and the integrated MolSysMT #765 factory
on a fixed base. Follow PharmacophoreMT #227 for provider discovery.
The [integrated repeat](performance/integrated_first_use_20270102.md)
passed 210 tests per input and recovered both HP35 sessions and the
181L comparison. Follow [MolSysMT #833](https://git.uibcdf.org/MolI/molsysmt/issues/833)
for first form detection. Preserve the separate count and form clocks.
The [palette and form repeat](performance/startup_palettes_20270102.md)
kept batch sampling and confirmed the MolSysMT #833 improvement
through the first atom-name query. The [media and discovery repeat](performance/media_discovery_20270102.md)
checks Pillow, imageio and FFmpeg. Keep registration order and
follow PharmacophoreMT #227. The [TopoMT comparison](performance/topomt_discovery_20270102.md)
measured faster selection and a longer first pocket request. The
provider review has a patch and six live notebook observations.
The [PharmacophoreMT comparison](performance/pharmacophore_discovery_20270102.md)
records both import orders, the first aromatic result and the
recovered right-to-left pick. Follow #227 for the provider decision.
Repeat C1 on the dedicated GPU with the same provider on both sides.
Verify first draw and pick, the visible response to cancellation, late
events and renderer disposal with binary delivery and fallback.
Keep checking for consumer reports. Follow speed with the
[maintenance review](pre_1_0_speed_and_maintenance_plan.md#2-maintenance-risk).
The human walkthrough, editorial review and final installed pair remain deferred.

The [MolSysSketcher report](archive/missing_atom_attributes.md) led to
preserving null names and elements through HTML and the live transports.
[State recovery](archive/nullable_atom_identity.md) distinguishes missing
values from literal names and verifies old MSV bindings before upgrading them.

**December 27 consumer fixes.** [BindingMT #414](archive/jupyter_camera_feedback.md)
and [MolSysSketcher #415](archive/native_panel_handle_feedback.md)
passed in JupyterLab and the Chromium controller respectively. For those
two consumer retests the widget runtime SHA-256 is
`5d9c42c60586c39aa547cda1851b8b70086fc20e7b7d1ed1cc01eb86db45c1d7`.
The two checks use the new Python code and its matching runtime.

**BindingMT #413 is resolved in development.** For its retest use
[8e7f336a and the retained wheel](development_data.md#december-26-bindingmt-notebook-receiving).
The integrated first display and interaction form passed with six
saved selections. [PR #412](https://git.uibcdf.org/MolI/molsysviewer/pulls/412)
is closed in Forgejo. Its head is the second parent of `d46fdabf`.

**Public examples and add-on checks completed.** The
[example audit](view_and_viewer_implementation.md#december-26-public-examples-and-add-ons)
covers 56 executable Markdown guides, live collection examples, Movie
authoring and offline HTML. Switching tabs cancelled PharmacophoreMT’s
unconfirmed point. OpenCASTp integrated `View` on its main branch.
When the joint editorial review resumes, start at MolSysMT
**Tools → Basic → Convert**, then review MolSysViewer with Diego.

**2026-12-26 — Notebook controls and project recovery.** The
[audit follow-up](view_and_viewer_implementation.md#december-26-collection-controls)
covers MSVP scientific edits, stale Movie recipes, companion closure,
tab controls, Jupyter cleanup and source CI. Use the updated
[181L notebook](development_data.md#december-26-project-close-review) with
the verified Rust extension. Resume **Tools → Basic → Convert** with
MolSysMT and the [human review](pre_1_0_human_review.md#tabs-independent-windows-and-project-recovery)
with Diego. Task 7.2 remains open. The final 1.0 pair is deferred.

**2026-12-25 — Collection documentation and client reception.** The
[handoff](view_and_viewer_implementation.md#current-handoff) records
30 of 31 tasks verified. The [public examples](view_and_viewer_implementation.md#documentation-evidence)
passed in JupyterLab. The [nine client checks](view_and_viewer_implementation.md#development-reception-on-december-25)
include published migrations from BindingMT and PharmacophoreMT.
OpenCASTp and ElastNetMT accepted their development revisions. Liliana
confirmed the TopoMT integration at `7f81135a` in
[TopoMT #202](https://git.uibcdf.org/MolI/topomt/issues/202). This closes
2.3. The human review in 7.2 is the last open task in the implementation plan.
Resume the documentation review with MolSysMT at **Tools → Basic → Convert**,
then review MolSysViewer and repeat the [human walkthrough](pre_1_0_human_review.md#tabs-independent-windows-and-project-recovery)
for tabs, independent popups and project recovery. The maintainer deferred
the exact 1.0 pair until a separate decision after both reviews.

**2026-12-24 — Collection windows and projects.** The [implementation handoff](view_and_viewer_implementation.md#current-handoff)
recorded 28 verified tasks at source level. [Popup targeting and transfers](view_and_viewer_implementation.md#independent-popup-targets-and-transfers)
passed in JupyterLab. The [mixed case](view_and_viewer_implementation.md#mixed-notebook-and-tab-budgets)
checked OpenCASTp, a pending translation and 30 cold switches on the
RTX 2080 Ti. A [fresh kernel](view_and_viewer_implementation.md#project-recovery)
recovered five views from each MSVP. Qt passed on the connected display.
Sabueso passed both 3PTB controls with its published migration `79e0f55f`.
Continue with 7.1 and finish client adoption under
2.3. The [paired migration](view_and_viewer_implementation.md#integrated-source-pair)
landed in both main branches with MolSysMT #772.

**2026-12-23 — Human review in progress. View and Viewer direction agreed.**
The 181L copy and independent translation appeared below the original in
JupyterLab. The maintainer verified that the independent translation left
the original coordinates unchanged. The [design](view_and_viewer_work_plan.md#popup-targets)
includes independent **Pin to view** and **Follow active view** controls
for canvas and Studio/Add-ons popups. Phase 0 fixed result placement
across notebook outputs and delayed closure after transfer on the current
`MolSysView` API. Both passed in JupyterLab, including a delayed close
from an external result window. The [implementation handoff](view_and_viewer_implementation.md#current-handoff)
records headless scene operations and single-view notebook redisplay.
Shared add-on state now lives on the view and survives panel remount.
Participating panels suspend during workspace navigation and resume
with a fresh binding. The Python `Viewer` collection owns views before
display. Jupyter outputs can follow the collection's tabs or pin a view.
Independent popup targeting and native Qt collection windows remain planned.
The next human observation is **Jupyter save and reopen** in the
[Studio walkthrough](pre_1_0_human_review.md#studio-in-jupyterlab), followed
by Movie authoring, keyboard navigation and reopening.
The [public contract review](pre_1_0_expansion_work_plan.md#public-contract-before-documentation)
records the scope to document while MolSysMT completes its documentation.
Studio prepares editable structural stills with external Blender 4.5 LTS.
Python and Studio can render structural Movies to MP4 using Cycles CPU,
including single-atom callouts. The Linux Jupyter profile is a target for
stable support after exact-pair qualification. General scientific overlay
composition is outside that profile.
[Evidence and replay](development_data.md#december-22-structural-cpu-cycles-admission)

The scoped API, reporting and Movie checks in `MolI_dev@3.14` passed
777 tests, with three live Jupyter cases skipped. The regenerated
[capability audit](capability_audit.md) records 37 Movie methods and the
public API snapshot has no drift. A headless pentalanine check verified the
walkthrough's key times and the MSV round trip. Remaining human observations,
hosted CI and exact installed qualification are pending.

**2026-12-21 — matched Mol* framing, trajectory recovery, a native Qt dock and publication proofs.**
Start from Forgejo `main` in `MolI_dev@3.14`. The latest rendering
checkpoint records code, inputs and acceptance checks.
[Delivery order](pre_1_0_rendering_work_plan.md#delivery-order)

- **Completed.** Phase 0a is implemented. Phase 0b and phase 1 have
  automated evidence on the measured hosts. Phase 2 has independently
  readable 181L and TcTIM print proofs, a style gallery and 22 reproduced
  181L illustration renders. The separate 181L proof routes the Asp10 O
  leader clear of HOH 230. [181L results](performance/181l_illustration_20261219.md)
- **Quantitative comparison.** Two physical GPU runs recovered the same
  native images and 20 visible 1TCD sites. The 4–8 Å Viridis assignments,
  contact data, legend and linked plot stayed fixed on white and navy.
  Local contrast changed. The plot remains necessary for exact readings.
  [1TCD evidence](performance/tctim_illustration_20261220.md)
- **Editable 181L.** The [portable frame](performance/181l_scene_package_20261220.md)
  and [verified wall transfer](performance/181l_wall_transfer_20261220.md)
  produced a [self-contained Blender project](performance/181l_blender_project_20261220.md).
  It reopened with the same camera, identity, scale and plane scopes.
  The built-in control inverts the structural cut while keeping both
  wall mouths fixed.
- **Cycles CPU.** Two fresh processes reproduced the 181L still and
  its receipt. Cancellation during sampling preserved the previous image
  and retired Blender and task staging. [Worker and still](performance/181l_cycles_cpu_20261220.md)
- **Cycles figure.** The [relocated 181L bundle](performance/181l_cycles_figure_20261220.md)
  recovered the scientific observation, original samples and label layer.
  At half alpha the Cycles and Mol* silhouettes overlap by 97.38% of their union.
- **Physical Cycles GPU.** The [matched OptiX still](performance/181l_cycles_optix_20261220.md)
  ran on the selected RTX 2080 Ti with a separately observed Blender PID.
  Its half-alpha silhouette matched the CPU frame pixel for pixel.
- **Studio still.** The [dispatch check](performance/181l_studio_cycles_dispatch_20261220.md)
  launched Blender with the live 181L perspective camera from a prepared project.
  [Native Jupyter](performance/181l_jupyter_cycles_20261220.md) repeated the
  route on CPU and the selected RTX 2080 Ti. Cancellation and rejected GPU
  selection preserved the previous result and receipt.
- **Editable TcTIM.** The [second Cycles scene](performance/tctim_blender_20261220.md)
  reopens with 103 contacts, 68 editable scalar sites and the linked vector
  plot. Native Jupyter produced CPU and OptiX stills from the prepared pair.
- **Cycles Movie.** The [three-second 181L benchmark](performance/181l_cycles_movie_20261220.md)
  samples a saved Movie, renders six camera poses, resumes after cancellation
  and corruption, and verifies the decoded timestamps, order and duration.
  The [lysozyme and HED benchmark](performance/hed_cycles_movie_20261220.md)
  additionally changes molecular structures and preserves the plot, legend,
  measurement and contact coverage from each evaluated sample.
  [Native Jupyter](performance/hed_cycles_movie_20261220.md#studio-and-python)
  verifies cancellation, corrupt-film replacement, resumption, decoding and
  invalidation of the prepared option after editing the Movie.
  The [24 fps source benchmark](performance/hed_cycles_motion_20261220.md)
  follows all 72 samples and measures held frames and a denoised motion control.
  [Native Jupyter at 24 fps](performance/hed_cycles_motion_20261220.md#studio-and-python-at-24-fps)
  receives the same 72 films through Studio and Python.
  The [animated lighting control](performance/hed_cycles_lighting_20261220.md)
  transfers the evaluated light values and verifies their effect across all
  72 samples in the prepared Python export.
- **Linked Movie and GPU.** The [new checkpoint](performance/hed_cycles_preview_and_webgpu_20261220.md)
  verifies HED surface and opacity transfer, post-failure MP4 publication,
  Jupyter preview retirement across 30 closes and saved-session reopening.
  The 181L comparison reproduces picks in native Vulkan and physical
  WebGL2. Both HP35 scales preserve coordinate order through reused GPU
  buffers. [Shared evidence](development_data.md#december-20-linked-cycles-movie-and-gpu)
- **Live linked 181L and offscreen comparison.** Two notebook panes receive
  live camera and cut revisions, recover across kernel WebSocket
  reconnection and compare isolated and reused Blender children. Physical
  Chrome WebGPU matched 181L and transported both HP35 scales. The neutral
  offscreen control compares CPU and OptiX Cycles with OSPRay CPU.
  [December 21 evidence](performance/181l_linked_cycles_and_offscreen_20261221.md)
- **Approved stills and publication-scale rendering.** The approved 181L
  shot retains its camera and sections while live navigation continues.
  TcTIM retains its measured scalar sites with two active cuts. The whole
  frozen 181L scene has physical WebGPU and WebGL2 evidence, and the
  offscreen comparison extends to 1600 × 1200 with repeated trials.
  [Approved stills and browser parity](performance/181l_approved_cycles_and_publication_gpu_20261221.md)
- **Native Mol* and installed receiving.** The isolated Vulkan backend
  picked Asp10 O and restored its selection in WebGL2 after a forced
  loss. The opaque surface varied on Vulkan and compatibility picking
  failed. The installed Linux wheel passed six linked Cycles controls
  and four site-pick checks in Jupyter. Pentalanine reopened with its
  signed dihedral observation and three editable conformers. The
  approved 181L figure reproduced its film and overlay from the MSV.
  [Results](performance/native_molstar_and_approved_figures_20261221.md)
- **Rendering follow-up.** A fixed camera brings the opaque 181L surface
  into agreement in the isolated native comparison. Standalone WGSL
  controls reproduce the two compatibility restrictions. Vulkan
  recovers a nonzero pentalanine frame, model and residue in WebGL2.
  The exact MolSysViewer wheel exercises the native Cycles dock in Qt
  WebEngine with physical offscreen WebGL2. The refined 181L proof keeps
  its figure layer, and the TcTIM review records the limits of scaling
  the dense plot. [Follow-up results](performance/rendering_followup_20261221.md)
- **Publication and compatibility pilot.** Studio composes separate 181L
  annotations and TcTIM plots at a chosen paper size. The pentalanine
  recipe reopened and reordered three conformers with identical render
  bytes per source frame. A local Mol* provider experiment restored the
  181L pick, clip and fallback on compatibility WebGPU.
  [Results and replay](performance/publication_pilot_20261221.md)
- **Python and Studio publication.** The prepared figure now has a shared
  Python composition recipe and a Studio control. TcTIM retains editable
  SVG and selectable PDF text at 178 mm. A matched CPU mesh comparison
  adds physical evidence on the experimental Mol* compatibility adapter.
  [Results](performance/publication_api_20261221.md)
- **Installed publication receiving.** The `f7dd09cf` wheel produced the
  same Studio files through an actual Jupyter kernel and reproduced the
  TcTIM PDF after reopening both scientific sessions in that kernel. A
  freshly attached third widget drew all 3,983 atoms and downloaded the
  same PDF through Studio.
  [Installed results](performance/publication_api_20261221.md#installed-jupyter-receiving)
- **Animated 181L structural cut.** The prepared Movie preserves the
  channel and source anchors across six positions of the structural plane.
  The MSV now carries the editable plane-anchor track. Mol* and prepared
  Cycles received matching points after reopen and out-of-order seeks.
  Interruption and resumption reproduce the continuous sequence.
  [Movie evidence](performance/181l_section_movie_20261221.md)
- **Two independent TcTIM cuts.** The saved Movie and the six prepared
  Cycles renders preserve both planes and all 68 scalar sites. Physical
  WebGL2 reproduced both planes in ten draws, including reverse seeks
  and reopening. [Movie evidence](performance/tctim_blender_20261220.md#two-independent-sections-in-a-saved-movie)
- **Movie section orientation.** Studio edits the signed normal independently
  of the anchor. The combined tracks survived session recovery and reached
  both Mol* and Cycles on 181L and TcTIM.
  [181L](performance/181l_section_movie_20261221.md#rotation-and-translation-in-the-same-movie)
  [TcTIM](performance/tctim_blender_20261220.md#independent-rotation-of-both-sections)
- **Pentalanine Cycles Movie.** The saved structure track delivers conformers
  0 → 8 → 3. Native Mol* confirms the same atoms, signed angle and plot
  cursor. The decoder verifies the 72 molecular images and captions.
  [Evidence](performance/publication_pilot_20261221.md#a-saved-movie-of-the-three-conformers)
- **Mol* provider check.** The official `51e60324` snapshot still fails
  the physical compatibility pick. The archived experimental patch
  still restores the draw, pick and recovery on the same snapshot.
  [Provider evidence](performance/publication_api_20261221.md#maintained-provider-check)
- **Visible 181L on Nauta.** Installed Qt passed on the Quadro M2000.
  The GTX 1080 kept the Asp10 selection through automatic WebGL2 recovery,
  while the visible Mol* check returned transparent viewport readbacks.
  [Desktop evidence](performance/181l_nauta_desktop_20261221.md)
- **Visible 181L on Ixtlilton.** The HDMI RTX 2080 Ti passed the Vulkan
  presentation and device-loss check. The readback stages agreed in both
  visible and headless NVIDIA runs. Diego saw 181L on the monitor.
  [Hardware receipts](development_data.md#december-21-visible-vulkan-on-ixtlilton)
- **Installed Qt on Ixtlilton.** The native file chooser, ten scene
  replacements, captures during playback and add-on panel reopening passed
  in Qt WebEngine on the HDMI RTX 2080 Ti. With the window minimized or
  hidden, capture preserved the previous file and succeeded after the
  window returned. An [installed contention replay](development_data.md#december-22-contended-camera-replies-in-installed-qt)
  confirms that the synchronous camera request receives the exact native
  pose after scene unlock.
- **Installed Jupyter preflight.** MolSysViewer `6ac025e2` and MolSysMT
  `3cf36e507` passed all six Jupyter CI profiles, 30 PNG retries and 30
  recoveries in one kernel with zero closed views retained.
  [Receipts and replay](development_data.md#december-22-installed-jupyter-with-molsysmt-025)
- **Installed MolSysMT add-on.** MolSysViewer `6ac025e2` and corrected
  MolSysMT `6b3d4bc76` passed 104 headless checks and all seven continuous
  Jupyter controls. Both scenes recovered in the same kernel and the
  notebook continued scientific work. [Receipts and replay](development_data.md#december-22-installed-add-on-after-the-h5msm-correction)
- **HP35 System panel.** The first visit builds controls for the
  visible chains. Native Jupyter checks both keyboard directions,
  scrolling to the last chain, annotations and Movie recovery.
  [Installed comparison](development_data.md#december-21-system-chains-mounted-on-demand)
- **HP35 Movie at both scales.** The same installed pair exercises
  the 104,856- and 314,568-atom sessions with nonconsecutive seeks,
  animated cuts, PNG capture and reopening in one kernel per scale.
  IPython retained a closed view through the traceback of a contended
  `camera_snapshot` event. The [camera correction and replay](development_data.md#december-22-camera-feedback-and-kernel-recovery)
  released both views in each scale and reproduced all 28 PNGs. Its
  final installed pair completed 30 scientific recoveries in one
  kernel with zero closed views retained.
  [December 22 replay](development_data.md#december-22-installed-hp35-movie-at-314568-atoms)
- **Core browser preflight.** All 66 suites passed in one local run with
  MolSysViewer `a102f7fe` and the MolSysMT `3cf36e507` development wheel.
  The staged core job now requires the exact MolSysMT archive receipt.
  [Results and replay](development_data.md#december-22-complete-core-browser-run-with-molsysmt-025)
- **Frozen structural still and installed hosts.** A newly saved MSV
  produces an editable Cycles still with the saved camera and active
  cut. Selection identities travel with the project. Four Jupyter
  profiles and both native Qt tests passed with MolSysMT `6b3d4bc76`.
  [Receipts and replay](development_data.md#december-22-frozen-structural-still-and-installed-hosts)
- **Pending review.** The human walkthrough and print review are ready.
  Qualify the locked Mol* 5.13.1/WebGL build at the candidate checkpoint.
  A maintained WebGPU provider is a separate follow-up.
  [Candidate checklist](#candidate-acceptance-checklist)

## Rendering and performance evidence

The isolated publication case in `0aba2098` follows the `f33f9701`
onboarding checkpoint and preserves the two original references.
[Publication case](performance/181l_publication_20261215.md)

[Phase 0a](pre_1_0_rendering_work_plan.md#0-reliable-exports-and-baseline-measurements)
covered [late PNG replies](https://git.uibcdf.org/MolI/molsysviewer/issues/398)
and [producer precision](https://git.uibcdf.org/MolI/molsysviewer/issues/399) in `db3f0f02`.
The [seven feature phases](pre_1_0_rendering_work_plan.md) remain in scope.
The [automated phase 0 review](pre_1_0_rendering_work_plan.md#remaining-0b-work)
is complete on the measured hosts. The 181L visible Vulkan check also
passed on Ixtlilton.
The [lighting experiment](performance/181l_lighting_20261217.md),
[Python image and figure exports](performance/181l_illumination_api_20261217.md)
and [Studio downloads](performance/studio_illumination_20261218.md) complete
steps 1–3. The [181L print comparison](performance/181l_print_20261218.md)
and [TcTIM distance map](performance/tctim_scalar_20261218.md) cover the
automated part of step 4. Human review at publication size is pending.
The [181L style trial](performance/181l_preset_20261218.md) exposed
two regressions in the rendering path. `9f38b76a` resolves Mol* preset
references and preserves section planes through live style changes.
The neutral treatment is a comparison using the existing API.
The [Studio round trip](performance/181l_studio_style_20261218.md) recovers
the same scene from a work file or both Python fragments. The editor
retains the accepted uniform colour and Export captures the originating
canvas before generating code. Ordinary Studio and benchmark print images
are separate controls. The [two-panel pilot](performance/181l_panels_20261218.md)
rebuilds the 181L overview and detail from a recovered MSV. Its fixed
layout uses the existing producer route. The [TcTIM plot](performance/tctim_plot_20261218.md)
in `84c8505d` links 68 exact minima to 103 measured contacts. The
independent reader recovers the same measurements and molecular
pixels from a 300 ppi proof. The [181L vector proof](performance/181l_vector_20261218.md)
in `f7d431f8` recovers native 300 and 600 ppi layers, selectable labels,
the original cut, two mouths and the projection of Asp10 O. Its SVG and
PDF replay is independent of a one-level Canvas2D marker variation in
the earlier raster comparison. Both layouts are benchmarks. A public
composition API remains open.
The [181L gallery](performance/181l_gallery_20261218.md) in `3e60db1b`
compares four recipes at the same physical size. All 53 lining
assignments survive. Changing colour can affect edge alpha through
SMAA. The [TcTIM synthetic proof](performance/tctim_persistence_20261218.md)
in `126bd2b3` recovers two presence fractions, four coverage states,
the sensitivity to frame 18 and three distances in a fresh process.
Keep it separate from measured 1TCD. Both replay protocols passed.
The [181L illustration trial](performance/181l_illustration_20261219.md)
in `c6ac6d79` reproduced 22 native images across seven treatments.
SSGI ignores outlines by default in Mol* 5.13.1. The light outline on
opaque objects is a candidate for navy. The fixed study revealed an
overlap of the Asp10 O leader with F HOH 230 O. A separate proof
clears that atom without moving the projected anchor or text. These
are print experiments. The public API and initial view are unchanged.
Mol* is the interactive renderer. Blender is an optional external application
in the design. No Blender installation is needed to resume.

1. [Verify the original figures](performance/rendering_181l_20261215.md#verify-from-a-fresh-clone)
   and [the new comparison](performance/181l_publication_20261215.md#read-the-figure).
   On December 16 all eight figures passed scientific replay.
   The reader's MolSysMT Python entry hash starts `7f4f8c40f26f`
   versus `0d9621733c3f` in all eight producers. Its native extension
   `baf0ea84c0e5` matches the six later runs. The two original controls
   used `0a0d24ae5f1c`. The [installed reader](performance/181l_installed_20261216.md)
   recovered all eight figures. Its two MolSysMT hashes differ in both
   series. Use a separate strict check for each native build.
2. [Inspect the publication PNG](performance/181l_publication_20261215.md#what-changed).
   The markers locate two mouth centroids and the projection of chain A
   Asp10 O. The frozen structural plane clips its centre. Keep the MSV
   next to the PNG. A new camera must never redefine the section.
3. [Review the two matched GPU pairs](performance/181l_publication_20261215.md#results).
   The first pair measured 371.0 ms ordinary and 448.4 ms with composition.
   In the second pair the difference fell to 6.8%. Both missed the proposed
   16.7 ms orbit p95.
4. [Review the phase 0b evidence](#resume-development). The [new measurements](performance/181l_interaction_20261215.md)
   cover 181L and TcTIM interaction, repeated disposal, standalone Mol*
   and one live kernel. [Two HP35 sizes](performance/trajectory_scale_20261211.md#physical-gpu-follow-up-on-december-15)
   now have [matched before and after measurements](performance/hp35_state_updates_20261215.md).
   [45219683](https://git.uibcdf.org/MolI/molsysviewer/commit/452196832d72b935affc16787b24a71c1a85b29a)
   keeps all 605 atoms of the capped HP35 peptide in the polymer.
   [c893ccce](https://git.uibcdf.org/MolI/molsysviewer/commit/c893cccee1448c29b624142409889b659debac1c)
   keeps an unchanged Studio counter stable during seeks.
   [6e7fc2a8 and 267ec82b](performance/hp35_studio_20261216.md) build
   each chain once and preserve residue buttons during selection and
   context changes. Median load-to-draw time after decoding fell from
   19.42 to 9.54 s at 104,856 atoms and from 63.89 to 29.56 s at 314,568.
   [Studio layout](performance/hp35_layout_20261216.md) now uses the
   space below the header and confines repaints to individual chains.
   An index updates highlights by the existing group keys. At 104,856
   atoms the median time to two animation callbacks on the second
   selection fell from 283 to 47 ms and from 276 to 48 ms in reverse
   order. The 24 panel crops across both changes matched the controls.
   The [first selection study](performance/hp35_native_20261216.md)
   in [2974e437](https://git.uibcdf.org/MolI/molsysviewer/commit/2974e4377e6211e6cbe7d9bc11e83997d818a244)
   moved marking links to the last Studio dock resize. In four launches
   per version the first click fell from 186 to 117 ms. Opening rose
   from 415 to 443 ms and the median sum fell from 600 to 565 ms.
   That study dispatched clicks directly. With [pointer input after a seek](performance/hp35_hover_20261216.md),
   [0e80e42e](https://git.uibcdf.org/MolI/molsysviewer/commit/0e80e42e8de7452664291f2c90feec5fb2866a99)
   resolves residue actions on the current frame and confines hit testing
   by chain. First hover plus click fell from 1,162 to 300 ms in this
   separate protocol. All six ordinary captures matched the traced runs.
   [84c688db](https://git.uibcdf.org/MolI/molsysviewer/commit/84c688dbcb2482e6638bdc9b046a7168455466cb)
   shares Studio listeners by chain and lets Chrome reuse the sliding
   panel surface. [Reopening the dock](performance/hp35_open_20261216.md)
   fell from 400 to 244 ms with all 31,056 groups mounted.
   [b21cfe6c](performance/hp35_resize_20261216.md) bounds the canvas
   through early animation frames and reversals. The untraced median
   was 228 ms on both builds in the isolated comparison. CSS containment
   remains experimental.
   The [water line experiment](performance/water_lines_20261216.md)
   on GPU 1 improved median draw times on HP35 and solvated POPC.
   The standalone p95 rose in four of six pairs. Keep the installed
   writer. The [Mol* compatibility entries](molstar_compatibility.md#build-inventory)
   protect the [first TcTIM hover](performance/tctim_hover_20261216.md)
   and [submit pick programs together](performance/tctim_pick_linking_20261216.md).
   [a77b1228](performance/tctim_pointer_20261216.md) also keeps a
   pending hover aligned with the current atom when the pointer moves.
   On cold EGL the [first mark after rotation](performance/tctim_marking_20261216.md)
   fell from about 2.5 seconds to 607–723 ms. The
   [HP35 screen check](performance/hp35_variants_20261216.md#pointer-on-the-molecule)
   recovered the right chain in about 310 ms through a marked draw.
   [Shared program scheduling](performance/shared_programs_20261216.md)
   at `24ea428b` removes the extra marking work after animation.
   [First active draws](performance/hp35_async_20261216.md) took
   431 ms for wiggle and 6–7 ms on reuse. Both isolated compilation
   pilots delayed other interactions. Keep the current adapters.
   The orbit p95 and physical presentation remain open.
   [Opening both 181L files](performance/181l_open_20261216.md) reached
   the original wall in all 18 cases. Cold MSV read through marked draw
   took 16.64 and 16.84 s at the median. Reusing Python and the driver
   cache brought those medians to 3.78 and 4.37 s.
   The [startup pilot](performance/181l_startup_20261216.md)
   shifted about 0.57 s from opening to first use of the expert API.
   [MolSysMT PR #765](https://git.uibcdf.org/MolI/molsysmt/pulls/765)
   is awaiting review. MolSysViewer discovery remains unchanged.
   The [first applied draw](performance/181l_draw_20261216.md)
   waited for cylinder color in all 12 cold traces. Pausing replay
   delayed intermediate feedback and slowed reuse. Keep the current loop.
   The [depth pilot](performance/181l_depth_20261217.md) saved 346–444 ms
   on a cold opening. The first transparent draw on native cylinders
   took 125–127 ms instead of 2–3 ms. Keep current depth scheduling.
   [Both 181L cameras](performance/181l_orbit_20261217.md) kept the
   cut and recovered their original interactive images in all 24
   launches. Plain draw p95 was 16.8–17.0 ms. First highlights took
   about 3.6 s cold and 0.35 s with a reused cache after motion.
   The [single-plane pilot](performance/181l_clip_20261217.md)
   saved about 3.8 s from cold MSV read through the first highlight
   after rotation. It delayed a change of clip shape. Keep it isolated.
   [Moving sections](performance/181l_sections_20261217.md) recovered
   every wall click and original image in both cameras. A specialized
   pair delayed a mixed clip. Reusing the general ray intervals saved
   2.38 s on the first pair in the native EGL median. Both pilots
   remain isolated. The [integrated cylinder repairs](performance/181l_interior_20261217.md#final-build-and-next-check)
   bring both cold 181L views to the first mark in about 14.2 s,
   preserve clip state during removal and recover missing surfaces
   at tight camera limits. [Section motion](performance/181l_section_motion_20261217.md)
   now reuses editing meshes. [Section progress](performance/181l_clip_cost_20261217.md)
   reduced the wait to see a new cut in WebGL. [Six CPU comparisons](performance/181l_waits_20261217.md)
   found prior GPU work pending at all 18 long initial intervals.
   One later wait remains unexplained.
   The [Jupyter rerun](performance/hp35_hover_20261216.md#live-kernel-replay)
   preserved the two PNG controls, both Movie frames and the cameras
   across 30 cancelled exports with retries on the rebuilt runtime.
   Reusing a host exposed an unreleased tooltip. [88b918e6](https://git.uibcdf.org/MolI/molsysviewer/commit/88b918e61183f4779aa80067b6a3917bf6771aa5)
   releases its listener and Mol* subscription. One ordinary series
   failed at cycle 11. The retry and two more 30-cycle series passed.
   [86d3195c](performance/181l_interaction_20261215.md#locating-a-divergent-png)
   separates native, label and key changes on any recurrence. The public API is unchanged.

**Scientific context.** The [channel and mouth checks](development_data.md#december-15-channel-and-mouth-picks)
exercise the saved TopoMT and OpenCASTp selections for
[#20](https://git.uibcdf.org/MolI/molsysviewer/issues/20). Use them when
touching geometry or pick identity. The rendering benchmark uses a
different [edited 181L wall](performance/rendering_181l_20261215.md#what-is-held-constant).

**Separate WebGL experiment.** [D1](pre_1_0_consolidation_plan.md#shared-webgl-comparison-d1)
records the reproduction of `789ba7bc` and the maintained regression tests.

**Last source tag, 0.26.0 on December 14.** The annotated Forgejo tag points to
`e84c372f`. The [Linux validation record](development_data.md#december-14-source-tag-for-0260)
includes the installed scientific checks, 64 core browser suites, all 39
documentation checks and 30 recoveries on one kernel.

**Other work on main since the tag.** Studio supports chain and entity
picks, residue range selection, style replay, recent sources and filtering
interactions before paging. See the [Studio contract](studio_interaction_contract.md)
and [parallel host investigations](#parallel-host-investigations).
[Indexed links](../docs/content/user/overlays/shapes/links.md#identifying-a-picked-link)
carry the submitted atom pair and index space through subset extraction
and session recovery. [#397](https://git.uibcdf.org/MolI/molsysviewer/issues/397)
uses TIMs as the consumer. The reference belongs to the provider. MolSysViewer
resolves the endpoints and returns the local pair separately.

## Earlier checks and joint review

The [0.26.0 work plan](next_tag_0_26.md)
covers scientific integrity, installed integration, linked exploration
and experimental embedding. The [installed Jupyter checks](development_data.md#december-11-installed-jupyter-and-documentation-checks)
and [Qt walkthrough](development_data.md#december-11-embedded-host-checks)
used MolSysViewer `61f37ee0` and MolSysMT `600e76ad4`.
The [scale experiment](performance/trajectory_scale_20261211.md)
records first draw, navigation, disposal and bounded binary reads at
104,856 and 314,568 atoms. The [five-scene replay](development_data.md#december-11-surface-and-comparison-replay)
covers 181L walls, fills, atom labels and TIM comparison.
The [controller checks](next_tag_0_26.md#8-controller-maintenance) cover
window-specific measurement replies, PNG cancellation and native pixels.
The [December 12 documentation and Studio checks](development_data.md#december-12-installed-studio-and-documentation-checks)
passed on MolSysViewer `a0937942` and MolSysMT `600e76ad4`. This pair
covered the new walkthrough and the documentation site.
The [December 14 installed follow-up](development_data.md#december-14-popup-navigation-capture-and-movie)
uses MolSysViewer `36765dd9` with MolSysMT `600e76ad4`. It covers six
stationary and eight moving captures, Movie authoring, three decoded
media formats, recovery and offline playback.
The [December 14 scene check](development_data.md#december-14-documentation-scene-inventory)
verified all 13 direct scenes and 26 placements on 18 pages. It also
found a live placeholder on the troubleshooting page that returned
HTTP 404. The corrected page displays the markup for readers to copy.
The [December 14 Jupyter comparison](pending_bugs/recovered_canvas_initial_structure_observation.md#december-14-installed-frame-feedback-and-python-retention)
traced a closed view to an exception during playback feedback. Both
wheels passed 30 scientific cycles. The same closed view survived 29
collections on `61f37ee0`. None survived on `36765dd9`.
The [browser comparison](pending_bugs/recovered_canvas_initial_structure_observation.md#december-14-browser-retaining-paths)
reproduced two JupyterLab retention paths with standalone controls.
Live cells retained old toolbar items. Kernel status callbacks retained
closed widget models even with the toolbar disabled.
Check the current inputs before [resuming development](#resume-development).

**Previous installed evidence.**
MolSysViewer `925b4d96` and MolSysMT `600e76ad4` passed the December 5
installed Linux checks. [Tested scopes and evidence](#december-5-installed-linux-preflight)

**0.25.0 source checkpoint.** The Forgejo tag points to `8d016bbc`.
Its implementation, scope decisions and qualification are recorded in the
[0.25.0 work plan](next_tag_0_25.md).

**Joint 1.0 review.** The
focused source checks and the installed acceptance checklist are ready.
The final producer revisions, installed qualification and maintainer
documentation handoff remain pending.

Work from the Forgejo clone at `~/repos@MolI/molsysviewer` in
`MolI_dev@3.14`. Use the [private tracker](ISSUE_TRACKING.md) for new work.
Commit reviewed MolSysViewer changes to `main` with `[skip ci]` for
incremental checkpoints. Deliver MolSysMT changes through owner-reviewed PRs.

| Area | State at this checkpoint |
| --- | --- |
| Source revisions | The [hosted source run](https://github.com/uibcdf/molsysviewer/actions/runs/44370662706), [November rehearsal](#current-source-pair-preflight) and [December installed checks](#december-5-installed-linux-preflight) each identify their own inputs. |
| MolSysMT review | [#697–#701 are integrated](#molsysmt-add-on-review-and-forgejo-checks). The owner closed [#693](https://git.uibcdf.org/MolI/molsysmt/issues/693) and [#695](https://git.uibcdf.org/MolI/molsysmt/issues/695), and merged [PR #696](https://git.uibcdf.org/MolI/molsysmt/pulls/696) as `61c30c92`. [#694](https://git.uibcdf.org/MolI/molsysmt/issues/694) retains actual Jupyter receiving of the agreed Conda pair. |
| MolSysViewer issue queue | The `pre-1.0` milestone now contains the [nine issues in the checklist](#candidate-acceptance-checklist). [Forgejo #8](archive/export_rework_rough_edges.md) was advanced from the post-1.0 queue and closed on `ea515a2a`. Real Chromium passes the offline relocated HTML test and the rest of the export entry. The accompanying reporting, link, architecture and preview selection passes 461 checks. |
| Mol* and Movie | The [review of all seven Mol* findings](pending_proposals/pre_1_0_molstar_integration_review.md#finding-reconciliation--2026-11-29) uses the agreed **5.13.1** scope. The [complete Jupyter Movie story](pending_proposals/pre_1_0_movie_authoring_export_and_agent_timeline.md#complete-scientific-story-in-jupyterlab) has source evidence for decoded PNG/MP4/WebM, session recovery and offline HTML. Candidate browser and installed host evidence remain due under #34 and #38/#39. [#25](https://git.uibcdf.org/MolI/molsysviewer/issues/25) tracks the later v6 evaluation. |
| Add-on and Jupyter | The [headless selection](pending_proposals/molsysmt_tools_addon_receiving.md#candidate-test-selection--2026-11-29) passes 243 owner cases and 85 host cases with one legacy skip. The [smoke and atom-map route](#receiving-the-remaining-pre-10-milestone-issues), [eight moving captures](pending_bugs/jupyter_moving_popup_capture_deadline.md#passive-chrome-158-on-the-post-374-source) and [30-cycle source control](pending_bugs/recovered_canvas_initial_structure_observation.md#thirty-cycles-on-one-kernel) already have source evidence. Carry their applicable checks into the clean installed candidate. |
| Candidate and publication | The proposed coordinates are MolSysViewer **1.0.0 noarch build 0** and MolSysMT **1.0.0 ABI3 build 1**. Producer SHAs and dispatch branches await coordination and authorization. The older MolSysMT 1.0.0 build 0 predates this source pair. Public tagging, promotion and publication await their own decision. [Joint preparation record](molsysmt_pre_1_0_handoff_20261110.md#proposed-candidate-inputs-and-version-checks). |
| Documentation and human review | The [initial internal reading](#first-contact-documentation) covers first contact, Studio, sessions, Movie, add-ons, the API reference and [27 course notebooks](#public-reference-and-course-examples). [#353](https://git.uibcdf.org/MolI/molsysviewer/issues/353) retains the 13-scene refresh and deployed-path browser check using the fixed runtime. Human receiving remains paused at the TIMs checkpoint below. |
| Suite policy | [Forgejo #41](https://git.uibcdf.org/MolI/molsysviewer/issues/41) has local `policy-v1.6.0` evidence. Its [hosted verification](#molsyssuite-policy-receiving) follows synchronization to the public repository. |

The earlier TIMs Studio review paused on Ixtlilton at MolSysViewer `86f450e0`
and MolSysMT `a8bf1f17a`. The verified control loaded 181L by pressing
Enter, applied the dark background, kept the docked canvas on the right,
and selected the last of 256 plot points under **Structures → Measurements**.
Use the [current review](pre_1_0_human_review.md) with a fresh kernel. The automated check
uses a separately specified 256-point series and verifies a pointer hit,
its annotation and the moved TcTIM figure. The [PharmacophoreMT receiving](#pharmacophoremt-exact-source-receiving)
retains the independent plot, logical shape reference, site key and placement
evidence. The [Qt notes](#qt-add-on-panel-lifetime-and-software-rendering)
retain the experimental host evidence.

Start the preliminary MolSysViewer reading with
[installation](../docs/content/user/introduction/installation.ipynb),
[Studio](../docs/content/user/viewer/studio.md), [sessions](../docs/content/user/export/session.md)
and [Movie](../docs/content/user/movie/index.md). Use the
[MolSysMT source documentation](https://git.uibcdf.org/MolI/molsysmt/src/commit/a8bf1f17a94032216e7dcd9b924b2fdba6892375/docs)
with its owner's reading packet. Record findings against the exact revision.

## What is next

### Resume development

With [G5](pre_1_0_consolidation_plan.md#development-checks-g5) complete,
continue measuring [workflow speed](pre_1_0_speed_and_maintenance_plan.md#1-speed-across-workflows)
and review [maintenance risk](pre_1_0_speed_and_maintenance_plan.md#2-maintenance-risk)
including the cost of any optimizations.

For the architecture work, resume from the
[current task and evidence](view_and_viewer_implementation.md#current-handoff).
Follow the [delivery sequence](view_and_viewer_work_plan.md#delivery-sequence) and
[integration matrix](view_and_viewer_work_plan.md#integration-matrix).
Phase 4 tests [mixed windows](view_and_viewer_work_plan.md#mixed-window-exercise)
in one kernel. Phase 6 tests [project recovery](view_and_viewer_work_plan.md#project-recovery-exercise)
in a clean kernel.
The [collection examples](../docs/content/user/viewer/collections.md)
passed in JupyterLab. Use the
[human review notebook steps](pre_1_0_human_review.md#studio-in-jupyterlab)
for the current API.

The [#33 admission review](pre_1_0_expansion_work_plan.md#candidate-scope-and-qualification)
records the delivered controls, the proposed support scopes and the
remaining candidate and human checks. The three experimental Build
routes and the installed Jupyter receiver reached MolSysMT main.
The documentation scope includes comparison within one trajectory.
Optional DataCard styling and scientific cost preflight move past 1.0.
After both steps resume the [MolSysViewer human review](pre_1_0_human_review.md)
on development sources. MolSysMT goes first in the subsequent editorial
review. The exact installed pair remains deferred.
Follow the [reviewed public contract scope](pre_1_0_expansion_work_plan.md#public-contract-before-documentation)
when settling the examples. Studio
prepares editable stills from a live structural scene. Python and the
Movie panel render the trusted structural project ZIP to MP4. The
pentalanine check follows structure, camera and section changes through
the decoded video. A single-atom callout follows ALA 2 HB1 and disappears
at the sample authored as hidden. Target stable support for the structural
CPU profile on Linux in 1.0. Receive still preparation and Movie export on
the selected installed pair before updating the public stability record.
[Studio Movie and callout evidence](development_data.md#december-22-studio-structural-cycles-movie-and-atom-callouts)
[Linux structural receiving with 181L and pentalanine](development_data.md#december-22-structural-cpu-cycles-admission)

**Mol\* provider follow-up.** Use the standalone compatibility controls to
receive the first maintained fix that changes picking or depth on the
compatibility adapter. The [current provider result](performance/publication_api_20261221.md#maintained-provider-check)
keeps the experimental comparison available. Use the
[Ixtlilton physical and headless replay](development_data.md#december-21-visible-vulkan-on-ixtlilton)
to compare new provider builds. The transparent viewport readback
from the Nauta trial remains host-specific evidence. Use Ixtlilton
for graphics and installed Jupyter while
[Nauta's GTX 1080 runs wait for the power supply replacement](performance/181l_nauta_desktop_20261221.md#nauta-restart-investigation).
The [181L cut sweep](performance/181l_section_movie_20261221.md)
and [TcTIM two-plane Movie](performance/tctim_blender_20261220.md#independent-rotation-of-both-sections)
qualify both anchor and normal animation. The
[pentalanine Movie](performance/publication_pilot_20261221.md#a-saved-movie-of-the-three-conformers)
qualifies measured conformer changes, playback recovery and decoded output.
The [HP35 scale Movie](development_data.md#december-21-sectioned-movie-at-104856-atoms)
adds saved-session recovery and offline playback with a moving cut and a
persistent selection at 104,856 atoms. The
[installed Jupyter replay](development_data.md#december-21-installed-hp35-movie-in-jupyter)
also passes pause/resume, recovery into a fresh widget and native PNG capture.
The [encoded video and Cycles samples](development_data.md#december-21-hp35-mp4-and-cycles)
verify all 14 decoded H.264 frames and transfer the native cartoons,
camera and animated cut at three of those times.
The [complete HP35 Cycles Movie](development_data.md#december-21-complete-hp35-cycles-movie)
receives the moving plane and all 24 cartoons at each of the 14 times.
It reproduces the same PNGs and MP4 after interruption and replaces a
damaged frame independently.

**Remaining phase 2 work.** The
[178 mm PDF proofs](development_data.md#december-21-publication-review-at-178-mm)
are ready for the human print review. Check site names, distances and
nearest-partner labels in TcTIM, and the two mouths, channel wall and
projected Asp10 oxygen in 181L. Record those observations before
choosing a public preset. For a scientific
extension, select a measured ensemble with provider-owned observations
and an appropriate sampling model before interpreting uncertainty. The
HP35 control uses synthetic motion. Use the
[installed System panel check](development_data.md#december-21-system-chains-mounted-on-demand)
to cover first use, keyboard navigation and annotations on the
candidate runtime.
The [HP35 lighting comparison](development_data.md#december-21-hp35-cycles-lighting-comparison)
favors the reference rig on white and soft fill when the same image needs
to work on light and dark backgrounds. Use the comparison sheets for the
publication review.
[Scientific visualization across phases](pre_1_0_rendering_work_plan.md#scientific-visualization-across-phases)

The [first-day exercise](rendering_first_task.md#first-day) now leads to a
[working comparison](performance/181l_publication_20261215.md). Keep
ordinary PNG defaults and use the benchmark for the print treatment.
The [live PNG scenario](performance/181l_interaction_20261215.md#live-jupyter-capture)
passed 30 retries and a real Movie conflict in a source kernel. Check the
[browser evidence](performance/181l_interaction_20261215.md#studio-and-movie)
before interpreting the hardware run. The [eight-CPU checks](performance/181l_interaction_20261215.md#software-checks-on-eight-cpus)
passed Studio, Movie and interaction geometry with unchanged limits.
The four-CPU failures remain relevant on constrained hosts. Movie
retains a local source path in its manifest. Review that field before
sharing the original containers.

[34ccb83c](https://git.uibcdf.org/MolI/molsysviewer/commit/34ccb83c4577ad5321fb10771c26964e4dc04a04)
covers the paired [idle and movement measurements](performance/181l_interaction_20261215.md#paired-polling-on-181l-and-tctim),
[TcTIM picks and orbit](performance/181l_interaction_20261215.md#tctim-interface)
and [Movie diagnostic](performance/181l_interaction_20261215.md#software-deadlines-on-four-cpus).
Keep native polling at 30. Neither waiting for a GPU fence nor waiting for
a stable draw gave the first software Movie capture enough margin on four CPUs.

The [first shaded draw and context recovery](performance/hp35_preparation_20261216.md)
are covered in `75e92e40`. Use the [Mol* compatibility inventory](molstar_compatibility.md)
when changing native integration. The locked version remains 5.13.1.
[Canvas resize and repeated openings](performance/hp35_resize_20261216.md)
now have fractional scale, reversal and untraced checks. For slow actions
measure delay before dispatch separately from the animation.
The [second board and chemistry comparison](performance/water_lines_20261216.md)
is complete. Use the device allocation check when distinguishing the
three RTX 2080 Ti boards. Keep the prototype out of ordinary builds.
The [TcTIM replay](performance/tctim_cadence_20261216.md) reproduced
both native picks and the original PNG on all 51 runs. The ordinary
orbit p95 remained at 16.8–16.9 ms. The previous GPU work had finished
on all 300 instrumented ticks. Keep the 16.7 ms target.

[4ea4c07b](https://git.uibcdf.org/MolI/molsysviewer/commit/4ea4c07be7998f49c0dd9acebeb66fc166e79895)
fixes two [lost first hits](performance/tctim_hover_20261216.md#why-the-first-hover-vanished)
with a cold driver cache. All 918 visits returned the right atom,
including an isolated replay. Median time from pointer handler to marked
draw on revisits was 34.3–34.4 ms.

[20c095ed](https://git.uibcdf.org/MolI/molsysviewer/commit/20c095ed32c74c88ace7ae8d6a817d6b8e89581d)
waits for an actual identification request before submitting the pick
programs together. [Both launch orders](performance/tctim_pick_linking_20261216.md#matched-build-comparison)
reduced cold time to the first atom by 34–36% and to a marked draw by
22–23%. A speculative startup request stalled one orbit step for
1.31 s. Keep it experimental.

[a77b1228](https://git.uibcdf.org/MolI/molsysviewer/commit/a77b12284e6cc5462f05de6fc873a1b96e6dc68d)
corrects a [pending screen hover](performance/tctim_pointer_20261216.md)
that could report A His96 over B Thr76 or the background. All six
controlled changes, two same-pixel returns and 48 rapid pairs passed
on the revised build. Both 181L figures recovered three times with
matching RGBA.

[c72fbdfa](https://git.uibcdf.org/MolI/molsysviewer/commit/c72fbdfa123c718f9768f38b8c5b9524c6ecfa14)
omits inactive animation in static vertex programs. The
[first marking study](performance/tctim_marking_20261216.md) separates
the two program waits from geometry and shading. Cold first draws fell
71–75% in two launch orders. All 1,224 visits found the original atoms.
Movie, both 181L figures and native animation controls passed. Export
timing showed no consistent gain.

The [HP35 replay](performance/hp35_variants_20261216.md) at `e3586043`
covered cold and reused caches, all three styles, movement, reopening,
native effects and two WebGL restores per build. Cold first hovers
from the panel improved 90–91%. First activation of each native effect
incurs compilation. A later static hover also linked three unused
programs. The [disposable experiment](performance/hp35_variants_20261216.md#unused-marking-programs)
skipped those links and recovered the requested effect on reuse.

[24ea428b](https://git.uibcdf.org/MolI/molsysviewer/commit/24ea428b12e33c3342d9f938f84a0adb3a2fcecd)
integrates the [shared program change](performance/shared_programs_20261216.md).
Two owners, both link modes, final release, reacquisition, WebGL recovery
and disposal passed. After animation, traced HP35 panel hover fell from
700.6 to 133.4 ms. With wiggle requested again it fell from 719.2 to
300.0 ms. Keep the Studio preparation policy.

The [asynchronous HP35 study](performance/hp35_async_20261216.md)
at `92518c1e` covered interruption, input, pause, picks and reuse.
Delaying every shader slowed the first paused mark. Delaying only
depth, emissive and tracing improved first color but raised the sum
of four first draws by 7.5% and 11.2%. Neither pilot ships.
Recover the [29 launches](development_data.md#december-16-hp35-asynchronous-effects)
before revisiting this decision.

The [181L file-to-highlight study](performance/181l_open_20261216.md)
at `5731f33b` checked both cameras, the original cut, the two mouths
and all 53 atoms through a real wall click. A fresh replay from the
[shared files](development_data.md#december-16-opening-181l-through-the-first-pick)
recovered the publication case. The [startup comparison](performance/181l_startup_20261216.md)
at `26179289` found shared import costs in both orders. The isolated
MolSysMT factory retained all six providers and 26 panels through
session recovery. [PR #765](https://git.uibcdf.org/MolI/molsysmt/pulls/765)
proposes this change in MolSysMT. Repeat with the integrated reader
and provider if accepted. The third export pause followed generation
2 collection. Moving it earlier did not save time. Keep collection
unchanged. The [shared replay](development_data.md#december-16-181l-startup-costs)
recovered one ordinary case and both publication variants.
The [first applied draw study](performance/181l_draw_20261216.md)
at `1c230e39` checked both cameras in 28 openings. A paused loop
created 22 fewer program objects and saved 0.92 and 0.68 s to the
complete cold scene. It removed all intermediate draws and increased
the median on reuse. The pilot stays isolated. The
[replay](development_data.md#december-16-first-applied-draw-of-181l)
recovered both publication controls byte for byte, the wall mark
and all 53 indices.

The [December 17 depth comparison](performance/181l_depth_20261217.md)
at `f7b6a3a1` isolated two unused cylinder links. All 24 181L openings
kept the two views and the 53-atom wall. The [native controls](development_data.md#december-17-cylinder-depth-in-181l)
covered opacity, export, real picks and two context restorations per
launch on SwiftShader and EGL. Deferral shifted a synchronous wait
to the first transparent draw. Keep the pilot isolated.

The [181L orbit comparison](performance/181l_orbit_20261217.md)
at `a6aac6b5` recovered all poses, structural and mouth planes, wall
clicks and PNGs. Both cameras missed 16.7 ms at p95. The longest
measured GPU interval was 12.18 ms. A [fresh replay](development_data.md#december-17-orbits-of-both-181l-cameras)
recovered both publication launches. The scoped rotation, first
draw, depth, TcTIM cadence and 181L recovery checks passed 97 tests.
The [cylinder comparison](performance/181l_clip_20261217.md) at
`21529400` reproduced the cold wait using a plane outside the visible
geometry. The pilot shortened the first pick and marked draw in
both 181L views. All 16 openings retained the cut, atom identities
and images. Switching from a plane to a sphere linked three more
programs and delayed the first interaction. The [replay](development_data.md#december-17-cylinder-clipping-and-first-interaction)
covers both native backends, changes in clip type and two context
restorations each. The runtime still uses the current programs.
At `b1b181c6` the [section study](performance/181l_sections_20261217.md)
compared translation, inversion, removal and restoration of one
and two structural planes. All eight real launches retained the
original coordinates, independent mouth planes and image on return.
One early native removal was black after context restoration.
The [confirmed runs](development_data.md#december-17-moving-structural-sections-in-181l)
matched all 37 frames per backend and build. The cause remains open.
Specializing the pair increased live programs and delayed a mixed
clip. A [general shader pilot](development_data.md#december-17-ray-intervals-for-general-clipping)
kept the same program counts and improved cold EGL timings with two
planes. Neither pilot is in the build. The scoped rendering and
compatibility checks passed 184 tests. Fresh builds recovered the
publication pair for each pilot and the native EGL interval case.

Using `4adcff45` as control, [cylinder interiors](performance/181l_interior_20261217.md)
reduced median cold EGL picking from 1,657 to 813 ms on the native
one-plane case. The first publication rebuild exposed an invalid
WebGL uniform upload on removal. Synchronizing clip values with each
render-item update took the stress result from 11 errors in 38 removals
to zero. A separate [near-plane comparison](development_data.md#december-17-cylinder-camera-limits)
recovered four cylinder centres while retaining true far rejection.
All three [compatibility changes](molstar_compatibility.md#build-inventory)
are in the source build. Both original MSVs, two cache states and
the independent publication pair retained nine images each and
the complete wall. Scoped validation passed 152 rendering tests,
77 compatibility and build checks, TypeScript, JS unit tests and
the native picking, scientific workflow and scene contract browser
suites. Hosted checks remain outstanding. Applied p95 reached
21.9 ms on the rebuild.

Using `d6e27a6d` as control, [the motion study](performance/181l_section_motion_20261217.md)
separated message delivery, clip application, editing discs, tick
entry and GPU time. The second draw in each tick advances temporal
sampling. Keep it. Updating the existing triangle shapes eliminated
330 disc replacements per two-sweep opening. Plain p95 fell from
17.2–19.0 to 16.9–17.2 ms. All 22 launches including the independent
[replay](development_data.md#december-17-section-motion-and-editing-discs)
retained the original nine images for each camera and the complete
53-atom wall. The 181 scoped Python checks, TypeScript, JS unit tests
and five core browser suites passed. Hosted checks remain open.

From `6e275fcb`, [the component and pointer study](performance/181l_clip_cost_20261217.md)
isolated an early progress yield inside the first visual. Starting
the interval on the moving section's data tree reduced median Studio
input to first matching pass from 16.9 to 9.3 ms. At 60 Hz it fell
from 18.2 to 6.2 ms. One intermediate input between draws had no
separate pass. The [independent build](development_data.md#december-17-cost-of-moving-the-181l-cut)
kept the original scientific state and images. Its one-plane p95
reached 19.2 ms. All 42 openings recovered the reference images.
The 183 scoped Python checks, 81 compatibility and build checks,
TypeScript, JS unit tests and eight core browser suites passed.
Hosted CI remains outstanding.
The [publication follow-up](performance/181l_waits_20261217.md)
recovered all nine PNGs per launch. The older ordinary opening with
three fewer programs remains unexplained.
The [phase 0 review](pre_1_0_rendering_work_plan.md#remaining-0b-work)
still needs physical presentation, visible Qt and human evidence.

The [181L Studio rehearsal](performance/181l_trials_20261216.md)
found that the editing disc intercepted right clicks on Asp10 O.
[a45ac5bf](https://git.uibcdf.org/MolI/molsysviewer/commit/a45ac5bfe1a5299b6c52fe0e8823771e3b631c33)
disables picking on that disc alone. The label recovers atom 82.
The wall recovers all 53 atoms. Both live camera poses and the frozen
cut survived. All six new EGL images matched the corresponding controls.
Keep the native Studio PNG separate from the print study.

The [installed checks](performance/181l_installed_20261216.md) used a
wheel built at `a47b4d93`. A fresh installation reproduced the full
181L reader report. Five real kernels covered PNG retries, moving files,
popup steps, view disposal and recovery after two hidden-tab timeouts.
Use the [shared pair and replay commands](development_data.md#december-16-installed-rendering).
The historical producer files, prolonged notebook campaign and hosted
qualification remain separate.

The December 17 [phase 0 review](pre_1_0_rendering_work_plan.md#remaining-0b-work)
includes the 30-cycle source Jupyter rerun. Physical presentation,
visible Qt and on-screen trials are deferred by the maintainer.
The [blind figure reading and five Studio trials](performance/181l_trials_20261216.md#run-the-two-observations-separately)
still have zero participants. Retain those checks before deciding on
a default. The proposed 16.7 ms motion target remains open.

### Parallel follow-up and qualification

1. Use the [popup step control](pending_bugs/recovered_canvas_initial_structure_observation.md#popup-navigation-before-saving-on-december-14)
   for [#36](https://git.uibcdf.org/MolI/molsysviewer/issues/36) when qualifying a new pair.
   Keep the first pre-save Python assertion and the identity of each surface.
2. Track [#396](https://git.uibcdf.org/MolI/molsysviewer/issues/396). On December 14
   the [JupyterLab toolbar proposal](https://github.com/jupyterlab/jupyterlab/issues/20853#issuecomment-7722778547)
   described releasing subscriptions when replacing the toolbar while keeping
   command context on the cell. [Our reply](https://github.com/jupyterlab/jupyterlab/issues/20853#issuecomment-7724329438)
   separates two checks. The current item list should still respond to updates
   and retired toolbars should be collectible while both cells remain live.
   The [local patch report](https://github.com/jupyterlab/jupyterlab/issues/20853#issuecomment-7724933203)
   passes that positive control and collection in Node. The author
   still has the Jest and browser checks pending. For
   [disposed comms](https://github.com/jupyterlab/jupyterlab/issues/20854),
   [PR #20861](https://github.com/jupyterlab/jupyterlab/pull/20861)
   disconnects the kernel status listener on disposal. On December 27
   it was open for review at `6a35ad89` and awaiting merge. Repeat the
   [standalone check](development_data.md#minimal-jupyterlab-reproducers)
   against a reviewed revision of each fix before another run with MolSysViewer
   and MolSysMT. Both upstream reports remain open at this checkpoint.
3. When changing indexed link rendering, run the [Python remapping checks](../tests/shapes/test_indexed_links.py)
   and the [scene object identity suite](../molsysviewer/js/tests/e2e/scene-object-identity.e2e.ts).
   The latter picks Mol* cylinder groups before and after reopening an
   extracted session. It also checks group numbering after native filtering.

### Parallel host investigations

1. [#22](https://git.uibcdf.org/MolI/molsysviewer/issues/22) still needs the
   hosted `remote-portable` result on an agreed revision. The
   [Ixtlilton hardware run](pending_proposals/post_1.0/reproducible_browser_and_render_worker_e2e_evidence.md#managed-gpu-recovery-on-ixtlilton)
   passed with a new render process and three independently decoded 1080p
   streams. Keep the December 5 pre-video disconnect as a separate observation
   if it recurs. The December 14 restart followed successful video decoding.
   Preserve the [download diagnostics](pending_proposals/post_1.0/reproducible_browser_and_render_worker_e2e_evidence.md#download-diagnostics)
   on the next hosted run.
2. Retain the [automated installed Qt run](development_data.md#december-22-contended-camera-replies-in-installed-qt)
   on Ixtlilton. During the manual review, use a known scene to check
   molecular framing, rotation and the intended pick. Capture the scene
   and reopen it to compare the camera and selection. Record the reviewer's
   observations, installed pair, Qt, WebEngine and GPU. Repeat the applicable
   automated checks on the selected release pair.
   [Visible-window recipe](standalone_supported_environment.md#ixtlilton-visible-window-review)

The installed Linux preflight covers Movie, eight captures during playback,
30 recoveries in one kernel, Mol* 5.13.1 and all 17 documentation scene checks.
Reuse these results for their recorded inputs. Repeat affected checks when
their inputs change and apply the full candidate checklist to the selected
release pair. [Preflight details](#december-5-installed-linux-preflight)

### Coordinated 1.0 candidate

1. Confirm [the integrated API changes](#molsysmt-add-on-review-and-forgejo-checks)
   and the delivered #695 and #696 changes in the selected MolSysMT revision.
   Use [MolSysMT #49](https://git.uibcdf.org/MolI/molsysmt/issues/49) and
   [MolSysViewer #33](https://git.uibcdf.org/MolI/molsysviewer/issues/33)
   to agree the scope and producers. Prepare the #694 receiver and the
   applicable Linux checks on Ixtlilton. Continue preliminary documentation
   review.
2. After preparation is authorized, follow the
   [joint candidate route](molsysmt_pre_1_0_handoff_20261110.md#proposed-candidate-inputs-and-version-checks).
   Review dependency floors, citations and the versioned MolSysViewer
   runtime. Refresh the documented scenes against that runtime before fixing
   producer SHAs and dispatch refs.
3. After staging is authorized, run the [candidate checklist](#candidate-acceptance-checklist).
   Verify the five original Conda artifacts, use one 16-cell matrix and
   collect the installed Jupyter, browser, Windows and documentation evidence.
4. Receive the agreed human observations when the maintainer resumes the round,
   then deliver the final reading packet after the
   [handoff criteria](path_to_1_0.md#definition-of-done) are met. Record any
   resulting corrections against the exact candidate and rerun affected checks.

The [robustness dashboard](pending_proposals/pre_1_0_robustness_audit_and_action_plan_20261106.md#current-dashboard)
and its [work queue](pending_proposals/pre_1_0_robustness_audit_and_action_plan_20261106.md#current-next-actions)
own individual states and scope decisions.

## MolSysMT add-on review and Forgejo checks

**Integrated.** The owner confirmed #697, #698, #700 and temporal presence
[#716](https://git.uibcdf.org/MolI/molsysmt/pulls/716) in [600e76ad4](https://git.uibcdf.org/MolI/molsysmt/src/commit/600e76ad4f915fea9cdb9053eda03b170e16df09),
#699 in [75f033ae3](https://git.uibcdf.org/MolI/molsysmt/src/commit/75f033ae309927934595859c2697832bdc4100be)
and #701 in [17c1c6783](https://git.uibcdf.org/MolI/molsysmt/src/commit/17c1c6783eba2187cb07dd55394be082e4053e77).
The following combined tests and Forgejo diagnostics describe the earlier
review on MolSysMT base `a8bf1f17a`.

| Change | Integrated PR |
| --- | --- |
| Read a named structure column from an explicit H5MSM file | [#697](https://git.uibcdf.org/MolI/molsysmt/pulls/697) |
| Reduce an explicit triclinic box and return its basis maps | [#698](https://git.uibcdf.org/MolI/molsysmt/pulls/698) |
| Return an independent system with virtual sites for supported water models | [#699](https://git.uibcdf.org/MolI/molsysmt/pulls/699) |
| Forward `get_missing_residues(return_report=True)` | [#700](https://git.uibcdf.org/MolI/molsysmt/pulls/700) |
| Measure explicit peptide junctions through the native read-only diagnostic | [#701](https://git.uibcdf.org/MolI/molsysmt/pulls/701) |

The local combination `03bcb50c3ac18e74028ede4f1c5b53d6ddd379ed` for #697–#700
passed 472 of 474 focused checks. The two failures were the four remaining
Build routes at that revision and the `add_missing_heavy_atoms` signature
difference for `side_chain_method`, reproduced on the base. With #701,
`ca71164ebef61a3a60a74593ee1c4faa29823848` (tree
`40096516547e6da0b42c0647bfa1aa5b1fa1ef60`) passed its 133-case focused
selection and exposed 257 of 260 implemented routes. The counts were
9/9 for H5MSM, 14/14 for PBC and 34/37 for Build. Both selections used clean
MolSysViewer `4f11fb4cbc61b12e8eaf7d2eccd67dc20f2dab8b` and Python 3.14.10.
The three Build dispositions and complete candidate validation remain
pending. [Combined evidence and inputs in PR #701](https://git.uibcdf.org/MolI/molsysmt/pulls/701)

Forgejo `15.0.11` reports both PR #701 governance runs as failed with unset
start and stop times. Its smoke run is waiting. Repository and organization
runner lists were empty at the check. The two callers use an unqualified
`uibcdf/molsyssuite` job reference. With `runs-on` omitted, Forgejo expands
that owner and repository on the current instance. Both API lookups returned
404, and the available mirror `MolI/MolSysSuite` is private. This identifies
a workflow resolution mismatch consistent with the failures observed before
execution. The server diagnostic remains unavailable. [Conda run 69](https://git.uibcdf.org/MolI/molsysmt/actions/runs/69) · [Policy run 72](https://git.uibcdf.org/MolI/molsysmt/actions/runs/72) · [Smoke run 71](https://git.uibcdf.org/MolI/molsysmt/actions/runs/71) · [Forgejo workflow reference](https://forgejo.org/docs/v15.0/user/actions/reference/#jobsjob_iduses)

The Forgejo automation pilot remains paused under
[MolI-git #9](https://git.uibcdf.org/MolI/MolI-git/issues/9). Use the
[interim Linux route](https://git.uibcdf.org/MolI/MolI-Infraestructura/src/branch/main/operations/ixtlilton-local-ci.md#interim-manual-work-on-ixtlilton)
for the owner-reviewed source and preserve the GitHub callers and their
pinned references under the
[platform retention decision](https://git.uibcdf.org/MolI/MolI-git/src/branch/main/devguide/decisions/0014-preserve-github-actions.md).

## Candidate acceptance checklist

The `pre-1.0` milestone on the [Forgejo board](https://git.uibcdf.org/MolI/molsysviewer/milestones)
tracks #27, #33–#36, #38–#39, #353 and #356. The table maps each remaining
operation to the issues it can receive. Keep tested source SHAs, workflow
attempts, package URLs and SHA-256 values with each result. Retain skips,
failures and unreached checks in the evidence for their original inputs.

| Order | Check and evidence to keep | Issues served |
| --- | --- | --- |
| 1. Agree the producers | Reconcile the current source bases with MolSysMT. Verify that the selected producer contains the #693/#695 results and the merged #696 receiver, and agree dependency floors, ABI3/noarch builds, citations and the exact Mol* 5.13.1 runtime. Once the export/runtime identity is fixed, regenerate the inventoried documentation scenes before fixing the final producer SHAs and dispatch refs. Follow the [joint preparation route](molsysmt_pre_1_0_handoff_20261110.md#proposed-candidate-inputs-and-version-checks). | #27, #33, #38, #39, #353 · MolSysMT #49 |
| 2. Build and identify the staged pair | Build the four MolSysMT ABI3 archives first and then the single MolSysViewer noarch archive with its recipe test enabled. Verify all five original filenames, URLs and SHA-256 values against the [release evidence contract](release_gate_evidence.md#candidate-declaration). | #33, #39 |
| 3. Cover the candidate source and package | Receive the applicable native, scientific, Python, notebook and full core browser gates. Verify the exact MolSysMT **build and digest** in the hosted MolSysViewer core run. Run one 16-cell installed matrix and the staged Windows launcher verifier. Keep original attempt receipts and diagnostics. | #33, #38, #39 |
| 4. Receive the installed add-on | Use the [headless selectors](pending_proposals/molsysmt_tools_addon_receiving.md#headless-receiving-from-a-clean-installation), including H5MSM migration, the four `element.atom.compose_atom_maps` cases and independent prefix checks. Run the merged receiver in installed mode with both popups, scientific results and session recovery. Check the [missing-Beartype notebook notice](archive/notebook_missing_beartype_notice.md) with the applicable released providers. Keep the installed matrix receipt and the kernel startup and recovery provenance together. | #27, #356 · MolSysMT #694 |
| 5. Receive installed Movie and Jupyter lifetimes | Run the complete [Jupyter Movie story](pending_proposals/pre_1_0_movie_authoring_export_and_agent_timeline.md#complete-scientific-story-in-jupyterlab), [eight moving captures](pending_bugs/jupyter_moving_popup_capture_deadline.md#passive-chrome-158-on-the-post-374-source) and [30 cycles on one kernel](pending_bugs/recovered_canvas_initial_structure_observation.md#thirty-cycles-on-one-kernel). Retain the native draws, decoded media, offline playback, encoder identity and recovery/resource evidence. Use the same prolonged run as the add-on's host lifetime evidence. Record the applicability of the agreed bounded scale and lifetime checks under #33. | #27, #33–#36, #39 |
| 6. Receive the candidate documentation and handoff | Qualify the regenerated scenes in the built site under a nested path using the [published-scene check](../docs/content/developer/documentation/web/build_and_layout.md#qualifying-the-published-scenes). Match the course and API examples to the candidate, receive the agreed human observations or dispositions and assemble the [final review packet](path_to_1_0.md#definition-of-done). | #33, #34, #353 |

[Forgejo #41](https://git.uibcdf.org/MolI/molsysviewer/issues/41) retains the
administrative verification of the MolSysSuite policy on the publicly
synchronized revision. The accepted candidate, staging and publication
decisions follow the [joint release plan](molsysmt_pre_1_0_handoff_20261110.md).

## December 5 installed Linux preflight

The Ixtlilton development pair uses MolSysViewer `925b4d96`, MolSysMT
`600e76ad4`, Python 3.14.10, JupyterLab 4.6.6, Chromium 158.0.8127.88 and
the pinned Mol* 5.13.1 runtime. Browser receiving used ANGLE/EGL on a
GeForce RTX 2080 Ti. The [shared receipt](development_data.md#december-5-installed-linux-preflight)
records the wheel and runtime hashes, exact tests and observed outcomes.

| Check | Local result |
| --- | --- |
| [#34 · Movie](https://git.uibcdf.org/MolI/molsysviewer/issues/34) | The Movie scene guard had mistaken the displayed measurement sample for an edit to the measurement series. The fix keeps changes to the series and the measurement definition detectable. The installed story passes authored preview, decoded ZIP/MP4/WebM comparison, independent recovery and offline HTML. Studio passes eight authoring, preview, export and lifecycle checks and ten repeated seeks in one kernel. |
| [#35 · Capture](https://git.uibcdf.org/MolI/molsysviewer/issues/35) | Capture version 2 validates the measurement series across playback and writes the sample for the acknowledged frame. The installed guard passes six full save/reopen cases, four Studio cases and eight captures during playback. The eight include both public five-second controls and all six deliberately delayed controls with their own unchanged deadlines. |
| [#36 · Recovery](https://git.uibcdf.org/MolI/molsysviewer/issues/36) | The Jupyter lifecycle guard passes native disposal and restores the correct active selection. MolSysMT's installed guard passes 30/30 cycles in the same kernel in 18 minutes. It verifies the original molecular witness and retires both the original and recovered controllers in each cycle. It verifies host and provider import bytes at startup and after every recovery. |
| [#38/#39 · Mol*](pending_proposals/qualify_molstar_5_13_1_pre_1_0.md) | TypeScript, 498 JS unit tests, 98 focused Python checks and 138 Python capture, Movie, measurement and Qt transport checks pass. Four real Chromium entries cover native selection, periodic cells, glyph uploads and export replay. |
| [#353 · Documentation](https://git.uibcdf.org/MolI/molsysviewer/issues/353) | Twelve generators produce all 13 scenes. Strict Sphinx and 17 direct/embedded Chromium checks pass with exporter `0.25.0+16.g925b4d96` and the shared runtime served under the preview deployment path. |
| [Visible Qt/GPU](standalone_supported_environment.md) | Ixtlilton offers GPU rendering in headless Chromium. Its graphics seat has no active visible session, so the human Qt review remains open. |

These are development wheel results. The coordinated release producer,
covering CI and the release documentation handoff still follow the
[candidate acceptance checklist](#candidate-acceptance-checklist).

## Current source-pair preflight

On 29 November, the verified Forgejo main commits were MolSysViewer
`825f125b05dcfb58dcd3a5bde4f2c6abd3025cdc` and
MolSysMT `a8bf1f17a94032216e7dcd9b924b2fdba6892375`.
The tests used `MolI_dev@3.14` with Python 3.14.10 and the committed
Mol* 5.13.1 runtime. The MolSysViewer bundle has SHA-256
`a198488357143693e66266b6a1517df7130269a10cc78bcf2741dc19c5195494`.
The local MolSysMT ABI3 binary matches the owner's
[29 November source receipt](https://git.uibcdf.org/MolI/molsysmt/src/commit/a8bf1f17a94032216e7dcd9b924b2fdba6892375/devtools/data/loop_provider_comparison_20261129.json).
The Rust tree, toolchain and build metadata are unchanged between the receipt's
source and the tested commit.

The focused Python selection passes 298 cases with six recorded skips.
It covers factory and load behavior, composition, popup state, add-on
registration and plots, H5MSM session recovery and Interactions, and the
headless Movie contracts. Another 48 cases verify the Python reference,
public signatures, add-on discovery and color layers. Four MolSysMT add-on
cases pass for the canonical `element.atom.compose_atom_maps` route.
The two reference edits document Enter in the Studio source field and
`background=` for both Python entry points. A strict Sphinx build of an
isolated copy and 446 reporting checks pass.

Chromium 158 passes the native composite-load entry, including batch and
progressive loading, failed-load recovery, session reopening and independent
region visibility. The full native popup mirror entry passes in 390 seconds
with the CI suite budget. It covers the two-way camera, native picks, local
Dock, shared playback and exact frame-specific interaction geometry.
The separate Studio live-capture entry also passes. It saves and restores
state and sessions on the primary canvas, in the canvas popup and from
detached Studio, including correlated camera/frame capture and cancellation.
Initial outer watchdogs cut short the combined Studio and popup launches.
The split CI-style Studio layout entry later reached the PNG
encoding phase at 181.2 seconds, after its unchanged 180-second render
deadline, with all input events present and WebGL context intact. This
resembles the rendering phase in [Forgejo #176](https://git.uibcdf.org/MolI/molsysviewer/issues/176).
The solo layout run on four logical CPUs passes with the same render deadline,
preserving the native PNG dimensions and alpha checks along with HTML,
floating and docked layout, and add-on navigation.

The base environment lacks the optional `imageio-ffmpeg` extra. The Movie
check uses the already verified ImageIO-FFmpeg 0.6.0 overlay and FFmpeg 7.0.2
bytes from the [previous receiving record](molstar_movie_receiving_20261126.json).
In the first codec-enabled run, all three media exports and the session were
written. The 360-second global guard stopped the browser during recovery.
With one browser run active at a time, the unchanged Movie guard passes in
253.88 seconds on six logical CPUs. It verifies nine native snapshots,
decoded PNG/MP4/WebM exports, independent session recovery and offline HTML.
The original and recovered kernel observations match the expected module
origins and hashes, including the ABI3 binary and encoder module. Both views
close, and cleanup retires all 25 tracked processes. Logs are retained under
`.pytest_cache/pre-1.0-current-pair.ZgrXoy4N/`.

## MolSysSuite policy receiving

The separate [Recorda review](recorda_provenance.md) for
[MolSysSuite #139](https://git.uibcdf.org/MolI/MolSysSuite/issues/139)
verified explicit MolSysMT queries. Capture of MolSysViewer's own
persistence and measurement decisions remains pending.

[Forgejo #41](https://git.uibcdf.org/MolI/molsysviewer/issues/41) originally
targeted `policy-v1.5.12`. The current [central rollout](https://git.uibcdf.org/MolI/MolSysSuite/issues/17)
uses `policy-v1.6.0`. Forgejo and GitHub resolve the tag to `4d20cfc2e6d2aff783561410f23f69d660bca92e`
and source `698fbdfd4b0a53b6b7cc49815e1102cd9c117749`. The registered guide
already matches central `main` at `115f9a8f9c75cf54bd4bf56744616607fec21b3d`.
The caller changes to that frozen policy; the scientific workflow pins retain
their qualified inputs. The exact checker, dependency metadata audit, and
repository Ruff 0.16.5 lint/format checks pass locally after seven formatting
corrections. The formatted files retain their Python syntax trees.

The public GitHub `main` was observed at `16864388` with the previous caller.
Verify the hosted administrative gate on the matching public source when the
agreed synchronization resumes, then close the issue with both scopes recorded.

## Receiving the remaining pre-1.0 milestone issues

[MolSysViewer #349](archive/notebook_missing_beartype_notice.md) closes with
development-branch evidence on ArgDigest `780a740d` and SMonitor `39b93d4d`.
The test sees one installation notice in the first cell and both dialanine
canvases render in JupyterLab. Carry the archived notebook guard into 1.0
qualification with the published packages that include both provider changes.

On 2026-11-29, [MolSysViewer #27](https://git.uibcdf.org/MolI/molsysviewer/issues/27)
and [#356](https://git.uibcdf.org/MolI/molsysviewer/issues/356) received a
[scoped source check](pending_proposals/molsysmt_tools_addon_receiving.md#managed-edits-and-atom-maps-on-forgejo-main--2026-11-29)
on MolSysViewer `0bcf315d` and MolSysMT `33a454e00`. The MolSysMT revision
contains the canonical `element.atom` path and matching add-on facade from
[`8d580c078`](https://git.uibcdf.org/MolI/molsysmt/commit/8d580c07830da9488f7a741435711695064f8553).
The [follow-up on MolSysMT #691](pending_proposals/molsysmt_tools_addon_receiving.md#empty-workspace-and-popups-after-the-h5msm-import-fix)
passes the previously blocked empty-workspace/popup regression and repeats all
four atom-map cases on the corrected provider. Repeat the applicable checks from
a neutral working directory with the installed candidate interpreter. Use the
owner test file at the exact MolSysMT producer revision and record the
verified package hashes and site-packages
origins for `molsysmt`, `molsysviewer` and `molsysviewer_molsysmt`.

```bash
python -I -m pytest --receptor=llm --import-mode=importlib \
  -c "$MSV_SOURCE/pyproject.toml" \
  --confcutdir="$MSM_SOURCE/tests/molsysviewer_molsysmt" \
  "$MSM_SOURCE/tests/molsysviewer_molsysmt/test_map_and_file_tools.py" \
  -k 'compose_atom_maps or test_compose'
```

## Independent add-on result plots

[Forgejo #362](https://git.uibcdf.org/MolI/molsysviewer/issues/362) now has a
source candidate at `view.addons.manager.result_plots`. The add-on supplies
an ordered finite series, unique opaque keys and a selection callback.
MolSysViewer owns the card, keyboard/pointer activation, live endpoint
routing and optional presentation of a prepared result. Replacing the card
retires its old ID. Card retirement releases pending unpresented results
and preserves already presented Views. The trajectory plot retains its
separate frame axis.

On JupyterLab 4.6.6 and Chrome 158.0.8127.36, the five scoped tests pass,
including the actual notebook with MolSysMT `853e9760`. Pointer and keyboard
open the correct 22- and 62-atom Views from equal scores. The canvas popup
inspects the zero score with unavailable coordinates and receives the
feedback locally. The original frame, coordinates and unrelated sphere
remain intact after replacement and closure. The receipt records three
activations and zero page errors; charged memory peaks at 2.03 GiB and swap
is zero. Browser observation SHA-256 is
`e35b5b4a389b9713ab78977f9d7aab4a86b1235750d0806bf211a71c6c56baa8`.
Use `MOLSYSVIEWER_JUPYTER_TEST=1` and
`tests/test_result_plots.py::test_live_independent_result_plot` to repeat.
The covering local selection passes 640 Python cases with five recorded
skips. TypeScript and all 497 JavaScript tests pass. The hosted core
workflow registers the actual-Jupyter profile for its next checkpoint.
The [independent receiving](#pharmacophoremt-exact-source-receiving) below
verifies the saved-case integration in Chromium. [Author contract](../docs/content/developer/addons.md#floating-plots-for-independent-results).

## Shape identity across Undo and Redo

The 27 November [#375](https://git.uibcdf.org/MolI/molsysviewer/issues/375)
source candidate exposes `Shape.reference` and `view.shapes.resolve(...)`.
Undo and Redo retain references in private history checkpoints. Public state
and session restores construct new shapes. The resolver returns `None` for references
from another view, from a deleted shape and from the source retired by Replace.
The reference survives rename and regroup. Retired handles keep their existing
restrictions. [Author contract](../docs/content/developer/addons.md#tracking-shapes-through-scene-history).

Python covers separate layers, Studio action dispatch, same-tag replacements
with identical geometry, an untouched witness, batch creation and the state and
session boundaries. The `shapes-subpanel` Chromium control clicks the real
Whole Undo button, applies the resulting Python messages and checks the Mol*
node and both logical references. The initial browser attempt timed out before
dispatch because its fixture did not project the Whole summary. The corrected
fixture passes on Chrome 158.0.8127.36 with MolSysMT `853e9760` and peaks at
0.71 GiB charged memory without swap. Browser log SHA-256 is
`d26981e0929abc3f112280d3fc81a13c7622a189e1b8d57f3be3631c3ac65988`.

The broad Python run first exposed a measurement fixture that discarded the
MolSysMT `append_structures` return value. Explicit `in_place=True` and an
actual two-structure precondition restore the intended frame-value assertion.
The final selection passes 897 tests with 25 warnings and no failures or
skips. JUnit SHA-256 is
`50b6aba316704bf6d822b63a89b5a3249cdd8ad6346044273eb8565c6f62d31c`.

The [independent receiving](#pharmacophoremt-exact-source-receiving) below
verifies the revised integration with two registered overlays and Studio
history. Installed acceptance remains pending. Individual glyph identities
and placement gestures are tracked in [Forgejo #366](https://git.uibcdf.org/MolI/molsysviewer/issues/366).

## Individual interaction site picking

Pass the add-on's own `site_keys` alongside the glyphs in one batch. Native
pick groups supply the original index and Python checks it against the
current shape handle and key. A retired renderer produces a bounded
`stale_shape` diagnostic. A mismatched key or glyph index produces
`invalid_site`. Both omit the key. Scene state and sessions retain the keys
as part of the geometry. The [author guide](../docs/content/developer/addons.md#picking-individual-interaction-sites)
shows how to use `view.on_click` and the logical shape reference.

The 27 November receiving ran in `MolI_dev@3.14` with Mol* 5.13.1,
MolSysMT `853e9760`, Node 24.22.3 and Chrome 158.0.8127.36. Four real
clicks on two donor glyphs reached the same notebook kernel, in order
`a, b, b, a`, from the notebook and its canvas popup. Shift selected
both notebook glyphs. Earlier popup attempts hit a moving projection
during camera settling. The final guard waits for stable screen coordinates
and a native GPU hit before each click. The isolated command receipt SHA-256
is `8fba648bdfd97451de035df4507a6643149b501792aa66e31193142fae2a84df`.
The run peaks at 1.39 GiB charged memory with four logical CPUs and zero
swap. Repeat with `MOLSYSVIEWER_JUPYTER_TEST=1` and
`tests/test_site_picks.py::test_live_glyph_picks`. The core CI workflow
includes the same profile for its next run.

Python passes 811 scoped tests with four opt-in Jupyter skips. The site
pick guard is exercised separately above. The session test preserves site
keys with a fresh shape reference, and the history test rejects hits from
retired handles even after tag reuse. The Python JUnit SHA-256 is
`8feeab5bc51d17c95239cd7f1fd0f347d747ae07054c267c97330ef40b43e4ba`.
TypeScript, the rebuilt runtime, all 497 JavaScript tests and the reporting
indexes pass.

The [visible Qt control](#pharmacophoremt-exact-source-receiving) below
verifies the keys against distinct native PharmacophoreMT sites.

## Work-plane point placement

The second [#366](https://git.uibcdf.org/MolI/molsysviewer/issues/366)
source delivery adds `view.addons.manager.point_placement`. The add-on
chooses a plane in the molecular coordinate system and one live canvas.
Pointer movement and drag update a transient marker and coordinate readout.
Python checks the canvas, placement ID, system revision, structure index and
plane before delivering one explicit confirmation. The add-on applies its
own scientific validation and decides whether to commit to its model.
[Author contract](../docs/content/developer/addons.md#placing-a-point-on-a-work-plane).

The 27 November JupyterLab run on Chrome 158.0.8127.36 uses Mol* 5.13.1
and MolSysMT `853e9760`. Two live drags on a fixed plane reach Python
after confirmation, one in an empty notebook canvas and one in a popup
showing structure 2. Escape, popup closure and removal of the notebook
output retire the other drafts without invoking their callback. The
kernel confirms the units, endpoint and exact frame and verifies that
source coordinates are unchanged. The first live attempt exposed the
welcome card intercepting the empty-canvas pointer. The controller now
hides that card while the gesture is armed.

The final isolated command receipt SHA-256 is
`dd0d7e876c54e3110d82cee2c1bcf1712a73e9f3e370652c125d9262371611c2`.
Repeat with `MOLSYSVIEWER_JUPYTER_TEST=1` and
`tests/test_point_placement.py::test_live_point_placement`. The next
hosted core workflow runs the same profile. The
[visible Qt control](#pharmacophoremt-exact-source-receiving) below verifies
the model authoring callback against PharmacophoreMT.

The covering local run passes 892 Python cases with six opt-in checks
skipped, 498 JavaScript cases, TypeScript, the runtime build and the
reporting index. Its JUnit SHA-256 is
`2d9f439464d0c800f6098971fbbbae3532142648148361444e52b7018b6a2dbf`.
The monitored run uses four logical CPUs and peaks at 1.68 GiB with zero
swap. The same rebuilt runtime also passes the four live glyph picks from
the notebook and popup. That command receipt SHA-256 is
`5324c7f4272035d4ae652dfcf27033f36e078f78d2f77712bb6f4e4944b0f89e`.

## PharmacophoreMT exact-source receiving

The 27 November check fixes MolSysViewer to
`8fbb17ebf67e2bb714e8d75b2f965af0cd999f15` and PharmacophoreMT to
`8d97611879c6579b8b3c20954b23a193cadc4787`, with the MolSysMT
`853e9760` source and matching compiled extension in `MolI_dev@3.14`.
Both Jupyter kernels verify their actual import paths and file hashes.
The runtime SHA-256 is
`fbcbe37b1741f2c70223bc42a8b084cd843d968f03b44cd004dba98b6b375d16`.

The two selected PharmacophoreMT Python controls pass. The first attempt
failed during collection when the viewer's `tests` package masked the
add-on's fixture namespace. The corrected path exposes only the selected
dependency packages alongside the PharmacophoreMT checkout. The passing JUnit
SHA-256 is `55738431d5b068cbc5a80825f37d45223e9de9aeca3afb1d053de2aa335ab9ca`.

The unchanged [PharmacophoreMT browser probe](https://git.uibcdf.org/MolI/pharmacophoremt/src/commit/8d97611879c6579b8b3c20954b23a193cadc4787/devtools/viewer_addon_browser_probe.mjs)
passes both scenarios on Chrome 158.0.8127.36, with zero page errors.

| Scenario | Verified result | Original browser receipt SHA-256 |
| --- | --- | --- |
| `floating_saved_ranking` (#362) | Pointer and keyboard open the two distinct saved poses with equal scores. The unavailable result preserves its score and explains why geometry is absent. Closing or replacing the chart preserves the source scene and the presented pose. | `23225b5a750fc1da78db0aac25bca710db894f8072a6812c8b23a82f4c193dc2` |
| `studio_shape_history` (#375) | Studio rename, deletion, Undo and Redo preserve the intended logical references. Focus and visibility work after restore. The add-on leaves a same-tag replacement with the same owner and layer intact. | `b742fbdd01cfef2974e7caa7885e6675c4df929439a5bd958b97b7d002e4cd4a` |

The browser scenarios run serially on one logical CPU, peak at 1.34 GiB
with zero swap, and release their browser and kernel processes. These
checks use the paired sources.

For #366, Qt 6.11.2 on the visible desktop (xcb through XWayland) receives
real Qt pointer and keyboard input. The test arms a plane in an empty View,
drags and cancels with Escape, and verifies that the original
PharmacophoreMT model serializes identically. A second drag and explicit
confirmation use `ph.models.add_site` to create one native revision.
Native JSON preserves both donor coordinates on reopening. A single
batch drawn from that native model then returns the exact key for each
of the two independently clicked donor glyphs. This Qt check drives the
bound placement API.

Initial Qt attempts could not read a complex JavaScript observation
through the raw return value and then failed to observe a preview on
hover. The passing control uses the Qt JSON observation route, focuses the
exposed window and checks the preview during a press-and-drag. The process
reported a GBM fallback notice and two frontend fetch warnings. The
callback and pick assertions completed and the test
exited successfully. The monitored run peaks at 0.67 GiB on one logical
CPU with zero swap.

| Visible Qt evidence | SHA-256 |
| --- | --- |
| Native workflow receipt | `9b4e4f2fc1725656a56c774427c5e6a14859e6b458bde01b930b00bd5d1ce33d` |
| Placement preview capture | `88440fe6be0397c1c5d5c00c25302f798828f0415d96a3f4d0b533978bc43d65` |
| Confirmed batch and selected glyph capture | `bb365acd2416ca7e526c275cbe50d9ef4dc1b7c7862bb84dfedb7be85245cb50` |

On 28 November the PharmacophoreMT provider advances to
`60d1e01f0543917ecfc677f53112341245a70330`, including its panel action
from `61a08ad80c9d6817c8bb01335a066b11e434071e`. The MolSysViewer runtime
source, runtime bytes, MolSysMT source and compiled extension match the
27 November pair. Both new notebook kernels verify actual package origins
and hashes. The unchanged provider probe passes both scenarios in actual
JupyterLab with Chrome 158.0.8127.36 and zero page errors.

| Scenario | Verified result | Original browser receipt SHA-256 |
| --- | --- | --- |
| `site_placement` | **Place on canvas** in the actual panel confirms a sphere on the declared plane in the empty notebook canvas. The bound Python API places a cylinder in the loaded popup on structure 2 and extends the selected native revision. Cancel, popup closure and structure changes leave the scientific revisions and source coordinates intact. | `636226c7d14b819a563d4aa5b18871fa7ec370bceb0b4c420f002c56b10f0e17` |
| `site_center_picking` | Both distinct site keys are picked from one same-feature batch. Picking the first glyph in the popup updates the notebook panel. The retired renderer cannot select a site, and clearing the batch preserves the unrelated caller shape. | `21c10fb128c593a71dc7c35fdcaceeec0310f70f5e7cac10131d4052746c2530` |

Both browser scenarios run serially on one logical CPU, peak at 1.6 GiB
charged memory and use zero swap. The owned browser and kernel processes
retire in both cases. Three scoped provider pytest cases pass, with JUnit
SHA-256 `db96300f3cf727070df0a54086734bfc6300c5178f14e711c67cd9c509b8f2c8`.
The panel result is from JupyterLab. The earlier visible Qt result covers
the bound API. Installed package qualification remains separate.

## First-contact documentation

The [December 21 development rehearsal](development_data.md#december-21-development-documentation-preflight)
adds the prepared Cycles still and Movie workflows to the user guide and
verifies their API names in the installed development wheel. It retains
the strict Sphinx site, all scene and placement checks, and three executed
first-contact notebooks for review. Repeat the scene qualification on
the agreed 1.0 producer pair.

The 25 November F2 pass reconciles the admitted Python range, the JupyterLab
installation recipe and the source availability of the MolSysMT tools add-on.
Conda metadata identifies 0.24.0 build 1 in the public channel and 0.24.1 in
staging. The landing page links to published releases and retains the
prepared citation version. [Published release](https://github.com/uibcdf/molsysviewer/releases/tag/0.24.0)

The hosted MolSysMT tools page returned HTTP 404. The catalogue and
introduction link to the publicly accessible provider source snapshot
until the hosted page is available.

The installation and trajectory notebooks ran on `MolI_dev@3.14`. The final
notebook outputs used an isolated optional Beartype 0.22.9 copy. The trajectory
tutorial loads 20 samples from 5,000 stored structures and writes a verified
20-key Movie recipe spanning 4,000 ms. The optional live camera orbit remains
outside this headless execution. Sphinx compiled the documentation without
warnings. This pass used the development checkout.

[Forgejo #353](https://git.uibcdf.org/MolI/molsysviewer/issues/353) tracks the
release asset refresh. All 13 tracked HTML scenes have generator targets in
`docs/generate_static_views/`, including both outputs from `molecular_workbench.py`.
The [expanded check](development_data.md#december-14-documentation-scene-inventory)
uses the full list of embedded examples. In the original investigation,
Chromium drew and rotated the 181L landing scene, the 1TCD installation scene
and both workbench scenes with the shared runtime served under a nested site
path. Each showed the version-mismatch notice. Regenerate the full asset set
and repeat the deployed-site checks with the frozen release runtime, in
coordination with [MolSysMT #631](https://git.uibcdf.org/MolI/molsysmt/issues/631).

The [documented regeneration and browser check](../docs/content/developer/documentation/web/build_and_layout.md#qualifying-the-published-scenes)
are ready for that run. The check compares the built inventory to the tracked
exports, requires the expected runtime SHA-256 and exact exporter version, and
observes native molecular geometry and a new camera draw after a mouse drag.
It serves the site under `/release-preview/molsysviewer/` and exercises the
landing, installation and two workbench iframes. The historical
`docs/content/user/cookbook/1l2y_trajectory.html` has no authored reference and
was absent from the built site.

In the isolated source rehearsal, all 12 generators produced 13 scenes and
Sphinx finished with warnings treated as errors. The preview used MolSysViewer
`caf46f76` and MolSysMT `853e9760`, with local exporter and runtime label
`0.24.0+docs353.caf46f76` and shared runtime SHA-256
`0c8d7f734cce601ba92dd6148a1c177f1f16d9cea1af9ed8ec6357a4dbde5337`.
The static Python suite passed 30 cases within 485 passing documentation,
export, runtime and reporting checks. The browser-suite inventory passed its
10 checks and the probe passes strict TypeScript. Chromium 158.0.8127.36 passed all
17 direct and embedded checks in 167.35 seconds at 2 CPU and a 3 GiB cap.
The first run's external 170-second watchdog interrupted the final embed
after 16 passes. The historical site uses its expected `0.24.0+501.g2a58c31d`
runtime bytes and fails all 17 cases on the exporter version. The inventory
and runtime-hash controls reject a missing scene and an incorrect hash before
browser launch. The issue remains open for the regeneration and browser check
using the approved 1.0 runtime.

### Studio, sessions, Movie and add-ons

The 26 November review uses MolSysViewer application source `52745bc0` with
frozen MolSysMT source `853e9760`. Studio explains Load choices, frame selection,
Python-host files and the Movie section. State and session pages identify their
recorded environment, scientific analyses, Movie recipe and chemical state.
The Movie cookbook uses version-2 tracks for an orbit, structure sweep and
storyboard. The version-1 export guidance states its blocking host requirement.
The add-on guides use the bundled Dummy workspace and a runnable minimal panel.
The public provider-guide snapshot remains the catalogue link.

The executable Markdown guard now covers the session guide and both
cookbook workflows. The scoped source selection passes 167 cases. One
optional legacy entry-point case and two native Movie selections retain
their respective skips in that invocation. The exact cookbook storyboard
opens without network in Chromium and its native region visibility agrees
at the initial, intermediate, later and reverse seeks. The minimal add-on
widget instantiates through the host registry and its example renderer
displays the documented text in Chromium.

The nine version-1 builder, inspection and recipe examples also run
headlessly. Actual JupyterLab passes eight Movie authoring cases and ten
repeated seeks, with the expected provider and native extension inside
the kernel and no surviving processes. The final documentation and
reporting selection passes 451 cases. Sphinx builds the source site with
warnings treated as errors. The candidate site and its regenerated static
scenes remain a separate release check.

### Public reference and course examples

The November 26 F2 pass updates the [public Python reference](../docs/content/developer/public_api.md)
for the current imports, camera cache, scene-state fields, experimental session
manifest versions, Movie signatures and figure controls in Studio. It updates
the camera entry through the capability inventory generator.

The [course draft](../sandbox/Curso/README.md) follows the current controls and
Studio layout in Unit 01, scene managers in Units 07–09, 14 and 17, and the
MolSysMT integration in Units 22 and 24. The remapping example checks that a
surviving annotation follows its atom after deletion. The updated molecular
examples use bundled TcTIM and dialanine. All eight notebooks pass strict
schema validation and run their 30 Python cells in local kernels on
`MolI_dev@3.14` with frozen MolSysMT `853e9760`. The first 2 GiB batch
completes seven notebooks before reaching the scope cap. Unit 24 passes
in isolation after the correction to Whole's selection API. The scoped
reference, contract, examples, capability, reporting and Jupyter helper tests
pass 734 cases. Three opt-in live cases are unselected in that invocation.
Sphinx builds the development site with warnings treated as errors.
The second course pass repairs the remaining 19 notebooks, including 18
with schema defects. It replaces obsolete calls, makes the demonstration
data available offline and checks the alignment, coordinate edit and
copy/export examples against the current API. Every changed notebook runs
in a fresh kernel on application source `9d540078` with the same frozen
MolSysMT `853e9760`. Across both passes, the exact current source bytes
match successful receipts for all 27 notebooks and all 98 code cells.

Unit 19 now places a section through a tagged region using the corrected
`centroid:<tag>` path. Its four cells pass again with the fix.
[Forgejo #374](archive/section_region_centroid_anchor.md) records the original
failure, the fixed plane semantics and the independent geometric regression.

Unit 27 also passes in JupyterLab and Chromium 143 with software WebGL2.
The recipe in the notebook produces a 1696 × 960 PNG through Studio,
and the exported file reaches a rendered canvas in an offline browser
context. The first receiving attempt expired while waiting for the download.
The final attempt waits for the render verdict before timing file delivery,
as the existing Studio guard does. The receiving helper retires all
16 owned processes. This case provides browser evidence for figure export
and standalone HTML. The other interactive exercises and the final
candidate site have separate acceptance.

The generated issue index and report validator accept current Forgejo
records and preserve historical GitHub links. The focused reporting,
public API and executable documentation selection passes 456 checks.

The 28 November F2 follow-up checks the public registry and release again.
Conda's `main` label contains 0.24.0 build `py_1` and the published site
documents 0.24.0. Both 0.24.1 builds remain in staging. Installation now
shows how to identify the version in the running kernel and find published
documentation. Studio and Sessions identify the controls and APIs added
after 0.24.0. The current installation guide explicitly retains separate
native Qt qualification and the unsupported remote preview status.
The installation, executable examples, API reference and reporting selection
passes 461 checks. Sphinx builds an isolated copy of the source site with
warnings treated as errors.
[Conda registry](https://anaconda.org/uibcdf/molsysviewer/files) ·
[Published release](https://github.com/uibcdf/molsysviewer/releases/tag/0.24.0).

## Qt add-on panel lifetime and software rendering

On 25 November, the Echo control from
[Forgejo #369](https://git.uibcdf.org/MolI/molsysviewer/issues/369) reproduced
the visible button with a retired Python panel on the previous MolSysViewer
runtime. With two requests queued, opening an already open Add-ons panel
returned to the catalogue and retired the add-on. The pending mount response
could still install its controls afterward. The correction makes programmatic
opening idempotent and accepts mount responses only for the selected add-on
panel. Explicit navigation still tears down that panel.

`tests/test_qt_live_workbench.py::test_qt_addon_panel_lifecycle_full_render_gpu`
passed on Linux x86_64 in `MolI_dev@3.14` with canonical Qt/PySide6 6.11.2
and an Xvfb display. The test received visible Echo responses during initial
scene delivery and after settling, retired the backend and controls on
navigation, then received a response from a new panel on return. The preflight
read RGBA `[64, 128, 191, 255]` with both ANGLE/Mesa llvmpipe and the explicit
Vulkan SwiftShader ICD.

PharmacophoreMT's own Qt probe at
`3da4e33218f73e36a483ba99708ce1b621621b42` passed with the SwiftShader profile.
Its three-structure recipe produced coverage scores `[1, 0, 1]`. The result
chart sought structure index 1 while the source stayed at index 2 and
retained its unrelated shape. The result window closed and disposed the
presentation. The chart seek took 69.7 s from window setup, with 1.79 GiB
peak process-tree RSS within the 3 CPU/3 GiB test scope.

The [add-on validation guide](../docs/content/developer/addon_validation.md)
publishes the optional software setup and the pixel probe for add-on authors.
MolSysViewer maintains the source. [MolSysSuite #133](https://git.uibcdf.org/MolI/MolSysSuite/issues/133)
tracks delivery to member add-ons. [MolI #72](https://git.uibcdf.org/MolI/MolI/issues/72)
tracks discovery by platform-level teams.
Standalone remains experimental. Installed artifacts and native platform
qualification retain their own acceptance under
[Forgejo #23](https://git.uibcdf.org/MolI/molsysviewer/issues/23).

## Historical receiving notes

**Actual Jupyter and mechanics repair receiving — 2026-11-05:**
[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) is reconciled at
`1c88e785b` with native `e614ba367` and received Viewer `36ab93b7`.
Viewer #300 is closed in source; MolSysMT #590/#591 corrections and their guards
remain in the owner PR. Real Jupyter/anywidget comms, Mol* and both popup
lifecycles pass. Human Jupyter/visible Qt review is explicitly postponed.

The [current receipt](molsysmt_jupyter_final_receiving_20261105.json) keeps the
complete 4,485-case run on its earlier native basis. The newer basis separately
passes 85 native controls, 118 bound mechanics/System cases, 79 nonbonded/
minimization cases and the actual-Jupyter pytest guard. Mixed axes retain their
native shapes and independent CPU/Reference pair-energy checks. No native
algorithm is authored here; all 157 incoming owner course notebooks retain
executable content. Only System / Remove atoms is graphical. Exact-head CI,
owner integration, remaining tasks and installed qualification stay pending;
both 1.0 publications remain paused. Earlier checkpoints retain their inputs.

**Molecular tools and execution platforms received — 2026-11-05:**
[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543), `e3d5d21a5`,
receives native `50854766d` with document conflicts resolved. Expert exposure
remains 242/245 dated functional paths (build 31/31); scientific algorithms and
backend bytes remain native. Independent ions/solvation, distinct OBC models
and native #559 engine-owned platform admission are received. Only System /
Remove atoms is graphical; other tasks remain planned. Viewer runtime ecf4635e
and its generic panel corrections are unchanged.

The [current receipt](molsysmt_platform_receiving_20261105.json) records 4,512
complete addon/integration passes, 481 native/tool controls, 85 owner docs
controls and 17 Viewer boundary cases in separate overlapping scopes. CPU and
Reference use independent energy, pair and minimization checks; GPU/device
execution is not qualified. Real Mol*/ESM/Python receiving again checks 1TCD
removal, rendering, CSS, remount and synchronization-only recovery. All 4,270
final source/test inputs and recorded providers remain unchanged through the
gate; owner course code/outputs/IDs/metadata remain preserved.

Native #583 attribution and #584 constraints-query defects remain reported;
#582 recipes and #572/#576 remain separate. The proposed #587 tool fix now
acquires all issue pages: 519 live issues include old #22/#25. Its
[receipt](molsysmt_board_pagination_receiving_20261105.json) preserves three
genuine label discrepancies and the notices in
[MolSysSuite#171](https://github.com/uibcdf/molsyssuite/issues/171) and
[MolI#85](https://github.com/uibcdf/moli/issues/85). Notice is not canonical adoption.
Owner review, queued exact-head CI, remaining tasks, live Jupyter/Qt/popups and
installed qualification remain pending. Both 1.0 publications stay paused.

Earlier native model/ion, board-tool and initial System-panel evidence keep
[their original source scopes](molsysmt_native_model_ion_receiving_20261105.json).




Earlier explicit water construction retains its
[original receipt](molsysmt_water_factory_receiving_20261105.json).

Earlier navigation and native repair receiving retains its
[original receipt](molsysmt_navigation_receiving_20261105.json).

Earlier independent protonation retains its
[original receipt](molsysmt_protonation_receiving_20261105.json).

Earlier solvation/#504 receiving and #574/#575 reporting retain their
[original receipt](molsysmt_solvation_receiving_20261105.json) and
[issue handoff](molsysmt_solvation_issue_handoff_20261105.json).

Earlier nonbonded-energy receiving retains its
[original receipt](molsysmt_nonbonded_receiving_20261105.json).

**Naming cutover and alternate-site repairs received — 2026-11-05:**
[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543), source
`04b9fbbda4654516c01d6c34e9c19ad17c1be0fb`, receives published native
`532d03622`. Explicit naming contexts and native digestion flags are mirrored;
the canonical group-level code query replaces its retired amino-acid path.
Native #569/#570/#571 are closed and their repairs are received: the chosen
primary observations stay coherent, cross-structure labels must agree and
invalid selected requests are checked before publication. Location vectors
follow native selection order. Projection retry remains separate from science;
unexpected mutable-adapter failures retain their explicit partial-write limit.

The final complete addon/integration run passes **4,273 cases**, without
failures/errors/skips; forty facade, 348 directed native and 88 documentation
cases pass separately. All 4,229 primary source files, the 91-file immutable
published PyUnitWizard snapshot and checked support sources remain unchanged.
Backend/Rust is retained. Three guide blocks, 246 docstrings, 156 course
notebooks, dependency scan/audit and Ruff pass. All owner status/proposal sections,
the complete manifest and every owner executable course cell/output/ID/metadata
entry are preserved; only three Module 12 Markdown cells gain addon prose.
The [receipt](molsysmt_naming_alternate_repair_receiving_20261105.json) retains
original failures, intermediate merge correction and separate input scopes.
Earlier alternate-site evidence retains its old native source in the
[original receipt](molsysmt_alternate_site_receiving_20261105.json).

Exposure stays 232/244, build 27/30 and mechanics 4/6. The contribution is
pushed only to the existing owner PR; owner review and exact-head CI remain
pending. Prior Viewer general CI now has five test cells success/three macOS
queued; prior addon full CI has four success/one running/three queued. These
old runs do not certify this new source; no rerun is dispatched. Continue the
remaining expert paths and explicit compatibility/stub decisions before GUI
and installed qualification. Human sandbox and owner working changes remain
preserved; both 1.0 publications remain paused. No candidate or publication.

**Native reference-map repair received by the addon — 2026-11-04:**
[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) is updated to
`8fc115e2eb8aff41345696d067e600819c6ad51d`, receiving owner #554 source
`5f3af9374f2bf4ce9c3598450e22d43ca14509ae`. Fourteen old-provider controls
fail; the received combination passes 720 directed native/template cases and
the complete 3,796-case addon regression with zero failures/errors/skips.
The 178 new consumer cases preserve native diagnostics and valid maps without
an addon runtime change. All recorded source hashes remain unchanged during
regression; Rust/backend bytes are retained. Another 533 route/documentation
checks, one public guide block, four exact notebook-owner comparisons, the
156-notebook course, 246 docstrings, dependencies and Ruff pass in their scopes.
The PR's canonical receipt records inputs, warnings and separate hosted scope.
Source exposure remains 216/244; #549 stays native. Exact new-head CI and owner
acceptance remain pending; the older d257b678 matrix keeps its original inputs.
Viewer `793a92db` passes four Linux cells, core browser and experimental Qt;
#295 is resolved by source-pair 41899772394 on Linux, Windows and macOS:
original ZIPs match GitHub and all fourteen guard cases pass on each host.
The separate general matrix still awaits four macOS cells. No candidate,
package, tag or publication; both 1.0 publications remain paused.

**Public-provider CI and distribution source recovery — 2026-11-04:**
Public MolSysMT 0.23.0 predates native #431; its CI now selects pandas 2.3.3.
Corrected-source/pandas-3 receiving remains independently selectable, with
strict examples unchanged. The local full passage retains its original
25 failures / 6 errors, 3,365 passes and 26 skips. All 31 failed/error cases
recover in a 36-case run using declared Node 22 and permitted localhost/Chrome;
the moving devguide index is regenerated. This is aggregate evidence, not a
new single full green run. Five strict documentation tests pass on each
public/pandas-2 and corrected-source/pandas-3 composition. The
[receipt](public_provider_distribution_receiving_20261104.json) retains all
inputs, original conclusions and actual public-payload byte verification.
#292 receives aligned Setuptools 77.0.3 and minimum/current wheel, sdist and
rebuilt-wheel license proof; #293 adopts immutable Conda provider v2.3.0 with
91 publication/dependency contracts passing and no publisher operation.
#294 remains partial for a covering artifact and exact private initialization
receiving. Hosted CI on `afd61eb1` passes all four Linux minors (3,396 each)
and Linux/Windows source-pair; macOS isolates three invalid pandas-input guard
cases. [#295](archive/source_pair_pandas_guard_portability.md) receives
explicit rejection and its [local checks](ci_guard_portability_receiving_20261104.json);
hosted recovery was pending at that checkpoint; the later three-host source
receiving resolves #295 while general-matrix macOS remains queued. Browser/Qt and other controls
pass independently. Addon PR #543 source `d257b6789`
retains 216/244 exposure and its separate 3,618-case / 1,081-case
[receiving](molsysmt_name_projection_receiving_20261104.json); smoke/performance
and administrative checks pass. Seven full-matrix cells pass; one unacquired
macOS Python 3.12 runner is cancelled by GitHub and selectively retried in
attempt 2 of 41876733234. Full CI and owner integration remain pending.
Next receive committed-head CI and scope #294's additive artifact, then resume
fifteen build/six mechanics paths and GUI. No Viewer runtime, runtime floor,
candidate, tag or publication change; both 1.0 publications remain paused.

**Current-primary chain/entity readers delivered — 2026-11-03:**
[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543), final source
`2cb4c8f01`, adds nine managed readers beside eight explicit utilities.
Complete addon receiving passes 2,687 cases without failures/errors/skips,
including 93 new hierarchy cases. Native baseline, focused/integration,
structural package/notebook, examples, course and Ruff checks pass within the
[recorded scopes](molsysmt_element_hierarchy_receiving_20261103.json).
Branch exposure is 161/244; 172/244 with #538/#540 is hypothetical until owner
integration. The hosted smoke omission has a red/green command guard and the
final workflow includes both element modules. Final-head hosted CI is pending;
no host runtime, scientific source, candidate, floor or publication change.

**Explicit element utilities delivered by owner PR — 2026-11-03:**
[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543), source
`6ca857e81`, adds eight explicit-input element utilities without molecular
reading, synchronization or scene/history effects. Complete addon receiving
passes 2,594 cases, including 132 new guards, with zero failures/errors/skips.
Native baseline, focused/inventory, structural package/notebook, examples,
course, docstrings and Ruff checks also pass in their recorded scopes. The
[receipt](molsysmt_element_utilities_receiving_20261103.json) retains provenance.
Branch exposure is 152/244; 163/244 with independent #538/#540 is hypothetical
until owner integration. Native #542 repair `dbdbc9bfe` arrived after the frozen
test base and needs separate receiving. Continue #264 per-tool effect review;
no host runtime, candidate, dependency floor or publication change.

**ChemicalStates source receiving completed — 2026-11-03:** #269 receives
Linux recovery 41714550124 on Viewer `c1137ebb` / MolSysMT `d8ea626a`:
3,358 Python passes / 25 skips, all five copy guards, 102 installed Rust
exports, three path and two integration guards, 44/44 core browser suites and
25/25 notebooks. Original ZIP/JUnit integrity is verified. Original successful
Windows/macOS cells remain received at their original source; earlier Linux
failure and superseded cancellation are preserved. The
[resolved record](archive/chemical_domain_source_receiving.md) and
[receipt](chemical_domain_installed_receiving_20261103.json) distinguish this
aggregate source receiving from a new three-host/public-artifact certificate.
#291's 30 frame guards separately pass all three hosts; its source-matrix
failures are exactly the three retained old-provider Pandas4Warning examples.
Browser/Qt/notebook/policy/Ruff checks pass; general CI is still pending.
Continue #264 expert addon work; no candidate, floor or publication change.

**Python player notifications resolved in source — 2026-11-03:** #291 uses one
accepted-state dispatcher for navigation/playback and frontend feedback, with
ordered reentrancy, detached events, duplicate suppression and explicit close.
Invalid/empty targets and failed commands do not publish successful frames.
The [receipt](player_frame_notifications_receiving_20261103.json) retains a
fresh complete core pass (3,393 / 21 skips / 14 Qt deselected), followed by
327 final player/callback/lifetime cases, including 30 new guards. Strict
Sphinx, the real-demo callback recipe and full-tree Ruff pass. The provider's
3,034 code/backend files stay unchanged. Committed-head CI and installed/GUI
qualification remain separate; #269 is not closed by this source result.

**ChemicalStates recovery input repaired — 2026-11-03:** local full regression
finds two distribution guards still parsing the old YAML matrix. Commit
`c1137ebb` inspects its JSON default and preserves exact three-host/Python
assertions; it also makes coverage probes explicitly TAP (seven controls pass).
Run 41707479800 is cancelled and preserved. Its single replacement
[41714550124](https://github.com/uibcdf/molsysviewer/actions/runs/41714550124)
uses `c1137ebb` with the unchanged provider `d8ea626a` and is queued. Production
runtime is unchanged; original Windows/macOS results remain applicable. #269
stays open. The independent #291 player implementation is not in that source.

**ChemicalStates hosted recovery dispatched — 2026-11-03:** the original run
41690488611 now completes macOS successfully (3,320 passes / 52 skips), including
all five copy cases and exact installed Rust validation. Its Linux and Windows
Python results remain received; the original full run remains failure evidence
for the subsequently corrected context-menu fixture. Linux-only source
recovery [41707479800](https://github.com/uibcdf/molsysviewer/actions/runs/41707479800)
uses Viewer `d51d9f44` and the same MolSysMT `d8ea626a`, without repeating the
successful hosts; it is queued with no executed steps at receipt. The workflow
defaults to all three platforms and rejects reduced candidate qualification;
all selected-host checks remain active and 17 scope guards pass. The
[campaign receipt](chemical_domain_installed_receiving_20261103.json) retains
the three original ZIP/JUnit integrity checks and the pending recovery. #269
remains open. No duplicate dispatch or obsolete-run cancellation is performed.

**Addon contribution CI follow-up — 2026-11-03:** PR #538's eight scientific
matrix cells pass; its aggregate completion remains queued. PR #540 passes
smoke, Ruff, dependency and guide checks while its full matrix remains active.
Its benchmark run 41702758772 fails at the same reference-H5 conversion before
timing as #539, with no new causal claim. The
[attribute receipt](molsysmt_attribute_tools_receiving_20261103.json) retains
the original failed-step log digest and keeps owner investigation separate.
Neither PR is merged by this consumer.

**Attribute metadata delivered — 2026-11-03:** [MolSysMT PR #540](https://github.com/uibcdf/molsysmt/pull/540)
delivers owner commit `c31e7658d`, based on `639ec85d8` and native #534/#535
repair `13f72af2`. All seven helpers work on an open empty view without primary
reading, synchronization or scene/history effects. Complete addon receiving
passes 2,579 cases with zero failures/errors/skips, including 126 new cases.
Native baseline 340, distribution/CI structure 36 and notebook schema 496 pass
separately; examples execute, 156 course notebooks validate and code/outputs
remain unchanged. The [receipt](molsysmt_attribute_tools_receiving_20261103.json)
retains source/result hashes and catalog-data equality. This independent branch
exposes 151/244; owner integration with #538 must retain both namespaces and
reconcile 155/244. Actual archive validation still needs #537 and benchmark
#539 remains separate. #264 stays partial; #269/macOS remains outstanding.
No direct owner-main push, new minimum, candidate, tag or publication.

**Corrected ChemicalStates installed-source receiving — 2026-11-03:** #269 is
active on Viewer `d72f93f7` / MolSysMT `d8ea626a`, after reviewing provider fix
`2797c5425` for #533. Single source-receiving run 41690488611 covers Python 3.14
on Linux/macOS/Windows, retaining exact Rust export validation and the existing
core/integration and Linux browser/notebook checks. The
[campaign receipt](chemical_domain_installed_receiving_20261103.json) records
inputs and observed state. Linux Python passes 3,347 cases with 25 skips;
Windows passes 3,320 with 52 skips, and its full cell succeeds. Both run all
five copy cases. All 25 Linux notebooks pass. Hosted browser core stops at the
positive menu fixture's undeclared chain; test-only correction `383721ea`
declares membership explicitly, preserves negative cases and passes the
affected suite plus all 44 core suites locally with the exact provider snapshot.
Its 3,420 source files remain byte-identical. The original hosted Linux failure
is preserved; macOS still has no runner, so #269 remains open. PR #538 stays
with the MolSysMT team; benchmark-audit failure #539 has a separate owner report
with the successful local conversion and uncertainty retained.
No candidate-version tag, public floor or publication changes.

**Supported reports source increment — 2026-11-03:** owner commit `4e1a06ee1`
on `addon/supported-reports-20261103` implements four explicit capability reports
for empty or loaded views, without molecular/scene/history or pending-edit
effects. Complete owner-addon receiving passes 2,527 cases, including 74 new
ones, zero failures/errors/skips. The [receipt](molsysmt_supported_tools_receiving_20261103.json)
retains separate 5/519/32 scoped controls, source and backend hashes, doc/course
checks and initial corrections. Owner follow-up `3c13ba1a5` fixes the independent
sdist-directory validator defect MolSysMT#537, with four red/green regressions,
36 package/CI controls and the unchanged real source archive. Exact feature
source smoke 41685357103 succeeds on `4e1a06ee1` (2,523 addon passes, four
optional Ackredit skips); it does not certify
the later packaging-validator change. Branch exposure is 148/244; main stays at
the earlier inventory until owner integration. The maintainer confirmed the
owner-reviewed route: [MolSysMT PR #538](https://github.com/uibcdf/molsysmt/pull/538)
delivers both commits for its development team's review and integration.
No direct main push or merge is authorized for that repository. #264 remains
partial. #269/MolSysMT#533 retains separate installed
receiving; published provider repair `2797c5425` is identified but has not been
received by a new Viewer installed-pair run.
No release, tag, dependency floor or canonical package changes.

**Addon metadata preparation — 2026-11-03:** #264 refreshes the owner's
inventory at provider `f72ab0e6`: 144/244 paths exposed, with next dispositions
for all 100 remaining paths. Eleven `supported`/`attribute` utility contracts
are prepared; none binds the molecular system or updates the scene. New addon
exposure remains unimplemented. The [review](molsysmt_metadata_tools_review_20261103.md)
retains passing native report checks and actual failures handed to MolSysMT#534
(bond-requirement metadata) / #535 (cold alias initialization). No assertion or
native result is rewritten in Viewer. #269/MolSysMT#533 still owns the installed
receiving prerequisite; no candidate or publication follows.

**Chemical-domain follow-up — 2026-11-03:** #269 remains blocked on the specific
installed Rust-export mismatch in MolSysMT#533; the parent #255 refactor is
completed. Latest committed provider `bd28d57f` passes 164 directed Viewer
cases without skips on isolated source, including all five protected-copy
cases. Its Rust source is unchanged; the reused shared backend does not
establish a newly built artifact. Original JUnit from 41667711485 confirms
the same three old-provider documentation failures on all hosts and passing
coverage controls on Linux/macOS/Windows. General Linux 3.14 confirms Node
22.23.4 / 335 JS passes; policy's new-test formatting failure has a separate
formatter-only correction. The [follow-up receipt](chemical_domain_receiving_20261103.json)
keeps original identities and results. No duplicate blocked dispatch or release.
Policy recovery 41672576821 passes both required jobs on exact corrected
source `48221c3a`; source-pair qualification still awaits MolSysMT#533.

**JavaScript source coverage — 2026-11-03:** #290 keeps the full 335-case unit
index and corrects source maps/c8 URL filtering. Seven real-tooling and negative
guards pass. LCOV now measures 93 production sources with 28,347/42,599 lines
and 887/1,624 functions executed; the report gate rejects missing, empty,
unmapped and harness-only coverage, including false full-line/zero-function
reports. See the [receipt](js_source_coverage_receiving_20261103.json) and
[testing contract](../docs/content/developer/testing.md). Hosted JS steps pass
in 41667711689 on source `87de7eab`; the original artifact's LCOV is byte-identical
to local output. The enclosing Python matrix remains separately in progress.
The [resolved report](archive/js_coverage_report_is_empty.md) retains the closure.
The provider #269, partial addon #264 and deferred Load human smoke
remain separate. No runtime, tag, package or 1.0 publication.

**Chemical-domain receiving — 2026-11-02:** Viewer `481319a9` receives requested
MolSysMT `de7ffad2` with 265 affected core and five protected-copy cases passing.
All 2,453 addon nodes pass across the original 2,452-pass run and one cwd-corrected
selective recovery; this is not one fresh complete pass. #259 source receiving
is [archived](archive/native_copy_contract_receiving.md); #264 remains partial at
144/244 inventoried paths. Exact-source matrix 41577620754 fails before scientific
tests on Linux/macOS/Windows: the provider Rust manifest omits `get_vectors`.
Evidence is reported to MolSysMT#255; #269 stays open and no duplicate dispatch
is made. The [receiving receipt](chemical_domain_receiving_20261102.json) and
[dependency/distribution review](runtime_dependency_review_20261102.md) keep
source, installation, public-provider warnings and future release scope distinct.
The final local core invocation passes 3,344 / 21 justified skips / 14 Qt
cases deselected; provider `7ef48701` adds only documentation over `de7ffad2`.
#289 fixes new tooling-only glob/minimatch advisories: live audit zero and
335 real Node 22 cases pass. #290 separately tracks the pre-existing empty
LCOV; no numerical JS-coverage claim is made. Load human smoke remains deferred;
no tag/package/1.0 publication is authorized.

**Load automatic closeout complete — 2026-10-31 UTC:** exact-source Qt
41149452645 passes on 62508cfd with 14/14 cases and no failure/error/skip.
Original JUnit/report receipts verify actual Cancel/Open completion, exactly
two dialog clicks and ten replacements. The full browser gate 41144414475
passes on unchanged Viewer runtime source 191419cc. The
[Qt follow-up](archive/qt_load_dialog_completion_readiness.md) preserves both
intermediate hosted failures. The maintainer explicitly defers the Jupyter/Qt
visual smoke. Source/general scientific CI and the known MolSysMT#431 warning
baseline remain separate; no full-suite, artifact, tag or 1.0 claim follows.

**Studio Load polished — 2026-10-30:** #286/#287 add a fixed action/result
footer, per-source Options, contextual Append/pairing and action labels, Enter
and explicit file acquisition. Jupyter browses the Python-host filesystem in
bounded pages; Qt owns a native multi-file dialog. Selection does not load
data. All 334 JS cases, 63 directed Python cases, four affected browser suites
and the full native Qt guard pass; the final layout/Append case is additionally
checked in the composite suite. The [receiving record](studio_load_polish_receiving_20261030.json)
and archived reports retain scope and prior failures. Base hosted browser/Qt
pass; general/source CI retains the known three MolSysMT#431 documentation
failures. New hosted evidence remains separate. No tag/package or 1.0 release.

**Dedicated Studio Load — 2026-10-30:** #265 adds Load first in the default
menu, keeps System for inspection and starts empty live views in Load. Matching
success opens System while deliberate navigation and drafts survive loading
and frame refreshes. Floating Welcome opens the shared shell correctly. All
334 JS cases, 24 Python loading cases and four directed browser suites pass;
wide/compact visuals were inspected. The [archived report](archive/studio_loader_before_system.md)
and [Studio contract](studio_interaction_contract.md#card-and-navigation) retain
the boundary. Hosted CI is separate; no package/tag or 1.0 publication.

**Qt reload human receiving complete — 2026-10-30:** Diego confirms ten correct
alternating pentalanine/dialanine replacements through Ctrl+O in one native
window. This receives the explicit human remainder of #35, complementing the
passing native binary/presentation/pixel guard. The
[archived report](archive/standalone_qt_live_demo_reload.md) and
[receipt](qt_reload_human_receiving_20261030.json) retain the evidence. No
runtime change or new scientific campaign; Qt remains experimental and
#109/#113/#51 retain their separate qualification.

**Python admission adoption complete — 2026-10-30:** #93 adopts the published central
`policy-v1.5.10` / `1c38d50337ffd67e20eb02f5e02b24152073b3b4`, which
freezes the public core's Python 3.11–3.14 admission. The caller and canonical
generated badge are updated together; conformance, metadata and scoped guards
pass locally. Hosted policy 41117599459 passes both jobs and all required
steps on 756aa9e1. The [archived report](archive/extend_python_support_to_3_14.md)
and [receipt](python314_policy1510_adoption_20261030.json) retain the closure.
No scientific rerun, provider-refactor reception or publication is inferred.

**Help receiving — 2026-10-30:** #284 reproduces the maintainer's Qt H/h
failure with actual keys, corrects document-body focus without claiming outer
notebook keys, and makes Help reuse Studio's bounded host-size calculation.
Text grows from 13 to 16 CSS pixels with one/two/three columns; Escape closes
Help before fullscreen. Four directed Qt/transport/absence checks, an additional
native presentation run, 332 JS cases and the complete three-scenario controls
browser entry pass. The rendered Qt card was inspected. See the
[receiving record](archive/help_keyboard_and_responsive_layout.md).
Human status-copy and window/molecular-interaction checks pass. The maintainer
also confirms working H/h and restored window size after close/relaunch.
The maintainer also accepts the new Help size and improved legibility. Hosted Qt
41114314894 passes on 1488a8a7; other applicable campaigns remain separately
observed. Qt remains experimental.

**Qt window polish — 2026-10-30:** #279/#280/#281 receive explicit status kinds,
selectable/copyable full details in fullscreen, normal geometry/maximized-state
restoration and host-specific shared Help. Ctrl+Shift+R replaces the ambiguous
source-restoration binding; Ctrl+Shift+D reads status details. Native
Wayland/WebEngine, widget/API checks, 332 JS cases, 44 browser suites and
hosted Qt 41101688171 (14/14) pass.
Python receiving covers 3,318 distinct cases across the original run and #282
provenance recovery (21 skips), not one clean full run. Hosted states remain in the [polish receipt](standalone_window_polish_receiving_20261030.json).
The test provider is reconstructed from 71fbe4f46 with the unchanged ABI3 binary;
the separate ChemicalStates migration #269 is not received by this work.
The additional helper collection regression is corrected under #283 with
a genuine no-site-packages guard; latest CI remains separately observed.
Final-source Qt 41106975172 passes 14/14 and browser 41106975234 passes.
All nine failed general/source jobs now reach the suite and report only the
three retained-provider Pandas4Warning examples; #283 collection is corrected.
The maintainer's partial visual observations are retained in the receipt and
the Help follow-up above, including confirmed close/relaunch size recovery.
Qt remains experimental; no tag or package.

**Local Qt window modernized — 2026-10-29:** the local host now has an integrated
native header and no window/application menu. Visible scene tools stay in the
shared canvas; native keyboard shortcuts and contextual status remain. The real
desktop guard, five affected X11 checks, 40 standalone contracts, 295 guide
checks and 3,303 non-Qt cases (21 skips) pass. Hosted Qt 40956603201 passes all
13 cases on functional commit 3283086a; browser CI also passes. General/source
CI fails the three known Pandas4Warning examples under MolSysMT#431; terminal
states remain in the [window contract/receipt](standalone_window_chrome.md). Host alternatives
and demo/recent GUI placement remain post-1.0 under #276/#277. Maintainer
appearance/general-use feedback is positive; the explicit ten-load receiving
for #35 is still open; no platform admission, artifact or release follows.

**Standalone final review — 2026-10-29:** the live Qt workbench repairs source
authority/preferences, downloads, camera/movie replies and host cleanup.
The final pass also fixes full-system loading with a visual selection (#274)
and actual negotiated binary delivery before numeric JSON (#275). Forty-three
related contracts, 3,298 non-Qt cases (21 skips), 332 JS units and the real-window
guard on native Linux and explicit X11/SwiftShader pass. Exact-source hosted
Qt passes 13/13 cases and browser passes 44/44 suites; the general/source
baseline retains the provider's three Pandas4Warning documentation failures.
Detailed receiving is recorded in
the [final review](standalone_final_review_20261029.md). Keep maintainer visual
receiving #35, installed/platform/resource #109/#113, popouts #51 and addon
rendering qualification separate. Qt remains experimental; no release or tag.

**System composition received in source — 2026-10-28:** provider `71fbe4f46d3c70e4e973c8025f01752a8c9b1084` adds
`basic.add`, `append_structures`, `merge` and `concatenate_structures`.
Bound destination edits use explicit managed prefix maps; collection inputs and
independent results remain explicit. Source exposure is 144/244 paths (basic
25/26), plus two separately counted FASTA readers. The receiving record retains
52 directed checks, the quota-interrupted regression and selective recovery,
new owner-source receiving and the test-only native #522 correction. Native
#520 partial append remains open. Host `4e1bf764` corrects a test's unsupported
0.23.0 in-place assumption; all eight growth checks pass with both current
source and the minimum public native package. Hosted qualification remains in
progress; Qt remains experimental. See [receiving](pending_proposals/molsysmt_tools_addon_receiving.md#system-composition-received-in-source--2026-10-28).
No installed-artifact qualification, package or 1.0 publication is claimed.

**Basic maps and explicit file tools received in source — 2026-10-28:**
  provider 9f6e2e011 adds eleven expert methods. Basic 21/26 and H5MSM 7/7 bring
  scoped exposure to 140/244; two raw FASTA readers are counted separately.
  All 41 directed / 6,024 joint cases and 65 guide blocks / 305 doctests pass;
  source/backend hashes and raw notebook schemas stay unchanged. Original
  9f6e2e011 smoke/devguide runs are cancelled; four auxiliary controls pass.
  Successor 1f0bef212 smoke 40754038881 passes 4,028 native / 2,395 addon
  cases with sixteen/four optional skips; all its triggered controls pass.
  Another 600 affected checks pass on that successor. See [receiving](pending_proposals/molsysmt_tools_addon_receiving.md#basic-maps-and-explicit-file-tools-received-in-source--2026-10-28).
  No core/GUI/dependency/package change or 1.0 publication is introduced.

**Canonical interaction expert paths complete in source — 2026-10-28:**
provider b0f21e58d110e7447b1cdccc3eea421675c67222 adds metal coordination, pi-pi, cation-pi and indexed-water
bridges. All fifteen canonical paths are exposed; total inventory is 131/244.
All 133 directed cases, a separate 5,840-case frozen regression and 1,004
current-source checks pass. Current examples: 61 guide blocks / 279 doctests;
496 stored-notebook schemas are validated without repair. Provider uibcdf/molsysmt#515 tracks
the failed full weekly matrix, and uibcdf/molsysmt#516 tracks aromatic MDTraj string selection.
All six hosted source controls later pass; developer-guide 40735430415 and
scientific smoke 40735430385 are success. Native/addon tiers pass 4,028/2,354
cases with sixteen/four optional-provider skips. Prior cancellations stay preserved.
[Receiving](pending_proposals/molsysmt_tools_addon_receiving.md#canonical-interaction-expert-paths-completed-in-source--2026-10-28)
records exact sources, owner repairs and next independent utility/mechanics work.
Core/GUI/packages remain unchanged; 1.0 remains paused.


**Ionic, hydrophobic and halogen detector families — 2026-10-27:** provider
24ee46486fec5c19da847a61229f553f5200921e adds three explicit native expert methods. All 76 directed /
4,915 frozen joint regression cases, 32 package guards and 57 guide blocks /
241 inherited examples pass. Inventory: 127/244 paths, interactions 11/15.
Five exact-source controls pass; smoke 40618125703 is cancelled during native
pytest. Later 2083a105b source passes its own scientific smoke, separately.
The previous 8d129124e campaign completes successfully with its optional-provider
skips preserved.
[Receiving](pending_proposals/molsysmt_tools_addon_receiving.md#ionic-hydrophobic-and-halogen-detector-families-received--2026-10-27)
records source/evidence scope, declared-chemistry prerequisites and the four
remaining canonical families. No core/GUI/package change; 1.0 remains paused.


**Expert interaction detectors — 2026-10-27:** provider 8d129124e adds three
hydrogen-bond detectors and disulfide candidates, preserving native scientific
choices/results without attachment or scene effects. All 65 directed / 4,710
regression cases and 54 guide blocks / 214 inherited examples pass. Inventory:
124/244 paths, canonical interactions 8/15. Native supplied-donor failures are
uibcdf/molsysmt#511; no consumer workaround is added. Five source controls pass;
scientific smoke 40613617586 passes (3,595 native / 2,142 addon cases,
thirteen/four optional-provider skips).
[Receiving](pending_proposals/molsysmt_tools_addon_receiving.md#expert-hydrogen-bond-and-disulfide-detectors-received--2026-10-27)
records exact source scope, prior cancellation and remaining seven families.
Core runtime, GUI, packages and release status do not change; 1.0 stays paused.


**Hydrogen-bond recognition/directions — 2026-10-27:** provider b50edcc52 exposes
four raw expert tools under interactions.hbonds, without preparation or scene
attachment. All 44 directed / 4,536 regression cases, 52 guide blocks / 184 inherited
examples and whole-tree lint/format pass. Native limits are uibcdf/molsysmt#506,
#507, #508 and #509. Five exact-source controls pass; scientific smoke 40608186286
is cancelled, with a completed native tier but no completed addon result. The
prior eleven-build-audit recovery 40598751459 is success (3,431
native / 2,033 addon passes, fifteen optional Ackredit skips), separately preserved.
[Receiving](pending_proposals/molsysmt_tools_addon_receiving.md#build-source-ci-completed-and-hydrogen-bond-sites-received--2026-10-27)
records the scope and keeps source/installed qualification separate. Core runtime
and release status do not change; both 1.0 publications remain paused.

**Build audit continuation — 2026-10-27:** provider 11e7ab7f0 exposes eleven
read-only build paths, including eight further preparation audits; total
source exposure is 116/244 inspected callable paths. All 62 directed / 4,414
joint regression cases and 50 guide blocks / 163 inherited examples pass.
Native multi-structure solvation is uibcdf/molsysmt#504; no consumer aggregation.
Five source controls pass; main CI 40598293439 is cancelled at installation.
Single recovery 40598751459 passes on fixed 11e7ab7f0: 3,431 native /
2,033 addon cases, with fifteen optional Ackredit skips.
[Receiving](pending_proposals/molsysmt_tools_addon_receiving.md#eleven-build-audits-received-in-source--2026-10-27)
keeps source, hosted gates, optional providers and installed qualification
separate. Core runtime, GUI, dependency floor and release status do not change.
Both 1.0 publications remain paused.

**Before-documentation cleanup completed — 2026-10-22:** [#256](archive/ci_jobs_ignore_cancellation.md) and [#260](archive/ci_backlog_retired_python313_cell.md) are resolved with ordinary hosted cancellation and current-matrix watermark guards. #261 also fixes the final board verifier's truncated inventory. [Receiving](pre_documentation_cleanup_20261022.json) records 3,224 local passes and the exact operational/policy probes without relabeling cancelled tests as green. Actual PHMT/Jupyter receiving is complete. Begin broad documentation; #259 remains provider-blocked receiving and #93 awaits the central immutable policy/caller/badge reference. No freeze or publication.

**Routine Python 3.14 migration completed — 2026-10-21:** source `308ce8fb` passes all eight Linux/macOS 3.11–3.14 cells, the three-host 3.14 source pair and both 44/44 core-browser lanes. API resolution and JS unit/coverage (332/332 in each invocation) execute on Linux 3.14. [Receiving](routine_python314_migration_20261021.json) preserves the local 3,163-pass run, both public recipe dry runs, Sphinx and notebook provenance. The prior routine 3.13 transition is complete. #93 remains partial only for the central immutable admission snapshot and its caller/badge adoption. Qt retains two experimental live failures and ten passing offscreen probes; no freeze or publication.

**Routine Python 3.14 migration implemented — 2026-10-21:** recipes, browser/docs jobs and the main Linux/macOS matrix now use 3.14 for routine work, with all 3.11–3.13 comparison cells retained. JS/coverage and API checks move to Linux 3.14. [Local receiving](routine_python314_migration_20261021.json) passes focused guards, both public recipe dry runs and Sphinx on 3.14; exact migrated-source CI remains pending. #93 stays partial until that receiving and the central immutable caller/badge delivery are reconciled. Qt and artifact routes retain their own scope; no freeze or publication.

**PHMT manual smoke completed / #93 reconciled — 2026-10-21:** Diego confirms all six popup steps as well as Render/Clear and caller-sphere preservation. [Human receiving](pharmacophore_manual_receiving_20261021.json) completes sections 1–3 after the passing 90ebad6d CI; #257 remains resolved. [#93 reconciliation](python314_reconciliation_20261021.json) confirms core Python 3.14 admission and keeps the issue partial for the explicit routine 3.13 recipe/job transition and the central immutable policy delivery. Published policy 1.5.9 and the current 1.5.7 caller still freeze `authorized`; no caller/badge or science change is made from moving central main. No candidate freeze or publication.

**Human shape-only receiving completed — 2026-10-21:** Diego confirms actual PHMT/Jupyter Render shows both pharmacophore sites and Clear removes them while preserving the independent sphere. [#257 is resolved](archive/shape_only_geometry_not_visible.md), with [human receiving](pharmacophore_manual_receiving_20261021.json) complementing the completed 90ebad6d source CI. Confirmation of the manual independent-window section is requested separately; automated popup guards retain their scope. Finish that manual receiving before reconciling #93. No candidate freeze or publication.

**Canonical modes / exact-source CI completed — 2026-10-21:** source `90ebad6d` passes all required gates in the [new receipt](canonical_modes_source_ci_20261021.json): six Python 3.11–3.13 cells, all three Python 3.14 hosts, 44/44 core browser suites in both browser lanes, JS unit/coverage 332/332 and notebooks 25/25 in both notebook lanes. The Python 3.14 source pair retains fixed MolSysMT 0.23.0 / `46ef28eb`. Qt remains experimental: two live bridge/WebGL failures and ten passing offscreen probes. Next, resume the actual PHMT/Jupyter visual smoke for [#257](archive/shape_only_geometry_not_visible.md), then reconcile #93; the immutable policy/caller/badge update remains separate. Save outputs, reload the notebook page and restart the 3.14 kernel for manual receiving. No candidate freeze, artifact qualification or publication.

**Shape-only receiving and canonical modes — 2026-10-21:** the PHMT/Jupyter smoke exposed [#257](archive/shape_only_geometry_not_visible.md): native shape-only geometry existed but the initial camera never framed it. The source correction now commits geometry and requests the first reset without waiting on cached zero Mol* bounds; deliberate viewpoints remain preserved. Actual PHMT Python Render/Clear passes; human browser retest remains pending. Under [#258](archive/retire_classic_canvas_controls.md), Classic is retired and Diego approves `viewer_mode=standard|cinema` and `controls_mode=compact|cinema`, with legacy UI normalization and independent panel-layout names retained. [Receiving](shape_only_controls_validation_20261021.json) separates local checks, prior source CI and new hosted/manual qualification. Finish this retest before #93; no candidate freeze or publication.

**Exact-source CI completed — 2026-10-21:** [d126c5a1 receiving](final_source_ci_20261021.json) passes all required source gates: six Python 3.11–3.13 cells, three Python 3.14 hosts, core browser 44/44, JS unit/coverage 330/330, notebooks 25/25, policy and Conda governance. The Python 3.14 source pair uses fixed MolSysMT 0.23.0 / 46ef28eb; this is not new artifact qualification. Qt retains its two experimental bridge/WebGL failures and ten passing offscreen checks. Superseded campaigns are cancelled; [#256](archive/ci_jobs_ignore_cancellation.md) keeps the underlying cancellation condition open. Diego's sequence is now the actual PHMT/Jupyter smoke, then #93 reconciliation with central admission and the routine environment transition. Await the immutable policy reference for caller/badge refresh. No candidate freeze or publication.

**Accepted UI / before-documentation review — 2026-10-21:** Diego accepts opacity 0.98/0.90/0.80 (0.98 initially); the opacity trial is closed. [Current board/CI review](pre_documentation_review_20261021.json) identifies no new notebook-core defect. Finish exact-source CI receiving and the postponed PHMT/Jupyter smoke for core signoff; reconcile #93 against the now-admitted central registry. These checks can accompany documentation. Qt/remotes retain separate experimental/post-1.0 scope; freeze/publication remain unauthorized.

**Latest opacity trial — 2026-10-21:** Diego requests 0.98/0.90/0.80, with 0.98 initially, superseding 0.98/0.85/0.70. Gray and whole-card mechanism are unchanged. #254 and the [receiving ledger](studio_opacity_restoration_20261021.json) retain this visual refinement; no freeze/publication.

**Latest opacity trial — 2026-10-21:** Diego requests 0.98/0.85/0.70, with 0.98 initially, superseding the preceding 0.99/0.90/0.70 trial. Gray and whole-card mechanism are unchanged. #254 and the [receiving ledger](studio_opacity_restoration_20261021.json) retain the sequence; continue visual dogfooding.

**Revised opacity range — 2026-10-21:** after reviewing the most transparent level, Diego selects three whole-card opacities: 0.99/0.90/0.70, with 0.99 initially. The gray and mechanism are retained; 0.97/0.45 are retired. #254 and the [receiving ledger](studio_opacity_restoration_20261021.json) record this revision separately from earlier trials. Continue visual dogfooding; no freeze/publication.

**Approved fourth opacity level — 2026-10-21:** Diego retains the original whole-card mechanism and approves 0.97/0.90/0.70/0.45, with 0.97 as the initial level. #254 records this extension; the [receiving ledger](studio_opacity_restoration_20261021.json) retains the earlier restoration separately from the four-level follow-up. Continue visual dogfooding; no freeze/publication.

**Human retest / opacity restoration — 2026-10-21:** Diego confirms the popup cursor is gone (#251) and Studio is larger (#255). He rejects the revised background-only levels and requests restoration of the original whole-card opacity cycle (0.90/0.70/0.45) under #254. [Follow-up receiving](studio_opacity_restoration_20261021.json) records this bounded change; the accepted cursor/size code stays in place. Continue dogfooding; no freeze or publication.

**Card/caret receiving — 2026-10-21:** #251 now suppresses text-caret placement only in the controls-reveal rectangle and preserves keyboard focus. #254 uses three background-only alpha levels with a darker default. #255 enlarges host-relative defaults, reserves space for normal/fullscreen controls, follows untouched default geometry and preserves manual geometry. It also repairs legacy non-minimized height restoration. [The receipt](studio_card_validation_20261021.json) retains intermediate failures, relevant passing guards and human/hosted scopes. Continue TcTIM dogfooding and human retest; 0.25.0 remains unfrozen and both 1.0 publications remain paused. The earlier #251 investigation below predates the exact trigger supplied by Diego.

**Studio refinement — 2026-10-21:** [#252](archive/studio_default_unlocked_background.md) initializes the background unlocked and preserves deliberate lock choices; [#253](archive/studio_popup_fullscreen_control.md) adds a local Studio-popup Fullscreen header control. TypeScript, JS 330/330 and three integrated browser scenarios pass. [#251](archive/canvas_popup_blinking_text_caret.md) remains an unreproduced blinking-caret investigation; diagnostic focus/selection shows no editable-field leak. [Evidence](studio_chrome_validation_20261021.json) keeps hosted/manual/artifact scopes separate. Diego confirms #250 works. Continue TcTIM dogfooding; publication remains paused.

**Studio handoff corrected — 2026-10-20:** [#250](archive/studio_remains_in_canvas_popup_after_popout.md) hides Studio in the initiating canvas popup and restores it on close, retaining local Settings/Dock and notebook layout. Blocked popups keep the source panel available; source disposal releases its observer. [Receiving](studio_panel_handoff_validation_20261020.json) separates local guards from hosted/manual/installed qualification. Continue TcTIM dogfooding; #249's accepted fullscreen boundary is unchanged.

**Accepted without runtime changes — 2026-10-20:** [Studio popout/fullscreen #249](archive/studio_popup_exits_canvas_fullscreen.md) closes by maintainer decision. The existing Fullscreen button provides sufficient recovery; no extra control, notification, permission flow or automatic re-entry is planned for 1.0. Browser-policy causation remains qualified by the audit limits. This is not a 1.0 blocker; continue TcTIM dogfooding.

**Confirmed resolved — 2026-10-20:** [#247 human retest](archive/initial_welcome_human_retest.md) confirms Welcome no longer flashes. The preceding failing retest had included kernel restart and notebook cache reload; its cause remains unknown. Existing guarded source fix and actual-Jupyter receiving stand, without another runtime change. Continue TcTIM dogfooding; #248 remains closed.

**Current priority — 2026-10-20:** Diego and Liliana are conducting exploratory
pre-1.0 dogfooding around a real TcTIM / PDB 1TCD workflow before broad public
documentation. Check open and closed reports for each observation before filing
a distinct issue. The first observation is [#247](archive/welcome_card_flashes_on_initial_molecular_view.md):
Welcome flashes during the initial `new_view('1TCD')` display. It is distinct
from #164's completed progressive-rebuild correction. Its source correction now
declares prepared molecular input before `ready` and keeps Welcome suppressed
through controller setup. Both real TcTIM transports and direct `new_view('1TCD')`
pass the new browser guard, including first-draw DOM observation and empty/failure
controls. Progressive loading, shape-only/popup guards, JS 330/330 and TypeScript
pass. #247 is resolved in source. The [new receipt](initial_welcome_validation_20261020.json)
retains the single full Python run (3,138 passed, two corrected inventory/README
failures, 21 skips and 12 Qt deselections) and the final affected 14/14 pass.
#248 separately corrects the provider-declared README status. Hosted qualification
on `92aef7d7` remains pending; policy, Conda governance and Ruff pass while
scientific/browser/Python-3.14/notebook campaigns await completion. Both issues
are closed with their guards. No second clean local full run is claimed. Human retest requires
both kernel restart and notebook-page refresh.
Candidate freezing and both 1.0 publications remain paused.

**Latest support receiving — 2026-10-14:** public SMonitor 0.21.0 build 2 is
installed in `molsyssuite@uibcdf_3.14`; archive SHA-256 and all 41 package files
match. The development minimum is now 0.21.0. Existing diagnostic/application
policy, catalog, signal, argument and dependency guards pass 191 tests with
14 intentional template skips. See the [bounded receiving receipt](support_library_receiving_20261014.json)
and [adoption record](python_ecosystem_policy_adoption.md#approved-smonitor-receiving--2026-10-14).

**CI follow-up is closed** on exact source `85d30478`: six Linux/macOS
Python 3.11–3.13 regression cells and core browser 43/43 pass with public
SMonitor 0.21.0 build 2 / MolSysMT 0.23.0. JS unit/coverage invocations each pass
330 tests; live npm audit reports zero findings. Policy and Conda governance pass.
Qt 38527472807 fails its two bridge/WebGL observations while ten offscreen checks
pass. Later scheduled scientific/browser/Qt workflows only checked backlog and
skipped testing; their success does not replace those outcomes. No runtime feature
or public dependency floor changes. Earlier Python 3.14 source-pair/notebook
qualification keeps its original dependency scope. Broad public documentation is next.
Manual PHMT/Jupyter remains postponed, 0.25.0 unfrozen and both 1.0 publications paused.

**Latest authorized hardening — 2026-10-13:** #233 separates public type exports
from effective addon discovery and passes 14 fresh-process real-metadata/import/clear cases.
#242 repairs all nine advisories while preserving Mol* 5.4.1; clean npm ci/audit
reports zero findings and live audit is required in core CI/release gates.
#246 repairs a pre-existing TypeScript private controller access in Studio popup;
the real compiler and native popup browser guard pass. Published SMonitor 0.20.0
build 1 / DepDigest 0.15.1 build 0 are received in the required development
environment with canonical archive/file checks; 129 focused source checks pass.
The [new receipt](addon_discovery_dependency_validation_20261013.json) retains
provenance and intermediate failures. The single local Python core run has three clear-related failures, retained
without relabelling; all 27 final affected checks and the final native popup
guard pass after correction. The browser core passes 43/43 before that last
Python correction. Fresh exact hosted source receiving now passes on `4d15a410`: six Python
regression cells, all three Python 3.14 hosts, official core browser 43/43
and 25/25 notebooks. Lint, policy and Conda governance pass. Qt experimental
38477058248 fails separately with native WebGL/bridge-ready diagnostics. Manual PHMT/Jupyter remains explicitly
postponed; both 1.0 publications stay paused and 0.25.0 is not frozen.

**Prior receiving/reconciliation (preserved scope) — 2026-10-13:** the
[33-issue inventory](open_issue_reconciliation_20261013.md) restores local
ownership for #233/#239/#242 and the optional external-report decision #80.
#39 keeps its accepted post-1.0 scope and legacy path for immutable archived backlinks.
The previous 25b61e46 Python CI passes all six cells; browser 38456046033 and
Python 3.14 source-pair 38456046388 fail the same Render-after-panel-popup-close
assertion. #245 corrects independent window lifecycle, action ownership and
addressed addon mount/state delivery; targeted Python/JS/native browser guards
pass and exact hosted core qualification is complete on `19d92c25`. #239's summary dispatch
was introduced in c9471fe3 and is now guarded by actual 17-fps receiving in
original/popup controllers, without an unknown-op warning.
Both source fixes have guard-backed archived records. The one full Python core
invocation passes 3,128 with 21 recorded skips; the first endpoint-isolation core
campaign passes 43/43. Final retired-widget/message-owner hardening passes its
separate actual browser guard; do not relabel the intermediate global campaign
as final exact-runtime qualification. The
[new receiving receipt](addon_window_lifecycle_validation_20261013.json) retains
that distinction and the completed exact hosted source campaign: six Python
regression cells, all three Python 3.14 hosts and official core browser 43/43
pass. Lint, policy, notebooks and Conda governance succeed. Experimental Qt
38466665895 fails separately with the retained WebGL/bridge diagnostics.
The actual PHMT/Jupyter manual smoke is explicitly postponed by Diego;
`sandbox/revision_shape_only_addon_pre_1_0.ipynb` is prepared with a real isolated
PHMT f0d96ae0 source copy, and its setup cells pass. This is not a live-browser
or installed-package result. The #233/#242 source corrections now have the
new receiving scope above. Both 1.0 publications
stay paused; 0.25.0 is not frozen.

**Canvas scientific mirror followup — 2026-10-13:** #234–#238 close the gaps
identified by the maintainer's bidirectional review; #241/#243 cover native
callout text picking and deleted annotation refs found by the receiving guard. Shared camera and
single motion/playback clocks, portable pick identity, atom subset membership
and symmetric local Studio layout follow the [popup contract](canvas_popup_contract.md).
Real Python authority tests and the new native Mol*/Chromium mirror scenario
pass locally, including edited annotation markers and unchanged re-picks without
new history entries. The complete controls/export/widget guard passes inside core
integration. All 43 core browser suites are verified across the retained run's
39 completed suites and four successful followups. Two old annotation tests
required dead refs after hide; their repaired assertions verify live refs before
hide, an empty registry and actual transform deletion afterward. No single clean
full invocation is claimed. Python's single full run
retains 3,095 passes, 25 failures, 21 skips and 12 native Qt deselections: 24
sandbox browser/socket restrictions and one final-frame expectation. All 25
failed selectors pass after the fix outside the sandbox; another 48 selection/
history/summary guards pass. This targeted recovery is not a second global pass.
The [mirror receipt](canvas_popup_mirror_validation_20261013.json) owns this scope.
Source is integrated directly in `main` at `c9471fe3`; all seven issues are
closed with guard/archive evidence. Hosted browser 38442809908 failed its old
180-second outer allowance after export/widget scenarios passed; #244 corrects
only that three-scenario entry to 300 seconds, with phase timing and a passing
local canonical receiving guard. Fresh hosted qualification remains required.
Ruff, policy, Conda governance and notebooks succeed on c9471fe3; core
38442809595 and Python 3.14 pair 38442809327 remain receiving. The independent
experimental Qt 38442809292 also fails, with separate scope. Official source
conclusions stay distinct from local split coverage.
Budget instrumentation is integrated in `9616b22c`, with its complete local
controls guard and 260 reporting/link/E2E-policy checks passing. Exact browser
38446898982 now succeeds with 43/43 core suites and scientific completion at
132 seconds (189 seconds for the full controls entry). Python 3.14 pair
38446899091, notebooks 38446898953, policy and Conda governance pass; core
38446899003 remains queued and Qt fails separately.
[#244](archive/scientific_popup_guard_budget.md) closes with this hosted guard.
That test infrastructure correction leaves runtime bytes unchanged; the subsequent
#240 runtime correction retains its own validation.
This work does not declare a frozen 0.25.0 candidate,
installed artifact qualification or either 1.0 publication.

**Shape-only host correction — 2026-10-13:** [#240](archive/shape_only_canvas_workspace.md)
separates molecular prerequisites, actual scene content and workspace availability.
The real public-add-on guard passes for empty, shape-only, addon-first and molecular
scenes, both popups, Render/Clear/remount and caller-owned geometry. Studio opening
removes Welcome; closing restores it only for a genuinely empty canvas. Hidden
representations count as content and deleted cells do not. JS units, 247 reporting/link
checks and Ruff pass; one full core browser invocation passes 43/43, and Python
core passes 3,105 with 21 recorded skips, zero failures/errors and experimental
Qt excluded by the canonical mark. Fresh source CI retains separate
[receiving](shape_only_canvas_workspace_validation_20261013.json).
Functional source is integrated at `e7e21a79`; #240 and #244 are closed.
Its first hosted policy run rejects formatting in one test fixture; `25b61e46`
corrects it with identical AST and unchanged runtime bytes. Exact policy
38456046969, lint, notebooks and Conda governance now succeed. Browser
38456046033, core 38456045963 and Python 3.14 pair 38456046388 remain receiving;
experimental Qt fails separately. Source campaigns retain exact identities in the receipt. No live
Jupyter/provider or installed-package claim is inferred.

**Canvas popup parity — 2026-10-13:** #232 implements the
[shared popup contract](canvas_popup_contract.md): the runtime actually used by
the notebook, correct preferences on the first controls mount, shared styles and
keyboard focus, bidirectional UI changes and Studio panel popout. Trajectory
intents reach Python once; exported popups start at the current frame and receive
absolute frame reconciliation. Widget cleanup cancels camera notifications.
The actual AnyWidget/Python-authority browser guard and JS units pass. The single
full Python run has 3,095 passed, 21 skips and one clean-checkout link failure:
new documents were not yet staged. Staging those files repairs the 4/4 link guard;
the global failure is preserved rather than rerun. Full browser integration passes 43/43; the final controls guard also protects
keyboard use in shadow notebook hosts and input typing. #232 is closed with
[its report](archive/canvas_popup_controls_parity.md). Source is integrated at `63c3d9c7`; #232 is closed and the board agrees.
New exact hosted source [evidence](canvas_popup_validation_20261013.json)
is now terminal for that source: policy, Ruff, Conda governance, core
38383553047, browser 38383553044, Python 3.14 pair 38383553080 and notebooks
38383552955 all succeed. Qt 38383553164 fails independently. These receipts
qualify #232's source, not the later scientific mirror changes. No candidate
is frozen or published.

**Core/Qt gate alignment — 2026-10-13:** #231 implements the
[explicit qualification scope](core_qt_qualification.md). Native process/window/
GPU/resource diagnostics have their own workflow and recovery watermark; pure
bridge contracts and Chromium PNG remain core. Actual collection/selection,
backlog and release guards pass 18/18; full core passes 3,095 with 21 skips,
zero failures/errors and 12 native Qt cases classified separately. Final devguide guards pass 242/242. New hosted
evidence retains its own scope in [the receiving receipt](core_qt_qualification_20261013.json).
Source is integrated in `46527392`; #231 is closed and the board agrees. New
scientific/source-pair/core/Qt workflows are separate. Policy 38370977225 found
two formatting-only blank lines in the new guard; the AST-equivalent correction
passes all 911 format checks. Exact policy followup 38371766429 passes on
`61c24e53`. The independent Qt 38370976385 retains window/render failures;
offscreen transport/resource probes and JUnit preservation pass. Core scientific
38370976346, Python 3.14 pair 38370976339 and browser 38370976318 now all pass,
with their own exact source 46527392 (6/6 scientific cells, 3/3 source-pair
hosts and successful core browser). These results do not qualify later #232 changes.
The previous exact source f272e384 has terminal scientific 6/6, Python 3.14 hosts
3/3, hosted core 43/43 and notebooks 25/25. Its official CI conclusion remains
failure on experimental Qt WebGL; the old verdict is preserved. Next: complete
fresh source/policy evidence and broad documentation, then an authorized exact 0.25.0
candidate, its installed qualification and final human first contact. Both 1.0 publications remain paused.

**Integrated scientific/resource review — 2026-10-10:** #200 and #228–#230
complete the owner disposition and correct headless PNG, browser fixture and
preview lifetimes. Resource guards pass 13/13; real integrated science 137/137;
core browser 43/43; final policy/link/architecture 241/241. The single global
Python run has 3,093 passed, 14 failed, 23 skipped: six integration bookkeeping
failures are repaired; eight known experimental Qt context failures remain.
Global CI is not described as green. See [the review](integrated_review_20261010.md)
and [resource contract](temporary_resource_lifecycle.md). Source is integrated in `f272e384`; all four issues are closed and the board
agrees. Scientific 38062650438 passes six core cells, Python 3.14 pair 38062650331
passes all three hosts, core 38062650521 passes 43/43 and notebooks 38062650323
passes 25/25. Lint/policy/governance pass; the scientific workflow remains
failed on its separate experimental Qt job. No candidate
freeze or publication is authorized. Broad docs and
final human installed first contact remain next, with both 1.0 publications paused.

**Cross-surface coverage round — 2026-10-10:** #223–#225 and #227 implement
coordinate-annotation focus, truthful interaction visibility, Studio state/session
files, folded examples and persisted workbench PNG settings. The expanded real
Studio smoke and full 43/43 core browser regression pass. Source `33e73587`
is integrated directly in `main`; #223–#225/#227 are closed and the board matches.
Hosted source campaigns now complete: 38055953874 has six scientific cells green,
38055953998 has all three Python 3.14 hosts green, and 38055953588 passes 43/43 core.
Linux source-pair core also passes 43/43 and executes 25/25 notebooks; JS passes 327/327.
The fresh Studio flow check passes. The scientific workflow itself fails on its
separate experimental Qt job, which cannot create WebGL;
eight local experimental Qt context failures stay separate. The public API
#210–#222 source round already has all applicable scientific/Python 3.14 cells
complete on 792fd5f6; those earlier results retain their independent scope.
See [the coverage review](studio_coverage_20261010.md) and
[the API follow-up](public_api_followup_20261010.md). Copy Python from Studio is
explicitly deferred under #226. 0.25.0 remains unfrozen; both 1.0 publications
remain paused.

**Public API round — 2026-10-10:** #210–#216 implement the seven accepted
boundary corrections; #217 completes handle inspection/editing and named sphere
anchors. Related real-system tests pass 376/376. The updated inventory is
726/726 decorated callables, with no missing bypass arguments or digesters.
The single full run reports 3026 passed, 30 failed and 23 skipped: generated
table/index bookkeeping is corrected with 433 passing guards; sandbox network/Chromium recovery passes
53 tests with one explicit GPU skip. Eight experimental Qt failures remain
separate. Applicable hosted CI still needs review. See the
[API review](public_api_review_20261010.md) and current scene contracts.
Source is integrated in `33c696c7`; #210–#217 are closed with guards and archived
records. Scientific `38045100224`, source pair `38045100191` and core browser
`38045100202` remain queued at the closure inspection; the board sync check passes.
No candidate is frozen; both 1.0 publications remain paused.

**Studio hosted follow-up — 2026-10-10:** #189 is closed: source `00716efb`
preserves over-budget empty static regions and isolation on restore. Its 16
local isolation tests and six hosted scientific cells (38038849075) pass;
the separate experimental Qt job fails, so that workflow is not globally green.
The full local Python run has 3006 passed, 23 skipped and eight Qt context failures.
#198 is closed after measuring legitimate renders of 30.254/32.994 seconds
against an inappropriate 30-second event wait. Corrected source `32565b6d`
waits for managed rendering and retains the file-delivery deadline and full-quality
PNG/alpha assertions; its Linux source-pair core step passes 43/43 in 38040586601.
Linux and Windows now pass; macOS remains queued, so the complete pair is
not declared green.
#209 is closed in `cba156d8`: keyboard reveal confirms actual focus after CSS
reversal and skips hidden trajectory buttons. Its expanded Enter/Space,
fullscreen, static-scene and popup guard passes locally. Full hosted core
38041459348 passes **43/43** on cba156d8 with both corrections integrated.
Notebooks/policy/governance pass; newest scientific/source-pair campaigns
remain pending, with experimental Qt failure separate.
See the [follow-up receipt](studio_followup_20261010.json) and
[Studio review](studio_review_20261009.md). 0.25.0 remains unfrozen;
both 1.0 publications remain paused.

**Studio integration — 2026-10-09:** the authorized #181–#188 round is
implemented and locally verified: actual PNG/background and browser HTML
delivery, native keyboard controls, compact navigation, preserved geometry,
clearer Interactions and retirement of the MolSysMT addon. MolSysMT remains
the required native backend; domain addons remain. See the
[source review and explicit validation limits](studio_review_20261009.md)
and [maintained contract](studio_interaction_contract.md).
JS passes 325/325; all 42 core browser cases pass across the retained campaign
and scoped repairs. Full Python is not globally green: eight experimental Qt
failures remain; two bookkeeping failures are repaired in focused verification.
The prior macOS dynamic-region restoration failure is tracked under
`uibcdf/molsysviewer#189`, with diagnosis pending. Human notebook confirmation
and the next hosted source results remain separate. 0.25.0 stays unfrozen;
both 1.0 publications remain paused and old candidate evidence stays fixed.

**Current priority and publication pause — 2026-10-09:** the maintainer accepts
the [canvas context menu](canvas_context_menu_pre_1_0_plan.md), Cinema,
control-area reveal, two-second discovery and restored whole-controls fade.
The final closure of `uibcdf/molsysviewer#179` / `uibcdf/molsysviewer#180`
adds consistent Annotation terminology and explained unavailable native
Group/Chain scopes. Their real-browser guard passes, including partial native
membership, keyboard/pointer refusal, peptide boundary links and sphere picking.
The complete JS regression passes 324/324; TypeScript, runtime regeneration,
Ruff and the new [user guide](../docs/content/user/viewer/context_menu.md) build pass.
[Verified interaction state](interaction_verified_state.md) records the Python
regression and scoped environment recovery without claiming a green Qt host.

The next version is **0.25.0**, agreed by the maintainer, who explicitly says
further changes remain. Follow the [preparation plan](stabilization_025_preparation_20261009.md);
do not freeze a producer/ref, tag, build/upload staging files or dispatch an
installed pair until that work is finished and reviewed. Both Viewer and
MolSysMT 1.0 publication remain paused. Keep the prior 0.24.1 files, references
and evidence unchanged; they do not qualify the changed menu.

**Prior candidate preparation — 2026-10-08 (retained scope):**
the [experimental Interactions consumer contract](interactions_compatibility_contract.md)
is agreed with the provider. [0.24.1 noarch build 1](stabilization_0241_preparation_20261008.md)
from `ae1fb995` is received in staging with #149/#177. Windows/core checks and
322 local installed guards with exact MolSysMT 1.0.0 build 0 pass. Viewer has
six canonical scientific source cells passed; MolSysMT's eight source cells
and native campaign pass, with all original certificates/JUnit verified.
The unique sixteen-cell installed matrix is dispatched in
[37783010701](https://github.com/uibcdf/molsysmt/actions/runs/37783010701);
the provider now reports success in all sixteen cells; this session's independent
review of all original environment archives remains incomplete and is paused.
Do not present that report as completed Viewer-side archive verification.
Fixed files and scope are in the
[receipt](stabilization_0241_preparation_20261008.json).
Public versions remain 0.24.0/0.23.0; no new publication is authorized.

**Source-only archive checkpoint — 2026-10-08:**
`archive/pre-0.24.1-20261008` preserves `0067a2c2`, with policy-v1.5.7,
archive-excluding version derivation and guarded publishers. 204 selected checks
and the tag's actual conformance pass. Public packages remain 0.24.0/0.23.0;
0.24.1 is a possible later patch, not a published version. See
[the immutable checkpoint and receipt](archive_tag_checkpoint_20261008.md).


**Complete board review — 2026-10-07:** [all 34 open issues are reconciled](open_issue_reconciliation_20261007.md).
#95/#97 public installation/host promises are corrected; #78 retains developer-only
quarantine and #152's original guide publication is complete. The maintainer
closes #82/#89 as superseded by verified 0.24.0, without historical backfill.
#93 still needs central Python admission despite delivered public 16/16 evidence.
#42's published detection repair removes its historical loading bottleneck; the
explicit source hint remains a non-gating provider improvement. Remaining 1.0
work includes public docs/installed first contact, Interactions compatibility
freeze and exact artifact/gates containing the source-only #149/#177 fixes.
Experimental Qt defects and post-1.0 growth are not a core release clearance.


This is the current handoff. Normative behavior remains in the linked contracts;
previous qualification records retain their original candidate and environment.

## Earlier 1.0 preparation and source receiving

These entries describe the state at their recorded dates. See
[the current checkpoint](#resume-in-one-page) for today's work order.

**Pre-1.0 pair preparation — 2026-11-17:** the
[MolSysMT handoff](molsysmt_pre_1_0_handoff_20261110.md#pre-10-pair-preparation--2026-11-17)
records 239 passing scientific consumer controls on MolSysMT `63c22117`
and 87 passing release-tool controls. The local strict
gate now verifies both installed SHA-256 values per attempt-qualified matrix
cell. MolSysMT corrected the `.tar.bz2` rejection in its promotion checker at
`7eb24c4f` and received the source manifest digest. Exact source, installed
artifacts and human exits retain their own evidence. Candidate selection,
new hosted matrices and publication remain paused.

**Current #344 working follow-up — 2026-11-17:** the
[receipt](moving_capture_followup_receiving_20261117.json) preserves source
run `44118070148` as failed (4,747 Python cases, 25 notebooks and eight core
entries pass). The revised adversarial setup receives genuinely held science
before Save; complete earlier native `1035` passes. The apparent missing popup
draw in three expanded diagnostics is caused by the observer corrupting the
classic harness's embedded bootstrap; the matched startup probe receives the
module-script filter, and the maintained owner now checks inspector availability.
Ordinary `1039` nevertheless reproduces the 30-second moving-popup opening
timeout. Passive `1040` instead reaches a healthy five-second capture deadline;
the causes remain unestablished. Native `1041` measures 23 redundant playback
receipts; working coalescing preserves all changing fields and stop/restart.
`1042` passes 495 JS cases, types and normal builds. It and focused `1043` /
`1044` are interrupted by global swap with all owned processes retired.
The smaller native `1046` scope then passes with 35 feedback receipts and
zero duplicates. Ordinary actual-Jupyter `1047` passes the complete workflow,
including both moving popup saves. Native `1048` passes box and moving-state
capture, then reaches the lifecycle suite deadline. Isolated `1050` passes
that complete entry at 8 CPU / 4 GiB with its 240-second limit unchanged.
The reviewed changes are on main in `d8c10784`, with the single
[covering Linux source check](https://github.com/uibcdf/molsysviewer/actions/runs/44176403184)
now terminal. Python passes 4,747 cases with 42 skips and no failures or
errors. All 25 notebooks pass. Eleven core entries pass, including moving
capture, lifecycle and popup bootstrap. Entry 12, `studio-list-workflows`,
reaches its 180-second suite limit. Two instrumented Jupyter executions pass all
eight moving captures. The moving popup takes 20.80 and 16.16 seconds from
the driver's readiness wait. The first run shows two costly native frame
updates before reveal; the second shows that one update can take 10.06
seconds. The proposed omission branch does not execute in the second
run, so no optimization is adopted. Review the historical timeouts
separately. See the [startup timings](pending_bugs/jupyter_moving_popup_capture_deadline.md#popup-startup-timing-on-the-reviewed-source).
Private custody preserves the earlier 188 files under manifest `edb2754e…`;
the resumed outcomes add 68 files under `f586fc7b…`. Counters and the
publication pause remain unchanged.

**Current capture-source follow-up — 2026-11-17:** published source `c08d4990`
has one [full Linux recovery](https://github.com/uibcdf/molsysviewer/actions/runs/44031725024)
that failed against MolSysMT `4b0b1f8a`: 4,743 Python cases and all 25 notebooks
pass, but core entry four's first sphere pick is clipped by its fixture camera.
[#402](archive/mirror_picking_fixture_camera_clipping.md) owns that
reproduced receiving defect; three core entries complete. Its camera-depth
and physical-pixel corrections now pass the complete canonical mirror;
the [receipt](mirror_camera_clipping_receiving_20261117.json) retains both
causal controls and original failures. The reviewed batch is published in
`0ea58be0`; its single [full Linux recovery](https://github.com/uibcdf/molsysviewer/actions/runs/44118070148)
finishes failed: 4,747 Python cases, all 25 notebooks and eight core entries,
including that mirror, pass. Entry nine saves successfully but fails its
adversarial hold precondition. #344 now receives a genuinely pending query
before Save; focused primary control `1033` passes. Complete receiving is
still required. The
[receipt](live_capture_preparation_receiving_20261117.json) records the two
guarded production fixes. Every loader disables the native preset's hidden unit-cell
allocation while retaining the managed box and cell data. Capture preparation
preserves an already evaluated current dynamic region; missing/pending science,
edit invalidation and fresh native draws remain mandatory. Both defects have
native failing controls. All 495 JS cases, types/builds, complete box/lifecycle
entries and the full actual-Jupyter work-file guard pass in their explicit
resource scopes; the latter passes all eight moving cases at 4 CPU / 4 GiB.
Movie passes separately. #344 stays open: `1017` times out opening the moving
popup at 30 seconds, without retained original popup state. The maintained
receiver now captures that state before cleanup; the next pass does not
explain the timeout. Diagnostics `1029`/`1034`/`1036` later cannot record a
popup draw because the expanded observation hook corrupts the classic harness
script. The causal `1037`/`1038` startup pair receives the module-script filter;
the current ordinary actual-Jupyter guard is being received again. Complete
native `1035` passes all seven saves and annotation presentation before the
final shared helper/hook refinement. The scoped offline checks pass 570 cases with three
unselected opt-in host tests; their actual-host evidence stays separate.
Retain the corrected complete mirror and the failed recovery; retain
existing native scientific hosts separately. Later evidence-only commits do not
change the run's tested SHA. No
candidate/publication or original 46-outcome counter advances.

**Current camera/IPC follow-up — 2026-11-17:** the
[receipt](camera_peer_and_ipc_receiving_20261117.json) owns this new batch.
Source run `43823224361` on `303c9152` / MolSysMT `4b0b1f8a` is terminal
failed: all three Python hosts pass, Linux core stops at DataCard entry 35,
and one of 25 notebooks fails before any cell at a native occupied TCP bind.
Seven original ZIPs are independently hash-verified. #400 now fixes the
unchanged-viewpoint camera reset echo, preserving endpoint-local bounds and
full snapshots. All 495 JS cases/types/builds, complete canonical plot and
bidirectional scientific mirror pass. #394 qualifies actual keyboard focus;
#401 selects temporary absolute IPC endpoints and passes all 25 unchanged
notebooks plus 81 source-workflow/ecosystem guards. These are source closures,
not a replacement full gate.

Actual-Jupyter Movie also passes, but the complete work-file guard in `1004`
fails the final moving Studio-popup session at its original ten-second
deadline. [#344](pending_bugs/jupyter_moving_popup_capture_deadline.md) retains
the late successful native response and pending queue/draw/transport diagnosis.
Next resolve that bounded boundary, then run one applicable covering source
checkpoint. Do not repeat already-received native Windows/macOS scientific
jobs without a changed boundary. #354's historical cause, installed/final
qualification and postponed human review remain separate; #294 follow-up
remains postponed. Final reciprocal >=1.0 floors are agreed with MolSysMT but
await one coherent candidate-identity/manifests/recipe/guard batch before
freezing. Counters stay **41/46 source-delivered, 1/46 final accepted**.

**Current Mol* closeout — 2026-11-15:** source checkpoint
[43748320908](https://github.com/uibcdf/molsysviewer/actions/runs/43748320908)
receives `3aff1d48` / published MT `bc5a9297` on all three Python 3.14
hosts, now all successful, with all 63 Linux core entries and 25 notebooks
received. Native JUnit preserves 4,764 Linux, 4,733 macOS and 4,737 Windows
passes with zero failures/errors and explicit skips; all six original ZIPs
match GitHub hashes.
Previous `43743095366` fails one stale literal `ipykernel` expectation per
host. The corrected floor guard passes 549 selected checks. It is one source-only
dispatch, without candidate version/tag assignment. The
[three-block receipt](molstar_closeout_three_blocks_20261115.json) retains
earlier terminal failure `43698930436`: 4,760 Python cases, 25 notebooks and 53 core
entries pass, including #397. #391's corrected timer-based bootstrap and real
hidden/revealed molecular export pass the complete plot guard. #396 reproduces
independently on ipykernel 7.3.0; original 7.4.0 bytes pass 30 native cycles
and the complete actual Movie pytest with ten edit/seeks. Component notebook
recipes now require >=7.4.0. MolSysSuite #200 owns legacy-prefix adoption;
that shared prefix is unchanged. Exact installed pair,
large-system rendering and applicable human exits remain pending; #763/#766 now
have bounded independent source/data receiving below. Follow the
[decision packet](molstar_closeout_decisions_20261115.md).
Kernel-only `919` and actual-TcTIM `923` demonstrate the controlled
7.3.0 initial-execute stall; normal current-source `928` receives 3,983 atoms
and a new draw in 10.79 seconds on original 7.4.0 without timing barriers.
Diego accepts the technical >=7.4.0 notebook resolution and MolSysMT closes
#615 in `5afa582f8`; the lead #384 report is archived. D5.4 advances source
outcomes once to **40/46 (87.0%)**, with **1/46 final acceptance unchanged**.
Historical exact cause and final installed/candidate receiving remain separate.
The complete core gate also receives and closes source reports #244/#391/
#395/#397; each archived record names its durable guard and original failures.
#396 now also closes after the current-source actual-Jupyter guard 933
passes ten edit/seeks and all eight phases. #388 closes after its unchanged
single-click selection/marker sequence passes the complete current core gate;
the original click event sequence remains unknown. #354, exact artifacts and
postponed human exits remain separately tracked.
Consolidation on 2026-11-16 receives #314/#316/#317/#318/#322/#323/#324
against the original three-host JUnit ZIPs and complete plot entry; these
delivered source fixes now close without changing the original counters.
#321's earlier zero-reference-bounds observation and #325/#305 keep their
separate dispositions. #354 diagnostic 937 is interrupted by global swap
activity before its pre-save receipt, with all 26 owned processes retired;
it earns no pass and is not relaunched under that pressure.
The [four-observation follow-up](residual_four_issues_receiving_20261116.json)
now isolates a concrete same-frame playback-metadata dismissal under #305 and
receives its correction with real pentalanine. #321 adds atomic current-SVG
observation, #325 adds a native revised-label pending-read control, and a
bounded hosted checkpoint selects those owners plus #354's existing one-cycle
receiver. Its first run `43786553755` fails preparation: the audit rejects a
later installation, the prolonged command uses unavailable xdist, and the
Jupyter consumer runs after its harness build was skipped. Its six stopped
roundtrips pass before an unclassified error; the retained final Studio phase
is stale. [#399](archive/focused_source_diagnostic_preparation.md) corrects
prerequisites and preserves safe actionable preparation diagnostics before
another dispatch. Successor `43790196548` passes the audit, then the unchanged
installed Rust validator rejects its editable distribution. Prepare the source
extension first and finish with a non-editable installation before the audit;
retain the native validator. No focused browser or prolonged-cycle pass is inferred.
MolSysMT publishes #763/#766 in `b8c798474`: 114 independent scientific source
guards pass, then two public complete-file Viewer loads preserve all 53,592
3WU2 and 98,986 5XNL atoms, identities, coordinates and canonical bonds.
Rendering, installed and candidate qualification remain separate. Local
resource interruptions stay uncredited; no counter or publication decision changes.
Bounded run `43791283994` now passes the corrected installation/native checks,
491 JS cases, TypeScript, context-menu and actual-Jupyter six stopped/eight
moving captures. Controls then fails a new receiving-only FPS selector absent
in compact; its corrected complete local entry and the scientific mirror pass
in `959`. Plot fails local exported-HTML startup at 4 CPU before numerics,
then passes all 15 Decimal controls and retired/current SVG receiving in fresh
8-CPU control `960`; both outcomes remain separate. MolSysMT #767 fixes the
owner launcher's absent global Node path in `4b0b1f8a`; independent `961`
passes 94 controls with an explicit real Node 22.23.4 probe. The next bounded
checkpoint pins that receiver and independently receives all four browser
owners; it is prepared, not passed. Original counters/publication stay unchanged.
The dated receiving entries below retain their original inputs and outcomes.

**Current residual closeout — 2026-11-16:** source `b8461576` closes
#305/#321/#325 and the received primary-capture race under #344. The original
counter stays 41/46 delivered and 1/46 finally accepted. Current owner `4b0b1f8a`
now passes thirty complete cycles in one kernel, with observed Python
`4999 -> 0 -> 1` before each save, both popups, independent recovery, active
playback and native retirement; #354 retains its unknown historical cause.
The source composition uses isolated actual ipykernel 7.4.0; the unchanged
legacy launcher metadata is not an environment upgrade. Original plain-Jupyter
debugger-baseline page errors remain explicitly recorded. #400 owns the
separate multi-canvas HTML startup. Covering source run `43816742412` fails
one identical whole-workflow pytest inventory check per host. #399's missing
fifth-command inventory/rerun override is corrected; all 518 scoped checks
pass. Replacement full source checkpoint `43823224361` is in progress.
See the [exact receiving and custody record](residual_four_issues_receiving_20261116.json).
No candidate, installed, human or publication acceptance is inferred.

**Earlier residual checkpoint — 2026-11-16:** `43796373853` on `e3fefadc`
and published MT `4b0b1f8a` is a failed overall diagnostic, with complete
context-menu, controls and scientific-mirror entries successful. Their causal
corrections source-close #305/#325; C4 advances the original source counter
once to **41/46 (89.1%)**, with **1/46 final acceptance unchanged**. The original
old event orders remain unproved. The owner 5,000-structure cycle passes its
Python pre-save assertion, both popups, recovery and ten active seconds on
Node 22.23.5 / ipykernel 7.4.0; aliases in the original ZIP are one cycle, not
duplicates to count. Plot fails cold exported-HTML initialization before
numerics; independent actual-Jupyter work-file receiving passes six stopped
and one moving capture, then fails its second default Python session capture.
The original safe receipt lacks the underlying Python error, so do not assign
that failure to a provider or erase the previous complete passing scope.
The [receipt](residual_four_issues_receiving_20261116.json) preserves original
ZIP hashes, actual kernel/provider versions and separate remaining exits.

**Complete Linux recovery after #394 — 2026-11-14:**
[43678661843](https://github.com/uibcdf/molsysviewer/actions/runs/43678661843)
on `a8fc5273b6aa274cb5fc343b79ddf613b3458a54`, retaining scientific source
`aee7aa65` and pandas 3.1.0, ends in failure. Python passes 4,744 cases with 42
explicit skips and all 25 notebooks execute. The outer runner kills scientific
mirror entry 4/63 at 300 seconds, after camera/motion and native-picking
milestones; the three preceding entries pass. [#244 is reopened](archive/scientific_mirror_aggregate_budget_recurrence.md).
No DataCard/plot/Movie assertion is reached in this run. Original ZIPs match
GitHub hashes. Prior Windows/macOS evidence stays on `ad470cdf`; no current
complete-core, installed or three-platform candidate acceptance is inferred.

**Current complete source checkpoint — 2026-11-14:**
[43662871581](https://github.com/uibcdf/molsysviewer/actions/runs/43662871581)
on `ad470cdf07a6c8746b909010e9d5f9caaaa85258` is terminal failure: all three
Python hosts and 25 Linux notebooks pass, while core entry 35/63 fails at the
DataCard slider after Trusted Types popup refusal. The preceding 34 core
entries pass; plot/Movie entries are not reached. Six original ZIPs match
GitHub hashes. Windows/macOS jobs pass; native/optional skips stay explicit.
[#394's receiving correction](archive/datacard_applied_frame_receiving.md)
now passes the full native card entry in `869`, including real concurrent
layout and actual applied trajectory publication, without a runtime/deadline
change. The [receipt](datacard_applied_receiving_20261114.json) keeps the exact
source, counterexample and causal limits. Complete current core and #391's
older static-bootstrap diagnosis remain open. The recovery above retains its
later exact input; source closure has not qualified that pending run.
Installed/candidate/publication decisions stay separate. The [followup](molstar_qualification_followup_20261114.json) retains
original platform evidence without combining successful prefixes/suffixes.

**Owner receiver #754 independently received — 2026-11-14:**
[72 tests](receiver_754_independent_receiving_20261114.json) pass against the
committed `c4fa8552` receiver over unchanged scientific/native bytes. They
include thirteen nested Node controls, two actual plain-Jupyter profiles and
six explicitly synthetic controller-identity cases. Errors, markers, exact
cell/request/socket association, bounds/redaction and before-binding failure
are received. Molecular libraries remain unloaded in those plain kernels;
these controls do not explain the original #354/#384/#615 failures. A subsequent
one-cycle molecular check (`871`) is resource-interrupted: global swap-out is
46,870,528 bytes in about five seconds, with 14.39 GiB globally available and
no own cgroup OOM. All 26 owned processes retire. Its later closed-browser
error is not a product failure; zero complete cycles are credited to that
attempt. After a fresh resource assessment, `873` passes the unchanged molecular
guard on `a8fc5273`: one complete cycle, both popups, the independent Python
pre-save assertion, recovery, active playback and native retirement. It takes
94.89 seconds under 8 CPU/4 GiB, keeps 9,979 selected inputs unchanged and retires
all 27 owned processes; minimum sampled global availability is 14.67 GiB and
there is no resource stop. This receives the committed diagnostics with real
molecular work; original #354/#615 causes and longer/final acceptance remain
separate. MolSysMT's checkout is unchanged.

**Movie keyboard authoring — 2026-11-14:**
[#393](archive/movie_authoring_keyboard_and_key_actions.md) is source-resolved:
one keyboard tab stop, labelled content, local arrow/Home/End navigation and
distinct full-time saved-key actions pass in the primary and both popups.
The complete native authoring/export guard and all 491 JS cases pass. The
[receipt](movie_authoring_keyboard_receiving_20261114.json) preserves its
causal old-runtime failure and exact inputs. Full M2 host/accessibility,
installed and postponed human acceptance remain open; original progress stays
39/46. The failed source checkpoints did not reach Movie's complete browser
scope; the latest complete Linux recovery also stops before Movie.

**Initial-canvas audit — 2026-11-14:** [#384](archive/initial_jupyter_canvas_timeout_audit.md)
leads the #615 investigation and source-resolves the independent
[#392 source-request lock defect](archive/runtime_source_replies_require_scene_lock.md).
Five causal and 38 affected Python cases pass, as do two fresh-kernel
normal/contended startup controls with verified handler/native bytes and
actual connector-thread identity. The [receipt](initial_canvas_audit_receiving_20261114.json)
preserves original failures and corrected receiving observers. Its new hosted
followup verifies all five #392 controls on each of the three Python 3.14
hosts in `43662871581`, without omissions; that full run fails later in a
separate browser guard. The historical timeout remains unexplained and actual
cold-kernel controls keep their earlier source. Original progress remains 39/46.

**Current Mol* checkpoint — 2026-11-14:** source `eae57346` receives the
matched native picking repair (#389), public symmetry reader (#390) and
complete controls/mirror partition (#244); all three source defects are
closed with registered guards. The exact-runtime automated Wayland/Qt/NVIDIA
capture profile `824` passes. The canonical thirty-cycle source campaign keeps
its earlier input identity. One complete three-platform source checkpoint
`43646263694` is terminal failure: 53 complete core entries pass, then the
plot fixture reads a consumed reply list. All three Python source hosts and
25 notebooks pass; the complete 63-entry core gate remains open.
Original terminal evidence is retained. #391's request-scoped widget observer
receives the complete plot entry in profile `836`, including genuine Python
authority, source/popups/static navigation and 15 numeric precision controls.
Profile `837` then receives all nine complete Movie entries in one invocation,
including Studio, PNG/MP4/WebM, composition, offline/iframe and the scientific
story/session. All inputs stay unchanged and all 68 owned processes retire.
Receive a complete current core gate before claiming that acceptance.
One full Linux source recovery [43654425383](https://github.com/uibcdf/molsysviewer/actions/runs/43654425383)
is dispatched on `2947c2fd` with unchanged scientific provider `aee7aa65`,
pandas 3.1.0, all 63 core entries and 25 notebooks. It is now terminal failure:
4,732 Python passes, 42 explicit skips and all 25 notebooks are retained; entry
54 passes the corrected inspector but times out in the independent static-page
bootstrap. The original console/boot state is unavailable, so its cause is
unknown. The [terminal receipt](source_core_terminal_receiving_20261114.json)
retains original logs and both hash-verified artifact ZIPs. No duplicate run
was dispatched and complete current core acceptance remains open.
The [static diagnostic receiving](static_bootstrap_diagnostic_receiving_20261114.json)
now passes the complete plot entry and real unavailable-runtime control in
`860`. It records native errors/root state before page retirement, retains the
30-second deadline and does not assign a cause to the older hosted timeout.
Prior Windows/macOS Python evidence remains on `eae57346`; this is source
recovery without candidate versions, tags, packages or installed qualification.
#388's original event sequence retains its causal limit;
#369/#372, installed candidate and postponed human exits remain separate.
The [current receipt](molstar_qualification_followup_20261114.json) and
[#372 plan](pending_proposals/qualify_molstar_5_13_1_pre_1_0.md) own the detail.

**Prolonged receiving closeout — 2026-11-14:**
[#364 provenance](archive/nested_jupyter_receiving_provenance.md) receives owner
integration, actual inner-source guards and bounded historical corrections.
[#356 retirement](archive/retired_notebook_molecular_data.md) receives its
current actual-Jupyter release guard after the two evidenced retainer fixes.
[#354](pending_bugs/recovered_canvas_initial_structure_observation.md) stays
partial: the exact original notebook fails its Python frame assertion before
save/recovery, not a recovered frontend's frame wait. MolSysMT #754 owns the
receiver's missing Python-error/owner diagnostics. The
owner now publishes that correction in `c4fa8552e9696ee225dd9abd51be4e2e441228c4`
and has closed #754. The independent 72-case receiving above now consumes
that frozen committed receiver; it does not establish a cause for #354/#615.
The
[closeout receipt](prolonged_receiving_closeout_20261114.json) preserves that
correction, the unchanged thirty-cycle source scope and outstanding E2 exits.

**D6.7 source delivery — 2026-11-14:** all 361 structural-observable expert/
panel cases and six actual-Jupyter contact cutoff decisions pass on the
declared scientific/native source with current copied support. The
[receipt](structural_observables_receiving_20261114.json) retains units, axes,
native budgets, true threshold boundaries, actual inner imports, known host
error fingerprints and the initial observation-wrapper setup failure.
Coordinates, chemistry and scene remain unchanged. Original outcome delivery
is now 39/46 (84.8%); final applicable acceptance stays 1/46. Contact source
receiving is no longer pending implementation; installed/hosted/manual exits
remain separate.

**Current delivery objective — 2026-11-12:** follow the
[documentation-review handoff](path_to_1_0.md#documentation-review-handoff).
Finish Movie, scientific integration, integrated/prolonged receiving, complete
documentation and the applicable source/installed/manual acceptance before
asking the maintainer for the final documentary review. The existing ledger
owns detailed IDs and evidence; no new percentage, publication authorization
or resumption of postponed human tests follows from this objective.

**Additional pre-1.0 requirement — 2026-11-12:**
[#369's Mol* integration review](pending_proposals/pre_1_0_molstar_integration_review.md)
must compare the resolved dependency, latest published release and upstream
development, assess whether native capabilities are used appropriately and
record concrete adoption/defer/reject decisions. It can proceed alongside
Movie/scientific work, before architecture/candidate freeze and the final
documentation handoff. Opening it does not upgrade the dependency or change
the original 46-outcome counter; #115's timing needs an explicit decision if
the review recommends changing it.

Its [baseline inventory](molstar_integration_review_baselines_20261112.json)
now freezes the received Movie head, original installed 5.4.1, freshly verified
npm 5.13.1 and refreshed upstream v6 development. The compiler-based inventory
finds 220 declarations across 30 importing files and 77 module paths; byte
comparisons are not compatibility receiving. The
[technical assessment](molstar_integration_review_20261112.md) now supplies the
eight-area matrix and measured type, lifecycle, font-allocation and physical
WebGL controls. #370 corrects the implicit build-source override with a
three-route regression; #371 aligns the real project's standard-library
declarations without changing emitted syntax. The maintainer explicitly advances controlled 5.13.1 qualification before
freeze under [#372](pending_proposals/qualify_molstar_5_13_1_pre_1_0.md).
#115 retains later v6/evolution work. #369 stays open through adopted
qualification. The timing decision is not runtime or installed acceptance.

The [current migration receipt](molstar_5_13_1_qualification_receiving_20261113.json)
records exact 5.13.1 working sources, 491 current units and separately scoped native
receiving. [#378](archive/popup_pending_capture_close.md) receives exact owner
retirement and the complete pending-capture lifecycle in canonical native run
`725`. [#379](archive/panel_only_native_loop.md) now also preserves the stopped
panel loop through PNG export. [#380](archive/detached_studio_png_uses_empty_canvas.md)
routes detached PNG to its associated primary/canvas-popup renderer with
requester-only delivery, cancel/late-reply recovery and closed-origin refusal.
[#382](archive/native_image_asset_readiness.md) receives actual SMAA lookup
uploads before PNG/Movie rendering, including rejection of 1 x 1 placeholders.
Current native `762` passes all PNG/owner controls with exact decoded reference
pixels; `763` passes the complete panel/addon and Movie export/cancellation
regressions. `761` receives project/builds and all 490 units. Original failures,
the independent native first-use control and private evidence remain preserved.
The single [full source checkpoint](molstar_source_checkpoint_20261113.json)
was dispatched as run [43513962722](https://github.com/uibcdf/molsysviewer/actions/runs/43513962722)
on published source `6e13bd26`, with exact MolSysMT `aee7aa65` and all three
Python 3.14 platforms. All three jobs fail the Python step: Linux/macOS have
five failures each; Windows has eighteen. The four original artifact ZIPs
match GitHub's sizes and SHA-256. Five shared guard/example synchronization
faults are diagnosed; Windows also exposes twelve UTF-8 decoding failures
(reopened #169) and a native WebM encoder failure (#385, unknown in that artifact).
The corrected focused scope passes 860 cases with four explicitly unselected
live-host skips in `771`. Actual Jupyter `772` executes the documented live
cell and completes six stopped/strong restores, four Studio captures and six
moving cases, then the supervisor retires our processes after global swap
activity exceeds its conservative bound. Its whole-profile result remains
incomplete; no OOM, owned survivor or resource-usage limit violation occurs.
Once measured swap activity returns to zero, full actual-Jupyter `774`
completes all eight moving cases plus every stopped/strong restore and
Studio/cancellation/expiry control with unchanged inputs and clean cleanup.
The original `772` resource interruption remains recorded independently.
The single bounded Windows encoder diagnostic
[43521107544](https://github.com/uibcdf/molsysviewer/actions/runs/43521107544)
uses published `26f935f0` and the unchanged exact provider and recovers
native stderr before another full matrix. This encoder-only run is not full
source qualification; the failed original checkpoint remains failed.
The diagnostic reproduces one failure / 23 passes: FFmpeg 9.0.2 on Windows
does not provide `libvpx-vp9`. The inspected native distribution recipe
confirms that exclusion. Following the instruction to proceed, #385 now
implements a documented `codec="auto"|"h264"|"vp9"|"av1"` policy shared
by Python and Studio. Auto prefers VP9 then AV1 for WebM; an explicit choice
never substitutes another codec. Bounded native inspection records the exact
executable and policy. The [codec receipt](movie_codec_receiving_20261113.json)
retains 776 final Python passes, 491 JS passes, complete native Studio AV1
and existing Movie/popup regressions. Native Windows fallback is now received;
the complete source/platform/core checkpoint remains pending. The compatible keyword-only
extension and its one new digester are explicitly reviewed in F1's baselines.
Current actual-Jupyter `793` passes all eight Movie scenarios on published
`def5f417`, with unchanged inputs and clean owned-process retirement. The
single full source checkpoint
[43553954846](https://github.com/uibcdf/molsysviewer/actions/runs/43553954846)
uses that same commit and MolSysMT `aee7aa65`; all three Python 3.14 hosts
finish with failed Python steps. The [terminal recovery receipt](source_checkpoint_recovery_20261114.json)
verifies all seven original ZIPs. All 61 codec/export cases pass on every
host, and all twelve former Unicode failures pass on native Windows:
#385/#169 are source-resolved. The complete run remains failed because of
#386's stale command count and Windows documentation path identity; Linux
core/notebooks were not reached. Its notebook-log artifact contains 27
tracked historical files, not evidence of current notebook execution.
The guard and actual-producer artifact repairs pass 89 affected cases;
neighboring routes pass 620 and final new-record link/reporting checks pass
451 after completing the receipt and archive index. One new complete source
checkpoint follows the reviewed integration. No
renderer, scientific algorithm, media quality or deadline changed.
The correction is published as `22b51f89`; its single complete source run
[43616029893](https://github.com/uibcdf/molsysviewer/actions/runs/43616029893)
uses the same frozen MolSysMT provider. Terminal receiving passes 4,724
Python cases on Linux, 4,693 on macOS and 4,697 on Windows, plus all 25
Linux notebooks. All six original ZIPs match GitHub sizes/hashes; the repaired
notebook uploader correctly emits no stale failure artifact. This closes
#386 in source. The overall run remains failed: #244 recurs as the aggregate
300-second controls/scientific-mirror budget. Keep that failure independent
of the passing Python/notebook and encoder boundaries.

The [current followup](molstar_qualification_followup_20261114.json) records
the two mandatory owners with unchanged 300-second budgets, all original
scientific-helper assertions/deadlines and added phase timings. Native `802`
receives both complete entries without overrides, unchanged inputs or cleanup
errors. Build/535 Python guards and Ruff pass in `801`. The full canonical
62-suite core lane and canonical-owner prolonged Jupyter controls remain
required. #369/#372 and installed/human exits are not closed by this pair.
Local full-core `804` receives the first three suites before a global PSI
safety interruption during Studio; all owned processes retire. The receipt
retains that partial result and directs full-core receiving to hosted CI.
This is neither a complete pass nor an established product assertion failure.

Current `a72c92ba` now passes the canonical Jupyter host baseline, one-cycle
pilot and all thirty molecular cycles in `809`, with 31 actual-import
snapshots, retired native buffers, a retained independent witness and clean
owned teardown. The followup preserves copied-source/cached-version scope
and the original host debugger fingerprint. Hosted `43621650307` passes
4,726/4,695/4,699 native Python cases and all 25 notebooks, but full core
encounters the distinct [#388 click boundary](archive/hosted_shape_click_selection_timeout.md).
Local passive receiving `813` passes; that non-reproduction is not a causal
fix. Subsequent bounded diagnostic `43626475247` receives context-menu and
both complete mirror owners. Full Linux `43627876434` passes fifteen entries
before #390's stale private cell reader; `822` receives its source correction
and #389's independent native readiness control. #244 is closed by its paired
local/hosted receiving. Follow the current checkpoint above rather than
repeating either historical campaign. Installed/candidate and older causal
dispositions remain.


Local full-core `775` completes context-menu and part of controls/popup
receiving before global swap activity triggers clean resource retirement.
Only one of 61 complete suites is received in that attempt. Preserve it as
interrupted, not passing or a newly established product failure; postpone
another extensive local run while that pressure recurs. The 61-suite gate
and the next full platform checkpoint remain open.
#379/#380/#382 are closed with their source guards. No publication is authorized.

Actual Jupyter Movie `770` completes all eight authoring/export/session and
cancel/late-reply controls. Its earlier `767` failure is the old field-label
selector, not an attempted encoder operation; #383 corrects the selector and
adds a cross-owner label guard. This is source/actual-host receiving, not
current full-core, platform, installed or postponed human acceptance.

Complete current-runtime browser/host/platform/installed gates remain open;
earlier completed entries retain their recorded runtime identities.
Current real Wayland/NVIDIA Qt receiving and actual-Jupyter controller/buffer
lifecycle pass in `731`/`732`. #381 separates healthy public-default captures
from the fixture's deliberate query delays; complete actual-Jupyter `739`
receives all eight moving cases, with the original `733`/`737` failures retained.
Earlier scoped source checks pass 519 cases in `735`, with the original
`734` temporary-quota failure retained. The receiving record names verified
private custody for the original 56 profiles/preflight rejection and the six
supplementary owner/diagnostic controls, including hash-matched original test
sources and actual kernel/extension origins. Current `766` passes 521 scoped
Python cases, Ruff, indexes and a zero-vulnerability registry audit; `764` is
retained as the old incomplete build-fault fixture. The additional private
PNG tranche preserves all 26 controls, current source/builds and original PNGs
under its independently verified manifest.

The [Studio Movie tranche](movie_studio_receiving_20261112.json) receives the
first Timeline/Preview/Export editor over the shared Python API: typed keys,
explicit review of drafts after Python edits, popup-owned capture and nested
detached-Studio preview/export. Its native bridge, source guards and retained
failures have bounded scope. M2 host/accessibility receiving, M4 portable web
and composition, and the integrated M5 story remain open; follow #320's
active plan. No audit counter, manual pause or publication state changes.

The [actual-notebook Movie receiving](movie_jupyter_receiving_20261112.json)
extends that source scope through Jupyter's real kernel/comm boundary and both
Python/Studio pause directions. #365/#366 protect transient scene admission,
bounded commits, loop-independent completion and actual runtime projection.
Their failed originals, deterministic controls and final media/session checks
remain in the receipt. The next Movie work is full M2 host/accessibility review,
M4 portable web/composition and the integrated M5 story; #320 stays open.

The [first portable Movie receiving](movie_web_receiving_20261112.json)
receives a self-contained offline HTML player through `export_async`, using
the same full recipe and native scene owners after Python closes. Relocated
file and iframe, reverse seek, materials, labels, interaction styles, final
draw, controls and hidden layer members have scoped native receiving. #367
corrects empty colour-layer interpretation in complete Python recipes.
Static regions and supported complete interaction projections are the admitted
profile; the composition receipt below extends overlays. Richer profiles,
M2/M5 and consolidated qualification remain
open. Neither audit counter nor publication/human-pause state changes.

The [Movie composition receiving](movie_composition_receiving_20261112.json)
adds clean plot/legend composition in PNG/MP4 and live overlays in offline HTML,
with scientific context and structure-specific readouts. It receives actual
media pixels, guarded layout/style changes and atomic destinations. Offline
cards reserve playback-control space. Continue #320 with its integrated
scientific story and remaining host/accessibility receiving; current source,
installed, hosted and postponed human scopes stay separate. Both original
audit counters and publication pauses remain unchanged.

The [integrated Movie story](movie_story_receiving_20261112.json) now receives
M5's first source profile: actual Studio editing and preview of a Python plan,
native forward/reverse seeks, PNG/MP4/WebM reference pixels, independent session
recovery and offline HTML seeking/continuous playback. Prepared chemistry,
relaxed geometric candidates, evaluated-empty synthetic separation and an
unevaluated copy are explicit controls. Native geometry, occurrence identities,
measurements, plots and legends agree without modifying molecular data or
recalculating during playback. Continue #320 with the remaining M2
host/accessibility work and complete-story host/installed/hosted/human receiving;
the required #369 review and both original audit counters remain unchanged.

The [capture presentation receipt](moving_capture_presentation_receiving_20261112.json)
receives #344's source recurrence: followers retain coherent prefixes until a
native draw; scientific frame queries survive foreign scene ownership and
revalidate their endpoint after unlock. Complete actual-Jupyter entries `578`
and the stronger `579` pass six stopped/restored and six moving cases, genuine
delayed native replies, cancellation and autonomous expiration without late
writes. Original failures, actual kernel origins and resource limits remain.
The receipt separates covering browser/headless checks from installed, native
Qt, human and hosted acceptance. The original counters remain 38/46 source
and 1/46 final. Continue #320's Studio authoring and portable-web work; receive
MolSysMT #723's metrology before the next comparable prolonged E2 campaign.

The [legacy Movie receipt](movie_legacy_receiving_20261112.json) receives the
admitted version-1 profile through explicit review/acceptance: safe Cartesian
camera paths, rounded intermediate structures, typed visibility and unknown
source provenance. The original reader/playback remain. Headless receiving
passes 828 cases with five explicit skips, canonical JS passes 457 and seven
selected native browser suites pass. The corrected test comm delivers scheduled
messages without another request and retains Python after actual browser loss.
Coherent capture keeps a fresh native draw requested after an incoherent draw.
Module origins and copied support are recorded; original failures/resource
interruptions remain. These are source scopes, not a complete core-lane,
actual-Jupyter/Qt, installed or human qualification.

The full native moving scenario passes once in `564`, then `566` fails its
sixth moving Studio save. Both are retained in the later #344 receiving above;
neither is rewritten as a passing entry. #320 still needs Studio authoring,
portable web and integrated-story
receiving. The 38/46 source and 1/46 final counters are unchanged.

The [Cartesian Movie profile](movie_cartesian_receiving_20261112.json) adds
explicit straight position/target motion with whole-segment admission, while
preserving the default quaternion rule. Source controls and real Mol* primary/
popup preview/session checks pass; the newer receipt above receives bounded
version-1 migration. The rest of #320 remains open. Retain the unexplained first default-preview timeout separately
from the corrected test-observer error and later positive native receiving.
MolSysMT has integrated PR #721 and admitted #723; its last response requests
a bounded metrology proposal for owner review. Avoid parallel implementation
until that handoff is coordinated. The following diagnostics retain their
actual archived scientific-source scope, not current-owner-main qualification.

The [Jupyter memory control](jupyter_memory_host_controls_receiving_20261112.json)
isolates a host-only DOM/event contribution to the active-cell-toolbar extension:
plain notebooks reproduce it without molecular imports. Seven molecular-volume
cycles release retired controllers/coordinate buffers; three complete scientific
cycles with explicit isolated host ablation pass with nearly constant DOM/event
counts. Raw and post-task/CDP heap readings differ; timing and API effects remain
unseparated. JupyterLab 4.6.5 does not remove the observed host growth. Receive
[MolSysMT #723](https://github.com/uibcdf/molsysmt/issues/723)'s metrology/host
controls before the next comparable long campaign. E2/#356 remain partial;
38/46 source delivery and 1/46 final acceptance are unchanged.

The [Jupyter receiver receipt](jupyter_popup_controls_receiving_20261112.json)
reproduces the hidden-controls focus race and receives its correction through
[MolSysMT PR #721](https://github.com/uibcdf/molsysmt/pull/721). Two current-support
guards and 52 affected controls pass separately. [#364](archive/nested_jupyter_receiving_provenance.md)
corrects the outer/inner provider attribution of nested attempts `513`/`515`;
their original outcomes remain. Actual in-kernel origins and frozen inner
scientific/addon/support bytes now identify the corrected thirty-cycle attempt:
all thirty functional cycles pass in 1,749.912 s, with unchanged inputs and full
owned-process retirement. The original browser heap/charged-memory growth is
retained under its original sampling method; the matched-host follow-up above
does not globally requalify its memory acceptance.
Owner integration and final qualification remain separate.

**Earlier receipt scopes below retain their original outcomes:**

The working [component-cache receiving](molstar_component_cache_receiving_20261112.json)
identifies Mol*'s strong BasicData-keyed cache and receives the narrow local
repair with an actual-Jupyter backing-buffer before/after guard. Upstream
already tracks it as `01/B1 = 04/B1`; Diego chose
[local follow-up #363](pending_proposals/molstar_component_cache_upstream_followup.md)
instead of another upstream report. Ten build/refusal controls, 443 JS units,
actual-Jupyter backing-buffer release and the corrected 442-case covering
quality collection pass in their separate recorded scopes. The full thirty-cycle
attempt passes three cycles, then fails the fourth popup's Next/frame wait;
inputs are unchanged and all owned processes retire without a resource stop.
Isolate that E2 observation before another campaign. #356 remains partial;
#344 remains a separate failed combined-capture gate;
no original outcome or final release acceptance is added at this checkpoint.

The [Jupyter/buffer isolation receipt](jupyter_buffer_isolation_receiving_20261111.json)
keeps #344 and #356 open. Capture prefixes pass separately but the complete
entry remains failed. Direct Mol* controls release the native owners while
retaining the input buffer; no retaining path or scaling is established.
Interrupted, unsupported and preflight-refused attempts retain their distinct
outcomes. The only executable change is passive bounded failure diagnostics;
no product correction or original-plan outcome is credited.

The [widget-controller receipt](widget_controller_release_receiving_20261111.json)
receives the partial #356 correction: closing outputs retire their owned popup
methods, resize resources and target. The actual-notebook regression checks
collection of the controller/native model and preserves an independently drawn
witness. The coordinate backing buffer still needs an owner/disposition; #356
and E2 remain open. The expanded capture entry fails in two distinct scopes;
[#344 was reopened](archive/jupyter_capture_receiving_recurrence.md), with
the original prefixes/deadlines preserved. The newer capture-presentation
receipt above receives that source recurrence through complete Jupyter entries.
#362 separately repairs two stale unit fixtures without
changing the production state handler. Follow the ledger for the remaining
Jupyter reliability and integrated receiving.

Curated molecular representation parameters now have ordinary ArgDigest owners
and pre-mutation semantic checks across Whole, regions and delegated styles.
The [representation receipt](curated_representation_receiving_20261111.json)
separates 99 focused cases, 1,649 affected regression cases and real native
popup/session/media receiving. #357 closes this source contract; #361 qualifies
the camera guard's setup through the production snapshot authority, without a
product camera change. The original failures remain retained. Current PyUnitWizard
is editable 0.29.4; the shared prefix has unrelated dependency conflicts and is
not an installed-package qualification environment. Resume the current ledger's
Jupyter reliability work before the prolonged-use gate; no new original-plan
outcome or final release gate is credited by this correction.

The [H5MSM default-transition receipt](h5msm_default_receiving_20261111.json)
receives public-default 1.0 session save/reopen on MolSysMT `aee7aa65`, with
the unchanged qualified ABI3 backend. The ordinary Viewer writer delegates
without a format override; named science/scene and stored mechanics survive.
Retained prior-writer fixtures and the earlier default-0.5 provider remain
separate controls. #615's owner instrumentation is received in `7b7cbc2f1`;
the original timeout remains unexplained and active, as the
[handoff](molsysmt_pre_1_0_handoff_20261110.md) records. These are source scopes;
the coordinated 1.0 producer/build is not frozen or qualified.

Experimental `review_rebase_async()` observes a coherent primary-canvas
camera/frame and supported RGB background/ambient/primary-light intensities.
Explicit acceptance preserves tracks and uses one private per-view ticket;
failed captures preserve existing work, and stale molecular/closed owners
release their retained observation. Captured environment constants replay
alongside tracks and survive sessions, retaining declared intent separately.
The [observation receipt](movie_observation_receiving_20261111.json) separates
protocol, compiler, native/media and wider receiving. #360 corrects the typed
Movie screenshot task-manager call. Reviewed version-2 imports now follow
the explicit target/frame correspondence route described below.

Experimental `review_import()`/`apply_import(review)` adopt a prepared
destination baseline without editing the scene or scientific data. Explicit
domain/tag maps resolve substitutions; new-to-old frame maps reject missing
or ambiguous referenced frames. Region identity also checks its molecular
definition/dependency closure because UIDs are local to a View. One private
ticket prevents edited/foreign/stale acceptance; compact provenance survives
edits, sessions and media. The [import receipt](movie_import_receiving_20261111.json)
separates headless, compiler, native/media and wider source receiving. Legacy
migration, richer renderer recipes, Studio authoring and portable web remain
open under #320; no candidate/public artifact is qualified here.

Experimental `review_rebase()`/`rebase(review)` preserve all tracks and keys
while reviewing/accepting a current Python-scene baseline. Live Movie operations
now check the untracked serialized scene before sending commands. The
[rebase receipt](movie_rebase_receiving_20261111.json) keeps API, conflict,
native/media and wider receiving separate. #359 corrects layer reversal by
composing final member visibility from baseline intent and layer/member tracks;
ordinary layer APIs are unchanged. Supported live environment/rebase and
explicit version-2 remapping are described above; richer renderer catalogues
remain open.

Experimental `capture_baseline_async()` starts an empty Movie recipe from an
acknowledged live camera/structure. `reset_async()` restores the recorded scene
before zero-time keys, with stopped motion and one object-Undo step. The
[baseline receipt](movie_baseline_receiving_20261111.json) separates protocol,
native popup/session/media and broader receiving. #358 corrects saved region
priority on creation/style messages during all state restores. Explicit target
remapping and broader native renderer catalogues remain open.

The [bounded Movie appearance catalogue](movie_timeline_design.md#received-appearance-catalogue)
now adds uniform colour/alpha, simple representations, annotation text and
declared background/lighting to the same evaluator, preview and media route.
The [appearance receipt](movie_appearance_receiving_20261110.json) keeps native
stable-node/order, popup, session, numerical and video evidence separate.
Final directed receiving passes 546 Python cases and 28 JavaScript cases;
native region boundary geometry and adjacent region lifecycle receiving pass.
Richer recipes, Studio and web remain open.

The first [version-2 Movie media route](movie_timeline_design.md) adds
experimental `export_async()` for MP4/H.264, WebM/VP9 and PNG/manifest ZIP,
using the existing camera/structure/visibility evaluator and coherent draw
owner. The [receiving record](movie_export_receiving_20261110.json) separates
actual encoder, molecular-browser, cancellation and API checks. Export streams
one frame at a time, records explicit render/encoder settings and publishes
atomically. This is an initial M4 slice: richer appearance recipes,
full baseline/rebase behavior, Studio authoring, composited overlays and portable
interactive web playback still belong to #320. Native/installed/human receiving
and both 1.0 publications remain separate and pending.

The [H5MSM 1.0 receipt](molsysmt_h5msm10_receiving_20261110.json) receives
MolSysMT `8d05bc33` against MolSysViewer runtime `a6a3a309`: prior-writer 0.5
sessions and equivalent 1.0 sessions preserve scene/science; selective native
coordinate invalidation survives explicit View synchronization and resaving.
All 47 applicable session/projection cases pass. Default writing remains 0.5;
stored mechanics can be read from 1.0, while default session save safely
refuses those data. Installed, browser and default-transition qualification
remain separate, as detailed in the [handoff](molsysmt_pre_1_0_handoff_20261110.md).

The [physical-model receipt](molsysmt_physical_recipe_receiving_20261110.json)
and [construction receipt](molsysmt_construction_receiving_20261110.json)
record D5.2 / D6.5 in owner-integrated contributions #696 / #699. Viewer
`677f2330` integrates C3 host receiving and the version-1 Movie value fix (#355),
and retains native result-window disposal (#351), the additional
reviewed public API snapshot F1 (#350), B4's figure context and corrected
benchmark statistics (#353). The active #315 dashboard owns the
current original-outcome counter and separates source delivery from final
acceptance. The received owner base `5f241cfa` contains #687/#691/#696/#699 and
the unchanged qualified #690 backend;
#688 is closed. Native #695/#697 are owner-closed; #666 exact-cutoff semantics
remain owner work. B4's [exact-source receipt](figure_observation_receiving_20261110.json)
separates its core/producer and live-host scopes, with producer PR #702 owner-integrated. E2's
[scale anchors pass](performance/robustness_scale_receiving_20261110.md);
Fifteen active cycles pass before a shared-pressure stop; the thirty-cycle
gate remains open. Diagnose [retained logical data #356](archive/retired_notebook_molecular_data.md)
with the reduced single-structure reproducer. The matched array-native and
widget cleanup controls preserve the Jupyter-only observation in those cases.
Trace the actual notebook/widget ownership before repeating the full gate.
Retain the separate recovered-frame observation
[#354](pending_bugs/recovered_canvas_initial_structure_observation.md),
receiver PR #706 and the explicit Jupyter server-preparation limit under
MolSysMT #705. This does not resolve
#615's different molecular-cell initialization observation.
The [MolSysMT handoff](molsysmt_pre_1_0_handoff_20261110.md) records MolSysViewer
feedback on #250/#254, the coordinated 1.0.0 installed pair under #524,
H5MSM 1.0 consumer cases, the tested browser-side #615 capture in draft #707,
and PR #706's tested deadline corrections ready for owner review.
Continue these, the remaining integration/diagnostic exits, documentation and
mandatory Movie #320. Human checks and candidate/publication actions stay paused.


The [active #315 dashboard](pending_proposals/pre_1_0_robustness_audit_and_action_plan_20261106.md#current-dashboard) owns the
current counters and work-item states. Its [queue](pending_proposals/pre_1_0_robustness_audit_and_action_plan_20261106.md#current-next-actions)
owns the next actions; this handoff does not maintain another completion count.

- Runtime, scientific and host claims use the exact sources in their linked receipts.
- MolSysMT contributions remain owner-reviewed PRs; source delivery is separate from owner integration and installed acceptance.
- Preserve A5's background/minimized limits, the unresolved scientific/task families, mandatory Movie #320 and postponed human checks.
- Candidate, tag, package, promotion and both 1.0 publications remain paused.

## Dated source checkpoints

These are retained observations, including failures and earlier next actions.
A later passing scope does not erase a failure or qualify different bytes.


**Recorded delivery checkpoint — 2026-11-09:**
[The active #315 plan](pending_proposals/pre_1_0_robustness_audit_and_action_plan_20261106.md)
owns the full work order and stable IDs. Delivered progress is **25/46 (54.3%)**;
final acceptance is **1/46 (2.2%)**. Neither is total release readiness, and
Movie #320 remains an additional mandatory stream. E0, A1–A4/A6 and B1/B2 have
their recorded delivered results, including B3.1–B3.5's
[DataCard lifecycle closeout](datacard_lifecycle_receiving_20261108.json);
consolidated acceptance remains separate.

The [current scientific receipt](molsysmt_scientific_receiving_20261109.json)
adds D2/D3/D4, D5.1/D5.3/D5.5/D5.6 and D6.1–D6.3. Viewer `346c3319` fixes
#346's lost interaction coverage after recovered structure append; 559 covering
cases pass. Selected owner runtime `9be08134` and contribution `89a649c1d` pass
395 Geometry/reference/effect/integration controls, eleven frozen-input actual-
Jupyter scenarios / 85 checks, twenty native Qt checks and the exact clean
107-case scientific certificate. Earlier 1,515 prerequisite controls retain
their distinct source scope; overlapping counts are not summed. The
[earlier public-pair receipt](molsysmt_public_pair_receiving_20261109.json)
retains the full 5,603-case addon receiving on its older source. No new complete
addon/installed/platform result is inferred from the selected family collection.
[PR #668](https://github.com/uibcdf/molsysmt/pull/668) delivers the consumer guards,
six current Viewer pins and #669's CI wheel placement outside source. Its owner
review/integration and corrected full/smoke gates remain pending; performance
passes and four independently verified original Linux scientific certificates
are source-clean, 107/107 each. These certificates do not finish their full jobs.
#473/#475 retain their accepted experimental limits and stay open.
D5.2/#582, D5.4/#615, D6.4–D6.10 and other original plan work remain. Do not submit
the superseded local wrapper proposal or repeat PR #543's completed merge.
The active ledger retains C5's owner dispositions, separate source scopes and
the unresolved native contact-unit review in uibcdf/molsysmt#666.

The [requester/frame closeout](frame_query_integration_closeout_20261108.json)
receives #337/#338 with 142 affected Python cases and unchanged-input native
browser/Jupyter/Qt integration from #344. Both bounded query defects are
resolved in source; A5 stays partial and the progress counters are unchanged.

The latest [#344 source receiving](jupyter_font_metadata_receiving_20261108.json)
receives unchanged native-font upload reuse without CPU image copies. The
canonical actual-Jupyter entry passes six stopped and six moving independent
save/recovery cases on the regenerated runtime; native Qt passes four stopped
and four moving cases. Real GPU glyph/context-lifetime, shared moving/lifecycle/
annotation guards and 428 JavaScript cases pass. #344 is resolved in source;
#115 owns the post-1.0 dependency migration and adapter retirement. A5 stays
partial for background/minimized and consolidated/installed acceptance.
The earlier upstream review retains the withdrawn duplicate bug draft.

Earlier [Jupyter contention receiving](jupyter_capture_contention_receiving_20261108.json)
corrects #343's lost transfer replies and receives public async ownership waits,
bounded cancellation, originating contexts and close-before-reply ordering.
The earlier 143-case selection, final 50 overlapping capture/concurrency
controls and 460 separate boundary cases pass. The unchanged six-case Jupyter
guard and eight native Qt saves pass; these counts are not additive.
Expanded actual-Jupyter moving receiving still fails globally; #344 owns the
residual texture-upload/query/draw investigation. Its private working fixture,
original failures and profile are retained. A5 remains partial and the public
runtime still advertises only v1; no hosted/installed or human acceptance follows.

The preceding [Qt continuous receiving](qt_native_moving_identity_receiving_20261108.json)
corrects #342's shell/live-View identity mismatch and receives eight native
stopped/moving saves, query ownership, empty/frozen regions and construction-error
cleanup. The full binary/workbench guard passes after #287's modal-activation
fixture correction; exact-source hosted qualification for that reopened issue is
pending a consolidated checkpoint. Shared browser moving/lifetime guards pass.
Actual Jupyter continuous v2 is next; no installed or human acceptance is implied.

The preceding frontend production checkpoint is
`f5330ac9bdcd2ca520a89cb1b34f7433c1400baf`. Its
[font/region receipt](moving_capture_font_and_region_receiving_20261108.json)
receives seven actual moving saves and independent restorations, coherent native
geometry, both projections, alternate-camera images and GPU selection.
#339/#340/#341 are closed with bounded guards and archived records. Earlier
[dynamic-frame/box controls](dynamic_region_frame_receiving_20261108.json)
retain their source cohorts and failures.

The [current host/lifetime receipt](moving_capture_host_lifetime_receiving_20261108.json)
adds real CSS-hidden/detached refusal, canvas recovery, pending popup/View closure,
transport-loss expiry and cross-frame static freezing. Current actual Qt and
Jupyter stopped-scene guards pass four and six independent saves/restorations.
The host runs use explicitly identified source providers; they do not receive
continuous v2 capture or a clean installed package. The new test batch also
retains two fixture failures and the repeated moving entry's read-before-draw
presentation failure separately from actual product defects. The complete moving
entry then passes in 98.54 s; final lifecycle receiving passes in 94.58 s,
including explicit popup error checks. All selected inputs remain unchanged in
each run and all owned processes close. The 172 original evidence/source files
have verified approved private custody; no off-host backup is claimed.

Keep A5 partial and v2 unadvertised until background/minimized host behavior
and consolidated/installed scopes are met. Local
executions stay sequential, at most eight logical CPUs/six GiB, with no swap
and the maintainer's two-GiB minimum globally available reserve. Human review,
candidate and publication operations remain paused.

A5/#319 is the active slice. The camera/box corrections and #328's latest-frame
shape convergence are delivered; the latter is `2bb82bbd`. Native cell
convergence #329 now receives raw rotated/triclinic cells without Python,
explicit cell overrides and actual widget/popup replacement/hide/clear.
Its [receipt](trajectory_box_receiving_20261107.json) records 390 final Node
passes, 236 Python passes and final native box receiving, separating the
preceding complete Studio/controls run from the last compatibility correction.
The
[backend preparation receipt](moving_capture_backend_preparation_20261107.json)
records negotiated protocol 2, 395 broader Python passes, the overlapping final
64-case moving module and full current-browser Studio receiving in 206.24
seconds. **The frontend still advertises protocol 1 only.** Actual-host
continuous capture and consolidated acceptance remain required; the earlier
actual-Jupyter failure retains its distinct historical scope in the
[A5 report](archive/saved_camera_lags_live_notebook.md). Follow the ledger
for current owner-PR/C1 inputs; dated receipts below retain their original
scope rather than superseding this handoff.

The [background-host controls](background_capture_host_controls_20261108.json)
retain two incomplete Qt attempts and independent window/browser controls.
They do not establish reliable native hidden/visible transitions; establish
that driver/compositor boundary before repeating the background campaign.
The complete #344 Jupyter/Qt source receiving above remains applicable.

Next: complete A5's background/minimized host receiving and consolidated
acceptance; B3 DataCard lifecycle can advance independently while native
visibility/activation is isolated. Then receive the post-integration MolSysMT
source pair; do not reopen its owner-merged PR. All approved addon/task families remain in scope. Advisory
drafts and original unrestricted evidence stay private under approved custody;
no off-host backup is claimed. Incremental commits use the maintainer's
explicit `[skip ci]`; no remote run is dispatched for each small change.
Human receiving, candidates, tags, packages, promotions and both 1.0
publications remain paused.

**Additional pre-1.0 requirement — Movie, #320:** the maintainer now requires
complete useful authoring/export and a timeline future agent components can
consume. [The separate stream](pending_proposals/pre_1_0_movie_authoring_export_and_agent_timeline.md)
tracks existing Movie source versus the new workflow. Natural-language planning
is post-1.0; core Movie does not gain an LLM dependency. The original 46-item
audit percentage is unchanged and is not total release readiness. No Movie
production code changes or publication authorization accompany this issue.

[Viewer #314](archive/trajectory_plot_seek_skips_python_authority.md) has a
delivered causal correction and isolated/actual-Jupyter passes. Its original
core attempt failed at 43/44; the guard now waits for actual host receipt of
the popup intent before draining the queued Python responses. One new complete
core run passes 44/44 with 4,305 unchanged selected inputs. It predates A1/A3/A6;
the final combined source separately passes its affected browser guard. Original
failures and exact scopes remain in the
[B1 receipt](trajectory_plot_authority_receiving_20261106.json). The addon
conformation work is locally committed at e11995343, including owner
reconciliation, and has 245 directed passes plus 17 real Jupyter steps; remote
PR #543 remains at 8ab2f5474. These are not a complete green new-source gate or
owner integration. Original failures and exact scopes are retained in the plan.

PR #543 now publishes test-only correction `8ab2f5474`: the complete af8eabcd8
local attempt executes all 4,974 cases, with 4,966 passes and eight failures
from one stale namespace expectation. All 5,288 selected inputs, heads and
worktree statuses remain unchanged. The exact-set correction adds only
assess_protonation; 63 affected cases and 36 preflight controls pass. The
[recovery receipt](molsysmt_reference_full_recovery_20261106.json) retains the
original hosted failure and optional skips. This is multi-attempt receiving,
not one green full run. Corrected-head CI, all remaining task families,
owner/installed and postponed human acceptance remain required; publication
stays paused.

**Measurement integrity — 2026-11-06:** #308–#313 are corrected in published
`239c8dd7`, including the compiler and physical-node deletion followups.
Complete local Python receives 3,569 passes/21 skips/15 Qt deselections and
all 44 core browser suites pass, with 1,139 unchanged selected inputs and both
source heads unchanged. Hosted core E2E and all four Linux Python cells pass;
macOS/source-pair remainder is pending, not full CI or artifact qualification. The
[receiving receipt](measurement_geometry_receiving_20261106.json) separates 160
affected Python passes, complete scoped Mol*/widget/both-popup receiving and
the final core/hosted gates. This is the prerequisite for trustworthy Analysis
row adoption, now implemented and received below. All remaining approved task
families stay required. Human receiving and both 1.0 publications remain postponed.

**Current handoff — expert references and managed protonation, 2026-11-06:**
[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) publishes
`af8eabcd8963b1684449044511ea98a057222914`, executable source `c877038d9`,
including owner main `40bb54d05`. Atom-name correspondence, explicit CCD reference
construction and source-bound native protonation assessment retain scientific
inputs, result classes and experimental limits. Managed in-place protonation
uses one public assessment and its positional maps under the existing edit lock,
preserving independent defaults, sparse named analyses, deferred composition,
no-ops and synchronization-only recovery. Source path exposure is 246/248; the
two omitted native MD paths are unconditional stubs.

The [reference receipt](molsysmt_reference_receiving_20261106.json) keeps 333
affected/preflight, 99 native, 67 final protonation and two deposited-reference
passes separate from 117 owner-integration controls. Five guide blocks/twenty
help doctests execute; all 23 existing Module 12/13 code cells, outputs, IDs and
metadata remain unchanged. Complete final-source addon/hosted/installed gates,
owner review and postponed human acceptance remain pending. The older complete
4,827-case result below predates these changes. Every approved GUI/scientific-
session family remains required; publication and candidate/tag/package actions
remain paused.

**Earlier force handoff — 2026-11-06:**
[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) publishes
`38147a9f8b4e6c33b7d038ecf39603861495f541`. The explicit force reader mirrors
native #572 through the serialized current-primary reader. It preserves
complete-model filtering, first-structure versus explicit ordered axes, force
quantities, pending reads and detached results without changing the scene.
The [force receiving](molsysmt_force_receiving_20261106.json) records 149
mechanical cases, 175 native/affected/preflight cases, one new guide block and
six help doctests. Independent CPU/Reference, energy-gradient and selected
Reference PME controls also verify source/scene/analysis preservation. All
native scientific/Rust code and course executable cells remain unchanged.

The clean reconciled parent `2bb52b77c` now passes all 4,827 addon cases
without failures/skips in 1,134.99 s; 5,001 selected inputs, source heads and
contribution status remain unchanged. That complete result predates the force
addition. Keep its scope separate from latest-source hosted/full, owner,
installed and postponed human acceptance. Current exposure is 243/248 paths:
atom-name correspondence, chemical templates and protonation assessment still
need expert admission; two MD declarations remain native stubs. All remaining
GUI families and complete scientific-session acceptance stay required. Both
1.0 publications and candidate/tag/package operations remain paused.

**Prior Analysis handoff — 2026-11-06:**
[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) publishes
`2bb52b77c52edbca98a11c621cee499437a80832`, reconciling owner main `882b65b9c`
without changing its scientific algorithms. Analysis rows now explicitly select
participants, focus the visible structure and create qualified geometric core
Measures. Live Measures follow the current structure, preserve repeated
participants and retain their own lifetime after the result is cleared.
Periodic or mass-weighted observations explain why live conversion is unavailable.

Frozen contribution `fa119ac12` passes the complete addon collection: 4,821
passes without failures/skips, with all 4,957 selected inputs and both source
heads unchanged. Its scientific basis remains `ed09f6453`; it does not certify
the newer owner Python source. That combined source separately passes 121
Analysis/preflight cases and 12 actual TcTIM/three-structure Jupyter steps,
including mirrored popup geometry. Shared Geometry receiving passes seven
steps. Retained Jupyter debugger errors match the plain-notebook control; no
zero-page-error claim is made. The
[consumer receipt](molsysmt_analysis_scene_receiving_20261106.json) binds the
exact sources, numerical/geometry checks and separate acceptance scopes.

At that pre-force snapshot, source exposure was 242/248 paths. The later force
receiving is recorded above; protonation assessment, atom-name correspondence
and chemical-reference templates still require bound-consumer admission. The two remaining
MD entries are native stubs. Owner review, complete integrated/hosted gates,
installed qualification, all remaining approved GUI families and postponed
human Jupyter/visible Qt acceptance remain pending. Existing shared-environment
dependency findings remain visible under uibcdf/molsyssuite#82; no clean
solver-installed claim or package-floor update follows. Publications remain paused.

**Previous handoff — 2026-11-06:** [MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543)
publishes `7c7b92a7c396612671bbebec6b8db3afe97d241c`, with Analysis runtime
`8f8c442e0` over native `ed09f6453` and controlled Viewer `737f9bc3`. Its four task panels provide
System removal/extraction/copy, Geometry translation/centering/same-system
superposition and bounded periodic tools, Chemistry inspection plus independent
heavy-atom/hydrogen preparation, and Analysis native distances/extrema/neighbors.
Expert scientific signatures/defaults and native algorithms remain unchanged.
The [current receipt](molsysmt_analysis_receiving_20261106.json) separates source,
headless session, actual-Jupyter and hosted qualification.

The complete clean addon collection passes **4,775 cases without skips** in
1094.35 s on Viewer e920faf9 (runtime/public code unchanged from 177e19a8).
The wrapper confirms all 4,209 source inputs and both worktree identities/status
unchanged throughout. Preserve its 2,794 warnings. Later Viewer #307 and two new
scientific-session guards are separately received; do not call this a full run
on those subsequent inputs. Analysis has 49 independent/native cases and scoped
seven-step actual-Jupyter/popup receiving. The shared driver fix under MolSysMT
#614 is proposed, while the unrelated initialization timeout #615 remains open.

Numeric region selection recovery under #307 now preserves public metadata and
repeat exports: 16 cases fail before the fix, 31 focused and 102 state/session/
transfer cases pass after it. Headless session receiving uses actual TcTIM,
removes 165 water/ion atoms, preserves 3,818 remaining atoms, and independently
checks coordinate changes, RMSD, radius of gyration and H5MSM/scene recovery.
A three-conformation pentalanine case retains nonempty native Buch observations,
roles/occurrence references/units and evaluated-empty versus unevaluated scope.
Both final session guards pass; the broader affected addon/preflight gate passes
87 cases. Canonical string storage is distinguished from scientific values.
Native MolSysMT #616 still rejects appending the matching original source to the
recovered system; the fresh-native control succeeds. No downstream repair is
introduced, and that continuation requirement remains open.

[Conditional replacement #306](archive/conditional_result_replacement.md)
coordinates explicit preparation-result adoption using source identity/revision
and an independent candidate. Back, stale reviews and unpresented result/token
lifetimes have source and actual-Jupyter guards. External raw-array writes remain
unobserved. Declared readers and the interactive recovery sheet under #304 keep
pending native data distinct from the old scene. Human Jupyter/visible Qt review
remains explicitly postponed.

Official smoke 42233782220 on 8f8c442e succeeds: 6,042 native cases/23 optional
skips and 4,771 addon cases/four optional Ackredit skips. It retains its original
controlled Viewer 177e19a8 and does not receive the later #307/session inputs.

Complete local actual-Jupyter receiving on clean b18d5d823 / Viewer 737f9bc3
passes **11 scenarios and 76 steps** in 671.62 s; all 4,456 selected inputs and
both checkout identities/status remain unchanged. All observed page-error
fingerprints match the plain-Jupyter control. This receives implemented tasks
without proving the cause of earlier #615, all remaining families, human review
or installed packages. Record the receipt with the next functional checkpoint;
its published tested source identities remain fixed.

The b18d5d823 smoke follow-up passes the native tier but fails one new session
comparison under pandas 3.1.1 (4,772 addon passes, one failure, four optional
skips). Its test-only string/null-storage correction is published in 7c7b92a7c:
ten session/negative-control cases and 100 affected/preflight cases pass locally.
All values/null masks remain checked; native #616 stays open. The new hosted
recovery is pending. This changes no GUI runtime or Jupyter driver input.

Latest-source hosted gates remain separate. Earlier full
native matrices retain their observed failures and queued cells; MolSysMT
#594–#598/#612 own those native/import/isolation/fidelity follow-ups. #613 tracks
native concurrent configuration leakage; serial receiving is not concurrent
qualification. Owner integration and exact installed artifacts remain pending.

The full objective still requires general Geometry/cell/reference/sequence/
orientation, further Chemistry assignments/construction/refinement, remaining
Analysis families and qualified visual adoption, and complete GUI save/recovery.
Native #602/#605–#608, #572/#576 and #582/#592 retain their own owners. The
bounded periodic source profile has its 2026-11-13 review/removal checkpoint.
The 0.25.0 candidate is unfrozen; both 1.0 publications remain paused.
Earlier receipts retain their original source scope.

The latest user-directed standalone round is summarized in the
[final review](standalone_final_review_20261029.md). Receive its remaining
human check and reconcile its recorded provider/qualification limits before
resuming the independent addon work below; no Qt
support admission or release follows from that round.

Earlier composition/mechanics records retain their own source scopes. The
basic.view and compatibility decisions are now received in source. Finish
exact-head CI/owner review and the remaining provider/consumer receiving before
claiming complete modes, task GUI or artifact qualification.

**Current priority — 2026-10-27:** the approved
[core/add-on boundary](core_and_addon_boundary.md) gives core visualization and
exploration, including qualified calculations for visual content. Additional
molecular editing/preparation/general analysis belongs to tools/add-on
interfaces. The native-Studio expansion plan is withdrawn and removed. The new
[MolSysMT tools add-on plan](molsysmt_tools_addon_plan.md) records accepted broad
expert mirroring, implicit current MolSys and independently task-oriented GUI
requirements. Native mutation semantics and default synchronization are agreed.
Source receiving now covers basic readers/independent outputs, retained-axis
remove and geometry set, synchronization/recovery, eleven topology readers and
eighteen structure calculations plus managed translation/rotation/reflection,
rigid fitting, centering, single-structure displacement, principal-axis alignment
and both dihedral editors, plus ten PBC box queries/factories and three
coordinate editors. Only has_pbc binds the primary among the box utilities;
coordinate editors use the managed receiver. The native PBC repair d7c82e92f
now receives orthogonal defaults and centered in-place ownership; the temporary
addon rejection is removed after 24 focused centered checks. Twenty-five physchem
paths have bounded source receiving on the reviewed 34-export baseline, including
TPSA and lipophilicity with seven native contribution levels. Producer ea9fff339
passes 122 directed cases, the one frozen 3,589-case regression and 43 bound-guide
blocks / 98 inherited native-context examples, zero failures/errors/skips and
unchanged runtime/backend hashes. Native element output maps stay distinct from
evaluated complete parent contexts; units, charged sites and H attribution remain
explicit. Initial fixed-ref smoke 40570840482 ended officially cancelled at the
15-minute maximum despite both pytest tiers passing (2,807 native / 1,845 bound,
four / three optional Ackredit skips). Native 3781031d0 repairs
uibcdf/molsysmt#494/#495: 324 directed cases pass with one strict #499 xfail,
six bound MDTraj checks and 43 / 98 guide/example checks pass. Its owner CI fails
on older invalid cross-molecule fixtures (six failures / 123 setup errors).
Follow-up 4ad988584 fixes those factories under uibcdf/molsysmt#500 (210 passes)
and budgets 25 minutes for both scientific tiers under uibcdf/molsysmt#501.
Corrected-source fixed-ref smoke 40575948453 passes with 2,847 native /
1,845 bound passes, seven optional Ackredit skips and one pre-repair #499 xfail;
five other source controls pass. #500/#501 are closed. Later #499 repair
ab165135e receives 80 directed native builder cases without expected failures.
Provider 636003965 adds AutoDock typing, CIP and explicit partial-charge readers,
bringing source coverage to 28 of 34 reviewed physchem paths. The one frozen
3,819-case regression (69 directed consumer cases) passes without failures,
errors or skips; 45 guide blocks / 109 inherited examples pass. Native #503
nested CIP reference ownership remains explicit, without a consumer workaround.
Fixed-ref smoke 40580219002 fails, exit 126, because the new consumer test file
was an orphan shell command. Native/earlier consumer pytest passes remain partial
evidence. Provider 511fafb54 fixes the command with an early full-list guard,
completes 34/34 physchem paths and starts build at 3/30. All 40 + 18 directed
cases pass. The one 4,283-case regression has one corrected packaging allowlist
failure; 32 packaging/command/inventory and 115 help follow-ups pass. All 49 guide
blocks / 155 inherited examples pass. The completed expert inventory records 108/244 exposed callable paths,
including aliases/utilities and two native MD stubs; metadata-only completion is
4e544cb12 with nine focused controls and unchanged scientific bindings. Five
source controls and corrected smoke 40585977458 pass: 3,365 native / 1,971 addon
passes and fifteen optional Ackredit skips, plus nine early controls. Prior Viewer
E2E 40580448080 passes on 196c47b0. Native #503 stays open. GUI and installed qualification remain separate;
see [the current record](pending_proposals/molsysmt_tools_addon_receiving.md).
Broader namespaces/effects, panels and installed qualification remain pending.
Legacy integration remains refused and MolSysMT stays required as backend.
Python remains primary and headless. The
[reconciliation review](linked_molecular_edits_design.md) uses explicit
reconciliation or coordinated integrated operations. General automatic native
observation is no longer required; the consumer withdrew that request in
uibcdf/molsysmt#413 and told the provider it may close the issue without a new
deliverable. Operation-specific gaps will be reported separately.

Reassess placement and contracts in the
[source inventory](studio_molsysmt_operation_inventory.md),
[technical proposal](studio_molecular_operations_design.md),
[six scenarios](studio_foundation_workflow_contracts.md) and
[earlier native-Studio prototype](studio_task_design_review.md). Its existing
visual evidence does not qualify a revised add-on layout. Deferred updates
need explicit pending-state/map/safe-interaction semantics; molecular recovery
needs pre-edit retention and measured resources. No implementation begins from
an old layout or an unreviewed wrapper boolean.

[#262](archive/replacement_load_retains_scene_history.md) is fixed: load/reset
clears stale scene history and rejected loads preserve Undo/Redo. Its isolated
fix passes 283 regression/link/reporting checks; the once-run full suite has
3,230 passed, 21 skipped and two failures (pre-existing box fixture #263 and
untracked local planning links). The isolated tracked fix resolves the link
failure; do not describe that full run as passing. No freeze or publication.

The required source gates on `308ce8fb` are complete: eight Linux/macOS
Python 3.11–3.14 cells, three independent 3.14 hosts, 44/44 browser suites in
both lanes and 25/25 notebooks. The [migration receipt](routine_python314_migration_20261021.json)
separates exact hosted evidence from the shared local environment. Diego has
completed actual PHMT/Jupyter Render/Clear, caller-sphere preservation and all
six popup steps; [manual receiving](pharmacophore_manual_receiving_20261021.json)
is complete. Do not request those observations again without a concrete regression.

The bounded CI cleanup under uibcdf/molsysviewer#256 and #260 is complete;
[receiving](pre_documentation_cleanup_20261022.json) preserves its scope. Broad
documentation follows actual capabilities and the accepted core/add-on boundary; new add-on scope remains to be agreed.
[#259 receiving](archive/native_copy_contract_receiving.md)
remains scoped consumer receiving after upstream uibcdf/molsysmt#121 closed; it is not a new core defect or
release blocker. #93 remains partial only for the central immutable admission
snapshot and its reviewed caller/badge adoption. Central acknowledgement accepts
the routine transition; no scientific rerun is needed for that administrative step.

After the integration and public documentation, freeze the agreed 0.25.0 candidate explicitly,
qualify its exact installed files and complete human installed first contact
before separately authorized publication. Existing 0.24.0 public evidence below
retains its original scope; it does not qualify a new artifact. Qt remains
experimental with its separate failures. #226 Copy Python remains post-1.0.
Both 1.0 publications remain paused.

**0.24.0 stabilization published (2026-10-07): public pair 16/16 verified.**
Viewer **`1a4c97a58b68b69f3a836546c9e4ac6187c3efa2`**, noarch **build 1**, pairs
with MolSysMT **0.23.0**, **build 0 ABI3**, commit
**`46ef28eb60a258aa77d82ff1bc39ee0d1591e3c9`**. The provider's fixed branch
`candidate/0.23.0-build0` enables exact dispatch. All **16/16** installed staging
cells pass in [37541876875](https://github.com/uibcdf/molsysmt/actions/runs/37541876875).
Independent reads verify all sixteen actual environment ZIPs/digests, package
coordinates, hashes and staging repodata. Native Windows launchers pass in
[37542333568](https://github.com/uibcdf/molsysviewer/actions/runs/37542333568), bound
to the same Viewer commit, version, build and file SHA-256. All **39/39** hosted
core browser suites pass in [37541292806](https://github.com/uibcdf/molsysviewer/actions/runs/37541292806).
The six Linux/macOS Python 3.11–3.13 regression cells pass; aggregate CI still
fails on the separate experimental Qt/WebGL job (#109).

The provider's final-source gate
[37577738386](https://github.com/uibcdf/molsysmt/actions/runs/37577738386)
passes all eight Linux/macOS Python 3.11–3.14 cells with the exact final Viewer
commit. Independent downloads verify sixteen artifact digests, eight scientific
certificates (54/54 cases each, zero failures/errors/skips, clean exact provider
source) and eight JUnit reports (13,323 cases each, zero failures/errors).
The full-suite optional/environment omissions remain 26 on Linux and 27 on
macOS, with their reasons retained. The controlled Viewer wheel has development
version metadata; this gate supplies source integration evidence. Canonical
0.24.0 source/wheel and the installed staging pair retain their separate checks.

The installed build 1 matches all 620 Viewer archive members and passes
`pip check`, **298 affected checks/one expected omission**, and **eight real
offline-export browser checks**. The ordinary corrected wheel also passes its
runtime/version validator. Build 0 and its original failed full/browser outcomes
remain recorded: temporary history tags and premature Movie completion are
resolved in [#171](archive/temporary_candidate_tags_change_release_history.md)
and [#172](archive/movie_done_precedes_final_canvas_draw.md).
[Source version handling](archive/automatic_source_pair_runtime_version.md) (#173),
[hosted control-job interpretation](archive/hosted_core_inactive_backlog_gate.md)
(#174), and [development runtime synchronization](archive/automatic_source_version_retags_development.md)
(#175) are developer-tooling corrections; the immutable package candidate
stays `1a4c97a5`. The initial #173 approach conflicts with an existing policy guard
and is preserved as refuted evidence. The correction at `d5ac10f0` passes
310 closure/policy/gate/link checks and eight real development offline exports;
automatic hosted follow-up [37545069147](https://github.com/uibcdf/molsysviewer/actions/runs/37545069147)
now passes on all three native hosts: Linux 2,893 cases/27 skips, macOS
2,866/54 and Windows 2,867/53, zero failures. Linux additionally passes all
39 core suites and 25 documented notebooks. These development-provenance
results complete the tooling correction without replacing the fixed package.

Canonical exact-source Python 3.14 integration passes in
[37542642197](https://github.com/uibcdf/molsysviewer/actions/runs/37542642197).
Linux passes 2,879 cases/27 skips, macOS 2,852/54 and Windows 2,853/53,
with zero failures; Linux additionally passes 39 core suites and all 25 notebooks.
The earlier public-channel CI failed before tests while MolSysMT 0.23.0 was
staging-only. Its [0.23.0 Release](https://github.com/uibcdf/molsysmt/releases/tag/0.23.0)
is now published at the exact provider commit. Independent downloads verify all
four public-package receipts, original SHA-256 values, `main` labels and
solver-visible indices. Its hosted documentation passes in run `37583385927`.
Provider source preservation is verified in run `37583715416`: the downloaded
receipt digest and public Zenodo API agree on version DOI
[10.5281/zenodo.23205366](https://doi.org/10.5281/zenodo.23205366), source ZIP
`uibcdf/molsysmt-0.23.0.zip` and `md5:9e2aa4844c6b8ef030b92dcca6bc7bd3`.
This supersedes the initial pending ingestion observation in the receipt;
source preservation does not claim package archival.
Diego explicitly authorizes Viewer publication on 2026-10-07. The canonical
`0.24.0` tag is pushed at the exact fixed producer. npm run `37584736989` fails
before build/publish because the qualified manifest already carries 0.24.0;
publisher recovery is tracked in [#176](archive/npm_publication_rejects_synchronized_version.md).
The corrected publisher in `493f6eb6` completes build/upload in run
`37586395370`; independent tarball integrity, version and byte-identical CDN
checks pass. The [Viewer 0.24.0 Release](https://github.com/uibcdf/molsysviewer/releases/tag/0.24.0)
is published from the unchanged tag. Conda promotion `37587274965` passes:
all receipt digests, original build-1 SHA-256, public `main` label and solver
index are verified; build 0 remains staging-only. Release route `37587205281`
omits both build/upload paths as required. The first promotion dispatch
`37587118096` fails before mutation while Release creation is rejected; both
observations remain in the receipt.
Viewer source preservation is verified in `37587205154` at version DOI
[10.5281/zenodo.23206053](https://doi.org/10.5281/zenodo.23206053). The downloaded
source ZIP checksum matches the receipt and public API. Its annotated-tag archive
root is verified, and 23 selected source/metadata files match the exact producer.
All **16/16 public installed cells** pass in
[37587631519](https://github.com/uibcdf/molsysmt/actions/runs/37587631519)
at the exact provider commit: four platforms and Python 3.11–3.14. Independent
downloads verify every environment ZIP digest and original public package
coordinate; all four required steps pass in each cell. The exact-source
`public_conda` release gate passes (one check, zero failures/blocked/exceptions).
This completes coordinated stabilization qualification; it does not clear 1.0.
The earlier devguide reconciliation passes 277 bounded checks;
its 45-report board snapshot precedes #176. MolSysMT confirms the exact candidates
and publication order in its evidence commit `832e01210`.
The bounded reports #114/#140/#151 are resolved: public qualification and
updated Interactions documentation are complete, with 207 fresh installed
scientific/loading checks passing. Their workflow follow-ups #142/#144/#145
are now also resolved: 47 fresh installed tests and five executable user-guide
blocks cover bounded pages, native H5MSM save and participant select/focus.
Design corrections #146/#147/#148 are resolved with 27 fresh installed tests,
twelve labels-guide blocks and a legacy-fingerprint re-resolution probe. Their
source/runtime remains the published baseline. The Movie interruption failures
on successors `513391c1` and `4bedcba9` remain preserved. #177 is now resolved
in source `7880e2e3`: stop restores the observed camera through a fresh Mol* draw,
with a unit mutation control and real native paused-draw browser guard.
Core [37680239149](https://github.com/uibcdf/molsysviewer/actions/runs/37680239149)
passes 39/39; exact-source pair
[37680239068](https://github.com/uibcdf/molsysviewer/actions/runs/37680239068)
passes on all three Python 3.14 hosts (Linux 2,879 passed/27 skipped, macOS
2,852/54, Windows 2,853/53), plus 39 core suites and 25 notebooks on Linux.
Standard CI `37680239319` passes six scientific cells but fails on experimental
Qt WebGL startup (#35). These source results do not replace the published
0.24.0 packages or clear final 1.0 recertification. See
[the Movie correction receipt](movie_interruption_fix_20261007.json).
#149/#150 are now resolved. The plot owner and its guards match the public
producer; twelve fresh installed finite-input/lifecycle checks and seven numeric
geometry/seeking units pass. Review of #149 finds a remaining nested applied
recipe alias in the public package. Source `027374ed` corrects it; checkpoint
`bd824ea1` and a controlled development wheel pass thirteen design guards,
runtime/version validation and pip check. Exact-source pair `37685753081`
passes Python 3.14 on all three hosts (Linux 2,876 passed/27 skipped, macOS
2,849/54, Windows 2,850/53), plus 39 core suites and 25 notebooks on Linux.
Independent core `37685752799` passes 39/39; six standard scientific cells pass.
The first formatting gate and the local sandbox full-suite failure remain
preserved, as does experimental Qt startup. This style correction is in source,
not the unchanged public 0.24.0 files. See
[the styles/plot closure](styles_plot_closure_20261007.json).
Plot lifecycle #143 is also resolved: six fresh installed guards and two guide
examples pass on the original promoted public-version pair. Owners and guards
match the published producer; existing 39-suite core evidence is reused. See
[the plot lifecycle closure](trajectory_plot_lifecycle_closure_20261007.json).
#101/#153/#154/#155 are also resolved: public Windows `37693319370` passes
exact build/digest and all three installed launchers; 49 fresh installed
CLI/worker/box cases, five launcher guards and seven runner guards pass.
Unchanged owners bind the existing scientific/core evidence. See
[the remaining partial closures](remaining_partial_closure_20261007.json).
The only partial bug report left is experimental standalone #35, outside the
core 1.0 gate; its failed hosted graphics observations stay preserved.
Next: reconcile broader public documentation and complete installed first-contact
and final-candidate review, carrying Movie #177 and styles #149 into the next
qualified artifact. Retain the completed public pair and publication checks.
See [the candidate preparation](stabilization_024_preparation_20261006.json).

**Published support-library receiving check (2026-10-06): bounded pass.**
Exact Conda SMonitor **0.19.0 `py_1`** and ArgDigest **0.15.0 `py_0`** pass
**122 installed checks, 14 expected skips** on Linux x86_64 / Python 3.14.8,
with a Viewer wheel from `6be2bcd272ef6eda014c4bb3cf6f50f04695e8ef` and
public MolSysMT 0.22.4. Archive/member hashes, isolated imports, runtime
version and `pip check` pass. Six new cold-import/reload guards preserve
application diagnostics and render a catalog without replacing its profile.
No runtime source, dependency minimum or capture default changes. The once-run
source regression returns **2,879 passed/23 skipped, two failed**: the offscreen
Qt transport/payload processes cannot initialize their OpenGL RHI, tracked
under experimental #109. This is not a full-suite pass. The receiving guard
and receipt are published at `a48478fc`; policy and Conda governance pass.
Its three-platform source-pair CI now passes; Linux also passes 39 core browser suites and all 25 documented notebooks. Compatible installed
scientific-pair staging qualification is now complete as recorded above;
public-pair and final 1.0 qualification remain pending. See
[the maintained adoption record](python_ecosystem_policy_adoption.md#published-support-library-receiving-check--2026-10-06)
and [the receiving receipt](support_library_receiving_20261006.json).

**Earlier qualified source handoff (2026-10-06): #160/#169/#170 resolved.**
Viewer **`d7939f08d604138112edfe84ccc9bc4a40428057`** with MolSysMT
**`a0ceca86ec99c89377e78fac15cbdf32145a362e`** passes source-pair run
[`37523291585`](https://github.com/uibcdf/molsysviewer/actions/runs/37523291585):
Linux **2,875 passed/27 skipped**, macOS **2,848/54 skipped**, Windows
**2,849/53 skipped**, zero failures. Installed-source origin/dependency/Rust
checks and real integration pass on all three platforms. Linux additionally
passes **39/39 core browser suites** (17 calculation forms, 10 geometry fixtures)
and **25/25 documented notebooks**. At that checkpoint this fixed pair was ready
for MolSysMT's coordinated staging preparation and superseded the earlier
c046fca/5e272169 handoff. The current stabilization pair at the top of this page
supersedes those source coordinates.

[#169](archive/source_guards_use_platform_encoding.md) fixes the six Windows
encoding failures with explicit UTF-8 reads and a guard. [#170](archive/source_pair_omits_scientific_workflows.md)
adds complete notebook/browser source coverage without changing the distinct
published/staging gates. [#160](archive/documented_whole_mask_queries.md) corrects
Whole masks to atom indices; its notebook also passes with the published provider.
Local validation includes 302 focused checks, 229 final archive/contract checks,
all 25 notebooks, 39 core suites and strict Sphinx. The once-run full local suite
has 2,883 passes/23 skips and one new-report Git-index failure corrected by staging
and targeted link checks. A moved archive link and one format-only hosted policy
failure are diagnosed and corrected; all 886 Python files pass formatting and lint.
The final source commit passes hosted MolSysSuite policy. These complete native
verdicts supply the later regression result; no second local full run is made.
See [the closure receipt](ci_workflow_closure_20261006.json).

Compatible installed-package qualification is still pending. Public notebooks
fail on the missing caffeine SDF and Interactions API, and public browser CI on
the absent H5MSM writer. The public Python matrix also lacks repaired loading/box
capabilities. Qt's hosted WebGL failure is already tracked under experimental
#109. No release tag, package promotion or strict 1.0 clearance is created.

**Human review (2026-10-06): the five-stage notebook walkthrough is complete.**
The initial protein displays correctly. Rotation, zoom, translation, context
menu/reset, both Help routes, full screen and its return, floating Studio
controls/docking/popup lifecycle and canvas-popup movement synchronization
are reported passing. Progressive caffeine loading displays both sources with
appropriate framing; the provider warnings are understood. It reveals a
transient Welcome card (#164) and lossy accented source-region tags (#165).
Both are now resolved in source: [#164](archive/welcome_card_flashes_during_system_rebuild.md)
uses an explicit pending-load state, and [#165](archive/automatic_source_regions_corrupt_unicode_labels.md)
preserves readable Unicode tags. All **39/39 core browser suites** pass.
The once-run Python suite returns 2,816 passed, 22 sandbox permission failures
and 23 skipped; normal pytest outside the sandbox passes those explicit 22
nodes. The full Python suite is not repeated. See
[the loading-fix receipt](load_usability_fixes_20261006.json).
Diego now confirms both corrections in the human review after the source fix
`66a924404feadaef7aa7147fea573533c21d40c8`. Studio base-region Hide/Show
and the section 2 Python API are reported passing. Own-region Hide reveals
Whole under the earlier contract. Diego approved #167: enabled Hide constrains
Whole in every representation state; enable/disable independently suspends and
reapplies visual configuration while preserving the hidden request. The API,
Studio, colors and scene lifecycle now have passing regression coverage. Diego
confirms the implemented Hide/Enabled behavior works after `845d34b6`. He agrees
to keep Python `show_only()` and Studio controls unchanged; no isolation button
or temporary-isolation redesign is added. Diego also confirms notebook section 3:
batch loading of protein and caffeine has appropriate framing and source regions,
Whole contains both, caffeine Hide/Show preserves the protein, and the exact
coordinate comparison cell passes. In notebook section 4 he confirms correct
pentalanine display and navigation across three frames. Interaction calculation
scope is under review: only the first frame says Evaluated; the others say Not
evaluated. Diego confirms leaving the default, believing it was `all`; Calculate
structures actually defaults to `current`, which explains the coverage pattern.
His supplied analysis metadata confirms one evaluated structure and zero
occurrences at 0.23 nm, rather than the planned 0.4 nm review cutoff. After the
explicit all-frame/0.4 nm guidance and returning from Stored analysis to Calculate,
Diego confirms visible H bonds specific to each structure, working Hide/Show,
frame-specific Inspect with participants/distances in nm, participant selection
and focus, and Inspect after a frame change. He confirms the structure display
filter, excluded-frame status, all-frame restoration and preserved analysis
counts work as proposed. Next is the Python reference and atom filter, then
session recovery. Record the scope/mode confusion as usability evidence; the
human has not transcribed exact new-analysis counts.
The naming discussion approves explicit query/display values in
[#168](archive/explicit_interaction_selection_mode_names.md):
involving_selection, within_selection, across_selection_boundary and
between_selections. Provider uibcdf/molsysmt#346 and consumer #168 are now
resolved in source, using provider `a0ceca86ec99c89377e78fac15cbdf32145a362e`.
The new full Linux Python run passes 2,869/23 skipped with zero failures;
322 Node 22 unit tests and the three affected browser suites pass, including
four display modes and 17 calculation forms. Version-1 saved display filters
migrate to extension 2; new public calls reject old names. Scientific coverage
metadata/H5MSM are unchanged. See [the receipt](interactions_query_modes_20261006.json).
The updated hosted matrix and installed-package gate remain pending. Diego
subsequently confirms that the change works and asks to proceed to notebook
section 5, Guardar y recuperar. Session/frame/filter/visibility restoration and
the distinction between complete sessions and analyses-only H5MSM are the next
human observations; the notebook remains untouched. Diego subsequently reports
that saving/reopening appears to work throughout the requested checks. This is
general recovery acceptance, without an exhaustive per-control record or a
separate independent-H5MSM reload observation. The five-stage human walkthrough
is complete. An unchanged snapshot is saved as
`sandbox/revision_pre_1_0_20261006.ipynb`, and his tutorial suggestion
is implemented in `docs/content/user/cookbook/molecular_workbench.ipynb`.
The new tutorial passes all 21 executable cells; the linked Interactions
notebook is refreshed, 29 static-runtime checks pass and the strict Sphinx
build succeeds. This review does not clear the distinct remaining 1.0
package/CI gates.
The separate [#166](archive/group_panel_unit_dom_missing_query_selector.md)
GroupPanel test DOM defect is fixed: the complete JS unit lane passes 322 tests.
[#167](archive/region_enablement_and_visibility.md) has 12 focused Python tests
and 264 passing selected follow-up tests. All 39 core browser suites pass
across 26 initial suites and a 13-suite follow-up after a stale tooltip assertion.
The once-run full Python suite returned 2,839 passed, eight failures and 23
skipped; diagnosed failures pass selected follow-ups, without a second full run.
[The enablement receipt](region_enablement_20261006.json) preserves these limits.
Keep these direct human
observations separate from automated evidence in
[the current review](human_usability_review_20261006.md).

**Previous coordinated source handoff (2026-10-06): validated before #168.**
Fixed Viewer commit `c046fca173f501c6e259761ef8f3d6b1825f17e8` passes exact
source-pair run `37441973999` against MolSysMT
`5e2721691b6a3c175406a8e4c0926dfb7b160671` on Python 3.14.7: Linux
**2,819 passed/27 skipped**, macOS **2,792 passed/54 skipped**, Windows
**2,793 passed/53 skipped**, zero failures. All three installed-source builds,
`pip check`, origin/native-resource audits and real integration pass.
The real local Mol*/WebGL2 browser lane also passes **39/39 core suites**,
including 17 Interactions calculation forms. Exact native job identities,
local provider provenance and excluded scope are retained in
[the handoff receipt](source_pair_handoff_20261006.json).

These fixed identities preserve the earlier handoff. The subsequent #168
query-vocabulary integration uses a newer exact provider commit and needs its
own completed native/browser/notebook evidence before the next coordinated
staging preparation. Source handoff precedes compatible package qualification
and does not depend on a provider release arriving first. The separate public
CI/core-browser runs still fail with the old provider. No tag or 1.0 clearance
is created.

**CI environment repair (2026-10-06): #161/#162/#163 resolved in source.**
RDKit is now declared in both scientific test environments and the local
development recipe. The guard rejects its removal from each of the three
recipes; the distribution module passes 19 tests and the real Interactions
family module passes 30. The earlier Python 3.14 source-pair qualification used MolSysMT commit
`5e2721691b6a3c175406a8e4c0926dfb7b160671`, with its own runtime floors,
Node 22 and immediate `pip check`. Public dependency floors are unchanged.
See [the resolved bug record](archive/scientific_test_environments_missing_rdkit.md)
and [the source-pair baseline](archive/extend_python_support_to_3_14.md#current-scientific-source-pair-baseline--2026-10-06).

The once-run complete regression returns **2,820 passed, 23 skipped and one
failed guard**, in 556.22 s. #162 identifies a profiler that counted SMonitor's
shared wrapper as full serialization. It is corrected with an unwrapped target
and a real serialization positive control; its 22-case scene module passes.
The complete suite was not repeated. Preserve this distinction in
[the receipt](ci_environment_repair_20261006.json); the later hosted full-suite
confirmation above supplies the clean source verdict.

The first hosted source-pair run `37438220076` installs the pair on all three
native platforms and collects its scientific cases without the RDKit defect.
All three full suites expose an OpenMM omission for complementary AMBER
files (#163) and a link to the untracked local design mockup (#114). The
follow-up declares OpenMM in test/development recipes and links the tracked
Studio design record, preserving the scratch artifacts. A clean-checkout
reference guard now rejects existing untracked targets. The 47-case local
AMBER/distribution/link selection passes; exact hosted confirmation above
closes [#163](archive/amber_test_environments_missing_openmm.md). The public
core lane still fails on absent `molsysmt.h5msm`, and the
experimental Qt lane fails to create WebGL; neither is the repaired RDKit defect.
Exact job counts, diagnostics and the bounded follow-up are in
[the hosted record](ci_hosted_followup_20261006.json).

The preceding audit identified three separate hosted causes: missing RDKit
during Python collection; published MolSysMT 0.22.4 missing Interactions/H5MSM
in core-browser and notebook consumers; and the stale Whole mask notebook
example (#160), deferred to the final public documentation block. Fixing the
first cause does not close the other two. Source-level provider #312/#313 and
mixed-SDF qualification are complete; compatible published-provider and exact
installed/hosted candidate qualification are the current release blockers.

**Scientific usability corrections (2026-10-04): #158/#159 resolved in source.**
The real widget review found missing query activation and display selections
silently limiting scientific calculation. Studio now activates successful
correlated queries through the public selection owner and offers separate
all/A/between calculation scopes. Real Mol* browser guards verify 20 calculated
observations with one displayed, explicit restrictions and all 17 scientific
forms; the final lane passes in 155.557 s. The once-run complete source regression
passes **2,812 tests, 23 skipped**, in 606.81 s, in `molsyssuite@uibcdf_3.14`;
Ruff, TypeScript and official runtime rebuild pass.

MolSysMT #312/#313 are now closed at `577d0ab32`, present locally. Direct
caffeine SDF loading and real 1VII/caffeine batch/progressive composition pass
(620 atoms), with identical coordinates, source/base-region records, state,
region undo/redo and MSV sessions. The five-case identity-prevalidation guard
passes after correcting its negative fixture for the provider's new missing-parent
semantics; a dated correction is appended to #157's archive. No provider edits
are made here. See [the follow-up](scientific_usability_review_20261004.md) and
[its receipt](scientific_usability_review_20261004.json).

**Next:** qualify a compatible published provider and the exact installed/hosted
candidate. #151's source-level provider blockers are removed; its existing
published-artifact qualification remains partial. Public documentation follows
functional closure. The 0.24.0 recommendation stands; no tag or installed/hosted
certification is created by these source results. Earlier dated observations
retain their own inputs and are superseded by this handoff where indicated.

The source commit is `c598d2f2`, pushed without a skip marker. Its initial
hosted policy check exposed formatting debt: 88 files are normalized with pinned
Ruff 0.16.5 and identical before/after ASTs, preserving functional evidence.
The hosted notebook lane also exposes the published-provider block and the stale
Whole mask example now tracked as #160 for the final documentation block.
See the follow-up above and `format_policy_followup_20261004.json` for the
distinction between functional qualification and remaining hosted evidence.

**Candidate identity correction (2026-10-04): #157 resolved in source.**
Initial, replacement and composite loads validate public atom identities on the
detached candidate before committing it. Five targeted guards pass, including
malformed native input and real progressive/batch protein–caffeine refusal.
The prior system, coordinates, scene objects, source maps, analyses and undo/redo
remain intact, and its session still round-trips. The once-run complete source
regression passes **2,808 tests, 23 skipped**, in `molsyssuite@uibcdf_3.14`;
Ruff and diff checks pass. See [the resolved record](archive/mixed_partial_hierarchy_load_breaks_scene_state.md)
and [the scientific review receipt](scientific_use_review_20261004.json).

**Next at that checkpoint:** obtain the public MolSysMT fixes for #312/#313, then qualify successful
mixed-source loading. Safe refusal resolves the consumer preparation defect;
it does not establish feature availability. MolSysMT's unrelated local work is
preserved. No version tag or new installed/hosted certification is claimed.

**Scientific-use review (2026-10-04): bounded workflows pass; mixed SDF remains open.**
The reviewed source and devguide reconciliation are pushed at `0dea171d` and
`cdbf52b3`. Four real PDBs (7,953 atoms) agree between batch/progressive loading;
source visibility, isolation and session restoration pass. Real pentalanine,
periodic images/Å, solvated villin and 2HGR candidate calculations pass, along
with public Interactions save/import/repeated extraction and offline HTML
readiness in actual Chromium/WebGL2. The scientific review found SDF count
dispatch failure (uibcdf/molsysmt#312) and mixed missing-group getter failure
(uibcdf/molsysmt#313). The latter also exposes a Viewer candidate-prevalidation
gap (#157): loading can accept a scene that later cannot export state/history.
These failures are reproduced and reported, without provider patches or invented
hierarchy. See [the review](scientific_use_review_20261004.md).

That review's preparation finding is corrected in the follow-up above.
**Next:** address the two provider defects, then qualify the repaired
mixed-source workflow. A minor version **0.24.0** is recommended; no tag was
created. Compatible published dependencies, exact-artifact/hosted gates, final
public documentation and human observations remain. Older passing results retain
their original input boundaries.

**Reviewed source integration (2026-10-03): committed and pushed.** Commit
`0dea171db750c289e6b1f85c2407f91f3ce58f4a` integrates the accumulated public
API, Interactions, scene corrections and composite loading. The final once-run
source regression passes **2,805 tests, 23 skipped**, in 510.35 s, explicitly in
`molsyssuite@uibcdf_3.14` (Python 3.14.7). Ruff, TypeScript and the official
runtime rebuild pass. All **715/715** public callables remain digested, with
explicit `skip_digestion=False`; 441 named digesters have no missing entries.
Review additionally corrected repeated-structure Interactions display transfer
(#156), including current-frame, source-map and session guards. The pre-existing
ACKREDIT stash and three sandbox mockups remain preserved.

This was an internal `[skip ci]` integration using the existing deferred route.
GitHub accepted the maintainer's direct push through its branch-rule bypass;
required hosted checks are not certified by that operation. Published MolSysMT
0.22.4 lacks Interactions. Compatible published dependencies, exact installed
artifacts and hosted-candidate checks remain release gates. The prior 39/39
core-browser and installed results below retain their original inputs; the new
transfer fix has source qualification, not a newly built installed-artifact
claim. See [the review](integration_review_20261003.md) and its
[machine-readable receipt](integration_review_20261003.json).

The next steps are developer-guide reconciliation, assessment of a new minor
version, and representative scientific-use review. Do not tag as a development
checkpoint or infer 1.0 readiness from this integration. Public documentation
remains the last functional-closure block.

**Earlier integration completion (2026-10-03, before reviewed commit): local gates pass.** The corrected
source candidate passes **2,800 tests, 23 skipped** in 489.46 s. The prior installed
wheel passes **2,791 tests, 25 skipped** in 579.31 s; that complete installed run
precedes #155. The latest box-verified wheel passes **68 installed loading/cell
cases**, and its real published-provider guard passes separately. All **39 core
browser suites pass under their normal 180-second deadline**, with no skip
opt-out or local deadline override. Lifecycle, scientific geometry and all 17
calculation forms remain mandatory. #154 and #155 are fixed and guarded locally;
their records stay partial until product publication. The newer editable provider
has closed #307/#309: partial H5MSM composition works through all six atom/frame
selection combinations, without a Viewer scientific composer.

The latest artifact is `0.23.4+76.g924da3a3.dirty`, SHA-256
`24f9adf4235d4d57250d508e48d172f1f4a8c02a1e6fcca1a3c1b4e58251d190`;
614 packaged Python sources match the product tree and runtime-version validation
passes. The experimental installed provider remains `0.22.4+122.g396e6979f`.
Published MolSysMT 0.22.4 still cannot initialize the cell in this route and lacks
Interactions; the safe-error guard is not feature availability. A compatible
published provider, reviewed product commit and exact-source installed/hosted
matrix remain before publication. No product commit or push has occurred.
Standalone/remote scopes and explicit skips retain their limits. Evidence and
artifact distinctions: [`integration_completion_20261003.json`](integration_completion_20261003.json).

**Studio loading slice of #151 (2026-10-03): implemented locally and verified.**
System now offers explicit independent/complementary inputs, add/replace/append,
labels, atom/frame selectors and ordinal pairing. The empty-view welcome action
opens it. Paths must be available to Python; no browser-upload transport is
introduced. Exported browser-only views omit the form. The public load owner
performs scientific preparation; matching runtime acknowledgments preserve the
draft and permit retry. Studio stays open during a pending system rebuild.

All 18 new Python guards pass. The once-run complete Python regression passes:
2,783 passed, 23 skipped in 470.79 s, outside the sandbox in
`molsyssuite@uibcdf_3.14`. JS passes 320 cases; final affected Studio modules pass
39 after the visibility correction. TypeScript and runtime builds pass. The
extended real-Mol* composite suite verifies mixed loading, retry, progressive
addition, replacement, complementary Amber forms, append and nonconsecutive
multi-frame pairing, alongside session/extraction/source visibility. Actual
acquisition of four PDB IDs gives 3,017 atoms/four sources/four regions; adding
a native demo gives 3,039 atoms/five sources/five regions.

The original partial-H5MSM extraction failure is preserved in
[`studio_loading_20261003.json`](studio_loading_20261003.json). The newer editable
provider repairs both extraction (uibcdf/molsysmt#307) and composition
(uibcdf/molsysmt#309). Current positive and older installed refusal semantics,
full regression outcomes and artifact boundaries are in the latest integration
completion above. #151 remains partial for publication and exact-candidate gates.

The earlier #151 slices are implemented locally: [whole-only base-region
visibility](region_visibility_20261003.json), [persistent isolation](region_isolation_20261003.json),
[explicit composite loading](composite_loading_20261003.json),
[durable source transfer](source_records_20261003.json) and
[controlled box assignment](box_assignment_20261003.json). Their scoped guards,
renderer observations, compact-map benchmark and dated regression boundaries
remain in those records. The source-transfer full attempt was interrupted by
ENOSPC; the controlled-box attempt completed with one corrected inventory guard.
The later complete Studio regression above passes on the recovered temporary
filesystem. Each older record retains its original outcome and boundaries.

**Integration follow-up (2026-10-03): local qualification in progress.**
Development now uses the principal maintainer's required
`molsyssuite@uibcdf_3.14` environment explicitly (Python 3.14.7). Viewer and
MolSysMT import from their local checkouts. Provider HEAD is
`bd65456e0ca994f4a92800bda5d23325c999a673`; its unrelated local work is preserved.
Thirteen design guards and 179 affected Python cases pass there (three explicit
environment-dependent skips). All 17 real Interactions calculation forms pass
in Chrome outside the executor sandbox. The complete core lane was interrupted
at the principal maintainer's request to pause for the #151 design discussion:
19 suites passed and Interactions was in progress. It used the existing local
600-second budget, justified by the measured six-minute forms workload; neither
a complete core pass nor the default 180-second budget is certified here.

The earlier integrated Viewer wheel is `0.23.4+71.g3b475639.dirty`; all 608 packaged
Python sources matched the working tree at that qualification. It does not
contain the later region-visibility changes. Its runtime version validator
passes. The same wheel passes 13 design guards and 114 ordinary public workflow
cases with published dependencies; the experimental installed pair passes
23 design/Interactions cases, 68 collection corrections and four CLI guards.
The once-run full installed regression failed (2,583 passed, 15 failed,
44 errors, 25 skipped). Disk exhaustion, qualification-copy omissions and a
native CLI crash are retained in the evidence; scoped recovery is not a passing
full run. The fixture namespace defect #153 is fixed locally with an installed
subprocess guard. Source browser bridges do not establish strict wheel-only
qualification. See [the integration record](integration_qualification_20261003.json)
and [artifact follow-up](installed_artifact_qualification.md#integrated-design-candidate--2026-10-03).
No product commit or push has occurred. Compatible published-provider and
exact committed-candidate gates remain open.

**Multi-source completion remains open:** the authorized loading slice is above.
Loading, source transfer, controlled box assignment and Studio parity are
implemented with qualification limits above; integrated/artifact evidence and
compatible published-provider boundary remain before #151 closure.

**Final design corrections (2026-10-03): implemented locally; candidate
qualification pending.** #146–#150 cover coordinate annotation lifecycle and
rendering, system identity/cache correctness, validation before replacement,
Style ownership and numeric trajectory plot axes. The new #151 records the
principal maintainer's required discussion of batch/progressive loading of
multiple PDBs, PDB IDs or compatible forms. Settle its minimum before freezing
the API. Follow [the current design closure order](final_design_closure_20261003.md).
Public documentation remains last; existing provider/artifact gates still apply.

**Evidence for this block:** 13 new design guards pass; the scoped identity and
scientific correction selection passes 90 cases; reporting/public API checks
pass 198. The single complete Python attempt returned 2,598 passed, 38 failed
and 26 skipped. All 38 failures were the missing-hierarchy identity regression
and pass after its correction; no second complete attempt or final candidate
pass is claimed. The complete JS attempt passed 313 cases; final changed
annotation/trajectory/plot cases pass an 18-case selection outside the sandbox.
Real Mol* Annotations, Studio Annotations and numeric trajectory plot browser
suites pass. Runtime/harness builds, TypeScript and reviewed-source Ruff pass.
All 713 public callables retain digestion and explicit bypasses. The 42 queued
records agree with GitHub. Exact counts, commands/artifacts, source hashes and
remaining integration gates are in
[the retained evidence](final_design_closure_20261003.json).

**Public workflow completion (2026-10-02): implemented and locally verified.**
Four authorized items are now in the working tree: bounded public Interactions
pages independent of rendering (#142), retained multi-card trajectory plots
with state/session/transfer and structure-axis validation (#143), native complete
named-analysis H5MSM save (#144), and per-observation selection/focus in Python
and Studio (#145). Their reports remain partial pending product integration and
supported-candidate qualification. Scientific save preserves sparse coverage,
parallel/grouped observations, units and periodic images. Observation actions
reject stale identities before changing selection/camera. Focus uses canonical
system coordinates. Plot hide/close retains data, clear removes it, and known
extraction maps values/x/events even for repeated or nonconsecutive frames.

**Validation of this source snapshot:** 87 initial focused cases passed; the
single full Python attempt returned 2,576 passed, 20 failed and 26 skipped.
All 20 failures involve sandbox socket/browser restrictions; the five affected
modules subsequently passed outside the sandbox (53 passed, one explicit GPU
skip). A later public API/new-regression selection passed 236 cases; the final
plot/load/edit integration selection passed 38. No second full run or green
final-candidate suite is claimed. JavaScript's complete attempt returned 309
passed, three failed; two obsolete hide expectations and the missing close-event
manifest declaration were corrected and their six scoped checks pass. Runtime
and harness builds, TypeScript and the reviewed-file Ruff check pass. Real
Mol* trajectory-card and complete Interactions subpanel browser suites pass,
including the new row actions, 20 family scenes and 17 calculation forms.
The public inventory has 713 digested callables, explicit bypasses and 437
argument digesters, with no omissions. Evidence and source hashes:
[public workflow record](public_workflow_completion_20261002.json).

**Earlier provider qualification (2026-10-02):** clean experimental MolSysMT commit
`396e6979f3f686b110431f18bba0d41933ce71e2` was installed in the then-used
environment (Python 3.14.7, Pandas 3.0.6, NumPy 2.4.6). This is source Viewer
validation, separate from the earlier installed-wheel qualification using
NumPy 2.5.3. Provider issues uibcdf/molsysmt#288 and #289 remain verified and
closed; earlier installed checks and preserved failure/correction records live
in [the installed follow-up](installed_artifact_qualification.md#provider-invalidation-guards-and-installed-follow-up--2026-10-02)
and [the invalidation record](interactions_invalidation_20261002.json).
Published MolSysMT 0.22.4 still lacks the required Interactions APIs. #114/#140
remain partial for compatible published dependencies, a committed candidate and
exact-candidate installed/core CI evidence. Headless browser correctness does
not qualify GPU throughput or all native platforms. Scientific save's hard-link
publication still needs native filesystem qualification.

**Next:** finish the supported-provider/publication boundary, integrate the
preserved product work through reviewed commits/direct main pushes, reconcile
public documentation last, and run exact-candidate release gates plus the agreed
final human/design review. No product commit, push or release occurred in this
block. Preexisting work is backed up and preserved; local/remote main were at
`f2b148722e32e2f83bc690e51e6aa622b2e31294` at the last synchronization.


**Interactions family API (2026-10-01, local product working tree):** #140
adapts the nine implemented experimental MolSysMT families through explicit
namespaces (`view.interactions.hbonds.get_hbonds`, etc.). Every getter has a
closed signature, ArgDigest and `skip_digestion`; shared calculation coordination
is private. Scientific analyses are named/stored independently from
`view.interactions.add()` visual sets. Both water orders, compound charge/ring
centroid guides, halogen roles and metal candidates are supported without
discarding scientific participants. Occurrences and drawn segments are counted
separately. Evidence-label interning is canonicalized for H5MSM signatures.
The calculation API is now family-only: both old manager-level `compute_*`
methods have been removed and all executable consumers migrated, including the
scientific tools and notebook. That cleanup passes 77 focused tests; the public
inventory now counts 709 digested callables with explicit bypasses and no missing
argument digesters. The public-provider compatibility probe also passes.
**Studio controls (2026-10-02):** calculation now uses criterion selectors,
quantities with units, angular intervals, ring geometry and water order instead
of a parameter JSON editor. Scientific drafts have stable context identifiers
for focus restoration. The Python angular-interval boundary now builds the
single vector quantity required by the provider. The 16 new control tests and
the once-run JavaScript suite (312 passed) precede the focus fix; browser checks
then verified all 17 real form calculations across scoped correction runs.
The initial browser invocation exposed those defects; scoped corrections
verified the remaining cases. The subsequent complete Interactions E2E now
passes as recorded in the current checkpoint above.
The isolated provider wheel at commit `df1a298e70a419a8f04562f8fb9ffaa92abb3be1`
passes 30 focused Python checks and that block's full Python suite:
**2,533 passed, 23 skipped, zero failures** (322.31 seconds), run once outside the
sandbox after the vector fix. JUnit records are
`/tmp/msv-interactions-controls-python-full.xml` and
`/tmp/msv-interactions-controls-python-targeted.xml`. Skipped external/GPU cases
retain their qualification limits. Runtime/harness builds and Ruff pass.
The expanded real Mol* Interactions suite passes, including 20 new calculated
and restored scenes. #140 remains partial: code is uncommitted, compatible
published-provider and whole-product publication CI remain pending. See
[the current plan](interactions_pre_1_0_plan.md#family-api-update--2026-10-01)
and [the detailed record](archive/align_interactions_with_molsysmt_families.md).
The sibling editable MolSysMT and prior Viewer work have been preserved.

**Direct-main CI qualification (2026-10-01):** `main` and `origin/main` are
at `1cf7826d4c343bb9f517f2244a4f7ca83f909c52`, with executable changes
qualified at `ca6a3cda9eefcbd878775bcced8e21e7cb9bc069`. Main pushes now trigger the
Python 3.14 source-pair lane (#137), while manual frozen-candidate tag checks
remain intact. Actual execution exposed and corrected an obsolete provider
pin (#138) and native Windows inventory separators (#139). The default is the
published MolSysMT 0.22.4 source commit, without relaxing the declared floor.
Focused qualification passes 187 checks for the provider update and 173 for
the path correction. Run `36926313726` passes the installed-source audit on
all three platforms and completes the full suites: Linux **2,297 passed,
17 skipped**; macOS **2,290 passed, 24 skipped**; Windows **2,291 passed,
23 skipped**. Native metadata confirms audit, Rust/resources, native-path
guard, installed-pair integration and full tests actually executed in each
job. Normal CI `36926313560` and core E2E `36926313665` also pass at the same
executable commit. #137, #138 and #139 are closed and archived; the closure
protocol passes 127 tests; reporting in the restored full working tree passes
144. Synchronization preserved all 287 original work paths outside the three
intentionally updated indexes; this checkpoint was then updated. Product
changes remain uncommitted and require separate publication qualification.

**Release-tool publication (2026-10-01):** the independent dependency and
exact-candidate evidence block (#106, #103, #134 and the #133 integration)
reached `main` by direct push at `518728496525cc36c2b42afb92371432b75f1bcf`.
Its clean publication checkout passes **2,284 tests, 15 skipped**, exit 0,
against public MolSysMT 0.22.4, plus 272 focused checks. This is evidence for
that source subset; it excludes the larger uncommitted product changes.
A synchronization of attribution guides arrived during qualification; after
incorporating it, 161 affected reporting/dependency/configuration checks pass.

The preparation exposed and resolved #136: repository inputs on evidence
actions no longer become source checkouts. Its 32-test guard retains rejection
of actual undeclared and duplicate checkouts. All 318 original changed or
untracked paths retain their exact content/deletion after synchronization.
No package release or promotion occurred. The complete scientific/product
publication still needs a compatible public Interactions provider (#114);
the latest GitHub Release inventory continues to identify MolSysMT 0.22.4.

**Ecosystem and CI closure (2026-10-01):** `uibcdf/molsysviewer#116` is
verified and closed with actual CI, nightly, PR and protection evidence.
`uibcdf/molsysviewer#110` and its last support boundary, #98, are resolved.
Support libraries and developer tools are adopted for the reviewed boundaries.
Scalar colors retain physical quantities, require compatible units on explicit
physical ranges, and keep bare data unit-free. See
[`units_and_quantities.md`](units_and_quantities.md) and
[`python_ecosystem_policy_adoption.md`](python_ecosystem_policy_adoption.md).

The last complete source attempt returned **2,480 passed, 23 skipped, one
failed**, exit 1. The existing B-factor fixture now supplies units; the final
focused run passes 24 tests. No second complete run or new full-suite pass is
claimed. All 296 native JS tests and the runtime rebuild pass. PR #135 was
updated to `84cbc6bf`, passed CI `36907639608`, core E2E `36907639873`
and all three Python 3.14 cells in `36907639590`, then merged into `main`
at `12faa16b`. The scoped tooling changes are published; the other working-tree
changes are preserved. Local integration checks pass 186 tests. Development
with the principal maintainer continues through commits and direct pushes;
open a PR only when the user requests one, as recorded in root `AGENTS.md`.
Next: published Interactions provider (#114), repaired installed artifacts
(#101), public documentation last, then final-candidate and human evidence.

**Dependency-contract checkpoint (2026-10-01):**
`uibcdf/molsysviewer#106` is resolved in the working tree. The read-only audit
derives runtime constraints and Python bounds from `pyproject.toml`; the route
inventory covers recipe, runtime environments, packaging-only exclusions and
the exact source-pair provider. It runs before packaging, first in the release
gate and in metadata CI. Source-pair CI additionally checks installed provider
version, local origin and clean requested commit before scientific consumers.
This hosted invocation now executes on main pushes: run `36926313726` passes
the installed-source audit on Linux, macOS and Windows. Complete native/source
qualification is tracked in #137, #138 and #139 above.
See [the dependency contract](dependency_contract.md).

All **29 auditor tests** and **62 related packaging/release tests** pass. The
single complete source regression passes **2,464 tests, 23 skipped**, exit 0
in 316.90 seconds, with the isolated MolSysMT export fixed at
`ece35e622fc3f26c57f5261088fa07a39f081aca`. This also verifies the corrected
numeric-template fixture from #107. Log:
`/tmp/msv-dependency-contract-full-python-20261001.log`. Public floors, the
MolSysMT CI source pin and scientific behavior remain unchanged.

The current developer-guide handoff and release plan are reconciled below.
The later ecosystem/CI checkpoint above completes that review. Qualify a frozen
candidate's repaired Conda/Windows artifact (#101), compatible published
Interactions provider (#114), required hosted evidence and human workflows.
Public documentation remains last; no candidate was published here.

**Diagnostic-template checkpoint (2026-10-01):**
`uibcdf/molsysviewer#107` is resolved in the working tree. All 48 catalog codes
have renderable templates; the completeness guard now starts from the entire
catalog. Real emission checks preserve context and render all six repaired
diagnostics in the five SMonitor profiles. The official integration verifier
passes all four checks. Code metadata and recovery behavior are unchanged.

The complete source attempt returned **2,433 passed, 23 skipped, one failure**
(exit 1, 317.91 seconds): the generic template fixture supplied strings for new
numeric format fields. After correcting that fixture to supply actual numeric
types and respect format specifications, both affected modules pass **95 tests,
14 skipped**, exit 0. No second full run was performed; a fresh all-green full
suite is not claimed here. Details and logs are in
[the archived #107 record](archive/emitted_smonitor_codes_lack_templates.md).
The later ecosystem checkpoint resolves #110. The dependency
floor/source-pin audit (#106) is resolved above; qualify a candidate for the repaired
Conda/Windows (#101) and compatible Interactions (#114) gates. Public
documentation remains last.

**Shared public-verifier checkpoint (2026-10-01):**
`uibcdf/molsysviewer#133` is resolved. Existing hosted run `36860171883`
at adoption commit `a8aa669c` successfully calls the pinned common verifier
and uploads independent evidence for the exact public noarch file. GitHub ZIP
digest/run/commit association and the `molsyssuite.public-conda@1` report were
checked. The whole run fails because Windows reproduces #101's missing
`molsysviewer` launcher; that defect remains partial and now reproduced.
No workflow dispatch, package upload or promotion was performed here.

The local branch incorporated ten published main commits by fast-forward with
automatic preservation of tracked work. Archive/generated-index conflicts
were resolved; product/docs tracked bytes match the preserved autostash
`d0a4fb2c`. The candidate/promotion tools now import successfully after removing
their dependency on the deleted local verifier. Existing installed artifact
bindings retain exact builds, MD5 and SHA-256 for both channels, while shared
public verification is called by its owner workflows. #134's gate is preserved.
The final focused slice passes **114 tests**; complete source regression passes
**2,418 tests, 20 skipped**, exit 0 in 295.06 seconds, with the previously
qualified isolated MolSysMT export fixed at `ece35e622fc3f26c57f5261088fa07a39f081aca`.
Log: `/tmp/msv-shared-verifier-full-python-20261001.log`. Public documentation
remains deferred. Diagnostic templates (#107) and the dependency-floor audit
(#106) are resolved above; the next release work requires a frozen candidate
for the repaired Conda/Windows and compatible Interactions gates.

**Promotion-gate checkpoint (2026-10-01):** `uibcdf/molsysviewer#134` is
resolved in the working tree. Promotion shares the current four-platform pair
coverage/scientific-step checks and requires a successful staged Windows
launcher run matching the Viewer commit, version, build and SHA-256. Windows
dispatch must use a branch/tag at the candidate SHA. The operator contract is in
[the release evidence guide](release_gate_evidence.md#exact-file-promotion-and-windows-launchers).
The 103 focused tests passed; the complete source regression passed **2,402
tests, 20 skipped**, exit 0 in 307.36 seconds. To keep the provider fixed during
concurrent MolSysMT work, that run used an isolated export of committed
`ece35e622fc3f26c57f5261088fa07a39f081aca` with its existing native extension.
Exact identities and logs are in the archived #134 record. The final workflow
guard and metadata were checked separately after strengthening its assertions.
No repaired candidate has passed hosted Windows yet, so #101 remains partial.
The current changes still need a frozen candidate before staging/public
certification. Shared public-verifier adoption (#133) is resolved above;
public documentation remains deferred.

**Release-gate checkpoint (2026-10-01):** `uibcdf/molsysviewer#103` is
resolved. The verifier now assesses the exact candidate rather than printing
an unconditional Conda blocker. Staging pair, public pair/channel state and
hosted core E2E are separate checks; each binds versions, builds, commits,
run attempts and the actual installed environment artifacts. ZIP and installed
MD5 identities are tied to GitHub/channel SHA-256 records. Missing evidence
blocks, contradictory evidence fails, and declared pre-1.0 exceptions remain
nonzero rather than becoming passes. Strict 1.0 rejects exceptions. See
[the local evidence contract](release_gate_evidence.md).

Fresh complete regression: **2,370 Python tests passed, 20 skipped**, exit 0
in 311.70 seconds. This closes the interrupted collection evidence gap from
#131 below. The 56 focused release tests and all 18 guard mutations also pass;
mutations restore exact source bytes/timestamps. A real historical public
environment verifies the archive, installed coordinates and live channel
bindings, without certifying the current candidate. MolSysMT remained clean at
`ece35e622fc3f26c57f5261088fa07a39f081aca` before/after; its checkout was not
modified. Log: `/tmp/msv-release-gate-full-python-20261001.log`.

This task changes Python development tools/tests and internal records, with no
TS/runtime product change. Earlier JS/core/performance results remain separate
evidence. The current dirty tree still has no frozen release candidate, and
the missing-candidate CLI correctly reports three blocked evidence steps with
exit 2. Next technical block: the repaired Conda artifact and exact Windows
launcher observation (#101); compatible published Interactions qualification
remains #114. Public documentation is still deferred until functional closure.

**Installed package checkpoint (2026-10-01):** the current local Viewer wheel
passes **182 selected tests** with public MolSysMT 0.22.4 and published support
packages in an isolated Linux/Python 3.14 environment, including eight real
offline Chrome HTML checks. Molecular imports resolve exclusively to installed
site-packages; pip requirements and Python/runtime/wheel versions agree. The
installed provider probe passes ordinary views and explicit refusal of the
unavailable Interactions backend. Exact artifact hashes, versions, commands and
scope are in [the installed qualification record](installed_artifact_qualification.md).
No sibling package or dependency floor was changed; #114 remains partial.

`uibcdf/molsysviewer#131` resolves test helper imports in installed and ordinary
collection modes. The original 89 affected development checks and 59 lifecycle,
teardown and addon checks pass; the latter also pass installed. The required
full development attempt stopped at two bare `conftest` imports during
collection. Those imports and the function-local addon reference were fixed;
complete collection now passes. This is not a new passing full-suite result.
The later 2,370-pass complete regression is recorded above; the preceding
2,330-pass product regression below remains separate evidence.
Public documentation remains last. Next: qualify Interactions when its
compatible provider is published, then reconcile the final support promises
and freeze a candidate for its own complete gates.

**Public HTML checkpoint (2026-10-01):** uibcdf/molsysviewer#128–#130
are resolved. Shared non-inline exports carry a versioned scene sidecar,
readiness follows strict complete restoration and a new Mol* draw, and Studio
receives the current authoritative panel summaries. Actual offline inline and
HTTP shared artifacts preserve regions, annotations, measurements, shapes,
selections and periodic hydrogen-bond geometry across three frames. Invalid
sidecars/restoration reject visibly; Python-owned controls explain their session
requirement without changing the saved scene. Six guard mutations fail and
exact source/runtime are restored. Public documentation remains deferred.

Fresh local evidence: **2,330 Python tests passed, 20 skipped**, exit 0;
**293/293 JS units**, TypeScript checking, regenerated runtime, **36/36 core
browser suites**, and both performance harnesses pass. The artifact suite also
passes after adding explicit format/messages rejection and restoring the schema
guard. Logs are `/tmp/msv-html-full-python-20261001.log`,
`/tmp/msv-html-js-unit-detail-20261001.log`,
`/tmp/msv-html-core-e2e-20261001.log`,
`/tmp/msv-html-final-artifacts-20261001.log` and
`/tmp/msv-html-final-performance-20261001.log`. Tests use canonical Python
3.14.7 and Chrome/SwiftShader, with no browser skip opt-out. Provider HEAD was
observed at `c6e02d930297990cbd0f0023eea5e7e271c31e92`, with independent
ongoing changes preserved. This is development-checkout evidence, not a
published-provider or frozen-candidate qualification. The ordinary installed
package check is now recorded above; compatible scientific-provider artifacts
remain pending. Documentation follows
functional closure. Shared-runtime local-file restrictions remain #39;
standalone is experimental and remotes remain post-1.0.

**Public persistence checkpoint (2026-10-01):** `uibcdf/molsysviewer#127`
guards rejection of invalid session scenes before an existing destination is
replaced. The isolated scene restoration borrows the incoming MolSys rather
than copying the trajectory, and closes its temporary widgets on both success
and failure. A failed newly allocated destination is also closed. The guards
preserve system and handle identity, scene, coordinates, undo/redo and replay;
scientific scene tests cover incompatible signatures, units, filters and
versions. All three guard-removal experiments fail, with exact source bytes
restored afterward. A fresh full Python 3.14 run passes **2,313 tests,
20 skipped, no failures**, exit 0 in 287.11 seconds; log:
`/tmp/msv-session-full-20261001.log`. MolSysMT HEAD remained
`18cc43021a663b5c79b8aa7b51cdef5e1fe27785`, with independent provider changes
preserved. This is development-checkout evidence; published-provider and exact
candidate qualification remain pending. The session format remains
experimental. Public documentation is deferred to the final pass by the user;
the completed HTML follow-up is recorded above.

**Final design review (2026-09-30):** issues `uibcdf/molsysviewer#118`–`#124`
are closed, implemented and guarded. Annotation creation is now only
`view.annotations.add`; `uibcdf/molsysviewer#125` extends the public inventory to
exported class methods and returned scene handles. All 699 reachable ordinary
callable routes have ArgDigest and explicit `skip_digestion=False`, with no
exemptions or missing named digesters. Eight guard mutations fail as intended
and the exact source bytes were restored after each experiment.

**Validation checkpoint after the corrections (2026-09-30):** a fresh complete
Python run including the four real scientific checks passes **2,296 tests,
with 20 skips and no failures**, exit 0 in 274.18 seconds. It used canonical
Python 3.14.7 and PySide6/Qt 6.11.2, outside
the sandbox with its matching `CONDA_PREFIX`. The skips include explicitly
unselected Chromium/GPU checks and unavailable test branches; they are not
certification of those paths. The four scientific checks passed before this
full run; the preceding documentation validation passed 2,292 tests and the
42 selected public-contract/scene/documentation tests. No
`DigestNotDigestedWarning` appears in the full report.

A **clean strict Sphinx build passes without warnings**, exit 0. The six
heading warnings are corrected in `uibcdf/molsysviewer#126`: the historical
design subsections now use H2, and the home notebook has an H1 title and its
four governed anchors. Its existing H2 sections, examples and outputs are
preserved. Sphinx ran in the existing Python 3.13 documentation environment;
the canonical Python 3.14 environment does not have Sphinx installed.

Commands, both from the repository root with the relevant environment active:

```bash
python -m pytest --receptor=llm tests/
sphinx-build -E -a -b html -W --keep-going docs /tmp/msv-validation-20260930-docs
```

Local logs are `/tmp/msv-real-interactions-full-20260930.log` and
`/tmp/msv-validation-20260930-sphinx.log`. This validates the uncommitted
working tree based on `6f49013c80c7a10eb09a1220b2236d879d8ecd5a`, with
MolSysMT imported from its development checkout. It is not a published-provider
or frozen-artifact qualification. Earlier design-review evidence remains:
JS 293/293, TypeScript checking, runtime rebuild, core browser 36/36 and the
message/region performance checks pass. Those complete lanes were not repeated
for the subsequent documentation and qualification-tool changes; the expanded
Interactions browser case passes separately with actual calculated links and
restored-session geometry. The earlier design-review full Python
run had nine failures; they were corrected and checked by affected selections
before this separate validation task. A frozen 1.0 candidate still needs
its own complete gates.

**Interactions scientific checkpoint (2026-09-30):** real sparse queries,
units/PBC geometry, complete and interactions-only H5MSM 0.5 imports and MSV
session restoration pass. A real 5,000-frame detector calculation produced
2,248 occurrences in 3.93 seconds; warm atom/frame queries took about 0.50 ms.
The solvated 4,369-atom workload produced 2,439 observations, including 299
with periodic images. Eight 2HGR sulfur proximity candidates preserve the
existing topology. See [the qualification record](interactions_qualification.md)
for exact workloads, source provenance, tests and limits.

The public channel still offers MolSysMT 0.22.4, which lacks the required
backend. Its real compatibility probe passes for ordinary views and explicit
refusal of calculation. Keep #114 partial/experimental until a compatible
provider is published and the installed-artifact checks pass. The final
four-workload source qualification used clean provider commit
`18cc43021a663b5c79b8aa7b51cdef5e1fe27785`, observed unchanged before/after;
the complete Python run occurred during its independent development work.

**Earlier Interactions working-tree evidence (2026-09-30, before the final review):** Native Interactions now includes
scientific Python workflows, tagged current-frame geometry and the Studio tab.
The review fixes protect domain picking, same-frame inspector replies, deletion
during a Mol* write and occurrence materialization budgets. The full Python
suite in the canonical Python 3.14/Qt 6.11.2 environment passed **2,235 tests**
with **20 skips**, outside the sandbox and with its matching `CONDA_PREFIX`.
JS units passed **294/294**, and the core browser lane passed **35/35** after
the Interactions addition. This supersedes earlier local full-suite failure
observations below; it does not certify a visible-window standalone host.

The requested final library-design review produced issues #118–#125, recorded above.
Interactions remains experimental under `uibcdf/molsysviewer#114` until its
published scientific backend and exact candidate are qualified. Six synthetic
combined-memory workloads are recorded in [interactions_performance.md](interactions_performance.md).
The bounded paging fallback names `uibcdf/molsysmt#264`; unrelated Sphinx public
reference warnings and cold imports were corrected in `uibcdf/molsysviewer#117`;
the final Sphinx build passes with warnings treated as errors.

The public MolSysMT 0.22.4 / MolSysViewer 0.23.4 pair is installed and
verified across Python 3.11–3.14. It is a pre-1.0 distribution
baseline, not an exact 1.0 candidate. Future native Conda candidates
exclude macOS Intel; the four supported platforms and final release
gates need fresh candidate evidence.

On Linux, the shared `molsyssuite@uibcdf_3.14` development environment
now uses official conda-forge PySide6/Qt 6.11.2. Qt-host and
MolSysMT–Viewer targeted tests pass. The UIBCDF family remains a
separate fallback, not a dependency of that environment.
Visible-window Qt and native macOS/Windows standalone validation
remain unproven. The earlier full Viewer suite was not green: three
test-environment/assertion failures were corrected and their affected
files passed, but the complete suite was not rerun.
On 2026-09-28 another full local run, launched from the older shared Python
3.13 environment, reached 83% before a native crash while importing
`PySide6.QtWebEngineCore`. That prefix mixes conda-forge Qt/PySide 6.9.3
with UIBCDF WebEngine/Qt 6.9.2 packages. It is not a green suite or a
product regression verdict; the #99, #101 and reporting-protocol selections
passed separately. The canonical 6.11.2 environment remains the relevant Qt
development baseline.
On 2026-09-28 a complete Viewer suite in that canonical Python 3.14
environment reached 100% with two Qt subprocess failures under this executor's
sandbox: Chromium aborted in `sandbox_host_linux.cc` with `Operation not
permitted`. Both exact Qt tests passed when rerun outside the sandbox with
`CONDA_PREFIX` set to the Python 3.14 environment. This is not a green
full-suite run or visible-window host certification.

The final design review is implemented. The next checkpoint is published-provider
qualification, exact-candidate gates, scientific dogfooding and first-contact
onboarding. Executable documentation coverage still has growth work; the new
Interactions tutorial runs. The local standalone host and launchers are
experimental for 1.0: visible-window Qt observations and the newer
conda-forge Qt comparison (`uibcdf/molsysviewer#113`) remain host follow-ups,
not candidate-freeze conditions. Run exact-candidate core 1.0 gates before
tagging.
The strict E2E scope is the hosted core non-remote lane; remote-session
certification is post-1.0 (`uibcdf/molsysviewer#100`).
Follow [the ordered actions below](#what-is-next), not the historical
candidate sequence in this file.

## Repository state

- On 2026-09-27 the shared Linux `molsyssuite@uibcdf_3.14` development
  environment switched from the five UIBCDF Qt/PySide 6.10.1 packages to
  official conda-forge 6.11.2. A fresh prefix created from the central
  MolSysSuite YAML and the migrated shared prefix both passed Viewer
  standalone/transport and MolSysMT–Viewer integration selections; the shared
  prefix also passed Xvfb window and SwiftShader render smokes. The recipe
  now includes `python-build` and `imageio`, and a stale macOS runner assertion
  was corrected. One full Viewer-suite run before those fixes yielded 2,132
  passed, 17 skipped, three failed; the affected files passed afterward,
  but the full suite was not repeated. Do not count this as a green full-suite
  or native macOS/Windows gate (`uibcdf/molsyssuite#52`, `#109`).

- On 2026-09-27 the standalone Qt host began migration to canonical
  PySide6/Qt 6.11.2, retaining the UIBCDF family as a fallback. Clean Linux
  Conda probes for Python 3.11–3.14 passed real WebEngine transport and
  two-generation payload delivery before the source change; targeted host
  selection tests pass after it. Windows and macOS ARM currently have solver
  evidence only. macOS Intel is now outside the supported matrix by the
  decision tracked in `uibcdf/molsyssuite#59`; previous Intel package evidence
  remains historical, not a current release gate. `#97` owns the local support contract,
  `#109` owns the Viewer migration, and `uibcdf/molsyssuite#57` remains open
  for suite-wide observation before any fork retirement.
  A manually dispatched [CI run
  36338541516](https://github.com/uibcdf/molsysviewer/actions/runs/36338541516)
  passed 7/7 at `19dadc1a0adb1ff7477fe9e7866e807b015c8f36`, including
  the Linux Xvfb Qt pipeline on canonical 6.11.2. It does not certify a
  visible-window render or a native Windows/macOS Qt host.

- Branch: `main` contains the tagged 0.23.4 release candidate and its
  post-tag fixes; the immutable 0.23.4 tag is
  `cf427942d0b08a1c5c60f262c6a6b33f248d6f8b`. The coordinated
  MolSysMT 0.22.4 / Viewer 0.23.4 pair passed both staging and public
  20-cell installed-package matrices on 2026-09-25. This is a pre-1.0
  distribution milestone, not closure of the [1.0 release plan](path_to_1_0.md).
- On 2026-09-26 the maintainers moved remote-session support and its three E2E
  scenarios to post-1.0. The already distributed code remains an unsupported
  preview; the 1.0 gate now requires the 34-scenario core browser lane, not
  remote-client or server-GPU certification (`uibcdf/molsysviewer#100`). A core
  pass must not be reported as a full 37/37 or a remote pass. The new core
  lane passed locally 34/34 on Chrome 149 with WebGL2/SwiftShader and then
  [passed on hosted Chrome](https://github.com/uibcdf/molsysviewer/actions/runs/36232475620)
  at exact commit `6b519db0f771f5edbff3e21fb0cae203a38da036` (34/34,
  2026-09-26). The first two hosted attempts reached case 34 but exposed
  asynchronous movie-camera races: `stop_movie` returned before queued writes
  settled, and `movie_playback_done` preceded the final camera write. Both are
  now guarded by `js/tests/unit/movie-handler.test.ts` and
  `js/tests/e2e/movie-playback.e2e.ts`; 294 JS unit tests and the targeted
  browser case passed locally before the hosted rerun. `CI_e2e` can also be manually
  dispatched in a separate remote-portable diagnostic mode; that mode is not
  part of the automatic 1.0 gate.
- The previously broken hosted routes now pass against public MolSysMT on
  `main`: [CI run 36233310412](https://github.com/uibcdf/molsysviewer/actions/runs/36233310412)
  passed 7/7 (six Python cells plus the Xvfb Qt pipeline), and
  [notebook run 36233310586](https://github.com/uibcdf/molsysviewer/actions/runs/36233310586)
  passed at exact commit `2bcc86b7903ff91fd78d371a91ab56ff5ec25f78`.
  Together with the hosted core E2E above, these resolve #88; they do not
  replace the visible-window Qt observation or final 1.0-candidate reruns.
- Phases 5, 6, 8 and 9 and the Phase 10 persistence slice were independently
  audited and closed on 2026-08-09. Phase 8 evidence remains in
  [`performance/representative_scale_gate_2026_08.md`](performance/representative_scale_gate_2026_08.md).
- **Gate 9 of Phase 10 is done** (2026-08-12): every public callable is digested or
  deliberately exempt, and every argument name they introduce has a digester. Phase 10 is
  4 of 11.
- Phase 7 stays `⚠ 90%`: its automated seams are complete and its two visible-window Qt
  observations are not, and cannot be done here. Phase 7's Qt remainder is
  outside the core 1.0 gate under the experimental standalone scope decision.
- `sandbox/Smoke_Test.ipynb` is developer-owned scratch state. Never stage it and
  never use it as architectural evidence.
- `molsysviewer/viewer.js` was regenerated with `npm run build:runtime`; it is a
  generated artifact, never a source file.
- **Reports are coordinated with the issue board** (2026-08-14). Documents in
  `pending_bugs/` and `pending_proposals/` carry front matter and a GitHub issue; the
  queue READMEs are generated; `devtools/release_gate.py` is gate 11's command. See
  [`reporting_protocol.md`](reporting_protocol.md).
- `python devtools/devguide_issue.py sync --check` needs the network to compare
  the issue board with front matter. Run it before a release and after closing
  or restatusing an entry. `python devtools/devguide_index.py --check` is an
  offline queue-index check and runs in the local suite.
- The shared reporting vocabulary question raised at
  [uibcdf/molsysmt#156](https://github.com/uibcdf/molsysmt/issues/156)
  is closed; consult the current MolSysSuite reporting policy rather than
  treating it as a pending decision.
- **Citation and Zenodo metadata are a checked contract** (2026-08-14).
  [`release_and_citation.md`](release_and_citation.md) is normative;
  `devtools/validate_citation.py` holds `CITATION.cff`, `.zenodo.json` and the five
  derived surfaces to one concept DOI, and is a step of the release gate.
  `prepare_release.py` updates them in one pass and `verify_zenodo_release.py` checks the
  archive afterwards, because a pushed tag does not request ingestion and the version DOI
  arrives asynchronously.
- **The MolSysMT alias seam is public and closed** (2026-08-14). MolSysViewer commit
  `5bb01b8e` builds its caller-scoped ArgDigest tables from
  `molsysmt.attribute.get_argument_aliases()` introduced by MolSysMT commit
  `4267d414f`; no normalization module imports MolSysMT private alias data. The
  `molsysmt>=0.22.0` floor is the schema boundary, and the durable rule is in
  [`digestion_and_dependencies.md`](digestion_and_dependencies.md). MolSysMT issue
  [#157](https://github.com/uibcdf/molsysmt/issues/157) is closed.
- **The ArgDigest alias-collision blocker is fixed on source `main`** (2026-08-14).
  Commit `c46cd01` rejects alias-plus-canonical and multi-alias target collisions with
  `ArgumentConsistencyError` before normalization can discard a value. MolSysViewer has
  a public regression and raises its wheel and Conda floor to the planned patch release
  `argdigest>=0.12.1`; publication of that release remains a prerequisite for clean
  installation dogfooding.

## Published pre-1.0 pair — 2026-09-25

Viewer [0.23.4](https://github.com/uibcdf/molsysviewer/releases/tag/0.23.4)
and MolSysMT [0.22.4](https://github.com/uibcdf/molsysmt/releases/tag/0.22.4)
are published GitHub Releases on their exact tested candidate commits. The
Viewer ordinary Python wheel and source `viewer.js` were checked against the
0.23.4 runtime before tagging; [#102](https://github.com/uibcdf/molsysviewer/issues/102)
records that guard. The npm runtime 0.23.4 is published and its CDN bundle
returns HTTP 200. A redundant second npm publish triggered by the GitHub
Release was corrected on `main` and archived under
[#104](https://github.com/uibcdf/molsysviewer/issues/104); it did not alter
the successful tag-push publication.

MolSysMT's [public-channel matrix](https://github.com/uibcdf/molsysmt/actions/runs/36129993869)
passed 20/20 clean installations on five platforms and Python 3.11–3.14,
with exact build-3/build-5 coordinates and public `uibcdf` provenance. The
prior staging matrix also passed 20/20 in run `36121427459`. All six exact
Conda files are public with the verified SHA-256 digests. The promotion
actions and receipt uploads passed, but their final duplicated verifier
steps exited 1 after printing the correct public URLs; the workflows remain
red and the defect is tracked by [#105](https://github.com/uibcdf/molsysviewer/issues/105),
`uibcdf/molsysmt#246` and `uibcdf/molsyssuite#48`. Do not rerun mutation
just to change a badge. Replacement read-only verification passed on GitHub
in [Viewer run 36227243079](https://github.com/uibcdf/molsysviewer/actions/runs/36227243079)
and [MolSysMT run 36227235698](https://github.com/uibcdf/molsysmt/actions/runs/36227235698).
The original shell exit mechanism is still unknown; its historical run
conclusions do not change.

The release explicitly excepts visible-window Qt and complete hosted E2E
evidence for this pre-1.0 version; [#100](https://github.com/uibcdf/molsysviewer/issues/100)
remains open and the strict 1.0 gate is not green. The stale unconditional
Conda gate message was tracked by [#103](https://github.com/uibcdf/molsysviewer/issues/103)
and is now replaced by the exact-candidate checks above, without changing the
tested tag. Both public Zenodo
records have now been independently verified. Viewer 0.23.4 has
[version DOI 10.5281/zenodo.22959304](https://doi.org/10.5281/zenodo.22959304)
in concept family `10.5281/zenodo.18072956`, with the single archived file
`uibcdf/molsysviewer-0.23.4.zip` (23,694,420 bytes,
`md5:2cfe76a5ea9ec2894964926db81c2609`). MolSysMT 0.22.4 has
[version DOI 10.5281/zenodo.22959294](https://doi.org/10.5281/zenodo.22959294)
and the source archive `uibcdf/molsysmt-0.22.4.zip`. The initial 900-second
verifiers timed out before ingestion; MT's stricter tree-tag predicate also
caused a false red and was corrected in `uibcdf/molsysmt#247`. Neither
Zenodo inventory contains the separately published Conda/npm packages.
Read-only verification reruns passed on 2026-09-26:
[MolSysMT run 36220716162](https://github.com/uibcdf/molsysmt/actions/runs/36220716162)
and [Viewer run 36220722008](https://github.com/uibcdf/molsysviewer/actions/runs/36220722008)
each reported its exact version DOI. The immutable tags were not moved.

The older 0.22.0/0.23.1 and branch-candidate sections below are dated
history, not the latest release coordinates.

## Historical 0.22.0/0.23.1 coordination — superseded by the public pair

This section records the earlier dependency-cycle diagnosis. It is not a
current instruction to stage or publish those old coordinates; the
0.22.4/0.23.4 pair above supersedes that release plan.

MolSysViewer must keep `molsysmt>=0.22.0`: that is the first MolSysMT line providing
`molsysmt.attribute.get_argument_aliases()`, which MolSysViewer imports without a
fallback. Lowering the floor would make the environment solve and the package fail at
import time.

That boundary was remeasured on 2026-09-19:

- MolSysMT workflow run `33849332945`, commit
  `e5820d4794f8ce31a1f64e345c5edf9073ade975`, published build-2 ABI3 artefacts for
  `linux-64`, `linux-aarch64`, `osx-64`, `osx-arm64` and `win-64` to
  `uibcdf/label/staging`. Each supports Python 3.11--3.13.
- The public channel still stops at MolSysMT 0.12.0 and MolSysViewer 0.7.0. A Linux
  dry-run with staged MolSysMT 0.22.0 resolves on Python 3.12 but not 3.13: MolSysMT is a
  hard dependency of MolSysViewer, and its own runtime dependency on MolSysViewer can find
  only the old interpreter-specific public artefacts. This is the publication cycle,
  reproduced rather than inferred.
- The `0.22.0` and `0.23.0` MolSysViewer tags predate the fixes for
  uibcdf/molsysviewer#88 and #89. They must not be moved, and rebuilding either tag would
  omit the fixes that make hosted CI and the package build reach the dependency boundary.
  Freeze a new candidate version from a reviewed commit before dispatch; `0.23.1` is the
  natural patch candidate, but it is not declared until that release decision is made.
- The MolSysViewer Conda core remains `noarch: python`, bounded to
  `python>=3.11,<3.14`. One package therefore serves the entire supported matrix.

The repository now carries the two missing pre-publication routes:

1. A manual Conda dispatch requires an exact SHA, a new version and a build number. It
   builds the noarch package against `uibcdf/label/staging`, runs the full recipe test,
   and uploads only to the `staging` label. There is deliberately no `--no-test`
   exception: conda-build places the just-built MolSysViewer package in its test channel,
   closing the dependency loop with staged MolSysMT.
2. Manual dispatches of `CI`, `CI_e2e` and `Documentation notebooks` may explicitly
   put staging first and pin MolSysMT 0.22.0. Normal push, pull-request and scheduled runs
   continue to use the public channel. Staging is a release-candidate input, never a
   silent development default.
3. Staging uses Conda build 0 and a GitHub Release uses build 1. Validated coordinates are
   not overwritten with different bytes.
4. Structural guards require the exact checkout, separate staging/main publication
   branches, retained producer evidence, the recipe test on both branches, and the
   explicit staging input on every hosted gate.

The 2026-09-24 state is: MolSysMT 0.22.0 ABI3 build 5 and MolSysViewer
0.23.1 noarch build 1 are in staging. MolSysMT run `35967239820` passed the
exact-pair matrix on five native platforms and Python 3.11–3.13 (15 cells).
That run predated the later explicit Conda-record channel/URL/hash guard and
does not satisfy that stronger check retroactively.

The next hosted Viewer gates have now crossed the original dependency barrier:
documentation run `35997846329` installed successfully, then exposed two
Showcase API/example failures. The pocket-blob Python multi-iso gap is tracked
as uibcdf/molsysviewer#99; the channel example used an obsolete argument.
Both notebooks execute locally after branch fixes, and the hosted
Documentation notebooks rerun `36016496850` passed every notebook on exact
branch commit `7c4e0cd968e9530033e35221683ca085fe1d37cd`. This closes
the staged-dependency documentation execution gap for that candidate, not
the ordinary public-channel `main` gate.
E2E runs `35998036249` and `36016496630` installed and built, then stalled
extracting an unused Playwright Chromium archive; neither entered the browser
tests. The latter stopped at a deliberate 15-minute timeout. The workflow now
checks and records the runner's Chrome, which the E2E harness already selects.
CI run `36017021764` passed the Qt job but failed all six Python matrix jobs
after the solver barrier, exposing missing test-only dependencies and JS setup;
the branch has a local fix and requires a hosted rerun. The staged-dependency
documentation gate is green, but CI and E2E are not yet green.

The follow-up `CI` run `36019810641` then passed Qt and four of six Python
matrix jobs. The remaining cells exposed Node 26 incompatibility in JS
coverage and a macOS fast-close WebSocket test race; the focused corrections
are local only pending another hosted run. `CI_e2e` run `36019810581` reached
22/37 real browser scenarios before a 30-second PNG-download timeout. The
same scenario passed locally, but the local aggregate stopped at 25/37 on
the command-line Chrome/localhost limitation of uibcdf/molsysviewer#77.
Neither environment has certified the full E2E suite; uibcdf/molsysviewer#100
tracks an evidence-lane redesign. Keep the 1.0 release gate open.

The interim split under #100 is now explicit: local source-pair
`test:e2e:portable` passed 36/36 with Chrome 149 and real WebGL2. Hosted
`CI_e2e` has been changed to run that portable lane, but has not yet been
rerun. The excluded `remote-session` is a separately runnable server-GPU
lane, not a skipped pass. `nauta` does have real NVIDIA GPUs outside the
sandbox; its worker still fails to commit command-line HTTP navigation.
Changing the worker to navigate through CDP did not fix it (`Page.navigate`
timed out), so that product change was reverted. The test bridge now reports
stages and has a bounded wait. Defer the GPU launch investigation until after
the coordinated pre-1.0 package publication; no 37/37 or 1.0 gate is claimed.
Staging-enabled `CI` run `36034111547` on Viewer commit `ac3dd891` then
passed Qt but all six Python jobs stopped at one stale distribution guard:
it searched for the former E2E step name rather than the new portable
command. The guard now checks the command itself; 24 focused local tests
pass. The staging-enabled rerun `36036802158` on Viewer commit `2594f1a2`
then passed all seven jobs (six Python matrix cells and Qt). This is branch
CI against the staged dependency, not the public-channel `main` gate.
The portable `CI_e2e` rerun `36038233512` reached scenario 23/36 and failed
at the same hosted PNG-download timeout in `remote-client-rendering` as the
earlier full-suite run. This is not a portable E2E pass and cannot certify
the separately deferred server-GPU lane. Stop rerunning this unchanged test;
the reproducibility/evidence work is tracked by #100.
The detailed diagnosis and later resolution are in
[`archive/hosted_ci_has_never_passed.md`](archive/hosted_ci_has_never_passed.md).

The following was the remaining order at this historical selection checkpoint;
the current state is at the top of this file:

1. resolve or explicitly defer the reproducible hosted
   `remote-client-rendering` PNG-download timeout under #100 before claiming
   a hosted E2E pass; staging-enabled CI passed 7/7 in `36036802158`, but
   the latest ordinary
   CI run `35984241119` could not resolve
   `molsysmt>=0.22.0` from the public channel before reaching product tests.
   The subsequent micromamba `ENOENT` was cleanup fallout, not the cause;
2. repeat the exact-pair gate with the stronger provenance assertion when a
   final release candidate is selected, and settle the clean-install PDB path
   under `uibcdf/molsysmt#200`;
3. decide on public release coordinates and publish only after both projects'
   exact-commit package gates pass, without a bootstrap exception in either
   public build. The deferred server-GPU lane remains visible in #100 and must
   not be represented as a passing hosted or local test.

The then-next candidate decision was recorded: `python-3.14-support` included
the two repositories' `main` revisions at that time, and fresh unoccupied versions
MolSysMT `0.22.4` ABI3 build 0 / MolSysViewer `0.23.4` noarch build 0 are
planned. Anaconda returned HTTP 404 for each version across labels. The
committed route plans require staging; a Release event cannot rebuild a
staged coordinate, and separate workflows promote one exact SHA-256-verified
file at a time after the full 20-cell installed-pair gate. These promotion
workflows have local structural and shell-syntax tests but no hosted promotion
yet. The earlier Viewer CI 7/7 pinned staged MolSysMT `0.22.0`; manual CI,
E2E and notebook gates now require an explicit MolSysMT version input and
must be rerun for `0.22.4` rather than credited retroactively. At this
selection checkpoint, neither package had been uploaded; build-0 staging is
recorded below. #100 still owns the hosted E2E
timeout and the separate server-GPU lane.

The maintainers accepted an explicit, limited pre-1.0 exception for this
`0.22.4`/`0.23.4` candidate: the hosted portable E2E failure in
`36038233512` and the unvalidated server-GPU lane do not block *this package
publication* if all other exact-candidate gates pass. Local portable E2E
passed 36/36, but hosted portable E2E did not pass and full 37/37 has no
certification. #100 remains open; the strict 1.0 E2E and visible-window gates
were unchanged for the 0.23.4 decision. The later 2026-09-26 scope decision
requires hosted core E2E and visible-window Qt for 1.0 while deferring remote
E2E to post-1.0. The original exception must accompany the 0.23.4 release
decision, not turn
the failed hosted run into a success.

The `0.23.4` citation surfaces were first prepared for 2026-09-24 and
refreshed to the intended 2026-09-25 release date after the local date
changed; if publication slips, rerun the preparation and candidate gates
before tagging. MolSysSuite `policy-v1.4.11` now registers both transition
issues (`uibcdf/molsysmt#237`, `uibcdf/molsysviewer#93`) as `authorized`.
Both candidate callers pin that policy release and synchronize its canonical
guide; the exact central repository checker passes locally for each. The
package metadata and test matrix still target Python 3.14, while the README
badge and its distribution test retain the publicly admitted 3.11–3.13 range.
The badge may add 3.14 only after the coordinated release and independent
channel installations permit central `admitted` status. This branch must not
become the public `main` claim until the exact 20-cell installed-pair gate and
other applicable pre-1.0 release checks pass. npm returned 404 for
`@uibcdf/molsysviewer@0.23.4` when checked on 2026-09-24. No npm package,
Git tag, GitHub Release, or Conda promotion has been created for this
candidate.

The complete local Viewer Python suite passed **2,112 tests with 14 accepted
skips** in 61.43 seconds using 12 workers and explicit source paths for both
candidate repositories plus the released SMonitor `0.16.0` tag. The prior
unisolated run was not used as candidate evidence. MolSysMT's matching local
suite passed 10,225 tests with 11 known skips; its fast release gate passed
13/13. These local results support the source candidate but do not replace
the hosted exact-commit gates or the 20-cell installed-pair rerun. Source-pair
workflow `36061167557` passed Linux and macOS/Python 3.14 but failed Windows
in one release-route test; its other Windows results were 2,100 passed and
23 skipped. Windows resolved the test's `bash -n` invocation to the WSL
launcher, although the promotion script itself runs only on Ubuntu. The test
now asserts that runner identity on every platform, retains its promotion
contract checks on Windows, and checks Bash syntax on POSIX. The matching
MolSysMT test uses the same rule. The failed run cannot be credited as a 3.14
pass; the corrected exact commits need a new hosted Windows run.
The new policy's Ruff 0.16.5 formatting gate exposed three older files in
the Viewer test infrastructure; they were formatted without changing test
behavior. Repository-wide Ruff lint and format checks now pass, and the
focused distribution/release-route modules pass 23/23.
The corrected source-pair run `36062983964` passed Linux, macOS and
Windows/Python 3.14. The first staged noarch `0.23.4` build 0 passed its
recipe test (`36064255601`), the installed-pair run `36065287565` passed
all 20 platform/Python cells, Viewer CI against staged MolSysMT passed all
seven jobs (`36064424260`), and notebooks passed in `36064424563`.
The first MolSysMT full-CI run `36063386092`
exposed its outdated controlled ArgDigest source pin: release 0.12.1 writes
the read-only `hint` property inherited from SMonitor 0.16.0. Published
ArgDigest 0.13.0 fixes this; its exact tag source passed the 27 affected
local MolSysMT contract tests. The complete local Viewer suite passed
2,112 tests with 14 skips, and the matching MolSysMT suite passed 10,225
with 11 skips, using the exact ArgDigest 0.13.0 and SMonitor 0.16.0 sources
and 12 workers. Both components now declare 0.13.0 as the minimum. The
existing build-0 staged files and their passing installed cells remain
technical evidence only; build 1 and the complete exact-pair gates must
replace them before promotion.
Build-1 producers passed in MolSysMT `36102277287` and Viewer
`36102277047`, and the corrected source-pair run `36102309036` passed all
three Python 3.14 platforms. MolSysMT's Rust-wheel run `36102309653` then
found an independent stale sibling-source set in its installed-public-smoke
job. Its PyUnitWizard revision lacks `configure.has_active_policy()`, an API
used at import time by both packages and introduced in PyUnitWizard 0.25.0.
The wheel and Conda minimums are being corrected to 0.25.0 in both projects,
and MolSysMT's smoke will reuse the central controlled-source manifest and
an exact Viewer commit. Build 1 becomes diagnostic only; build 2 and fresh
exact-commit gates are required before promotion.
The subsequent MolSysMT build 3 (`36113593257`) passed all five ABI3
platforms; Viewer build 3 (`36113593292`) passed as noarch. Their exact
installed-pair run `36115388335` passed 20/20, Viewer CI `36115388294`
passed 7/7, notebooks `36115388415` passed, the Python 3.14 source pair
`36113593440` passed all three operating systems, and MolSysMT full CI
`36113593532` and Rust wheels `36113593413` passed. The pre-tag source
review then found `uibcdf/molsysviewer#102`: the committed Viewer runtime
still embedded `0.23.0`, even though Conda and npm rebuild it for `0.23.4`.
The earlier Viewer noarch artifact and pair gates are diagnostic only for
the corrected Viewer source. Regenerate the committed runtime for `0.23.4`,
prove the ordinary Python wheel carries that same version, and rerun the
Viewer producer and exact-pair gates before tagging. MolSysMT's unchanged
build-3 ABI3 artifacts do not need to be rebuilt.
The first Viewer build-4 attempt (`36119181642`) proved the source bundle
check but stopped before packaging: the build environment lacked `wheel` for
the new isolated-wheel preflight. No build-4 Conda file was uploaded; the
environment now declares `wheel` and build 4 can be retried without replacing
an existing staged coordinate.
The pre-final source-pair run `36119181575` passed macOS and Windows/Python
3.14 but failed Ubuntu's browser export comparison: source installation had
no release tag and reported a development version against the committed
`0.23.4` bundle. The manual source-pair workflow now validates that bundle
and locally tags its exact Viewer SHA before installation. This changes the
Viewer candidate SHA again, so all preceding source-pair and Viewer staging
results remain diagnostic until rerun on the new commit.
The corrected Viewer build-4 run `36120275908` did pass the ordinary Python
wheel/runtime check and uploaded its noarch file, but it precedes the
source-pair workflow correction. A new immutable Viewer build number is
required for the final exact candidate; build 4 is diagnostic.

## Separate Python 3.14 staging slice

On 2026-09-24, technical staging-only coordinates were created for the newer
source branches: MolSysMT 0.22.3 ABI3 build 0 on Linux x86-64 (producer run
`35990161344`) and MolSysViewer 0.23.3 noarch build 0 (build and recipe-test
run `35990850975`). An exact Linux/Python 3.14 dry-run resolves both from
`uibcdf/label/staging`. Subsequent exact-pair runs passed Python 3.11–3.14
on Linux x86-64 (`35992241212`), Linux ARM (`35993063086`), Windows
(`35993616429`) and macOS ARM (`35993242687`): 16 installed cells with
explicit environment records. macOS Intel's build (`35992423543`) and
four-cell matrix (`35995465959`) then passed, bringing the exact staging pair
to 20/20 installed cells across five native platforms. Every run retained
four explicit environment records; the MolSysMT validator checked the
staging URL and SHA-256 of both packages. These are five targeted runs, not
a single combined workflow or a public-channel claim. The 3.14 branch
proposal records the source and artifact hashes.
These are not Git tags, public releases, or a decision to ship those version
numbers.

A prior local `devtools/build_against_staging.sh` result remains useful evidence about
the noarch shape and recipe tests, but it is not a substitute for these exact hosted
candidate gates. Neither repository may publish unilaterally merely to turn the other's
CI green.

## Historical validation observed — 2026-08 to 2026-09-19

- Full run on 2026-09-19: **2,067 Python passed, 13 accepted skips, exit 0** in
  63.09 seconds with 12 workers
  (`python -m pytest --receptor=llm -n 12 tests/`). The focused distribution and
  staging-contract slice passes 16 tests; Ruff and the generated devguide indexes pass;
  the Conda recipe renders as one `noarch` build-0 candidate. No artifact was uploaded.
- Previous baseline, 2026-08-15: **1,612 Python passed, 4 skips, exit 0**
  (`python -m pytest --receptor=llm -n 12 tests/`). The `selections.md` failure of
  2026-08-14 is closed: the page called deprecated `add_label()` while the documentation
  harness promotes `DeprecationWarning` to an error, and it now uses the canonical
  annotation manager. The failure was deterministic, not flaky — the warnings-registry
  explanation was tested directly and falsified. The suite ran green three consecutive
  times at 1,611 before the guard below was added.
- Gate 9 was verified by behaviour as well as by count: exercising a broad slice of the
  public surface with `UserWarning` promoted to an error produces no
  `DigestNotDigestedWarning`.
- **No documented example may call a deprecated API** (2026-08-15).
  `test_no_documented_example_calls_a_deprecated_api` reads the deprecations out of the
  package's own warning messages and checks every python block and notebook cell under
  `docs/content` against them, scoped by function — `add_set_alpha_spheres(centers=…)` is
  correct and `add_sphere(centers=…)` is not, so a check on the bare name would flag 59
  correct examples. It found one survivor the running gate could not see:
  `showcase/pharmacophore.ipynb` still called `add_pharmacophore_features()`, now
  `add_interaction_sites()`. Running a page is not what makes its example wrong.
- The Phase 8/9 frontend baseline at that time was **273 JS**, `tsc` clean,
  **30/30 E2E**, `build:runtime` and `test:perf` green. The later 294-JS
  and hosted 34-case core E2E evidence near the top of this checkpoint
  supersedes this as a current release reading.
- Every guard added in this round is mutation-verified; each test says which mutation
  kills it.

## Phase 8 result

The measurement matrix uses 2,882, 26,214, 104,856 and 314,568 atom molecular
supercells, crossed with 1, 10 and 100 structures where feasible. Fixture work
is owned and timed separately as MolSysMT work; no time coordinate is invented.

Main findings:

1. Typed coordinate transport scales well with structure count. At 314,568
   atoms, topology metadata is still 25.3 MiB JSON and Python serialization is
   about 1.63 s. Topology encoding, not `view.molsys`, is the next data-plane
   target.
2. Real Mol*/SwiftShader rendering is the scale ceiling: the 314k x 10 case
   peaks around 5.67 GiB process RSS and first becomes visible in about 31 s.
   Page close removes the scale-proportional renderer process.
3. Slow structure switches are variable first-visit/state-tree work, not a fixed
   1.36 s transport tax. Do not prewarm every structure without an A/B against
   startup and peak memory.
4. Host traffic remains isolated from a 314k popup transfer: 0.0088 ms against
   the fixed 100 ms threshold.
5. Qt assembly still peaks at 2x for representative coordinate-dominated
   payloads. Preallocating `bytearray` does not improve that shape; a future fix
   needs lower-copy delivery.
6. Scene-history snapshots now use compact deterministic JSON bytes and a
   64 MiB combined undo/redo budget. A 100k literal-overlay history dropped from
   about 212 MiB to 52.66 MiB retained RSS. The byte guard is mutation-verified.

## Dated action orders

The orders below preserve their dated source context. They are not a second
current backlog.


**Read [`capability_audit.md`](capability_audit.md) before writing any claim about what
MolSysViewer does.** It is generated; regenerate with
`python devtools/capability_audit.py --write`.

**A defect or a proposal is filed under
[`reporting_protocol.md`](reporting_protocol.md)** — front matter, a GitHub issue, and a
`guard` named at close. Adopted 2026-08-14 from MolSysMT; the queue
documents carry it.

Resume toward **1.0** through the
[active audit ledger](pending_proposals/pre_1_0_robustness_audit_and_action_plan_20261106.md).
Its dashboard owns progress; use its stable IDs rather than adding another
chronological status narrative here.

**Current order — 2026-11-10:**

1. **C:** retain owner-integrated C1/C2 and producer PR #702; receive owner review
   of the new prolonged-session receiver PR #706 and changed combined sources. Retain delivered
   C3 host services (#301/#304/#306); #264's broader acceptance and #305's
   evidenced disposition remain separate. The next hosted core checkpoint has
   targeted context-menu failure diagnostics.
2. **A:** retain delivered integrity, coherent live capture and actual
   Jupyter/native Qt lifecycle corrections through applicable combined gates.
3. **B/F:** retain delivered B4 provenance and owner-integrated producer PR #702; retain F1's reviewed signatures and
   review each intended new API. B3.6 alone remains a separate visual-design
   recommendation. Broad documentation follows settled functionality.
4. **D:** retain received D5.2 and D6.4–D6.6/D6.8–D6.10. Resolve D5.4/#615's
   uncertain initialization observation and D6.7's contact-unit
   boundary (#666 / PyUnitWizard #143), without consumer scientific workarounds.
5. **E:** retain the received scale anchors and complete the adopted same-kernel
   prolonged-use protocol. E1's continuous workflow
   remains received; human E4 stays postponed.
6. **Movie:** retain the [matched evaluators and acknowledged Python seek](movie_timeline_design.md)
   and bounded preview for camera, structure and visibility tracks. Retain
   preview/pause, popup convergence, save/reopen and initial bounded media
   export and bounded appearance receiving. Continue with
   target mapping/migration, richer style recipes, Studio authoring,
   composited overlays, portable web export and
   installed-host receiving.
7. **G:** prepare #294's covering artifact and exact installed/downstream
   qualification when separately authorized. Candidate/tag/package actions and
   both 1.0 publications remain paused.


Earlier source receiving, public packages and human observations retain their
scopes; no new candidate freeze or publication is authorized. Both 1.0
publications remain paused.

**Earlier order — 2026-10-26 (historical context):**

1. Apply the [core/add-on boundary](core_and_addon_boundary.md). The former
   native-Studio expansion plan is withdrawn and removed. Continue the accepted
   [MolSysMT tools add-on plan](molsysmt_tools_addon_plan.md): qualify remaining
   expert namespaces/effects under the agreed mutation/update policy before
   panels. The topology namespace mirror now covers all eleven baseline exports;
   all 28 structure exports have wrappers with documented native torsion limits,
   and ten PBC queries/factories pass local receiving plus six source CI controls
   on provider 9061e2149. [#266](archive/body_parser_compressed_request_advisory.md) is resolved with
   its minimal npm-audit repair, offline guard and 44/44 core browser receiving.
   Periodic coordinate editors now pass local and integrated receiving on
   provider 4590545fd and its six source CI controls (1,576 native / 1,028 addon
   cases). The first seven physchem property readers now pass 109 focused and
   1,272 scoped cases on provider 2b777e554; all six source CI controls now pass
   (1,576 native / 1,137 addon cases).
   The next six property tools (ProtOr and four reference tables) now have 67
   focused checks and receive d7c82e92f's native PBC repairs, including centered
   in-place publication. The local forwarding regression is corrected (329 affected-file passes);
   producer 3c2dfcf65 passes all six source controls. Native syntax/element
   repairs 825a66d39 pass 627 receiving cases. Producer 77657b030 completes
   fixed-ref smoke 40421689803 (2,011 native / 1,246 addon cases), with five
   original source controls passing. The next explicit SASA reader brings
   source exposure to 14/30. Provider 9442e0df2 completes all six source
   controls (smoke 40427400657: 2,011 native / 1,302 addon cases). The owning
   d8bda65ec repair closes #478/#479 with squared units and explicit `pbc`;
   61 focused SASA receiver cases pass. Two new detached chemistry reports
   bring exposure to 16/30 with explicit single-structure/state scopes and
   native external readiness syntax tracked by uibcdf/molsysmt#480. Their
   producer d0563c61d passes 66 new-report cases and 1,760 joint regression
   cases locally, plus 37 guide blocks / 53 inherited examples. The native
   SASA repair also passes smoke 40429148780 (2,011 native / 1,307 addon);
   final producer d0563c61d also passes all six source controls (smoke
   40430386606: 2,033 native / 1,373 addon cases), zero failures/errors/skips.
   Provider eeaf1cab8 adds stored aromatic participants and detached aromatic
   flags, bringing exposure to 18/30; twelve exports remain pending. Native
   #480/#481 and #482/#483 repairs are received without consumer compensation.
   The local 1,935-case regression predates incoming repairs; the later graph
   follow-up passes 363 and the final changed-area follow-up passes 910. All
   38 guide blocks / 65 inherited examples pass. All six exact-source controls
   of eeaf1cab8 complete; smoke 40438923814 passes 2,117 native / 1,467 addon
   cases, zero failures/errors/skips. Terminal evidence is published in 69b53456b.
   Collantes now preserves the native provisional area quantity; source unit/
   normalization/value review remains uibcdf/molsysmt#473. Independent installed
   MDTraj comparison compatibility is uibcdf/molsysmt#484; collection-count
   presentation is uibcdf/pytest-receptor#46.
   The three chemical-feature mirrors bring source exposure to 21 tools:
   formal-charge centers, hydrophobic atoms and ordered halogen sites. Native
   bulkiness and secondary-structure propensities now bring the native inventory
   to 32, with eleven pending addon tools. The 02671792f gate uses its prior
   31-export baseline and does not qualify the later native addition. The one frozen
   pre-repair regression passes 2,812 cases; #488's SMARTS repair follow-up passes
   390, including 81 feature-reader cases, with 39 guide blocks / 83 inherited
   examples passing. No consumer selector rewrite or scene side effect. Source
   Fixed-ref CI recovery 40446657873 for 02671792f passes 2,293 native / 1,548
   addon cases, with the five other source controls passing. Original main smoke
   40445094772 remains cancelled; terminal evidence is cff1f8fe0. Native reference-
   metadata aliasing remains a qualification limit for that source under #490.
   Its later native repair 6eebcd4ec is separately received: 172 targeted local
   cases plus a bound cross-reader mutation/scene check, recorded in 39bb09715.
   No new hosted or installed qualification is inferred. Prior Viewer core E2E 40440002711
   passes on d168986b; that observation retains its own source identity.
   Two later reference readers bring source exposure to 23: bulkiness retains
   native area quantities and propensity retains required-category dimensionless
   ratios. Incoming native TPSA brings the inventory to 33 with ten unreceived.
   Producer efc9b94f3 records 119 focused cases, one frozen 3,144-case regression,
   596 incoming-source checks and 40 guide blocks / 90 inherited examples, all
   passing with their distinct scopes. All six exact-source controls pass; smoke
   40453242375 records 2,576 native / 1,666 addon passes and three optional
   Ackredit skips. Terminal provider evidence is c905d8ac7.
   Molecular TPSA in f55d7c2f7 brings the facade to 24 of the 33-export reviewed
   baseline, nine pending. It passes 53 focused / 3,294 frozen regression cases
   and 41 guide blocks / 94 inherited examples. All six applicable source controls
   pass; fixed-ref smoke 40549539065 has 2,645 native / 1,718 addon passes and five
   optional Ackredit skips. The intentionally cancelled automatic main smoke is
   retained as non-pass. Incoming 4e2e18ce7 adds lipophilicity and refactors TPSA;
   158 directed cases / 41 guide blocks / 94 examples pass separately, with owner
   smoke 40549946055 passing the same hosted counts. Terminal evidence is
   69f357e7e. That phase records 34 native / 24 bound / ten pending, including
   lipophilicity. Native #494/#495 are outside that earlier source qualification.
   Producer ea9fff339 adds lipophilicity and receives all seven native descriptor
   contribution levels: 25 of 34 paths are exposed, nine pending. All 122 directed
   cases, the frozen 3,589-case regression and 43 guide blocks / 98 inherited
   examples pass on their recorded source. Initial fixed-ref smoke 40570840482
   times out officially cancelled,
   despite both pytest tiers passing. Native hierarchy repairs receive 324
   directed passes and one separate #499 xfail. Follow-up 4ad988584 fixes invalid
   fixture hierarchy (210 passes, uibcdf/molsysmt#500) and budgets 25 minutes
   without cutting tests (uibcdf/molsysmt#501). Corrected-source smoke
   40575948453 passes with its recorded optional skips and pre-repair #499
   xfail; #500/#501 are closed. Owner #499 repair receives 80 directed passes.
   Provider 636003965 adds three explicit chemical readers: 28 of 34 paths,
   3,819 frozen regression passes, 45 guide blocks / 109 inherited examples.
   Native #503 nested-reference ownership remains explicit. Smoke 40580219002
   fails on the new module's orphan shell command; 511fafb54 fixes the full list
   with an early guard, completes physchem at 34/34 and starts build at 3/30.
   The 40 + 18 directed cases pass. A 4,283-case regression records one corrected
   packaging allowlist failure; 32 packaging/command and 115 help follow-ups pass,
   with 49 guide blocks / 155 inherited examples. The complete source inventory
   records 108/244 exposed callable paths, including aliases/utilities and two
   native MD stubs, with an ordered module expansion. Five source controls and
   corrected smoke 40585977458 pass (3,365 native / 1,971 addon passes, fifteen
   optional Ackredit skips). The tooling-only inventory completion 4e544cb12
   retains scientific runtime 511fafb54 unchanged and passes nine focused controls.
   Each source identity retains its own evidence.
   The overall addon remains partial. Follow
   [#264](pending_proposals/molsysmt_tools_addon_receiving.md) for exact scope.
   Reuse the [source inventory](studio_molsysmt_operation_inventory.md)
   and [reconciliation review](linked_molecular_edits_design.md) as design
   inputs, with explicit update/batching, correspondence and recovery limits.
   The old [native-layout prototype](studio_task_design_review.md) is comparison
   material, not the approved add-on layout or a list of mandatory 1.0 tasks.
   The general request in uibcdf/molsysmt#413 is withdrawn; current-contract
   #262 is fixed and guarded. Continue documentation for actual capabilities
   without describing proposed add-on functions as available. The CI cleanup
   (#256/#260), PHMT/Jupyter receiving and baseline source evidence retain
   their original scope. No implementation begins from withdrawn plans.
2. Receive the central immutable policy/caller/badge reference for #93 when
   delivered, validate, archive and close. This administrative step needs no
   repeat scientific campaign. #259 remains scoped
   [consumer receiving](archive/native_copy_contract_receiving.md):
   upstream uibcdf/molsysmt#121 is now closed, but Viewer qualification remains
   pending. No new dependency floor or migration is adopted by that closure.
3. After documentation and explicit candidate freeze, qualify the new exact
   installed artifacts and conduct human installed first contact. Publication
   and both 1.0 versions remain separately paused.

**Delivered design/source rounds (2026-10-10):** the accepted context-menu and
controls work is complete under #179/#180. Studio refinements and their
follow-ups #189/#198/#209 are closed; integrated core 38041459348 passes 43/43.
The authorized [public API follow-up](public_api_followup_20261010.md), #210–#222,
is implemented with complete applicable source CI on 792fd5f6. The
[accepted Studio coverage round](studio_coverage_20261010.md), #223–#225/#227,
is also complete in 33e73587 with applicable hosted gates and fresh real-browser
flows passing. The [integrated scientific/resource review](integrated_review_20261010.md)
now has complete required hosted science/core gates and closes #200/#228–#230.
Complete broad documentation before freezing/qualifying 0.25.0; human final
installed first contact follows candidate qualification, before publication.
Equivalent Copy Python is explicitly post-1.0 (#226). Preserve target/selection
separation, region ownership and the
[experimental Interactions contract](interactions_compatibility_contract.md).
The [0.25.0 plan](stabilization_025_preparation_20261009.md) defines later exact
source/byte qualification and documentation/installed first contact.
Both 1.0 publications remain paused. The prior 0.24.1 installed run
`37783010701` is reported successful by the provider; independent Viewer review
of all original environment archives is incomplete and paused. Preserve
[that preparation and receipt](stabilization_0241_preparation_20261008.md)
without transferring its evidence to the new menu.

**Delivered baseline (2026-10-07):** the immutable stabilization pair
and its staging/core/provider-source gates are verified in the current handoff above. The
corrected automatic-development hosted follow-up also passes on all three hosts.
Use the fixed Viewer producer `1a4c97a58b68b69f3a836546c9e4ac6187c3efa2` and
MolSysMT producer `46ef28eb60a258aa77d82ff1bc39ee0d1591e3c9`; earlier source
handoffs do not replace these artifact identities.

1. Exact canonical-source integration and automatic hosted follow-up 37545069147
   pass. #175 is resolved; native verdicts and Linux notebook/core results are
   preserved. Both fixed packages are now published and independently verified.
2. Both releases are public and source preservation is verified; npm publisher
   #176 is resolved. Viewer build 1 and its public npm/CDN runtime are verified.
   Keep the immutable source/package identities fixed.
3. The sixteen-cell public pair qualification is complete in `37587631519`.
   All actual environment archives and the independent exact-source gate pass;
   preserve this public evidence separately from staging and source results.
4. Done: #114/#140/#151 are resolved and archived with the public package
   evidence, updated Interactions guide and 207 fresh installed checks.
   Preserve earlier experimental/source verdicts and the normative obligation
   to recertify the eventual 1.0 candidate. #142/#144/#145 are also resolved
   with 47 installed workflow/scene checks and the completed user-guide examples.
5. Done: Movie interruption #177 is corrected and qualified on source `7880e2e3`;
   the independent core and three-host Python 3.14 source pair pass. Keep the
   experimental Qt failure separate. #149/#150 are also resolved: the remaining
   applied-recipe alias has installed development-wheel/exact-source evidence;
   the numeric plot contract and #143 multi-card lifecycle are qualified on the
   public pair. #101/#153/#154/#155 are resolved with exact public Windows and
   installed-tool/box evidence; experimental #35 retains its separate scope.
6. Reconcile public documentation and remaining support promises. The five-stage
   human notebook review is complete; retain it. Installed first-contact review
   and final 1.0 candidate qualification remain separate. Standalone is
   experimental; remotes and the Mol* dependency update remain post-1.0.

The older general growth checklist below is a follow-up inventory. It does
not replace this session's ordered priorities.

1. **Widen `EXECUTABLE_PAGES`** in `tests/test_documentation_pages_run.py`. It executes
   three documentation pages today; the rest of the markdown is run by nothing, which is
   how a half-applied rename left a `NameError` in four pages. This is the only remaining
   item that needs neither another machine nor a decision. What the whole tree already has
   is the *static* half — every page parses and none calls a deprecated API — so what
   widening buys is the `NameError` class of defect, which only running finds.

   The current audit lists **three surfaces without a direct browser observation**:
   `save_state`/`load_state`, `save_session`/`load_session`, and units. These are
   persistence/value-policy surfaces; trajectory plot and movie playback now have
   browser evidence. Session remains experimental. See the *Nothing has watched these draw* section of
   [`capability_audit.md`](capability_audit.md), and
   [`archive/evidence_a_stable_capability_has_not_earned.md`](archive/evidence_a_stable_capability_has_not_earned.md)
   (uibcdf/molsysviewer#65), which is the entry that asks for the decision rather than the
   suites.
2. For the later supported standalone-host decision, close Phase 7's two
   observations when the required workstation is available: Qt real-window/GPU
   and ten human live-demo replacements. They are outside the core 1.0 gate.
   Never report existing offscreen/browser evidence as those observations.
3. Complete scientific dogfooding and the remaining human decisions in
   [`what_needs_a_human_2026_08.md`](what_needs_a_human_2026_08.md)
   — three items, all needing a screen or a judgement.
4. Use the published 0.22.4/0.23.4 pair as the dependency-channel baseline;
   do not repeat staging merely to rediscover that it solves. Finish the
   end-user one-line first-contact observation. Evaluate newer aligned
   conda-forge PySide6/Qt through experimental standalone dogfooding
   (`uibcdf/molsysviewer#113`) on its own schedule. For 1.0, repeat the exact
   wheel, Conda, import, resource and public
   installation gates. Use the read-only public-file verifier now shared by
   both promotion workflows (`uibcdf/molsyssuite#48`); never re-upload an
   immutable artifact to change a workflow conclusion.
5. Run `python devtools/release_gate.py` on the new exact 1.0 candidate and
   release 1.0 only when every required gate exits zero. The 0.23.4
   pre-1.0 release carried an explicit, bounded Qt/E2E exception. The strict
   1.0 scope now excludes the experimental standalone host; its E2E scope is
   the core non-remote browser lane. Remote-only E2E remains post-1.0. Before tagging,
   `python devtools/prepare_release.py` sets citation fields; after the
   GitHub Release, verify Zenodo's **public** record rather than treating a
   short ingestion timeout as permanent failure.

Closed in Phase 10 so far: atomic overlay-state file helpers, notebook CI, opt-in hover
telemetry, and public-callable digestion. Hover is runtime/session state rather than scene
state.

*Updated 2026-09-02:* the state helpers were "not a molecular-session bundle" until #38
closed. There is now a second unit rather than a wider first one — `view.save_session()` /
`molsysviewer.load_session()` write a `.msv` carrying the molecular system, while
`save_state` still writes the overlay and the vantage point alone.

### One proposal waiting on a decision, not on work

`what_save_state_promises.md` was the other. Its five decisions were answered on
2026-09-01 and it is now
[`archive/what_save_state_promises.md`](archive/what_save_state_promises.md); the
cheapest and most valuable of them — binding a state document to the structure it was
written from — was answered by re-resolving onto a different structure rather than by
refusing it.

- [`archive/addon_maturity_and_ownership.md`](archive/addon_maturity_and_ownership.md)
  — the maturity vocabulary is defined; each toolkit adopts it by re-declaring
  `meta["status"]`. Until then the README reports what each add-on says today.

## Resume cautions

- Read
  [`pending_proposals/pre_1_0_architecture_rework_and_hardening_master_plan.md`](pre_1_0_architecture_rework_and_hardening_master_plan.md),
  [`scene_contracts.md`](scene_contracts.md),
  [`data_plane_architecture.md`](data_plane_architecture.md) and
  [`runtime_message_router.md`](runtime_message_router.md) before changing the
  runtime.
- Python remains the authority for reproducible scene state.
- Keep `molsysmt.MolSys` as the scientific authority; optimize wire projections
  instead of introducing a second in-memory truth.
- A sequence of structures need not have time. Missing box and time remain
  missing; never synthesize either for transport convenience.
- Binary buffers are runtime data, never scene history.
- Never validate rendering with `E2E_ALLOW_SKIP=1`.
- If a mutation remains green, first suspect that it hit the wrong layer or a
  stale build artifact.
