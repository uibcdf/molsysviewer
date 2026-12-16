# First rendering task · a publication view of 181L

**Implemented and independently reopened in phase 0b. Human review remains open.**
Start with the [current checkpoint](checkpoints.md#resume-in-one-page).
Repeat the [publication comparison](performance/181l_publication_20261215.md)
on the same channel. The ordinary capture cuts off part of the wall, the Asp10 O
label is small, and the saved legend is missing from the PNG.
[Review the two images at their native size](performance/rendering_181l_20261215.md#first-visual-review).

## First day

1. From the root of a fresh Forgejo clone, follow
   [developer setup](../docs/content/developer/dev_setup.md) and
   [verify both references](performance/rendering_181l_20261215.md#verify-from-a-fresh-clone).
   Expect one summary per renderer with three orbits each. This reads
   saved results. Python 3.14 and access to the
   [shared inputs](development_data.md#verify-inputs-from-a-clone) suffice
   in the provisioned environment. No browser, GPU or Blender is needed.
2. Read how [sections persist](scene_contracts.md#011-sections-serialise-as-live-scene-objects),
   what [a session contains](session_reproducibility.md#the-session-file)
   and who owns [figure observations](figure_observation_contract.md).
   Trace one saved figure through the exercise below. The PNG carries
   the observation and identifies the adjacent MSV containing the scene.
3. Run the focused checks and the camera exercise. Then replay the
   [implementation steps](#implementation-steps) and check the new results. Use the
   [phase table](pre_1_0_rendering_work_plan.md#delivery-order) to find
   the work that can proceed independently.

If a manifest fails, check the checkout revision and shared path before
reading a scene. If only `--same-inputs` fails, compare the four recorded
module hashes with the files imported by the active Python. Preserve the
original measurements. Without access to the data, the tests below still
exercise the timing and section logic. Mark replay as unavailable.

```bash
python -B -m pytest --receptor=llm tests/test_rendering_181l.py tests/shapes/test_pocket_sections.py
```

## Exercise the camera without drawing

After verification, run this from the checkout root in the same environment.
The first copy changes only the camera. A second copy deliberately changes
the cut too. Both sessions should reopen successfully, but only the first
should match the reference cut. The temporary files are discarded on exit.

```bash
python -B - <<'PY'
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import molsysviewer as msv

assert __debug__
data = Path("/fast_data_2/MolI/molsysviewer/local_data")
reference = data / "qualification/pre-1.0/2026-12-15-rendering-181l"
scene = msv.read_figure_evidence(reference / "181L.png")["observation"]["scene"]
with TemporaryDirectory() as work:
    path = Path(work) / "camera-check.msv"
    with msv.load_session(reference / "181L.msv") as view:
        expected = deepcopy(view.export_state())
        assert expected["sections"] == scene["sections"]
        assert expected["view"]["camera"] == scene["camera"]
        moved = expected["view"]["camera"]
        moved["position"][0] += 3.0
        view.camera.set_snapshot(deepcopy(moved))
        assert view.export_state() == expected
        view.save_session(path)
    with msv.load_session(path) as restored:
        assert restored.export_state() == expected
        assert restored.export_state()["view"]["camera"] != scene["camera"]
        (section,) = restored.scene.sections()
        direction = [p - t for p, t in zip(moved["position"], moved["target"], strict=True)]
        section.set_normal(direction)
        changed = deepcopy(restored.export_state())
        wrong = Path(work) / "changed-cut.msv"
        restored.save_session(wrong)
    with msv.load_session(wrong) as altered:
        assert altered.export_state() == changed
        assert changed["view"]["camera"] == moved
        assert changed["sections"] != scene["sections"]
print("Both copies reopened. Only the first preserved the reference cut.")
PY
```

The displacement is a diagnostic. Choose the final framing by inspecting
the image. The browser checks below must still show that Mol* drew that
camera and retained the intended side.

## Implementation steps

The [driver](../devtools/benchmarks/rendering_181l.py) now accepts
`run ... --publication` and detects the variant on verification.
[Run commands and outcomes](performance/181l_publication_20261215.md#reproduce-the-measurements)
use independent directories at 800 × 600. Both archived references remain
readable. The checks below explain the implementation and how to review it.
Reusable style controls belong to [phase 2](pre_1_0_rendering_work_plan.md#2-reusable-publication-and-illustration-styles).

### 1. Separate framing from the structural cut

Start a test with the verified, edited `181L.msv` above. The original
[fixture](../molsysviewer/js/tests/e2e/surface-replay-fixture.py) constructs
`open-channel` once from the lining centroid and the original camera's
`position - target`. Apply the new camera **after** recovering that cut.
The [browser check](../molsysviewer/js/tests/e2e/surface-replay.probe.ts)
derives its expected normal from the camera only for the original control.
The publication case uses the frozen section as its independent expectation.

* Compare the section tag, point, normal and `invert` with the reference.
  [Scene handling](../molsysviewer/js/src/managers/handlers/scene-handlers.ts)
  converts the stored point from nm to Å for Mol*. Decode the actual clip
  uniforms as in `checkStructuralSection`. Keep the existing tolerances
  of 0.0001 Å for position and 0.00001 for each normal component.
* Change the viewing direction in a negative test and deliberately rebuild
  the plane from the new camera on a disposable copy. The comparison must
  reject it even if that copy reopens consistently. Also reject a flipped side.
* Fit both openings and the wall inside the image. Check both mouth planes
  independently with `checkMouths`. Hiding the section disables the cut.
  If the disc is omitted, suppress only its display geometry during capture
  and verify restoration on success and cancellation.

### 2. Include the requested legend

Use [the wall capture](../molsysviewer/js/tests/perf/wall-baseline.ts) as the
ordinary control. Trace `snapshotMovieOverlays` in the
[controller](../molsysviewer/js/src/managers/viewer-controller.ts) through
[`movieSnapshot`](../molsysviewer/js/src/ui/legend-overlay.ts),
[overlay bounds and drawing](../molsysviewer/js/src/ui/movie-overlay-composition.ts)
and the [cancellable image pass](../molsysviewer/js/src/managers/viewport-image-renderer.ts).
Evaluate that route for an explicit legend request in the benchmark.
Keep the ordinary PNG path unchanged.

Check the decoded PNG with the legend on and off at the same pose. Locate
the expected swatch and text area, check the label “Channel 1 wall” against
the saved legend, and inspect for navigation buttons, handles, overlap and
cropping. A DOM assertion alone cannot establish what reached the file.
Exercise an unavailable or out-of-bounds legend and preserve the previous
output on failure. Keep [Movie composition](../molsysviewer/js/tests/e2e/movie-composition.e2e.ts)
working independently.

### 3. Prove the result can be handed to a colleague

Use the [browser setup and measurement procedure](performance/rendering_181l_20261215.md#reproduce-the-measurement)
for matched runs. After TypeScript runtime edits follow the
[build instructions](../docs/content/developer/js_workflow.md).
Compare each variant with its control on the same device and viewport.

| Check | Evidence for this figure |
| --- | --- |
| Scientific identity | Same OpenCASTp observation, ordered coordinates, 1,441 atoms at frame 0, grid, both mouths and cut. A real wall click returns the same 53 lining indices. The label still targets chain A Asp10 O at source index 82. |
| Reproducibility | Save the new camera, label presentation, disc and legend choices. Reopen the PNG/MSV pair in a fresh Python process, compare its state with its own observation, then compare the scientific fields with the original. The full state digest should change with the camera. Reject a swapped sibling. |
| Visual review | Show the PNG alone at 800 × 600. Ask an independent reader to identify the wall, both openings and Asp10 O and read the legend. Record mistakes and any visual review still pending. |
| Cost | Compare capture time, orbit p95 and memory on matched runs. Preserve raw timings and separate the cost of overlay composition. Apply the [performance protocol](pre_1_0_rendering_work_plan.md#speed-and-visual-quality). |

Keep the runnable test, recipe and review in Git. Put reusable images,
sessions, timings and checksums in a new [shared evidence directory](development_data.md#verify-inputs-from-a-clone).
Link them from the [phase table](pre_1_0_rendering_work_plan.md#delivery-order).
Finishing this figure leaves the [other 0b checks](pre_1_0_rendering_work_plan.md#0-reliable-exports-and-baseline-measurements)
open until each has its own evidence.
