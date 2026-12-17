# Moving a section without rebuilding every disc

**Implemented on December 17, 2026.** Reusing the editing meshes
brought p95 for one moving plane to 16.9–17.0 ms. With two visible
planes it reached 16.9–17.2 ms. Rotation with a fixed section measured
16.9–17.0 ms in the same launches. Two cold two-plane intervals
still exceeded 30 ms.

## What changed

The [previous build](https://git.uibcdf.org/MolI/molsysviewer/commit/d6e27a6d35111aee1592295ac0507910b4b2f2c6)
removed every editing disc and added a new transparent shape for
each visible section after each `sync_section_position`. Even the
stationary plane received a new mesh. The 110 updates of one plane
and 110 updates of the second plane created 330 new shape references
per opening during those two sweeps alone.

[SceneHandlers](../../molsysviewer/js/src/managers/handlers/scene-handlers.ts)
now retains a reference per visible tag and copies the last centre,
normal and radius. The radius depends on the camera, so a stationary
disc can also need new geometry. Missing cells are recovered. Hiding
or removing a plane still releases the disc. The existing
[triangle transform](../../molsysviewer/js/src/shapes/index.ts)
updates its representation and reuses the mesh when the node is a
triangle shape. Discs remain transparent and unpickable. A shape
added without a prior reference still gets its own node.

The browser probe found one stable reference and render object for
the first sweep and two for the second, with zero removals or
registrations during the sweeps. At each step we checked the first
vertex of every 64-triangle disc against its centre in Å, including
the stationary plane. The [channel browser test](../../molsysviewer/js/tests/e2e/channel-profile.e2e.ts)
also rotates a disc without moving its centre, checks a face pick
through the disc, clears one tagged shape independently, then tests
recovery, hiding and removal.

## Matched launches

We used the [previous 181L protocol](181l_interior_20261217.md#final-build-and-next-check)
on Ixtlilton with Chrome 159.0.8154.58, EGL on GPU 1 at PCI 03:00.0
(RTX 2080 Ti, driver 580.196.07) and a 1920 × 1080 buffer. Each pair
began with a new Python process and an empty NVIDIA cache. Its
second browser reused the cache and Python. The
[verified archive](../development_data.md#december-17-section-motion-and-editing-discs)
retains launch order, both browser builds' hashes and all clocks.

After a full orbit with the original section fixed in world space,
each message moves the selected plane along its normal by a sinusoidal
offset of amplitude 0.30 nm. Each next message follows a confirmed
draw. Each cell is rank 95 of 100 intervals in ms after ten warm-ups.
The table excludes timing instrumentation. It measures browser draws.
Physical presentation and direct manipulation by a person remain
separate observations. In particular the Studio drag handler moves
the clip and handles during the gesture and updates the discs on
release. We also checked the separate twelve-step pointer drags.

| View | Driver cache | One before | One after | Two before | Two after | Fixed cut orbit after |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary | Empty | 17.2 | 16.9 | 19.0 | 17.1 | 16.9 |
| Ordinary | Reused | 17.8 | 17.0 | 17.3 | 16.9 | 16.9 |
| Publication | Empty | 17.5 | 17.0 | 17.3 | 17.2 | 17.0 |
| Publication | Reused | 18.0 | 17.0 | 17.2 | 16.9 | 17.0 |

All eight comparisons improved in this series. There was one
uninstrumented pair per camera and build. Small differences at
this refresh interval need replication. An independently rebuilt
publication pair with timing enabled gave 17.0 ms for one plane
and 16.9 ms for two at both cache states.

## Where the interval goes

The [analysis](../../devtools/benchmarks/rendering_181l_review.py)
matches every message to a tick and validates the order of method
calls and draws. Delivery spans the previous applied draw to the
start of the next message, including the rest of that tick and
the scientific checks. Update ends when the message handler resolves.
Wait ends at the next tick entry. The first draw then completes
the interval. The three operations inside update are nested in that
time. GPU queries surround the full tick and overlap CPU work.
They were retrieved after the sweep and checked for disjoint events.

These are the ranges of p95 in ms over four instrumented launches
per build, including the two cameras and both cache states. Compare
each row separately. Percentiles do not add.

| Observation | One before | One after | Two before | Two after |
| --- | ---: | ---: | ---: | ---: |
| Delivery | 1.2–1.4 | 1.3–1.4 | 1.2–1.4 | 1.3–1.4 |
| Complete update | 10.4–11.2 | 10.1–11.8 | 10.2–11.0 | 8.6–9.7 |
| Clip inside update | 8.6–9.3 | 8.6–10.0 | 7.4–8.2 | 7.3–8.1 |
| Handle positioning inside update | 0.1 | 0.1 | 0.1 | 0.1 |
| Discs inside update | 1.6–1.8 | 1.4–1.8 | 2.7–3.2 | 1.3–1.5 |
| Wait for tick | 4.4–5.4 | 6.3–7.4 | 2.4–3.7 | 6.4–7.5 |
| Tick entry to first draw | 4.3–4.6 | 1.5–1.6 | 4.2–4.9 | 1.5–1.6 |
| GPU elapsed | 6.96–9.78 | 6.83–8.96 | 6.54–9.70 | 6.54–8.77 |

Most of the saving appeared at tick entry, when Mol* commits
queued scene changes. Updating two discs also became cheaper
because the fixed disc stays in place. In the ordinary one-plane
case the full handler sometimes took longer. Time saved can become
wait for the next browser frame. We cannot claim a consistent GPU
speedup.

### Two drawings in a tick

The initial timing probe counted two `didDraw` notifications per
measured step. A second probe recorded the actual sample index.
For each step both builds rendered the unjittered frame first
(−1 to 0) and then advanced temporal sampling (0 to 1, level 2).
The [Mol* tick](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-canvas3d/canvas3d.ts#L831)
can draw during scene commit and then enter the ordinary draw path.
The [temporal pass](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-canvas3d/passes/multi-sample.ts#L221)
explains the second notification. We retained both passes.
The installed npm package was Mol* 5.13.1. We compared the
matching tag at `a4e9cc79` in the separate checkout on `master`
at `3e4c9b42`. This change uses existing MolSysViewer transforms
and requires no new provider adapter.

## Recovery and next check

All 22 launches retained the same nine images per camera, selected
the same 53 lining atoms, preserved Asp10 O at index 82, and recovered
the camera, original structural plane and two independent mouth
planes. The controller kept the original model and frame throughout.
The two scientific MSVs, coordinates and atom tables matched the
frozen inputs. Every pair verified the 93 loaded add-on modules.

The updated plain two-plane series still reached 32.1 ms in the
ordinary view and 31.2 ms in publication, both on an empty cache.
The messages took 28.5 and 27.3 ms respectively. In a separate
instrumented publication launch the 31.5 ms step spent 24.9 ms
applying the clip. A rebuilt 31.3 ms step spent only 10.7 ms there.
There is more than one source of delay.

Next isolate the component options transaction, representation
updates and focus behavior inside clip application. Measure
scheduler pauses independently. Compare the first few steps
after adding a plane with steady motion. Retain both temporal
passes and check the real Studio drag and final release separately
from message completion. The 16.7 ms target remains open.
