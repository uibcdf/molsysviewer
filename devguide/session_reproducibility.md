# Session reproducibility — the standing requirement

**Status:** durable requirement (not a phase). Owner: whoever touches viewer
state. Current mechanism: `view.export_state()` / `view.import_state()`, plus
the thin file helpers `view.save_state()` / `view.load_state()`; document
`version: 2` (landed Phase 6 of the scene rework). Since 2026-09-01 there is also
`view.save_session()` / `molsysviewer.load_session()`, which carry the molecular
system as well (§The session file).

---

## The promise

> A user must be able to save their session, close the viewer, and later
> reload that session on another machine (or in another kernel) and continue
> as if they had never left.

This is not a feature of one subpanel. It is a **cross-cutting invariant**: any
piece of scene state a user can create must be recoverable. If a new capability
is not serialised, the promise quietly breaks for that capability, and — because
`export_state` still returns something and `import_state` still runs — it breaks
**silently**. That is the failure mode this document exists to prevent.

## Why this needs a standing note, not just code

The promise was already broken once and nobody noticed for a long time. Before
Phase 6, `export_state` persisted `{tag, atom_indices}` per region and nothing
else — no representation, no colour, no visibility, no provenance, and nothing
of the `whole`. A saved session reloaded as bare grey regions, and no test
caught it because the round-trip *ran without error*. The audit that found it
(2026-07-10) is why Contract C exists.

The lesson: **serialisation coverage decays by default.** Every phase that adds
state adds a way for the promise to rot. So this is a checklist that outlives
any single phase.

## What "the session" is

Today the reproducible unit is the **overlay state on top of a loaded
structure** — the structure itself is not part of the document (`import_state`
requires a compatible structure already loaded). The document carries:

- annotations (structured anchors, style, visibility and broken state),
- the scene colour legend, including ordered labels, RGB colours and position,
  measurements (recipes, visibility and broken state), saved selections and
  literal shape payloads;
- user-created layers, including their provenance, visibility, kind and metadata;
- clipping sections, including their tag, point, normal and inverted side;
- **regions**: identity (`uid`, `tag`, `selection`), recipe (`provenance`,
  `mode`), ordering (`order`), visual state (`representation` incl. `inherit`,
  `preset`, `params`, `hidden`), and the region's own colour layer;
- Whole representation, preset, params, visibility, structural colour theme,
  base colour layer and optional `scene_style_name`,
- focus tags, associated region tags and style records with an optional
  `name`. The restored region owns the visual and atom membership. Copy Python
  reads these accepted settings without resolving names against a new project
  registry. Earlier state v2 records without names still load.
- the **order high-water mark**, so a region created after a reload still
  outranks the restored ones — without it, the winner in every overlap zone
  silently flips.
- per-domain tag high-water marks, so the next generated tag cannot collide
  with an imported or previously consumed tag.

Regions are restored in **topological order** (a recipe's operands, referenced
by `uid`, exist before the dependent is rebuilt). A corrupt graph (a cycle or a
missing operand) raises rather than loading half a session.

A dynamic positional region retains its query and the uniquely resolvable atom
identities for the saved frame. A moving capture obtains those identities at the
frame acknowledged by the initiating canvas. Another canvas may already have
requested the same region at a different frame. The scene barrier still detects
edits to the query, its topology or its static membership.

On a changed topology, fixed and positional region memberships, active and
named selections, atom annotations, measurement picks and atom colour maps
require unique source and destination atom identities. Semantic region
expressions can be evaluated anew. Save the full population of a centroid or
representative-atom pick and the representative chosen at creation. An
unresolved fixed member invalidates that region and dependent recipes,
including complements. A persisted broken anchor keeps its original evidence
through another JSON or MSV round trip. Omit its drawable geometry and all
cached measurement values until the user supplies valid endpoints.

Direct `import_state` and JSON `load_state` validate the complete requested
restoration on an isolated scene before publishing it to the destination. The
candidate borrows the current scientific system and receives the existing scene
context, so merge/conflict rules are checked against the actual target. A
document-validation rejection preserves existing live handles, molecular data,
undo/redo and queued scene projection. Identity counters remain monotonic.
Validation diagnostics concern the new request, not an already accepted overlap
replayed while seeding that private context. A fatal warning rejects before
publication without changing global diagnostic policy.

This is a validation boundary, not a universal rollback guarantee for an
arbitrary transport/runtime failure after a valid import. Guards:
`tests/test_state_rejection.py` and `tests/test_session_rejection.py`.

`save_state(path)` writes that same document atomically as UTF-8 JSON, and
`load_state(path)` parses it before delegating to `import_state`. The scene
document can carry the displayed frame and camera. A trajectory comparison
also carries its reference frame, camera-sync setting and the last observed
independent reference camera. Acknowledged live capture checks the reference
camera against the current comparison revision and frame on the initiating
canvas. Earlier work files with one camera seed the reference from the saved
primary viewpoint. The molecular system and undo history remain outside the
JSON file.

## The session file

`view.save_session(path)` writes the scene **and the system it was built on**;
`molsysviewer.load_session(path)` reopens it with nothing loaded first. That is
the whole difference, and the reason the format exists: a state document cannot
keep the promise at the top of this file on its own, because reopening one
requires the user to already have the right structure and to know which one it
was.

The file is a zip holding three members:

| member | what it is |
| --- | --- |
| `manifest.json` | format, version, and what structure is inside |
| `state.json` | the `export_state` document, unchanged |
| `structure.h5msm` | the molecular system, in MolSysMT's own form |

Required members are unique regular archive files; manifest and state headers
must be JSON objects with a supported format/version. A declared structure
member is a portable relative archive key, including safe nested names. The
loader streams that exact member into its own fixed temporary file before
calling the scientific reader. An archive name never selects an external file.
Invalid or ambiguous required members are rejected before changing an existing
destination View. These rules do not promise a universal archive-size or memory
bound; the scientific/source correspondence checks still apply.

### Preserving the displayed chemical state

Sessions that project the MolSys reference state retain manifest version 1.
An explicit `chemical_state` index is stored as `chemical_state_index` in
manifest version 2. The reader validates the integer and its availability in
the recovered H5MSM system before replacing a destination. Readers limited to
version 1 reject the newer container before presenting it. The embedded MolSys
retains all of its original state records, reference and frame assignments.
Scene-only state imports keep the destination's projection.

Full session replacement clears a prior Movie when the file has no
recipe. An absent camera supersedes any queued navigation and clears the
cached snapshot. Older untitled sessions recover as `Untitled`. Validate
the incoming scene before changing an existing destination.

MSV carries a bound v2 Movie and warns about omitted v1 keyframes before
writing. MSVP stores each editable v1 recipe in a separately declared,
checksummed [project member](view_and_viewer_work_plan.md#project-members).
The reader validates it with the direct v1 importer and refuses conflicting
v1 and v2 declarations. Migration to v2 remains explicit. A v1 recipe is
editable even when incomplete and makes no source-binding claim.

### Nullable atom labels

State v2 distinguishes an absent atom name or element from a declared
string. The topology fingerprint uses identity schema 3 for affected
systems, including genuine labels spelling `nan`, `None` or `<NA>`.
Ordinary complete systems keep their schema 2 fingerprints and source
bindings. Cross-system matching still requires a unique chain, group
ID, group name and atom name. Atom type contributes to the ordered
topology check. A type change alone leaves the four-field matching
rule intact.

An older standalone state has no original system to settle ambiguous
text. During remapping, refuse an ambiguous old name. A legacy MSV
provides the system. Before upgrading in memory, recompute the old
identity and source binding on that exact system and verify the
manifest, state, source map and any Movie baseline. A mismatch or
missing required binding stops the upgrade. The reader keeps the
original file intact. Project provider envelopes retain their own
independent input check. An unmatched provider record stays opaque.
See [the recovery checks](archive/nullable_atom_identity.md).

### Preserving loaded source occurrences

State v2 carries an additive `sources` extension (version 1): source occurrence
IDs, labels/origin descriptions, compact atom/structure runs and generated-region
UID links. A region rename or deletion does not redefine its scientific source.
Copy and extraction retain surviving IDs and remap both axes, including repeated
frame selections. Scene merge remaps links and records `parent_source_id` when a
source occurrence repeats.

A cached, chunked content fingerprint binds these records to the ordered
topology, coordinates, time and box. Scene import keeps the destination inventory
when the binding differs or the extension is absent; overlay-only import with
`clear_first=False` also keeps it. A session binding mismatch raises before an
existing destination is replaced. This verifies correspondence of saved content,
not the claimed original file's authenticity. Original files are not required.
The topological scene fingerprint is unchanged by this separate source check.

Sessions use the public MolSysMT H5MSM writer without overriding its default
schema, preserving array precision and named analyses. The source-qualified
provider `aee7aa65` writes H5MSM 1.0 by default; the earlier default-0.5 route
remains separately covered. Both schemas are accepted with a supporting
provider. The session manifest version is independent of the embedded molecular
schema. This source receiving is not clean installed-pair qualification.
The legacy route requests double precision so
coordinate edits survive a source-binding round trip. That legacy route is
inspected but is not separately installed-provider qualified in this slice.
Guard: `tests/test_source_records.py`; local evidence and qualification limits:
`source_records_20261003.json`.

Native molecular edits require explicit View synchronization before saving.
When public coordinate setters already invalidate only the affected scientific
coverage, `apply_system_edit(..., interactions_policy="preserve")` can retain
that invalidation while refreshing the source binding and scene projection.
Its ordinary default remains conservative invalidation. The source-qualified
default-1.0 writer preserves mechanics, including unresolved requests, partial
charges and quantity units. The earlier default-0.5 writer refuses those
unrepresentable data and preserves an existing destination instead of silently
discarding the domain. The [1.0 source receipt](molsysmt_h5msm10_receiving_20261110.json),
[default-transition receipt](h5msm_default_receiving_20261111.json) and
`tests/test_session_h5msm_migration.py` distinguish these scopes. A future
provider-default transition or a session-format override requires new receiving.

### Preserving scientific interaction analyses

Named `view.molsys.interactions` results are saved through the public MolSysMT
writer in its default schema. Their numeric arrays are not duplicated in `state.json`
or visual undo. An optional `interaction_analyses` manifest section, version 1,
records each analysis name and a content signature. Restoration checks the
complete collection and every signature before touching a destination view.
It then replaces that view's system and scene; it never merges the session
system with one already loaded. Earlier sessions without this section retain
their existing loading path.

The signature covers roles, sparse occurrences, measures and units, coverage,
images, source maps, method, parameters and calculation-time software versions.
It verifies saved data, not the claimed molecular origin. Independent import
still requires an explicit alignment declaration. Full native loading preserves
immutable scientific snapshots, including evaluated coverage order. Tests live
in `tests/test_interactions_api.py`. Visual references now round-trip independently,
including filters, style, layers, visibility and a scientific content signature,
guarded by `tests/test_interactions_scene.py`. State documents carry the additive
`interaction_state_version: 1` extension; scientific data stay outside undo.

**Why `.h5msm` and not `.bcif`.** MolSysMT writes `.pdb` and `.h5msm` from a
`MolSys`, and not `.bcif` — the usual preference for binary CIF over PDB is about
*reading* what a user supplies, and does not apply to what we write here. Of the
two available, `.pdb` collapses chains, misassigns waters, and carries one
structure where a trajectory has thousands. Measured: `.h5msm` round-trips 62
atoms across 5,000 structures, in 0.17 s out and 0.15 s back.

**The property the format depends on.** A structure that survived the round trip
in every respect *except* the fields the topological fingerprint is taken over
would produce a session that warns, on reopening, that its own structure is not
the one its own state was written for. That the fingerprint survives is
measured, and guarded by
`test_the_reopened_session_does_not_warn_about_its_own_structure`.

**The manifest repeats the structure's identity** from the state document on
purpose, so a reader — a person, a tool, a future migration — can tell what is in
the file without parsing the scene.

**Session size advisory.** Python warns before writing and Studio displays
the same advisory when MSV is selected. The threshold is 256 MiB of estimated
uncompressed float64 coordinates, computed as atoms × structures × 24 bytes.
This threshold measures the saved system independently of the configurable
float32 transport budget. Compression, topology, named analyses and the scene
also affect archive size. The session still saves every loaded structure.
[Measured demo sessions](pre_1_0_expansion_work_plan.md#first-block-evidence)

## The rule for every future change

**When you add state a user can create or change, you extend the document in
the same change, or you have broken reproducibility.** Concretely, ask of any
new capability:

1. Can a user produce this state from the API or the GUI? If yes, it must
   round-trip.
2. Does `export_state` capture it, and `import_state` restore it *exactly* —
   including precedence/ordering, not just presence?
3. Is there a **round-trip test** that fails if the field is dropped? A test
   that asserts "the region exists after import" is not enough; assert the
   *content* — the winning colour in an overlap, the restored order, the
   provenance — and confirm by mutation that removing the serialisation fails
   it. (This is exactly how the silent 2026 breakage would have been caught.)

## Known gaps and open questions (keep this list honest)

- ~~**The structure is not in the document.**~~ **Closed 2026-09-01 (#38).** It
  still is not, and now that is a property of `save_state` rather than a gap:
  the open product question was answered by adding a second unit rather than by
  growing the first. See §The session file. A *state* document remains the
  overlay applied onto a structure the caller has already loaded.
- **No v1 reader.** v2 is the only accepted version by design (no external users
  yet). The moment there *are* saved sessions in the wild, a version-migration
  policy becomes a real obligation, not an optional one.

  *Re-read 2026-08-06: still true, but the premise moved. MolSysMT is now an
  external adopter, so "no external users" is no longer the blanket fact it was.
  What they consume is the HTML export — a history replayed into a page — and not
  a saved session, so no v2 document is in anyone's hands yet. The condition has
  not fired; it is now one adopter away from firing.*
- **History / undo** (Phase 8, Contract H): the command history is
  session-scoped and deliberately **not** serialised. If a user ever expects
  undo to survive a reload, that is a separate, larger decision — flagged here so
  it is a choice, not an accident. In memory, checkpoints are deterministic
  compact JSON bytes rather than duplicated Python object graphs. The store is
  bounded by both 25 entries and 64 MiB across undo and redo; crossing the byte
  budget discards the oldest checkpoints with a `RuntimeWarning`, never the
  current scene or the newest available checkpoint.
- **Terminology.** "State" (a snapshot you can reload) and "history" (the
  sequence of commands, for undo and for reproducible replay/export to HTML) are
  different mechanisms that both bear on reproducibility. They must not be
  conflated: a snapshot restores *where you are*; a history replays *how you got
  there*. Both exist; keep their contracts distinct.

## Future proposal: a command history that compacts itself

Phase 8's undo/redo is **snapshot-based**: each mutating operation stores a full
`export_state` snapshot in compact JSON form, and undo restores the previous
one. This is guaranteed-correct and bounded, but it discards *how* the user got
there — the sequence of commands — and large changing snapshots consume the
byte budget faster than ordinary scene edits.

A **command-based** history (each operation records its forward command and its
inverse) would instead preserve the narrative: the exact steps taken, replayable
and exportable as a reproducible script. The reason it was not chosen is the cost
of maintaining a correct inverse for every operation, and of a log that
accumulates do/undo churn (create then delete, colour then recolour) that a naive
implementation never cleans up.

That objection weakens if a language model is in the loop. A command log could be
**periodically compacted by an LLM**: collapsing an operation and its later
inverse, merging a sequence of small edits into one intent, and rewriting the log
into the *minimal* command sequence that reaches the same state — turning a noisy
interaction trace into a clean, human-readable, reproducible protocol. That is a
genuinely new capability (a session that documents itself as a tidy script), and
it belongs to the same family as this document: mechanisms that make a session
reproducible. Proposed for the future; not built. If pursued, it would sit
alongside — not replace — the snapshot state, since a self-documenting *history*
and a reloadable *snapshot* answer different questions (§Terminology).

*Note (2026-07-31):* the runtime envelope makes this proposal materially
cheaper without having been designed for it. Every message now carries
`messageId`, `correlationId`, `action` and a `direction`, and
`WidgetRuntimeRouter` already establishes the invariant a command log needs:
**one `command` message → one public-API mutation → one history checkpoint**,
with duplicates rejected rather than replayed. The raw material for a command
log is therefore already on the wire and already deduplicated; what is still
missing is only the *inverse* of each operation, which was always the expensive
half of the objection above. This does not reopen the decision — Phase 8 stays
snapshot-based — but a future attempt starts from a much better position than
this section assumed. The router's command record is a bounded LRU for
deduplication and is explicitly **not** a history: do not grow it into one
without deciding the questions in this section first.

## Where the mechanism lives

- `molsysviewer/viewer/state.py` — `export_state` / `import_state`, `STATE_VERSION`.
- `molsysviewer/session.py` — `save_session` / `load_session`, `SESSION_VERSION`.
- `tests/test_session_bundle.py` — the session round-trip, the trajectory, the
  refusals and the fingerprint guard.
- `tests/test_state_structure_identity.py` — re-resolution onto a different
  system; `tests/test_state_view_state.py` — the vantage point;
  `tests/test_state_focus_overlays.py` — focus overlays as state.
- `tests/test_state_v2.py` — the round-trip, overlap-winner, high-water-mark,
  topological-order, transient-filter and whole-restore tests.
- `scene_contracts.md` §C — the normative contract this implements.
