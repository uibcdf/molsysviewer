# HP35 opening and cold 181L tab switches, December 26

**C1 is measured.** Use this series for the
[consolidation plan](../pre_1_0_consolidation_plan.md#c-measure-and-accelerate-large-systems).
The median draw took **15.32 s** at 104,856 atoms and
**30.19 s** at 314,568 atoms. The first successful molecular
pick took 15.49 and 30.24 s from dispatch.
The 30% opening targets for the same control are
**10.72 and 21.13 s**. Thirty cold switches met the existing
[resource and time limits](../view_and_viewer_implementation.md#collection-baseline-and-budgets)
but missed the one-second p95 goal. The baseline incorporates fixes for
both rendering defects that the measurements exposed. No performance
gain is claimed.

**Where to work next.** Session loading takes about 43% and 44%
of draw time respectively. Serialization plus the entire measured transfer
amount to about 17% and 26%, even before accounting for the
portions of both that a typed topology cannot remove. These ratios use
component medians as an estimate. In C2, measure the categorical metadata
and the existing decoder separately. The difference between the median
session load and H5MSM conversion is 4.73 and 9.82 s respectively.
Trace the rest of the load path before attributing that time to a
specific operation.
Keep the original transport and do not change scientific content or drop
the verified sections to improve a timing.

## Measurements

MolSysViewer [24522853](https://git.uibcdf.org/MolI/molsysviewer/commit/24522853806405e48ec45eb6e0fe899cdbf8c0c9),
runtime `75bfdde88529713ed9ca07969d4bd55e23714c541e931e5255011d086bcff05b`,
MolSysMT `865997f7a502a827929e5162f396be34a285c35a` with Rust bytes
from `3cf36e507`. The [shared receipt](../development_data.md#december-26-opening-baseline)
identifies all checked modules, the runtime blob, input manifests and
the launcher. Linux development sources, Python 3.14.10, JupyterLab
4.6.6, Node 24.22.3 and Chrome 159.0.8154.58. The renderer
was ANGLE OpenGL ES 3.2 on the RTX 2080 Ti at PCI 0000:03:00.0 with
NVIDIA 580.196.07. HP35 used a 1440 × 1100 CSS viewport with a
1008 × 480 drawing buffer. The tab notebook used 1920 × 1080.
The npm dependency was Mol* 5.13.1. The local Mol* checkout
(`master` at `3e4c9b42`, tag `v5.13.1` at `a4e9cc79`) served for source
inspection only.

The first six rows give all HP35 samples in seconds. Each median comes from its own column.

| Atoms | Run | Load | Serialize | Transfer | Native | Draw | First pick |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 104,856 | 1 | 6.596 | 1.742 | 0.810 | 1.191 | 15.318 | 15.493 |
| 104,856 | 2 | 6.784 | 1.803 | 0.791 | 1.183 | 15.684 | 15.867 |
| 104,856 | 3 | 6.281 | 1.759 | 0.821 | 1.194 | 15.073 | 15.150 |
| 314,568 | 1 | 14.000 | 5.152 | 2.719 | 2.671 | 31.704 | 32.052 |
| 314,568 | 2 | 13.350 | 5.075 | 2.808 | 2.331 | 29.899 | 30.037 |
| 314,568 | 3 | 13.153 | 5.250 | 2.791 | 2.588 | 30.186 | 30.238 |
| 104,856 | Median | 6.596 | 1.759 | 0.810 | 1.191 | 15.318 | 15.493 |
| 314,568 | Median | 13.350 | 5.152 | 2.791 | 2.588 | 30.186 | 30.238 |

Median phase durations in milliseconds follow. Nested rows are included in their parent.

| Interval | 104,856 | 314,568 |
| --- | ---: | ---: |
| Cell dispatch through setup, imports and fixture checks | 2837.6 | 3656.2 |
| Session loading and reconstruction | 6596.5 | 13349.8 |
| ↳ H5MSM conversion within session loading | 1870.7 | 3531.4 |
| Recipe and input checks before display | 201.3 | 533.5 |
| Display to serialization start | 1475.3 | 1490.2 |
| Projection serialization | 1758.5 | 5152.1 |
| Start of metadata send to last structure chunk received | 809.9 | 2791.1 |
| ↳ Through metadata receipt | 558.9 | 1687.1 |
| Native construction and initial fit | 1190.6 | 2588.0 |
| Native completion to verified draw | 539.7 | 809.8 |
| Verified draw to confirmed molecular hit | 175.7 | 138.3 |
| ↳ Native probe including unsuccessful pixels | 140.9 | 96.7 |

### All 30 cold switches

The median was **1.266 s**, p95 **1.870 s** and maximum **2.486 s**.
The nearest-rank p95 is the 29th sorted time. The first switch is A
to B and each subsequent switch returns to the other view. Values in
the table are milliseconds.

| Switch | ms | Switch | ms | Switch | ms |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 2485.72 | 11 | 1176.20 | 21 | 1228.83 |
| 2 | 1528.58 | 12 | 1175.22 | 22 | 1234.33 |
| 3 | 1406.51 | 13 | 1743.47 | 23 | 1268.33 |
| 4 | 1322.27 | 14 | 1304.91 | 24 | 1211.86 |
| 5 | 1135.73 | 15 | 1173.79 | 25 | 1406.33 |
| 6 | 1209.72 | 16 | 1094.04 | 26 | 1263.68 |
| 7 | 1184.15 | 17 | 1187.00 | 27 | 1309.09 |
| 8 | 1241.94 | 18 | 1212.46 | 28 | 1302.08 |
| 9 | 1383.43 | 19 | 1323.95 | 29 | 1315.74 |
| 10 | 1583.67 | 20 | 1163.96 | 30 | 1869.65 |

The three historical ceilings were 7,732.12 ms, 1,171,167,496 WebGL bytes and 2,802,560 KiB browser RSS. Both staged allocations were counted during each draw. There were 31 controllers created and zero retained after both views closed.

### Memory and native resources

All memory columns are MiB. Values are maxima over each set of launches, including the maximum post-collection JS heap.

| Case | One process | Kernel | Browser tree | Run tree | Closed JS heap | WebGL | Render objects |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 104,856 | 595.5 | 603.8 | 1652.1 | 2476.1 | 86.0 | 171.0 | 25 |
| 314,568 | 1008.7 | 1042.4 | 2079.3 | 3322.1 | 86.3 | 175.4 | 73 |
| 181L tabs | 1044.8 | 430.2 | 2344.8 | 2965.0 | 93.1 | 575.7 | two staged canvases |

## What the clocks and counters mean

Each HP35 sample uses a fresh JupyterLab process, kernel and Chrome
process. The OS page cache and the shared host were left in their usual
state. The time origin is the notebook's run-cell command. Process
startup before dispatch is excluded. The **draw** is the first Mol*
`didDraw` with the requested widget, frame 0, all atoms, selection
`[5, 15]`, the `hp35-sweep` section, the expected clip on every visible
cartoon mesh, an empty commit queue and no state update. The live
[oracle](../../molsysviewer/js/tests/perf/hp35-section-oracle.mjs)
checks native atom coordinates within 0.00002 Å. Python compares every
coordinate in all ten structures with the original float32 arrays.

**First pick** ends at the first successful `identify` and `getLoci`
for an unobscured molecular pixel on the same model. The observer
projects sample atoms on the next animation frame and tries up to 256
visible pixels. This gives an upper bound on picking readiness and includes
probe work. It does not time a user click or a Python callback. Both
timestamps precede the screenshot checks.

Each trial then waits for a stationary camera, an empty commit queue and
350 ms without another draw. It captures the initial canvas, checks
that the camera and draw number held through the capture and then
sets a diagnostic camera with the Movie baseline position, target and up
vector. It derives a common radius from the target distance and field
of view. The second draw keeps the first disc radius and is recorded
in `fixed.png`. The [reducer](../../devtools/benchmarks/opening_baseline.py)
requires identical initial camera, diagnostic camera, coordinate witnesses
and both PNG hashes across each triplet. It checks that the fit precedes
the end of native loading and creation of the section disc.

The reducer uses local
monotonic clocks within each process. Cross-process setup and transfer
use epoch milliseconds from the same machine. Transfer includes metadata
encoding, Jupyter routing and acknowledgement waits up to the last chunk.
The binary payloads are 12,583,080 and 37,748,520 bytes including boxes.
Metadata travels separately. Chunk boundaries and byte totals matched at
both ends. Small gaps before dispatching the payload and starting native
construction are outside the component timings. Do not add the nested
costs a second time.

The 181L notebook opens two independent copies with 1,441 atoms and
checks each target after a real tab click. Its clock includes Playwright
dispatch, assignment of the new active canvas, verification of the
target, frame and model and the surface read. A cold transition creates
a new controller. The benchmark checks both staging allocations and
final teardown. Controller references used for observation are weak,
including the values keyed by notebook DOM nodes.

RSS is sampled during browser work, with a 100 ms sleep between checks.
One process is the highest sampled individual RSS. The browser sum covers
descendants of the Playwright launcher and the run sum includes Jupyter
and the kernel. Shared pages may be counted multiple times and brief
peaks can fall between samples. The kernel also reports its Linux
high-water mark. The JS heap is Chrome's page heap after explicit garbage
collection. WebGL is Mol*'s resource accounting on the scene or staged
canvases. These numbers describe different allocations and must not be
summed as a physical memory requirement.

## Why the first series is separate

At `ed167256` the initial framing request could return to the caller
before Mol* consumed it. A later representation or section could change
the scene in that interval. After waiting for a stable draw, the 314,568
atom case still produced two camera radii, 174.529 and 167.965 Å. Even at
identical camera settings we found a difference of 830 pixels on the
section disc. The trace of three additional loads recorded a focus on
the preset with 288 render objects and a final scene with 73 objects.
These additional traces sampled only the first branch. The delayed
ordering is covered separately by the focused camera test.

The [controller](../../molsysviewer/js/src/managers/viewer-controller.ts)
now requests native framing and commits the initial molecular geometry
in the same turn. Its existing bounded retry still handles an empty
commit. Before the change the regression saw the origin instead of
`[109, 78, 35]`. The new timing includes that commit in native loading.
Moving work across that boundary makes direct comparisons of the native
subphase misleading.

A second difference of 484 pixels localized to the section controls
after the fit had stabilized. Mol* emits a camera change before refreshing
the projection matrix. The [section controls](../../molsysviewer/js/src/managers/handlers/scene-handlers.ts)
now follow the draw, map the lower-left buffer origin into the CSS canvas,
scale pointer movement and release their subscription when cleared.
The rotation control uses the more visible in-plane axis so a disc viewed
edge-on leaves its centre accessible. The original fractional-scale
browser probe measured 456.49 and 295.48 CSS pixels of position error.
The [scene test](../../molsysviewer/js/tests/e2e/scene-contracts.e2e.ts)
requires each error below one pixel at 125% scale with the canvas inset
72 pixels, both pointer targets reachable and a 24-pixel drag preserved.

Early measurements are diagnostics only. The first fixture path failed
a hash check before timing. A separate tab run initially reported all
31 controllers retained because the observer stored strong values in a
DOM-keyed map. The weak observer measured zero after teardown. The
[shared record](../development_data.md#december-26-opening-baseline)
preserves these failures, the earlier camera evidence and the separate
runtime identities.

## Reproduce the series

Use a clean checkout of the measured revision on Ixtlilton with the
`MolI_dev@3.14` environment active. Check the [inventory](../development_data.md#december-26-opening-baseline)
and its manifest first. Use the site's [dedicated display procedure](../development_data.md#december-21-visible-vulkan-on-ixtlilton)
for exclusive access to the RTX 2080 Ti. The monitor mode was 1920 × 1080,
HDMI-0. Run the following **inside** the admitted service, with the display
and authority supplied by the host. Use 400% CPU, 10/12 GiB memory high/max,
128 tasks and a 12-minute wall limit. Check available memory and GPU
reserve between trials and release the display on exit. Use a fresh
task directory on disk for `MSV_RUN`. Set `MSV_RUST` to the matching
native extension. The example assumes the MolSysMT repository is a sibling.

```bash
set -euo pipefail
work=${MSV_RUN:?}
data=/fast_data_2/MolI/molsysviewer/local_data/qualification/pre-1.0
mkdir "$work"/{source,config,cache,tmprun}
git -C ../molsysmt archive 865997f7a502a827929e5162f396be34a285c35a molsysmt molsysviewer_molsysmt |
    tar -x -C "$work/source"
cp "${MSV_RUST:?}" "$work/source/molsysmt/_rust.abi3.so"
echo "ccc6c90705b87ffd1a0d453fcbbbc0ad92e3221216a751e582ede35831b81fdf  $work/source/molsysmt/_rust.abi3.so" |
    sha256sum --check -
export DRI_PRIME=pci-0000_03_00_0! PW_CHROMIUM_BIN=/usr/bin/google-chrome
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 RAYON_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD:$work/source"
export XDG_CONFIG_HOME="$work/config" XDG_CACHE_HOME="$work/cache" TMPDIR="$work/tmprun"
for run in xlarge-1 large-1 large-2 xlarge-2 xlarge-3 large-3 tabs-1; do
    size=${run%%-*}
    profile=scale-baseline
    export MOLSYSVIEWER_HP35_STUDY="$data/2026-12-21-hp35-section-movie"
    if [ "$size" = xlarge ]; then
        export MOLSYSVIEWER_HP35_STUDY="$data/2026-12-22-hp35-314568-movie/author-xlarge"
    fi
    export MOLSYSVIEWER_HP35_FIXTURE="$data/2026-12-15-hp35-state-egl/polymer/fixtures/$size"
    if [ "$size" = tabs ]; then profile=collection-budget; fi
    python -B tests/_jupyter_live_capture.py --profile "$profile" --output "$work/$run"
    nvidia-smi -i 0000:03:00.0 --query-gpu=memory.free,temperature.gpu --format=csv,noheader,nounits |
        awk -F, '{ print; if ($1+0 < 7200 || $2+0 > 77) exit 1 }'
done
python -B -m devtools.benchmarks.opening_baseline "$work"
```

If the shell loop is passed to `systemd-run`, use
`--expand-environment=no` to preserve shell parameter expansion.
Compare the recorded module hashes to the intended sources and the bundle
digest to the one reported by the widget. Preserve sanitized results and
remove the browser and Jupyter scratch after validation. The installed
Movie receiver still requires its separate observer and pair receipt.
