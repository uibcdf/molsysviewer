# Can a shaded colour convey a TcTIM distance?

**Phase 1, step 4 · December 18, 2026.** Keep the ordinary capture as
the starting point for this map. SSGI adds depth at the interface.
With denoising, 256 iterations smooth the grain visible at 64 in the
full-size crop. Neither setting makes the shaded surface a quantitative
colour key. For an exact reading use the saved measurements.

Open `comparison.png` in the [shared set](../development_data.md#december-18-tctim-scalar-colours).
The top row compares the same 2400 × 1800 scene at 30%. The bottom row
shows the same pixels at 100% for standard, 64 and 256 iterations.
Inspect `raw.png` separately to see the cost of disabling denoising.
The [181L comparison](181l_print_20261218.md) covers categorical colour,
annotations and three backgrounds. This experiment holds the background
and camera fixed and varies only the lighting recipe.

## Scientific control

[1e35f113](https://git.uibcdf.org/MolI/molsysviewer/commit/1e35f1134135e66000525024aec33cc50dfe8847)
adds a [separate recipe](../../devtools/benchmarks/tctim_scalar.py)
derived from the frozen [TcTIM interface](tctim_cadence_20261216.md).
At frame 0 of 1TCD, take the smallest measured distance to a protein
Cα on the opposite chain for each Cα in the interface. The
[original calculation](../../docs/content/user/cookbook/tctim_interface_figure.py)
uses an inclusive 8 Å cutoff without periodic images. Recomputing the
103 contacts from coordinates gave a maximum error of 6.22 × 10⁻¹⁵ Å.
Both the source and the new MSV retain the 3,983 atom identities,
coordinates, scientific report, frame, representation and camera.
The two region colour layers each advance the draw order once.

Both chains use the same 256-entry Viridis palette over 4–8 Å. The
observed range was 4.43284–7.94600 Å. The MSV stores the contact analysis,
assigned colours and nine ticks every 0.5 Å. Keep `observation.json`
with it for the exact minimum, partner, atom index, chain, unit, bounds
and palette. The [browser probe](../../molsysviewer/js/tests/perf/tctim-scalar.ts)
rasterizes the saved key at 3.5 times its CSS size with a 48 px margin
using the Movie overlay path. That placement belongs to this experiment.
The PNGs use sidecar records. The Studio export defaults are unchanged.

## Assigned colours and displayed pixels

The native Mol* themes returned the correct colour for every one of the
34 sites per chain in all six stages of both runs. All nine swatches
matched the expected RGB and the entire key matched pixel for pixel.
Quantization alone mapped 56 distinct minima to 49 colours. For example,
7.040100 and 7.047492 Å both map to `#63cb5f`.

Of the 68 sites, 20 passed the visibility check (9 on A and 11 on B).
Each required five live canvas picks returning that atom at the projected
centre and two CSS pixels to either side on each axis. The live projection
at twice the scale matched the image pass within half an output pixel.
The other 48 sites contribute no pixel statistics.

| Capture | Same value | Nearby values | Local variation |
| --- | ---: | ---: | ---: |
| Standard | 26 | 11 | 0.978 |
| 64, denoised | 16 | 2 | 1.662 |
| 64, raw | 15 | 2 | 6.591 |
| 256, denoised | 18 | 2 | 0.965 |

For each 5 × 5 centre patch take the median of each RGB channel.
The two middle columns give the largest absolute difference between
corresponding channels in byte units. Atoms 768 and 2680 are mutual
nearest neighbours at 7.040100 Å. They differ more in the image than
atoms 768 and 701, whose distances differ by 0.015283 Å and whose assigned
colours differ (`#63cb5f` and `#65cb5e`). Shading can obscure small
differences even in the ordinary image. Local variation averages absolute
horizontal and vertical neighbour differences over all 20 patches and
channels. It includes gradients as well as noise. These measures give
neither perceptual thresholds nor a ranking across scenes.

## Elapsed time and recovery

| Capture in execution order | Producer (ms) | Independent reader (ms) |
| --- | ---: | ---: |
| First ordinary | 1,180.3 | 1,224.4 |
| First SSGI, 64 denoised | 4,907.7 | 4,533.0 |
| 64 raw | 640.3 | 602.9 |
| 256 denoised | 2,404.0 | 2,402.9 |
| Repeat 64 denoised | 893.0 | 844.0 |
| Restore ordinary | 333.9 | 352.1 |

Each column starts a new browser and driver cache. Times cover the
image request through PNG data URI, excluding scene load and the
verification picks. Compare 256 with the repeated 64 for warm use.
These are ordered observations on Ixtlilton with Chrome 159.0.8154.58,
Mol* 5.13.1, WebGL2 through headless ANGLE/EGL on the RTX 2080 Ti at
03:00.0, a 1200 × 900 viewport and sample level 4. The renderer confirmed
`ssgi-ramp-v1` on every progressive request. Tracked WebGL resources
after each capture totalled 1,787.12 MiB. Each browser service peaked
at 1.2 GiB with zero swap. The counters have different scopes.

The two Python processes produced identical observation and scene bytes.
Both browser runs recovered the exact four PNGs, including repeats of
the 64 and ordinary captures. The live camera, frame, background,
screenshot and illumination settings survived each pass. A third run
from an empty workspace reproduced the four PNGs and the comparison.
[Offline tests](../../tests/test_tctim_scalar.py) check the shared
measurements, actual settings, native picks and pixel samples. All
64 scoped Python tests passed. This covers the automated comparisons.
Human review at publication size and physical display checks remain
deferred. Hosted CI and installed artifact qualification remain open.
