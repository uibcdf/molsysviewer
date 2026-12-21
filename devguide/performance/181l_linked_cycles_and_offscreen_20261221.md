# 181L linked Cycles, browser WebGPU and offscreen comparison

## Linked stills in a real notebook

Configure the trusted [editable 181L project](181l_blender_project_20261220.md)
and its exact publication MSV. Display the view and
`view.export.open_linked_cycles_preview().widget` next to it. The explicit
opt-in uses the local CPU and draws a draft after the live perspective
camera and the structural section settle. It then refines the same recipe.
The independent channel-mouth cuts remain fixed. Mol* owns navigation and
scientific picking. The worker moves no interactive camera and receives
no scene input from Blender UI.

The notebook receiver drove two views of the same saved 181L scene, moved
one camera and one section, and observed changed geometry and PNG bytes
in the corresponding pane. Blender records the retained polygons and
checks that their vertices stay on the selected side of the section.
The other pane retained its own camera, section and output. Both views
share one kernel. A real WebSocket disconnect retired an in-flight worker
and invalidated its pending result. The next connection rendered a result
with a newer revision. Closing the views released the worker processes
and pane comms. A separate Blender run checked that inversion retained the
opposite side and disabling the cut restored the full structure, with
identical fixed wall geometry in both cases. Visible Qt remains open and
needs a real desktop session.

`reuse_worker=True` opts into a Blender process owned by one pane.
It reopens the pinned project for each draft or refinement, checks the
returned recipe and retires after five idle seconds. Cancellation reaps
the child before a replacement is admitted. The same prepared inputs
produced identical cold and reused PNGs. In the paired startup, draft
generation and delivery took 3.84 s with a fresh child and 3.91 s with the
reused route's first child. Refinement took 5.80 s with a second fresh
child and 4.86 s in the existing process. Queue and complete elapsed
times are recorded separately.

Sixteen successive camera intents in each preview configuration gave
pose-to-draw p95 of 1.41 s and 1.11 s respectively in software-rendered
JupyterLab with two canvases. This measurement includes the exercised
capture scheduling. A preview-disabled baseline and physical-GPU
navigation measurements remain open. The default uses isolated
processes per image.

## WebGPU from Chrome on a physical device

The [browser benchmark](../../molsysviewer/js/tests/perf/181l-webgpu.mjs)
selected a physical NVIDIA adapter in Chrome 159 using Dawn OpenGL ES and
WebGPU compatibility mode. Default headless Vulkan still returned no
browser adapter on this host. Dawn compatibility needs an allowed flat
sampling mode for the triangle ID. All three vertices carry the same
identifier. [Chrome compatibility guidance](https://developer.chrome.com/blog/new-in-webgpu-146)

The physical browser produced the same bytes as the [native Vulkan control](hed_cycles_preview_and_webgpu_20261220.md#physical-vulkan-and-webgl2)
for the opaque, clipped translucent and translated wall. Each rendered
triangle identifier and alpha value agreed. Five frame visits at each
HP35 scale preserved all coordinate bits and the molecular order through
reused GPU buffers. The route explicitly destroyed the WebGPU device and
redrew all three cases through physical ANGLE/EGL WebGL2. The readbacks
again matched. This is a standalone renderer control. Porting complete
Mol* renderables, multi-owner blending and annotations remains separate
work, as do visible Qt and unsolicited device-loss trials.

## Common offscreen still

The [offscreen benchmark](../../devtools/benchmarks/rendering_181l_offscreen.py)
uses the same 181L perspective camera and 200,082 clipped triangles in
OSPRay 3.2 CPU, Cycles CPU and Cycles OptiX. The neutral control has an
opaque structure, translucent channel wall, world illumination and a
distant light. Original publication materials and labels remain in the
publication workflow. The OSPRay binary and the CUDA device are explicit
benchmark inputs. [OSPRay distribution](https://ospray.org/downloads.html)

The control varied samples per pixel at 4, 16, 64 and 128. Each point
uses a fresh process and includes geometry loading and engine startup
in its recorded elapsed time. Compare alpha silhouette overlap and
mean absolute RGB error in common opaque pixels to the CPU Cycles
128-sample reference. The RGB and alpha errors use 8-bit channel values.

| Engine | First measured point with silhouette IoU ≥ 0.995 and opaque RGB MAE ≤ 2 | Elapsed | IoU | RGB MAE |
| --- | ---: | ---: | ---: | ---: |
| Cycles CPU | 64 samples | 3.04 s | 0.99584 | 1.544 |
| Cycles OptiX | 64 samples | 3.94 s | 0.99584 | 1.545 |
| OSPRay CPU | 128 samples | 3.85 s | 0.99602 | 1.815 |

These are also the highest measured sample counts within a four-second
budget for each engine. At 128 samples Cycles OptiX took 4.11 s and
matched the CPU reference silhouette, with RGB MAE 0.003. CPU Cycles
took 5.22 s at that quality. OSPRay rendered its four-sample preview
in 0.64 s and retained a measurable tone difference at 128 samples.
Each row is one run of this small cold-start control. Larger images,
repeated trials, other materials and interactive picking need their
own measurements. [Inputs and receipts](../development_data.md#december-21-181l-linked-cycles-and-offscreen)
