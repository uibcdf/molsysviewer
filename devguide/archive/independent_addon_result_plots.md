---
summary: Floating add-on plots select independent saved results by key.
issue: MolI/molsysviewer#362
status: resolved
opened: 2026-11-24
closed: 2026-11-28
verification: reproduced
area: [addons, results, plots]
guard: tests/test_result_plots.py::test_live_independent_result_plot
normative: docs/content/developer/addons.md#floating-plots-for-independent-results
blocked_by: []
supersedes: []
---

# Independent add-on result plots

`cdc5ee558e928137f1d15a759482626a277225fd` adds the experimental
`view.addons.manager.result_plots` service. A point carries its opaque result
key independently of its plotted value. The provider decides what to show
for the selected result, including the saved status when geometry is absent.

The live host guard uses pointer and keyboard input and checks all three
original keys. The independent PharmacophoreMT `floating_saved_ranking`
check opens two distinct saved poses with tied scores and inspects the third
saved result with unavailable geometry. Closing or replacing the floating
card preserves the source scene and the presented pose. The
[receiving record](../checkpoints.md#pharmacophoremt-exact-source-receiving)
identifies the exact paired sources and the original browser receipt.
