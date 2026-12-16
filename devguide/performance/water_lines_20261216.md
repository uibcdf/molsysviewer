# Water lines on a second physical GPU

**December 16, 2026 · experiment only.** Keep the shipping writer.
Batching reduced median draw times in both orders for both systems.
The standalone check improved the median but increased tail latency
on four of six pairs. The [development version of Mol*](../molstar_compatibility.md#review-on-2026-12-16)
also uses a different layout. Preserve this as a 5.x comparison.
The [prototype](hp35_native_20261216.md#writing-water-vertices) batches
the four writes for one segment when all three chunks have room.
The control uses the installed Mol* 5.13.1 writer. Both use the same
[MolSysViewer integrations](../molstar_compatibility.md) at
`d153b9b7454b14ac50aa450d08c77e926a84be4b`. None of the experiments
changes a shipped bundle, default view, session, or Python option.

## Interpreting the measurements

Each pair uses fresh Chrome processes. The second pair runs in reverse
order. Each launch warms ten jumps and times another 100. The model for
every timed jump must be the one previously visited at that index.
There is no V8 CPU sample collection or transform tracing. The task is
the single native tree update. The confirmed draw includes that task,
command completion and a fresh `didDraw` with an empty commit queue and
three exact source coordinates. All times are ms. The first two columns
of times show medians. The last uses rank 95 of 100.

| Case | Order | Task, control → batch | Draw, control → batch | Draw p95, control → batch |
| --- | --- | ---: | ---: | ---: |
| HP35, 314,568 atoms | control first | 175.1 → 162.1 | 182.3 → 169.1 | 217.4 → 196.9 |
| HP35, 314,568 atoms | batch first | 186.7 → 161.2 | 194.0 → 168.9 | 222.4 → 197.0 |
| POPC, 78,974 atoms | control first | 124.6 → 115.6 | 127.9 → 118.6 | 158.4 → 144.1 |
| POPC, 78,974 atoms | batch first | 119.9 → 116.7 | 122.9 → 119.7 | 153.7 → 151.0 |

The POPC median fell by 7.3% and 2.6%. The second gain was smaller
than the difference between its two control launches.

The two HP35 pairs saved 7.2% and 12.9% at the median draw. Even the
faster version needs about 197 ms at p95. The plan's 100 ms target
applies to the smaller 104,856 atom fixture. Its role here is to check
the earlier pixel picks. Keep the [profiled observations](hp35_native_20261216.md#writing-water-vertices)
separate. No timing here measures physical presentation. Two pairs on
a shared host support only a comparison within these conditions.

### What POPC adds

The second fixture is a solvated membrane. Five distinct DCD planes
include internal motion. The HP35 scale controls use synthetic displacement.
All 78,974 atoms remain present, including 39,396 lipid atoms, 13,170
waters and 68 ions. We use route 4, 2, 0, 1, 4, 0, 3, 1, 2, 3 after
visiting each model. The [HP35 route](../../devtools/benchmarks/trajectory_orbit.py)
and ordinary three-launch gate remain separate.

The automatic POPC view opens with `ball-and-stick` tagged `all`.
The first inspection found spheres for the 39,510 water atoms and no
water lines. A second check failed to find an independent water tag.
The 50,000 water atom threshold in the polymer and ligand preset
does not govern this view. Exclude all four automatic timings.

For both variants we created one MolSysViewer region from exactly
the source water indices, with line bonds, element points, alpha 0.6
and `includeParent: false`. This overlays the atomic view. The
[region rules](../../molsysviewer/js/src/managers/handlers/state-handlers.ts)
retain the underlying representation for translucent regions. The dense
projection is useful for picking through overlapping geometry. It is
unsuitable for reading the membrane in isolation. Check the 52,680
directed line groups before measuring. Remove the region before the final
spacefill orbit and disposal check. The times include updating the atomic
view and the overlay. Do not infer a timing for the writer alone.

### Transfer from MolSysMT

The PSF and DCD in the MolSysMT POPC example match
`142cfa1d7dcc060a889a5507328a01aa9b4615b6`. The exporting process
recorded relative paths and SHA-256 values in `imports.json`.
Of 954 loaded MolSysMT files, 952 matched that tree. Of 538 MolSysViewer
files, 537 matched the revision above. Both generated version modules
and the local MolSysMT Rust extension are identified by bytes alone.

An independent record reader checked every atom ID, chain, residue
number, residue and atom label against the PSF. Water normalization
maps TIP3 to HOH and OH2 to O while retaining the TIP3 chain ID.
The PSF has 78,612 pairs. OpenMM's `CharmmPsfFile` excludes water H–H
pairs. The 65,442 transferred bonds differ by exactly those 13,170 pairs.
Both O–H bonds remain in every water. The five planes match all
1,184,610 DCD coordinate components exactly.

The first direct cell comparison differed in x and y on planes 1 and 4
by 0.00000762939453125 Å. The independent MDTraj read and MolSysMT
conversion locate the difference before export. MolSysMT rounds lengths
to six decimals in nm in `pbc/get_box_from_lengths_and_angles.py`.
Converting back to Å and casting to float32 reproduces all five exported
boxes exactly. All angles are 90°. No coordinate tolerance was widened.

## Geometry, colors and picking

Six additional processes inspect three frames each outside the timing
series. On every directed edge the browser compares all four copies of
the source position, float32 midpoint and group number with the original
coordinate planes and unit bond graph. Each unit must have one instance
and six indices per segment. It checks both bond directions and the
theme color on the first, middle and last groups and on distinct water
bonds picked on a 31 × 31 screen grid. The count is per draw, with
duplicates of a directed pair removed.

| Fixture | Frames | Line vertices per draw | Water hits in order |
| --- | --- | ---: | --- |
| HP35, 24 units | 6 → 9 → 6 | 481,536 | 328, 321, 328 |
| HP35, 72 units | 6 → 9 → 6 | 1,444,608 | 180, 171, 180 |
| POPC, one water unit | 3 → 4 → 3 | 210,720 | 200, 199, 200 |

For every pair the PNG bytes and inspection records agree. Moving to
another frame changes the image. Returning restores both the original
image and the picks. All 977 smaller HP35 picks also match the previous
[screen probe](hp35_native_20261216.md#pixel-picks-after-a-frame-change).
The [offline checks](../../tests/test_water_line_replay.py) read the
source planes again, verify sampled O–H identity, oxygen red and
hydrogen white, and reject stale coordinates, automatic POPC, unmatched
builds and changed picks. A separate replay of the six line buffers
matched the prior 1,120 boundary cases and 360 examples of nine styles
with 19,440 segments.

## Isolated Mol* control

A separate Node 24.22.3 process on CPU 10 calls `createLinkLines`
with the 52,680 directed POPC O–H edges in source bond order and
the five coordinate planes. The [provider builder](../../molsysviewer/js/scripts/build-molstar-probe.mjs)
selected the installed npm 5.13.1. All 241 consumed files and the
package metadata matched. After normalizing only the entry filename
comment and export variable, the stock bundle matched the original
standalone control. Neither loads MolSysViewer.

For each process warm 20 calls, then time 100 with the preceding
lines object available for reuse. Verify every segment on all five
planes in the first cycle. The digests of the six buffers in the
first and last cycles agree across all twelve processes. The repeat
rebuilt the probes from the staged inventory in an empty directory.

| Run | Order | Median ms, stock → batch | p95 ms, stock → batch |
| --- | --- | ---: | ---: |
| 1 | stock first | 6.442 → 5.203 | 7.012 → 6.770 |
| 2 | batch first | 6.524 → 5.575 | 7.179 → 6.895 |
| 3 | stock first | 6.237 → 5.488 | 6.829 → 7.547 |
| Repeat 1 | stock first | 6.778 → 6.000 | 7.253 → 7.850 |
| Repeat 2 | batch first | 6.513 → 6.011 | 7.191 → 7.744 |
| Repeat 3 | stock first | 6.470 → 5.938 | 7.168 → 7.810 |

The p95 reversal is specific to this CPU experiment. We did not
identify its cause. If revisiting a 5.x implementation, measure
allocation and runtime pauses separately and keep uninstrumented
pairs. Browser timings include more work and use a different V8
runtime. Do not add these intervals to a browser draw.

## Device identity and limits

On Ixtlilton the EGL renderer string is identical for multiple RTX
2080 Ti boards. Default EGL and the DRI_PRIME trial both selected GPU 0.
A Vulkan allocation test lost the context with WebGL error 37442.
All accepted runs use Chrome 159.0.8154.58, ANGLE gl-egl, WebGL 2,
1920 × 1080 at DPR 1, NVIDIA 580.196.07 and GPU 1 at `00000000:03:00.0`.
A restricted device namespace exposes that board and necessary shared
driver nodes to Chrome. In a separate challenge, allocating and clearing
eight 2048² RGBA8 textures increased the graphics process's framebuffer
usage from 117 to 261 MiB on GPU 0 by default and on GPU 1 in isolation.

The pilot missed Chrome's rewritten process arguments. The observer
now recognizes either spaces or NUL separators. It intersects the
service's graphics PIDs before and after each NVIDIA process sample.
Each accepted launch has a single observed graphics PID on GPU 1.
The same model on another board does not establish vendor portability.

Each service had four CPUs of quota on cores 0–7, 10 GiB high, 12 GiB
maximum, no swap, 512 tasks and 610 seconds. Require at least 1,850 MiB
free on the selected GPU at launch. The observer samples free memory
every 250 ms between process checks and stops below 750 MiB or on
sustained full memory pressure. Retain the resource checks and review
the device mappings on a new host.

## Independent replay

Use the [shared inventory](../development_data.md#december-16-water-lines)
and verify the repository manifest and nested inventories first.
The [offline test](../../tests/test_water_line_replay.py) needs only
the shared inputs. Run from the repository root in `MolI_dev@3.14`.

```bash
export MOLSYSVIEWER_RENDERING_DATA=/fast_data_2/MolI/molsysviewer/local_data
python -B -m pytest --receptor=llm tests/test_water_line_replay.py
```

For a fresh browser comparison use the same source and installed JS
inputs with the ordinary E2E harness built. The rebuild checks its digest
and each builder output. The two Node launchers embed the local Playwright
import path. Review any path difference separately. The eight browser
bundles are independent of that path. The independent PSF/DCD check
expects the verified example under the sibling MolSysMT checkout.

```bash
export ROOT="$PWD" js="$PWD/molsysviewer/js" PYTHON="$(command -v python)"
export q="$MOLSYSVIEWER_RENDERING_DATA/qualification/pre-1.0"
export pair="$q/2026-12-15-hp35-state-egl" studio="$q/2026-12-16-hp35-studio-egl"
export layout="$q/2026-12-16-hp35-layout-egl" native="$q/2026-12-16-hp35-native-egl"
export resize="$q/2026-12-16-hp35-resize-egl" record="$q/2026-12-16-water-lines-egl"
export W="$(mktemp -d "$ROOT/.water-lines-XXXXXXXX")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 GOMAXPROCS=4
export PW_CHROMIUM_BIN=/usr/bin/google-chrome
export scale="$q/2026-12-11-scale" fixtures="$q/2026-12-11-scale/fixtures"
export prior="$q/2026-12-15-revisits-egl" old="$q/2026-12-15-hp35-water-egl"
bash "$record/probes/rebuild.sh.txt"
bash "$record/probes/standalone.sh.txt"
```

On this host, check device mappings, resource availability and the
two graphics allocation challenges before scheduling the trials.
Run from the JS directory in a shell that stops on errors. Use the
same sequence as `inputs.json` and a new directory for each launch.

```bash
set -euo pipefail
cd "$js"
for bin in "$PW_CHROMIUM_BIN" "$W/only-gpu1"; do
    bash "$W/limit" /usr/bin/env PW_CHROMIUM_BIN="$bin" \
        "$CONDA_PREFIX/bin/node" --input-type=module - gl-egl < "$W/challenge.mjs"
done
python -B -c 'import json,sys
print(*json.load(open(sys.argv[1]))["accepted_order"], sep="\n")' "$record/inputs.json" > "$W/order"
while read -r name; do
    observer=observe.py
    if [[ $name == *-inspect-* ]]; then observer=observe-inspect.py; fi
    bash "$W/limit" "$PYTHON" -B "$W/$observer" "$name" > "$W/$name.log" 2>&1
done < "$W/order"
```

Pass the control and bulk JSON objects to `compare_line_writers` with
the fixture parent and case (`large`, `xlarge` or `popc`). It returns
timings only for plain pairs. Inspect PNGs and device samples separately.
Keep the verified shared data read-only and remove the disposable
working directory after review.

## Local validation

The recovered scripts reproduced all eight browser bundles and the
two Node drivers byte for byte in a fresh directory. The ten water
checks passed against shared storage. The wider source selection passed
634 checks including those ten, the HP35 and 181L controls, independent
TcTIM recovery, browser infrastructure, documentation links, architecture
status and reporting. One Windows memory test skipped on Linux. Hosted
CI, installed qualification and visible Qt are separate and pending.
