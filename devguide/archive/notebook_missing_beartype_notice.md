---
summary: Show the missing optional Beartype notice once in a Jupyter kernel.
issue: MolI/molsysviewer#349
status: resolved
opened: 2026-11-20
closed: 2026-11-28
severity: low
verification: reproduced
area: [jupyter, diagnostics, dependencies]
guard: tests/test_notebook_optional_typecheck.py::test_optional_typecheck_warns_once_in_a_fresh_notebook_kernel
normative:
blocked_by: []
supersedes: []
---

# Missing optional Beartype notice in Jupyter

With Beartype absent, the first dialanine display emitted 23 copies of
the same installation notice. The second display emitted zero. The fix
keeps the notice and installation hint once in the user console and
preserves structured diagnostics for each caller.
[ArgDigest #23](https://git.uibcdf.org/MolI/argdigest/issues/23) adds the
opt-in catalog entry at `399d4e27a08ac24b19221ace53af44e03a42c3d4`.
[SMonitor PR #44](https://git.uibcdf.org/MolI/smonitor/pulls/44) supplies
the console delivery policy. The integrated provider is
`39b93d4de8c7ba4aa0f64a20c9c87ac973aebbaf`.

On 28 November, the original consumer comparison in `MolI_dev@3.14` uses
ArgDigest `6ab0b8ba`, MolSysViewer `9011b8b2` and ipykernel 7.4.0. The first
cell changes from 23 notices on SMonitor `ff489d61` to one on the proposed
patch. Both cells emit distinct widget references. The passing JUnit SHA-256
is `21a01f430e417e5382742034cfdce0ac7dbe9b32e8fefaf714091c291bb11495`.
The proposed PR head `007d9ae0` passes 991 SMonitor tests, Ruff and the
canonical documentation build. SMonitor reports 993 passing tests on the
integrated change and ArgDigest receiving with a locally installed wheel.

The independent browser check on the integrated SMonitor commit and
ArgDigest `6ab0b8ba` uses MolSysViewer `a753d97f`, frozen MolSysMT `853e9760`,
JupyterLab 4.6.6 and Chrome 158.0.8127.36. It renders both dialanine canvases
and observes one notice and hint in the first cell, and zero in the second.
The fresh-kernel JUnit SHA-256 is
`056153213f076ce5c62c2f0fd3eebeeed97a77a005b2c7aaa8dec86689937799`.
The browser result SHA-256 is
`67c32362bbfc29792c59a64b4d17d118e9b415e95f3674ef8c3e5ee3faa20f57`.

## Development-branch closeout

The closure check uses ArgDigest `780a740dbf70cce42393cf93897755174d8667da`
and SMonitor `39b93d4de8c7ba4aa0f64a20c9c87ac973aebbaf` from their verified
Forgejo development branches. The ordinary editable imports in
`MolI_dev@3.14` resolve to older local sibling commits, ArgDigest
`3a7cb302` and SMonitor `f5e42660`. The two new kernels explicitly select
the isolated current checkouts. The real Jupyter kernel verifies its
import origins and file hashes. MolSysViewer is `9ec0fd0d` and MolSysMT
remains frozen at `853e9760` for the comparison.

The registered guard passes. Fresh JupyterLab 4.6.6 with Chrome
158.0.8127.36 shows one notice and its hint in the first cell and zero in
the second. Both 22-atom dialanine views draw through distinct native
controllers with zero page errors. Both rendered canvases were captured
and inspected. The serial run uses one logical CPU, peaks at 1.22 GiB,
and retires all 18 owned processes with zero swap.

| Private receipt | SHA-256 |
| --- | --- |
| Fresh-kernel JUnit | `2507c812fdade0983ed354bd884c5b4883e1bb491f2e84fdda3a5824f7541790` |
| JupyterLab browser | `fa7b845396ee14eeecf531cc5336a37b4496a434c78ea87dc01181ff31192b6d` |

The public-artifact check remains part of candidate qualification. The
maintainer accepts the development-branch receiving check for this issue's
closure. Run the registered guard in a fresh kernel without Beartype, then
confirm both drawings in real JupyterLab.

```bash
MOLSYSVIEWER_OPTIONAL_TYPECHECK_TEST=1 python -m pytest --receptor=llm \
  tests/test_notebook_optional_typecheck.py::test_optional_typecheck_warns_once_in_a_fresh_notebook_kernel
```
