# TcTIM rotation and first pick

**December 16, 2026.** MolSysViewer submits the requested picking
programs together on a driver that supports parallel compilation. This
happens when Mol* starts an identification. There is no startup job,
timer, camera callback or listener to cancel. The [previous change](tctim_hover_20261216.md)
protects the resulting asynchronous pixel read. This change addresses
the time before that read starts.

## Native control

In npm Mol* 5.13.1 and the corresponding tag `v5.13.1` at
`a4e9cc794`, [both identification paths](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-canvas3d/canvas3d.ts)
ask the shader manager to finalize the pick programs synchronously.
This includes `asyncIdentify`. The [manager](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-canvas3d/helper/shader-manager.ts)
links required frame programs together. Picking is outside the normal
frame list. For an unlinked pick program the [finalizer](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-gl/webgl/program.ts)
links that program and requests attribute and uniform locations. The
first lookup can wait before the next program gets submitted.

The [browser control](../../molsysviewer/js/tests/e2e/native-picking-readiness-scenarios.ts)
uses independent native plugins with a mesh sphere and a line. One
starts with a synchronous pick and the other starts asynchronously.
We observed WebGL calls without changing their results. Both plugins
found the sphere before, during and after the pending read. The retained
surface still worked after disposing its peer.

| Driver | Parallel compilation | Links before first location lookup, before | After |
| --- | --- | ---: | ---: |
| RTX 2080 Ti, ANGLE gl-egl | Yes | 1 of 3 | 3 of 3 |
| SwiftShader | No | 1 of 3 | 1 of 3 |

The physical-device assertion failed on the original harness and passed
on the revised build. The core browser lane uses SwiftShader and checks
the fallback here. Both orders were identical between the two plugins.
The [build inventory](../molstar_compatibility.md#build-inventory)
checks the four native files. The module calls the provider's existing
`linkPrograms` for a synchronous request for the single variant
`pick`. The call precedes the existing finalizer. A pointer listener
cannot cover synchronous identification by code and can run on a
gesture for which Mol* never requests a pick.

The separate Mol* development checkout on `master` at `3e4c9b428`
includes [idle preparation](https://github.com/molstar/molstar/blob/3e4c9b428bbad63f6719e007d5468bd69260eebf/packages/graphics/src/canvas3d/canvas3d.ts#L1939-L1956).
It supplied no runtime inputs. Test the first pick before warm-up,
rotation during preparation and cancellation on this implementation
before dropping the compatibility entry. No upstream report was sent.

## What happens during rotation

Each launch recovered the same [TcTIM interface](tctim_hover_20261216.md#pointer-and-pixels).
The experiment rotates the camera through 120 confirmed draws before
the first pick. It checks every applied position, target and up vector,
model identity and frame zero. It restores the exact cookbook pose
before moving the pointer. Clearing the mark precedes a 900 × 600
PNG and the original 100-interval orbit. The first orbit includes the
initial draw. Each schedule starts with an empty NVIDIA driver cache.
The next Chrome process reuses it. All times are milliseconds.

| Exploratory schedule | Longest cold step | Longest reused step | First cold atom | First cold marked draw |
| --- | ---: | ---: | ---: | ---: |
| Ordinary build | 105.1 | 21.3 | 1,879 | 3,275 |
| Link pick and marking at the first step | 1,309.1 | 257.8 | 62 | 314 |
| Link pick only at the first step | 578.4 | 207.7 | 60 | 1,461 |
| Link marking only at the first step | 879.3 | 43.6 | 1,927 | 2,136 |
| Link both on the first pointer move | 90.1 | 17.3 | 1,973 | 2,189 |
| Also prepare the shaded overlay on that move | 103.4 | 22.3 | 1,886 | 1,899 |
| Link only the programs requested by the pick | 115.2 | 17.3 | 1,258 | 2,591 |

Starting both groups on movement of the camera saved nearly three
seconds on the first marked draw and delayed a navigation frame by
more than a second. Even the marking-only cold run had an orbit p95 of 16.9 ms
despite the 879 ms gap. The service CPU counters showed no throttling
during that orbit. The combined cold run did have six throttled periods.
The gap by itself cannot distinguish GPU queueing from browser scheduling.
Keep the longest step alongside p95.

Preparing the overlay on pointer movement gave the shortest marked
draw among the pointer experiments. It still took 2,104 ms to read
the marked pixels. The background took 1,980 ms to identify on the
cold run, against 1,271 ms when linking only the requested pick
programs. A second experiment prepared the overlay after a real hit.
It took 2,432 ms to draw the first mark. Both experiments remain
outside the product. Studio's [dock preparation](hp35_preparation_20261216.md)
is unchanged.

## Matched build comparison

We ran two pairs, reversing the launch order for the second pair.
The original harness includes the new native test
fixture with the shipping compatibility modules at `a2879a48`.
We rebuilt it from the original scripts for the last series, matched
the earlier harness hash, then rebuilt and verified the updated harness.
The instrumented script only observed WebGL calls in these four series.
In each launch the pointer visited chain A His96 (701), then chain B
Thr76 (2460), then made 100 more visits. It left the molecule between
entries. We checked local marked pixels, source atom identity and two
independent synchronous picks. All 1,224 entries passed. Every PNG
matched the original bytes after clearing the last mark.

| Build in execution order | Cache use | First atom | First marked draw | Pixels read | Revisit p95 | Longest step |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Original | Cold | 1,897 | 3,255 | 3,287 | 51.1 | 84.0 |
| Original | Second | 352 | 749 | 778 | 34.8 | 23.7 |
| Original | Third | 362 | 511 | 534 | 34.7 | 17.4 |
| Updated | Cold | 1,224 | 2,503 | 2,534 | 67.6 | 104.1 |
| Updated | Second | 341 | 688 | 707 | 67.5 | 185.0 |
| Updated | Third | 134 | 294 | 317 | 34.4 | 17.7 |
| Updated repeat | Cold | 1,240 | 2,483 | 2,513 | 34.6 | 83.3 |
| Updated repeat | Second | 356 | 747 | 777 | 34.5 | 17.1 |
| Updated repeat | Third | 126 | 271 | 293 | 34.5 | 17.5 |
| Original repeat | Cold | 1,881 | 3,175 | 3,211 | 51.0 | 87.7 |
| Original repeat | Second | 349 | 696 | 718 | 34.5 | 28.2 |
| Original repeat | Third | 343 | 490 | 520 | 34.5 | 17.6 |

Atom, draw and pixel times start at dispatch to the pointer handler.
The last column is the maximum interval during the preceding rotation.
In the cold pairs,
identification fell by 35.5% and 34.0%. Drawing the mark took 23.1%
and 21.8% less time.
On the first control the three link calls were separated by 472 and
654 ms. The new build submitted all three within 0.1 ms before
finalization. The combined 600 revisits per build had medians of 34.4
and 34.3 ms. There were 18 and 17 draws over 50 ms, respectively.
The slowest updated orbit step took 185 ms before the first pick.
No program linked during any of these 12 initial orbits. The updated
build's first orbit p95 still reached 17.0 ms. Keep the 16.7 ms
target open.

The second launch after a cache reset was inconsistent. One updated
run took 747 ms against 696 ms on its control. The two builds' median
PNG times across the six runs were 313.9 and 344.4 ms. The cold
difference changed sign with launch order. Repeat with independent
export timing before attributing an effect to this change.

On a separate pair, we moved first to empty canvas. Cold time to the
correct empty response fell from 1,995 to 1,263 ms. On cache reuse it
rose from 334 to 350 ms. The subsequent first atom still had to pay
for marking. Its draw took 1,519 ms cold against 1,389 ms in the
control. This route did no speculative marking work.

## Independent checks

The uninstrumented [previous input schedule](tctim_hover_20261216.md#pointer-and-pixels)
waits two seconds after mounting instead of starting with rotation.
The isolated replay on the earlier build took 2,976, 669 and 308 ms to
draw the first mark. With this change the three times were 2,497, 780
and 325 ms. All 306 entries and three PNGs passed. Revisit p95 reached
67.8 ms in the second launch. Physical presentation remains unmeasured.

On 181L the original and publication scenes each recovered three
times. All six RGBA digests, the source, geometry, clipping, image
settings and the publication layout matched the December 16 controls.
The ordinary render took 555.5 ms at the median. The publication render
took 569.7 ms and the composed result took 677.2 ms. These are
regression checks on CPUs 10–13. The software checks ran on other
cores during part of this test. Visual inspection of the two new
PNGs confirmed that the publication view retains both mouth labels,
the projected Asp10 O marker and the wall key. The cleared TcTIM
view shows the blue and orange interface without a retained hover.
Independent human interpretation is still open.

The [shared receipt and replay](../development_data.md#december-16-tctim-pick-linking)
cover all 43 TcTIM launches. The [offline tests](../../tests/test_tctim_hover.py)
check link order, background hits and recovery without imposing
driver-specific deadlines. The [moving pointer follow-up](tctim_pointer_20261216.md)
covers changed targets and leaving the canvas while a read is
outstanding. Measure the marking pass separately from identification
before trying to speed up the rest of the interaction.

## Validation

The shared files reproduced the two launchers, observers and drivers
byte for byte in a fresh directory. All 19 TcTIM tests passed. The
broader Python selection included them and passed 805 checks. One
Windows memory check skipped on Linux. Live Jupyter and visible Qt
were deselected. Optional Python runtime type checking with `beartype`
was unavailable. The development runtime build, TypeScript checks
and 532 JS tests passed. The seven SwiftShader suites passed with
their existing deadlines, covering context menus, native picking,
source indices, coordinate edits, group interactions, channel profiles
and scene identity. Hosted CI and installed qualification of this
change remain pending.
