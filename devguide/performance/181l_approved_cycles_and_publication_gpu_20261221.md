# Approved Cycles stills and publication-scale GPU controls

## Export an approved preview

In the notebook, configure a trusted prepared 181L or TcTIM Cycles
project and its exact source MSV. Display the linked pane next to
Mol*. Pin the selected image in the pane or call `approve()` from Python.
The approved object contains the verified camera, the ordered structural
sections and the source, project, Blender and worker identities.
It keeps the same framing at publication resolution.

```python
from IPython.display import display

preview = view.export.open_linked_cycles_preview()
display(preview.widget)
# After the desired draft or refinement has arrived:
approved = preview.approve()
receipt = await approved.render("181L-final.png", width_px=1600, samples=96)
```

Rendering the approved object is independent of subsequent camera,
section and pane changes. It uses the device explicitly configured for
the Cycles still. The PNG is validated and published atomically. Its
receipt identifies the originating draft or refinement by revision and
PNG digest. The browser receiver starts a 1600 × 1200 final image and
then moves both the live camera and the section. The resulting receipt
retains the approved settings.

## Ordered structural sections and TcTIM

The linked pane sends all current section records in source units and
with their retained sides. Blender applies the ordered intersection to
the original structural geometry. The worker independently checks the
rebuilt vertices against each active plane. The fixed 181L mouth cuts
still control the channel wall. The measured TcTIM project keeps its
editable scalar sites and their colours outside the structural cut.
A two-plane notebook control uses distinct axes and inverts one plane.
It verifies both limits on the cartoon. The retained polygon count
changes from 149,244 to 44,086 and all 68 scalar sites retain their
identities and colours.

## Navigation and visible Qt

The notebook benchmark keeps one 181L Mol* canvas, the browser and the
GPU fixed as it switches through preview off, fresh-process preview and
reused-process preview. Each route requests sixteen successive camera
poses and confirms each in a completed Mol* draw. The active routes
start a linked render before the first pose update. The navigation
receipt identifies the NVIDIA RTX 2080 Ti. Pose-to-draw p95 was 19.1 ms
with preview disabled, 17.9 ms with fresh preview processes, and 17.6 ms
with a reused process. These single sixteen-pose intervals characterize
this control on the measured host. Visible Qt requires a real desktop
session.

## 181L scene on physical WebGPU and WebGL2

The [scene receiver](../../devtools/benchmarks/rendering_181l_scene_gpu.py)
checks the native GLB and ordered Mol* representation inventory. The
[browser comparison](../../molsysviewer/js/tests/perf/181l-scene-gpu.mjs)
uses 388,288 triangles, the saved camera, the structural section and
both mouth planes. It preserves the whole structure, lining and channel
wall owners. Its selection pass encodes source primitive identities.
All six experimental readbacks matched byte for byte on two physical
browser APIs. Cutting changed 15,508 pixels. The solvent and channel
wall both contributed to 41 pixels. The Asp10 O overlay anchor differed
from the archived native Mol* projection by less than 0.015 pixel. Nine
independent CPU rays agreed with both browser picking passes, including
empty space and all three molecular owners.

The receiver consumes the frozen native renderables and uses explicit
raster and alpha-blend rules. Qualifying the Mol* runtime itself on
WebGPU, atom-level interaction and full annotation parity remains
separate work.

## Publication-scale offscreen comparison

The repeated benchmark uses the same neutral 181L geometry, camera and
lighting control as the [320 × 240 study](181l_linked_cycles_and_offscreen_20261221.md#common-offscreen-still),
now at 1600 × 1200. It runs OSPRay CPU, Cycles CPU and Cycles OptiX in
fresh processes. Three trials per engine and sample count are compared
against the CPU Cycles reference at 64 samples. The same data records
elapsed and render time, alpha silhouette and opaque RGB error. The 27
sweep renders cover 4, 16 and 32 samples on all three engines. The three
64-sample references each ran once. Other bounded local validation
shared the host during part of the sweep.

At a common target of alpha silhouette IoU at least 0.997 and opaque
RGB mean absolute error at most 3 on the 8-bit scale, all three engines
first qualified at 16 samples in the repeated sweep.

| Engine | Median time at the common target | Best repeated quality within 10 s | Opaque RGB MAE within the budget |
| --- | ---: | ---: | ---: |
| Cycles CPU | 12.64 s | 4 samples | 6.749 |
| OSPRay CPU | 9.72 s | 16 samples | 2.771 |
| Cycles OptiX | 4.29 s | 32 samples | 2.139 |

At 64 samples Cycles OptiX rendered in 4.12 s with the same half-alpha
silhouette and RGB MAE 0.004 against Cycles CPU, which took 43.02 s.
OSPRay took 32.99 s at 64 samples and retained RGB MAE 2.058. The
reference timings are individual cold runs. The repeated sweep supports
renderer selection for this 181L control at publication resolution.
[Shared inputs, images and receipts](../development_data.md#december-21-approved-cycles-and-publication-rendering)
