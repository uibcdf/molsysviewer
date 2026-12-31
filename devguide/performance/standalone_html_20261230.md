# P7 standalone HTML

**December 30, 2026.** Exporting the 181L scene took 167 ms
at the median. The standalone page reached its first verified
draw in 3.95 s offline. A click on benzene took 10.6 ms through
the draw with all six atoms selected.

## Interrupted publication

On `1023138a` a second export to the same path failed with
`EFBIG` under a Linux file size limit of 65,536 bytes. The old
8,802,615-byte page was truncated to that limit.

In `a3a6d755` the exporter writes and closes the page in a
temporary directory beside its destination before replacing the
file. The same failure left the original size and SHA-256 intact.
Only the original file remained. The next export succeeded after
restoring the limit. This check covers the standalone page.
Shared runtime and message assets have separate writes.

The regression in `tests/test_write_html.py` injects a partial
write and checks preservation and retry. All 65 focused tests
passed across HTML, scene sidecars, runtime sources, static
snapshots, message delivery and opening a page from disk.
Hosted CI remains pending.

## Offline recovery

The [session study](session_project_20261230.md) supplies
the 181L reference and the frozen providers. The exporter
checked 16 module origins and hashes before and after export.
Both revisions used the same runtime. Each of six fresh Python
processes prepared view A with the saved camera and 53 selected
lining atoms. The export clock starts after session loading.
Each standalone page moved into its own empty directory.

Each fresh headless Chrome 159.0.8154.58 process opened the local
file offline. The only page request was for the file. ANGLE
used Vulkan on the RTX 2080 Ti with device activity recorded
for each run. These are browser draw times. Physical display
presentation remains pending.

The first verified draw requires an empty commit queue, a settled
camera and the expected selection. The observer checked the full
camera, frame zero, all 1,441 coordinates in atom order as
32-bit floats in ångströms, the cut on all five targets, three
shapes and the Asp10 label. The browser resolved atom 1299 at
pixel (741, 258). A real pointer click selected atoms 1299–1304.

The light theme matched the notebook at 1488 × 480 drawing
pixels. The initial PNG and the final PNG after moving the
pointer away matched their JupyterLab references exactly.
The selection changed 3,566 pixels. Hover changed another
470 pixels relative to the final image. All three image hashes
repeated across all six runs. The preliminary dark theme changed
lighting. The first pick probe also misread a Mol* interval as
an array. Both preliminary observations are excluded.

## Timings

All values are milliseconds. Browser milestones use the page
clock from navigation. The click interval runs from trusted
pointer down to the first draw with the six selected atoms.
The extra draws for PNG capture fall outside these intervals.

| Measurement | Run 1 | Run 2 | Run 3 | Median |
| --- | ---: | ---: | ---: | ---: |
| Export | 166.7 | 147.8 | 192.7 | 166.7 |
| Build export messages | 59.6 | 50.5 | 51.4 | 51.4 |
| Assemble HTML | 97.8 | 87.8 | 132.4 | 97.8 |
| After assembly through publication | 9.0 | 9.1 | 8.5 | 9.0 |
| Navigation to controller | 1880.4 | 1847.0 | 1782.2 | 1847.0 |
| Native load duration | 683.7 | 594.5 | 635.2 | 635.2 |
| Load completion to camera command | 1252.9 | 1118.5 | 1207.4 | 1207.4 |
| Camera command to verified draw | 326.6 | 333.1 | 320.0 | 326.6 |
| Navigation to verified draw | 4152.9 | 3902.0 | 3952.3 | 3952.3 |
| Click to selected draw | 11.6 | 10.6 | 10.5 | 10.6 |

The original medians were 188.4 ms for export, 8.4 ms after
assembly, 3948.3 ms to verified draw and 7.3 ms for the click.
The largest interval precedes controller availability. Three
runs per revision establish repeatability of the scene and
provide descriptive timings.

## Replay

Check the [shared record](../development_data.md#december-30-standalone-html)
and the [reference inputs](../development_data.md#december-30-session-and-project-recovery).
Use the [GPU setup](vulkan_tabs_20261229.md#replay) and
[session environment](session_project_20261230.md#replay) with
a clean checkout of `a3a6d755`. Set `W` to fresh scratch,
`R` to the verified HTML record and `DATA` to the shared
`qualification/pre-1.0` directory. Check the browser service
against the PCI device on each run.

```bash
export W DATA PYTHONPATH="$W/provider:$W/frozen:$PWD"
export PW_CHROMIUM_BIN=/usr/bin/google-chrome MSV_THEME=light
cp "$R/offline.mjs.txt" "$W/offline.mjs"
for run in fixed1 fixed2 fixed3; do
    python -B "$R/export.py.txt" "$run"
    node "$W/offline.mjs" "$run"
done
mkdir -p "$W/html1/offline"
cp "$W/fixed1/offline/181L.html" "$W/html1/offline/"
python -B "$R/failure.py.txt" after
```

The failure driver applies the limit to its own process and
overwrites a scratch copy. For the original measurements use
`1023138a` in separate scratch with runs `html1` through
`html3` and pass `before` to the failure driver.
