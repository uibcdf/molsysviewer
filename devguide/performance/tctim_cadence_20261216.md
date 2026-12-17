# TcTIM orbit, reuse and cold picking

**December 16, 2026 · source measurements.** Keep the proposed 16.7 ms
p95 target open. The [original orbit](181l_interaction_20261215.md#tctim-interface)
and the independent replay both missed it by 0.1–0.2 ms. The browser
animation clock and variation in callback and draw times account for
most of the interval. The timed GPU work finished before the following
update in every instrumented sample. There is a separate, much larger
delay on the first pick with a cold driver cache.

## Matched scene

We repeated the [recipe](../../docs/content/user/cookbook/tctim_interface_figure.py)
on MolSysViewer `d0a9e2e08771ea868a7e2bb3b17aaabfc62cad33`.
The molecular input, ordered table of 3,983 atoms, coordinates and
entire serialized browser scene matched the December 15 SHA-256 values.
The independently saved MSV has a new internal source ID and an HDF5
creation time. The manifest, remaining state, datasets and other HDF5
attributes matched. Reloading reproduced the 103 nonperiodic interchain
Cα pairs within 8 Å and the 34 participating residues per chain.

The exporting process recorded the files it imported. All but the
generated version module of 645 MolSysViewer files matched this tree.
Of 1,224 MolSysMT files, 1,220 matched
`c576eb9d9398c5d6848f9a6990fcce08ce36f518`. Use `imports.json` for
the generated version module, Rust extension and two local Python files
listed in `inputs.json`. This run does not qualify a clean MolSysMT revision.

All 51 runs picked A His96 (atom 701) and B Thr76 (2460) on the
first attempt. We checked every source index and position on mount, then frame zero,
model identity and the camera at each orbit step. All native 900 × 600 PNG files
matched the original bytes. The 1920 × 1080 orbit uses the unchanged
[driver](../../molsysviewer/js/tests/perf/tctim-orbit.mjs), ten warm-up
steps, 100 measured intervals, DPR 1 and native interaction rate 30.

## What the interval measures

On Ixtlilton we used Chrome 159.0.8154.58, ANGLE gl-egl and the
[second RTX 2080 Ti](water_lines_20261216.md#device-identity-and-limits)
at PCI `03:00.0`. Graphics process samples identified GPU 1.
The installed Mol* 5.13.1 animation loop asks for an animation frame,
advances animation and calls `Canvas3D.tick`. Its draw path notifies
`didDraw` after submitting rendering work. We checked the installed
modules against the control inventory and inspected the corresponding
[animation loop](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-plugin/animation-loop.ts#L31-L52)
and [draw path](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-canvas3d/canvas3d.ts#L805-L844)
at tag v5.13.1. The separate checkout did not supply the renderer.

For each launch, rank 95 of 100 intervals in ms is shown. The ordinary
series uses the unmodified test. Separate processes record the document
timeline, tick entry, the same confirmed draw and tick exit.

| Launch | Ordinary draw | Traced draw | Timeline interval | Previous draw to tick | Tick to draw | GPU elapsed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 16.8 | 16.8 | 16.7 | 15.8 | 1.2 | 5.82 |
| 2 | 16.9 | 16.8 | 16.7 | 15.7 | 1.3 | 3.14 |
| 3 | 16.8 | 16.8 | 16.8 | 15.7 | 1.3 | 1.53 |

The ordinary means were 16.664, 16.668 and 16.663 ms. The median
from tick entry to draw was 1.1 ms in each trace. The preceding
interval includes the previous tick's tail, camera work, scheduling
and animation. The two adjacent wall intervals sum to the draw
interval per sample. Their percentiles do not add. A WebGL2 elapsed
query covers GPU work across the tick and can overlap wall intervals.
We read the queries asynchronously and checked for disjoint results.
A zero-timeout check on the previous tick's fence returned
`CONDITION_SATISFIED` on all 300 measured ticks. The longest measured
GPU interval was 8.33 ms. This provides no physical presentation time.

## First pick and driver cache

A fresh, isolated browser has a read-only home. The 1.9 s first
search prompted a separate cache comparison. Each row uses three
fresh Chrome processes. For the two enabled rows we exposed a
new empty writable directory only for NVIDIA's disk cache. The
disabled control used the same writable path arrangement with
`__GL_SHADER_DISK_CACHE=0`. Times cover projection and native
identification on the first chain, in ms.

| Driver disk cache | Launch 1 | Launch 2 | Launch 3 | Final bytes |
| --- | ---: | ---: | ---: | ---: |
| Default in isolated host | 1,899.7 | 1,948.7 | 1,856.6 | Not tracked |
| Enabled, first directory | 1,958.8 | 262.8 | 80.9 | 2,590,710 |
| Disabled | 1,934.0 | 2,664.3 | 1,965.2 | 0 |
| Enabled, second directory | 2,013.2 | 86.8 | 253.3 | 2,554,463 |

Both enabled directories grew to 1,852,626 bytes on first use.
The cache affects load, picking and export. A later launch can still
be slower than its predecessor. Compare cold with cold and reused
with reused. Do not attribute this difference to a MolSysViewer
change or claim that a user's first interaction will be fast.
No driver configuration changed outside the disposable processes.

## Thirty reopens and memory

The ordinary three-launch series reached 1,461 MiB of aggregate sampled
Chrome RSS and a service peak of 913 MiB. Summing process RSS can count
shared pages more than once. The service peak uses cgroup accounting.
Samples of the graphics process reached 640 MiB after export and fell
to 211 MiB after disposal. The observer samples free device memory,
aggregate Chrome RSS and service usage every 250 ms. Per-process
framebuffer samples are at stage boundaries. These are lower bounds
on short peaks.

A separate 30-cycle test reused one page and root element. Each
cycle loaded the same scene, picked both atoms, exported, completed
the orbit and disposed the controller. The probe omitted the polling
test's document listener and subscriptions, cleared its own globals
and checked for remaining canvases after two animation frames.

* Every cycle ended with zero attached canvases. Per-cycle draw p95
  ranged from 16.8 to 16.9 ms. The series reached 1,837 MiB aggregate
  sampled Chrome RSS and 1,087 MiB service peak. Graphics process
  samples after disposal ranged from 205 to 228 MiB.
* Without forced collection, weak references still resolved for at most
  the latest two cycles for each of the controller, plugin, canvas and
  molecular structure. Counts before collection are sensitive to timing.
* In a separate six-cycle diagnostic, two explicit collections after
  disposal left none of these four references live. Chrome reported
  one document, 16 nodes and 15 listeners each time. This is evidence
  about this host and route only. Keep the [notebook investigation](../checkpoints.md#parallel-follow-up-and-qualification)
  separate.

## Reproduction

Use the [shared files](../development_data.md#december-16-tctim-cadence)
after checking all referenced manifests. The [offline tests](../../tests/test_tctim_cadence.py)
compare the two sessions, rerun the cookbook calculation and check the
[interval analysis](../../devtools/benchmarks/rendering_181l_review.py).
The optional beartype dependency was absent in the exporting environment.
The scientific checks above ran independently.

```bash
export MOLSYSVIEWER_RENDERING_DATA=/fast_data_2/MolI/molsysviewer/local_data
python -B -m pytest --receptor=llm tests/test_tctim_cadence.py
```

For fresh runs use the same current JS inputs and built harness.
Start in the repository root in `MolI_dev@3.14`. Use the
[water study setup](water_lines_20261216.md#independent-replay)
to define the environment through `old`, including a new empty
`W`. Skip its two rebuild commands. Verify GPU mappings and
headroom on the host before running the following.

```bash
export water="$q/2026-12-16-water-lines-egl"
export record="$q/2026-12-16-tctim-cadence-egl"
bash "$record/probes/repeat.sh.txt"
```

Use `--prepare-only` on an empty directory to build the probes
without launching Chrome. That check reproduced the launcher,
observer and JS files from the saved scripts. Each GPU series uses the
same [resource limits](water_lines_20261216.md#device-identity-and-limits).
Keep the first failed comparison and any divergent PNG. Delete the
temporary workspace and its driver caches once evidence has been
verified and preserved.

The [follow-up](tctim_hover_20261216.md) measured dispatch, pick and
marked draw with cold and reused driver caches. Physical presentation
remains open. Keep the original cadence target and compare against the
browser clock. Use `d0a9e2e0` to reproduce this earlier harness and
driver before the change to asynchronous reads.

## Validation

The nine TcTIM checks passed, including invalid query, fence, clock
and draw controls. The wider selection passed 716 checks covering
the scientific replays, scale, Studio, camera, structure section,
PNG routing and Movie ownership. One Windows memory check skipped
on Linux. Live Jupyter and visible Qt were deselected. Hosted CI
and installed qualification remain pending.

The restricted run had one timeout in the Movie cross-loop pause
check. Writing to the asyncio wake socket independently reproduced
`PermissionError(1)`, as in the [previous diagnosis](hp35_hover_20261216.md#reproduction-and-validation).
Outside the restriction the socket accepted the byte, the isolated
test passed and the full selection passed with the same source
and one-second timeout.
