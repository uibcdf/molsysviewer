# P7 session and project recovery

**December 30, 2026.** Saving a single 181L session took 67 ms
at the median in Python. Reopening it took 226 ms with the
providers already loaded. The five-view project took 208 ms to
save and 683 ms to reopen. The live notebook comparison used a
different project with two views. It reached a verified capture
in 2.09 s after requesting the recovery cell.

## Setup

Use the [shared record](../development_data.md#december-30-session-and-project-recovery).
MolSysViewer `276877ae` used the runtime from `ef1380b2`, MolSysMT
`77bb6c10`, Recorda `90017534`, PyUnitWizard 0.29.7 and the
verified Rust extension from `3cf36e507`. The source checkout
reported `0.26.0+363.g8407a860.dirty` through its local version
file. The Git tree and file hashes identify these runs. The
kernel checked all 16 module origins and digests before and
after recovery. Use Python 3.14.10 in `MolI_dev@3.14`.

## Python recovery

Three fresh processes per format opened the original file,
wrote a new one and reopened it twice. One round used the public
API alone. The other timed the nested operations. The second
process reversed their order. The first read includes provider
initialization after the imports. The repeats use warmed
providers. The elapsed times are in milliseconds.

| Workflow | Process 1 | Process 2 | Process 3 | Median |
| --- | ---: | ---: | ---: | ---: |
| MSV first read | 3806 | 3631 | 3983 | 3806 |
| MSV save | 68.4 | 59.2 | 67.4 | 67.4 |
| MSV reopen | 228.5 | 205.1 | 225.6 | 225.6 |
| MSVP first read | 4503 | 4110 | 4576 | 4503 |
| MSVP save | 215.3 | 202.5 | 208.3 | 208.3 |
| MSVP reopen | 703.0 | 634.4 | 682.9 | 682.9 |

The session contains 1,441 atoms, a lining region, one label,
three shapes and a section. The project contains original and
translated 181L, benzene, a three-frame peptide on frame 2 and
an empty view. The original 181L tab is active. Both rounds
checked the ordered members, fresh identities, all coordinates
in ångströms, complete exported states, selections and cameras.
The archive check verified the CRC and all project member
digests. All six processes rejected a controlled failure of
the final atomic replacement, preserved the previous bytes
and left no temporary files in the destination directory.
The peak process RSS was 390,057,984 bytes.

In the instrumented project writes, freezing five members took
4.1 ms at the median. The four molecular members took 188.6 ms
together. H5MSM writing accounted for 149.8 ms inside that work.
The four compressed sessions are stored directly in the outer
archive. The eight file writes include both levels. On reopening,
unpacking took 2.2 ms. The four session reads took 278.0 ms and
applying their scenes took 306.1 ms. The corresponding single
session intervals were 75.0 and 127.9 ms. The observed intervals
nest. Use the public API timings for the totals.

## Live capture and first interaction

Three fresh JupyterLab kernels used the RTX 2080 Ti on Ixtlilton
with headless ANGLE Vulkan, Chrome 159.0.8154.58 and Node 24.22.3.
The monitor was disconnected. The viewport was 1920 × 1080 and
the drawing buffer 1488 × 480. The GPU process was observed in
the owning service on the verified PCI device.

The first tab held the 181L session. The second held the peptide
from the mixed project. The saved project captured the active
renderer and the inactive Python scene. Each run selected the 53
lining atoms, saved the session and project, closed the original
collection and reopened each file. The first interaction after
recovery selected the six benzene atoms. Switching to the peptide
verified its camera and frame 2. Every run collected all controllers
and left zero live canvases or surviving processes.

The kernel uses its monotonic clock. The browser interval begins
before dispatching the cell and includes notebook execution,
rendering, verification and one requested draw for the PNG.
The first interaction includes the same checks. The capture wait
runs from the request send returning to reply processing starting.

| Operation in ms | Run 1 | Run 2 | Run 3 | Median |
| --- | ---: | ---: | ---: | ---: |
| Live MSV save | 168.1 | 178.7 | 182.0 | 178.7 |
| Capture wait within MSV save | 45.0 | 59.6 | 54.5 | 54.5 |
| Write within MSV save | 99.2 | 99.1 | 103.9 | 99.2 |
| Live MSVP save | 176.5 | 177.1 | 169.3 | 176.5 |
| Capture wait within MSVP save | 16.2 | 19.1 | 12.4 | 16.2 |
| Write within MSVP save | 138.8 | 138.5 | 137.9 | 138.5 |
| MSV reopen in kernel | 324.1 | 259.1 | 323.4 | 323.4 |
| MSVP reopen in kernel | 562.7 | 528.0 | 538.9 | 538.9 |
| MSV cell through capture | 1844.8 | 1752.6 | 1827.4 | 1827.4 |
| MSVP cell through capture | 2094.4 | 2178.6 | 2093.5 | 2094.4 |
| MSV first selection through capture | 310.0 | 305.3 | 379.0 | 310.0 |
| MSVP first selection through capture | 333.6 | 320.0 | 336.9 | 333.6 |

The original unmarked PNG matched the [P6 reference](cold_tab_work_20261230.md).
The selected lining changed 3,096 pixels. Its image matched the
two recovered images byte for byte. The benzene selection changed
470 pixels relative to the initial image and matched between
recoveries. All seven image hashes repeated in each launch.

The first probes exposed a synchronous initial draw notification
and a mistaken single-view selector. Reading the cell result
then exposed a camera comparison error. The initial Python state
stored three vectors. The live capture added projection and
clipping parameters. The corrected driver checks the original
vectors, the complete archived camera and all other state fields.
Two small selections changed native markers without a visible
pixel difference in this scene. The main comparison uses two
selections with distinct images. The preliminary runs are excluded.

The focused tests passed 177 cases, skipped two and deselected
six. Hosted CI remains pending. The [next P7 measurement](standalone_html_20261230.md)
covers HTML publication and an offline opening of the same scene.

## Replay

Use the [verified inputs and GPU setup](cold_tab_work_20261230.md#replay).
Set `R` to the shared receipt and `W` to a fresh scratch directory.
Use the frozen providers and `276877ae` in a clean checkout. Check
the driver and runtime hashes in `inputs.json`. The Python timing
driver injects a failure only at the destination it creates.

```bash
export W DATA PYTHONPATH="$W/provider:$W/frozen:$PWD"
for run in msv1 msvp1 msvp2 msv2 msv3 msvp3; do
    python -B "$R/offline.py.txt" "$run" "${run%?}"
done
mkdir -p "$W/driver/tests"
ln -s "$PWD/molsysviewer" "$W/driver/molsysviewer"
ln -s "$PWD/docs" "$W/driver/docs"
cp tests/_jupyter_live_capture.py tests/_jupyter_collection_stages.mjs "$W/driver/tests/"
cp "$R/live.py.txt" "$W/driver/tests/_jupyter_collection_budget.py"
cp "$R/live.mjs.txt" "$W/driver/tests/_jupyter_viewer_collection.mjs"
for run in live1 live2 live3; do
    python -B "$W/driver/tests/_jupyter_live_capture.py" --profile collection-gpu-stages --output "$W/$run"
done
```

The scratch driver uses the collection launch infrastructure with
a different notebook and browser scenario. Review the kernel and
browser records, native selection, camera and PNG hashes together.
Use a fresh output for each launch and check the GPU process
against the service and PCI device. The [offline verifier](../development_data.md#december-30-session-and-project-recovery)
checks the retained records.
