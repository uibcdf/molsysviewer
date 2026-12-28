---
summary: Preserve a newer camera when older Jupyter draw feedback arrives late.
issue: MolI/molsysviewer#414
status: resolved
opened: 2026-12-26
closed: 2026-12-27
severity: medium
verification: measured
area: [camera, jupyter]
guard: tests/test_camera_intent_revision.py::test_delayed_draw_cannot_overwrite_a_newer_camera_even_if_received_after_set_snapshot
normative:
blocked_by: []
supersedes: []
---

# Delayed camera observations

## Resolution

[BindingMT #76](https://git.uibcdf.org/MolI/bindingmt/issues/76) saw
different Python readbacks with identical PNGs. Delaying a previous
perspective observation reproduced the cache replacement at radius
28.78694 after requesting orthographic radius 14. This demonstrates
a mechanism compatible with that report. The original run lacks a packet
trace to establish its exact timing.

The notebook timer and explicit snapshot reply now share a drawn
observation and its completed camera revision. Python checks the revision
both at receipt and after deferred dispatch. Older unversioned connectors
retain receipt-time ordering. The independent comparison camera keeps its
own checks. A cached `get_snapshot()` is immediate. For an acknowledged
live camera, [save the state asynchronously](../../docs/content/user/export/state.md#saving)
and read the file's `view.camera`. The default remains five seconds.

The [native camera control](../../molsysviewer/js/tests/unit/camera-sync.test.ts)
held the earlier revision through request and commit until the matching
draw. The [Jupyter case](../../tests/_jupyter_frame_authority.mjs)
delayed real widget packets from a perspective and an orthographic
draw on pentalanine. The earlier packet arrived after both commands.
The cached request survived and the second packet matched the saved
live camera. Run the [Python guard](../../tests/test_camera_intent_revision.py)
and select `tests/test_jupyter_live_capture.py::test_live_popup_step_before_session_save`
with `MOLSYSVIEWER_JUPYTER_TEST=1` after building the runtime.
