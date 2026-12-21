# The HED Movie at 24 fps

MolSysViewer `17e825b7` resamples the [saved three-second lysozyme and HED Movie](hed_cycles_movie_20261220.md)
at 24 fps. It uses the original MSV, portable HTML and coordinates. The
72 samples cover the half-open interval from 0 to 71/24 s. Every twelfth
sample agrees with the earlier 2 fps evaluation. In offline Chromium, Mol*
applied all 72 evaluated states and five backward seeks with the network
disabled. Each forward check binds the camera, coordinate order, plot cursor,
measurement, link endpoints, phase text, coverage and native visibility.
[Inputs, replay and video](../development_data.md#december-20-hed-cycles-at-24-fps)

| Frame number, starting at 1 | Time | Change in the synthetic control |
| ---: | ---: | --- |
| 25 | 1.000 s | HED, its candidate and the coordinate distance become visible |
| 37 | 1.500 s | Structure 1 moves HED by 100 Å. Coverage is evaluated with zero candidates |
| 49 | 2.000 s | Structure 2 restores the supplied HED geometry with unevaluated coverage |
| 61 | 2.500 s | Structure 0 returns with its evaluated candidate and spacefill HED |

The structure changes are discrete. Cycles uses a fixed camera-space light
rig, 24 samples per film and a fixed seed, with motion blur disabled. The molecular
film is 640 × 480. Each composed 1024 × 576 frame carries the native plot
and legend plus a visible frame number. The decoder matches that number
against the expected reference crop and checks full-image RGB error at
each presentation timestamp. Six distinct GLBs and three overlay rasters
cover the 72 draws. Boundary checks also verify the actual HED translation
and reconstruction in the GLB geometry. All native atom coordinates agree
with the frozen source to within 0.000005 Å.

## Motion and denoising

The two held-camera intervals are frames 13–24 and 61–72. The benchmark
checks for variation in their transparent molecular films before adding
the frame numbers. In both intervals all twelve transparent PNGs matched
byte for byte. The moving control uses frames 27–32 and compares
24-sample raw and OpenImageDenoise films against a 96-sample raw reference
at the same camera, seed and geometry. It measures RGB mean absolute error
over the reference foreground. Adjacent residual error subtracts the
reference change on pixels in the foreground in both frames. This separates
changes in the intended motion from additional temporal variation on that
controlled interval. The denoising control uses Blender's CPU backend.

| Metric on frames 27–32 | Raw 24 samples | OIDN 24 samples |
| --- | ---: | ---: |
| Mean foreground error against the 96-sample reference | 3.08 | 1.97 |
| Mean adjacent residual error | 4.31 | 2.79 |

OIDN reduced the adjacent residual by 35% on this moving interval. Values
are in 8-bit RGB channel units. The paired render and comparison took 62.98 s
in total. The [comparison sheet and receipts](../development_data.md#december-20-hed-cycles-at-24-fps)
retain the exact selected crops and settings for further review. The main
movie retains the raw 24-sample profile for direct comparison with the earlier
2 fps output.

## Render, recovery and decode

On Ixtlilton the offline browser took 146.47 s to draw and check the samples
and the backward seeks. Native-to-Blender transfer took 3.18 s, then building
the 72 Blender projects took 22.17 s. The two four-thread Cycles workers
produced the first twelve films in 27.75 s. Resuming reused all twelve and
rendered the remaining sixty, encoded the film and verified the decode in
151.23 s. Individual render jobs took 2.77–5.75 s. The six frames shared with
the 2 fps benchmark preserved their exact transparent PNG bytes.
An uninterrupted run took 171.97 s end to end after preparation. It
reproduced all 218 files from the resumed run byte for byte, including
the transparent and composed frames, worker receipts and MP4.

The H.264 decoder received all 72 timestamps from 0 to 71/24 s and a
duration of three seconds. Each decoded frame matched its expected visible
number most closely. Full-image mean absolute RGB error across the frames
was 0.37–0.86 on an 8-bit channel scale in the source benchmark.

## Studio and Python at 24 fps

Since `881209d9`, both prepared profiles can be registered against the same opened Movie.
Mol* remains the initial selection. Choose the prepared rate in Movie → Export
or pass it to `export_prepared_cycles_async`. Each profile has its own film
cache. This receiver runs the 24 fps profile with two four-thread CPU workers.
The output is 1024 × 576 MP4 with the frozen scientific overlays and fixed
lighting from the source benchmark. [Setup and evidence](../development_data.md#december-20-native-jupyter-cycles-movie-at-24-fps)

The Jupyter guard observes both Blender children before cancellation,
checks that they exit and keeps the previous destination. It corrupts one
of the two saved films, then confirms first-film reuse, replacement of the
corrupt film and the exact 72 film digests. Studio and Python each encode
72 samples. The three sets of per-frame decoder hashes and timestamps
match across Studio, Python and the benchmark. Python reuses the completed
cache. The live canvas keeps its original structure and a timeline edit
invalidates both prepared profiles. The 24 fps receiving run took 225.85 s
including startup, cancellation, recovery, both encodes, verification and
teardown. The 2 fps regression confirmed the six exact decoded frame hashes
and the Python default. The focused checks recorded 114 passes and one
opt-in browser composition case outside the selected profile.
