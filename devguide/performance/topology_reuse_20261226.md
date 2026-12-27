# Reusing topology across tab activations, December 26

**C4 is verified. Keep reuse opt-in.** Python rebuilt the topology twice
instead of 31 times when switching between two 181L sessions. Reuse
shortened serialization. Median time from click to verified display
stayed close to 1.3 s. All four runs exceeded the one-second p95 goal.

[Implementation c93b5dfc](https://git.uibcdf.org/MolI/molsysviewer/commit/c93b5dfc3e96040c1803e037f088c2a213268560)
uses the [bounded collection cache](../data_plane_architecture.md#reuse-between-tab-activations).
The [shared receipt](../development_data.md#december-26-topology-reuse)
includes every sample, the source hashes and all four kernel and browser
observations. This is Linux development evidence on Ixtlilton, Python
3.14.10. The [C1](opening_baseline_20261226.md) MolSysMT source and Rust
extension stayed fixed. The browser used the integrated
[8e7f336a runtime](../development_data.md#december-26-bindingmt-notebook-receiving).
An exploratory run before that integration used a different runtime.
We repeated the control after integration and excluded the pilot.

## Two independent 181L sessions

Each row is a fresh JupyterLab launch in Chrome 159 with NVIDIA RTX 2080 Ti
WebGL2 and a 1920 × 1080 viewport. The real tab strip alternated B and A
30 times after A opened. The first two numbers time the serializer on
the first visit to each View. Repeat is the median for visits 3 through
31. Click times include browser work and checking the active system.
All times are milliseconds. P95 is the 29th ordered switch.

| Format | Reuse | First A / B | Repeat | Click median | Click p95 | Maximum | Retained topology bytes before close |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v1 | Off | 74.61 / 62.51 | 65.85 | 1,288.29 | 1,811.83 | 2,334.98 | 0 |
| v1 | On | 80.31 / 76.95 | 6.47 | 1,297.13 | 1,550.27 | 2,256.16 | 292,688 |
| v2 | Off | 38.50 / 16.93 | 28.78 | 1,300.76 | 1,711.68 | 2,111.83 | 0 |
| v2 | On | 33.58 / 24.62 | 1.34 | 1,288.51 | 1,731.61 | 2,188.10 | 49,658 |

| Format | Reuse | Peak kernel KiB | Peak browser KiB | Peak process tree KiB | Browser heap bytes after GC |
| --- | --- | ---: | ---: | ---: | ---: |
| v1 | Off | 441,164 | 2,293,696 | 2,929,096 | 97,974,488 |
| v1 | On | 440,056 | 2,187,212 | 2,822,884 | 97,936,592 |
| v2 | Off | 440,384 | 2,173,724 | 2,809,820 | 98,105,468 |
| v2 | On | 441,540 | 2,194,184 | 2,827,268 | 98,004,176 |

The observer timed the original serializer and counted actual projection
and encoding calls. It hashed the complete metadata, topology buffers
and structural arrays after timing. Hashing still contributes to the
wall clock. Each enabled run had two misses and 29 hits. Within each
protocol all 62 packets matched. The live controller reported the
intended View ID, frame 0, 1,441 atoms, matching coordinates for atoms
0, 5, 15 and 1,440 and the per-View camera. All four runs matched on
these witnesses. C4 did not measure image or pick equivalence for cache
hits. The [C2 comparison](typed_topology_20261226.md) covers those
separately for decoder changes.

The browser kept one committed canvas and a provisional replacement
during each switch. The two allocations totalled 603,656,490 WebGL bytes.
Each launch created 31 controllers, retained zero after collection,
closed with zero cached bytes and left no tracked process. The
[resource limits](../view_and_viewer_implementation.md#collection-baseline-and-budgets)
held. In one series per variant the p95 moved in opposite directions
for v1 and v2. This is insufficient evidence for a change of default.

## Ten-structure HP35 sessions

Each size ran in three fresh processes. A process loaded one checked MSV,
measured both formats, and verified the complete serialized packet
within each format. In the second process for each size v2 ran first.
The steps were an ordinary preparation without reuse, the first
preparation with reuse and a second visit after activating another tab.
Timings exclude loading, hashing, transport and the browser. The same
session and step order within each process limit interpretation to that
part of the cost. Each cell gives all three values in milliseconds,
followed by the median in bold.

| Atoms | Format | Without reuse | First with reuse | Return | Retained bytes |
| ---: | --- | --- | --- | --- | ---: |
| 104,856 | v1 | 1,576.53 / 1,430.14 / 1,494.19 **1,494.19** | 1,783.49 / 1,554.55 / 1,767.96 **1,767.96** | 202.53 / 174.14 / 198.01 **198.01** | 9,907,439 |
| 104,856 | v2 | 439.60 / 442.59 / 428.50 **439.60** | 464.05 / 468.04 / 422.42 **464.05** | 33.32 / 46.84 / 33.71 **33.71** | 2,179,781 |
| 314,568 | v1 | 4,617.75 / 4,488.50 / 4,894.30 **4,617.75** | 5,025.01 / 4,786.15 / 5,217.60 **5,025.01** | 559.52 / 569.02 / 585.24 **569.02** | 31,223,369 |
| 314,568 | v2 | 1,288.02 / 1,245.43 / 1,259.91 **1,259.91** | 1,310.60 / 1,264.11 / 1,233.39 **1,264.11** | 113.96 / 119.13 / 112.35 **113.96** | 8,608,876 |

Peak RSS per process in KiB was 570,848 / 570,876 / 570,516 for
104,856 atoms and 990,368 / 991,768 / 990,524 for 314,568 atoms.
The byte cap fits two of the largest v1 inventories. Their first
preparation costs about 407 ms extra at the median. The next visit
saves about four seconds of serialization compared to ordinary v1.
A user opening each tab once would only pay the added cost.

## Reproduce

First verify the [shared data and sources](../development_data.md#december-26-topology-reuse).
Use the [C1 setup](opening_baseline_20261226.md#reproduce-the-series)
through the environment exports. Keep the four-CPU service and exclusive
display for the browser. Run each profile separately with the same
resource and display checks, retiring the session on exit. Set `run`
in turn to `v1`, `v1-cache`, `v2` and `v2-cache` in a new task directory.

```bash
export MOLSYSVIEWER_EXPERIMENTAL_TYPED_TOPOLOGY=0
export MOLSYSVIEWER_EXPERIMENTAL_TOPOLOGY_CACHE=0
case "$run" in v2*) export MOLSYSVIEWER_EXPERIMENTAL_TYPED_TOPOLOGY=1 ;; esac
case "$run" in *-cache) export MOLSYSVIEWER_EXPERIMENTAL_TOPOLOGY_CACHE=1 ;; esac
python -B tests/_jupyter_live_capture.py --profile collection-budget --output "$work/$run"
```

After all four launches, run
`python -B -m devtools.benchmarks.opening_baseline --reuse "$work"`.
The reducer checks the browser, source hashes, packets, controller
retirement, native camera and coordinate witnesses, reuse counts and
cache release. Check `within_budget` and `target_met` separately.

For HP35 keep the same Python inputs in a two-CPU service without a
display. The [session table](../../tests/_jupyter_async_opening.py)
pins the relative files and their SHA-256 digests. The following runs
one fresh Python interpreter per trial.

```bash
set -euo pipefail
export MOLSYSVIEWER_EXPERIMENTAL_TOPOLOGY_CACHE=1
for i in 1 2 3; do
    order=()
    if [ "$i" = 2 ]; then order=(--typed-first); fi
    while read -r size path digest; do
        python -B -m devtools.benchmarks.topology_transfer "$data/$path" "$digest" \
            --reuse "${order[@]}" > "$work/$size-$i.json"
    done < <(python -B - <<'PY'
from tests._jupyter_async_opening import SESSIONS
for name, (path, (_, digest)) in zip(("large", "xlarge"), SESSIONS.items(), strict=True):
    print(name, path, digest)
PY
    )
done
```

Check the six distinct process IDs, source and session hashes, atom
and structure counts, and the same bytes and SHA-256 across all three
trials per size and format. Keep draw decisions tied to end-to-end
controls.
