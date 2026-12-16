# The 181L publication view on December 15, 2026

**The PNG and its sibling MSV reopened independently on both rendering
paths.** The figure fits the wall and shows the requested key. Asp10 O
falls on the discarded side of the structural cut. Its red marker shows
the projected atomic position. It would be misleading to draw a surviving
oxygen there. Independent human interpretation is still open.

[Reproduction exercise](../rendering_first_task.md) ·
[Ordinary reference](rendering_181l_20261215.md) ·
[Shared files](../development_data.md#december-15-publication-view) ·
[Phase 0b](../pre_1_0_rendering_work_plan.md#remaining-0b-work)

## Read the figure

From a provisioned clone with tags, use the [setup and original checks](rendering_181l_20261215.md#verify-from-a-fresh-clone).
The figure recipe and verification are in
[0aba2098](https://git.uibcdf.org/MolI/molsysviewer/commit/0aba2098f23e93773d65c9f77093f0d382e8b7eb).
The figures were measured during development on `f33f9701`. Each set records
the actual two browser bundle hashes and the four Python fingerprints.
The developer checkout of Mol* on `master` at `3e4c9b428` was for inspection.
The bundles use the installed npm package Mol* 5.13.1, corresponding to
upstream tag `v5.13.1` at `a4e9cc794`.

```bash
set -eu
conda activate MolI_dev@3.14
python -B -m versioningit --write
checkout=$PWD
data=/fast_data_2/MolI/molsysviewer/local_data
base=$data/qualification/pre-1.0/2026-12-15-181l-publication
(cd "$data" && sha256sum --check --quiet "$checkout/devguide/development_data.sha256")
for name in ordinary-egl publication-egl ordinary-swift publication-swift ordinary2-egl publication2-egl; do
    (cd "$base/$name" && sha256sum --check --quiet SHA256SUMS)
    python -B devtools/benchmarks/rendering_181l.py verify "$base/$name" --same-inputs
done
MOLSYSVIEWER_RENDERING_DATA="$data" MOLSYSVIEWER_PUBLICATION="$base/publication-egl" \
    python -B -m pytest --receptor=llm tests/test_rendering_181l.py tests/shapes/test_pocket_sections.py
```

With another environment, first check the actual import paths and hashes.
Plain `verify` checks recovery. The extra flag also requires the four
producer fingerprints. The two original references passed plain verification
but their MolSysMT extension digest begins `0a0d24ae5f1c`. The new runs
loaded `baf0ea84c0e5`. The three other fingerprints matched. Keep those
inputs distinct. A new clean reader at `0aba2098` recovered both publication
figures with the extra flag. The two observations agreed in every scene
field. Against the original, every original scene field except the camera
and full state digest agreed.

To inspect the figure in Python from the `publication-egl` directory, use
the same filenames together.

```python
import molsysviewer as msv

record = msv.read_figure_evidence("181L-publication.png")
observation = record["observation"]
scene = observation["scene"]
with msv.load_session(record["session"]) as view:
    state = view.export_state()
    assert state["sections"] == scene["sections"]
    assert state["view"]["camera"] == scene["camera"]
    assert state["regions"][0]["atom_indices"] == scene["lining"]
    assert scene["annotation"]["indices"] == [82]
```

## What changed

The [driver](../../devtools/benchmarks/rendering_181l.py) starts from the
digest-checked, edited wall in the original SwiftShader MSV. The camera
is applied **after** recovery of `open-channel`. The onboarding exercise
reopened both the camera-only edit and the deliberately recut copy.
Only the former preserved the cut. The automatic negative cases also
reject an inverted side and a valid but swapped sibling even after the
outer checksum list has been recomputed.

| Field | Value and independent check |
| --- | --- |
| Observation | OpenCASTp Channel 1, 337.698 Å² and 550.176 Å³ as saved. No cavity calculation during replay. All 1,441 ordered atoms and coordinates at frame 0 agree. The wall retains opacity 0.72, colour #2266CC, both clips and the 0.75 Å grid. A real wall click returned exactly the 53 lining indices on each launch. |
| Structural section | Point (36.004698, 18.188906, 9.343472) Å, normal (0.263542, −0.094122, 0.960045), invert false. Check every visible structural clip uniform against the saved point in nm converted to Å and the stored normal, within 0.0001 Å and 0.00001 per component. |
| Camera | Perspective 45°, eye (32, −5, 60) Å, target (34, 12, 9) Å, up (−0.24, 1, 0). The native image camera and post-capture live pose agree. |
| Mouths | The two ordered groups keep separate clip planes. The leaders point to projected mouth centroids at (396.52, 224.51) and (506.64, 257.91) px from top left. The wall remains open at both mouths. |
| Atom | Chain A, Asp10 O, source index 82, at (43.086, 13.347, 8.392) Å. Signed distance along the stored normal is about +1.41 Å. The marker at (518.47, 316.66) px is labelled “projected”. |
| State | The original digest begins `740447eb9970` and the new digest begins `79c63c7e70c8`. Reversing only the declared presentation changes on a detached copy recovers the complete original state digest. |

The saved session keeps three editable atom-anchored annotations. The
support spheres and the single saved mouth face mesh remain available but
hidden. The [print experiment](../../molsysviewer/js/tests/perf/wall-publication.ts)
temporarily suppresses the editing disc and native callouts without hiding
the section. It checks restoration on cancellation and success. It projects
every wall vertex and verifies each native leader origin. NumPy independently
projects the ordered coordinates within one pixel. Print leaders and text
replace the native editing graphics in the PNG. Their layout and the disc
choice are in the PNG observation. Reopening the MSV gives an editable view.
Recreating the print treatment requires this benchmark.

## Visual findings at 800 × 600

In the control the wall runs off the top, the disc covers the site and
the key is missing. In both new PNGs the non-background bounds before
adding the legend are x 114–709 and y 111–576 inclusive. The key changes
only x 24–213 and y 24–74. Neither navigation controls nor handles appear.
The left leader ends on the near rim and the right marker is close to the
wall silhouette. Check whether readers can interpret the openings in depth
and distinguish the projected red dot from an oxygen sphere.

The key comes from the existing Movie overlay snapshot and compositor.
Hiding it deliberately produces a refusal. Direct SVG drawing initially
changed three pixels one row above its declared bounds. Rendering the SVG
on a separate tile confines antialiasing to that extent. The decoded test
checks the blue swatch, text, anchors, margins, a blank control area and
exact agreement outside the key. Removing the legend text or Asp10 O label
and moving an anchor fail separate guards. Across GPU and software, 4,188
of 480,000 pixels differ by more than three levels in at least one RGB
channel. Compare each renderer against its own reference.

## Reproduce the measurements

Follow the [browser setup](rendering_181l_20261215.md#reproduce-the-measurement)
and the site resource policy. Give each command a fresh destination. Use
the same system limits for both members of a pair.

```bash
driver=devtools/benchmarks/rendering_181l.py
python -B "$driver" run "$data" "$PWD/publication-egl" --gpu "GeForce RTX 2080 Ti" --publication
python -B "$driver" run "$data" "$PWD/ordinary-egl" --gpu "GeForce RTX 2080 Ti"
python -B "$driver" run "$data" "$PWD/publication-swift" --publication
python -B "$driver" run "$data" "$PWD/ordinary-swift"
```

Ixtlilton ran Python 3.14.10, Node 24.22.3 and Chrome 159.0.8154.58.
The physical renderer was ANGLE/EGL on a GeForce RTX 2080 Ti, NVIDIA
580.196.07, 250 W limit. The second device was SwiftShader. DPR was 1.
The GPU viewport was 1920 × 1080 and the software viewport 800 × 600.
All images used 800 × 600, opaque current background, SMAA, multisample
level 4 and illumination off. Power state and clocks were not locked.

The preliminary replays on `f33f9701` reproduced the two archived RGBA
digests. Their native medians were 374.3 ms on EGL and 24,186.8 ms in
software. The outer launcher ended with status 143 after successful inner
services. Chrome had opened a separate application scope. The comparison
below keeps Chromium inside each measured service by disabling its session
bus connection. Each service used CPUs 0–7 with a four-CPU quota, 10 GiB
memory high, 12 GiB maximum and a 1,800 s limit. Native library threads
were limited to one. The isolated software launcher required accessing CDP
through the page context. The preliminary direct call failed before capture.
The final launcher works for both and keeps sampling outside timed draws.

## Results

Each row has three independent launches, ten warm-up draws and 100 timed
draws per launch. Report medians for single events and nearest-rank p95
per orbit. The native time includes PNG encoding. Total excludes the extra
test-only encoding of `no-legend.png` and includes projection checks. All
times are milliseconds.

| Device and view | Mount | Native | Total | Click to event | Orbit p95 |
| --- | ---: | ---: | ---: | ---: | --- |
| EGL ordinary | 5,495.4 | 371.0 | 371.0 | 52.9 | 16.9 / 16.9 / 16.9 |
| EGL publication | 5,585.2 | 378.2 | 448.4 | 54.6 | 17.0 / 17.0 / 17.0 |
| EGL ordinary, second pair | 5,513.0 | 382.3 | 382.3 | 52.1 | 16.8 / 16.8 / 16.8 |
| EGL publication, second pair | 5,596.9 | 346.8 | 408.4 | 55.6 | 17.4 / 16.9 / 16.9 |
| SwiftShader ordinary | 8,947.4 | 48,375.0 | 48,375.0 | 64.8 | 1,757.0 / 1,707.0 / 1,756.0 |
| SwiftShader publication | 9,218.9 | 44,308.4 | 46,132.9 | 74.3 | 1,601.6 / 1,645.9 / 1,580.9 |

| Publication only | Decode | Labels | Legend | Final encode |
| --- | ---: | ---: | ---: | ---: |
| EGL | 17.2 | 4.1 | 12.5 | 26.9 |
| EGL, second pair | 16.9 | 4.0 | 12.0 | 21.4 |
| SwiftShader | 15.8 | 5.9 | 42.0 | 1,644.0 |

The first GPU total increased by 20.9% while the native pass increased by 1.9%.
That triggered another three launches per view, ordinary first this time.
Both decoded digests repeated. The total increased by 6.8% and the native
pass fell 9.3%. The second ranges overlap at 398.6–400.7 ms. The increase
above 10% did not repeat. Both pairs pay for an extra decode and encode.
Keep the original baseline and measure a single encode before adopting a
production compositor.
The software total fell 4.6%. The visible geometry and framing changed.
These are end-to-end comparisons of two recipes, so neither delta isolates
the overlay cost.
The additional decode, drawing and second encoding are specific to this
experiment. The GPU orbit missed 16.7 ms on both views. The click ends at
a matching event. Neither that interval nor a completed draw measures
physical display latency.

| MiB | Mol* before → capture → orbit | Browser idle → mount → capture → orbit → dispose |
| --- | --- | --- |
| EGL ordinary | 735.7 → 893.5 → 893.5 | 746 → 1,304 → 1,336 → 1,340 → 1,224 |
| EGL publication | 817.9 → 975.7 → 975.7 | 749 → 1,330 → 1,370 → 1,380 → 1,259 |
| EGL ordinary, second pair | 735.7 → 893.5 → 893.5 | 746 → 1,309 → 1,343 → 1,347 → 1,232 |
| EGL publication, second pair | 817.9 → 975.7 → 975.7 | 748 → 1,324 → 1,365 → 1,375 → 1,256 |
| SwiftShader ordinary | 206.6 → 364.4 → 364.4 | 785 → 1,376 → 1,453 → 1,365 → 1,100 |
| SwiftShader publication | 288.8 → 446.6 → 446.6 | 785 → 1,499 → 1,506 → 1,460 → 1,103 |

Browser figures are median snapshots of summed process RSS from this
launch. Shared pages can be counted more than once. The browser remains
open at disposal. Mol* reports logical allocated resources. Texture counts
explain almost all of the extra 82.2 MiB on EGL. See [interaction and live capture](181l_interaction_20261215.md)
for per-process GPU observations, controller disposal and request retries.

## Human receiving

**Pending, zero participants.** Prepare the
[separate stimuli and observation sheets](181l_trials_20261216.md#run-the-two-observations-separately).
Show the standalone PNG at native size
without the legend-off control, MSV, explanatory caption or cues. Record
the reader's first interpretation of each colour and leader. Ask them
to locate the channel, both openings and Asp10 O, explain the red marker
and transcribe the key. Score the first response before showing the
editable scene. In particular, record confusion between a projected
coordinate and visible geometry. Retain errors as well as correct answers.

For the [first-time Studio trial](../pre_1_0_rendering_work_plan.md#commitments-across-phases),
start five independent participants from the same original wall MSV.
Give them the goal of locating the site, identifying the oxygen, saving
a labelled figure and reopening the selection without code. Start timing
when the file is made available. Allow five minutes without coaching.
Observe focus and keyboard access, undo, cancellation and retry. Ask for
a separate preference after scoring accuracy. Record any step that requires
a benchmark-only operation as unavailable. The benchmark compositor is
not a command in Studio.

Keep one anonymous row per participant and step. Record the host, display
size, tool version, elapsed seconds, result, help requested, abandonment,
wrong atom or opening, camera or frame drift and successful recovery.
Use a fresh reader to compare the selection and camera. The proposed target
is four of five complete workflows and zero silent identity changes. Do
not publish names, notebook state, participant images or credentials.
