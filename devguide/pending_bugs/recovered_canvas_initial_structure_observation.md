---
summary: Diagnose the pre-save Python frame assertion in prolonged Jupyter receiving.
issue: uibcdf/molsysviewer#354
status: partial
opened: 2026-11-10
closed:
severity: medium
verification: measured
area: [jupyter, trajectory, receiving, synchronization]
guard:
normative:
blocked_by: []
supersedes: []
---

# Pre-save frame assertion — corrected diagnosis, still open

## January 1 frame and lifetime controls

The [nonconsecutive and full-trajectory controls](../performance/speed_decisions_20270101.md#capture-and-frame-recovery)
passed 30 cycles each. The 5,000-structure test started at index 4,999.
Half the cycles deliberately held the popup command. In every cycle
Python reported index one after delivery and before saving. A distinct
view recovered that frame and the original coordinates. No reopened
view survived the per-cycle collection. These source checks leave the
original observation and the future installed receiver open.

## Popup navigation before saving on December 14

The [notebook control](../../tests/_jupyter_frame_authority.mjs) separates
three observations in [Forgejo #36](https://git.uibcdf.org/MolI/molsysviewer/issues/36).
The popup can step its native model locally. The Python player accepts
the relative step and publishes the new absolute frame to each open
renderer. The primary notebook and popup receive two targeted messages
through the same widget, even though Python accepts only one change.

The control uses pentalanine with loaded structures 0, 8 and 3. It
activates **Next** with Enter at local index 0. In the second case it
holds the original step at the notebook's outbound widget boundary.
With the message still pending, the popup reaches index 1 while the
primary notebook and Python remain at 0. The navigation revision has
not advanced and the Python frame callback has not fired.

After normal delivery or release of the held message, the test reads
Python as soon as both native indices have reached 1. It checks the
player before waiting for the applied-state notification. Both cases
require one Python callback, one revision increment and one projection
per endpoint. After the popup closes, the original pre-save assertion
must still hold. An independent MSV reopening checks index 1 and all
three structures' coordinates. There is no corrective seek or retry.

The [installed controls and traces](../development_data.md#tracing-a-popup-step)
also cover one cycle of the MolSysMT receiver with 62 atoms and 5,000
structures. The original view went from 4,999 to 0 and then to 1. The
browser sent one relative step at revision 2. The same view in Python
accepted index 1 at revision 3. Both targeted messages carried index 1
and revision 3, and the notebook published that state. Python still
reported index 1 at revision 3 after both popups closed. A different
view reopened at index 1. This cycle preserves the original order of
the checks, including the Python assertion before saving.

Holding the command explains how a popup can lead its notebook.
Neither control reproduced the original observation of both native
indices at 1 with Python still at 0. The [original evidence](#original-diagnosis)
lacks the message order needed to assign a cause. Keep browser object
retention under [Forgejo #396](https://git.uibcdf.org/MolI/molsysviewer/issues/396).

## December 14 installed frame feedback and Python retention

**Cause reproduced.** The [development pair and receipt](../development_data.md#december-14-frame-feedback-and-closed-notebook-views)
identify the receiver, software and temporary observers. With MolSysViewer
`61f37ee0` and MolSysMT `600e76ad4`, all 30 scientific cycles passed in
one kernel. The witness was the only open view, yet one closed instance
survived after collections 2 through 30. All 29 observations identified
the view recovered in cycle 2. Its runtime ID matched the native frame
trace for that cycle. Both retired controllers and their tracked native
structures, models, axes and buffers were collected in every cycle.

A snapshot after writing the second ledger entry found two paths to the
same Python object. Both `sys.last_traceback` and IPython's `InteractiveTB`
held the widget callback frames. At each subsequent observation the
`self` in the saved inbound frame was the same recovered view. The
`trajectory_frame_changed` event carried `frame` and `navigation_revision`.
The comm callback attempted to acquire an occupied scene lock and raised
`SystemEditPendingError`. The ipywidgets dispatcher reported that exception
to IPython. Closing the widget could not release an exception owned by
the shell. The historical December 11 counts alone cannot establish
which instance or exception survived that run.

**Controlled replay.** Two fresh IPython kernels received the same stop
event for frame 2 through the widget dispatcher while another thread
held scene ownership. The original wheel retained the closed view in
the traceback and left Python playing at frame 0. With MolSysViewer
`36765dd9`, the subscriber observed frame 2 and stopped playback on the
owner loop. There was no exception and the weak reference cleared. Both
kernels verified installed files on entry and exit. This forced ordering
isolates the callback without browser timing.

**Correction.** The [contention tests](../../tests/test_frame_feedback_ownership.py)
exercise the same dispatcher, legacy feedback, replacement, seek, close,
a future revision and a newer receipt on the same navigation. A busy
widget with a running owner loop queues feedback until unlock. It
checks the molecular projection, navigation revision and arrival order
again under ownership. A stale receipt cannot advance the accepted order.
Ordinary conflicting scene commands and widgets without an owner loop
retain their sender-side rejection. MolSysViewer leaves the shell's
exception history intact.

**Short notebook check.** The [live lifecycle test](../../tests/_jupyter_widget_lifecycle.py)
confirmed that the independent view stayed open while the other view
was collected. Its own weak reference and that of a recovered session
cleared after closure. The restored selection and frame were preserved.

**Full browser comparison.** Each arm used one kernel throughout, 30 MSV
saves and recoveries, both popups, the same independent 1TCD witness
and ten seconds of active playback per cycle. All session hashes matched
their respective ledgers. The installed observer verified 1,823 loaded
modules on each recovery. Neither browser run recorded a page error.
The receiver's functional pass alone cannot establish collection.

| Check after collection | Original `61f37ee0` | Corrected `36765dd9` |
| --- | ---: | ---: |
| Scientific cycles passed | 30/30 | 30/30 |
| Cycles retaining any closed Python view | 29/30 | 0/30 |
| Cycles with one open witness | 30/30 | 30/30 |
| Cycles releasing both monitored native models and buffers | 30/30 | 30/30 |
| Minimum distinct frames during playback | 6 | 7 |
| Browser elapsed time, seconds | 2,261.228 | 2,274.427 |
| JS heap used, MiB, cycles 1 → 30 | 67.13 → 99.43 | 67.03 → 99.53 |
| DOM nodes, cycles 1 → 30 | 21,224 → 88,968 | 21,142 → 88,886 |
| Event listeners, cycles 1 → 30 | 28,789 → 240,200 | 28,792 → 240,203 |

**Remaining scope.** Both runs added 67,744 DOM nodes and 211,411 event
listeners between those samples. The [matched toolbar comparison](#matched-cell-toolbar-control)
motivated the [browser investigation](#december-14-browser-retaining-paths)
below. The original pre-save frame failure lacks the packet chronology
needed to associate it with the Python race.

## December 14 browser retaining paths

**Two paths reproduced outside MolSysViewer.** The [paired diagnostic](../development_data.md#december-14-browser-heap-comparison)
used MolSysViewer `36765dd9` with MolSysMT `600e76ad4` in JupyterLab 4.6.6.
Each browser ran three full scientific cycles with both popups and ten
seconds of active playback per cycle on a single kernel. Only the second
server disabled `@jupyterlab/cell-toolbar-extension`. Both arms verified
the served setting, the installed inputs, all three session digests and
the eight live notebook cells. All six cycles passed with at least nine
distinct frames per cycle, zero page errors and zero retained closed
Python views. Each cycle collected the two retired molecular controllers,
models, coordinate axes and buffers. The independent witness stayed live.

| After collection, cycles 1 → 2 → 3 | Ordinary host | Cell toolbar disabled |
| --- | ---: | ---: |
| DOM nodes | 21,147 → 23,483 → 25,809 | 18,531 → 18,545 → 18,559 |
| Event listeners | 28,792 → 36,083 → 43,373 | 20,634 → 20,635 → 20,635 |
| Used JavaScript heap, MiB | 67.12 → 69.77 → 68.80 | 65.98 → 67.61 → 65.59 |
| Detached cell toolbars | 9 → 18 → 27 | 0 → 0 → 0 |
| Detached command buttons | 54 → 108 → 162 | 0 → 0 → 0 |
| Closed widget models reached through kernel signals | 10 → 20 → 30 | 10 → 20 → 30 |
| Detached output and presentation elements together | 4 → 8 → 12 | 4 → 8 → 12 |

**Cell lifetime.** At cycle 3, every detached cell toolbar on the
ordinary host had a path through a connected code cell. Its `_disposed`
signal still held an anonymous slot. The closure led to the toolbar item
list, six command widgets, their nodes and the detached toolbar. All
eight cells stayed connected. Disabling this extension removed the
observed toolbar paths and reduced the increase in listeners from 14,581
to one. This is a diagnostic configuration. Keep the ordinary host for
candidate checks.

**Kernel lifetime.** With either setting, a live kernel's `_statusChanged`
signal reached disposed comm handlers. Their bound close callbacks reached
closed widget models. The resolved `state_change` promise led to an
`AnyView` directly or via a child view's `options.parent`. At cycle 3,
each arm still held all ten closed models from cycle 1 and all ten added
in cycle 2. Fifteen of the 30 were `AnyModel` instances. The six closed
canvas outputs matched six runtime IDs in the frame trace. The six
presentation elements referenced those outputs by model ID. These are
widget objects in the notebook page. The native molecular weak references
had already cleared.

**Method and limits.** Chromium memory counters precede each snapshot.
The inspector verified independent reachability of the signal table and
its live key before following the corresponding WeakMap value. Traversal
excluded weak edges, the injected inspector script and the test's
`__long*` properties. Heap node IDs apply within a single snapshot.
Cross-sample matching used hashes of model IDs after checking them
against the comm IDs. The paths establish reachability. They do not
measure exclusive retained bytes, a long-term plateau, or retention after
a kernel restart. The [30-cycle run](#december-14-installed-frame-feedback-and-python-retention)
had no heap probes and remains the longer functional control.

**Next.** Keep [Forgejo #36](https://git.uibcdf.org/MolI/molsysviewer/issues/36)
partial. The historical pre-save frame observation still lacks a causal
trace. For a future host fix, repeat the relevant small control below
before repeating the paired scientific sample. Require collection of old
elements and models as well as correct playback, recovery and witness
state. Keep host signal management in JupyterLab. Do not disconnect
kernel signals from MolSysViewer or change users' extension settings.

### JupyterLab 4.6.7 and 4.7.0

**Both paths reproduced.** The [installed version comparison](../development_data.md#jupyterlab-version-comparison-on-december-14)
repeated the three host controls below on each new release. All six
workloads completed with zero page errors. Each sample followed two
Chromium collections. The table gives the final counts after nine
executions of the corresponding control.

| JupyterLab | Detached toolbars | Detached buttons | Detached toolbars with extension disabled | Closed models in the minimal widget control |
| --- | ---: | ---: | ---: | ---: |
| 4.6.6 | 18 | 108 | 0 | 9 |
| 4.6.7 | 18 | 108 | 0 | 9 |
| 4.7.0 | 18 | 126 | 0 | 9 |

The December 14 search of JupyterLab, ipywidgets and AnyWidget issues
and pull requests found related reports without an exact match for
these paths. [JupyterLab #19370](https://github.com/jupyterlab/jupyterlab/pull/19370)
and its [4.6 backport](https://github.com/jupyterlab/jupyterlab/pull/20292)
cover cell and notebook disposal. [#20760](https://github.com/jupyterlab/jupyterlab/pull/20760)
reuses a DOM range during overlap checks. [#18531](https://github.com/jupyterlab/jupyterlab/pull/18531)
concerns subshell resources. [#20819](https://github.com/jupyterlab/jupyterlab/pull/20819)
changes the application's default comm scheduling. The installed schema
changed from `perCommTarget` to `disabled` in 4.7.0. The two browser
paths persisted. The effect of this setting on playback ordering remains
untested.

**Independent minimal checks.** The [clean notebook runs](../development_data.md#minimal-jupyterlab-reproducers)
below used only JupyterLab and ipykernel in fresh Python environments.
The scripts in the two published reports were tested separately in new
notebooks on separate servers. The console counts agreed with the
independently traced heap paths. Each test waited for collection of an
unrelated object. The browser was headless Chrome on Linux. Other
browsers and manual DevTools interaction remain untested.

The original nine-execution controls also passed without molecular
packages. The text-only notebook had 17 newly detached toolbars after
the baseline. The separate AnyWidget control collected all nine Python
widgets, ran all nine cleanup functions and retained all nine detached
elements. That control illustrates the effect on widget users. The
comm report below uses a connection directly to isolate the host path.

### JupyterLab report on detached cell toolbars

Published as [JupyterLab #20853](https://github.com/jupyterlab/jupyterlab/issues/20853)
on December 14, 2026.

**Changing the active cell keeps old toolbars reachable through cell disposal callbacks**

The cell toolbar stays visible on the active cell, but the previous
toolbars remain reachable after garbage collection. This happens while
the same two cells stay open, without executing any Python code.

We reproduced this on Ubuntu 26.04.1 with JupyterLab 4.7.0, Python
3.14.10 and ipykernel 7.4.0 in Chrome 158.0.8127.88. Only JupyterLab
and ipykernel with their dependencies are needed. Use a fresh local
environment and a disposable server. The flag exposes the application
object to the browser console for this test only.

```bash
python -m pip install jupyterlab==4.7.0 ipykernel==7.4.0
python -m jupyterlab --expose-app-in-browser
```

Open a new Python notebook, make sure it contains two empty code cells
and select the first. Wait for the kernel to be idle. Keep the notebook
active and run the following in Chrome DevTools **Console**.
Leave the default cell toolbar enabled. The snippet switches between the
two cells ten times and keeps only weak references to their old toolbars.

```js
await (async () => {
  const notebook = window.jupyterapp.shell.currentWidget.content
  if (notebook.widgets.length < 2) throw Error('Create two code cells first')
  const bars = []
  const control = new WeakRef(document.createElement('div'))
  for (let i = 0; i < 10; i++) {
    const bar = notebook.activeCell.node.querySelector('.jp-cell-toolbar')
    if (!bar) throw Error('Wait for the active cell toolbar')
    bars.push(new WeakRef(bar))
    notebook.activeCellIndex = notebook.activeCellIndex === 0 ? 1 : 0
    await new Promise(done => setTimeout(done, 150))
  }
  window.checkBars = () => ({
    controlAlive: !!control.deref(),
    detached: bars.filter(ref => ref.deref()?.isConnected === false).length
  })
  return 'Ready to collect garbage'
})()
```

Wait for **Ready to collect garbage**. In DevTools **Memory**, use
**Collect garbage** twice, then return to **Console** and run
`window.checkBars()`. Avoid inspecting the elements during the test.
If `controlAlive` is true, collect again in a later task. Treat a run
with a surviving control as inconclusive.

**Expected.** Once collection has run, retired toolbars should be
collectible while the notebook and both cells remain usable.

**Observed.** We measured `{controlAlive: false, detached: 10}` with one
toolbar still attached. A subsequent heap snapshot gave the same result.
All ten detached toolbars and 70 command buttons were reachable from
the two live cells through their disposal signals, callback environments
and toolbar item lists. A separate test reproduced the growth by repeatedly clicking
**Run this cell and advance** and returning to the previous cell. Disabling the cell toolbar extension in a
separate server eliminated those toolbar paths.

The [tracker creates items for the active cell](https://github.com/jupyterlab/jupyterlab/blob/v4.7.0/packages/cell-toolbar/src/celltoolbartracker.ts#L189-L218)
and [disposes the old toolbar](https://github.com/jupyterlab/jupyterlab/blob/v4.7.0/packages/cell-toolbar/src/celltoolbartracker.ts#L270-L282).
The [factory connects cleanup to the supplied widget](https://github.com/jupyterlab/jupyterlab/blob/v4.7.0/packages/apputils/src/toolbar/factory.ts#L351-L370).
Could the item list and its subscriptions follow the lifetime of the
toolbar even when the cell outlives it?

The reporter credits GPT-6.3-Astra for AI assistance in drafting this issue
and preparing the reproducer. The measurements come from automated Chromium
runs with DevTools Protocol garbage collection.

### JupyterLab report on disposed widget comms

Published as [JupyterLab #20854](https://github.com/jupyterlab/jupyterlab/issues/20854)
on December 14, 2026.

**Disposed CommHandler instances remain reachable through kernel status callbacks**

A live kernel connection retains disposed comms after their IDs have
been removed from its registry. This can also keep callback targets
such as closed widget models alive for the duration of a notebook session.

We reproduced this on Ubuntu 26.04.1 with JupyterLab 4.7.0, Python
3.14.10 and ipykernel 7.4.0 in Chrome 158.0.8127.88. Only JupyterLab
and ipykernel with their dependencies are needed. Use a fresh local
environment and a disposable server. The flag exposes the application
object to the browser console for this test only.

```bash
python -m pip install jupyterlab==4.7.0 ipykernel==7.4.0
python -m jupyterlab --expose-app-in-browser
```

Open a new Python notebook, make sure it contains two empty code cells
and select the first. Wait for the kernel to be idle. Keep the notebook
active and run the following in Chrome DevTools **Console**.
This uses the kernel connection directly. It disposes each comm without
opening it or sending messages. No widget extension is required.

```js
(() => {
  const kernel = window.jupyterapp.shell.currentWidget.sessionContext.session.kernel
  const refs = []
  const control = new WeakRef({})
  for (let i = 0; i < 10; i++) {
    const comm = kernel.createComm('lifetime-test')
    comm.dispose()
    if (!comm.isDisposed || kernel.hasComm(comm.commId)) throw Error('Still registered')
    refs.push(new WeakRef(comm))
  }
  window.checkComms = () => ({
    controlAlive: !!control.deref(),
    disposedStillAlive: refs.filter(ref => ref.deref() !== undefined).length
  })
})()
```

Once the snippet has finished, use **Collect garbage** twice in DevTools
**Memory**. Then run `window.checkComms()` in **Console**. If
`controlAlive` is true, repeat collection in a later task. A surviving
control makes the result inconclusive. A **Still registered** error
would be a different failure.

**Expected.** Disposed and unregistered comms should be collectible
while the kernel remains connected.

**Observed.** We measured `{controlAlive: false, disposedStillAlive: 10}`.
The result persisted after taking a heap snapshot. All ten handlers
were reachable through the live kernel's status signal and callbacks
capturing the handlers. In a separate test involving real widgets,
these handlers retained closed models via their bound close callbacks
even after the Python objects had been collected.

The [constructor subscribes to status changes](https://github.com/jupyterlab/jupyterlab/blob/v4.7.0/packages/services/src/kernel/comm.ts#L35-L48).
The [dispose method](https://github.com/jupyterlab/jupyterlab/blob/v4.7.0/packages/services/src/kernel/comm.ts#L277-L281)
handles subshell cleanup and delegates disposal. Could each handler
disconnect its status callback on disposal while keeping restart
handling for active comms?

The reporter credits GPT-6.3-Astra for AI assistance in drafting this issue
and preparing the reproducer. The measurements come from automated Chromium
runs with DevTools Protocol garbage collection.

## December 11 installed development pair

The [installed receiver](../development_data.md#december-11-installed-jupyter-and-documentation-checks)
passed 30 cycles in 2,267.48 seconds on MolSysViewer `61f37ee0` and
MolSysMT `600e76ad4`. One kernel retained its identity, PID and process
birth. All 30 MSV digests matched the native ledger. Each cycle observed
at least three distinct frames in ten seconds of playback. The original
pre-save assertion passed in every cycle. There were zero page errors.

The 3,983-atom witness stayed open. After each collection, both retired
62-atom controllers, structures, models, coordinate arrays and 3,720,000-byte
buffers were unreachable through the monitored weak references. Python
reported one open view throughout, but two total view instances after
collection in cycles 20–30. Kernel RSS ranged from 448.94 to 542.52 MiB.
The [December 5 ledger](../development_data.md#december-5-installed-linux-preflight)
recorded one instance throughout with the same receiver revision and
a different MolSysViewer build. The counts alone cannot identify which
closed instance survived each observation.

| Chromium 158.0.8127.88 after collection | Cycle 1 | Cycle 10 | Cycle 20 | Cycle 30 |
| --- | ---: | ---: | ---: | ---: |
| JavaScript heap used, MiB | 67.36 | 79.27 | 89.45 | 99.41 |
| Backing storage, MiB | 30.29 | 30.40 | 30.54 | 30.67 |
| DOM nodes | 20,935 | 41,959 | 65,314 | 88,674 |
| JavaScript event listeners | 28,790 | 94,400 | 167,300 | 240,200 |

The same-day plain notebook ran nine executions without molecular or
AnyWidget imports in its kernel. DOM nodes went from 8,432 to 12,813,
listeners from 15,767 to 29,534 and heap use from 25.13 to 27.85 MiB.
The workload differs from the molecular one. Subtracting the totals
would give a misleading estimate of MolSysViewer's contribution.

Keep aggregate retention open. The [matched toolbar comparison](#matched-cell-toolbar-control)
identified a host contribution on the earlier source pair. Trace the
extra closed Python instance and the remaining browser references
independently before attributing growth to a particular owner.

### Same wheels in a kernel without a web client

The [December 11 control](../development_data.md#december-11-trajectory-scale-and-kernel-control)
used the same two wheels and the prolonged workload from MolSysMT
`45b0a46f3`. A single ipykernel ran all 30 cycles with `display()`,
the 1TCD witness, the 5,000 pentalanine structures, native distances,
the rejected stale edit, Buch interactions and exact MSV recovery.
There was no browser or popup. Python advanced explicitly to index 1
and wrote the session synchronously. The playback cells ran without
waiting for rendered frames.

Each created and recovered instance had a weak reference keyed by cycle
and phase. After each collection all retired references were dead. The
only live view was 1TCD. The sum of cycle times was 257.37 s and kernel
RSS ranged from 452.65 to 458.23 MiB. The installed receiver checked
1,823 loaded modules at exit. This narrows the reproduction conditions.
It cannot distinguish the browser, live capture, timing or popup effects.
The original aggregate counts cannot identify the extra instance retroactively.

The [December 14 comparison](#december-14-installed-frame-feedback-and-python-retention)
used the `retained_views` ledger added in
[MolSysMT 8f4fab983](https://git.uibcdf.org/MolI/molsysmt/src/commit/8f4fab9830828da93b0d611d2a4684c9b7e18dbb)
to identify each survivor by cycle, phase, runtime ID and closed state.
Use `record_loaded` for passive host observations
and keep the six-module installed check for scientific receiving.

## Original diagnosis

**Qualification correction — 2026-11-14:** the original report described a
recovered frontend stuck at structure zero. Exact reinspection of the retained
failure, notebook body and matching original receiver source disproves that
attribution. The [closeout record](../prolonged_receiving_closeout_20261114.json)
retains original hashes, sources and the corrected phase. The raw evidence and
older receipt payload are unchanged; its dated annotation narrows the claim.

Campaign `259` completes eight cycles, then its ninth Python recovery cell
fails on line 2, `assert v.player.index==1, v.player.index`, with value `0`.
This is before `save_session_async`, `load_session`, display or any ninth-cycle
recovery comparisons. The browser times out inside `marker('LONG_RECOVERED_9')`;
the next recovered-surface wait, `bind(page,3)` and frame-1 assertion have not
been reached. Its catch observation reads the previously bound controller.
That connected offscreen controller at frame zero is not established as the
recovered View. No ninth recovered-frame loss or successful ninth-cycle Python
recovery is proved. The original Python error also explains why its marker
could not appear; the cause of the Python frame disagreement remains unknown.

The original receiver source `74aeffede0b7ff35c3cc4b7513b73b3b670b5a57` has
SHA-256 `9827067a7421bf5b627282db93c1edd68bcf353ea901262fd5a09eb8c3fa4b36`,
matching the retained input manifest. Failure JSON SHA-256 is
`a618285066b0a031ca843281cd718b184cf7df527af008ee45d74789ec939f83`.
MolSysViewer source is `cb326235b3377185b18a17c7f59c71fd53cdab2a`; the run
retains 10,890 unchanged selected inputs, exits 1 after 462.55 seconds, has
no resource stop and retires all 26 owned processes. Those outer labels alone
do not qualify every inner scientific source; #364's bounded review applies.

The actual unresolved observation is a pre-save Python index of zero after
earlier canvas/popup frame-1 predicates. Original packet ordering, authority
and timing were not captured, so do not assign it to hidden initialization,
late feedback or a scientific-data defect. Keep related #331/#332/#314/#307/
#224 and MolSysMT #615 distinct unless a causal comparison establishes a link.

## Required next receiving

MolSysMT #754 owns the receiver's failure classification: retain the Python
error, phase actually reached, expected widget/surface and actual controller
identity. Its opening includes the exact original traceback and requests real
Jupyter negative controls. The owner has closed it in published commit
`c4fa8552e9696ee225dd9abd51be4e2e441228c4`; it reports 72 selected pytest
passes and distinguishes real Jupyter from synthetic controller controls.
[Independent receiving](../receiver_754_independent_receiving_20261114.json)
now passes all 72 selected tests with those committed tools. Their real
plain-Jupyter and synthetic controller scopes remain explicit; the original
pre-save frame cause is still unestablished.
Do not increase deadlines, repair-seek, suppress
the Python precondition or silently retry to make it pass. Receive that
instrumentation, then distinguish pending communication from a lost/newer
frame intention under the existing scene-authority contract. #394's real
layout counterexample establishes that a native model-index getter can become
true before the applied trajectory publication. Audit whether the historical
prolonged checks waited for native state, applied state or Python authority,
and prove the surface identity before linking that result to #354. This is a
new discriminating hypothesis, not a cause assigned to the unrecorded original
message ordering.

Reinspection of the exact original `74aeffede` receiver (matching the hash
above) and committed `c4fa8552` shows that both `frame()` helpers still wait
on the native index. The old path also lacks the later explicit controls-focus
receipt and viewer-ID binding. The current receiver adds those protections and
typed execution diagnostics, while the independent Python pre-save assertion
remains. Observe Python authority separately before classifying a future
disagreement as pending or lost; do not infer that either source comparison
explains the original cycle-nine ordering.

## Later successful scopes

Receiver `66273e4d` completes fifteen cycles with visible, uniquely matched
recovered widgets before a shared-pressure stop. Current canonical receiver
`429d7494` completes thirty same-kernel recovery/playback cycles on `a72c92ba`
and Mol* 5.13.1 with exact declared scientific/native bytes, independent
witness data/camera, both popups and unchanged scientific assertions. The
[current receipt](../molstar_qualification_followup_20261114.json) preserves
those successes. They qualify their inputs and do not reconstruct the original
pre-save message ordering. #354 and broader E2 acceptance remain open;
installed, native Qt and postponed human scopes stay separate.

The later committed diagnostic receiver `c4fa8552` also passes one complete
molecular cycle in `receiver-754-molecular-873`, on MolSysViewer `a8fc5273`
with the unchanged `aee7aa65` scientific/native snapshot. It retains the
independent Python pre-save assertion, both popups, recovery, active playback
and native retirement. A prior resource-interrupted attempt remains uncredited.
The [independent receipt](../receiver_754_independent_receiving_20261114.json)
records both outcomes and actual kernel imports. This confirms the new
diagnostics can receive real molecular work; it does not reconstruct the
original cycle-nine order or extend the earlier thirty-cycle result to this
source.

## Current-source passive authority diagnostic — 2026-11-16

`prolonged-current-authority-937` selects the exact `bc5a9297` scientific and
receiver source with original ipykernel 7.4.0 in the generated kernelspec. It
adds a bounded public `on_frame_change` observer and records Python state
immediately before the unchanged pre-save assertion; the original owner
browser, frame predicates, popups, recovery and deadlines remain unchanged.
The supervisor stops it after 43.85 seconds when global swap-out reaches
89,731,072 bytes in one sample. Available RAM is 14.16 GiB; this is a global
activity trigger, not an observed out-of-memory error or attribution to another
process. All 9,983 selected inputs remain unchanged and all 26 owned processes
retire. There is no pre-save receipt or JUnit result. The supervisor child's
zero exit is not a passing test, and no loaded-kernel or cycle acceptance is
inferred. Keep the failed/interrupted private records and postpone this
unchanged diagnostic while shared swap pressure is active.

## Dedicated hosted receiving prepared — 2026-11-16

The expanded Linux-only source diagnostic selects the owner's existing
`test_actual_jupyter_prolonged_popup_controls`: one complete 5,000-structure
cycle, both popups, the unchanged independent Python pre-save assertion,
recovery, active playback and native retirement. MolSysMT confirms that its
launcher prepends the checkout to PYTHONPATH and needs the same source's
native backend there; the isolated runner prepares an editable/in-place
build and retains actual import/hash records. It does not copy an unrelated
old binary into new scientific sources. JS units/types and the four affected
browser owners remain separate steps. The original full default matrix is
unchanged. This checkpoint is prepared, not yet dispatched or received;
current-source one-cycle success would not reconstruct the original cycle-nine
message order or replace the thirty-cycle/installed/human scopes. See the
[four-issue receipt](../residual_four_issues_receiving_20261116.json).


## Hosted preparation outcomes — 2026-11-16

First diagnostic `43786553755` fails workflow preparation; the focused browser
suites do not run and the prolonged pytest command executes zero cases.
Successor `43790196548` passes the audit but the unchanged installed Rust
validator rejects its editable distribution; the new prerequisite fence
correctly skips all browser/Jupyter consumers. Neither receives this issue.
[#399](../archive/focused_source_diagnostic_preparation.md) owns those corrections; the
[four-issue receipt](../residual_four_issues_receiving_20261116.json) preserves
both failures and the next bounded dispatch independently of product evidence.

Run `43791283994` now reaches the owner's selected pytest case but exits before
starting its server/kernel: the launcher uses absent `/usr/bin/node` instead
of the available Conda Node. MolSysMT #767 owns portable executable selection;
no cycle or Python pre-save observation is received. The independent full
MolSysViewer Jupyter guard passes six stopped/restored and eight moving
captures, which does not receive this distinct prolonged case.

Exact comparison of original `cb326235` with current `84da6b60` finds identical
bytes for `player.py`, the trajectory-intent and trajectory-sync modules, and
Python's `trajectory_frame_changed` branch. The existing follower fast path
was only factored into a shared predicate for contextual UI. These inspections
do not establish the old packet order or justify claiming a new frame-authority
repair. The separate owner receiver now observes actual control focus and
viewer identity; receive it after the executable boundary is corrected.

MolSysMT publishes that correction in `4b0b1f8a`. Independent consumer `961`
passes all 94 CLI/runtime controls, with an actual explicitly selected Node
22.23.4 version probe. Its frozen 3,722-file source matches Git; production,
addon, dependencies and native inputs are unchanged from received `b8c798474`.
This unblocks a new actual cycle; it does not receive one or reconstruct the
old cycle-nine order. The next diagnostic exports the selected Conda Node and
preserves its safe version/path record.

## Current complete owner cycle received — 2026-11-16

Hosted `43796373853`, source `e3fefadc` / MolSysMT `4b0b1f8a`, passes the
canonical owner case: one 62-atom/5,000-structure cycle, actual Next focus and
both popups, the unchanged Python pre-save index-1 assertion, coherent session
recovery, independent witness, ten seconds of native active playback and
retirement. Native JUnit is 1 passed / 0 failed/errors/skips; the receiver takes
73.77 s and retains 189 frame observations. Node 22.23.5 is selected explicitly
from Conda; kernel origins prove ipykernel 7.4.0, Python 3.14.10, exact owner
sources and the newly built in-place Rust backend. The ZIP's five pytest
`current` aliases are identical duplicate files, not extra cycles.

The [current receipt](../residual_four_issues_receiving_20261116.json) retains
both original ZIPs and their GitHub-matching hashes. The same overall diagnostic
fails two independent scopes: plot exported-HTML initialization and a moving
Python session capture in the other Jupyter entry. Those do not erase or extend
this one-cycle receiving. The old cycle-nine ordering, full current thirty-cycle
qualification and candidate/installed/human exits remain separate; do not mark
the historical cause repaired merely because this case now passes.

## Current thirty-cycle authority receiving — 2026-11-16

Local `986` receives one original owner cycle on published MolSysMT `4b0b1f8a`
and MolSysViewer `b8461576`, followed by `987`'s **30/30 complete cycles in one
unchanged kernel**. The original browser, phase predicates, Python pre-save
assertion and 2,400-second browser allowance remain intact. A private wrapper
selects original ipykernel 7.4.0 and adds bounded weak public-frame callbacks
and an observation immediately before that assertion; it does not wait for
Python authority, repair-seek, retry, hold communication or change deadlines.
Every cycle records Python `4999 -> 0 -> 1`, with index 1 before saving. Both
popups, independent session recovery and the witness remain correct; each
cycle receives at least ten seconds of actual playback and six distinct
frames. Every created/recovered native object retires under the owner's
existing lifetime assertions.

The complete browser campaign takes 2,039.586 seconds; pytest passes its one
case in 2,049.06 seconds. The 4-CPU/4-GiB, zero-swap scope has no resource stop,
keeps all 9,997 selected inputs unchanged and retires all 27 owned processes.
Summed process RSS peaks at 3,581.5 MiB; this is not a universal memory bound.
Node 22.23.4 and its physical binary hash are recorded. The launcher metadata
still describes ipykernel 7.3.0 in the legacy prefix; each actual kernel trace
proves the isolated 7.4.0 import. This is source-composition receiving, not a
shared-prefix upgrade or clean installed qualification.

The owner retains 182 page-error observations with exactly the same message
and first stack frame as its independent plain-Jupyter debugger baseline.
Its existing exact-fingerprint assertion passes; do not call this zero-error
browser receiving. Original observations and traces are preserved privately
in the [consolidated receipt](../residual_four_issues_receiving_20261116.json).

This establishes current prolonged non-recurrence beyond the original ninth
cycle, not its lost packet order or a demonstrated production repair. Keep
#354 partial and the historical cause unknown; final-candidate, installed,
native Qt and postponed human acceptance remain distinct.

## November 26 current-source receiving

[Forgejo #36](https://git.uibcdf.org/MolI/molsysviewer/issues/36) receives the
unmodified MolSysMT owner guard from
`853e97600c26e8324c4bc0816558c7e8a8b254d6` against MolSysViewer
`e78aac659f2e7c75b259f16ce77229461fa47aed`, Mol* 5.13.1, ipykernel 7.4.0,
Conda Node 24.22.3 and Chrome 158.0.8127.36 with software WebGL2.

The first one-cycle attempt stops in the kernel's cgroup observation before
the molecular load. Its dedicated service did not expose `cpu.max`. Enabling
the CPU controller for that service with an 800% quota exposes the actual
limit. CPU affinity is restricted to logical CPUs 0–7, with 6 GiB memory,
zero swap and a 256-task limit. The original owner code, deadlines and
scientific conditions are unchanged.

The corrected local route passes the one-cycle owner check in 85.23 seconds.
It observes the real 62-atom by 5,000-structure system, both popups, the
Python index-1 pre-save assertion, independent session recovery, ten
distinct frames across 10.20 seconds of active playback, and native
retirement with the independent witness retained. Actual kernel origins
match the frozen MolSysMT native extension and add-on.
The isolated service reaches 1,928,458,240 bytes of charged memory and retires
with zero swap and no host stop. The private result digest is
`ef40b684bb6d4feb409cc18219140affa0ed66ec6d730fafe6651bbc47f349fd`.

### Thirty cycles on one kernel

The same unmodified owner guard passes 30/30 cycles in one JupyterLab 4.6.6
kernel with the same identity, PID and process birth throughout. The browser
run takes 1,788.989 seconds, with ten-cycle blocks of 590.120, 591.959 and
587.117 seconds. Pytest passes its one case in 1,794.51 seconds with no failures,
errors or skips. Actual kernel import receipts match the frozen MolSysViewer,
MolSysMT, ABI3 extension and MolSysMT add-on in every cycle.

The canvas popup and notebook synchronize to structure 1 before the original
Python pre-save assertion. The Studio popup also opens and closes correctly.
Each session recovers in a separate view, with at least 10.0386
seconds of native playback, 18 draws and nine distinct frames observed per
cycle. The independent witness remains unchanged and is the only view retained
after each cycle. The retired molecular controllers, models and arrays all
pass the owner's weak-reference collection checks. Chrome emits zero page
errors during the campaign and during its independent plain-notebook check.

The service peaks at 2,635,927,552 charged bytes (2.45 GiB). Host available
memory stays above 19.26 GiB, swap activity and full memory pressure are zero,
and the owned service is inactive after completion. Kernel RSS is 475.83 MiB
at cycle 1, 480.24 MiB at cycle 30 and 481.16 MiB at its sampled peak.

| Browser metric after collection | Cycle 1 | Cycle 10 | Cycle 20 | Cycle 30 |
| --- | ---: | ---: | ---: | ---: |
| CDP JavaScript heap used | 85.19 MiB | 95.51 MiB | 105.71 MiB | 115.71 MiB |
| CDP embedder heap used | 19.85 MiB | 34.81 MiB | 52.03 MiB | 68.47 MiB |
| CDP backing storage | 40.05 MiB | 40.17 MiB | 40.30 MiB | 40.44 MiB |
| CDP DOM nodes | 21,232 | 42,256 | 65,616 | 88,971 |
| CDP JavaScript event listeners | 29,573 | 95,184 | 168,084 | 240,984 |

The browser still accumulates DOM nodes and listeners after collection.
The per-cycle lifetime checks prove retirement only for the observed
molecular objects. This run provides functional non-recurrence through
cycle 30. The historical cause of the frame mismatch remains unknown, and
E2's aggregate memory comparison and the exact installed candidate remain
open. The separate host-only control below informs the memory comparison.

| Private receipt | SHA-256 |
| --- | --- |
| Browser result | `e65a847de15405c3b641202bb9e57a77fe7b8bb0cb758cb833ca6f19b086af29` |
| Owner JUnit | `d96f4c58386a64aabeed47776292ba70559bab7559c0dc30cadd883edfeb3622` |
| Resource envelope and exit | `f4e2073003fd965ed9b7787a03db3791acd8e27655d9bcf1f678dcb42aeeaeff` |

### Plain JupyterLab memory control

The owner's `test_actual_plain_jupyter_memory_baseline` passes in 14.18
seconds on the same JupyterLab 4.6.6, Chrome 158.0.8127.36 and ipykernel 7.4.0.
With the default host settings, the same cell runs nine times and clears its
output each time. The kernel receipt confirms there are no imports of
MolSysViewer, MolSysMT, the add-on or AnyWidget. After collection, CDP counts
4,404 additional DOM nodes (8,881 to 13,285) and 13,773 additional JavaScript
event listeners (16,517 to 30,290). CDP backing storage changes by 29 bytes.
There are zero page errors and the host settings and installed assets stay
unchanged. The browser result SHA-256 is
`5e2d0682677a00a63893a2a732f90c278b418fd3442994226b129c34ace6892e`.

This repeats host-side growth on 4.6.6 and extends the
[earlier host-control evidence](../jupyter_memory_host_controls_receiving_20261112.json).
The short plain-notebook control cannot apportion all growth in the 30-cycle
molecular run. Retain the measurement under E2 and MolSysMT #723.

The 28 November receipt review finds nearly the same DOM and listener
increments in each of the three molecular blocks. The modest changes in
kernel RSS and backing storage and the explicit retirement of the observed
molecular objects narrow the next diagnostic to browser retention. The
plain notebook confirms a host contribution. Its nine executions and the
molecular run's view, popup and output operations give different exposure to
cell activity, so a subtraction of their totals cannot identify the residual.

### Matched cell-toolbar control

On 28 November, the unchanged MolSysMT `853e97600c26e8324c4bc0816558c7e8a8b254d6`
receiver runs three cycles per arm on MolSysViewer application source
`8fbb17ebf67e2bb714e8d75b2f965af0cd999f15` at checkpoint `d9f5c1fe`.
Both arms use JupyterLab 4.6.6, Chrome 158.0.8127.36, ipykernel 7.4.0 and
Mol* 5.13.1. The served JupyterLab configuration differs only by the addition
of `@jupyterlab/cell-toolbar-extension` to the disabled extensions. Kernel
observations after each of the six cycles match the frozen source imports,
including MolSysMT's native extension and its add-on. The runtime digest is
`fbcbe37b1741f2c70223bc42a8b084cd843d968f03b44cd004dba98b6b375d16`.

Both arms pass all three cycles with both popups, exact frame and coordinate
checks, and session save and recovery. Each cycle observes at least ten
seconds of native playback. The retired molecular controllers, models and
coordinate buffers collect, leaving the unchanged independent witness.
Both arms record zero browser page errors.

| CDP metric after collection | Default, cycles 1 to 3 | Extension disabled, cycles 1 to 3 |
| --- | ---: | ---: |
| DOM nodes | 21,237 → 25,909 (+4,672) | 18,631 → 18,654 (+23) |
| JavaScript event listeners | 29,573 → 44,154 (+14,581) | 21,415 → 21,416 (+1) |
| JavaScript heap used, change | +4.68 MiB | +2.92 MiB |
| Embedder heap used, change | +4.06 MiB | +0.36 MiB |
| Backing storage, change | +0.03 MiB | +0.03 MiB |

The extension accounts for nearly all of the observed DOM and listener
growth in this matched source workflow, consistent with the earlier plain
notebook and molecular controls. The JavaScript heap still grows in the
disabled arm. These short runs leave its retaining paths and long-run plateau
unmeasured. The historical pre-save frame discrepancy remains unexplained.
Keep the ordinary host configuration for the exact installed-candidate
campaign and use these paired measurements to interpret its browser counters.
Retain the existing 30-cycle result for the post-#374 source checkpoint.

The sequential arms peak at 1.88 and 1.87 GiB charged memory under four
logical CPUs and a 6 GiB limit. Both scopes retire with zero swap and no
resource stop. The browser durations are 241.90 and 244.62 seconds.

| Private original receipt | Default SHA-256 | Extension disabled SHA-256 |
| --- | --- | --- |
| Browser result | `9050549792f7f24cba6ddc6fafdd31cd243e3634941812d57e64ef97ffeebf57` | `02d5237bddb9bbfe7e78fe2a681399d2ddacaa234a56779e683aa8a429a332f2` |
| Served configuration | `734b33995a5183f8455a3ebcab1ef66530794519014fd6932178ea66e095e0cf` | `b3b3825ed2836b0d00e3a7b568b0003ee2767a3d73ef378f1cc049ef56c33ce9` |
| Resource envelope | `1c0d2503782d1879a8fd4f7fa209bba8053ae7cb17be48f7c1b4720b40578a73` | `10e5f9f3bc5944ed59a24d0fde4b2e961765adc78b82acc05b71452c3069e898` |
