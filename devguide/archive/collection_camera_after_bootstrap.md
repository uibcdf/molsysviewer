---
summary: Restore both camera radii after the collection frame is ready
issue: MolI/molsysviewer#436
status: resolved
opened: 2026-12-31
closed: 2026-12-31
severity: medium
verification: reproduced
area: [collection, camera, recovery]
guard: tests/test_viewer_collection.py::test_collection_lifetime_in_jupyterlab
normative:
blocked_by: []
supersedes: []
---

# Restore both camera radii after the collection frame is ready

A saved camera applied before binary delivery lost its radius to the initial fit. Waiting for the frame fixed the explicit pose. The reset command still clamped the automatic pose to the new frame bounds. Commit `78a1a98e` applies the saved state directly between two completed draws. Thirty MSVP recoveries matched camera, coordinates, selection and pixels. The lifetime guard checks both radii at the first accepted draw.

The [December 31 study](../performance/movie_recovery_20261231.md)
records the inputs, timing, observed state and repeat procedure.
