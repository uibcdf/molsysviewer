# MolSysViewer human review before 1.0 documentation

[MolSysViewer #33](https://git.uibcdf.org/MolI/molsysviewer/issues/33) tracks
the agreed scope. Use a fresh JupyterLab kernel in `MolI_dev@3.14` on
Ixtlilton. Record the actual MolSysViewer and MolSysMT source revisions and
browser. The [Studio checkpoint](checkpoints.md#earlier-checks-and-joint-review)
stopped after loading 181L, docking Studio and selecting the last point of a
256-point plot. Resume from a clean notebook with the steps below. MolSysMT
goes first with its documentation and the exact installed pair remains
deferred. The automated Studio run and example input checks passed on the
[development preflight](development_data.md#december-22-human-review-preflight).

## Studio in JupyterLab

In a fresh notebook, run this first cell. Use the path it displays in
Studio's **Load** field and press **Enter**. Dock the panel beside the
canvas. The dark 181L scene should rotate without the panel obscuring it.

```python
from pathlib import Path

from IPython.display import display
import molsysmt as msm
import molsysviewer as msv
import numpy as np

source = Path(msm.systems["T4 lysozyme L99A"]["181l.bcif.gz"]).resolve(strict=True)
view = msv.MolSysView()
view.scene.set_background("dark")
print(source)
display(view)
```

1. **System.** Open the MolSysMT add-on's **System** panel and use
   **Copy system**. Confirm that you can distinguish the independent result
   from the original, that the 1,441 atoms remain present and that dismissing
   the result leaves the original scene usable.
2. **Results.** Run the next cell on the original scene. On the **181L
   distances** card, focus a plot point, press **End** and then **Enter**.
   The card should show `Received atom-256`. Close the card. In
   **Navigate → Selection**, choose **Atom** picking and pick one visible
   atom. Verify that `view.active_selection.atom_indices` contains that
   atom. Use `view.annotations.add("Picked atom", atom_indices=view.active_selection.atom_indices, tag="review-picked")`
   and check that the label appears at the selected atom.
3. **Geometry.** Open **Structures → Geometry → Translate** on the
   original scene. Use `(1, 0, 0)` Å and the independent-result option.
   Check that the task describes the effect before confirmation, that the
   result can be inspected separately and that the source remains unchanged.
4. **Jupyter save and reopen.** Save an MSV to a new scratch path and
   reopen it in the same kernel. Check the selected atom, its label, the
   camera and the molecular representation. Close the reopened view and continue using
   the original view.

The plot is a geometric control made from the displayed coordinates.

```python
xyz = msm.pyunitwizard.get_value(msm.get(view.molsys, coordinates=True), to_unit="angstrom")[0]
assert xyz.shape == (1441, 3)
distances = np.linalg.norm(xyz[1:257] - xyz[0], axis=1)
points = [
    {"key": f"atom-{index}", "label": f"Atom {index}", "value": float(distance)}
    for index, distance in enumerate(distances, 1)
]

def inspect_point(event):
    return {"message": "Received " + event["key"]}

msv.addons.register(msv.AddonSpec(name="studio-review"))
view.addons.enable("studio-review")
plots = view.addons.manager.result_plots
card = plots.show("studio-review", points, inspect_point, title="181L distances", y_label="Distance (Å)")
```

## Movie authoring and keyboard use

Use a separate JupyterLab view with three pentalanine structures. The
local indices 0, 1 and 2 correspond to source structures 0, 8 and 3.

```python
with msv.demo["pentalanine"] as trajectory:
    movie_view = trajectory.extract(structure_indices=[0, 8, 3])
display(movie_view)
```

1. Open **Studio → Movie** once the molecule is visible. In **Timeline**,
   enter 4 in **Duration (seconds)** and choose **Capture initial scene**.
   Create a track named `review-frames`, choose `structure` as the target,
   enter 2 in **Key time (seconds)** and 2 in **Structure**. Focus
   **Save key** and press **Enter**. Select the saved track, focus **Edit 2 s**
   and press **Enter**. Check that the fields show time 2 and structure 2.
2. Focus **Timeline** and press **Right Arrow**. Check that **Preview**
   becomes active and visibly focused. Press **Tab** to reach
   **Movie time (seconds)** and **Shift+Tab** to return to **Preview**.
   Check that **End** reaches **Export** and **Home** returns to **Timeline**.
   Repeat the tab navigation in detached Studio and record any focus loss or
   unexpected change to the main canvas.
3. In **Preview**, enter 1 then 3 in **Movie time (seconds)**, using
   **Go to time** each time. Check that the shown structures are 0 and 2,
   respectively. Return to time 0, then use **Play** and **Pause**. Check
   that the canvas stops while paused and that the saved key is still present.
4. Save and reopen from the same notebook, using the cell below. Open the
   recovered **Movie** panel and seek to 1 and 3 seconds again. Check the
   track name, selected structures and canvas, then close the recovered view.

```python
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory(prefix="msv-movie-review-") as scratch:
    movie_path = Path(scratch) / "movie-review.msv"
    await movie_view.save_session_async(movie_path)
    recovered_movie = msv.load_session(movie_path)

assert recovered_movie.movie.to_dict() == movie_view.movie.to_dict()
display(recovered_movie)
```

Record these observations under [MolSysViewer #34](https://git.uibcdf.org/MolI/molsysviewer/issues/34).
The [candidate checklist](checkpoints.md#candidate-acceptance-checklist) covers
the complete scientific story, encoder checks and recovered offline playback.

## Scientific examples

Use a disposable notebook for any edits. The shared data root on Ixtlilton
is `/fast_data_2/MolI/molsysviewer/local_data/`. Verify the selected files
against the [data inventory](development_data.md#verify-inputs-from-a-clone).

| Example | Input and observation |
| --- | --- |
| 181L cavity | Reopen `qualification/0.25/visual/181L-wall.msv` and compare it with `181L-solid.msv`, `181L-wireframe.msv` and `181L-levels.msv` at their saved poses. Identify the cavity mouth and the difference between wall and fill. In the wall scene, select an atom, apply a focus style, save and reopen. Record which presentation makes the mouth easiest to find. |
| Pentalanine comparison | Use the cell below. Move the left frame and confirm that the right frame stays fixed. Orbit with camera synchronization enabled, then disable synchronization and move a single camera. Pick an atom in either pane and check the shared selection. Save with both panes open and verify the frame indices and camera sync setting on reopening. |
| TcTIM contacts | Reopen `qualification/0.25/visual/tctim-contact-persistence.msv`. Inspect the `interface` pair `[0, 249]`, the contact selection and the four states: observed, evaluated-absent, unevaluated and excluded. Uniform weights give 50% and `[2, 1, 50, 100]` give 66.67%. Separately review `tctim-interface.png` from the [preflight bundle](development_data.md#december-22-human-review-preflight) and choose a readable plot layout below. |

```python
with msv.demo["pentalanine"] as trajectory:
    comparison = trajectory.extract(structure_indices=[0, 8, 3])
comparison.measurements.add_distance([0], [5], tag="review-distance")
comparison.set_trajectory_comparison(2)
display(comparison)
```

## Print proofs

Open at actual size or print at 100%. Verify both manifests using the
[print proof record](development_data.md#december-21-publication-review-at-178-mm).

| Proof relative to `qualification/pre-1.0/` | Observation to record |
| --- | --- |
| `2026-12-21-publication-print-review/181L-channel-178mm.pdf` | Identify the two mouths, the channel wall and the Asp10 O callout. Record which of them, if any, needs more contrast or separation. |
| `2026-12-21-publication-print-review/TcTIM-side-by-side.pdf` and `2026-12-21-publication-api/studio/TcTIM-stacked.pdf` | Compare site names, distances and nearest-partner labels. Choose the layout for the documentation example and record whether the other layout works on screen. |

## Record the observations

Record the date, browser and host, source revisions, reviewed file hashes,
the action and the observed result. Mark each observation as passed, needs
work or deferred. Preserve the first failing action with its scene or
figure identity and the visible symptom. Keep changes to the public examples
linked to those observations. Visible Qt retains its experimental review
under the [standalone host guide](standalone_supported_environment.md#ixtlilton-visible-window-review).
