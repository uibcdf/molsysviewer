# Studio publication proofs, Cycles conformers and Mol* compatibility

This checkpoint exercises three prepared publication and rendering routes on
Ixtlilton. The [shared archive](../development_data.md#december-21-studio-publication-and-mol-compatibility)
contains the inputs, receipts, representative PNGs and replay commands.

## Studio publication proof

The browser harness mounts **Compose publication proof** in Studio's
**Export** panel. The prototype accepts a prepared molecular PNG and
optionally an aligned transparent annotation PNG.
For a two-panel layout also choose the plot PNG. Preview at the selected
paper colour, width and resolution, then download the proof. Studio keeps
the live scene in place. The composition uses prepared raster assets. The
PNG encodes its physical resolution, while the original molecular session
and scientific figure bundle remain the records for independent recovery.
Product integration first needs a Python composition API with an equivalent
recipe and validation, following the [layering rule](../engineering_rules.md#1-the-layering-rule-api-first).

The [browser replay](../../molsysviewer/js/tests/perf/studio-publication-proof.mjs)
opened 181L with 1,441 atoms and held frame 0 and its camera through five
compositions. At 178 mm and 300 ppi, the 181L proof was 2,102 × 1,608 px.
The annotation switch changed 122,824 pixels with constant framing. The
transparent, dark and bare proofs preserve the two mouth positions and
the projected Asp10 O coordinate. The receiver rejected an annotation
with the plot's dimensions and disabled the stale download.

For TcTIM, the same checked molecular image and plot passed through two
layouts at 178 mm and 300 ppi. The side-by-side version allocates 77.6 mm
to the plot, yielding a nominal data-row size of 3.4 pt. The stacked
version allocates 167.3 mm and yields 7.3 pt. The source plot crop preserves
the two chain columns, the distance scale, the contacting partners and
the two out-of-range entries. The stacked PNG exposes them in the
proof at this width. A human review at the printed size remains due.
Full-page placement and vector production still have the
[original comparison](tctim_illustration_20261220.md).

## Pentalanine scene reuse

The [Cycles recipe](../../devtools/benchmarks/rendering_pentalanine_cycles.py)
can take the same prepared MSV with an explicit ordering of its source
conformers. It checks the saved observation, signed phi and the ordered
atom quartet before producing separate editable Blender scenes. The
framing uses the complete saved coordinate set before selecting frames.
The inspected projects preserve 62 atoms, 61 bonds and source atoms
14, 16, 18 and 24. For the ordered result 0 → 8 → 3, phi is
−76.36949315°, −68.98104728° and −154.85713653° respectively.

Blender 4.5.17 on CPU rendered each requested conformer in a fresh process.
Each produced PNG matches its namesake in the earlier 8 → 3 → 0 run byte
for byte. The first shot also matched when reopened and rendered in a
separate Blender process. The result applies to the checked prepared
pentalanine format and its pinned renderer.

### A saved Movie of the three conformers

The [Movie receiver](../../devtools/benchmarks/rendering_pentalanine_movie.py)
saves and reopens a version-2 structure track. It maps source conformers
0 → 8 → 3 to local indices 2 → 0 → 1 in the prepared MSV. At 24 fps the
Movie holds each measured conformer for 24 samples. Changes occur at
1,000 and 2,000 ms. The fixed render camera and atom materials come from
the verified Blender scenes.

Blender reopens the exact project selected by the evaluated sample. The
receiver checks all 62 atoms and 61 bonds against the measured coordinates
and recomputes the signed dihedral from the four actual sphere centres.
The three results agree within 0.00005° with the saved measurements.
The same source atom quartet appears in the Movie caption and the native
Mol* dihedral. Ten physical WebGL2 draws verify the coordinates, atom
names, signed angle and plot cursor before and after frame boundaries,
in reverse order and after reopening the offline HTML.

An independent FFmpeg decode checks all 72 presentation timestamps and
matches the molecular image and its scientific caption separately. The
measured values for the three holds are −76.36949315°, −68.98104728° and
−154.85713653°. The resumed run reuses the first complete Cycles film.
With the same saved MSV as input, the resumed and continuous runs give
identical films, composed images and MP4. Each distinct conformer is
rendered once per run and its image supplies the 24 samples in that hold.
[Inputs, artifacts and replay](../development_data.md#december-21-pentalanine-cycles-movie)

## Mol* WebGPU compatibility

Chrome 159.0.8154.58 selected the physical NVIDIA compatibility adapter
for the isolated Mol* 6 view. The upstream snapshot `1e6fa68a` renders an
incomplete 181L image. The default `flat` sampling fails in both colour
and selection pipelines and native selection times out. The reduced WGSL
control verifies the actual 83 ID pixel using explicit `either` sampling.
The depth control rejects `textureLoad` and reads 0 and 255 from nearest
comparison-sampler references 0.25 and 0.75 against depth 0.5.
[Upstream snapshot](https://github.com/molstar/molstar/commit/1e6fa68aaaf1c21d86a60fe18ef029024cadf560)

An isolated provider patch applies the explicit interpolation and the
depth comparison in the blended output path. Both backends returned Asp10
O, chain A, serial 83, source index 82, model 1 and frame 0. The molecular
surface, opacity and plane edits each changed the native PNG. At the
measured cut the two native PNGs differed by 0.093 on average per 8-bit
RGB channel. After deliberate device loss, WebGL2 retained the eight
selected residue atoms and picked Asp10 O again with zero dropped
renderables. The patch is an experimental input. Generalizing `either`
requires checking interpolants whose values can vary across a primitive,
and the experiment covers the tested blended path. Upgrading the
shipping provider requires a maintained revision and wider evidence.

## Visible Qt and Vulkan

The offscreen Vulkan repeat measures a compositor/native RGB mean
absolute difference of 77.23 at baseline and almost no foreground overlap.
After automatic WebGL2 fallback the difference is 0.81 and overlap is
91.79%. Asp10 O remains pickable with the same eight-atom residue
selection and zero dropped renderables. This reproduces the presentation
gap on the offscreen route and verifies the comparison can detect it.

`loginctl` found no session on `seat0` during this run. None of the three
RTX 2080 Ti devices had an active display. The Qt and Vulkan visible
receivers rejected the desktop preflight. Use an active physical seat for
the [installed Qt receiver](../standalone_supported_environment.md#linked-cycles-preview-in-native-qt)
and for the headful Vulkan command in the shared replay. The latter
compares the compositor screenshot and native capture before and after
device loss, records their RGB and foreground agreement, and verifies
the same pick and retained selection when WebGL2 takes over. Standalone
and browser visual acceptance remain open.
