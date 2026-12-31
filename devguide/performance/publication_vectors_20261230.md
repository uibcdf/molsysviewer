# P7 vector publication

**December 30, 2026.** Exporting one stacked TcTIM proof as
SVG, PDF, PNG and preview took 2.98 s at the median after
[bounded SVG reuse](../archive/publication_svg_reuse.md).
The same series took 4.17 s before the change. The side-by-side
series fell from 3.28 to 2.15 s. All four outputs were identical
byte for byte between revisions.

## Scientific and print checks

The [print review](../development_data.md#december-21-publication-review-at-178-mm)
provides the 2400 × 1800 molecular PNG, the vector plot and the
reference files. The driver used `PublicationSpec.compose` at
178 mm and 300 ppi. The stacked grid was 2102 × 3283 pixels
and the side-by-side grid 2102 × 874.

The SVG retained one raster with the original decoded RGBA
and the plot's 196 text elements. The nested viewBox remained
`2530 218 2206 1800`. The clip and the embedded plot matched
the recipe's rectangle. Qt PDF independently read one page
at the expected dimensions. The text selections for Thr76,
4.433, 7.040 and Beyond 8 Å were inside the plot in both
layouts. Their boxes were 5–7 pt high when stacked and 2–3 pt
side by side. Physical print review remains pending.

Both layouts matched the archived PNGs and PDFs. The stacked
SVG also matched its archived file. The side-by-side SVG and
both previews matched across the six new processes. The
preview retained a maximum dimension of 1000 pixels. The
[shared records](../development_data.md#december-30-vector-publication)
include the PDF preview hashes and text bounds.

## Performance

In `4bc32382` every call reparsed the plot and rebuilt the
raster inside the SVG. In `579fd485` the same proof reused
the 1,753,196-byte stacked SVG or the 1,753,187-byte
side-by-side SVG for the remaining three outputs.
Each run checked that the proof was collectible when released.
One larger test used a second raster as an annotation to
exercise the size bound. Both 3,465,143-byte SVGs matched
with an empty cache. The raster-only control also matched.

Three fresh processes per revision rendered both layouts.
The second process in each group reversed the layout order.
The first output was SVG in every case. The timing covers the
Python render call, including external rendering where needed.
The exports exclude preparation and diagnostic file writes.
The two groups were sequential. These are descriptive results
for multiple formats from a single proof.

| Layout and revision | Run 1, ms | Run 2, ms | Run 3, ms | Median, ms |
| --- | ---: | ---: | ---: | ---: |
| Stacked before | 4172.6 | 4185.6 | 4141.0 | 4172.6 |
| Stacked after | 2948.3 | 2980.7 | 3006.6 | 2980.7 |
| Side by side before | 3306.9 | 3283.4 | 3188.9 | 3283.4 |
| Side by side after | 2131.2 | 2180.2 | 2152.7 | 2152.7 |

| Median in ms | Stacked before | Stacked after | Side before | Side after |
| --- | ---: | ---: | ---: | ---: |
| Compose | 82.9 | 96.0 | 83.1 | 68.0 |
| First SVG | 361.1 | 387.2 | 393.6 | 382.3 |
| PDF | 1073.4 | 682.1 | 1060.2 | 731.4 |
| PNG | 1878.5 | 1496.3 | 1078.1 | 703.0 |
| Preview | 796.1 | 442.1 | 742.2 | 389.4 |
| Last three combined | 3813.0 | 2588.8 | 2904.7 | 1768.6 |

The main gain is in repeated exports. Studio constructs a
fresh proof per request. Each request still pays the first
assembly cost. The 17 focused Python checks and Ruff passed.
Nine native panel and Cycles cases were deselected. Hosted CI
remains pending.

## Replay

Verify the [shared record](../development_data.md#december-30-vector-publication)
and the manifests for `2026-12-21-publication-api`,
`2026-12-21-publication-print-review`,
`2026-12-20-tctim-illustration-egl` and
`2026-12-20-tctim-blender`. Use the [frozen providers](marked_png_20261230.md#replay)
in `MolI_dev@3.14` with Python 3.14.10, Qt PDF 6.11.2,
librsvg 2.62.4 and DejaVu Sans. Check the module, font and
executable hashes in `inputs.json`.

Use a clean checkout of `579fd485`, a new scratch directory
`W`, the verified record `R` and the pre-1.0 data root `DATA`.
Review the drivers before running them.

```bash
export W DATA PYTHONPATH="$W/provider:$W/frozen:$PWD"
export QT_QPA_PLATFORM=offscreen
python -B "$R/candidate.py.txt" x stacked side-by-side
python -B "$R/candidate.py.txt" y side-by-side stacked
python -B "$R/candidate.py.txt" z stacked side-by-side
python -B "$R/large.py.txt" fallback
```

For the original measurements use `4bc32382` and
`driver.py.txt` with runs `a`, `b` and `c` in separate scratch.
The offline verifier checks the retained records and recomputes
the medians.
