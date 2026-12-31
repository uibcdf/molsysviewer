# P7 marked PNG capture

**December 30, 2026.** Three fresh JupyterLab sessions on
`4174c981` produced the same first 181L PNG as the repeated
captures. The median was 466 ms for the first 1488 × 480 export,
335 ms for the next and 760 ms at 2976 × 960.

## First capture

The [previous session study](session_project_20261230.md) supplies
the saved 181L view, 53 lining atoms and camera reference. On
`03e5d303` the first and second exports differed at 3,820 pixels
in two fresh browsers. The largest channel difference was 40.
At 1,209 pixels it exceeded 12. Both browsers produced the same
pair of images. The initial probe stopped at the equality check.
The next run also repeated both sizes and verified cancellation.

The browser observer checked all 16 samples of the native marking
pass. The first export used two 1 × 1 textures throughout. Subsequent
exports used 160 × 560 and 66 × 33. A separate diagnostic read
the base, depth, raw mask and edge targets before compositing.
The first three checksums matched across captures. The edges
differed. These diagnostic reads fall outside the timing series.

The [fix for #434](../archive/first_marked_png.md) waits for the
second set of SMAA uploads. On the corrected runs every sample had
both textures. Each first export matched the previous repeat byte
for byte. All 15 successful 1488 × 480 exports had the same
175,556-byte PNG. All six 2976 × 960 exports shared one
518,782-byte PNG. The decoded RGBA hashes also matched.

Each browser verified the camera, frame zero, 1,441 atoms and
the 53 selected atoms. The four position witnesses and the kernel
coordinate digest matched the reference. The live canvas images
before export, after the write failure and after retry matched
the selected notebook reference. The export uses a separate
multisampled image pass.

## Failure and retry

A 65,536-byte Linux file limit interrupted the larger export
over an existing PNG. The previous hash survived and the temporary
directory disappeared. A second attempt paused after pixel readback.
Cancelling the Python task aborted the browser request before
encoding and retired the pending request. The hash survived again.
A normal retry succeeded. Each session closed with zero retained
controllers after collection and no surviving child processes.

## Timing

The Python clock covers `await view.export.image_async(...)`
through publication. Browser time runs from `getImageDataUri`
entry through return. Rendering includes native readback.
Encoding measures `toDataURL`. Validation and disk measure
the PNG checks and staged write. The component intervals are
nested within the total. Values are milliseconds.

| Capture | Run 1 | Run 2 | Run 3 | Median |
| --- | ---: | ---: | ---: | ---: |
| First | 500.1 | 465.6 | 466.0 | 466.0 |
| Repeat | 312.9 | 335.2 | 350.6 | 335.2 |
| Double width and height | 742.8 | 760.2 | 761.7 | 760.2 |

| Median by operation | First | Repeat | Double width and height |
| --- | ---: | ---: | ---: |
| Browser | 395.0 | 295.2 | 667.3 |
| Render and readback | 343.6 | 270.5 | 596.5 |
| Encode | 15.1 | 15.7 | 50.5 |
| Validate | 12.4 | 11.8 | 25.6 |
| Staged write | 0.29 | 0.34 | 0.47 |

Rendering accounted for most of the elapsed time. These are
three observations per size on a headless RTX 2080 Ti with
Vulkan and Chrome 159.0.8154.58. The two later launches
overlapped local CPU checks. Physical presentation remains pending.

TypeScript passed. Five JavaScript tests passed. The Studio PNG
browser guard passed with SwiftShader, including the first marked
image, a cancelled reply and the retry. The Python image, camera,
native compatibility and Movie ownership checks passed 159 cases
with three dedicated receiving cases deselected. Hosted CI remains
pending.

## Replay

Use the [shared record](../development_data.md#december-30-marked-png)
and the [previous session environment](session_project_20261230.md#replay).
Check all 16 module origins and hashes against `inputs.json`.
The runtime SHA-256 is `c9ab2517170c81aa652c9cbbc691c304f2972e46a9dbcfeb5cdeb42bc25e5835`.
The installed Mol* package is 5.13.1. Its source tag resolves to
`a4e9cc79415213263090ee47bf380d2a33e0118e`. The reference
checkout on `master` was `3e4c9b428bbad63f6719e007d5468bd69260eebf`.

Use a clean checkout of `4174c981` with the recorded runtime,
the frozen providers and the [GPU setup](vulkan_tabs_20261229.md#replay).
Set `W` to fresh scratch, `DATA` to the shared qualification
directory for pre-1.0 and `R` to the verified PNG record.
Review the observers and verify the device and browser process
on each launch.

```bash
export W DATA PYTHONPATH="$W/provider:$W/frozen:$PWD"
mkdir -p "$W/driver/tests"
ln -s "$PWD/molsysviewer" "$W/driver/molsysviewer"
ln -s "$PWD/docs" "$W/driver/docs"
cp tests/_jupyter_live_capture.py tests/_jupyter_collection_stages.mjs "$W/driver/tests/"
cp "$R/_jupyter_collection_budget.py.txt" "$W/driver/tests/_jupyter_collection_budget.py"
cp "$R/_jupyter_viewer_collection.mjs.txt" "$W/driver/tests/_jupyter_viewer_collection.mjs"
for run in fix1 fix2 fix3; do
    python -B "$W/driver/tests/_jupyter_live_capture.py" --profile collection-gpu-stages --output "$W/$run"
done
```

For the original diagnostics use `03e5d303` in separate scratch.
Replace the browser observer with `texture.mjs.txt` for the
texture trace or `marktrace.mjs.txt` for the target checksums.
Remove the two equality assertions comparing the first file
with the repeat and the protected file with the original after
successful retry. Keep the interrupted-write and cancellation
checks. The [offline verifier](../development_data.md#december-30-marked-png)
recomputes the reported timing series from the retained records.
