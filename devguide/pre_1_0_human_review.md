# MolSysViewer human review before 1.0 documentation

**Paused.** Resume after [consolidation](pre_1_0_consolidation_plan.md#handoff)
and the [speed and maintenance review](pre_1_0_speed_and_maintenance_plan.md).

[MolSysViewer #33](https://git.uibcdf.org/MolI/molsysviewer/issues/33) tracks
the agreed scope. Use a fresh JupyterLab kernel in `MolI_dev@3.14` on
Ixtlilton. Record the actual MolSysViewer and MolSysMT source revisions and
browser. The [Studio checkpoint](checkpoints.md#earlier-checks-and-joint-review)
stopped after loading 181L, docking Studio and selecting the last point of a
256-point plot. Resume from a clean notebook with the steps below. MolSysMT
goes first with its documentation and the exact installed pair remains
deferred. The automated Studio run and example input checks passed on the
[development preflight](development_data.md#december-22-human-review-preflight).

On December 23 the human review found a mismatch between atom picking and
hover highlighting, and a grey surround in the docked dark view. The
[live Jupyter regression](../tests/_jupyter_studio_review.mjs) on Ixtlilton
confirmed matching hover and click on 181L, atom picking in the temporary
cartoon detail, retirement of that detail before PNG capture, and matching
dark and custom dock backgrounds. The maintainer confirmed all three
corrections in the browser on Nauta through JupyHop with the JupyterLab
kernel on Ixtlilton after the MolSysViewer update `b33b3017`.

## Studio in JupyterLab

In a fresh notebook, run this first cell. Open **Studio → Load**, paste the
path into **File path or PDB ID** under **Source 1**, and press **Enter**.
Choose **Dock panel (Split)**. Rotate 181L beside the docked panel. The
space around the card should match the dark scene both in the notebook and
in fullscreen.

```python
from pathlib import Path

import molsysmt as msm
import molsysviewer as msv
import numpy as np

source = Path(msm.systems["T4 lysozyme L99A"]["181l.bcif.gz"]).resolve(strict=True)
view = msv.View()
view.scene.set_background("dark")
print(source)
view.show()
```

1. **System.** Open **Add-ons → MolSysMT → Basic**. Under **System task**,
   choose **Copy system**, then **Create result** and **Show in notebook**.
   Confirm that you can distinguish the independent result
   from the original, that the 1,441 atoms remain present and that dismissing
   the result leaves the original scene usable.
2. **Results.** Run the next cell on the original scene. On the **181L
   distances** card, focus a plot point, press **End** and then **Enter**.
   The card should show `Received atom-256`. Close the card. In
   **Studio → Selections**, set **Canvas picking level** to **Atom**.
   Hover over a visible ligand atom. Check that the highlighted atom is the
   one selected when you click. Hover over a residue in the protein cartoon
   and repeat the check on the temporary ball-and-stick detail. Verify the
   selected index in `view.active_selection.atom_indices`. Use
   `view.annotations.add("Picked atom", atom_indices=view.active_selection.atom_indices, tag="review-picked")`
   and check that the label appears at the selected atom.
   In the active selection card, choose **Copy Python**. Check that you
   can read and paste the selection with the same atom and picking level.
   Rotate the canvas, then repeat from **Viewport** in detached Studio.
   In a second notebook with the same 181L system loaded as `view`, run
   both fragments and check the selected atom and framing.
3. **Geometry.** Open **Add-ons → MolSysMT → Structures**, choose
   **Transformations** in **Tools** and then **Translate**. Use
   `(1, 0, 0)` Å and the independent-result option.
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

## Tabs, independent windows and project recovery

For a fresh start, use the [181L notebook](development_data.md#december-26-project-close-review)
in its own working directory. It loads 181L directly and labels a benzene
atom. Run the cells individually. After saving, restart the kernel and
run only the recovery cell. Record the observations before the final
cleanup cell.

To continue with the original 181L after the single-view check, use the
[collection tutorial](../docs/content/user/viewer/collections.md) for the
window controls and keep the original output visible.

Before adding the peptide, try **New view** on the single-view layout.
Rename the empty tab with **F2**. Move it left and right with **Shift**
and the arrow keys. Look for the amber marker and read the affected
tab numbers, titles and omissions in **Close tab**. Press **Escape**,
check the focus and repeat with **Discard and close**. The original
scene should remain. In **View actions** (⋯), duplicate 181L and check
the camera and atom count. Choose **Save and close** for the copy with
the new name `before-close.msvp`. Expect two saved views, one remaining
view and an indicator for the changed membership. The next notebook cell
checks the saved tab count. Remove the test file after that check.

1. Name the original and add a second molecule in a new cell. Check that
   both tabs appear in the original output and that it still shows 181L.

   ```python
   study = view.viewer
   view.title = "181L"
   peptide = msv.demo["pentalanine"]
   peptide.title = "Pentalanine"
   study.add_view(peptide)
   assert study.views == (view, peptide)
   ```

2. Repeat the independent translation on 181L. Choose **Show in tab**,
   then check the new tab and its atom count. In a new cell compare the
   translated coordinates with the earlier `xyz` and check the original.

   ```python
   translated = study.active_view
   assert translated is not view and translated is not peptide
   translated.title = "181L +1 Å"
   def coordinates(item):
       return msm.pyunitwizard.get_value(
           msm.get(item.molsys, coordinates=True), to_unit="angstrom"
       )[0]
   np.testing.assert_allclose(coordinates(translated), xyz + [1, 0, 0], atol=1e-5)
   np.testing.assert_array_equal(coordinates(view), xyz)
   ```

3. Return to 181L. Open the canvas popup and detach Studio. Keep the
   canvas on **Pin to view** and set Studio to **Follow active view**.
   Choose Pentalanine by keyboard. Check both headers, rotate the pinned
   molecule and confirm that the other camera stays fixed. Reverse the
   policies and select the translation. Use **Show this view** in the
   pinned window. Check the active tab and the selection in each window.
4. Close both popups. Move the translated view to a separate collection
   and return it. Check the original tab position and the same Python object.

   ```python
   order = study.views
   other = msv.Viewer(title="Translation")
   empty = other.active_view
   await study.move_view_async(translated, other)
   assert other.active_view is translated
   await other.rejoin_view(translated)
   assert study.views == order
   other.close()
   empty.close()
   ```

5. Select Pentalanine, change its frame and rotate it. Save to a new path
   and reopen in a fresh kernel using the
   [project example](../docs/content/user/export/session.md#saving-a-collection-as-a-project).
   Check the three titles in order, the active tab, frame, camera and
   original atom label. Keep the camera still during both live captures.
   Record any warnings and any window that opens spontaneously. Close the
   recovered views. If the original kernel is still running, close the
   collection and its three views.

6. On the native Qt display, edit the scene, close with the window
   manager and cancel. Confirm that the window and scene remain usable.
   Repeat with **Save** and a new local file. Check that the window closes
   only after the file is written and that reopening restores the scene.

## Movie authoring and keyboard use

Use a separate JupyterLab view with three pentalanine structures. The
local indices 0, 1 and 2 correspond to source structures 0, 8 and 3.

```python
with msv.demo["pentalanine"] as trajectory:
    movie_view = trajectory.extract(structure_indices=[0, 8, 3])
movie_view.show()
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
recovered_movie.show()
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
comparison.show()
```

### Reviewing atom correspondence

Follow the [Studio example](../docs/content/user/viewer/studio.md#comparing-two-independent-systems)
through the first TcTIM comparison. In **Viewport**, check that the
1,912 pairs leave 2,071 unmatched atoms on the left and none on the right.
In **Edit reference**, change the right side to spacefill and apply.
Keep the left style. With atom picking active, click chain B on the
left, then chain A. Check the index feedback and the mark on the right.
Try a duplicate row. Record whether the conflict identifies both entries
and whether correcting it preserves the viewpoint.

Turn off camera synchronization and rotate just the reference. Save an
MSV, reopen it and export the recovered view with `view.export.html(...)`.
Open that file offline. Compare both poses and pick a reference atom
whose primary index differs. Check that the feedback starts with **Right**
and identifies its partner. In the live view, check whether the PNG
refusal makes it clear how to keep both panes.

## Print proofs

Open at actual size or print at 100%. Verify the manifests using the
[print proof record](development_data.md#december-21-publication-review-at-178-mm)
and [named panels](development_data.md#december-27-named-publication-panels).

| Proof relative to `qualification/pre-1.0/` | Observation to record |
| --- | --- |
| `2026-12-21-publication-print-review/181L-channel-178mm.pdf` | Identify the two mouths, the channel wall and the Asp10 O callout. Record which of them, if any, needs more contrast or separation. |
| `2026-12-21-publication-print-review/TcTIM-side-by-side.pdf` and `2026-12-21-publication-api/studio/TcTIM-stacked.pdf` | Compare site names, distances and nearest-partner labels. Choose the layout for the documentation example and record whether the other layout works on screen. |
| `2026-12-27-publication-panels/pair.png` and `peptides.png` | Check that you can compare molecular size on the shared scale. Place both transparent proofs on light and dark paper. Record any lost detail, cropped atoms or labels. The RMSF key belongs to the second panel in `pair.png`. |
| `2026-12-27-publication-panels/grid.png` | Read the four orientations in order. Identify the missing colour and the count of 3 out of 12 under the shared key. Check contrast at both ends of the palette. |
| [Portable figures](development_data.md#december-27-portable-publication-figures) | Open `figure.png` in the native and Cycles versions of `plate.zip`. Check the central group in A against B–D, the shared key and the depth cues in D. The four-sample CPU renders test reproduction. Use more samples to judge final print quality. |

## Record the observations

Record the date, browser and host, source revisions, reviewed file hashes,
the action and the observed result. Mark each observation as passed, needs
work or deferred. Preserve the first failing action with its scene or
figure identity and the visible symptom. Keep changes to the public examples
linked to those observations. Visible Qt retains its experimental review
under the [standalone host guide](standalone_supported_environment.md#ixtlilton-visible-window-review).
