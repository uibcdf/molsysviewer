---
summary: A pending screen pick can read the previous canvas size after a resize.
issue: MolI/molsysviewer#427
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: medium
verification: reproduced
area: [picking, rendering]
guard: molsysviewer/js/tests/e2e/native-picking-readiness.e2e.ts
normative: devguide/molstar_compatibility.md
blocked_by: []
supersedes: []
---

# Resizing during a screen pick · resolved

[Forgejo #427](https://git.uibcdf.org/MolI/molsysviewer/issues/427)
came from four `glMapBufferRange` warnings during a passing
`controls-visibility` run on `e3694c24`. That log did not identify
the individual resize or establish an incorrect molecular assignment.

## Reproduction

Use the [native WebGL2 control](../reporting_protocol.md#native-picking-readiness-browser-guard-profile)
on the sphere and line. Confirm that the original centre identifies the
sphere. Start an asynchronous pick and observe `pending` in the same
task. Resize before receiving it. Compare the old request with a fresh
pick at the new centre. The
[observations](../development_data.md#december-28-source-checks)
used Chrome 159.0.8154.58 and SwiftShader. Both stock Mol* 5.13.1
and the pre-fix MolSysViewer build rules gave these results.

| Change from 480 × 360 | Bytes per old buffer → requested | Result of polling the old request |
| --- | --- | --- |
| Grow to 720 × 540 | 43,200 → 97,200 | Four oversized reads and WebGL error 1281 |
| Shrink to 360 × 270 | 43,200 → 24,120 | Four reads using the old pixel layout |
| Swap axes to 360 × 480 | 43,200 → 43,200 | A hit using the old layout, without a GL error |

Mol* picks at one quarter of each dimension in this fixture. The four
arrays hold object, instance, group and depth data. The 5.13.1
`PickBuffers.setViewport` replaces the CPU arrays while a fence can
still refer to data from the preceding draw. A byte-count check alone
misses the aspect change. The matching upstream tag is `v5.13.1`.
The local upstream `master` at `3e4c9b42` resets its different reader
in `setViewport`. A replacement needs a separate receiving run.

## Resolution

The existing [screen pick adapter](../../molsysviewer/js/scripts/molstar/picking-readiness.mjs)
compares the full viewport and pick ratio. A changed layout retires its
fence and buffers. Each pending callback checks the identity of its
layout before polling, including after a replacement starts. The repair
leaves the ray helper alone. In the three isolated resize cases the
old fence was deleted once, the old request read zero buffers and the
new centre hit the original sphere without a GL error.

An early trial changed the drawing dimensions while the CSS centre
still referred to the old size. The guard uses Mol*'s `resizeCanvas`
and checks the measured CSS size. It verifies the new synchronous hit
before testing a fresh asynchronous read. An earlier asynchronous-only
trial missed once after growth on two CPUs. Its cause was not isolated.
Three successive two-canvas trials passed the combined checks, including
peer disposal and the unchanged camera on the other canvas. The guard
also repeats a layout unchanged and grows it by a single CSS pixel.
No operation deadlines changed.

On `1e47857e` both the complete native control and the original
`controls-visibility` scenario passed. The latter emitted zero
`GL_INVALID_VALUE` messages. Hardware WebGL and the visible Qt host
still need their own review.
