# Optional media backends and first scientific use

**January 2, 2027.** This development check follows the
[palette study](startup_palettes_20270102.md). The discovery probes
used MolSysViewer `732744a0` and an isolated source export of
MolSysMT `cdeb956ec`. The media tests used the changes in this
commit with the same provider. The [shared receipt](../development_data.md#january-2-media-and-discovery)
contains the timing observations and reproduction scripts.

## Discovery

Each row is a median over three fresh processes on Ixtlilton,
Linux and Python 3.14.10, pinned to CPU 5 with one numerical thread.
The clocks through the first distance start before importing
MolSysViewer. Discovery, TopoMT and PharmacophoreMT are intervals.
The latter two measure module registration and entry-point loading
respectively, including their transitive imports.

| System | Empty view, ms | Discovery, ms | TopoMT, ms | PharmacophoreMT, ms | Selection, ms | First count through tools, ms | First distance, ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Dialanine | 3,236 | 1,558 | 670 | 623 | 4,228 | 5,052 | 5,066 |
| 181L | 3,222 | 1,541 | 677 | 592 | 4,456 | 5,077 | 5,090 |
| Benzene | 3,293 | 1,563 | 667 | 633 | 4,055 | 4,694 | 4,707 |

In six further benzene runs, preload one integration after resolving
`View`, then let the ordinary discovery process run. Both orders
registered the same six add-ons. The first import in each order added
285 common module names. This overlap measures reachability.
The individual import costs depend on what was already loaded.

| Preloaded integration | Preload, ms | Discovery, ms | Combined, ms | First matched evaluation, ms |
| --- | ---: | ---: | ---: | ---: |
| PharmacophoreMT | 604 | 849 | 1,451 | 4,228 |
| TopoMT | 723 | 722 | 1,456 | 4,253 |

Keep the existing registration order. The 5 ms difference between
orders is small relative to the spread. Check the imports reached
through TopoMT rendering and the PharmacophoreMT modeler with
their owners. The first form lookup took 3.6–4.3 ms across the three
automatic medians. Keep the separate clocks for the tools request
and the first scientific operation.

The 15 probes checked coordinates, ordered identity, selection,
atom counts and distances against independent coordinates in Å.
The benzene workflow matched all six atoms, removed its overlay
and retired its marker subscription. The closed-view query produced
the expected rejection. The union of observed module files covered
2,332 paths. The origin check used Git blobs and the verified Rust
member from `b40be6965`. Each process used PyUnitWizard
`0.29.8+1.g0185077`, Recorda `90017534`, PharmacophoreMT
`12dd65fc` and TopoMT `70572838`.

## Media decisions

Pillow guards cover PNG evidence, raster publication, panel labels,
Cycles compositing and callouts. Figure bundle admission checks
Pillow before creating directories. Movie uses the guarded imageio
v2 reader for both frame paths. The synchronous API preserves
`ImportError` with the DepDigest error as its cause. Validate the
timeline before requesting FFmpeg for MP4 or WebM. GIF and PNG
output can proceed without FFmpeg. Offline HTML retains its own path.

The [figure](../../tests/test_figure_bundle_precision.py) and
[Movie](../../tests/test_movie.py) checks remove each backend in a
fresh interpreter. They verify the destination, scene and export
ownership. The first run exposed the validation order and a Qt
WebEngine sandbox failure. The isolated process checks also timed
out during cross-thread pause and native encoder inspection.
The repeat outside that isolation passed 246 cases with two
opt-in browser checks set aside. It included Qt offscreen, Pillow
13.0.0, imageio 2.38.2, DepDigest `0.16.0+2.g00703b0` and the
verified [imageio-ffmpeg wheel](../development_data.md#december-20-181l-cycles-movie)
at 0.6.0 with FFmpeg 7.0.2. The static DepDigest scan of package
sources excluded the JavaScript test tree.

Both remaining browser checks passed in Chromium with software
rendering. The offline HTML presentation took 136 s. The overlay
test took 129 s and checked decoded ZIP and MP4 frames, the plot,
legend, source indices and preservation of an existing destination.
All 248 selected cases passed across the two runs. The display
review remains open.

## Replay

Copy the text recipes to new scratch without the `.txt` suffix.
From the checkout in `MolI_dev@3.14` run `python -I -B prepare.py`
with the script path in scratch. Set OpenBLAS, OMP, MKL and NumExpr
thread counts to one. Run `launch.py` and `launch_order.py` with
`taskset -c 5 python -B`. Verify the origins before releasing
the inputs. The two launchers used separate PID namespaces.
