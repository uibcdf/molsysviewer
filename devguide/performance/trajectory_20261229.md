# Movie and linked trajectory navigation in JupyterLab

**December 29, 2026.** P4 used six independent kernels on Ixtlilton.
The browser ran on Mesa llvmpipe with a 1440 × 1100 viewport, DPR 1,
a 1008 × 480 canvas and temporal sampling. The [study records](../development_data.md#december-29-trajectory-and-movie)
retain the clocks, coordinates and module hashes. Each series uses two
initial actions and 100 steady actions per launch. The tables report
medians and nearest-rank p95 in ms, in launch order.

## Movie on the prepared T4 lysozyme example

The [Movie story](../../tests/_movie_story.py) uses the prepared L99A
system with HED. Its three controls are the supplied pose, a synthetic
10 nm translation of HED and an unevaluated copy of the supplied pose.
The relaxed Buch cutoff of 0.40 nm produces one candidate at 0.349757 nm
in the first frame. The translated frame has zero candidates at 10.132368
nm. The third frame preserves the original distance and has no evaluated
coverage. The default cutoff produces no ligand–protein candidates.

The [browser driver](../../tests/_jupyter_movie_timing.mjs) requested
1000, 1500, 2000, 2500, 2000 and 1500 ms in that order, 17 times.
All 306 seeks reached their requested frame. The [offline check](../../devtools/benchmarks/movie_receiving.py)
checks the two atom positions, native distance, raw plot readout, link
endpoints, contact status, visibility and camera. The kernel checked the
source coordinates and scientific analyses after each operation.

| Interval | Median | p95 |
| --- | ---: | ---: |
| Dispatch to visual-state request at the widget | 1069 / 1114 / 1022 | 1614 / 1570 / 1538 |
| Request to matching draw | 781 / 848 / 777 | 1559 / 1543 / 1465 |
| Draw to outgoing reply | 0.2 / 0.2 / 0.2 | 0.5 / 0.5 / 0.5 |
| Reply to notebook completion | 177 / 176 / 176 | 193 / 191 / 186 |
| Complete seek | 1942 / 2022 / 1903 | 2877 / 2899 / 2854 |

The browser clock brackets a kernel execution. The first interval includes
transport, scene updates and the kernel call. Percentiles of separate
intervals cannot be added to obtain the full latency.

In continuous play the three runs returned after 7.18, 5.64 and 5.95 s.
The renderer clock chose the next sample after each acknowledged draw.
The recorded Movie times in ms were

- 0, 569.4, 946, 1279.7, 3000
- 0, 550, 924.4, 1261.3, 2721.8, 3000
- 0, 661.1, 1038, 3000

**All three runs skipped both intermediate states.** Each run acknowledged
only structure 0. The two other structures occupy 1500–1999 and 2000–2499
ms. A user could miss the full contact change during preview. The
[playback contract](../../molsysviewer/viewer/movie.py) permits skipping
intermediate times. Test the same story on the physical display before
deciding whether to hold scientific transitions.

The looped preview was paused after the first acknowledgement. The last
confirmed times were 699.5, 831.4 and 773.7 ms. Each kernel returned with
no outstanding request or active playback. A further second of observation
found no new capture. The draw clock measures Mol* notifications.

## Pentalanine and the first dynamic region

The [notebook](../../tests/_jupyter_trajectory_timing.py) opens ten
structures in source order 0, 8, 3, 25, 100, 500, 1000, 1500, 2500 and
3500. The split reference stays at local index 2, source 3, time 40 ps.
The plot reports the distance between atoms 0 and 5 in Å. The region
selects other atoms within 0.45 nm of atom 0 without periodic wrapping.

The original runtime failed to display this view. Frame zero arrived
before the dynamic region summaries. The controller recorded the frame
despite having no region to evaluate. When the summaries arrived it
skipped the initial query and the collection timed out after 30 s.
The [controller](../../molsysviewer/js/src/managers/viewer-controller.ts)
now records a frame only when a query can be made. The probe confirmed
the region response and draw before sending input.

The default 25 ms evaluation limit caused one pilot to switch to static.
The three measured runs used a **1000 ms test budget** to keep dynamic
membership throughout. A trusted mouse click on the plot slider selected
local indices 1, 2, 1, 9, 8, 0 in 17 cycles. The [verifier](../../devtools/benchmarks/trajectory_receiving.py)
checked the live region, its native component, the kernel selection, both
cameras, all 62 coordinates per pane and the time and distance readout.
The worst position error was 0.0000011 Å. All 306 actions passed.

| Interval | Median | p95 |
| --- | ---: | ---: |
| Input to applied frame | 58.7 / 60.0 / 59.0 | 64.2 / 79.6 / 81.7 |
| Applied frame to settled draw | 146.2 / 139.9 / 133.2 | 191.7 / 185.4 / 194.5 |
| Draw to next callback | 75.2 / 73.8 / 74.4 | 132.4 / 145.1 / 125.6 |
| Event timestamp to next callback | 255.1 / 255.8 / 255.2 | 360.0 / 368.6 / 364.0 |

A keyboard pilot had no slider change on ArrowRight. The measured series
used mouse input. Keyboard delivery in JupyterLab needs a dedicated check.
The browser peaks stayed below 2190 MiB for Movie and 1975 MiB for the
plot. All six runs closed their views and left no tracked processes.

## Dynamic cache and transport

Three fresh Python processes each loaded 612 real frames. With the
ordinary 512-entry limit and 25 ms evaluation budget, the probe filled
the cache, revisited the first 100 entries, added 100 frames, then
returned to the 100 evicted entries. The cache retained insertion order
on hits. All 2436 queries matched the independently calculated distances
and the expected cache contents. There were 166 distinct memberships.

| Whole projection call | Median in ms | p95 in ms |
| --- | ---: | ---: |
| Fill | 17.39 / 17.72 / 17.64 | 19.04 / 19.53 / 20.93 |
| Hit | 8.81 / 8.79 / 8.64 | 10.11 / 9.60 / 9.63 |
| Eviction | 17.35 / 17.55 / 17.26 | 19.24 / 18.82 / 19.99 |
| Return | 17.75 / 17.93 / 17.33 | 20.05 / 20.63 / 19.28 |

The whole call includes summary updates. The budget covers only the
scientific evaluation inside that call. All three runs kept dynamic mode.
Profile the summary update on a hit and the cold evaluation in the
notebook before changing the default budget.

The [portable JSON driver](../../devtools/benchmarks/trajectory_transport_baseline.py)
ran three fresh workers per size. The following medians cover Python
preparation of 62 atoms. The largest payload contained 18,371,269 bytes.

| Frames | Conversion in ms | Serialization in ms | JSON encoding in ms |
| --- | ---: | ---: | ---: |
| 100 | 1520 | 43 | 15 |
| 1000 | 1419 | 64 | 144 |
| 5000 | 1506 | 313 | 736 |

The [orbit verifier](../../devtools/benchmarks/trajectory_orbit.py)
reproduced the December 15 HP35 result exactly from the December 11
fixtures. Those observations belong to the earlier GPU runs.

## Replay

Use the repository root and the verified [Studio setup](studio_181l_20261229.md#repeat-the-studio-observation)
through the isolated provider and PYTHONPATH export. Check the frozen
MolSysMT 9c862563, Recorda 90017534 and PyUnitWizard 0.29.7. Use the
[software settings](cold_tabs_20261229.md#repeat) and four CPUs.
Inspect the shared scripts before execution.

```bash
set -euo pipefail
data=/fast_data_2/MolI/molsysviewer/local_data
study=qualification/pre-1.0/2026-12-29-p4-trajectory
P="$data/$study"
rg "  $study/SHA256SUMS$" devguide/development_data.sha256 | (cd "$data" && sha256sum -c -)
(cd "$P" && sha256sum --check --quiet SHA256SUMS)
for pair in movie:run:summary trajectory:plot:plot-summary; do
    IFS=: read -r kind prefix result <<< "$pair"
    python -B -m "devtools.benchmarks.${kind}_receiving" "$P/$prefix"{1,2,3} |
        python -B -c 'import json,sys; assert json.load(sys.stdin)==json.load(open(sys.argv[1]))' "$P/$result.json"
done
PYTHONPATH="$PWD" python -B "$P/challenges.py.txt" "$P" |
    python -B -c 'import json,sys; assert json.load(sys.stdin)==json.load(open(sys.argv[1]))' "$P/challenges.json"
```

For fresh Movie runs use 237d506c. The two launcher patches recover the
exact earlier files in a scratch checkout. Use b2337c7f for the plot
and cache runs. Confirm hashes against the corresponding entries in
`inputs.json`. Use a new output directory for each launch.

```bash
for i in 1 2 3; do
    python -B tests/_jupyter_live_capture.py --profile movie-timing --output "$W/run$i"
done
# Switch to the corrected runtime before the next series.
for i in 1 2 3; do
    python -B tests/_jupyter_live_capture.py --profile trajectory-timing --output "$W/plot$i"
    python -B "$P/cache_probe.py.txt" > "$W/cache$i.json"
done
for frames in 100 1000 5000; do
    for i in 1 2 3; do
        python -B -m devtools.benchmarks.trajectory_transport_baseline _worker --case "pentalanine-$frames"
    done
done
```
