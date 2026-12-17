# Shared Mol* programs after native animation

**December 16, 2026.** [24ea428b](https://git.uibcdf.org/MolI/molsysviewer/commit/24ea428b12e33c3342d9f938f84a0adb3a2fcecd)
keeps a cached graphics program in the pending set while at least one
render item needs it. This removes a delay when highlighting HP35 after
turning animation off. The first draw of a new effect still waits for
its color program. The Python API, Studio opening policy, quality
settings, saved scenes and installed Mol* package are unchanged.

## Why the wait occurred

Mol* 5.13.1 [schedules variants when it creates them](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-gl/webgl/resources.ts).
Dropping a render item releases its handle. The reference cache keeps
the program available, and a later request for marking still processes
every pending marking variant. The [first trace](hp35_variants_20261216.md#unused-marking-programs)
recorded three of these links with zero uses.

The [build adapter](../../molsysviewer/js/scripts/molstar/pending-programs.mjs)
counts live handles on the private program entry. The last release
removes that entry's program from pending work. Reacquiring an unfinished
graphics program adds it back. Each handle releases once. The cache
key, compute path, shader sources, context reset and native disposal
remain under Mol* control. The [review](../../molsysviewer/js/scripts/reviewed-pending-programs.json)
binds this edit to the installed version and seven file hashes.
Retire it under [#39](https://git.uibcdf.org/MolI/molsysviewer/issues/39)
when a supported package passes these controls.

## Native control

Run the [browser guard](../reporting_protocol.md#native-picking-readiness-browser-guard-profile)
and [shared probes](../development_data.md#december-16-shared-programs)
from the reviewed checkout. The explicit provider builder verified
1,034 native modules against npm Mol* 5.13.1 and the earlier inventory.
The inspection checkout was `master` at `3e4c9b428`. The corresponding
release tag resolves to `a4e9cc794`. Neither checkout provided build inputs.

Chrome 159.0.8154.58 used sequential linking on SwiftShader and parallel
compilation on the RTX 2080 Ti under ANGLE EGL. Each backend followed the same sequence.

1. Add two spheres that hold the same unfinished pick and marking
   programs. Remove the first and identify the second by object ID.
2. Remove the second, lose and restore WebGL, then request marking.
   The original linked and finalized the unused program. MolSysViewer
   issued zero links and left it unfinished. Settle the camera helper's
   unrelated marking program before adding the spheres.
3. Acquire the same program twice, release one owner, pick and mark the
   other. Lose and restore WebGL again. The marked pixels and object ID
   survived. All 43 programs created in this last context received a
   delete call at disposal. No representation remained.
4. Compare PNG hashes within each backend. All four sphere states and
   the 18 [animation controls](tctim_marking_20261216.md) matched the
   unmodified provider.

Two details matter to reproduction. Chrome rejected restoration during
the loss event's own dispatch. The test awaits the next animation callback.
The first highlight also creates separate SMAA textures. On SwiftShader,
2,643 pixels differed at the contour between an immediate capture and
a restored one. A second synchronous draw still showed the first contour.
Waiting for the actual 160 × 560 and 66 × 33 textures gave identical
settled and restored images on both drivers. Keep the first image as
a separate comparison point.

## HP35

The [previous study](hp35_variants_20261216.md) at `e3586043` supplies
the product control. Each new launch used a fresh browser and empty
shader cache on Ixtlilton GPU 1, PCI 03:00.0, driver 580.196.07.
The [resource limits](water_lines_20261216.md#device-identity-and-limits)
were unchanged. These are single measurements per path, in milliseconds.
They cover software observations through draw. Physical presentation
requires separate measurement.

| Path | Earlier | 24ea428b |
| --- | ---: | ---: |
| First panel hover without effects | 116.2 | 117.9 |
| First panel hover after switching effects off | 733.8 | 116.7 |
| Same sequence with link tracing | 700.6 | 133.4 |
| Traced, wiggle requested again while paused | 719.2 | 300.0 |
| Moving pointer from first move through marked draw | 310.2 | 207.5 |
| Moving pointer from latest move through marked draw | 118.1 | 107.7 |

The two traces went from three animated marking links to zero and one
respectively. The reacquired wiggle program was used 21 times in both
builds. All three color programs were used. The untraced first draw
still includes compilation and its first use is substantially slower
than reuse.

| Effect | Earlier first draw | New first draw | New reuse |
| --- | ---: | ---: | ---: |
| Wiggle | 383.6 | 367.8 | 6.9 |
| Tumble | 524.4 | 548.2 | 7.1 |
| Both | 642.7 | 662.4 | 6.7 |

Each animation series matched all 36 original frame hashes, including
the pauses. Program counts still went from 61 to 79 and remained there.
The moving pointer recovered chains I and K and the background. The
34 captures retained the target identities. All accepted runs preserved
104,856 atoms, ten structures, 110 revisit witnesses, the camera,
frame 6, selections and markers. Check each image against the retained
[originals](../development_data.md#december-16-hp35-preparation-and-recovery).

## Recovery and resize

The initial recovery series failed its byte equality check. At panel
opening, the canvas already measured 1360 × 1080. Its textures still
occupied 457,024,195 bytes and its renderbuffers 57,912,275. After
restoration those values were 455,700,651 and 57,742,445. The program
count stayed at 61 and all eight PNGs matched. This failed observation
is retained as `transient-restore-ribbon`.

The old driver waited for the panel transition and the inset animation.
[Mol* resizes the canvas](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-plugin/context.ts)
and [applies the requested target sizes during rendering](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-canvas3d/canvas3d.ts).
The revised observer records both widths at layout completion and
again after the existing final temporal sample. Keep the original
panel clock. Compare the pre-loss and restored memory at the same
rendered size.

Two fresh runs and an instrumented one reached matching widths by the
first observation. A fourth run caught a 1378-wide target on a 1360-wide
canvas after the real slide. In that same run a separate controlled
1364 → 1360 resize reproduced **both** early byte counts exactly before
the next draw. This explains how the discrepancy can arise. The failed
run did not record the target width itself. All four new runs matched
the initial settled byte counts and resource counts after restoration,
again after marking and clearing, and through reopening. Each covered
two losses and eight images.

## Other scenes

[Three TcTIM launches](tctim_marking_20261216.md) used the same source
inputs, receiver import hashes and original interface. All 102 pointer
samples, chain A atom 701, chain B atom 2460 and three exported PNGs
passed. First marked draws took 686.7, 215.4 and 248.6 ms in launch
order. The generated scene hash matched. The MSV archive differs from
the earlier archives. The source ID, local reference and H5MSM creation
time are run specific. The manifests, remaining state, 128 HDF5 objects
and 82 datasets matched both controls. The comparator reads the embedded
data without following a saved path.

Independent MSV opens for [181L](181l_publication_20261215.md)
preserved the OpenCASTp observation, wall of 53 atoms, both mouths,
Asp10 O and the original structural cut. All three launches of each
view reproduced its original EGL RGBA digest. We kept the ordinary
and publication controls separate. The 181L service used CPUs 10–13,
a four-CPU quota, 5 GiB memory high, 6 GiB maximum and no swap.

| EGL view | Median mount | Median pick | Median render | Orbit p95 across launches |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 10.77 s | 6.7 ms | 731.4 ms | 16.9–17.1 ms |
| Publication | 11.35 s | 8.8 ms | 676.4 ms | 17.1–17.3 ms |

The publication median including composition was 791.8 ms. Both
orbits missed the 16.7 ms goal. These are headless measurements.

## Validation

The three JS build paths, scoped strict TypeScript check, unit bundle and
five core browser suites passed. The selected suites covered native
picking, source atom indices, group panel interaction, channel profile
and Movie playback. The [offline checks](../../tests/test_hp35_animation_variants.py)
compare saved observations without a machine-specific deadline.
[Cross-scene tests](../../tests/test_tctim_hover.py) cover TcTIM and
both 181L views. The local Python selection passed 872 tests. One
Windows memory test skipped on Linux. Live Qt and Jupyter were
deselected. Hosted CI, installed qualification for this revision,
physical presentation, visible Qt and human review remain open.

The first independent replay stopped before GPU launch because the
cache observer lacked its output directory. The shared script now
creates it in the empty workspace. A fresh run reconstructed the
drivers, matched the four native records exactly and recovered the
HP35 motion case. All 34 hit and marking observations, 110 revisits
and three image hashes passed. The other cases were measured during
the original qualification and checked offline.

## Next measurement

Measure the first active color program on the ordinary asynchronous
animation path. Record update, link, first lookup, first displayed
effect, next input and reuse separately. Include a change back to
static or to a different effect while the first is pending. Validate
the chosen state, camera, pause and images with the same controls
before considering a scheduling change. Keep Studio opening unchanged.
Track [physical presentation and human trials](../pre_1_0_rendering_work_plan.md#remaining-0b-work)
independently.
