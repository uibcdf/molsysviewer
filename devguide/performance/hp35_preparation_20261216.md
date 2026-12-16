# HP35 first hover and WebGL recovery

**Implemented and measured on December 16, 2026.** The ordinary
MolSysViewer build at `75e92e40` prepares the shaded overlay at the
last Studio dock inset. It also releases superseded depth resources
during WebGL recovery. The [build inventory](../molstar_compatibility.md)
gives the scope and replacement criteria for each change. No default
representation, selection, Python interface or saved state changed.

## What the pointer waits for

Two fresh launches of the [shading protocol](hp35_shading_20261216.md)
reproduced all six original PNGs. They spent 76.1 ms (cartoon) and
80.2 ms (ball-and-stick) finalizing the overlay. The existing
`linkPrograms(["marking"])` handles graphics programs. The SSAO overlay
is a compute program. Mol* 5.13.1 links it on acquisition and normally
first acquires it when marking begins.

Nine paired probes ran the same instrumented code with early acquisition
off and on. In the first four pairs the additional acquisition took 0.7 ms.
The finalization interval fell from 60–79 ms to 0.1–0.2 ms. This moves
work earlier and lets the driver proceed in parallel. It costs one
program and two shaders before first hover. The temporary reference
is released immediately. Three openings and the first hover used the
same program ID. The overlay mode stayed off until a real mark.

The controller calls the adapter for an opening dock with structure
data, parallel compilation, a live context and marking enabled. The
additional request requires active occlusion and postprocessing,
colored markers with a positive highlight or selection strength, and
illumination off. It creates no selection and forces no draw.

## Product comparison

Fresh Chrome processes on Ixtlilton used ANGLE EGL, an RTX 2080 Ti,
Mol* 5.13.1, 104,856 HP35 atoms, ten coordinate planes, 110 revisits
and orbit. Medium cartoon and ball-and-stick were explicit choices
after orbit. Spacefill retained the initial style. All runs preserved
the source structure, frame 6, pose, panel geometry and 31,056 buttons.
The same two residues were exercised in each pair. Ball-and-stick
starts with Ser3 and the others start with Met1.

Each entry below gives the original `f024f96b` and integrated `75e92e40`
times in milliseconds. The pointer interval includes dispatch and
two animation callbacks. The open plus hover column adds the two
measured actions, excluding deliberate idle time. These are individual
measurements. The browser harness used the regular product builder,
with a page observer on actual program requests. The first series
overlapped other local checks on separate CPUs. Later pairs ran serially
without a concurrent test suite.

| Style and series | First visible | Open | First hover | Click | Second hover | Open plus hover |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cartoon 1 | 9619 → 10199 | 240 → 234 | 199 → 115 | 84 → 88 | 83 → 82 | 439 → 350 |
| Ball-and-stick 1 | 9626 → 10167 | 249 → 238 | 216 → 118 | 97 → 99 | 140 → 137 | 464 → 356 |
| Spacefill 1 | 9781 → 10026 | 225 → 277 | 199 → 119 | 86 → 120 | 82 → 83 | 424 → 395 |
| Cartoon 1 with restores | 9371 → 10461 | 237 → 238 | 217 → 121 | 91 → 77 | 83 → 83 | 454 → 360 |
| Spacefill 2 | 9376 → 9354 | 230 → 228 | 198 → 116 | 89 → 95 | 82 → 82 | 427 → 345 |
| Cartoon 2 | 9343 → 8886 | 263 → 241 | 199 → 116 | 91 → 82 | 100 → 82 | 462 → 357 |
| Spacefill 3 | 9188 → 9701 | 228 → 233 | 200 → 115 | 89 → 91 | 99 → 82 | 428 → 348 |

The first spacefill opening and click were slower. In the isolated
follow-ups, running the integrated build first in pair 2 and last in
pair 3, opening stayed within 5 ms of its control. The first hover
saved 81–85 ms in both orders. First visibility varied in both directions
before the dock interaction. These few trials support earlier linking
for this GPU. They establish neither a startup improvement nor a
hardware-independent latency bound. The peak summed Chrome RSS across
the product launches ranged from 2541 to 2728 MiB. The lowest sampled
free memory on device 0 was 1291 MiB.

### Scientific and visual controls

The probe maps each nonzero native marker to the original atom or both
directed bond hits. The ordinary harness recovers the matching marker
values and group indices from the actual render objects. Across seven
product pairs all 26 PNG comparisons, including the recovery sequence,
matched byte for byte. For every instrumented pair the corresponding
hover, click and cleared images also matched. Camera, active source
atom indices and marker states are checked separately. No pinned
controller, structure, model, axis or coordinate buffer survived the
disposal check.

Keep the following observations separate when interpreting images.

* Skipping ten opening callbacks in spacefill changed the first Ser3
  hover within a 25 × 28 pixel rectangle, by at most 10 channel levels.
  It happened in both probe variants. Click and clear remained identical.
* The first Met1 hover and a later one differed within 10 × 6 pixels.
  This persisted with or without context loss and with preparation off
  and on. A full converged redraw **before any click** reproduced the
  later image. All 17 source atoms still had the hover bit with no
  active selection. The small difference between the initial overlay
  and a full redraw remains a rendering observation. Comparing either
  against a different phase can produce a misleading regression.
* Three requested draws after recovery did not establish temporal
  convergence. The early captures are retained. For a stable comparison
  wait for the temporal pass to return `-2` and for marking to finish
  sampling. Each final crop matched the CRC32 of the corresponding
  WebGL readback. All converged unmarked frames matched the original
  cleared PNG. The synchronous reads are diagnostic only.

## Depth resources

Both experimental variants gained 11 textures and 11 framebuffers
per real restore. The regular original harness confirmed it. On this
1360 × 1080 viewport, the native Hi-Z hierarchy has 11 levels. The
WebGL resource manager first resets its tracked objects. The original
`HiZPass.reset` then truncates its level list before `setViewport` can
release the restored objects. The [local edit](../../molsysviewer/js/scripts/molstar/depth-levels.mjs)
uses the existing resize disposal order before truncation. It leaves
dimensions, depth calculation and allocation policy intact.

| Point in the cartoon run | Original textures / framebuffers | Integrated textures / framebuffers |
| --- | ---: | ---: |
| Before first loss | 309 / 77 | 309 / 77 |
| After first restore | 320 / 88 | 309 / 77 |
| After first use and clear | 326 / 92 | 315 / 81 |
| After second restore and reopenings | 337 / 103 | 315 / 81 |

The first mark adds six textures and four framebuffers. At
constant dimensions the second restore added 5,592,404 texture bytes
before the fix and zero afterward. This is the sum of eleven square
float levels from 1024 through 1. These counters measure registered resources.
Driver allocations can differ. The two restores bracket actual use. Each
received the lost and restored events, a fresh draw and a matching
image. The small Chromium interaction test independently exercises two
real cycles, disabled marking and disabled occlusion.

## Reproduction

Use `MolI_dev@3.14`, the [shared inventories](../development_data.md#december-16-hp35-preparation-and-recovery)
and the [same per-process limits](hp35_open_20261216.md#reproduction-and-validation).
Run the offline checks from the repository root.

```bash
export MOLSYSVIEWER_RENDERING_DATA=/fast_data_2/MolI/molsysviewer/local_data
export D="$MOLSYSVIEWER_RENDERING_DATA/qualification/pre-1.0/2026-12-16-hp35-warm-egl"
(cd "$MOLSYSVIEWER_RENDERING_DATA" && sha256sum -c --quiet "$OLDPWD/devguide/development_data.sha256")
(cd "$D" && sha256sum -c --quiet SHA256SUMS && for dir in */; do (cd "$dir" && sha256sum -c --quiet SHA256SUMS) || exit 1; done)
python -B -m pytest --receptor=llm tests/test_studio_hierarchy_evidence.py
```

For live reproduction use a new absolute scratch directory `W`.
Start with the [preceding probe inventory and build](hp35_shading_20261216.md#reproduction)
at `f024f96b` through the generation of `shade-hover.mjs`. Keep the
verified ten-plane fixture, launch limits and environment. Copy the
new `probes/*.txt` into `W` stripping only the last extension. Its
`original.sha256` identifies the previous harness and `normal.sha256`
the integrated one. Run in `molsysviewer/js`.

```bash
set -euo pipefail
sha256sum --quiet -c "$W/original.sha256" "$W/source.sha256" "$W/installed.sha256" "$W/provider.sha256" "$W/temporal.sha256"
node "$W/warm-build.mjs"
node --input-type=module < "$W/warm-native.mjs" > "$W/unused.mjs"
for mode in warm settled compare first product; do
    if [ "$mode" = settled ]; then node "$W/settle-build.mjs"
    elif [ "$mode" != warm ]; then node "$W/$mode-build.mjs"
    fi
    node --input-type=module < "$W/$mode-driver.mjs"
    (cd "$W" && cp "$mode.mjs" timeline.mjs && sha256sum --quiet -c "$mode.sha256")
    # Run the corresponding cases before replacing timeline.mjs.
done
```

For each case use its full folder name as `RESULT` and run
`python -B "$W/trace-observer.py" "$RESULT" 1 1` with `RESULT` exported.
The driver includes the Playwright installation path. Record the new
hash when paths differ. Use `warm` for the basic, quick and initial
restore probes, `settled` for `settle-`, `compare` for `repeat-` and
`intact-`, and `first` for `first-intact-`. Use `product` for `original-`
and `integrated-`. Build the integrated harness separately at `75e92e40`
and verify `normal.sha256` and `integrated.sha256` there. The two
unprefixed controls use the earlier shading driver. Read timings from
`browser.dock.rows` in each `run-1.json`. A clean scratch directory
reproduced the five driver hashes and all 20 probe and control
summaries using `warmup.py`.

The [upstream comparison](../molstar_compatibility.md#review-on-2026-12-16)
is limited to the nine files in `package-review.json`. The selected
npm version and the inspected release are distinct.

## Validation and next measurements

The runtime, harness, project types, strict interaction entry, 532 JS
units and 42 compatibility and build checks passed. Seven local browser
suites covered interaction, native picking, image export, arrays,
hierarchy, font uploads and ranges. The broader local check passed 597
tests including the 75 offline hierarchy checks, 181L, trajectory scale,
Studio PNG evidence and developer documentation. One Windows process
memory test skipped on Linux. Hosted and installed qualification remain
open. See the [resize measurements](hp35_resize_20261216.md) and
[remaining physical checks](hp35_open_20261216.md#next-measurements).
