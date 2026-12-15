---
summary: Define reproducible browser and render-worker E2E evidence lanes.
issue: uibcdf/molsysviewer#100
status: open
opened: 2026-09-24
closed:
verification: measured
area: [testing, ci, release]
guard:
normative:
blocked_by: []
supersedes: []
---

# Define reproducible browser and render-worker E2E evidence lanes

**Current status, December 14, 2026.** [Forgejo #22](https://git.uibcdf.org/MolI/molsysviewer/issues/22)
awaits hosted remote-portable evidence. Both local remote lanes passed.
See [download diagnostics](#download-diagnostics) for the latest run.
The [runner](../../../molsysviewer/js/tests/e2e/e2e-runner.ts) defines the
current inventory. Counts below refer to the dated runs.

**Reported:** 2026-09-24, after a hosted staging run and an exact-source local
run reached different failures in the same 37-scenario suite.
**Scope decision, 2026-09-26:** deferred to post-1.0 by the maintainers. The
remote implementation remains in distributed packages as an unsupported preview,
but remote-client and managed server-GPU E2E certification are not 1.0 gates.
The mandatory 1.0 browser lane is the 34-scenario non-remote core lane; it must
still pass on a real hosted browser. The 36-scenario portable lane, two-scenario
remote-portable lane, one-scenario server-GPU lane and full 37-scenario command
remain available for diagnostic or later certification. No remote failure is
relabelled as a pass, and `E2E_ALLOW_SKIP=1` is not release evidence.
The core lane passed locally on 2026-09-26, 34/34, with Chrome 149 and real
WebGL2/SwiftShader. It then passed on hosted Chrome, 34/34, at exact commit
`6b519db0f771f5edbff3e21fb0cae203a38da036` in
[run 36232475620](https://github.com/uibcdf/molsysviewer/actions/runs/36232475620).
That result certifies neither the remote scenarios nor visible-window Qt.
Two earlier hosted core attempts exposed independent asynchronous camera
completion defects in `movie-playback`; they were fixed and guarded before
the green rerun.
`CI_e2e` runs core automatically. A manual dispatch may instead select the
`remote-portable` diagnostic lane on hosted Chrome. The managed server-GPU
scenario still requires a qualified host; it is not silently run on standard
Ubuntu or counted as passing from the remote-portable result.

## What

Separate the client-browser and server-render-worker scenarios into
independently addressable evidence lanes. Keep local browser checks and a
hosted route, with exact source and browser identity; do not silently skip a
capability or call a partial suite green. Decide explicitly which observations
are release requirements and which remain diagnostic.

## How

Hosted staging run `36019810581` reached 22/37 scenarios, then
`remote-client-rendering` failed waiting 30 seconds for the PNG `download`
event. That scenario passed locally using `/usr/bin/google-chrome` and the
`python-3.14-support` MolSysMT and MolSysViewer source branches. The local
full run then stopped in `remote-session` at scenario 25/37: the Python render
worker opened a command-line headless Chrome target for a localhost URL, but
the page remained `about:blank`. This matches the local host limitation
documented in uibcdf/molsysviewer#77. Thus neither environment supplied a
full 37/37 pass, although both supplied valuable non-overlapping evidence.

The redesign should make each suite selectable without editing the runner;
retain a full aggregate command; report scenario, browser version, source
commit, and whether the canvas actually rendered. Export checks should
distinguish a browser error from slow image generation and verify the real
download bytes without treating a fixed 30-second wait as a product SLA.
The render-worker lane needs a host capable of command-line HTTP navigation,
or a validated change to the worker that removes that host dependency. An
explicit release policy must say how local and hosted results compose.

## Why

Making all E2E local-only on this machine would lose server-render-worker
coverage. Keeping a full hosted gate that stops at scenario 23 also prevents
later scenarios from producing evidence. Both are poor choices when the goal
is a truthful 1.0 checkpoint. The original assertion that #77 costs this
repository nothing is now false for `remote-session` and is corrected in its
archived report.

## What was refuted

- The Playwright browser installer was not necessary for these E2E scripts:
  the harness already selected the runner's `/usr/bin/google-chrome`; hosted
  runs stalled extracting an unused browser archive.
- Local success of `remote-client-rendering` does not imply the full 37-case
  suite is green. The local render-worker scenario failed immediately after.
- Hosted failure at a 30-second PNG wait does not establish that exporting is
  broken: the same scenario completed its PNG and HTML downloads locally.

## Forgejo #22 PNG review — 2026-12-05

On MolSysViewer `9ebff14c`, Chrome `158.0.8127.88` and SwiftShader, the original
remote client produced the default 2× PNG at 1440 × 1600 px in 62.5 s. Mol*'s
WebGL pixel read took 56.2 s and PNG encoding took 0.30 s. At 1× the same
workflow downloaded a 720 × 800 px PNG in 29.7 s, including 22.2 s for the
pixel read. The trace observed the download link only after those steps.
Both diagnostic runs completed the HTML download and molecular file upload.

The portable regression runs the PNG check immediately after the initial
structure arrives. It uses Studio's 1× control, consumes the entire PNG and
decodes it to verify its viewport dimensions within a 60 s download deadline.
Run the focal check with `node tests/e2e/remote-client-rendering.e2e.js --png-only`
after building the E2E entries. On Ixtlilton it decoded 720 × 800 px, and the
independent remote-input entry passed on SwiftShader. The full portable entry
still checks reconnection, molecular selection, HTML export and upload.

The managed render worker loaded the structure using ANGLE on an NVIDIA
GeForce RTX 2080 Ti on Ixtlilton. The server-GPU suite reached its 180 s
watchdog before finishing. In the diagnostic repeat it reached the worker's
one-restart limit before the 330 s suite watchdog. A later socket trace saw
the internal worker close with code 1001 before the browser reported any
decoded video. The monitor recovered once and then saw a second disconnect.
The suite had yet to request its controlled restart. The trace establishes
the first failing boundary; the reason the worker document disconnected
still needs confirmation.

The initial shared-browser portable run reached molecular picking and then
found a Studio tab outside the viewport. A browser trace showed the panel
already open after reconnect. The test's blind toggle closed it, translating
the tab to x = −550 px. The test now opens the panel only when it is closed
and asks Python to confirm a fresh camera on each side of the drag. The two
portable remote suites pass in one Chrome process on SwiftShader, including
reconnection, authenticated add-on remount, molecular selection, PNG/HTML and
file upload. Hosted remote and the complete server-GPU verdict remain open.
[Forgejo #22](https://git.uibcdf.org/MolI/molsysviewer/issues/22)

## Portable reconnect and molecular picking — 2026-12-11

**Passed locally, 2/2.** The [installed pair](../../development_data.md#december-11-installed-integrity-checks)
ran in Chrome 158.0.8127.88 with SwiftShader. Both Python bridges checked
their import paths and wheel member hashes on startup and exit. The add-on
bridge verified 1,783 files at exit and the molecular bridge verified 1,812.

In the initial failure, Python observed empty clicks after a real camera
drag. The test retained a 1,280 px canvas starting at x = 0. Restoring
Studio moved its left edge to x = 560 and reduced the width to 720 px.
The drawer closed again during the grid search.
The control now establishes the drawer layout, locates an unobscured
foreground pixel in the current pentalanine image and clicks once.
Python receives a fresh structure click and checks that the selection
contains an atom from the pick. The bridge must exit cleanly after
replacement and disconnect. The native reference for coordinate handling
was the installed Mol* 5.13.1 and upstream tag `a4e9cc79`. The local
upstream checkout was on `master` at `3e4c9b42`.

## Managed GPU recovery on Ixtlilton

**Passed locally on December 14, 2026.** The [remote fix](https://git.uibcdf.org/MolI/molsysviewer/commit/78eeb376dcde68feb9691569452ee0b6a0a26592)
and [offline framing correction](https://git.uibcdf.org/MolI/molsysviewer/commit/eb4152b1989a0fd3861df7fbd49ec6888b9eb4e3)
followed the 0.26.0 tag. The development run used Linux, Python 3.14.10
in `MolI_dev@3.14`, Node 24.22.3, Chrome 159.0.8154.58 and driver 580.196.07.
Both managed processes reported hardware WebGL2 on the NVIDIA GeForce RTX
2080 Ti through ANGLE. The client used the shared test browser and received
video without creating a molecular canvas. The editable MolSysMT checkout
had concurrent changes. This run qualifies the source workflow only.
The H5MSM demo contained 5,000 structures of 62 atoms. Its SHA-256 was
`dc4059415fd150416d6cfdfee797ed5b92077b8b95e2b5f8ea5aa0cd95acbd98`.

Run from `molsysviewer/js` with the development interpreter on PATH.
Use the site's expected renderer and leave the skip and deadline overrides unset.

```bash
export PYTHON="$(command -v python)"
export PW_CHROMIUM_BIN=/usr/bin/google-chrome
export MSV_EXPECTED_GPU_REGEX='NVIDIA.*2080 Ti'
npm run build:runtime
npm run test:e2e:server-gpu
```

The ordinary run on `eb4152b1` passed 1/1 within the 180 s suite budget. The initial,
recovered and reconnected peers each reported decoded frames at 1920 × 1080.
Worker 375755 replaced 375293. Relative to the restart request, the new
worker delivered 1080p at +6.627 s and the reconnected client at +7.285 s.
The test verified a new hardware worker PID, one restart, two client
registrations, Studio representation and visibility changes, frames 7 and 8,
a 3840 × 2160 PNG and standalone HTML. A drag changed the camera reported to
Python. A single click on the decoded molecule selected an atom from that
pick. The context menu focused the target. After replacing the molecule with
a four-atom PDB, the new transfer completed and the old selection was empty.

An intentionally mismatched renderer expression failed the same scenario
with exit code 1. The bridge closed the service and removed the temporary
Chrome profile before the runner cleaned its workspace. The [cleanup
procedure](../../temporary_resource_lifecycle.md) covers the remaining
hard-kill risk.

Both TypeScript checks and all 513 JavaScript unit tests passed. The Python
selection passed 191/191 with `MSV_REAL_GPU_WORKER_TEST=1`, including both
hardware cases. It covered `tests/test_internal_render_worker_host.py`,
`tests/test_remote_*.py` and `tests/test_e2e_reliability.py`. Five selected
core browser suites passed in two groups (`exported-page-framing`,
`global-reprs-across-loads`, then `native-picking-readiness`,
`array-native-load` and `initial-welcome`). The full core result belongs
to the earlier tag.

### What changed

- Mol* 5.13.1 starts at `[0, 0, 100]` with `radiusMax = 10`. Pentalanine's
  initial scene radius was 10.464867. The previous 10% tolerance could
  declare the scene framed without requesting a reset. The control reproduced
  that failure with a native Mol* camera. Each load now waits for its own
  reset provider to run against visible geometry before checking the radius.
  A later explicit viewpoint or drag still takes precedence.
  [Camera regression](../../../molsysviewer/js/tests/unit/camera-sync.test.ts)
- The first correction exposed a regression in offline HTML. The exported
  dialanine had 22 atoms and one committed representation. The cached sphere
  stayed at zero until reading Mol* scene properties refreshed it to 6.224735.
  The controller now uses the committed representation to start the reset
  while the cache is stale. The [relocated HTML](../../../molsysviewer/js/tests/e2e/exported-page-framing.e2e.ts)
  opened offline with a scene radius and camera bound of 6.22, at distance
  16.3. Changing representation and restoring a saved camera also passed.
- The managed worker forwarded `request_camera_snapshot` to the generic
  scene handler, which reported an unknown operation. The validated request
  now uses the existing frontend handler. Python receives fresh camera
  snapshots on both sides of a real drag.
- The original HTML button label had changed. The browser test uses Studio's
  export selectors and reads both streams from the shared browser. Two
  intermediate probes also timed out on PNG. The final runs retained the
  30 s download deadline and default 2× scale. The earlier timeouts have
  no isolated cause.
- The old grid test sent 15 clicks and finished before Python received its
  first result 2.19 s after the initial press. The new control waits for
  the projected selection and matches it to the Python pick. It also waits
  for the worker's acknowledgement of the uploaded structure before closing.
  [Browser scenario](../../../molsysviewer/js/tests/e2e/remote-session.e2e.ts) ·
  [Python bridge](../../../molsysviewer/js/tests/e2e/remote-session-bridge.py)

The native reference was the installed npm package and upstream tag
`v5.13.1` at `a4e9cc79`. The separate Mol* source checkout was on
`master` at `3e4c9b42`.

### Worker lifecycle trace

The instrumented run on `78eeb376` aligned client decode statistics, document
detachment, internal sockets and the Python service clock. Times are
relative to the test's deliberate restart request.

| Time | Observation |
| ---: | --- |
| −3,077 ms | Worker 352544 acknowledged the first structure. |
| 0 ms | The browser confirmed 1080p and requested termination of 352544. |
| +5 ms | Chrome reported the render document detached. |
| +22 ms | The original worker socket closed with 1001. |
| +58 ms | The original process had exited with code 0 and its socket was absent. |
| +372 ms | Replacement process 353036 was starting. |
| +3,055 ms | The replacement worker had registered on a distinct socket. |
| +4,132 ms | The worker acknowledged the restored structure. |
| +6,781 ms | A fresh peer decoded 1080p. |
| +6,785 ms | The client requested its separate socket reconnect with code 4000. |
| +7,323 ms | The third peer decoded 1080p. |
| +25,925 ms | The worker acknowledged the replacement PDB. |
| +26,041 ms | The second worker socket closed with 1001 during service shutdown. |

Both internal closes followed explicit shutdown requests. The
[December 5 trace](../../development_data.md#december-5-installed-linux-preflight)
recorded an earlier pre-video failure on Chrome 158. Its cause remains
unknown. Preserve its outcome if the symptom recurs.

### Portable client on December 14

The [portable test update](https://git.uibcdf.org/MolI/molsysviewer/commit/041e8a74a3549f664a308c79b3991515c82a005b)
kept the runtime from `eb4152b1`. Reconnecting could reopen Studio between
the browser's initial visibility check and its subsequent lookup of the
collapsed button. The test now reads the toggle and activates it if needed
in the same browser task, then checks the expanded state. Both scenarios
passed locally with `npm run test:e2e:remote-portable` on SwiftShader.
The run exercised authenticated add-on remount, a decoded 720 × 800 PNG,
reconnection, camera and molecular input, HTML download and PDB upload.

## Download diagnostics

**Verified locally on December 14, 2026.** The [test revision](https://git.uibcdf.org/MolI/molsysviewer/commit/43e6139797896fdd2c831fc37bea519892b1f626)
records the Git checkout, connected Chromium version and elapsed milliseconds
from the start of each export. The [observer](../../../molsysviewer/js/tests/e2e/remote-export.ts)
tracks the first matching command (`sent`), publication notice (`ready`),
browser event (`download`) and end of the byte stream (`complete`). The
client PNG is rendered locally and needs no publication. The download
deadline covers the browser event. Stream completion and the content checks
can take longer. The portable scenario now consumes the entire HTML stream.

| Local route | Format | Sent (ms) | Ready (ms) | Download (ms) | Complete (ms) | Bytes |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| RTX 2080 Ti | PNG 3840 × 2160 | 218 | 2,225 | 2,234 | 2,472 | 947,497 |
| RTX 2080 Ti | HTML | 39 | 3,036 | 3,040 | 7,574 | 26,721,939 |
| SwiftShader | PNG 720 × 800 | — | — | 5,194 | 5,227 | 96,838 |
| SwiftShader | HTML | 1,010 | 3,990 | 3,994 | 8,328 | 26,722,959 |

The measurements used Ixtlilton, Python 3.14.10, Chrome 159.0.8154.58
and the ordinary 30 s and 60 s waits. No skip or suite timeout override
was set. `server-gpu` passed 1/1 and `remote-portable` passed 2/2. The
checkout reported tracked changes. The tested package and E2E sources
matched the revision, with a separate staged sandbox file. The editable
MolSysMT tree had local changes. Treat this as development evidence.
Both TypeScript checks, all 515 JavaScript tests and the selected core
scenario `exported-page-framing` passed. The latter verified offline and
served HTML, the saved camera and periodic interaction geometry in frames
2, 3 and 0. The reporting, documentation, E2E reliability and browser
fixture resource checks passed 465/465.

Two temporary negative controls cancelled only the default action on the
`molsysviewer.png` anchor and emitted a private console marker. Both exited
1. The server case reported `ready` at 2,016 ms, a console error at 2,019 ms
and timeout at 30,003 ms. At bridge EOF, `MSV_REMOTE_ABORT_STATE` showed
a connected worker, a reply, zero pending images and 947,497 published PNG
bytes. The client case reported a console error at 4,579 ms and timed out
at 60,007 ms with Studio reporting `link-clicked`. Neither log contained
the marker, session address or image data. These controls localize a
deliberately blocked download. The historical timeouts remain unexplained.

For a recurrence, keep the `[E2E checkout]`, `[E2E browser]`, `[E2E download]`,
`[E2E export]` and abort records with the first failed assertion. A refusal,
socket closure, browser error or pending image narrows the next investigation.
The absence of a signal alone cannot establish its cause. Review any other
diagnostics for private data before sharing them.

## Resolution

[Forgejo #22](https://git.uibcdf.org/MolI/molsysviewer/issues/22) remains open
for a hosted `remote-portable` run on the agreed revision. Record the
workflow URL, commit, browser and individual outcomes. The local GPU and
portable checks remain separate from visible-window Qt acceptance.
The remote preview remains outside the 1.0 gates.

## 2026-09-24 interim decision for coordinated package publication

The 37 suites are now selectable as 36 `portable` browser suites and one
`server-gpu` suite (`remote-session`); the existing `test:e2e` command still
runs all 37. `CI_e2e` uses the portable lane because a standard hosted Ubuntu
runner is not a certified hardware-GPU render-worker host. The source-pair
portable lane passed locally, 36/36, with Chrome 149 and real WebGL2; this is
provisional evidence for the coordinated pre-1.0 package publication, **not**
a 37/37 claim or a substitute for the later server-rendering gate.
The portable pass printed one `aiohttp` task exception while closing a
WebSocket in `remote-client-rendering`; the scenario still completed its real
reconnect, export, and upload assertions. Review that shutdown noise during
the deferred reliability pass instead of calling it a scenario failure.

The earlier `nvidia-smi` failure occurred inside the development sandbox. A
repeat outside it found a GTX 1080 and Quadro M2000 on `nauta`, so the local
server-GPU failure cannot be classified as absent hardware. The original
command-line URL launch again left the worker at `about:blank`. A focused
attempt to launch `about:blank` and navigate with CDP `Page.navigate` hung until
a 30-second bound, even with `no_sandbox=True`; Playwright with the same GL
flags reached a trivial local HTTP page. That attempted production change was
reverted. The test harness now prints startup stages and bounds its wait for
the Python bridge so the next investigation will not silently hang.

Defer the server-GPU launch fix and full 37/37 validation until after the
coordinated MolSysMT/MolSysViewer package publication. Do not set
`E2E_ALLOW_SKIP=1` in release evidence. A portable pass is labelled portable;
the `server-gpu` lane remains runnable and fails if its capability is broken.

The maintainers explicitly accept this as a **pre-1.0 release exception** for
the coordinated MolSysMT `0.22.4` / MolSysViewer `0.23.4` candidate, not as
passing E2E evidence. Hosted portable run `36038233512` failed at scenario
23/36 (`remote-client-rendering`, 30-second PNG-download timeout); the local
source-pair portable run passed 36/36. The server-GPU lane is still not
certified. This decision permits the pre-1.0 package candidate to proceed
through its other exact-commit and installed-pair gates while #100 stays open.
It must be visible in any pre-1.0 release decision rather than described as
green CI. The later 2026-09-26 decision supersedes this paragraph's original
assumption about the full E2E gate: 1.0 requires hosted core E2E and
real-window Qt, while remote E2E certification is post-1.0.

## Forced-termination resource exception — 2026-10-10

The component review uibcdf/molsysviewer#200 identified the risk of orphaned
render processes after a hard kill. The [December 14 cleanup review](../../temporary_resource_lifecycle.md)
covers normal shutdown and a rejected renderer. Abrupt termination of the
Python process still requires a host-level check.

The same bounded compatibility-tool disposition covers direct one-shot fixture
producer failures before returning their output directory: source inspection
finds no finally owner there. Core runs provide managed TMPDIR/worker contexts.
For direct use, provide an identified managed TMPDIR, retain needed outputs and
review it after failure. Owner/review date remain Viewer maintainers/2026-11-10;
remove this limit after failure cleanup/ownership handoff has an actual guard.
