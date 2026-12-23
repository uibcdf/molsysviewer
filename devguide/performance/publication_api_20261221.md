# Prepared publication proofs in Python and Studio

`PublicationSpec` defines the physical width, resolution, paper and panel
layout. It freezes the prepared raster film, the aligned annotations and an
optional scientific plot. `PublicationProof.info()` records the input SHA-256
values and resolved rectangles. Studio's **Compose publication proof** uses
the same Python implementation. The existing saved figure and MSV own
the scientific observation and the live scene. [User workflow](../../docs/content/user/cookbook/figure_export_workbench.md)

## 181L anchors and TcTIM at 178 mm

The browser exercised production Studio controls and the real Python
dispatch, including an annotation with the wrong dimensions. It held
the 1,441-atom 181L view at the same frame and camera. Toggling the annotation
layer retained its original placement over the molecular image. The dark
PNG downloaded from Studio matched the headless Python output byte for byte.

The existing Studio PNG receiving checks also passed on both the prior
revision and this change. The receiver compared decoded native pixels,
after-cancel retry, the associated popup canvas, and requester isolation
after the canvas closed. An initial 130-second unit limit stopped the
last check. The paired rerun completed in 143–144 seconds on SwiftShader.

TcTIM used the validated vector plot from the editable Blender package.
At 178 mm, the two-panel layout left 77.6 mm for the plot beside the
molecule and 167.3 mm below it. The stacked PDF measured 178 × 278.01 mm.
An independent PDF reader found one embedded image, the molecular panel,
and extracted `Thr76`, `4.433`, `7.040` and `Beyond 8 Å` from the plot text.
Studio and Python generated identical stacked PNG, SVG and PDF files.
Studio can also download the JSON recipe with both input hashes. Both
layouts now have [comparable PDF proofs at 178 mm](../development_data.md#december-21-publication-review-at-178-mm)
for the human print review.

SVG layers are a static subset that preserves vector geometry and text.
The constructor refuses misaligned annotations, oversized images and
external vector resources. Pillow handles the display-ready raster path.
PDF and SVG-to-PNG conversion select the existing optional `rsvg-convert`
executable. The receiver used librsvg 2.62.4 and confirmed that the
declared physical width survives PDF export.
[Replay and shared evidence](../development_data.md#december-21-publication-api-and-matched-surface)

## Installed Jupyter receiving

JupyterLab and Chromium exercised the wheel built from `f7dd09cf` on
Linux with Python 3.14.10. The receiver verified the installed Python
modules and `viewer.js` against the wheel, and the actual kernel imports
against the frozen receipt. MolSysMT was the development provider at
`93532a1b`, with its Python and native files checked in the kernel.
The wheel SHA-256 is
`b0c53d5202c1878b892b0539495096bf3ce03f54a5e99c23c876e073dcd62ec6`.

Installed Studio downloaded 181L PNG and TcTIM PNG, PDF and JSON
through the live widget. Their bytes matched the earlier headless
references and Studio replay. The same kernel reopened both MSVs,
preserved the three 181L anchors, verified the 103 contacts and 68
scalar sites of TcTIM, and rebuilt the PDF from the downloaded recipe.
The complete receiver took 48.2 seconds and retired all of its processes.

An earlier diagnostic stopped before the third widget drew. The extended
receiver kept the same wheel and Jupyter kernel, closed the two original
widgets, reopened the sessions, and attached a fresh TcTIM widget to the
third cell. It waited for Mol* to draw all 3,983 atoms before downloading
the PDF through the reopened Studio. The original download, reconstructed
PDF and reopened Studio download were byte-identical. The instrumented
and ordinary runs both passed, in 53.3 and 52.6 seconds respectively.
This adds a receiving control without changing the installed runtime.
[Installed wheel and receipts](../development_data.md#installed-notebook-replay)

## Mol* surface extraction

The official Mol* default branch still pointed to `1e6fa68a` during this
run. The isolated compatibility patch from the previous checkpoint was
rebuilt and tested on the physical NVIDIA compatibility adapter. At the
same camera, the default molecular surface produced three WebGPU render
objects and one WebGL2 object. Mol* was using its WebGPU compute surface
extraction on the compatibility route. The object-level equality check
reported the difference. The mean absolute image difference for the
grid-coloured surface was 0.359 per 8-bit RGB channel, with stable consecutive
reads from each backend.

The [matched mesh control](../../molsysviewer/js/tests/perf/181l-molstar-backends.mjs)
explicitly disables GPU surface extraction on both backends. It passed
the same-camera geometry and consecutive-image checks. The grid-coloured
surface difference fell to 0.050 and the uniform colour passed at 0.021.
The visual result and extraction equivalence have separate measurements.
Both runs extend the isolated experiment. A maintained upstream
compatibility revision remains due.
[Upstream revision](https://github.com/molstar/molstar/commit/1e6fa68aaaf1c21d86a60fe18ef029024cadf560)

### Maintained provider check

The published Mol* 5.14.0 browser canvas still uses WebGL. The official
`master` snapshot `51e60324` is two commits ahead of `1e6fa68a`. Both
changes leave the graphics package untouched. The physical NVIDIA
compatibility replay still rejected the colour and picking pipelines
with implicit `first` interpolation. Only two of six native images
were distinct and the Asp10 O pick timed out. The reduced depth control
rejected the stored-depth read and passed the nearest comparison sampler.
[5.14.0 release](https://github.com/molstar/molstar/releases/tag/v5.14.0)
[Official source comparison](https://github.com/molstar/molstar/compare/1e6fa68aaaf1c21d86a60fe18ef029024cadf560...51e60324c52c8fddf0c14c9478e968078e8dfe81)

The same snapshot with the archived experimental patch produced six
distinct native images and the same pick in WebGL2, WebGPU and automatic
WebGL2 recovery. Recovery retained eight residue atoms with zero
renderables dropped. The mean absolute clipped image difference was
14.755 before the patch and 0.097 after it, in 8-bit RGB units. The
matched CPU surface mesh measured 0.050. This result qualifies the
tested experimental build on offscreen Chromium. WebGPU adoption still
needs a maintained compatibility fix. The visible Ixtlilton control
covers the tested core Vulkan adapter.
[Inputs and replay](../development_data.md#december-21-official-mol-provider-and-two-tctim-cuts)

On December 22, the official `refs/heads/master` still resolved to
`51e60324c52c8fddf0c14c9478e968078e8dfe81`. The official
`refs/tags/v5.14.0` still resolved to
`58043e50b1b8c75d68ea09de61ea40b7ee4bdd8e`. The tested development
revision is unchanged. Repeat the physical compatibility control when a
maintained revision changes the affected shader or depth path.

## Physical display

Ixtlilton had no graphical session on `seat0`, and its three GPUs reported
disabled displays. The follow-up used Nauta's active desktop. The installed
Qt control passed, and the GTX 1080 recovered the selected residue after
device loss. Ixtlilton later used its RTX 2080 Ti and an attached monitor.
The visible Vulkan probe passed there, with matching capture and
display and automatic WebGL2 recovery.
[Nauta results](181l_nauta_desktop_20261221.md)
[Ixtlilton results](../development_data.md#december-21-visible-vulkan-on-ixtlilton)
