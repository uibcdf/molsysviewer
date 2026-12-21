# Native Mol* backends and approved figures on Ixtlilton

The isolated Mol* 6 runtime rendered live 181L and transferred its scene
and selection to WebGL2 after WebGPU device loss. Full visual parity is
open. The installed MolSysViewer wheel completed its Jupyter controls.
An approved 181L still and a new pentalanine scene were recovered from
portable MSV sessions.
[Shared evidence](../development_data.md#december-21-native-molstar-and-approved-figures)

## Native 181L in Mol* 6

The browser probe uses the upstream source at
[`3e4c9b428bbad63f6719e007d5468bd69260eebf`](https://github.com/molstar/molstar/commit/3e4c9b428bbad63f6719e007d5468bd69260eebf),
which reports `6.0.0-dev.0`. The retained bundle and lockfile receipt
identify the source build. It takes one structure from the frozen 181L
publication MSV. The independent browser builds the ball-and-stick and
surface representations in the Mol* state tree and changes visibility,
opacity and a pixel-scoped structural clip there. This source fixture
covers the molecular representations. The OpenCASTp wall remains
covered by the separately retained
[full scene comparison](181l_approved_cycles_and_publication_gpu_20261221.md#181l-scene-on-physical-webgpu-and-webgl2).
Ordinary MolSysViewer continues to use its packaged Mol* 5.13.1 dependency.

Chrome on an RTX 2080 Ti exposed hardware WebGPU core through Vulkan, an
NVIDIA compatibility adapter through ANGLE/EGL and physical WebGL2. Both
WebGPU routes produced live native image-pass output. The headless Vulkan
browser compositor showed its placeholder while the native screenshot
pass returned the scene and the native picker returned atomic loci. The
Vulkan presentation path needs a separate visible-display check.

Each row compares matched Mol* PNG readbacks at 798 × 598. Absolute
differences are averaged across all RGB channels on the 0–255 scale.
An unchanged readback means two successive versions produced identical PNG
bytes. The probe retains distinct intermediate readbacks where that
condition fails.

| Mol* state | Vulkan vs WebGL2 mean absolute difference | Compatibility vs WebGL2 mean absolute difference |
| --- | ---: | ---: |
| Ball-and-stick | 0.0025 | 0.0040 |
| Added opaque molecular surface | 27.31 | 0.0266 |
| Surface hidden | 0.0012 | 0.0554 |
| Surface visible at alpha 0.38 | 0.0005 | 18.43 |
| Plane cuts the structure and surface | 0.0005 | 235.94 |

The Vulkan opaque surface changed across three successive readbacks.
The compatibility translucent surface also changed across readbacks.
The compatibility clip returned a completely transparent film in this comparison.
General qualification still requires isolating the surface pass with an
identical camera and tracing the difference through native output and
compositor output.

## Native pick and device recovery

WebGL2 and Vulkan both returned chain A, Asp10 O, atom serial 83,
source index 82, model 1 and frame 0. The test selects the atom and then
the entire residue and checks their distinct sizes of one and eight.
The compatibility adapter failed its native pick with the shader diagnostic
that flat interpolation sampling `First` is unsupported there.

The probe explicitly destroyed the WebGPU device and refused further
adapter requests during the recovery interval. In both hardware runs,
Mol* automatically fell back to physical WebGL2. It emitted one fallback
with zero dropped renderables, preserved the selected eight atoms and
returned the same Asp10 O identity in the new context. The simulated loss
covers destruction with an unavailable replacement adapter. Other loss
modes and nonzero native model/frame changes remain open.

## Pentalanine stills

The [third-scene receiver](../../devtools/benchmarks/rendering_pentalanine_cycles.py)
starts from the packaged pentalanine demo and records source structures
8, 3 and 0 in that order. The MSV contains a signed dihedral measurement
and a trajectory plot with frame and atom provenance. MolSysMT and an
independent vector calculation agree on the ordered quartet
`[14, 16, 18, 24]` at −68.981047°, −154.857137° and −76.369493°.
The three editable Blender projects each reopen with the expected 62 atoms,
61 oriented covalent bonds, element materials and highlighted quartet.
The receiver checks centers, sphere radii, both bond endpoints, mesh counts
and actual material values. The three conformers produced distinct
640 × 480, 16-sample Cycles stills. A second Blender process reproduced
the first PNG byte for byte. This is a prepared still route with editable
ball-and-stick geometry.

## Approved 181L figure

The [publication producer and receiver](../../devtools/benchmarks/rendering_181l_approved_figure.py)
compose the approved 1600 × 1200 Cycles image with a separate transparent
layer for the channel key, both mouths and projected Asp10 O. The figure
and its sibling MSV retain the approved camera and section, render recipe
and scientific identities. The receiver compares the Blender camera
matrix with an independent projection from the reopened MSV atom
centroids. The largest deviation was 0.000041 px. It reconstructs the
composited pixels from the render and figure layer. CPU Cycles in a new
Blender 4.5.17 LTS process rendered from the reopened camera and section
at the same 16 samples and reproduced the original PNG and section geometry.

## Installed receiving and Qt

The local MolSysViewer wheel was built from `92f3f4a3` for Linux and
Python 3.14.10. The evidence verifies the actual Jupyter-kernel imports
and installed runtime members against the wheel. MolSysMT came from a
frozen development checkout with its recorded native extension, and
PyUnitWizard came from the development environment. Complete suite
qualification still requires an installed dependency pair.

The linked profile passed six controls with physical Chrome and Blender,
including navigation, transport recovery and rendering the fixed approval
while the live camera and section changed. Navigation frame-interval p95
was 17.70 ms without a render, 18.40 ms while starting a fresh worker and
18.30 ms with a reused worker in this run. The separate native site-pick
profile passed four picks with the same installed MolSysViewer artifact.

Ixtlilton had no active graphical seat or display socket for the session.
The [native visible-window walkthrough](../standalone_supported_environment.md#ixtlilton-visible-window-review)
remains open with the exact wheel. For installed receiving, launch the
native child scripts directly and put the wheel target before the source
checkout on `PYTHONPATH`. The pytest wrappers prepend the source checkout.
The current linked pane uses Jupyter widgets. A native Qt control for
following and approving the draft remains part of the phase 6 exit,
alongside gesture and pick behavior and recovery on a visible physical
GPU. The Qt Studio can receive the already completed still separately.

The scoped local gates passed 455 developer-guide checks and 59 figure and
Cycles checks. The Blender error-path test timed out in the sandbox and
passed in the bounded Ixtlilton unit. Ruff lint and the formatting checks
for the three changed Python files passed. The repository-wide format
check still reports 11 unrelated files.
