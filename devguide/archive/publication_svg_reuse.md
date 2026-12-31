---
summary: Reuse the prepared SVG across exports of one publication proof
issue: MolI/molsysviewer#435
status: resolved
opened: 2026-12-30
closed: 2026-12-30
verification: measured
area: [export, figures, performance]
guard: tests/test_publication_proof.py::test_vector_proof_reuses_only_its_own_bounded_svg
normative:
blocked_by: []
supersedes: []
---

# Resolved publication SVG reuse

The [P7 study](../performance/publication_vectors_20261230.md)
measured the same TcTIM proof rendered as SVG, PDF, PNG and
preview. Each call rebuilt the embedded molecular PNG and
reparsed the plot. The last three assemblies took 1.08 s
at the median for the stacked figure.

Commit `579fd485` lets the [immutable proof](../../molsysviewer/_private/publication.py)
retain its own serialized SVG when it has a vector layer and
the result fits in 2 MiB. The cache starts empty. The first
render still performs validation and serialization. Subsequent
formats reuse those bytes. The cache follows the proof's
lifetime and stays outside equality and the public recipe.
Large and raster-only proofs follow the original assembly path.
Retire this reuse if the layer inputs become mutable or if the
same proof can produce different SVG content.

The [guard](../../tests/test_publication_proof.py)
checks repeated use, distinct plot content, a size limit below
the actual SVG and stable recipe information. The replay
compares the four outputs across revisions and verifies proof
release. The large control renders a 3,465,143-byte SVG twice
with an empty cache. The stacked sequence fell from 4.17 s
to 2.98 s at the median.
