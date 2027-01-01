# Cold tab recovery and WebGL process loss

**December 31, 2026.** MolSysViewer rejects a failed incoming draw
in `351ed8ff`. Keep the normal Chromium configuration. Changing the
compositor flags did not reliably prevent a GPU restart. The [shared
receipt](../development_data.md#december-31-tab-recovery) separates
the two findings and retains every launch, including failed controls.

## Rejected tabs

In a real JupyterLab kernel with Chromium and software rendering,
[Forgejo #443](../archive/collection_draw_context.md) reproduced twice
on `daef4a43`. An incoming canvas lost immediately after drawing was
accepted. When the canvas was lost during a paused draw the kernel
instead waited for the request timeout. In the fixed application,
loss before, during or just after the draw returned `renderer_refused`.
The pending request cleared and the selected output retained its
surface and Pentalanine frame 2. The next activation restored Reference
at frame 5 and camera position `[0, 0, 45]`. The notebook also checked
capture, a pinned output, a follower and a single playback clock.

The receiver tracked the rejected controllers, HTML canvases and WebGL
contexts through independent weak references. All nine cleared under
forced collection. The same observations reproduced with the package
and receiving scripts in a tree without documentation. The first export
had stopped before launching Jupyter because it tried to read the
live state example even when replacing the entire setup cell. Only
the original capture cell now loads that example.

These controls use a healthy outgoing tab. They establish a narrow
lifetime result. The [JupyterLab comm and output retention](replacement_20261231.md#p8-following-the-notebook-references)
in #396 remains open.

## Vulkan on Ixtlilton

Chrome 159.0.8154.58 used ANGLE on the RTX 2080 Ti at `0000:03:00.0`
with software fallback disabled. Both routes used WebGL2 through Vulkan.
The default test route, `compositor`, also requested
`--enable-features=Vulkan --disable-vulkan-surface`. The diagnostic
route, `angle`, removes those two flags. No connector had a display.

| Runtime | Route | Failed on first B | Completed all 30 switches |
| --- | --- | --- | --- |
| Baseline | compositor | original, probe1 | 0 |
| Baseline | angle | anglebase | 0 |
| Updated | compositor | guarded | 0 |
| Updated | angle | angle3 | fixedAngle, contrast, angle2 |

All five failures showed two controllers, loss on the active canvas,
a change of GPU process and a 35 s timeout waiting for B. Four launches
captured Chromium diagnostics. Each reported Vulkan error −2 in ANGLE
`ContextVk.cpp` at `initBufferAllocation:7318`, context loss and a GPU
process exit with code 8704. In `guarded` and `angle3` the selected
view, active view and attached controller still agreed on A. WebGL
reported that its context was lost. CDP and service graphics samples
agreed on both process IDs. Peak sampled framebuffer usage in
`anglebase`, `guarded` and `angle3` was 497, 438 and 541 MiB. Their
service PID limits recorded zero hits. The samples cannot establish
why a device allocation failed.

An independent [WebGL2 control](../../devtools/benchmarks/tab_contexts.mjs)
uses two 1488 × 480 canvases, colour readback and eight 4 MiB uploads
per canvas. In three paired trials the compositor configuration lost
the context during the first clear or readback, before the first
application buffer upload. The ANGLE-only configuration completed all
three. An 8 × 8 control also lost its context. The maintained script
reproduced the compositor failure and passed on the other route and
on Mesa llvmpipe. The small control removes MolSysViewer, Mol* and
JupyterLab from the reproduction. The failures on both routes in the
notebook rule out adopting this flag change as a correction.
Keep [#442](../pending_bugs/vulkan_collection_activation.md) open.

## Activation and input

Each completed launch verified 31 identical 181L packets, both views'
coordinates and saved cameras, 603,656,490 staged bytes, one GPU
process, zero context events and zero surviving controllers. The
kernel checked 19 module origins and file digests. Both experimental
topology flags were unset. The new observer separates GPU routes and
checks the active surface against the final draw. It rejects loss on
an attached canvas and records the failed stage before closing Chrome.

| Launch | Activation p95, ms | Through sampling p95, ms | Moves | Changed draws | Draw interval p95, ms | Last input to draw p95, ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| fixedAngle | 2241.3 | 2651.6 | 79 | 36 | 340.3 | 18.9 |
| contrast | 1103.7 | 1599.0 | 120 | 120 | 17.5 | 3.3 |
| angle2 | 1314.4 | 1819.2 | 120 | 120 | 17.3 | 3.1 |

Each drag issued 120 commands over two seconds. CPU pressure
(`some avg10`) started at 51.38%, 8.25% and 1.34% respectively.
The first drag yielded only 35 intervals. Keep it for diagnosis.
The other two yielded 119 intervals each. All 276 changed camera
poses matched the ordered inputs. The reducer rejects invalid clocks,
boolean coordinates and a changed drawing buffer. These are Mol* draw
intervals. Display presentation and dropped frames require the
connected display. The one-second cold target remains open. The
[comparison protocol](../pre_1_0_speed_and_maintenance_plan.md) still
requires three eligible independent launches per side.

## Which programs reached first use?

The [December 30 native2 probe](cold_tab_programs_20261230.md#program-work)
belongs to `633845f6` with installed Mol* 5.13.1. The replay matches
new programs to links and first use within each context. Compute
programs can link before their acquisition returns. The replay checks
that each compute key identifies a single new program.

On each of 30 switches, 65 new programs produced 23 links and 21 first
uses. Both linked programs without an observed use render cylinder
depth. The unclipped variant linked at fit. The one-clip variant was
created in the section and linked during the final draw. Median
acquisition was 2.2 ms apiece. Their individual contributions to the
[location waits](replacement_20261231.md#p6-cold-programs-and-p3-input)
remain unknown. The same switches used five mesh, two sphere and one
text depth programs each, plus both cylinder colour variants.
Keep the depth path. Any deferral experiment needs a scene that uses
cylinder depth, correct first-use rendering and picking, and a measured
gain through activation.

## Replay

1. Verify the three shared manifests and replay the summary using
   [the recorded commands](../development_data.md#december-31-tab-recovery).
   The scoped runs cover 155 distinct passing Python cases and ten
   selected JavaScript tests. The offline selection skipped the live
   work-file and Cycles cases. The dedicated notebook tab receiver
   passed separately. TypeScript and the runtime build passed.
2. With `MolI_dev@3.14`, run the following in a bounded service. The live
   control needs JupyterLab, Playwright and a WebGL2 browser.

   ```bash
   python -B -m pytest --receptor=llm tests/test_sustained_orbit.py tests/test_opening_baseline.py
   MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm tests/test_viewer_collection.py::test_collection_switch_and_redisplay_in_jupyterlab
   ```

3. Use the adapter and sampling setup from the
   [previous replay](replacement_20261231.md#replay) and the new
   `drivers/guarded.sh.txt`. Set `PW_CHROMIUM_BIN` to the checked browser.
   Run each route in a separate process with a fresh output path.

   ```bash
   node devtools/benchmarks/tab_contexts.mjs "$out.json" compositor
   ```

   Repeat separately with `angle`. Use `software` only in the software
   environment. A loss returns a nonzero exit and retains its JSON.
   For the notebook, set `MOLSYSVIEWER_TAB_VULKAN` to the selected
   hardware route. Preserve any `tab-failure.json` and the first
   Chromium error. Reduce only completed observations.

   ```bash
   export MOLSYSVIEWER_COLLECTION_VULKAN=1 MOLSYSVIEWER_BENCHMARK_ORBIT=1
   python -B tests/_jupyter_live_capture.py --profile collection-gpu-stages --output "$out"
   python -B -m devtools.benchmarks.opening_baseline "$out" --gpu-work
   ```

Use these as development controls. Human review, physical display
measurements, full CI and the installed 1.0 pair remain separate.
