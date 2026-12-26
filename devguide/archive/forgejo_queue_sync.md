---
summary: The queue checker reads the complete Forgejo inventory and translates GitHub identities before comparing labels.
issue: MolI/molsysviewer#406
status: resolved
opened: 2026-12-26
closed: 2026-12-26
severity: medium
verification: reproduced
area: [tooling, reporting]
guard: tests/test_devguide_issue.py
normative:
blocked_by: []
supersedes: []
---

# Forgejo queue reconciliation · resolved

[Forgejo #406](https://git.uibcdf.org/MolI/molsysviewer/issues/406) · [Development plan](../pre_1_0_consolidation_plan.md)

## What
Run `python devtools/devguide_issue.py sync --check` on `0dd6fac9` with gh 2.46.0. It fails on the unsupported --slurp flag. Even with a newer CLI the command targets the historical GitHub tracker.

## How
The checker hardcodes the public repository and rejects MolI issue references. Numbers are not interchangeable across the two hosts. The authoritative mapping lives in devguide/ISSUE_TRACKING.md.

## Why
Read every page from Forgejo, translate historical references explicitly, and keep check mode read-only. Refuse incomplete inventories or ambiguous records. Restrict any explicit edits to derived state labels on the intended internal issue. Cover number collisions and imported private records.

## Resolution

The operator API supplies a stable total and unique records across all pages. The checker stops on incomplete pages or ambiguous and unmapped references. The tests cover number collisions, recovered issues and edits limited to state labels. The historical visible-control fix remains closed in #31. Its later Qt file chooser follow-up is tracked separately in #409.
