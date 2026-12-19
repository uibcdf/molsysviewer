# 181L illustration on white and navy

December 19, 2026 · MolSysViewer `c6ac6d79` · Phase 2

Open the [shared comparison](../development_data.md#december-19-181l-illustration).
In `gallery.html` start with pair 1 on white, then pair 5 over navy.
In `outlines.html` compare pairs 1 and 2 on their respective papers.
Use the same camera and density on both sides, swap sides and reveal
names after identifying the mouths, the ligand and the projected marker.
The pages work offline. They record no preferences.

## What the comparison suggests

For a dark background I would take the **light outline on opaque objects**
to the next trial. I could follow the benzene ring and the lining more
easily. With outlines on everything the red water oxygens gained very
bright rims. Dropping the transparent contours reduced this distraction
and also removed the bright border of the channel wall. A reader trying
to trace the whole wall may prefer the other case.

On white, outlining all surfaces in dark ink sharpened the wall but also
emphasized the water. The original selective treatment preserved more
shading in the protein. Keep both for review. This trial qualifies
neither a general preset nor an automatic switch by background. All
colours are specific to the frozen [181L selective recipe](181l_gallery_20261218.md).
The copies of its MSV recover that scene. The print treatment is recorded
in each panel's native observation and is applied by the benchmark.

## A separate correction for Asp10 O

In the detail, the original diagonal leader crossed the edge of F HOH
230 O (source atom 1360). The projection of A Asp10 O (82) is correct.
All five picks returned the water at its own centre and none returned
the clipped oxygen at its projected centre. The centres are 15.60
logical pixels apart. The water centre is just 2.86 pixels from the
original line. A close look at `leader.png` shows the ambiguity.

All style pairs retain the same labels and leaders. Only the additional
`routed/` figure uses the new bend. Its first segment leaves Asp10 O
horizontally before turning up to the existing elbow. It preserves the
anchor, the word **projected**, both mouths, all text positions and the
molecular pixels of `pearl_opaque/`. At the sampled right edge of the
water, the original leader was opaque red and the new sheet recovers
the water's alpha of 153 at both densities. The
[PDF reader](../../devtools/benchmarks/rendering_181l_pdf.py) requires
zero molecular alpha along the new path inside a seven-unit-wide
corridor. The label boxes also remain clear. This fixes one layout.
General collision-aware placement remains open.

## Experimental controls

Mol* 5.13.1's illustrative representation preset replaces the structure
with spacefill. To hold representation and membership fixed, the
[probe](../../molsysviewer/js/tests/perf/wall-illustration.ts) changes
only native canvas settings on a disposable controller. It records the
image renderer and outline uniforms during the last SSGI step. Reading
the screenshot helper's pass getter at that point would reset options,
so the probe retains the pass reference before tracing. All changes
are restored in a finally block.

The installed `mol-canvas3d/passes/illumination.js` defaults
`ignoreOutline` to true. The corresponding source at tag `v5.13.1`
(`a4e9cc794`) confirms that the composition pass also checks this flag.
The separate checkout on `master` at `3e4c9b428` supplied no build input.
Only the measurement reads internal render state. There is no runtime
patch, new Python option or Studio control.

| Trial | Ambient / directional | Outline during tracing | Surfaces |
| --- | --- | --- | --- |
| Previous selective | 0.40 / 0.60 | Off | None |
| ignored | 0.40 / 0.60 | Requested and ignored | None |
| fill | 0.80 / 0.20 | Off | None |
| ink | 0.40 / 0.60 | Dark | All |
| combined | 0.80 / 0.20 | Dark | All |
| opaque | 0.80 / 0.20 | Dark | Opaque |
| pearl | 0.80 / 0.20 | Light | All |
| pearl_opaque | 0.80 / 0.20 | Light | Opaque |

The ignored case matched both original native hashes at 300 ppi.
Use `#24364B` or `#E4ECF6`, a threshold of 0.33 and scale 2 or 3
at 300 or 600 ppi. At pixel ratio 1 the native radii are 1 and 2
pixels. Keep both resolutions in review as rasterization still changes
line appearance. All cases retained SMAA, 64 SSGI iterations, denoising
and sample level 4. The two main cameras, ten clip uniforms, frame,
coordinates, atom order, OpenCASTp observation and 53 lining assignments
were fixed. All 14 sets of projected sites, live pick results and
theme assignments matched the selective control. The verified original
PNG of camera A returned after every trial.

## Local edge measurements

The [reader](../../devtools/benchmarks/rendering_181l_illustration_review.py)
reduces each native layer to 800 × 600 with Lanczos before compositing
over white or `#101824` and computing [greyscale](181l_gallery_20261218.md#four-independent-checks).
The table reports mean gradient magnitude in grey code levels per
preview pixel, before labels. The fixed masks combine discs of radius
eight pixels around C5 and C6 of benzene, four visible lining centres
or the water centres meeting the same five-pick criterion. The silhouette
band uses the difference of 5 × 5 dilation and erosion of the selective
alpha mask at 16/255. These neighbourhoods include nearby features.
A larger gradient can result from an unwanted rim. The measurement
alone cannot establish legibility.

| Detail on navy | Benzene | Lining | Water | Silhouette |
| --- | ---: | ---: | ---: | ---: |
| Selective, 300 ppi | 13.1 | 13.2 | 6.0 | 11.9 |
| Light, all, 300 ppi | 29.8 | 34.8 | 36.6 | 48.3 |
| Light, opaque, 300 ppi | 29.8 | 34.9 | 9.5 | 35.9 |
| Selective, 600 ppi | 14.0 | 13.9 | 6.0 | 12.1 |
| Light, all, 600 ppi | 28.4 | 31.1 | 31.1 | 42.0 |
| Light, opaque, 600 ppi | 28.4 | 31.1 | 9.0 | 31.7 |

## Reproduction and cost

On Ixtlilton, headless Chrome and EGL on the RTX 2080 Ti reproduced
all 22 molecular layers from empty per-case shader caches. The first A
includes compilation. Times are single observations in milliseconds.
The three diagnostic cases only ran at 300 ppi. Peak tracked WebGL
allocation was 2.18 GiB there and 6.34 GiB with 600 ppi passes.

| Trial | A 300 | A 600 | B 300 | B 600 |
| --- | ---: | ---: | ---: | ---: |
| ignored | 6207 | — | 1268 | — |
| fill | 5914 | — | 1258 | — |
| ink | 6324 | — | 1276 | — |
| combined | 6705 | 4352 | 1287 | 4619 |
| opaque | 6557 | 4474 | 1232 | 4678 |
| pearl | 6721 | 4314 | 1249 | 4704 |
| pearl_opaque | 6467 | 4383 | 1241 | 4676 |

The first pilot reused the A filename for the restoration. Separate
filenames and SHA-256 checks now protect both captures. One early
600 ppi bundle process received SIGTERM during packaging. The cause
was undetermined. Only complete runs with the existing resource limits
are retained. The [regressions](../../tests/test_181l_illustration.py)
check the scientific records, reject changed clipping, outline settings
or an active negative control and reconstruct the galleries. The final
comparison verified 649 MolSysViewer and 1,218 MolSysMT imports.
PDFium recovered all ten pages. The routed proof retained molecular
alpha outside the vector marks with maximum RGB differences of zero
on white and one level on navy. Physical viewing, reader tasks and
hosted CI remain open.
