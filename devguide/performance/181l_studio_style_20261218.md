# Reproducing the 181L Studio figure

On December 18, 2026, [70fb6abf](https://git.uibcdf.org/MolI/molsysviewer/commit/70fb6abf222698db3c383bf2ba18565e3ebe073c)
recovered the same image after a Studio edit, an independent MSV load
and an independent replay of both Python fragments. The three everyday
downloads match each other byte for byte. The three publication renders
also match the earlier [neutral control](181l_preset_20261218.md) byte
for byte. [Files and replay](../development_data.md#december-18-181l-studio-style)

## Reproduce the edit

Start with a copy of the [publication session](181l_publication_20261215.md).
It has no figure record and uses the initial automatic representation.

1. In Whole, choose the chain theme, then set Uniform to `#9DA9B8`.
   Copy the representation. It matches the Python style trial.
2. In Export, use the light preset, scale 1 and a white background.
   Enable progressive lighting with 64 iterations and denoising.
   Copy the figure recipe, download the image and save a new MSV.
3. In a new process open the work file. In another, open the original
   and run the Whole fragment followed by the Export fragment. The
   [bridge](../../molsysviewer/js/tests/e2e/studio-live-capture-bridge.py)
   compares both strings with the Python generators before executing
   the matching library output. Only the session carries the molecular
   system, frame, annotations, sections and observation together.
4. Check the two controls on each canvas. The [browser probe](../../molsysviewer/js/tests/e2e/studio-style.probe.ts)
   verifies the selected colour and lighting in Studio itself. The
   [independent reader](../../tests/test_181l_print.py) compares the
   complete scene with the Python recipe and checks camera poses, cut
   planes, annotations, legend and both images.

## What broke

The original picker displayed blue even with an accepted grey uniform
theme. Changing from a named scheme to a uniform colour retained both.
The renderer correctly gave the named scheme precedence. The
[style composer](../../molsysviewer/js/src/ui/panels/style-composer.ts)
now reads normalized uniform RGB values and replaces the competing
source on an edit. Unrelated region edits retain an unchanged theme.
For a pristine Whole, the first colour edit makes the initial `auto`
explicit. Existing types, presets and parameter-only representations
keep their representation semantics.

A second error survived that correction. The original restored pose
was already drawn with position `[32, -5, 60]` and target `[34, 12, 9]`.
The downloaded image and saved MSV used it. The copied code used a
transient automatic position near `[34.91, 12.18, 89.53]`. The
[host](../../molsysviewer/js/src/index.ts) debounces passive camera
reports for 300 ms after draws. Synchronous figure generation could
therefore use an older report. See `before.json` for both failures.

The authenticated connector now identifies the requesting editor and
its source canvas. [Export](../../molsysviewer/viewer/panel_actions/viewport.py)
uses the same [visual capture](../../molsysviewer/viewer/visual_capture.py)
and timeout mechanism as work files. It validates the scene and uses
the captured camera for the code without updating passive telemetry.
The [protocol tests](../../tests/test_studio_live_capture.py) exercise
a reply from another window and an intervening edit. A failed capture
returns an error to the requester. Headless figure generation remains
synchronous. The [workbench test](../../tests/test_workbench_figure_state.py)
checks the two independent operations on pentalanine.

## What the images establish

All three runs retained the 1,441 ordered atoms, coordinates, frame zero,
OpenCASTp channel, 53 lining atoms, both mouth groups and Asp10 O at
index 82. Every visible structural render object (ten) carried the
original world-space plane. The camera, including both radii, was
unchanged throughout the Studio path. The print probe then reapplied
the same pose after the full scene had committed, as in the
[print control](181l_print_20261218.md#scientific-checks). Mol* resolved
both radii from 30.701675 to 30.628880 Å. The full settled camera was
unchanged across the print capture. Use the **after export** sample
when checking the MSV and the copied code.

| Independent path | Studio download, ms | Print render, ms | Print total, ms |
| --- | ---: | ---: | ---: |
| Edit in Studio | 6569.9 | 1548.6 | 1853.8 |
| Reopen MSV | 6490.1 | 1472.3 | 1735.8 |
| Replay both fragments | 6319.5 | 1527.6 | 1769.3 |

These are single observations with the browser regression suite also
running. Studio time runs from the click to the download event for
1200 × 900. The 2400 × 1800 print trial follows it on the same warm
canvas. Its total includes label and legend composition and excludes
the intermediate diagnostic PNG encoding. The two columns measure
different work and cannot establish a speedup.

The Studio PNG shows the teal editing disc across part of Mouth 1.
It lacks the overlay key and the explicit projection qualifier.
The [benchmark compositor](../../molsysviewer/js/tests/perf/wall-publication.ts)
removes the editing graphics for the print pass, draws the two mouth
leaders, identifies the **Channel 1 wall** and marks **Asp10 O** as
projected because the structural cut removes the atom centre. Both
mouth labels and the red caption have clear margins. Keep this
distinction for [multi-panel work](../pre_1_0_rendering_work_plan.md#implementation-sequence-for-styles).
The compositor remains an experiment. The grey base also removes
chemical colour cues on water and ligand. No default changed.

## Receiving conditions

Ixtlilton used `MolI_dev@3.14`, Chromium 159 and WebGL2 through ANGLE
EGL on an isolated RTX 2080 Ti without a visible window. The runtime
resolves installed Mol* 5.13.1. The separate inspection checkout was
on `master` at `3e4c9b428` with `v5.13.1` at `a4e9cc794`. The launcher
verified the actual inputs of each Python process against the frozen
files, including 647 MolSysViewer files and 1,218 MolSysMT files
(1,228 on the Python replay) from the isolated `805061b8` tree plus
the recorded version and native extension. Physical review and hosted
CI remain outstanding.

Local checks included the runtime build, production and probe TypeScript
checks, 539 Node tests, 46 Python capture and figure tests and 312
related Python checks. The separate live Jupyter run passed both Movie
authoring and Studio work files. The nine Chromium suites covered
Studio usability, live capture, PNG export, illumination, global
representations, history coalescing, regions, scene contracts and Movie
Studio. The first eight passed in one run. Movie Studio stopped at
`media.manifest` during AV1 receiving. The base environment lacked
`imageio_ffmpeg`. The suite passed separately with a disposable 0.6.0
installation after verifying the wheel, module and FFmpeg 7.0.2
executable against the [encoder receipt](../molstar_movie_receiving_20261126.json).
