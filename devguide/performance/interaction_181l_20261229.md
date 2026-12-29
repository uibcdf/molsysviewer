# 181L input and draw timing in JupyterLab

**December 29, 2026.** [P3](../pre_1_0_speed_and_maintenance_plan.md#work-and-evidence)
starts with the default 181L notebook and Studio closed. The dedicated
display was unavailable. This measures the software renderer on
Ixtlilton. The physical GPU targets, presented frames, dropped frames
and human assessment remain open.

## From an input to a result

The [browser probe](../../tests/_jupyter_interaction.mjs) listens to
trusted input on the actual notebook canvas. Playwright sends one
gesture at a time and waits for its result. Each launch keeps the first
two actions in each series separately, then measures 100 actions.
A series lasts longer than a continuous drag because the next action
waits for the preceding one. Its rate does not measure sustained FPS.

- **Stamp** is the browser event timestamp. **Input** is the start of
  the capture listener. The interval includes delivery and scheduling
  before the interaction handler. It can include browser coalescing.
- **Picked** is the Mol* click notification after the local handler.
  **Draw** is the first subsequent Mol* draw with the requested selection
  or camera movement, the original structure and frame zero.
- **Next** is the following animation frame callback. This checkpoint
  exposes waits that the draw notification alone can miss. Neither
  callback establishes when a monitor displayed the frame.

Each row below lists one nearest-rank p95 per launch in milliseconds.
Percentiles apply to the complete interval on each event. Adding
percentiles from separate intervals would mix different events.

| Action | Stamp to input | Input to picked | Input to draw | Input to next | Stamp to next |
| --- | ---: | ---: | ---: | ---: | ---: |
| Residue | 3.2 / 2.6 / 2.5 | 3.6 / 2.9 / 3.1 | 239.4 / 251.2 / 264.1 | 583.8 / 490.7 / 513.7 | 585.2 / 492.3 / 515.8 |
| Atom | 2.6 / 2.6 / 2.4 | 3.1 / 2.4 / 2.3 | 207.4 / 168.3 / 196.3 | 391.5 / 331.2 / 464.8 | 393.9 / 333.4 / 466.8 |
| Orbit | 367.5 / 360.0 / 359.1 | – | 4.4 / 4.5 / 4.3 | 364.1 / 363.4 / 363.5 | 722.8 / 713.5 / 719.5 |
| Zoom | 1033.9 / 1065.5 / 1043.3 | – | 4.3 / 3.3 / 2.8 | 343.4 / 335.0 / 333.8 | 1354.4 / 1393.0 / 1355.9 |

The three fresh kernels completed 1,224 gestures, including the 24
introductory events. Notification of picks was fast on this scene.
Most of the interval to the next callback came later. Camera inputs
also spent time awaiting delivery, especially wheel events. Look at
browser scheduling alongside native drawing in the hardware repeat.
The timers cannot assign that wait to one component.

The browser process group reached 1,941 / 1,922 / 1,900 MiB of summed
RSS. The full trees reached 2,554 / 2,539 / 2,519 MiB. RSS sums can count
shared pages more than once. Mol* reported 8,019,192 more resource bytes
after each series of 408 gestures than before it, mostly textures.
These two samples within a live canvas cannot establish a leak or
post-close memory use.

## What kept a sample valid

The [startup check](../../devtools/benchmarks/startup_receiving.py)
compares all 1,441 source indices, names and positions, checks frame
zero and observes binary delivery. The [interaction check](../../devtools/benchmarks/interaction_receiving.py)
then requires a continuous camera history, the owning cell and controller,
an ordered clock for every event, and successful teardown.

| Operation | Input and independent check |
| --- | --- |
| Residue | Alternate source groups 154 and 12 in Cartoon. Expand each from the Python group column. Compare the active selection and the selected Mol* structure with all seven or eight atoms in order. |
| Atom | Switch with `trial.view.active_selection.set_picking_level("atom")`. Alternate atoms 1290 (chloride) and 1299 (benzene). Both must resolve to a single ball-and-stick atom in the correct group. |
| Rotation | Hold the primary button. Use the first movement to establish the trackball origin. Alternate six CSS pixels horizontally and check the expected 0.125 radian rotation around the same target. |
| Zoom | Use wheel increments of ±12. Check the full displacement towards or away from the fixed target with the default 0.86 or 1.14 distance factor. |

During both picking series the camera stays fixed. At the end of each
series the kernel independently reports the selected atoms, group and
view. Every click is checked in the browser. Per-click kernel latency,
hover geometry and highlighted pixel colours require separate work.
The [Studio study](studio_181l_20261229.md) covers the System hierarchy
and overlapping region selections with layers and comparison.

## Closing the notebook output

All three runs created a second controller in the same output after
the last timed action, during the cell that closes the view. It had a
different model and view. The observer saw disposal of both controllers
before accepting each run.

Two independent notebooks checked the reason. Closing the sole
`View` in a displayed [collection](../../molsysviewer/viewer/collection.py)
left one new empty view. Its kernel ID matched both the new controller
and the active viewport with the visible welcome card. Closing the
collection first detached the original view and left it open for its
owner to close explicitly. That route had one controller and no welcome
card. Both notebooks removed the output and released their controllers.
This explains the extra creation. Long-term retention still requires P8.

The initial drag probe waited for a rotation on the movement that sets
the origin and timed out. A later pilot completed its gestures but
removed the observation hook before the welcome view appeared. It
failed on close. Both attempts are preserved separately. Fresh launches
used a separate origin movement and observed each controller lifetime.
The ordinary startup check still passed cold and warm.

## Repeat

Use the [shared observations](../development_data.md#december-29-picking-and-camera-controls).
The verifier consumes only JSON and requires three different views.
On Ixtlilton, run the following commands from the repository root
in `MolI_dev@3.14`. The last command compares the new summary with
the retained one.

```bash
set -euo pipefail
data=/fast_data_2/MolI/molsysviewer/local_data
study=qualification/pre-1.0/2026-12-29-p3-interaction
R="$data/$study"
grep "  $study/SHA256SUMS$" devguide/development_data.sha256 | (cd "$data" && sha256sum --check -)
(cd "$R" && sha256sum --check --quiet SHA256SUMS)
python -B -m devtools.benchmarks.interaction_receiving "$R"/steady{1,2,3} |
    python -B -c 'import json,sys; assert json.load(sys.stdin)==json.load(open(sys.argv[1]))' "$R/summary.json"
```

For a fresh run use the probe in `3d51b67e` with the same MolSysViewer
package as `b03d1d48`. Use Python 3.14.10, Node 24.22.3, Chrome
159.0.8154.58 and the installed Mol* 5.13.1. The kernel checks eight
module paths and digests and the runtime digest. The frozen directory
contains MolSysMT `9c862563` and its add-on, the verified native module
and Recorda `90017534`. The [previous study](cold_tabs_20261229.md#repeat)
explains the host limits and renderer variables. Use those limits and
variables with the new frozen directory. Keep all optional
topology flags off. The viewport is 1440 × 1100 at DPR 1 with a
1008 × 480 drawing buffer. The WebGL renderer reported Mesa
llvmpipe, LLVM 22.1.2.

Review `freeze.py.txt` in the receipt before using it with the local
MolSysMT and Recorda repositories. It checks the previous manifest,
the source tree and each of the 3,447 frozen files. Set `W` to the
absolute path of a new empty scratch directory. Keep the repository
root as the working directory. The browser deadline is 600 s per launch.

```bash
test -d "$W"
test ! -e "$W/frozen"
export W DATA="$data/qualification/pre-1.0"
python -B "$R/freeze.py.txt"
export PYTHONPATH="$W/frozen:$PWD"
for run in steady1 steady2 steady3; do
    python -B tests/_jupyter_live_capture.py --profile interaction --output "$W/$run"
done
python -B -m devtools.benchmarks.interaction_receiving "$W"/steady{1,2,3}
```

The scratch code for the two closure checks is in `closeprobe.py.txt`.
Run it after freezing and use the same profile on
`"$W/member/tests/_jupyter_live_capture.py"` and
`"$W/collection/tests/_jupyter_live_capture.py"` with separate fresh
outputs. These two checks exercise closure without the timed series.
The ordinary startup profile uses `MOLSYSVIEWER_STARTUP_CASE=181l`
and checks two distinct views in a single kernel.

## Tracking the trajectory warning

The [G5 observations](../pre_1_0_consolidation_plan.md#browser-checks-across-the-corrections)
included four Mutative suggestions to use `rawReturn()`. The
[controls exercise](../../molsysviewer/js/tests/e2e/controls-visibility.e2e.ts)
reproduced all four warnings twice in its exported HTML and
popup section. This is a separate pentalanine scene with three
structures in the order 0, 8, 3. It does not use the Jupyter timings.

The popup's **Next Step** button calls
[`stepTrajectory`](../../molsysviewer/js/src/managers/handlers/trajectory-handlers.ts)
locally and sends the same command to the host. Both use the Mol*
`UpdateTrajectory` action. Its advance branch in
`mol-plugin-state/actions/structure.js` returns a fresh object
containing `modelIndex` from a callback. The state builder passes
the callback through `produce` and Mutative 1.3.0 reports a return
value with no draft. The independent absolute frame setter passes a
plain object to the builder. No warning originated there.

A first observer traced all four warnings to the
`ms-plugin.model-from-trajectory` transformer. A second observed
the original synchronous warning call inside that update and timed
the enclosing step promise. It kept the browser console listener
and every original control assertion for those two surfaces.
Indices below are local to the three displayed structures.

| Surface | Step | Indices | Warning call (ms) | Builder update (ms) | Whole step (ms) |
| --- | ---: | --- | ---: | ---: | ---: |
| Popup | 1 | 1 → 2 | 2.1 | 2.8 | 72.0 |
| Host | 1 | 1 → 2 | 6.5 | 7.3 | 33.0 |
| Popup | 2 | 2 → 1 | 0.4 | 0.7 | 19.9 |
| Host | 2 | 2 → 1 | 0.5 | 0.7 | 21.9 |

The three columns are nested. The first console calls were the most
expensive. These four samples include instrumentation and console
forwarding. They cannot predict a saving without the listener or time
to display. Keep the native action. Investigate frame stepping further
if it misses an agreed budget. Preserve cyclic advance in both directions,
per-trajectory frame counts and synchronization between windows.

The installed dependency was Mol* 5.13.1. Its upstream tag
`a4e9cc79` and the separate local `master` checkout at `3e4c9b42`
both contain this callback. The latter moves it to
`packages/plugin/core/src/state/actions/structure.ts`. Neither checkout
supplied a runtime. To repeat in the scratch environment above, copy
`hook.js.txt`, `hook3.js.txt`, `build2.mjs.txt` and `build3.mjs.txt`
from the receipt to `$W`, removing only the final `.txt`. Inspect
them first, then run the following commands. Each builds only the
test observer and checks the exporter's module files.

```bash
export PYTHON="$(command -v python)"
for probe in build2 build3; do
    node "$W/$probe.mjs"
    node "$W/warn-probe.mjs"
done
```
