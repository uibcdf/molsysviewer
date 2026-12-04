# Guidelines for AI agents working in `devguide/`

This file refines the repository root `AGENTS.md` for this directory among local
rules; the mandatory common suite layer remains above both within its scope.

## Read the current guide. Read the history only for a stated reason

`devguide/` holds two kinds of document, and only one of them is ordinary reading.

**Current** — the contracts, the engineering rules, the reporting protocol, the plans in
flight, the performance baselines and the direction documents. When someone asks you to
read the devguide, this is what they are asking for.

**History** — [`archive/`](archive/README.md) and [`audits/`](audits/README.md):
completed implementation plans, resolved defect reports and closed investigations. They
are evidence, not instructions. **Do not read them to find out what the project does**,
because by definition they record what it did. Whatever survived from them is already in
the contracts, and the contracts are what the code obeys.

Each of the two carries an index, and reading the index is the whole of the required
reading:

- [`archive/README.md`](archive/README.md) — one line per archived document, saying what
  it delivered or resolved.
- [`audits/README.md`](audits/README.md) — the closed investigations retained as evidence
  for current contracts and guards.

Together they cost 61 lines. The documents they index cost 6,583, which is 23 % of this
directory, for conclusions that have already moved somewhere normative.

### What counts as a reason to open one

A reason is a specific question that only that document can answer, and it is named
before the file is opened. Four recur:

- **a current document points there for its rationale.** The contracts do this on
  purpose, so that a rule is not obliged to carry its own history.
- **a decision is being reopened**, and what it cost to take — the measurements, the
  paths refuted — is in the archive rather than in the rule it produced.
- **a claim needs its evidence**: a benchmark, a mutation ledger, a version checked on a
  date.
- **a defect looks familiar**, and the archived report says whether it is the same one
  and what closed it.

"To be thorough" is not a reason, and neither is "to understand the project". If a fact
about current behaviour exists only in the archive, the contract that should hold it is
incomplete — report that instead of absorbing the archive.

### The corollary that keeps this rule honest

**A document is archived and indexed in the same change.** An index that does not list
everything turns this rule into a silent omission: a reader who trusts it concludes there
is nothing else, and the unlisted document becomes unreachable rather than merely unread.

`reporting_protocol.md` already requires archiving over deleting. Indexing is the other
half of it, and leaving the two to agree by good intentions is the drift pattern this
whole directory is built against.

## Deferred is not historical

`pending_bugs/post_1.0/` and `pending_proposals/post_1.0/` are **not** covered by the
exemption above. Deferral is a scope decision about work that has not happened, so those
documents describe intent that still stands. Their queue READMEs are generated from front
matter by `python devtools/devguide_index.py`; whether an entry itself needs reading
depends on the work at hand, not on a blanket rule.

## Writing in this directory

When recording a reusable input kept outside Git, update the [development
data inventory](development_data.md) and its SHA-256 manifest with the exact
revision and path. Keep retained run receipts in shared data or version them
in Forgejo when they belong with the maintained record.

Board reconciliation must acquire the complete paginated issue inventory before
declaring a record's issue missing. Deliberately capped exploration is not an
exhaustive audit; retain partial/acquisition failure status instead of treating
it as absence or deleting a valid record. Shared review is tracked in
uibcdf/molsyssuite#171 and uibcdf/moli#85; that notice is not central adoption.

`README.md` §Maintenance rules is normative for anything added here: say "done" where a
scan will hit it, keep a closed item to one line, and write the sentence rather than the
bullet list when the bullets carry one idea each.

The common MolSysSuite layer required by the root `AGENTS.md` retains precedence;
this file refines only local rules within its directory.

Read `../AGENTS.md`, `reporting_protocol.md` and
[the common instruction policy](../MOLSYSSUITE_GUIDE.md#durable-working-instructions).
