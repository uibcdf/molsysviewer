# Movie, collection recovery and trajectory input

**December 31, 2026.** The P7 development checks cover native video
and structural Cycles on CPU. P8 exposed a camera restoration error
and P4 exposed two different failures in keyboard input and the first
settled draw. The [shared record](../development_data.md#december-31-video-and-recovery)
contains the measurements, the observers and the verification script.

## P7 video

Use MolSysViewer `bdd7b20f`, MolSysMT `77bb6c10`, Recorda `90017534`
and PyUnitWizard 0.29.7. The live producer and independent recovery
kernel verified module origins, Python 3.14.10, the Rust extension and
the runtime digest. The editable version string in the Movie manifest
came from earlier metadata. The source hashes and runtime identify these
development observations.

In three fresh JupyterLab launches the L99A story produced six 1280 × 720
images at 2 fps with sample level zero. Source indices were 0, 0, 0,
1, 2, 0. The plot, label, contact status, measured distance and camera
followed the story, including reverse seeks and a return to zero. The
native distance agreed with the recorded nanometres converted to Å.
The scene and scientific result survived recovery and playback issued
zero scientific calls. The offline HTML also opened.

| Output | Elapsed seconds across launches | Median seconds | Maximum mean RGB error |
| --- | --- | --- | --- |
| PNG ZIP | 19.258 / 20.752 / 21.625 | 20.752 | 0.00017 |
| MP4 | 21.354 / 21.006 / 22.461 | 21.354 | 0.682 |
| WebM | 23.027 / 23.751 / 22.807 | 23.027 | 0.994 |

The first MP4 progress event arrived at 3.229, 3.493 and 3.942 s.
The median end-to-end throughput was 0.281 frames/s. The progress
event includes frame preparation and writing. FFmpeg 7.0.2 used
libx264 and libvpx-vp9. Cancel after frame 1, check the previous MP4
digest and the empty staging area, then repeat the export. The recipe
matched and only the manifest job ID changed. The largest mean RGB
difference between the two decoded MP4s was 0.125. The acceptance
limit is 6 per frame for video and 0.5 for PNG.

### Structural Cycles

Blender 4.5.17 on CPU passed the editable 181L project, the 181L still
and three-frame movie and the six-frame pentalanine story. The last
two ran with a live JupyterLab producer. Reopening preserved the
projects, the camera and frame order. The structural movie uses
3, 4, 5, 3, 4, 5 at 2 fps with 641 × 481 content padded to 642 × 482.
Cancellation during the third render preserved the destination. Resume
reused the first two frames. After corruption only frame 3 had to be
rendered again. Decoding matched the uninterrupted run.

One separate replay of the prepared inputs took 2.596 s for the
480 × 360 still at 16 samples. Loading the movie session took 4.584 s.
The six frames at four samples and four threads took 15.460 s including
0.601 s for final encoding. The still PNG and decoded video matched
their references exactly. These are individual timings for a prepared
scene. The interactive draft latency and navigation targets remain open.

## P8 collection lifetime

[Issue 436](https://git.uibcdf.org/MolI/molsysviewer/issues/436)
started with a 200-pixel difference on recovery. Use dialanine and a
pentalanine tab extracted at indices 0, 8, 3. Select local frame 1 and
atoms 0, 1, 2. Switch twice, capture 480 × 360, save MSVP, retire the
output and repeat on the restored project.

The first trace showed a saved camera applied while the new canvas
still had radius zero. The binary bootstrap then fitted frame 0. Waiting
for the requested frame before applying the pose preserved a deliberate
7 Å radius for 30 cycles. The observer's original summary had a fixed
count of four. The per-cycle records and 60 captures establish the
actual count.

With an automatic fit, the same change produced identical PNGs but
the reset command replaced the saved 10.465 Å radius and maximum with
8.125 Å in every recovery. Mol* 5.13.1 derives the maximum from the
current scene and clamps the radius. A new mount now applies the
saved camera state directly after the first complete draw and waits
for a second draw. Existing mounts keep their live camera. See
[the controller](../../molsysviewer/js/src/managers/viewer-controller.ts)
and [the Jupyter lifetime guard](../../tests/_jupyter_collection_lifetime.py).

On `78a1a98e`, the automatic sequence matched the complete camera,
all 62 atomic coordinates, selection and pixel hashes in 30/30 pairs.
The headless Vulkan run on the RTX 2080 Ti at 03:00.0 created 150
controllers and recorded 180 activation draws. All 180 Python weak
references retired. Each collection ended with zero registered widgets
and no live controllers after browser collection. No canvases, capture
requests or tracked child processes survived the run.

The kernel RSS went from 418.1 to 425.3 MB. Collected JS heap went
from 91.5 to 102.2 MB. Native allocations at capture were constant
at 176,975,600 bytes. Peak summed process RSS was 2,561,604 KiB and
device-wide framebuffer usage reached 709 MiB. The RSS sum can count
shared pages more than once. The device figures include all GPU
clients. Repeat with a longer idle tail to distinguish the heap trend
from application retention. The final 18 collection tests included
30 live JupyterLab opens and the redisplay scenario.

## P4 keyboard and dynamic selection

[Issue 437](https://git.uibcdf.org/MolI/molsysviewer/issues/437)
reproduced in JupyterLab when the plot range had focus. An ancestor
intercepted ArrowRight. The range now keeps unmodified navigation keys
local and lets the browser perform the native action. The source and
popup checks exercise a cancelling document handler and a modified
shortcut. The live keyboard sequence is Right, Right, Left, End,
Left, Home. It selects 1, 2, 1, 9, 8, 0 on a non-monotonic trajectory.

[Issue 438](https://git.uibcdf.org/MolI/molsysviewer/issues/438)
concerns the first draw after a budget freeze. The distance query
selects atoms within 0.45 nm of atom zero without periodic wrapping.
Three sets of 102 native key actions on `78a1a98e` and `77bb6c10`
reached every requested frame. At the first budget overrun the kernel
froze the region at 1, 1 and 2 after 27.96, 27.76 and 26.51 ms.
Each first settled draw still contained the previous membership. The
next draw caught up. On `44d1c867` the same budget also triggered in
all three launches. The observer checks the live component separately
from the region list and compares the kernel selection with an
independent Cartesian distance calculation until the freeze.

On `b227bd9c`, the controller waits for outstanding region replies
even after a summary has changed the mode to static. Three new
launches with `77bb6c10` produced 306 correct first draws. Two froze
at index 2 (30.63 and 29.23 ms). One remained dynamic throughout.
The source and popup passed the independent cross-frame freeze and
pending-close scenario. The 33 focused JS tests passed. Input to the
next animation callback had p95 values of 235, 351 and 232 ms on
software rendering. The different amount of scientific work prevents
a speed comparison. Keep the 25 ms limit and investigate the cost of
`select_within` with [MolSysMT #829](https://git.uibcdf.org/MolI/molsysmt/issues/829).
A separate profile found calls through
`get_contacts` and `get_distances`.

## Maintenance review

The [history replay](../pre_1_0_speed_and_maintenance_plan.md#reproduce-the-change-history)
gives 124,721, 131,011 and 131,165 product lines at `0dd6fac9`,
`6512b6c1` and `b227bd9c`. The count above 1,000 lines stays at
24 and above 2,000 at five. Since G5, 14 product files changed.
Before the camera and keyboard fixes, the JSON loader and Python
core had the most churn at 63 and 59 changed lines. The top recurring
pair was core and lazy molecular transport, three times. G5 and the
current development tree have 817 digested public callables and the
contract check found zero changes across 1,056 declarations.

The largest risks appear at ownership boundaries.

- Studio panel navigation starts at
  [selectWorkspacePanel](../../molsysviewer/js/src/managers/viewer-controller.ts).
  The controller announces the old mount and selects the new panel.
  [Python dispatch](../../molsysviewer/viewer/core.py) validates the
  endpoint and panel before delivering actions. The
  [lifecycle owner](../../molsysviewer/viewer/_panel_lifecycle.py)
  handles rollback, suspension, subscription retirement and close.
  The [endpoint tests](../../tests/test_addon_panel_endpoints.py)
  exercise stale sends, reentrant failure and independent windows.
- A right-hand pick follows the explicit pairs in the controller.
  The selected right indices map to left source atoms before
  `setFromAtomIndices`. The accepted Python projection returns to the
  live canvases, preserving the right highlight only while the mapped
  left set agrees. The [comparison receiver](../../tests/_jupyter_viewer_collection.mjs)
  checks the recovered pick after the source tab closes.
- The [collection presentation](../../molsysviewer/viewer/collection_presentation.py)
  owns the ticket, endpoint, generation and mount. An accepted draw
  still needs the correct scene stamp before changing the active view.
  The saved pose belongs to the view. The mount applies it at the
  draw barrier. The controller must discard late replies and the
  collection must cancel pending work when a client leaves.
- The [lazy transport](../../molsysviewer/transport/lazy_molecular.py)
  owns its fallback copy. Closing the view releases that copy.
  The [optional topology cache](../../molsysviewer/transport/_topology_cache.py)
  belongs to the collection, has four entries and a 64 MiB ceiling,
  and discards departed members. The [tab comparison](topology_reuse_20261226.md)
  keeps it and typed delivery opt-in. The [SVG proof](publication_vectors_20261230.md)
  retains only its own small vector output. The [trajectory cache](trajectory_20261229.md)
  retains 512 memberships per view and invalidates on edits or a freeze.

Three disposable rehearsals exercised specific omissions. A preview
action without its handler missed the expected shape. A scalar
method label omitted from the stored record came back as None. A
late draw with the current ticket and a wrong mount passed when the
mount check was removed. Each failed its focused test and passed
after restoring the mapping. The scalar exercise used the internal
group index after digestion. The first attempt used the public
residue spelling at that boundary and failed before persistence.
These exercises leave the public contract intact.

The remaining work includes a complete cache and branch review,
rechecking the ownership paths after any changes and measuring the
extra camera draw against the tab target. The cold one-second target,
physical presentation, C1 and the visible Qt run remain open. A display
was unavailable on Ixtlilton. Headless Vulkan establishes rendering
and disposal under the tested conditions.

## Replay

Verify the shared record before using its scripts. The offline
check reads the saved measurements and compares scientific outcomes.
For a fresh run use clean scratch copies and inspect the launchers
first. Replace their recorded temporary paths with new task-owned
paths. Use `MolI_dev@3.14`, the [verified Studio setup](studio_181l_20261229.md#repeat-the-studio-observation)
and the [Blender inputs](../development_data.md#december-31-video-and-recovery).
The archived observers are diagnostic copies of the named test files.
Place each driver in its own scratch directory with `tests/` and
links to the selected checkout's package and documentation.

- For P7 use `input-setup.sh.txt`, `story.py.txt` as
  `tests/_movie_story.py` and `movie.sh.txt`. Use `cycles.sh.txt`
  with the verified Blender executable and `cycles-timing.py.txt`
  for the extra replay. The prepared still, film and session are in
  `still.zip`, `film.zip` and `film.msv`.
- For P8 use `exact.py.txt`, `exact.mjs.txt` and `live.py.txt`
  as `_jupyter_collection_lifetime.py`, `_jupyter_viewer_collection.mjs`
  and `_jupyter_live_capture.py`. Run `exact.sh.txt` with the
  selected headless GPU. The earlier `auto` and `explicit` trials
  used the intermediate bundle and are retained for diagnosis.
- For P4 use the `keys` Python and JavaScript timing files and the
  `keys-live` launchers under the corresponding `_jupyter_` names.
  The `keys`, `current` and `fixed` scripts distinguish the two
  providers and the two runtime revisions. `trace.sh.txt` prepares
  the second provider. The P4 and P8 checks require the runtime
  hashes recorded with each trial. Use the saved version for each
  comparison.
- For maintenance use `m1.py.txt` with the three endpoints above.
  The disposable rehearsal copies the source into scratch. The
  two parts `rehearse.py.txt` and `fix.py.txt` preserve the initial
  failed attempt and subsequent correction. Apply the group mapping
  before testing the field on a fresh replay.
