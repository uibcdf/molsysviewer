# A portable figure for the 181L Cycles still

**The CPU figure comparison for phase 4 passed.** The existing
[figure-bundle API](../../molsysviewer/exports.py) saved the composed
PNG and its sibling MSV. The relocated figure reopened in a fresh
development interpreter with the frozen frame 0, ordered 181L atom
identities, camera, section and OpenCASTp observation. The [receiver](../../devtools/benchmarks/rendering_181l_cycles_figure.py)
uses the retained figure files without launching a renderer.
[Figure, comparison and replay](../development_data.md#december-20-portable-cycles-181l-figure)

The original [Cycles CPU still](181l_cycles_cpu_20261220.md) travels
with the figure unchanged. A separate transparent layer draws
Asp10 O, its projected qualifier, both mouth labels and the wall
legend at the original Mol* placements. Comparing the actual
rendered Blender camera with the frozen source gave a maximum
projection difference of **0.000036 px** across the three anchors.
Asp10 O remained source atom 82. Reopening checks the overlay and
original PNG plus their alpha composition. The regression changes
a single valid transparent pixel in the retained producer PNG and
requires the receiver to reject it.

Two builds reproduced the image samples, overlay, comparison and
inspection. Their MSV packages differed in archived bytes, including
the H5MSM member, while the state JSON and independently recovered
scientific content matched. Each PNG binds its own saved MSV by hash.
The 95 scoped checks passed across the original run and the TcTIM Qt
retry. The original TcTIM child was blocked by the surrounding process
sandbox. The retry used native QtWebEngine in a bounded local service
with its sandbox active.

## Comparison at the same framing

The left panel is the native Mol* publication PNG. The right panel
uses the Cycles figure on the same page colour. For silhouette
measurements the separate 2400 × 1800 transparent Mol* geometry
layer from the [vector proof](181l_vector_20261218.md) was box-filtered
to 800 × 600. It preserves the same frame and camera. The alpha
comparison uses the unannotated Cycles PNG.

| Alpha threshold (out of 255) | Mol* pixels | Cycles pixels | Intersection over union |
| --- | ---: | ---: | ---: |
| 1 | 67,427 | 69,452 | 96.79% |
| 16 | 66,052 | 68,292 | 96.71% |
| 128 | 63,013 | 64,618 | 97.38% |
| 230 | 46,764 | 58,342 | 78.56% |

The two bounds differ by at most one pixel at their edges. Cycles
has a higher near-opaque coverage and visibly different shading.
Part of the comparison also reflects the distinct native sampling
and the explicit reduction of the Mol* layer. These measurements
describe coverage and appearance for this one saved scene.

## Where the result will appear

The [work plan](../pre_1_0_rendering_work_plan.md#what-the-scientist-sees)
keeps an editable `.blend` available for opening in Blender.
For rendering inside MolSysViewer, the optional Blender executable
runs in the background. The finished image is intended for Studio
and Jupyter alongside the interactive Mol* canvas. Phase 6 adds a
linked preview after each settled move. The current figure is the
offline reference for that delivery. GPU selection, the matched
GPU image and display inside Studio remain to be verified.
