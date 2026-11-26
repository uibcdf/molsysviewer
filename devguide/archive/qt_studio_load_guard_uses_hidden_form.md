---
summary: Qt Studio-loading guard activates a hidden form instead of visible Load controls
issue: uibcdf/molsysviewer#287
status: resolved
opened: 2026-10-30
closed: 2026-10-30
verification: reproduced
severity: medium
area: [qt, tests, loading]
guard: tests/test_qt_live_workbench.py::test_qt_live_workbench_full_render_gpu
normative: devguide/studio_interaction_contract.md
blocked_by: []
supersedes: []
---

# Visible Qt Studio loading guard

The current helper opens System, then queries the now-hidden Load form globally,
assigns input values and invokes JavaScript button.click(). Run 41139611271 on
531f3814 passes. This proves dispatch but cannot prove visible user access.

Update the native helper to navigate to Load, verify geometry/hit targets and use
real QTest WebEngine input for the source and primary action. Exercise native
file selection/cancellation as #286 is implemented. Retain authority, binary
projection, ten replacements/pixels, fullscreen, download/movie and cleanup
assertions. Hosted Xvfb/SwiftShader remains software diagnostic evidence; genuine
native observations retain their own provenance and no human acceptance is
inferred. No product failure is asserted solely from the old test weakness.

## Resolution — 2026-10-30

The real native helper opens Studio with its shortcut and selects the visible
Load tab. It checks element geometry and hit targets, synchronizes WebEngine
painting before native clicks, and uses QTest input rather than assigning DOM
values or calling button.click(). It cancels and accepts actual Qt file dialogs,
proves that choosing a path alone leaves the atom count unchanged, types the
path, selects Replace and activates the visible primary action. The expected
62-atom system loads and System becomes current. The unchanged authority,
binary projection, ten replacement/pixel, fullscreen, export/movie, independent
host and cleanup checks still pass. The second host clears its picker callback.

Final native Linux / Wayland execution passes 1/1 full guard in 30.63 s with
PySide6/Qt 6.11.2 and provider 9fb77c3583b44dda31c0466348369de137301df9. Dialogs
are real Qt widgets with AA_DontUseNativeDialogs for deterministic automation;
this does not certify every desktop portal. Runtime screenshots were inspected.
Earlier failed development runs and their tracebacks remain separate evidence:
the initial button callback was corrected, and immediate prepaint QTest clicks
were replaced with paint-synchronized hit checks. No retries or weakened
assertions are part of the passing guard. Hosted Xvfb/SwiftShader, installed
packages and human acceptance retain independent scopes.

See studio_load_polish_receiving_20261030.json and the maintained Studio contract.


## Hosted follow-up — 2026-10-30

Issue #287 is reopened after run 41144414471 times out in the native file-dialog
acceptance phase on 191419cc. The native result above is preserved; it did not
qualify that hosted environment. The active receiving record is
[Qt dialog completion](qt_load_dialog_completion_readiness.md).

## Hosted closeout — 2026-10-31 UTC

The follow-up now receives exact-source run 41149452645 on 62508cfd: 14/14
Qt cases, actual rejected/accepted dialog results and no failed deliveries.
[The follow-up record](qt_load_dialog_completion_readiness.md) retains the
intermediate failures. Human Load smoke is deferred by the maintainer.

## Forgejo reconciliation — 2026-11-25

The migrated [Forgejo #31](https://git.uibcdf.org/MolI/molsysviewer/issues/31)
can close against the existing visible-control guard and hosted recovery.
The current Load round on `e0b7c8a8` also passes the full workbench case on
Linux with Qt 6.11.2 under Xvfb/SwiftShader. The test reaches the visible
Load form through QTest, exercises file dialog rejection and acceptance,
loads the expected demo and verifies navigation to System. Human and
installed standalone acceptance retain their separate scope.
