---
summary: Missing atom names and elements became strings or invented labels in portable molecular data.
issue: MolI/molsysviewer#423
status: resolved
opened: 2026-12-27
closed: 2026-12-27
severity: high
verification: reproduced
area: [export, topology, picking]
guard: tests/test_html_scene_sidecar.py::test_missing_atom_labels_survive_portable_export_and_index_selection
normative:
blocked_by: []
supersedes: []
---

# Missing names and elements in exported systems

MolSysSketcher reported [#423](https://git.uibcdf.org/MolI/molsysviewer/issues/423)
against `8d3bba53`. Reproduced before the fix using its
[verified three-structure reference](https://git.uibcdf.org/MolI/molsyssketcher/src/commit/45a687f3fe7f656c0749707b4bd934690737d5b1/devguide/SYSTEMS_PROFILE.md#inspect-the-saved-analyses-locally).
The SHA-256 of `temporal-presence.h5msm` was
`4659cbaaf14829d37fde9b55c5ccd725679dbae9f16b3550b465f399e3be7a6c`.
Both text columns contained three strings spelling `nan`. The portable
encoder converted a missing scalar to text before distinguishing it
from a label. Another input with explicit nulls acquired generated
names. Both cases failed the new guard.

The shared topology reader now preserves nulls before either encoder
processes text. Only the [Mol* table builder](../../molsysviewer/js/src/plugin/structure.ts)
supplies rendering defaults. See the [payload contract](../../docs/content/developer/protocol_and_payloads.md#molsys-payload-schema-python-js)
for index and label semantics. An old export alone cannot tell which
strings were originally missing. Re-export the system with a matching
runtime. [#424](https://git.uibcdf.org/MolI/molsysviewer/issues/424)
tracks the separate state identity comparison.

On Linux with Python 3.14.10, MolSysMT `865997f7` and Chrome 159,
the original sidecar had three nulls per column. In the browser
the three structures, visited in order 0, 2, 1, rendered with names
`A1`, `A2`, `A3` and elements `X`. Source picks 0 and 2 returned
their own indices without supplying synthetic names or elements.

The [Python guard](../../tests/test_html_scene_sidecar.py) also compares
the sidecar with the live array metadata for a three-atom extraction
from dialanine with all missing or mixed values, including the literal
`"nan"` and a blank. The [array browser check](../../molsysviewer/js/tests/e2e/array-native-load.e2e.ts)
compares both topology encodings with the resulting Mol* columns.
The [source index check](../../molsysviewer/js/tests/e2e/source-atom-indices.e2e.ts)
checks the picked name separately from a missing name across Mol*
reordering, three frames and MSV reopening.
