# TcTIM quantitative illustration on white and navy

December 20, 2026 · MolSysViewer `86bac2ed` · Phase 2

The fill and outline treatments from the 181L study transferred to measured
1TCD. Both independent launches reproduced every native PNG. The Viridis
mapping, picks and linked plot survived all treatments. Stronger contours
changed local contrast and left the ambiguity of reading exact distances
from the shaded image. Keep the numerical plot with the molecular panel.
Use the proofs for human review before choosing a preset.
[Comparison files](../development_data.md#december-20-tctim-illustration)

## What stayed fixed

The [measured interface](tctim_plot_20261218.md#recover-the-science) holds
3,983 atoms, frame 0, 103 contacts, 68 Cα minima and the common 4–8 Å
Viridis scale. The [scalar recipe](tctim_scalar_20261218.md#scientific-control)
checks the exact minima, opposite partners, coordinates and assignments
before constructing each projection. The benchmark sends the saved
scientific scene to a plain canvas. It omits messages for the workstation's
add-on catalogue and context menu. These do not participate in the figure.
The [browser checks](../../molsysviewer/js/tests/perf/tctim-scalar.ts)
require the original camera and verify all 68 native colours and picks from
the original projection. Exactly 20 sites met the five-pick visibility
criterion in the earlier control and in every new capture. The nine
decoded colours in the legend match on both papers.

Each [full sheet](../development_data.md#december-20-tctim-illustration)
replaces only the molecular panel of the already verified 300 ppi figure.
The residue plot, numerical values, headings and layout retain the
original pixels. The original PNG/MSV/SVG/PDF bundle remains the source
for the measurements and the vector plot. Preview thumbnails are for
orientation. Read the full sheets for the Å values.

## What the two backgrounds showed

Every stage used 64 denoised SSGI iterations, SMAA and sample level 4 at
2,400 × 1,800. The browser recorded the actual native pass. The fill
changes ambient and directional intensities from 0.40/0.60 to 0.80/0.20.
The dark and light outlines use `#24364B` and `#E4ECF6`, an outline
threshold of 0.33 and a one-pixel radius on opaque objects. The ignored
outline and the restored capture reproduced the baseline bytes in both
launches.

| Treatment | Largest RGB channel difference for the equal pair | Largest RGB channel difference for the nearby pair | Mean local variation |
| --- | ---: | ---: | ---: |
| Baseline | 17 | 1 | 1.779 |
| Fill | 17 | 3 | 1.876 |
| Dark outline | 17 | 1 | 1.927 |
| Dark outline and fill | 17 | 3 | 1.986 |
| Light outline | 17 | 1 | 3.198 |
| Light outline and fill | 17 | 3 | 3.263 |

The equal pair is atoms 768 and 2680 at 7.040100 Å. The nearby pair is
768 and 701, separated by 0.015283 Å in the measured minima. Compare the
median RGB of the 5 × 5 patch at each projected centre. Mean local
variation averages absolute adjacent pixel differences in both axes
over the 20 patches. These centre patches gave the same statistics on
white and navy. They sample the opaque site interiors. Compare the
full images to judge edges against each paper. The brighter outlines
increase local variation. The difference in the equal pair stays
larger than the difference between the nearby values in every recipe.
The measurements are in 8-bit RGB levels and leave perceptual
legibility for the human review.

## Reproduction

Both launches used Chrome 159.0.8154.58, Node 24.22.3 and Mol* 5.13.1 in
headless WebGL2 through ANGLE/EGL on the RTX 2080 Ti at 03:00.0.
The separate launches started with empty shader caches. First capture
took 4.08–4.19 s. Subsequent captures took 0.67–0.86 s. These are
ordered observations including the PNG request. The service ran for
39.24 s with a 1.2 GiB memory peak and zero swap. The physical display,
visible Qt and human print review remain open.

The original December 18 fixture digest included environment-specific
add-on records. A clean scientific replay on December 20 recovered the
exact scalar observation while the full projected-message digest
differed. Changing the loaded MolSysMT version changed its add-on
record, and pinning both source packages still left the full historical
digest unresolved. The offline test now checks the archived producer
digest against both archived receipts and verifies the recovered science
separately. The new [illustration replay](../../devtools/benchmarks/tctim_illustration.py)
checks the complete add-on-free fixture and the new digests independently.

Both runs and the composed proofs can be checked without a GPU.
Rebuilding the current illustration requires the locked npm inputs
and the documented GPU route. [Commands and manifests](../development_data.md#december-20-tctim-illustration)
