---
summary: Studio shows the molecular chain identifier and source index while keeping assembly copies distinct.
issue: MolI/molsysviewer#405
status: resolved
opened: 2026-12-26
closed: 2026-12-26
severity: medium
verification: reproduced
area: [studio, selection]
guard: molsysviewer/js/tests/unit/group-panel.test.ts
normative:
blocked_by: []
supersedes: []
---

# Studio chain identities · resolved

[Forgejo #405](https://git.uibcdf.org/MolI/molsysviewer/issues/405) · [Development plan](../pre_1_0_consolidation_plan.md)

## What
At `0dd6fac9`, build a native model from the 181L demo payload and inspect the group items passed to System. BNZ 400 has chain ID E and index 4. The strip receives "4". For 1TCD the identifiers A–D become 0–3.

## How
The group path uses label_asym_id as both the internal grouping key and display name. The author identifiers are available in auth_asym_id. Native Mol* 5.13.1 checks found correct atom membership in both examples.

## Why
Preserve distinct internal keys for repeated assembly chains while exposing both identities to users. Check local and relayed System groups, accessible names, inspection and selection. Include repeated author IDs. Related to #6.

## Resolution

System, the context menu and the inspector separate author IDs from positional labels. The guard exercises relayed groups with duplicate author IDs and the replacement of a reused strip. The hierarchy browser scenario verified BNZ 400 in 181L and chains A–D in 1TCD with the actual Mol* runtime. Chain and entity selections of 1,906 and 3,818 atoms survived MSV recovery. The separate GroupPanel browser scenario also passed.
