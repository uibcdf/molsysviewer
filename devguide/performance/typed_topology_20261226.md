# Typed topology and HP35 session recovery, December 26

**Keep topology v2 experimental.** [C2](../pre_1_0_consolidation_plan.md#c-measure-and-accelerate-large-systems)
delivers a negotiated prototype and a tested fallback.
[C1](opening_baseline_20261226.md) remains the reference.
With the prototype enabled, the median first verified draw improved
by **8.86%** at 104,856 atoms and **21.12%** at 314,568 atoms.
Both sizes missed the 30% target. The smaller packet reduced Python
and transfer time. Browser reconstruction and the peak RSS of the
process tree increased. Leave the [new protocol](../data_plane_architecture.md#experimental-topology-v2-on-a-v1-stream)
off by default pending C5.

The [measured revision](https://git.uibcdf.org/MolI/molsysviewer/commit/b7ba1ffd3d0881afe3763ffeda79bc8f2460ae32)
also fixes the source map of unsorted native atom selections and reuses
a validated fingerprint on load. Both changes apply to ordinary sessions.
The comparison with C1 includes all three changes. Only the isolated
comparison below measures the topology formats on the same code.

## Independent JupyterLab launches

Same HP35 sessions, ten structures each, camera, section controls,
renderer and trial order as [C1](opening_baseline_20261226.md#measurements).
The 1440 × 1100 viewport produced a 1008 × 480 molecular canvas.
Every trial matched the corresponding C1 camera, both PNG digests,
four sampled coordinates, atom count, frame zero, selection `[5, 15]`
and section planes. A native molecular hit followed each draw.
No tracked process survived. [Raw events and replay](../development_data.md#december-26-typed-topology)
include every observation. All times below are milliseconds.

| Atoms | Trial | Session | Identities | Project | Encode | Serialize | Transfer | Native | Draw | Pick |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 104,856 | 1 | 6220.2 | 1316.3 | 339.7 | 151.4 | 548.0 | 589.6 | 1184.6 | 13959.7 | 14315.6 |
| 104,856 | 2 | 6401.6 | 1388.9 | 344.5 | 129.1 | 528.2 | 668.8 | 1170.9 | 14068.9 | 14161.4 |
| 104,856 | 3 | 6025.9 | 1342.8 | 340.5 | 153.0 | 550.7 | 643.2 | 1279.2 | 13751.5 | 13831.2 |
| 104,856 | Median | 6220.2 | 1342.8 | 340.5 | 151.4 | 548.0 | 643.2 | 1184.6 | 13959.7 | 14161.4 |
| 314,568 | 1 | 12067.1 | 4029.8 | 917.1 | 419.9 | 1477.1 | 1241.9 | 2606.7 | 24500.0 | 24836.6 |
| 314,568 | 2 | 11418.0 | 3841.4 | 969.3 | 405.6 | 1528.5 | 1271.1 | 2646.8 | 23811.6 | 23985.3 |
| 314,568 | 3 | 11512.6 | 3891.9 | 921.7 | 423.8 | 1498.0 | 1176.2 | 2743.2 | 23529.4 | 23639.8 |
| 314,568 | Median | 11512.6 | 3891.9 | 921.7 | 419.9 | 1498.0 | 1241.9 | 2646.8 | 23811.6 | 23985.3 |

Draw and pick start at cell dispatch. Other columns measure individual
spans. Identities are part of session load. Project and encode are
included in serialization, which also covers structure preparation.
Transfer starts at the begin packet and ends at the last chunk received.
Median begin receipt to acknowledgement was 93.1 and 202.7 ms, including
validation, expansion and structural buffer allocation. C1 measured
15,317.6 and 30,185.5 ms to draw, with 1,758.5 and 5,152.1 ms in
serialization. Keep the original 10.72 and 21.13 s targets.

### Where session time goes

Profiling the 104,856-atom session first revealed three full ordered
identity reads. Movie checks the system extracted from H5MSM.
Source composition checks a detached candidate before touching the scene.
A subsequent state operation repeated that second calculation on the
same object. The commit now seeds the existing per-view memo with the
live candidate's preflight result. Never use an identity supplied by a
file as the computed fingerprint. The [load regression](../../tests/test_loading_identity_prevalidation.py)
checks fresh and same-size replacement, detached state and invalidation.

The two remaining reads took 1.34 and 3.89 s in total at the respective
sizes. H5MSM conversion took 1.99 and 3.57 s. Together they account for
about 54% and 65% of session time using component medians. Other work
includes imports, add-on discovery, source binding, conversion of the
detached candidate and state replay. The measurements do not assign
the remainder to one cause. Keep the two distinct validation boundaries
when making opening cancellable.

## Isolated topology comparison

The [Python probe](../../devtools/benchmarks/topology_transfer.py)
reads the same session once per size. Three paired trials alternate
v1 first, v2 first, v1 first. Each version produced a stable SHA-256.
Bytes include compact UTF-8 JSON plus binary topology buffers.
Coordinates, box, time, Jupyter framing and temporary file I/O are
outside this comparison. The [Chrome probe](../../molsysviewer/js/tests/perf/topology-transfer.mjs)
starts after receipt, with strings and DataViews already available.
It times JSON parsing and, for v2, validation and expansion on the
browser main thread. It compares every decoded column and edge
after each trial. These three samples share a browser process.

| Atoms | Format | JSON bytes | Binary bytes | Median Python preparation, ms | Median JSON encoding, ms | Chrome decode samples, ms |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 104,856 | v1 | 9,907,439 | 0 | 1676.4 | 162.55 | 87.1, 68.5, 70.5 |
| 104,856 | v2 | 1,311 | 2,178,470 | 429.1 | 0.07 | 95.3, 104.3, 78.9 |
| 314,568 | v1 | 31,223,369 | 0 | 5185.4 | 530.77 | 321.5, 297.7, 234.7 |
| 314,568 | v2 | 1,314 | 8,607,562 | 1300.3 | 0.09 | 208.6, 323.3, 313.1 |

Python preparation includes dictionary and buffer creation before JSON
encoding. V1 took 3.91 and 3.99 times as long as v2. The byte ratios
were 4.55 and 3.63. The larger case missed the
[4× hypothesis](../pending_proposals/post_1.0/representative_scale_followups.md#a1-array-native-topology-protocol-v2).
The comparison uses the current v1 projection, which includes more
identity data than the historical projection. The larger inventory
also pushes group, molecule and component positions beyond 16 bits.
The median Chrome decode increased from 70.5 to 95.3 ms and from
297.7 to 313.1 ms. Check whether the adapter can consume columns
directly before adding more compression.

## Memory and cold switches

Maxima in MiB, using the [C1 sampling rules](opening_baseline_20261226.md#what-the-clocks-and-counters-mean).

| Case | Process | Kernel | Browser tree | Run tree | Closed JS heap | WebGL | Render objects |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 104,856 | 577.0 | 601.1 | 1652.5 | 2518.6 | 86.0 | 171.0 | 25 |
| 314,568 | 1000.6 | 1061.9 | 2025.1 | 3422.2 | 86.3 | 175.4 | 73 |
| 181L tabs | 962.8 | 429.6 | 2257.0 | 2875.1 | 93.3 | 575.7 | two staged canvases |

The HP35 process trees peaked at 2476.1 and 3322.1 MiB in C1.
The increase here warrants monitoring. The closing heap and native
object counts were stable at the reported precision. The 30 cold
switches on 181L had a 1202.4 ms median, 1582.0 ms nearest-rank p95
and 2388.9 ms maximum. All controllers were released. Existing budgets
held, with the one-second p95 target still open for C4. Each switch
is recorded in `summary.json`.

## Reproduce

Use [the C1 recipe](opening_baseline_20261226.md#reproduce-the-series) with the
C2 revision, the same MolSysMT archive `865997f7a502a827929e5162f396be34a285c35a`
and Rust extension, a fresh working directory and the same dedicated
display. Set `MOLSYSVIEWER_EXPERIMENTAL_TYPED_TOPOLOGY=1` inside the
bounded service before launching the seven trials. This makes the HP35
receiver require v2 and matching packet byte counts. The runtime digest
is `53cb4235e49fa5d5dcc1e1c6b8d24f137dba81babed0ccf443cf761bdb28b71b`.

Use the reducer and isolated probes from the revision containing this
report. Their hashes are in `sources.sha256`. Run the probes separately
from the live trials, with the same Python path, thread limits and
Chrome binary. They need no display.

```bash
python -B -m devtools.benchmarks.topology_transfer \
    "$data/2026-12-21-hp35-section-movie/hp35-section.msv" \
    be1f45cd82f8a90fac786bc6c4b87b873d5ae44f396f340edf504005d5dcb167 > "$work/large-codec.json"
python -B -m devtools.benchmarks.topology_transfer \
    "$data/2026-12-22-hp35-314568-movie/author-xlarge/hp35-section.msv" \
    590f9974e0817e2e6ee1d03df9a6593b24060df7c4a2e706b32af8d7117d5067 > "$work/xlarge-codec.json"
```

The [shared receipt](../development_data.md#december-26-typed-topology)
contains the normalized module origins, raw timings, input checksums
and images. This is Linux development evidence. Hosted CI, human
acceptance and the installed 1.0 producer pair remain separate.
