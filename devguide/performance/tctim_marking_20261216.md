# TcTIM first marked draw after rotation

**December 16, 2026.** [c72fbdfa](https://git.uibcdf.org/MolI/molsysviewer/commit/c72fbdfa123c718f9768f38b8c5b9524c6ecfa14)
reduces the time to the first visible marking in a browser readback
by 71–75% on a cold NVIDIA cache. The first draw still takes more than
600 ms. Later visits and the orbit p95 remain open phase 0b work.

## Where the time went

The [moving pointer fix](tctim_pointer_20261216.md) kept the correct
atom under the pointer. Repeating the earlier protocol at `5406bd44`
still took 1,218 ms to resolve the first atom and 2,616 ms to draw the
mark. A traced launch exposed two long waits on program finalization.
The first precedes identification. After the hit, the renderer needs
programs for color, marking and depth. It already submits these links
together. The first location lookups can block until compilation finishes.

| Cold call on the main thread, ms | Earlier build, stages | Static guards, static |
| --- | ---: | ---: |
| Finalize pick programs | 1,155.0 | 177.6 |
| Finalize color, marking and depth | 1,264.9 | 284.4 |
| Draw marking depth | 0.7 | 0.5 |
| Draw mask | 0.3 | 0.3 |
| Overlay | 95.7 | 111.9 |

A separate pair with disjoint-checked GPU timers measured depth at
0.52 and 0.29 ms, mask at 0.23 and 0.12 ms and the sample including
overlay at 84.42 and 76.71 ms. These intervals can include gaps in host
submission. They overlap host intervals and must not be added to them.
Probing attached shaders and program use also perturbs timings. The
SSAO overlay still took 74–81 ms when preparation started just before
marking finalization or on the first hit. Neither experiment justified
a new preparation policy.

## Why the static program changed

The installed Mol* 5.13.1 [vertex chunk](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-gl/shader/chunks/common-animation.glsl.ts)
has three noise calls for wiggle and six for tumble behind uniform
conditions. Even at zero amplitude the compiler receives both paths.
The [upstream change](https://github.com/molstar/molstar/commit/4937a3ff2121bfda859dfe3f2ba5967cd2840f6f)
already addresses that cost. The development checkout on `master`
at `3e4c9b428` and the 5.13.1 source tag `a4e9cc794` were inspected
separately. The installed npm package supplied all runtime inputs.

The [compatibility entry](../molstar_compatibility.md#build-inventory)
sets two boolean defines when creating and updating the native animation
values. A positive amplitude enables that path. A wiggle layer also
keeps the wiggle path available at zero base amplitude. Retain the 5.13.1
texture layout, tumble seed and global pause. Crossing zero can select
a new program and incur a compile. Changing frame or rotating the camera
alone does not change either define. No Python API, molecular observation,
Movie clock, scene or session format changed.

The [browser guard](../reporting_protocol.md#native-picking-readiness-browser-guard-profile)
draws static, wiggle, tumble, combined, layer-only and restored states
on a real mesh. For each state it checks two clock samples and global
pause. The explicit-provider control verified all 1,034 consumed modules.
The original programs exposed both amplitude uniforms. The revised
programs exposed only the needed ones. All 18 PNGs per backend matched
the unmodified provider byte for byte on both SwiftShader and EGL.
The active states moved and every pause recovered the original pixels.

## Matched comparison

On Ixtlilton with Chrome 159.0.8154.58, ANGLE gl-egl, NVIDIA 580.196.07
and RTX 2080 Ti at PCI 03:00.0, each series started with its own empty
driver cache. The next two independent Chrome processes reused it.
The controls use the same verified `5406bd44` harness in both orders.
The four series below exclude GL tracing and timer queries.

Each launch rotated the original 3,983-atom TcTIM interface through
120 verified draws and returned to its original pose. At each step we
checked frame zero, model identity, position, up and target. Trusted
pointer events alternated A His96 atom 701 at (1066, 590) and B Thr76
atom 2460 at (1046, 601). Each visit checked the highlighted representation,
read 41 × 41 pixels and verified a change on clearing. After 102 visits
we requested the 900 × 600 PNG, checked both atoms synchronously and
completed 100 further steps. Only the initial reproduction used the
older order with synchronous picks before export.

| Cold process in run order, ms | First atom | Marked draw | Readback | Orbit p95 | Longest step | PNG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| reference, earlier | 1,275.0 | 2,517.1 | 2,545.5 | 16.9 | 113.4 | 470.7 |
| product, revised | 277.3 | 723.3 | 746.0 | 17.0 | 28.8 | 478.1 |
| replica, revised | 224.7 | 607.3 | 629.6 | 17.2 | 33.7 | 477.1 |
| second, earlier | 1,217.5 | 2,467.3 | 2,496.4 | 16.9 | 92.2 | 485.4 |

The three interaction times start at the pointer handler. Readback
confirms changed pixels in the browser. Physical presentation remains
unmeasured. All 1,224 visits passed. With reused caches the first mark
took 489–704 ms before and 221–289 ms after. Median draw time for the
100 revisits stayed at 34.2–34.4 ms and p95 reached 67.7 ms before
and 67.5 ms after. The ordinary orbit p95 still missed 16.7 ms.

The two cold export comparisons moved in opposite directions. A
separate pair without any hover before export took 412.1 and 427.9 ms
cold, 256.5 and 281.3 ms on reuse. There is no demonstrated export
speedup. All 32 launches including the diagnostics reproduced the
original PNG digest. The post-export synchronous picks include the
export wait in the cumulative elapsed time. Use the separate pointer
and capture measurements above.

## Recovery and scope

The [shared replay](../development_data.md#december-16-tctim-first-marking)
preserves the receipts, drivers, limits and hashes. The isolated receiver
matched all 1,904 import hashes and the exact serialized scene. Replaying
from the shared manifests into an empty directory regenerated the same
driver, both backend controls and three more identical TcTIM PNGs.
All 306 additional visits passed. The first cold atom, draw and readback
took 276.2, 710.8 and 739.3 ms, respectively. The original native
extension build revision remains unknown. Three fresh
launches per 181L figure recovered the original PNG bytes. Median
ordinary render time was 686.1 ms. The publication render took 613.6 ms
and total composition 745.4 ms. Inspection confirmed the two mouths,
projected Asp10 O and legend on the publication view. The ordinary
control retains its original clipping.

The source and strict fixture type checks, development build, 532 Node
tests and six SwiftShader browser suites passed. They covered native
picking, source atom indices, group interaction, channel profiles,
Movie playback and appearance. The initial Movie export stopped at
encoder lookup because the base environment lacks `imageio-ffmpeg`.
The affected suite passed with 0.6.0 in a disposable directory, including
the 720p MP4, popup and session. The scoped Python run passed 827 checks
including 31 TcTIM checks. One Windows memory test skipped on Linux.
Live Jupyter and visible Qt were deselected. Optional `beartype` was unavailable.
Hosted CI, installed qualification and human observation remain open.

## Next measurement

Repeat the [HP35 preparation study](hp35_preparation_20261216.md)
with the smaller programs. Compare the first hit after opening Studio,
stationary and moving input, repeated opening, memory and original
images. Check the cost of crossing zero for active animation separately.
The remaining [phase 0b work](../pre_1_0_rendering_work_plan.md#remaining-0b-work)
includes physical presentation, human trials and larger memory capacity.

The [HP35 study](hp35_variants_20261216.md) completed the interaction,
memory and animation measurements on December 16.
