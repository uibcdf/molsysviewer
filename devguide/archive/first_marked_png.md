---
summary: The first marked PNG waits for the selection edge textures
issue: MolI/molsysviewer#434
status: resolved
opened: 2026-12-30
closed: 2026-12-30
severity: medium
verification: reproduced
area: [capture, rendering, selection]
guard: molsysviewer/js/tests/e2e/studio-image-export.e2e.ts
normative:
blocked_by: []
supersedes: []
---

# Resolved first marked PNG

The first 181L PNG in a fresh JupyterLab canvas differed from
the repeat at 3,820 pixels. The [P7 replay](../performance/marked_png_20261230.md#replay)
uses the saved camera and the same 53 selected atoms.

In Mol* 5.13.1 the main image pass and the selection mask have
independent SMAA resources. The existing wait covered the main
image. The first marking sample created its antialiasing pass
inside synchronous rendering. All 16 samples used placeholder
textures. The raw mask, depth and base image agreed with the repeat.
The edge target differed.

Commit `4174c981` acquires the native marking antialiasing pass
when postprocessing uses SMAA and Mol* reports active marks.
[Image readiness](../../molsysviewer/js/src/plugin/image-assets.ts)
waits for both passes under the same cancellation signals.
The [reviewed input list](../../molsysviewer/js/scripts/reviewed-image-assets.json)
includes the marking implementation. Unmarked exports keep the
single-pass path. The first export uses the requested sampling
and requires one render.

The [Studio guard](../../molsysviewer/js/tests/e2e/studio-image-export.e2e.ts)
uses the independent witness canvas. It selects three atoms,
waits for a native selection marker and observes the edge texture
sizes at entry to the first render. It compares decoded RGBA for
the first and repeated images. The size check catches the missing
pass even if the fixture has too few visible edges to expose the
difference in the image. The [unit control](../../molsysviewer/js/tests/unit/image-assets.test.ts)
also covers an incomplete upload, cancellation and the unmarked
path. Both passed locally. Three fresh JupyterLab runs reproduced
the reference PNG on the first export.
