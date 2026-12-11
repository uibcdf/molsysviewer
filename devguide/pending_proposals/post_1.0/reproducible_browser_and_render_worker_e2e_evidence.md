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

## Next server-GPU diagnostic

Run `npm run test:e2e:server-gpu` from `molsysviewer/js` on the GPU host
and record the browser and reported renderer. Align the worker's document,
process and WebSocket events with peer connection state and the first decoded
frame. Determine what precedes close code 1001 and whether a new worker
registration overlaps the disconnect. Timestamp both the first disconnect
and any later restart requested by the test. Compare the event sequence
with `remote-server-gpu-socket.log`. [Shared December 5 receipt](../../development_data.md#december-5-installed-linux-preflight)

After a targeted fix, require decoded 1080p video, a new process and restored
video after the suite's controlled restart, and completion of its input and
export checks. Run `npm run test:e2e:remote-portable` if the fix reaches the
shared browser client. Record the hosted portable result for the chosen
revision and retain any unreached hardware assertions with their original
outcome.

## Resolution

Lane selection and exact-commit hosted core validation are implemented;
hosted remote validation and a
working server-GPU run remain for post-1.0. No existing E2E has been disabled
or counted as passed by a skip. The 2026-09-26 scope decision supersedes the
earlier assumption below that complete remote E2E must block 1.0.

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

The component review uibcdf/molsysviewer#200 records that SIGKILL/crashes cannot
run fixture/browser-profile finalizers and descendants may outlive a killed
suite until EOF/process shutdown. Viewer maintainers own the consumer boundary.
Use normal bridge close; after failure inspect exact owned paths/processes,
stop remaining active children, retain required evidence and remove obsolete
scratch. Review on 2026-11-10 or before remote certification. Remove this bounded
exception with process-tree shutdown/failed-start evidence on the applicable
host; no passing remote or GPU gate is claimed. See
`../../temporary_resource_lifecycle.md`.

The same bounded compatibility-tool disposition covers direct one-shot fixture
producer failures before returning their output directory: source inspection
finds no finally owner there. Core runs provide managed TMPDIR/worker contexts.
For direct use, provide an identified managed TMPDIR, retain needed outputs and
review it after failure. Owner/review date remain Viewer maintainers/2026-11-10;
remove this limit after failure cleanup/ownership handoff has an actual guard.
