# Mol* framing, trajectory recovery and linked Cycles in Qt

The isolated Mol* 6 comparison now controls camera framing during an
opaque-surface change and follows real conformers through device
recovery. MolSysViewer exposes the same linked still controller through
a native dock in an application-owned QtAsyncio host. The publication
review adds a higher-sample 181L proof without moving its scientific
anchors. [Shared evidence](../development_data.md#december-21-rendering-follow-up)

## Match the camera through the surface edit

Repeat the live 181L molecular-surface addition from the exact
[Mol* 6 source-build-and-browser baseline](native_molstar_and_approved_figures_20261221.md#native-181l-in-mol-6).
Keep the ball-and-stick representation visible while adding the five
native surface render objects. The Vulkan capture taken during the
automatic camera transition produced three distinct images and three
distinct camera positions. The last capture still differed from the
independent WebGL2 camera. Compatibility also sampled different
camera poses, this time in its WebGL2 control. Repeat after giving both
cameras the same eye, target, up vector and framing. The same five
objects have identical draw and vertex counts, colour modes and opacity.

| Live opaque surface | Vulkan vs WebGL2 RGB mean absolute difference | Compatibility vs WebGL2 RGB mean absolute difference |
| --- | ---: | ---: |
| During automatic framing | 16.441170 | 4.165204 |
| At the same fixed camera pose | 0.000101 | 0.000138 |
| Fixed pose, uniform colour with smoothing disabled | 0.102853 | 0.102906 |

Rows compare 8-bit channel values. At the fixed pose the grid-coloured
opaque surface and context produce identical successive PNG readbacks
within each backend. The result isolates the large apparent surface
discrepancy to a comparison taken during unmatched framing. The uniform
colour row leaves a smaller appearance difference. Browser compositor
presentation still needs a visible Vulkan window.
[Native probe](../../molsysviewer/js/tests/perf/181l-molstar-backends.mjs)

## Compatibility shader restrictions

The [standalone browser probe](../../molsysviewer/js/tests/perf/molstar-compatibility-shaders.mjs)
loads WebGPU directly. Chrome 159.0.8154.58 on the physical NVIDIA
compatibility adapter rejects default flat interpolation at pipeline
creation. Explicit `@interpolate(flat, either)` renders the constant
test ID 83. That sample assigns the same ID to every vertex in its
triangle. General geometry needs its own primitive-ID guarantee before
choosing an interpolation rule. [WGSL interpolation](https://gpuweb.github.io/gpuweb/wgsl/#interpolation)

On the same adapter, a fragment shader using `textureLoad` on
`texture_depth_2d` fails with the same validation error as the prior
clipped Mol* mesh depth pipeline. A comparison-sampler pipeline compiles
as a separate control. The depth comparison and an unfiltered stored
depth read have different contracts. The reduced cases explain the
reported selection shader rejection and the depth pipeline failure
in the transparent clip. The provider must supply compatible picking
and depth variants before compatibility can be admitted.
[Prior native diagnostics](native_molstar_and_approved_figures_20261221.md#native-pick-and-device-recovery)

## Selection through changing models and fallback

The [native trajectory probe](../../molsysviewer/js/tests/perf/molstar-trajectory-fallback.mjs)
uses the three checked pentalanine structures in source order 8, 3 and 0.
It creates a local PDB trajectory at PDB coordinate precision and
updates the live Mol* model transform in order 0 → 2 → 1 → 2.
Physical WebGL2 and Vulkan return ALA A:2 CA, atom serial 9, models
1 → 3 → 2 → 3. Each pick includes the expected coordinate for that
frame, one selected atom and ten selected residue atoms. The Vulkan
test destroys the device on frame 2 and refuses replacement GPU adapters.
Mol* reports one automatic WebGL2 fallback and zero dropped renderables.
The ten selected atoms survive. A new pick succeeds both before
another seek and after seeking to frame 1.

## Installed native Qt dock

The [Qt presentation](../../molsysviewer/standalone_qt/cycles_preview.py)
uses the same draft, approval, and recovery coordinator as Jupyter.
Qt's application-owned loop handles capture and native widgets. A
standard subprocess-capable loop owns Blender and waits for retirement
before reporting cancellation. Drafts use detached CPU processes. The
approved PNG is produced atomically from the pinned camera and ordered
section state. The Qt dock can close on its own.

The exact `b9f6a1de` MolSysViewer wheel was checked in Python 3.14.10
with Qt WebEngine 6.11.2. The receiver verifies installed module and JS
bundle hashes. A frozen development MolSysMT supplied its recorded
native extension. Qt's offscreen route reported physical NVIDIA
WebGL2. QTest rotated 181L and picked the same HOH 326 O, source atom
1438, as the independently queried native locus. Starting an approved
render, moving the camera and cut, and receiving a newer draft
preserved the approved pose and section. Closing the dock during a
second approved render cancelled the worker, preserved the canvas and
left the requested destination absent. Reopening the original MSV and
the dock yielded another verified draft with the original section. The
same wheel passed the six real linked-preview controls in Jupyter. The
visible-window qualification still requires an active graphical seat.
[Qt setup and receiving](../standalone_supported_environment.md#linked-cycles-preview-in-native-qt)

## Publication review at declared size

**181L.** The two mouths, channel key and Asp10 O callout are legible in
the 1600 × 1200 proof. The word “projected” remains important because
the label marks its molecular position after sectioning. The 16-sample
film has visible grain on the blue wall. A 96-sample denoised Cycles
proof smooths it while keeping the approved cut geometry, camera matrix
and annotation-layer PNG exact. Its half-alpha molecular silhouette
overlaps 99.85% of the original union. A fresh Blender process
reproduced the refined molecular PNG byte for byte from the reopened
MSV. All three projected callouts
remain within 0.000041 px of their reference projection. The 1600-pixel
width supplies 135.5 mm at a chosen 300 ppi. This PNG carries the scene
receipt and uses the physical size chosen by the reader.

**TcTIM.** At the original 16 × 7.5 inch, 300 ppi proof, the white sheet
separates both chain columns and exposes the 4–8 Å scale, both
out-of-range entries and the contacting-partner names. Lys14 in chain B
pairs with Thr76 at 4.433 Å. Tyr103 reads 7.040 Å in both columns. The
spheres identify the interface region, while the plot supplies the
numbers and partners. The SVG declares a 34 px row font, equivalent to
8.16 pt at the original size. The same whole sheet at 178 mm wide would
leave approximately 3.6 pt for data rows. Keep a full-width or
supplementary proof and reflow the panels for a smaller placement.
[Original scene, vector figure and numerical controls](tctim_illustration_20261220.md)

For Studio, carry forward an explicit output width and resolution,
an independent annotation layer and a light-paper preview. Keep the
numerical plot and legend in a scientific composition preset. Treat
material and outline style as separate opt-in choices from the measured
colour map. The candidate 181L publication render uses 96 samples and
denoising. The TcTIM white proof is the candidate quantitative layout.
A human print check at the intended output size remains the gate for
recommending defaults and judging preference.

The local regression gates passed 97 figure, Cycles and Qt tests, 25
TcTIM tests and 455 developer-guide checks. The two pytest desktop
cases remain pending. The installed offscreen Qt and Jupyter receipts
record their own executed checks.
