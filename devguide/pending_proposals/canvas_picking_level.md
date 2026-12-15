---
summary: Verify atom, group, chain and entity picking in Studio and the canvas menu.
issue: uibcdf/molsysviewer#45
status: active
opened: 2026-07-30
closed:
verification: measured
area: [interaction]
guard: tests/test_session_bundle.py::test_picking_is_per_view_and_reopens_with_the_molecular_work_file
normative: devguide/interaction_targets_and_selection.md
blocked_by: []
supersedes: []
---

# Canvas picking levels

**Implemented in source on December 14, 2026.** [Forgejo #6](https://git.uibcdf.org/MolI/molsysviewer/issues/6)
tracks the imported proposal. The four requested levels are available in the
same menu and in Studio. The tracker remains open. The
[interaction contract](../interaction_targets_and_selection.md#canvas-picking)
owns selection semantics. [Studio](../../docs/content/user/viewer/studio.md#choosing-the-canvas-picking-level)
has a runnable example.

## Why the hierarchy comes from the loaded system

MolSysViewer 0.26.0 already supported Group and Atom. The original proposal
suggested changing the interactivity manager's granularity. A single native
setting cannot express which atoms MolSysMT left unassigned, or recover the
original entity index from a display ID. Mol* also partitions structures
into units. Its entity expansion uses the model and the rendered entity ID.

I checked the installed npm package **5.13.1** against the corresponding
upstream tag `v5.13.1` at `a4e9cc79` in `src/mol-model/loci.ts`,
`src/mol-model/structure/structure/element/loci.ts` and
`src/mol-plugin-state/manager/interactivity.ts`. The separate Mol*
checkout was on `master` at `3e4c9b42`. The builds used the installed package.

## What the controls establish

On Linux with Python 3.14, the
[session check](../../tests/test_session_bundle.py) changes the level in
one view while another keeps its default. A two-atom selection survives
saving and reopening. A session without the field returns to Group.
[Serializer checks](../../tests/loaders/test_json_molsys.py) compare both
transports against the MolSysMT entity assignments, including missing ones.

In Chrome 159, the [hierarchy case](../../molsysviewer/js/tests/e2e/hierarchy-interaction.e2e.ts)
opens the menu by right click and chooses the requested level by keyboard.
It clicks a protein atom in the bundled 1TCD structure. The observed chain
had 1,906 atoms. Entity selected both monomers, 3,818 atoms, excluding
165 water atoms. The test derives expected membership for the actual hit
from the original MolSysMT columns. It compares the event, native selection
and recovered MSV, so either monomer is a valid first hit.

The control also exposed an existing discrepancy. Requesting atoms
`[0, 1]` selected exactly those indices in the controller, but the Mol*
selection manager contained `[0, 1, 2, 3, 4, 5, 6, 7, 8]`. The default
residue expansion ran again during highlighting. Applying the resolved
union once with granularity disabled leaves exactly `[0, 1]` marked
under both new levels.

The [unit cases](../../molsysviewer/js/tests/unit/active-selection.test.ts)
cover reordered atoms, missing and ambiguous membership, legacy payloads
and Shift toggling. The [comparison case](../../molsysviewer/js/tests/e2e/trajectory-comparison.e2e.ts)
uses the Studio keyboard control in a popup, checks propagation to the
widget and restores the level in a fresh widget from the saved session.
These checks cover development sources. Installed release qualification
and human Qt/GPU review remain separate.
