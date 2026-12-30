# 181L cold tabs on headless Vulkan

**December 30, 2026.** The [P6 target](../pre_1_0_speed_and_maintenance_plan.md#starting-targets-and-outstanding-measurements)
remains open. Three independent series reached the verified draw
at 1.17–1.22 s at p95. The complete switch check took 1.55–1.81 s
at p95. The first switch was the slowest in each series. The
[work reducer](../../devtools/benchmarks/opening_baseline.py) now
reports the draw, the time spent in scene operations and the gaps
between them. The product runtime stayed fixed.

## Setup and checks

The [December 29 experiment](selection_section_20261229.md#the-cold-section)
used the same 181L session, MolSysMT `77bb6c10`, Recorda `90017534`,
PyUnitWizard 0.29.7 and the verified extension from `3cf36e507`.
This study used MolSysViewer `ef1380b2` with the [marking fix](../archive/first_selection_vulkan_context_loss.md).
The kernel checked all 16 module origins and hashes and the two
views reported the same runtime. Each launch produced 31 equal
topology packets with the reference digest.

Ixtlilton ran Python 3.14.10 in `MolI_dev@3.14`, Node 24.22.3 and
Chrome 159.0.8154.58. The RTX 2080 Ti at `0000:03:00.0` reported
ANGLE Vulkan 1.4.312. Each service recorded activity from its own
graphics process on that device. The monitor was disconnected.
Use the [shared evidence](../development_data.md#december-30-cold-tab-work)
for the exact inputs, timing records and replay.

Each browser opened two independent copies of the session and
clicked B then A fifteen times. The stage reducer checks the
incoming and retiring controllers and the tab target. Each switch
verified frame zero, 1,441 atoms, four site coordinates and the
camera. The diagnostic runs also checked the empty selection,
the clip in all four Whole representations, the region and focus,
two connected handles and the section disc. The 1920 × 1080
viewport used DPR 1 and a 1488 × 480 buffer.

After timing, the two final tab images matched each other and
the reference. Moving and rotating the section with real pointer
input produced the two distinct reference images. The initial
and two changed states matched the December 29 PNG digests in
each instrumented launch. Every launch released all 31 controllers.
No browser or kernel process survived. Peak staged WebGL allocation
was 603,656,490 bytes. The largest sampled browser RSS was below
the historical limit.

## Time to a usable scene

Each cell gives median and nearest-rank p95 in milliseconds for
one launch. Observation 29 of 30 is the p95. The first switch counts.
The first three columns use the page clock. The final column uses
the Playwright clock from the click request to the completed surface
check. The draw is the verified collection draw after the scene
prefix. Physical presentation requires a connected display.

| Launch | Click to draw | Click to active tab | Click to surface sample | Full check |
| --- | ---: | ---: | ---: | ---: |
| Standard observer | 974.5 / 1228.7 | 1011.3 / 1275.1 | 1192.8 / 1571.9 | 1306.8 / 1628.5 |
| Trace 1 | 997.0 / 1216.5 | 1037.1 / 1256.7 | 1192.0 / 1733.6 | 1275.3 / 1808.9 |
| Trace 2 | 965.1 / 1172.1 | 1001.9 / 1210.4 | 1145.6 / 1480.7 | 1229.3 / 1551.5 |
| Trace 3 | 992.2 / 1214.8 | 1028.8 / 1271.4 | 1175.0 / 1727.2 | 1272.0 / 1799.1 |
| Structure detail | 1006.9 / 1349.0 | 1041.6 / 1395.5 | 1177.1 / 1892.4 | 1253.6 / 1959.3 |
| Initial commit detail | 973.0 / 1244.8 | 1006.5 / 1275.8 | 1138.9 / 1763.9 | 1219.4 / 1832.9 |

In trace 1, switch 17 took 1,809 ms through verification. Its
draw finished at 1,190 ms and 428 ms passed between completion
of disposal and the surface sample. Trace 3 had a similar delay
on switch 22. Trace 2 reached its p95 on switch 2 with only 80 ms
between disposal and sampling. The full check includes browser
automation. Its tail is sensitive to that final wait.

## Where the time goes

Across the three traces the median controller creation interval
was 161–167 ms. From creation to the first payload chunk took
116–119 ms. Native loading began within 0.2 ms of the chunk at
the median and took 155–163 ms. Its p95 was 339–355 ms.

After loading, the median scene work was 474–486 ms. Gaps before,
between and after the handlers accounted for 33–38 ms. The draw
request had already arrived before the section handler finished
in every one of the 90 switches. The scene was still being applied.
After the queue reached the verified draw, that wait took 22–23 ms.

The section handler took 219–225 ms at the median. The Mol*
component manager's `setOptions` accounted for 217–221 ms
within it. Adding the pocket surface took 91–94 ms and creating
the region took 42–44 ms. After the section, the remaining prefix
took 84–85 ms. Repeated Add-ons panel refreshes consumed about
49 ms across the mount. These intervals can nest. Use the
per-switch timeline for totals.

The structure detail probe timed the synchronous part of each
call. Inside `captureCurrentStructure` the median was 95.9 ms.
The initial `frameLoadedStructure` call accounted for 91.8 ms
and updating the System hierarchy for 1.5 ms. This distinguishes
initial framing from building the group list. A first attempt
used the same directory for the driver and its output. It stopped
before launch. The corrected run used a fresh output directory.

The last probe recorded exactly one synchronous Mol*
`canvas3d.commit(true)` within that initial framing call on each
switch. It took 91.3 ms at the median and 222.8 ms at p95.
The camera reset and draw requests were below timer resolution
at the median. The [controller](../../molsysviewer/js/src/managers/viewer-controller.ts)
uses that commit to establish the camera before a representation
change or section sizing. Keep it in the current path. A candidate
must preserve the first fit, a later explicit camera, pending
Movie draws and the camera and section witnesses in this study.

The three primary traces and the two additional probes serve
different purposes. Compare any proposed change against three
matched launches per side. First investigate which objects and
programs the initial commit builds, and what the subsequent
section update rebuilds. The 38 focused reducer tests passed.
The previous Vulkan receipt reproduced its original summaries.
Hosted CI remains pending.

## Replay

Use the [device setup](vulkan_tabs_20261229.md#replay) and the
[session and environment](cold_tabs_20261229.md#repeat). Verify
the [PyUnitWizard provider](../units_and_quantities.md#checking-the-unit-provider)
in the kernel. Use a fresh scratch directory `W` with the
frozen providers and the checkout package. Run the standard
observer as follows.

```bash
export PYTHONPATH="$W/provider:$W/frozen:$PWD"
python -B tests/_jupyter_live_capture.py --profile collection-gpu-stages --output "$W/control"
python -B -m devtools.benchmarks.opening_baseline "$W/control" --gpu-work
```

For the additional measurements set `R` to the verified receipt
directory. Review the observer text files before copying them.
Use the [section driver setup](selection_section_20261229.md#repeat)
with the current package. Each launch needs its own output.

```bash
for mode in driver detail-driver commit-driver; do
    for script in _jupyter_viewer_collection.mjs _jupyter_collection_stages.mjs; do
        cp "$R/$mode-$script.txt" "$W/driver/tests/$script"
    done
    python -B "$W/driver/tests/_jupyter_live_capture.py" --profile collection-gpu-stages --output "$W/run-$mode"
    python -B -m devtools.benchmarks.opening_baseline "$W/run-$mode" --gpu-work
done
```

The standard `--gpu-stages` output remains available for the
historical receipt. The new mode validates ordered operations
and totals repeated handlers per switch. It counts an operation
absent on a switch as zero. The two timing reads for the draw
request are consecutive. Two pairs differed by one 0.1 ms tick.
The verifier checks order and the observed timer resolution.
