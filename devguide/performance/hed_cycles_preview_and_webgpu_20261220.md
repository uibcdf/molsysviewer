# HED Movie preview and physical GPU comparisons

## Movie geometry and publication

A second [HED Movie](hed_cycles_movie_20261220.md) switches the ligand to a
molecular surface at 1000 ms and restores spacefill at 2500 ms. It hides
the pocket at 1500 ms and brings it back at 2000 ms. The surface has 1672
triangles and opacity 0.58. The Mol* draw, GLB and Blender worker
independently check geometry ownership and opacity. The surface follows
HED through the synthetic 100 Å displacement. Both pocket meshes disappear
from the transfer while their region is hidden.

The decoded six-frame MP4 is 1024 × 576 at 2 fps, with timestamps from
0 to 2.5 s and a duration of three seconds. The greatest per-frame mean
absolute RGB error against the composed PNGs was 0.644 on an 8-bit scale.
In Jupyter an interrupted Cycles run retained the previous output. Its
retry reused the first film and rebuilt a corrupted second film. A separate
run killed FFmpeg after the second frame. It retired the child and kept
the previous MP4. A changed Blender project invalidated export with a
complete cache. Restoring it permitted reuse of all six films. Ordinary
Mol* Movie produced MP4, WebM, PNG and HTML in Jupyter with Blender absent
from PATH. Its saved scene reopened and its HTML replayed offline.
[Shared inputs and receipts](../development_data.md#december-20-linked-cycles-movie-and-gpu)

## Linked preview in Jupyter

Configure a trusted prepared Movie and display its pane next to the canvas.
The slider seeks exact prepared sample times through Movie. After 150 ms
without a newer slider request, Cycles renders 320 × 240 with four samples
and then 640 × 480 with twelve. The pane supports pinning, retrying and
cancelling. A new request invalidates older images immediately and waits
for the old Blender child to retire before dispatching. Closing the pane or
its MolSysView releases the pane's widget comms. Movie edits invalidate the
prepared preview.

```python
from IPython.display import display

display(view)
preview = view.movie.open_prepared_cycles_preview(fps=2)
display(preview.widget)
```

In JupyterLab two slider intents superseded a request with an active
Blender child. Only the draft and refinement at 2000 ms arrived and
the canvas drew structure 2. Thirty pane open and close cycles on the same
kernel left zero retained panes or Blender children. Closing the
original view with a new worker in flight retired the child and left the
old pane empty. Reopening the MSV in the same kernel delivered a refined
sample on the new canvas.

A three-request experiment rendered the same samples in the order 02,
04, 02. The cold and reused Blender processes produced identical PNGs
and render receipts. Three cold processes took 6.22 s. A single reused
process took 1.38 s including startup and exit. The pane uses isolated
cold workers. A persistent service requires idle expiry and resource
ownership during cancellation.

The pane follows prepared Movie times and their saved camera, clips and
lighting. Mol* remains interactive. Live Cycles updates for subsequent
camera or cut changes, independently owned comparison panes, transport
reconnects and visible Qt remain phase 6 work.

## Physical Vulkan and WebGL2

The [native comparison](../../devtools/benchmarks/rendering_181l_webgpu.py)
loads 6904 archived OpenCASTp wall triangles and their two clip planes.
The [browser control](../../molsysviewer/js/tests/perf/181l-webgpu.mjs)
draws the same camera, depth and triangle identifiers at 256 × 256.
Native wgpu 0.31.0 used Vulkan on an NVIDIA RTX 2080 Ti with driver
580.196.07. Chrome 159 exposed WebGPU in a secure loopback context and
returned no adapter with the tested flags. Its explicit ANGLE/EGL
WebGL2 path reported a physical NVIDIA RTX 2080 Ti.

The paths produced identical bytes for the opaque wall, for both
clipping planes with opacity 0.58 and for the clipped wall translated
4 Å. The two cuts reduced untranslated coverage from 7559 to 4449
pixels. Independent CPU rays checked 7225 positions per image. Three
translated-wall picks were sensitive to an offset of 1/128 of a pixel
and are recorded with both triangle IDs. The GPU paths agreed at those
positions. Destroying the native device and requesting a fresh one
reproduced the clipped draw byte for byte.

The native GPU reused input and output buffers for real HP35 trajectory
planes at 104,856 and 314,568 atoms. Uploading, unpacking and reading
back frames 0, 5, 9, 5 and 0 preserved every coordinate bit and atom
order. These are transport measurements. The 181L comparison uses
RGBA identifiers and opacity. Blending overlapping owners, Mol*
interaction and annotations, browser WebGPU and visible Qt need their
own checks. The [matched Cycles still](181l_cycles_optix_20261220.md)
compares CPU with OptiX. Equal-quality and equal-time tests against a
separate native offscreen renderer remain open.
