# TcTIM synthetic contact persistence

December 18, 2026 · MolSysViewer `126bd2b3` · Phase 2

## What the two percentages mean

Open `preview.png` in the [shared comparison](../development_data.md#december-18-tctim-persistence).
The [controlled fixture](../../devtools/benchmarks/tctim_interface_fixture.py)
repeats the first 1TCD structure four times. Its frame IDs, contacts,
distances and weights are **synthetic**. The saved interaction analysis
also carries that flag. These numbers describe how the viewer handles
coverage. They cannot establish a physical contact between the lysines.
Use the [separate measurement](tctim_plot_20261218.md) for the actual
single-frame interface.

| Source frame | Filter | Evaluated | Occurrences for LYS 4 A and B | Input weight | Contribution |
| --- | --- | --- | --- | ---: | --- |
| 4 | Included | Yes | 3 | 2 | One present frame |
| 9 | Included | Yes | 0 | 1 | One absent frame |
| 18 | Included | No | Unknown | 50 | Omitted from both denominators |
| 25 | Excluded | Yes | Outside query | 100 | Excluded throughout |

Counting each evaluated frame once gives **1/2**. With the specified
weights this becomes **2/3**. Only one of the two frames contains the
contact. Two records involve atoms 0 and 1912 (A N and B N) and one
involves atoms 1 and 1912 (A CA and B N). The independent distance axis
uses the stored values 0.30, 0.31 and 0.35 nm. An intra-chain record
at 0.40 nm remains in the analysis and stays out of the pair plot.
Indices are zero-based.

The two ticks per row show sensitivity to the missing result. If 18
were evaluated and absent, the fractions would be 1/3 and 2/53.
If present they would be 2/3 and 52/53. These are two discrete outcomes
under a fixed filter. Neither a sampling distribution nor a confidence
interval can be inferred from this control. The large weight of 18
makes an accidental zero particularly easy to detect.

## Recovery and limits

The [producer and reader](../../devtools/benchmarks/tctim_persistence.py)
use the current `contact_persistence` query, relation participants
and occurrence measurements. The existing figure bundle transports
the unrounded observation. Recovery checks atom and coordinate hashes,
original frames, evaluation, filter, units, analysis and query revisions,
weights and counts. It regenerates the SVG, PDF and 3,600 × 2,400 RGB
pixels at 300 ppi. The [tests](../../tests/test_tctim_persistence_figure.py)
reject a changed filter and a missing count replaced by zero. A separate
[PDFium reader](../../devtools/benchmarks/tctim_persistence_pdf.py)
checks the 12 × 8 inch page, selectable labels, both dot positions,
all four ticks and three distance marks.

On Ixtlilton with two CPU cores, composition took 4.911 s and recovery
4.504 s after imports. Repeating from the isolated inputs took 4.660
and 4.245 s. Both runs produced identical observations, pixels, SVG, PDF
and preview. The inner processes verified 649 MolSysViewer modules for
composition and recovery and 1,246 and 1,205 MolSysMT modules respectively.
The PDF reader verified 645 and 586. The measured 1TCD relocation
test separately passed with Qt offscreen after the restricted environment
denied Chromium's sandbox host a shutdown call.

This is a fixed chart and replay exercise. Quantifying uncertainty
for an actual trajectory requires a scientific provider, an appropriate
sampling model and units. Linked panel editing, physical display review
and hosted CI remain open.
