---
summary: Recognize the camera revision marker when replaying a portable HTML scene directly.
issue: MolI/molsysviewer#373
status: resolved
opened: 2026-11-26
closed: 2026-11-26
severity: low
verification: reproduced
area: [camera, html, export]
guard: molsysviewer/js/tests/e2e/exported-page-framing.e2e.ts
normative: devguide/scene_contracts.md
blocked_by: []
supersedes: []
---

# Camera revision in direct HTML replay

[Forgejo #373](https://git.uibcdf.org/MolI/molsysviewer/issues/373) reports
that a QtWebEngine embedder received an unknown-operation warning when it
loaded the JSON written by `view.export.html(..., inline_messages=False)`
through the controller. The reported molecular selection and focus worked.

Chromium reproduced the warning on `0839d1ee` with a real Python export and its
own copied runtime. Direct replay received the revision-zero marker and drew
the exact saved position, target and up vector. The negative regression
failed on the warning assertion after verifying that native draw.

`CameraSync` owns revision ordering in hosts that synchronize peers. The
direct controller now recognizes the typed marker as metadata. The saved
snapshot continues to reach the existing camera action. Both the inline
export and the JSON sidecar keep the fresh revision marker and snapshot.

The guard builds both export forms from a real periodic system. It imports
the shared runtime and replays the JSON in a bare controller, then opens both
actual pages. It observes a fresh native draw and compares the saved camera.
The browser suite retains its periodic geometry, controls and failure-state
checks. The bidirectional scientific popup and Qt bridge reload suites
also pass in Chromium. The original report supplies the native
QtWebEngine observation.

The development runtime changed from SHA-256
`2194eecad635af4fc4ae096a21c0cbdc944228e79fc40b7340720479e8536136`
to `c236247d2c87105bca7e2030f6438bc20d5322d420811e4334cc8e2477f7e713`.
Scoped receiving uses MolSysMT `853e97600c26e8324c4bc0816558c7e8a8b254d6`,
Mol* 5.13.1 and Chromium 158.0.8127.36 on Linux with software WebGL2.
TypeScript, 497 JavaScript cases and 33 Python camera/HTML cases passed.
All four browser fixture processes opened the frozen MolSysMT source and
its native extension. The tutorial now explains where to serve the sidecar.
The notebook validates with its original code and outputs, and the Sphinx
HTML build passes with warnings treated as errors.

The original failing browser log has SHA-256
`0f076e585e4567a2b172ae4a0fd68a67dff6d6e3193e1246edba5579fb27ee96`.
The corrected browser log has SHA-256
`73507371c90876bc9c93963711e6069c56288865c4a900585107e4ade41ed409`.
