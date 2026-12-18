# Temporary resource lifecycle

**Owner review — 2026-10-10:** uibcdf/molsysviewer#200 implements the
component disposition requested by uibcdf/molsyssuite#104. The suite
[temporary-resource policy](https://github.com/uibcdf/molsyssuite/blob/main/devguide/temporary_resources.md)
is normative. This document records local ownership and operational contracts;
inspection, executed cleanup and historical attribution are different evidence.

## Supported operations

| Operation | Resource owner and useful lifetime | Exit and caller protection | Verification |
| --- | --- | --- | --- |
| Headless Playwright PNG | `_private.html_server.runtime_html_server` owns HTML scratch, loopback HTTP socket and serving thread; the adapter owns Chromium until the screenshot finishes | Managed directory and explicit browser/server close on success/failure. Runtime remains in the package; requested PNG remains caller-owned. Cleanup errors propagate. Port zero avoids reserve/rebind races. | Real server success/failure checks and read-only package PNG in `tests/test_headless_export_resources.py`; #228. |
| Headless Qt PNG | Each export owns a temporary directory, WebEngine view and two timers. The application can serve another export. | Stop both timers and the page on exit. Close the view and deliver its deferred deletion after the private loop exits. Leave other windows alone and clean the directory. | Timeout, lit and ordinary PNGs and a figure bundle with zero pending views in `tests/test_headless_export_resources.py`. The relocated TcTIM figure uses `tests/test_tctim_figure_evidence.py`. MolI/molsysviewer#394. |
| Session ZIP/H5MSM and JSON state | `session.py`, `viewer/state.py`, `interactions.py` own managed extraction/write workspaces and same-parent atomic temporary files | Context/finally cleanup; completed destination stays caller-owned. Failed atomic writes remove only their own scratch; unlink failures are visible. No directory supplied by the caller is recursively deleted. | Session rejection/bundle, state and Interactions public-completion guards. Source inspection covers error paths. |
| Loaded views/widgets/plots | View owns runtime callbacks, endpoint/binary transfers and its widgets/layout; plots own their figures | `close()`/context exit release owned resources. Test teardown closes stranded registered widgets and prints cleanup failures. Caller molecular systems remain caller-owned. | `tests/test_view_lifecycle.py`, `tests/test_trajectory_plot_lifecycle.py` and browser endpoint/popup guards. |
| Blocking preview | `tools.preview` owns its server socket until Ctrl-C/serving-loop exit | Close socket after the loop exits. Calling `shutdown()` on that same thread would deadlock. Previewed directory is never removed. | Actual subprocess Ctrl-C/socket refusal in `tests/test_preview_server.py`; #230. |
| Nonblocking preview | Ownership of the returned server is transferred to its caller | Caller invokes `shutdown()` from another thread, then `server_close()`. The managed server performs no directory cleanup. | Existing real HTTP/occupied-port preview guards. |
| Browser export fixtures | E2E suite owns a new `withFixtureWorkspace` directory; runner owns an outer workspace through all selected suites | Child processes receive TMPDIR/TMP/TEMP. HTML remains until browser verification ends. Finally removes only the created directory, after browser/server close; errors propagate. Timeout waits for suite-child exit before runner cleanup. | Real Node success/failure/caller-preservation guard in `tests/test_browser_fixture_resources.py`, plus colour/framing/controls core browser scenarios; #229. |
| Scientific E2E Python workers | Worker owns managed fixture directory until JSON-lines EOF; Node bridge owns its subprocess | Normal bridge close sends EOF, awaits exit and closes readline. The runner workspace bounds child scratch in core runs. Forced termination limits are below. | Real Interactions/composite/Studio fixtures and core browser flows. |
| Other pytest scratch | pytest owns `tmp_path` through its configured failure-analysis retention | Tests use only provided scratch; pytest controls its retention, without removing external outputs. New guards do not change global temp roots or process environment. | Existing tests and this review's focused/full runs. |
| Residency benchmark | Benchmark owns `TemporaryDirectory` for disposable storage round trips | Context removes scratch on success/failure; explicit JSON report remains caller-owned. | Existing residency benchmark guards and source inspection. |

## Development, documentation, build and qualification

The local development environment, source checkouts and human notebooks are
persistent, shared resources. Preserve them and other sessions' files during
scratch cleanup. Qt/native browser provisioning has its
own owner; a failed launch is a failed observation, not a cleanup waiver or
passing scientific result.

`npm run build:runtime`, harness/E2E builds and Python packaging write named
repository/build outputs needed by later validation or distribution. They do not
own the containing checkout. Generated runtime and documentation embed outputs
must never be manually edited. Clean obsolete task-specific output only after
verification, preserving canonical artifacts and failure evidence still needed.

Sphinx/notebook documentation builds write caller-selected `_build`/export
paths. The documentation task owns their final review and cleanup; preview
serves without taking directory ownership. This review inspects the route and
does not build or delete the current human documentation workspace.

`devtools/build_against_staging.sh` documents the invoking task as owner of its
printed generated OUT directory; explicit output remains caller-owned. Conda
build/solver caches and disposable qualification environments belong to that
build/qualification task, through inspection and required artifact verification.
Original candidate packages, producer receipts and archive hashes remain until
their release-evidence uses end. A successful release alone does not justify
keeping the entire extracted package/environment indefinitely.

`qualify_interactions.py`, `qualify_installed_interactions.py`, release gates and
archive verifiers preserve explicitly requested outputs/evidence and do not
remove source roots or installed environments. Installed qualification must use
its own recorded interpreter/import provenance. Hosted jobs use runner-owned
workspaces and upload evidence with explicit retention (producer 7 days;
installed-pair 30 days in the current workflows). Final verification receipts
must be retained before hosted artifact expiry. Shared build/upload lifecycle
belongs to `uibcdf/action-build-and-upload-conda-packages`; this review does not
claim an audit of that provider's internal implementation.

### Disposable environments and caches

Use a task-owned workspace for one-off qualification environments, extracted
wheels, temporary builds and task-specific caches. Regenerable, disposable
files and caches can stay in the checkout while they have a local use. On
Ixtlilton, use a temporary task workspace for large runs and isolated environments.
Route a one-off pytest run's `--basetemp` and `-o cache_dir=...` into that
workspace when they belong to the run. Set the destination for retained
receipts and artifacts to [shared development data](development_data.md) or
the versioned record in Forgejo. Keep that destination outside any directory
the tooling will remove at exit.

Review the owned paths after the last required check, including on failure.
Verify that the test and browser processes have exited and that the wheel
bytes, import provenance and required diagnostics are retained. Keep the
useful, shareable diagnostics and retire the transient browser state and
credentials with the run workspace. Remove the disposable environment and
its caches once that evidence is in place and their last use has ended.
For a follow-up that needs the original installed
environment, record the exact path, owner and next check that requires it.
Review that retention again after the check.

Keep caches used for ongoing development and dependencies used by active
checkouts within their normal lifecycle. Check ownership and consumers of
older paths individually. On a shared filesystem, count space by unique
inodes when hard-linked package copies would inflate the apparent saving.

## Bounded experimental and hard-termination limits

These are implementation exceptions, not certification of the affected routes.

- **Experimental Qt — uibcdf/molsysviewer#109.** Qt standalone implicit HTML
  output may survive a failed initialization. MolSysViewer maintainers own this exception.
  Interim procedure: keep Qt observations in an isolated host/process, record
  the exact created HTML path, stop the host before reviewing/removing only its
  owned scratch, preserve explicit outputs. Review: 2026-11-10, or before any Qt
  stability/certification claim. Remove the exception when managed file/window/
  callback lifetimes and visible cleanup failures are protected on qualified
  native hosts. Core Playwright evidence does not qualify Qt.
- **Forced worker or host termination — [Forgejo #22](https://git.uibcdf.org/MolI/molsysviewer/issues/22).**
  The December 14 review found that killing the Python bridge on an assertion
  failure could leave Chrome in a separate user scope holding GPU memory.
  The browser test now closes the input pipe and awaits Python cleanup.
  An intentional renderer mismatch failed the test and removed the worker
  profile. A hard kill of the Python process can still bypass its finalizers.
  After a crash, MolSysViewer maintainers should check the recorded PID, open
  profile files and task directory before retiring owned descendants and scratch.
  Review the exception before remote certification and retire it when the
  host can demonstrate process-tree cleanup after forced termination.
  [Hardware evidence](pending_proposals/post_1.0/reproducible_browser_and_render_worker_e2e_evidence.md#managed-gpu-recovery-on-ixtlilton)
- **One-shot internal fixture tools.** Their printed directories are explicitly
  transferred to the invoking developer for later browser consumption. Core
  runners provide the outer managed workspace; direct consumers must record
  the printed path, retain through verification and remove it after last use.
  This caller-controlled output lifetime does not authorize deleting its parent.
  Direct one-shot producer failures before returning their path are a bounded
  compatibility-tool exception under #100: maintainers own it, callers provide
  an identified managed TMPDIR and review it after failure, review date is
  2026-11-10, and removal requires a guarded failure cleanup/ownership handoff.
  Core runner/worker contexts already bound those paths; direct one-shot failure
  cleanup is source-inspected, not certified by their normal-success checks.

## Task closeout record

The integrated 2026-10-10 review owns
`/tmp/msv-integrated-review-20261010`: test logs/JUnit, browser diagnostic logs
and tool-install evidence are retained for source review and CI comparison.
Prior `/tmp/msv-studio-coverage-20261010` retains the accepted source CI receipts;
original 0.24.1 candidate bytes keep their separate historical/staging scope.
These are useful evidence, not abandoned disposable environments. The
[review receipt](integrated_review_20261010.json) records validation identity and
explicit retained/removed paths. Removal follows the last required review, never
an age/prefix sweep. This task makes no attribution or cleanup claim for the
55 absent historical paths passed through central coordination.
