---
summary: Add-ons place points on a work plane and identify individual site glyphs.
issue: MolI/molsysviewer#366
status: resolved
opened: 2026-11-25
closed: 2026-11-28
verification: reproduced
area: [addons, picking, placement]
guard: tests/test_point_placement.py::test_live_point_placement
normative: docs/content/developer/addons.md#placing-a-point-on-a-work-plane
blocked_by: []
supersedes: []
---

# Add-on site placement and picking

`8fbb17ebf67e2bb714e8d75b2f965af0cd999f15` adds experimental work-plane
placement. The live host guard checks the requested plane, units, canvas and
structure, one-shot confirmation, and cancellation and endpoint retirement.
`65233aa3515f57fa6cebcc07036ab70ab8d9d2cd` adds per-glyph identity. The
[live picking guard](../../tests/test_site_picks.py) verifies the exact keys
in both canvases. The Python cases reject retired renderers and retain the
keys when a shape is reconstructed from a session.

PharmacophoreMT `60d1e01f0543917ecfc677f53112341245a70330` drives the
empty notebook canvas from the actual add-on panel and the loaded popup
from its bound Python API. It commits native sphere and cylinder sites,
preserves source coordinates and discards cancelled or stale drafts.
Its panel also receives both distinct site keys from one batch and follows
the repeated pick in the popup. The
[receiving record](../checkpoints.md#pharmacophoremt-exact-source-receiving)
identifies the exact source pair, the original receipts and the scope of
the visible Qt control.
