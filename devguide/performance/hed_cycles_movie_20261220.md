# A Cycles Movie with changing molecular structures and observations

MolSysViewer `2e89bbc1` authored the 181L lysozyme and HED
[Movie control](../../tests/_movie_story.py), reopened its MSV and rendered
all six samples through Blender Cycles. The offline Movie replay ran in
Chromium with Mol* and SwiftShader. It drew all six samples, then sought
backward in the same browser with the network disabled. The replay checked
the current structure, plot cursor, annotation state and contact geometry
after each seek. [Shared inputs, MP4 and replay](../development_data.md#december-20-hed-cycles-movie)

| Movie time (ms) | Structure | Scientific coverage | Contact drawn |
| ---: | ---: | --- | --- |
| 0 | 0 | Evaluated, one candidate | Hidden by the introductory track |
| 500 | 0 | Evaluated, one candidate | Hidden by the introductory track |
| 1000 | 0 | Evaluated, one candidate | Yes |
| 1500 | 1 | Evaluated, zero candidates | No |
| 2000 | 2 | Unevaluated | No |
| 2500 | 0 | Evaluated, one candidate | Yes |

The two extra structures are synthetic controls. At 1500 ms HED has been
translated 100 Å. At 2000 ms the supplied copy has the original HED geometry
without the evaluated candidate layer. The diagnostic H–A distance is
0.350 nm when its measurement is shown. The linked plot can show a distance
for the unevaluated copy because it describes coordinates and the coverage
label describes the independent analysis. The reopened Movie retained the
saved analysis signatures throughout, with zero detector calls during replay.

## Transfer and reproducibility

The [native probe](../../molsysviewer/js/tests/perf/hed-cycles.probe.ts)
records geometry for the visible protein, pocket, HED and contact owners.
Source-ordered atom coordinates in the six native draws agree with the saved
coordinates to within 0.000005 Å. The transfer checks the 100 Å translation
on actual HED geometry and equality between the original and restored HED
geometry. The documented pocket and protein overlap is deliberate in this
fixture. The transfer removes Mol*'s fully masked triangles to preserve
representation ownership and retains the native contact opacity of 217/255.

Each self-contained Blender project carries its sampled time, structure,
scientific state and immutable input digests. The worker receipt independently
checks the pinned Blender executable, source packet, camera matrix and output
PNG. The 640 × 480 film uses a fixed Cycles light rig. Composition places
Mol*'s own trajectory plot and legend alongside the film on a 1024 × 576
canvas. It retains the sampled phase and coverage text, distance when shown,
and the projected HED atom label when its anchor is inside the film.

The run stopped after three verified PNGs, before any MP4 existed. Resuming
reused those three and rendered the remainder. The resumed and uninterrupted
runs reproduced all six transparent films, all six composed PNGs, the
renderer and decoder receipts and the MP4 byte for byte. A separate decoder
verified H.264 at 2 fps, presentation timestamps from 0 to 2.5 s, three
seconds of duration and the correct closest source PNG at each position.
Mean absolute RGB error was 0.29–0.62 on an 8-bit channel scale.

## Cost and remaining checks

On Ixtlilton, the uninterrupted render, composition, encode and decode took
23.94 s with Blender 4.5.17, four CPU threads and 24 Cycles samples per frame.
The individual frame jobs took 2.93–4.54 s. The resume took 12.29 s with
three existing films. Geometry capture and construction of the prepared
Blender projects occurred before these timings. The final render and
reproduction campaign peaked at 297.8 MiB under a four-CPU quota. FFmpeg
7.0.2 came from the same pinned imageio-ffmpeg provider as the 181L orbit.
The focused Movie and worker suite passed 61 tests, with three browser and
notebook profiles outside that pytest selection. The separate offline
browser replay described above passed. Repeating the camera-only 181L
benchmark with the shared encoder reproduced all six archived films and
the full decoder comparison matrix.

## Studio and Python

MolSysViewer `78d70dec` exposes the prepared HED sequence in Movie → Export
after explicit configuration from Python. Mol* remains the initial selection
and the interactive canvas. The prepared option uses CPU Cycles at 2 fps and
1024 × 576 with the saved overlays and fixed lighting. Blender and FFmpeg are
optional. The configured Blender executable is the one that runs. The receiver
checks the saved session, ordered coordinates, evaluated structures, camera
poses, coverage, distance and label anchor before accepting the projects.
[Setup and receiving command](../development_data.md#december-20-prepared-cycles-movie-in-jupyter)

In native Jupyter, the UI cancelled a real Blender child after two validated
films and retained the pre-existing destination. The control corrupted the
second film before retrying. The resumed run reused the first film, rebuilt
the second and completed an MP4 whose six decoded frames matched the original
benchmark in order. The Python API reused all six verified films. The live
Movie remained at the initial structure. Editing the timeline removed the
prepared export option and invalidated its Python admission.
The four checks took about one minute in the real Jupyter kernel, including
startup, cancellation, resumed rendering, decoding and teardown.

The [24 fps source benchmark](hed_cycles_motion_20261220.md) measures motion
and denoising on the same frozen Movie. The
[phase 5 exit criteria](../pre_1_0_rendering_work_plan.md#5-animations-and-video-through-movie)
still require broader scene and lighting support. Visible Qt and installed
artifacts have their own acceptance checks.
