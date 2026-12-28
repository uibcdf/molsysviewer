# View and Viewer implementation plan

Use the [design](view_and_viewer_work_plan.md) for behaviour and this
page for task order, tests and progress. The current molecular class is
`View`. Read the [engineering rules](engineering_rules.md) and the
contract linked from the selected phase before changing that boundary.

## Current handoff

**Next · [pre-1.0 consolidation](pre_1_0_consolidation_plan.md).**
Follow G5 with the [speed and maintenance review](pre_1_0_speed_and_maintenance_plan.md)
before returning to the human checks in 7.2. Editorial review and the
release pair remain deferred.

**When editorial review resumes**, start MolSysMT at
**Tools → Basic → Convert**. The [preflight](development_data.md#december-25-collection-human-review)
checked the 181L conversions and the composite pentalanine view at
structure 3500. Then review the MolSysViewer examples, public reference and
support claims with the maintainer. Use the [collection tutorial](../docs/content/user/viewer/collections.md)
and [project example](../docs/content/user/export/session.md#saving-a-collection-as-a-project)
for the new workflows. Run `make -C docs html SPHINXOPTS="-W -q"` in
a clean checkout and compare the rendered examples with the notebook.
Record corrections in the affected examples and contracts.

**Work in progress · 7.2.** Thirty of 31 tasks are verified at source level.
The [client checks](#development-reception-on-december-25) cover all
nine consumers. Finish the plan with the
[affected human steps](pre_1_0_human_review.md#tabs-independent-windows-and-project-recovery)
on Nauta through JupyHop with a fresh Ixtlilton kernel. The [review notebook](development_data.md#december-26-project-close-review)
starts with 181L already loaded. Keep the
[earlier observations](pre_1_0_human_review.md) with their original dates.

**Evidence.** The [public examples and add-on checks](#december-26-public-examples-and-add-ons)
include the 181L benzene selection, repeated-frame contact example and
automatic cancellation of a point when leaving its tab.
The [December 26 checks](#december-26-collection-controls)
cover the new controls and project fixes through `58d7d5cf`. The earlier
[feedback and lifecycle checks](#integrated-source-checks) used
`cac84a8ae4f09ad3e64b1863f26ed747c70519a5`.
The [December 24 controls](development_data.md#december-24-collection-windows-and-projects)
cover the GPU, Qt, mixed notebook and recovery. The [December 25 record](development_data.md#december-25-collection-integration)
covers client reception and integration.

## How to resume

1. From the checkout root, confirm the branch, local changes and actual
   input revision. Use the [development setup](../docs/content/developer/dev_setup.md)
   and the package versions selected for the run.

   ```bash
   conda activate MolI_dev@3.14
   git status --short --branch
   git rev-parse HEAD
   python -V
   node --version
   npm --version
   ```

2. Find the first unfinished task with satisfied dependencies. **After**
   lists the tasks that must be verified first. `Start` means no prerequisites.
   When a task is blocked, record why and pick another ready task. Follow
   the linked design and inspect the named sources at the current revision.
   Run the smallest applicable control before editing. When a defect is
   involved, make the guard fail for the recorded reason first.
3. Work in small reviewable changes. Follow the [local delivery route](../AGENTS.md)
   and [receiving rules](engineering_rules.md#receiving-provenance-and-diagnostic-attribution).
   Apply [resource policy](../MOLSYSSUITE_GUIDE.md#resource-aware-execution)
   before builds, browser runs and benchmarks. The commands below are
   separate selections. Use the appropriate host and constraints for each.
4. Update the **State** column and replace the [current handoff](#current-handoff)
   in place when work changes hands. Keep one current entry. Use
   `pending`, `active`, `blocked` or `verified`. A verified row links to
   its evidence. For a reproduction task the expected failure is evidence
   for the reproduction alone. Keep failing development tests with their
   repair for integration.

Use these three fields when replacing the entry.

| Field | What the next developer needs |
| --- | --- |
| Next | Task ID, owner, first file and command, expected observation. |
| Evidence | Tested revision or base and patch, affected files, environment, exact selector, counts including skips, link to the result. Identify browser, installed, human or hosted checks still outstanding. |
| Work in progress | First failing assertion or remaining dependency, who can resolve it, location of unfinished changes and any resources retained for a specific next use. |

Keep reusable runs in the [shared inventory](development_data.md) with hashes.
Follow [temporary resource closeout](temporary_resource_lifecycle.md#task-closeout-record).
No raw notebook credentials or private logs belong in the record.

## Decisions and ownership

| Situation | How to proceed |
| --- | --- |
| Implementation within the design | Choose private module boundaries, test fixtures, local names and scheduling details. Extend existing services. Write the Python operation before the UI that uses it. Update affected contracts with the behaviour change. |
| Design option with a measurable trade-off | Prototype the alternatives under the same inputs. Choose within the stated constraints when one passes the agreed criteria. Record the measurements and the discarded alternative. |
| Product choice outside the agreed behaviour | Bring the maintainer a concrete example, options and recommendation before changing public semantics, destructive defaults, support scope or a persisted format incompatible with existing files. Continue independent tasks. |
| Change owned by another package | Use the [client matrix](view_and_viewer_work_plan.md#integration-matrix) and [component handoff rules](../MOLSYSSUITE_GUIDE.md#shared-stewardship-across-components). MolSysMT owns its form key and tools add-on. Deliver changes there through its PR route. Record the owner, issue or PR and required revision. |
| Failed or unavailable check | Diagnose the first failure. Keep the last working revisions and isolate incomplete changes. Record what can be shown locally and what remains blocked. Reopen a task if its evidence becomes inapplicable. |

## Source and test conventions

In the tables Python paths start at [`molsysviewer/`](../molsysviewer/)
and TypeScript paths at [`molsysviewer/js/src/`](../molsysviewer/js/src/).
The named files are starting points. A new collection service, project
reader and multi-tab tests are deliverables. Record their actual paths
when added. Run commands from the checkout root with the environment
above active. Use the [JS workflow](../docs/content/developer/js_workflow.md)
for locked installation and the [Mol* guide](molstar_compatibility.md)
for native dependencies.

After TypeScript edits, check types and units, then rebuild the runtime
before a fresh kernel, browser or Qt check. Register unit tests in
[`index.test.ts`](../molsysviewer/js/tests/unit/index.test.ts). Register
new browser scenarios in the [runner](../molsysviewer/js/tests/e2e/e2e-runner.ts)
and [build entries](../molsysviewer/js/package.json) as applicable.

```bash
(
  set -e
  cd molsysviewer/js
  npx --no-install tsc --noEmit
  npm run test:js
  npm run build:runtime
)
```

The commands below select existing controls. Extend them or add focused
tests beside them and record the new selectors. Passing a baseline alone
cannot verify a new behaviour. Keep rendered assertions on the actual
canvas and apply the [mutation guidance](engineering_rules.md#5-the-audit-method-mutation)
to protections against regression.

## Phase 0

Repair [the two current failures](view_and_viewer_work_plan.md#two-outputs-in-one-kernel)
before changing the class name. Keep result identity separate from the
output and the request that currently present it.

```bash
python -B -m pytest --receptor=llm -p no:cacheprovider -m "not jupyter_runtime" tests/test_view_presentations.py tests/test_result_plots.py
```

| Task | After | State | Change and evidence |
| --- | --- | --- | --- |
| 0.1 | Start | verified | The [Python guard](../tests/test_view_presentations.py) reproduced an old output closing the child after transfer, even when the next mount reused its request number. |
| 0.2 | Start | verified | The [real notebook guard](../tests/test_result_plots.py) reproduced B in the second cell after a click in the first. The original three-key case remains independent. |
| 0.3 | 0.2 | verified | The [routing run](#routing-and-closure-evidence) verified placement, repeat display, clearing each output in turn and kernel acknowledgement. The unit guard verifies distinct command IDs across mounts. |
| 0.4 | 0.1, 0.3 | verified | The [closure run](#routing-and-closure-evidence) held both a button close and a browser window close until the result had moved. The Python guard also checks close during opening and repeated closure. |
| 0.5 | Start | verified | The [single-view references](#single-view-references) and [client inventory](#client-migration-inventory) fix the inputs and owners for subsequent comparisons. |

For 0.2–0.4 run the live module selection after building. Capture cell,
card key, request, output, child identity, visible canvas, kernel record
and cleanup. Distinguish controlled message delays from ordinary clicks.
Repeat the first command and check the message path after the repairs.

```bash
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm -m jupyter_runtime tests/test_result_plots.py
npm --prefix molsysviewer/js run test:e2e:widget-seam
npm --prefix molsysviewer/js run test:perf
```

### Routing and closure evidence

The initial guards failed on source base `142373cf` as expected. The
Python case lost the same dialanine child after a stale close. The
browser placed B in the second cell after a click in the first. A
separate [envelope test](../molsysviewer/js/tests/unit/widget-envelope.test.ts)
reproduced a duplicate command ID across mounts of the same widget.

The correction ran on Linux in `MolI_dev@3.14`, Python 3.14.10,
JupyterLab 4.6.6, AnyWidget 0.11.0, Node 24.22.3 and Chrome
159.0.8154.58 with SwiftShader. The kernel checked the import paths
and hashes for MolSysViewer, MolSysMT, its Rust extension and PyUnitWizard.
The two live tests passed with five headless cases deselected. The
six results appeared in zero-based cells `[0, 0, 0, 2, 2, 2]` across repeat
display, transfer, output removal and return from a browser window.
An old close was held at the browser send boundary in each transfer.
The kernel verified the molecular result survived with the same handle.
Its current Close view then retired it.

TypeScript type checking, 541 JS units and the real-browser widget seam
passed. The tested runtime SHA-256 was
`db5d8873c759baf8695d5c17ded78f5631643f731dc0708629bc0ae7a72ee0ec`.
The Python selection
covering presentations, plots, routing and add-on endpoints reported
82 passed and four deselected. This evidence is from the development
sources and rebuilt runtime. Installed-pair and visible Qt checks
remain part of their respective phases.

### Single-view references

The [shared inventory](development_data.md#december-15-rendering-baseline)
identifies the unmodified measurements. Both 181L manifests and the
[controller lifetime manifest](development_data.md#december-14-frame-feedback-and-closed-notebook-views)
matched the recorded hashes on 2026-12-23, including the files they cover.

| Reference | Viewport | First mount | Mol* memory before and after capture |
| --- | --- | --- | --- |
| SwiftShader on `2a8aa867` | 800 × 600 | 7.80 s | 206.58 → 364.39 MiB |
| RTX 2080 Ti on `8269af69` | 1920 × 1080 | 13.35 s | 735.72 → 893.53 MiB |

The lifetime receipt for MolSysViewer `36765dd9` and MolSysMT `600e76ad4`
records no retired callbacks and collection of the old structure, model,
axis and buffer. It used a separate Jupyter fixture. In 3.1 repeat the
single-view control and lifetime observations on the same versions,
renderer, scene and viewport as the competing strategies.

## Phase 1

Separate [scene and display lifetimes](view_and_viewer_work_plan.md#lifetime-and-work-in-progress)
under the current name. Keep [panel ownership](addon_panel_widget_contract.md#independent-window-ownership)
and the [scientific boundary](core_and_addon_boundary.md) explicit.

| Task | After | State | Change and evidence |
| --- | --- | --- | --- |
| 1.1 | 0.4 | verified | The [attachment and teardown guards](../tests/test_view_lifecycle.py) load, style, extract, save and reopen 181L headlessly and retry failed attachment. Access to `view.widget` obtains the existing transport or creates its notebook widget once. |
| 1.2 | 1.1 | verified | The [display guard](../tests/test_view_presentations.py) checks the common display surface, suppressed and forced calls and reset after a failed or retired mount. The [real Jupyter guard](../tests/test_result_plots.py) checks one output from `view.show()` and redisplay after clearing it. |
| 1.3 | 1.1 | verified | The [panel-state controls](#view-owned-add-on-state-evidence) cover two views, independent windows, callbacks before display, view-owned prepared results and one current scientific completion or an explicit stale-input report. |
| 1.4 | 1.2, 1.3 | verified | The [suspension controls](#panel-suspension-evidence) exercise saved drafts, retired mounts, pending results, terminal discard and the legacy fallback on the current workspace host. Tab switching and popup target changes can use the same lifecycle. |

```bash
python -B -m pytest --receptor=llm tests/test_view_lifecycle.py tests/test_view_close_failure.py tests/test_visibility_semantics.py tests/test_view_mode_configuration.py
python -B -m pytest --receptor=llm tests/test_addon_panel_endpoints.py tests/test_addon_panel_pending_state.py tests/test_addon_owner_callbacks.py tests/test_managed_system_edits.py
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm tests/test_jupyter_live_capture.py::test_live_jupyter_controller_release
```

### First attachment and display evidence

On base `db4db9ed` the new 181L test initially found six widgets during
load, extraction and session round-trip. It now finds zero before
explicit attachment. The attachment preserves the molecular hint and
the 75% width and 640px height. A failed connector registration frees
both the widget and its layout and allows a retry.
[Standalone HTML guards](../tests/test_standalone_view_ownership.py)
confirm that owned exports allocate no notebook widget and that a
borrowed View keeps its channel.

An [owner-loop guard](../tests/test_addon_owner_callbacks.py) posts from
a worker before display on both asyncio and a real IPython kernel.
It checks the callback thread, fresh context and cancellation on close.
The actual Jupyter controller-release and result guards passed on the
development checkout. With the unified display path, both live result
cases passed again on Chrome with SwiftShader. The final routing
case also cleared its last source output and displayed the same view
with another `view.show()` call. The rebuilt runtime SHA-256 was
`b61b74a8188ae5ba6332c22dc90c88cbc7922424fc377fa6ccd138895ad9670f`.

### View-owned add-on state evidence

MolSysViewer's browser proxy now sends changed keys through the mounted
panel. The view stores each add-on's shared dictionary and sends a
revisioned snapshot to the matching mounts. `view.widget.addon_states`
continues to expose the existing read projection for clients.
[Endpoint guards](../tests/test_addon_panel_endpoints.py) cover unrelated
views, retired mounts, defensive snapshots and independent key updates
from two windows.

On Linux with `MolI_dev@3.14`, the real Chromium/Mol* panel popup test
wrote one value in the primary panel and one in its dedicated window.
It recovered both from a canvas popup and checked state after remount.
TypeScript type checking and 541 JS units passed. The runtime SHA-256
was `d26887ac462d08114c618bd479b756247e61eab0b7d66fe7b91ccf08f64b3090`.
The Python contract, transport and documentation selection passed 608
tests. It skipped the opt-in owner-kernel test and the unavailable legacy
MolSysMT entry point.

BindingMT `de20049f` passed its resolved-panel state test with
MolSysViewer development sources. The
[OpenCASTp control](../tests/integration/test_opencastp_panel_lifetime.py)
ran both cases on OpenCASTp `848f37c`. It calculated 17 cavities for 181L
after the source panel was retired and confirmed the other view's state
and the prepared result handle remained intact. The unchanged source
accepted the result once. A same-frame coordinate edit caused an
explicit stale-input report on remount. Both cases passed in a bounded
Ixtlilton service. Inside the development sandbox, a traced run showed
the worker had finished while the asyncio loop still waited for its
wakeup. The service run confirmed completion without diagnostic timers.

### Panel suspension evidence

The [Chromium workspace check](../molsysviewer/js/tests/e2e/shape-only-workspace-scenarios.ts)
uses a real Python panel. It edits an input, returns to the core workspace
and reopens the panel. The draft returns in one resume delivery. Both
ordinary panel navigation and opening a second window remain usable.
TypeScript checking and 541 JavaScript unit tests passed. The rebuilt
runtime SHA-256 was
`3ad4b6c0489d555f1732db636bb2879b3aef388bfa933f9f8753efa7248be1cc`.

The [endpoint guards](../tests/test_addon_panel_endpoints.py) reject old
actions, retired sends and delayed unmounts after reopening the same
panel. They keep a prepared result through suspension and release it on
endpoint close or add-on disable. An oversized draft reports failure,
preserves the result and permits explicit discard. Legacy panels keep
their current navigation behaviour. The upcoming popup and collection
targets must gate temporary switching on the panel's suspension support.

## Phase 2

Implement the [Python API](view_and_viewer_work_plan.md#proposed-python-experience)
and prepare the [coordinated rename](view_and_viewer_work_plan.md#coordinated-rename).
A local prototype can exercise membership before the paired switch.

| Task | After | State | Change and evidence |
| --- | --- | --- | --- |
| 2.1 | 1.4 | verified | The [Python collection controls](#python-collection-evidence) cover empty construction, order, names, selection, removal, transfer, close and rollback without allocating widgets. |
| 2.2 | 2.1 | verified | The [notebook collection controls](#notebook-collection-evidence) cover implicit ownership, explicit display, output-specific draw acknowledgement, live membership, pinning and redisplay. Each member retains its scene and history. |
| 2.3 | Start | verified | [Nine development checks](#development-reception-on-december-25) recorded. TopoMT confirmed the last outstanding source integration in #202. |
| 2.4 | 2.2, 2.3 | verified | The [paired migration](#class-migration-preview) passed both import orders, conversion, existing-view input, 181L extraction, session recovery, add-on discovery and public inventory checks. Both main branches carry the new class and form. |

```bash
python -B -m pytest --receptor=llm tests/test_new_view.py tests/test_source_records.py tests/integration/test_molsysmt_integration.py tests/test_addon_entrypoint_import_order.py
python -B -m pytest --receptor=llm tests/test_argdigest_public_api.py tests/test_public_api_inventory.py tests/test_public_api_contract.py tests/test_public_entrypoint_contract.py
```

### Python collection evidence

`molsysviewer.Viewer` and `molsysviewer.viewer.Viewer` expose the same
class. The [membership guards](../tests/test_viewer_collection.py)
use dialanine and pentalanine to check independent scene identity and
duplicate titles. They verify that a failed construction or transfer
leaves the existing ownership intact, including a failure creating the
welcome view during a last-member transfer. Closing the active member
selects its right neighbour or its left neighbour, or adds an empty view.
Closing the collection detaches its members. The group is collectible
after Python drops its final reference. MolSysMT recognizes individual
members as `molsysviewer.View` with the coordinated detector. It rejects
the collection as a molecular form.

The combined Python check passed 774 tests with one skip for the older
MolSysMT entry point. The live JupyterLab check and both OpenCASTp panel
lifetime cases passed separately. All 541 TypeScript unit tests and the
Chromium `test:e2e:panel-popup-welcome` suite passed.

### Notebook collection evidence

The first `view.show()` creates a collection. Explicit collection outputs
follow its committed tab. Owned views can use a pinned notebook output.
The [collection contract tests](../tests/test_viewer_collection.py) cover
the absence of a renderer, a reply from a second output, a superseded
mount, endpoint removal and owner collection after the final unmount.
The notebook transport keeps the view alive while a canvas is mounted.
The registration alone no longer holds a retired notebook view in Python.

The collection waits for a fresh Mol* draw at the scene prefix of the selected
view and checks the frame, current scene stamp, output, mount and request
before committing. In JupyterLab the receiving case uses a 22-atom
dialanine view and a 62-atom pentalanine view fixed at frame 2. It exercises
two collection outputs, a pinned output, headless membership retained across
redisplay and a move between live collections. The independent-result
routing case checks that Close view still targets the initiating output.

On source base `42a1d237` with this change in `MolI_dev@3.14`, the
scoped Python run passed 657 tests with three live cases excluded by
the marker selection. Both live cases selected below passed on Chromium,
with frames 0 → 2 → 0 in the collection, a successful transfer and result
cells 0, 0, 0, 2, 2, 2 across the routing exercise. TypeScript type checking
and all 541 JavaScript unit tests passed. The runtime SHA-256 was
`da325d8dee0aeb8854c97af2e34c3a220aab7db169ebfbba18174223222f6fd7`.

```bash
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm tests/test_viewer_collection.py::test_collection_switch_and_redisplay_in_jupyterlab tests/test_result_plots.py::test_live_result_plot_follows_initiating_notebook_output
```

Phase 3 qualifies renderer residency, failed restoration and capture after a
switch. Phase 4 owns popup modes, preserving detached companions during a
move and the mixed-window tests. Phase 5 adapts the native Qt host.

### Client migration inventory

The source baseline on 2026-12-23 uses MolSysViewer `142373cf` and
MolSysMT `eb3afa8784`. The shared development interpreter imported both
checkouts. Dialanine had 22 atoms, class `molsysviewer.viewer.MolSysView`
and form key `molsysviewer.MolSysView`. The lazy top-level export,
`viewer/__init__.py`, the ArgDigest view validator, the public inventory
and the MolSysMT detector all participate.
MolSysMT confirmed class path `molsysviewer.viewer.View` and form key
`molsysviewer.View` on 2026-12-23. It identified `eb3afa8784` for
preparing the diff and will fix the PR base after its documentation
review. The receiving test must also preserve the HTML `IframeMarkup`
form and keep `Viewer` outside the molecular form registry.

| Consumer owner | Local source reference | Disposition |
| --- | --- | --- |
| MolSysMT | `eb3afa8784` | Coordinate form registration, converters and tools add-on in a MolSysMT PR. |
| OpenCASTp | `848f37c141` | Check add-on discovery and cavity jobs against the pinned view. |
| BindingMT | `de20049f73` | Check subscriptions, active pose and result retirement. |
| ElastNetMT | `e9be148756` | Local source is ahead of cached upstream `fe78fcf995`. Ask the owner which sampling revision to receive. |
| TopoMT | `a70d7c71d6` | The checkout is behind cached upstream `eb9c4be712`. Use an owner-approved revision for the interaction and export checks. |
| PharmacophoreMT | `1afc18c5a0` | Check direct class imports and point placement. |
| Sabueso | `e6487b9158` | Local changes are present. Use a clean owner-selected revision for embedding. |
| MolSysSketcher | `743ac4d63c` | Exercise the linked HTML adapter with the same permutation. |
| gromacs-integration | `e2d4c4cf6a` | Repeat the molecular and frame assertions using the 187L receipt. |

#### Owner responses on 2026-12-24

The [integration matrix](view_and_viewer_work_plan.md#integration-matrix)
defines the wider checks. These are source bases for preparing changes.
Use the two full candidate SHAs for the actual reception. The version
proposals below depend on the first published pair that passes the
installed controls. Keep existing pins for historical checks.

| Owner | Receiving base and next check |
| --- | --- |
| MolSysMT | `eb3afa878471cc301a7fd75f856b8b6f81f68331` for preparation. Refresh its PR base after the documentation review at Tools → Basic → Convert. The proposed reciprocal floors are `molsysmt>=1.0.0` and `molsysviewer>=1.0.0` if both include the change. The current MolSysViewer floor is `molsysmt>=0.23.0`. |
| OpenCASTp | `a5422a58f834b75d61711a02c2b76d03c849e967`. Preserve `attributed_to` in discovery. Check undo, clearing, disabling and Qt calculation. The proposed `viewer` extra floor is 0.27.0 if it ships the new class. |
| ElastNetMT | `e9be14875650f6c6e58c9957fe442deaccc0db3f` locally, eight commits ahead of `fe78fcf995776a97b733b0f68d2a8f25cb1f499e`. Check the demo bundle and excluded-region figure preset in `tests/integration/test_molsysviewer_addon.py`. The same conditional 0.27.0 proposal applies to the add-on. |
| BindingMT | `de20049f73cdd905bb04e244480a4bed2febc125`. Use `tests/test_viewer_state.py::test_public_resolved_widgets_keep_separate_reactive_state_and_owned_cleanup` with pose, filter and subscription checks. Require the first compatible `View` and `new_view` for the optional extra. Preserve the historical qualification at `1187fc18`. |
| PharmacophoreMT | `1afc18c5a08e0e78744c8a91280f2a1b1d623531`. Migrate the constructor and DepDigest key `molsysviewer_View`. Verify discovery, reuse and point placement in `tests/test_molsysviewer_pharmacophoremt_addon.py`. The proposed integrated floors are both 1.0.0, with MolSysViewer optional. Keep the public 0.24.0 pin separate from source pin `ca7ebea6`. |
| Sabueso | `e6487b9158f082e4cb27f4c952acd7b0e721f072` on Forgejo. Use the committed tree independently of local ligand edits. Check `test_saved_docking_uses_the_owned_view_and_original_copy_on_reopen` and [Qt #154](https://git.uibcdf.org/MolI/sabueso/issues/154) with same-origin client rendering. Keep MolSysViewer optional and use the first compatible pair. |
| TopoMT | [#202](https://git.uibcdf.org/MolI/topomt/issues/202) requests confirmation for `09785f381239aefd54b40d706ac20e1bfe4c4013` on Forgejo. The local checkout is 408 commits behind. Review the `viewer` extra and the add-on and provider tests on the approved revision. |

MolSysSketcher and gromacs-integration still use the published revisions
above. Their adapters call `msv.new_view` and `msm.view` respectively.
PeptideMT uses MolSysViewer for test tooling. Its Python tests have no
direct class reference in this snapshot.

OpenCASTp's [receiving branch](https://git.uibcdf.org/MolI/opencastp/src/commit/078140c192286741a81726db97151a5cad779c09/devguide/molsysviewer_addon_plan.md#view-migration-receiving--2026-12-24)
records 37 add-on checks and four MolSysViewer checks with the wheel
from `c27cb71e777076496c55d6d7869949066cb4b0b2` on the earlier
`90eca467` / `a48beebab` pair. The mixed notebook here used the
development source at `078140c192286741a81726db97151a5cad779c09`.

### Development reception on December 25

The [shared receipts](development_data.md#december-25-collection-integration)
record Linux, Python 3.14.10 and MolSysMT
`4c120436103b1086668e751b2431c5b71cadd73a`. The main pair is
MolSysViewer `f91a6164a9f23205e59bba85f8cd427e498fc652`. Its package
tree matches `cc5dbd34`, the revision used by the two auxiliary adapters.
The owners retain their historical tests and choose the first compatible
published versions after the installed checks.

| Consumer | Source receiving and remaining work |
| --- | --- |
| MolSysMT | The [shared command](https://git.uibcdf.org/MolI/molsysmt/src/commit/4c120436103b1086668e751b2431c5b71cadd73a/devtools/scripts/check_viewer_pair.py) passed 44/44 from the two Git trees, including both import orders and 181L. |
| OpenCASTp | The owner accepted `migration/view-class` at `078140c192286741a81726db97151a5cad779c09` for development. The mixed notebook exercised this source. On December 26 the owner fast-forwarded [main](https://git.uibcdf.org/MolI/opencastp/commit/078140c192286741a81726db97151a5cad779c09) from `a5422a58`. MolSysViewer confirmed the Forgejo branch head. |
| Sabueso | The published change `79e0f55f` passed both [3PTB recordings](#native-results-and-client-receiving). |
| PharmacophoreMT | The owner published [fbbf1a8d](https://git.uibcdf.org/MolI/pharmacophoremt/commit/fbbf1a8dd5022e7caff71bb41c6297b658167ae6) and reported 13 cases on the main pair. These include both discovery orders, the optional dependency, point placement and explicit cancellation. |
| ElastNetMT | The owner accepted [437b2f2b](https://git.uibcdf.org/MolI/elastnetmt/commit/437b2f2b808fc1d478fb75165cbefe6d22f2bef2) for development after 29 checks against the main pair. On December 26 the owner confirmed publication in [main at ef376ef0](https://git.uibcdf.org/MolI/elastnetmt/commit/ef376ef07f1d6bdc6edf22191d323d86a8744622). The subsequent changes cover documentation and evidence. |
| BindingMT | The owner published [feaad50a](https://git.uibcdf.org/MolI/bindingmt/src/commit/feaad50abdb5438f7a76554c046683eec62b6692/devguide/checkpoints/2026-12-25_view.md) and passed 124 focused checks on the main pair. The original reordered 3PTB retained `pose_1` at position 4 and frame 0. Filtering changed 3+2 to 3+0 while preserving both saved observations. |
| TopoMT | After the eight temporary checks on `09785f38`, Liliana confirmed integration in [#202](https://git.uibcdf.org/MolI/topomt/issues/202). The [owner's record](https://git.uibcdf.org/MolI/topomt/src/commit/7f81135aebccdcebc6056d571e1c3feeaddfd40d/devguide/molsysviewer_topomt_checkpoint.md#december-25-source-reception) at `7f81135aebccdcebc6056d571e1c3feeaddfd40d` uses `new_view()` for both contracts. The focused selection passed 25 tests with five optional-provider skips on each pair, `0e11a178` / `4c120436` and `6da6684e` / `823f6f4a1`. It covered reuse, picking metadata, provider cleanup and standalone HTML. The broader run reached its CPU limit. Browser interaction and the optional package minimum remain separate. |
| MolSysSketcher | The adapter at `743ac4d6` reversed the 48 selected atoms from Barnase–Barstar, checked source IDs and coordinates, and exported linked HTML with a matching message sidecar. The repeated frame exercises navigation. |
| gromacs-integration | The adapter at `e2d4c4cf` checked 187L, 38,280 atoms, 26,419 bonds and five structures. Chromium 159 navigated 0 → 4 → 0 → 2 → 0. Maximum coordinate error was 3.81 × 10⁻⁶ Å. |

In the isolated Python checks, BindingMT Explorer had one frame subscription
per mount and returned to its original callback count after each of three
teardowns. BindingMT Explorer, ElastNetMT Modes and TopoMT Topography
reported legacy panel support. Their three mount and retirement cycles
exercise cleanup. Draft restoration needs the providers' opt-in hooks.
Use the [legacy panel policy](view_and_viewer_work_plan.md#panel-lifecycle)
when testing those windows. The PharmacophoreMT control rejected a
confirmation from the other view and a late confirmation following
explicit cancellation. The [December 26 browser test](#december-26-public-examples-and-add-ons)
verified automatic cancellation on a tab switch.

### Paired form control

Run the [fresh-process guard](../tests/integration/test_molsysmt_view_contract.py)
in the development environment with the exact pair on the import path.
The two import orders verify the class, the form and `IframeMarkup`,
reject a collection as a molecular form and exercise the tools add-on.
The test selects the six benzene atoms of 181L, extracts and converts
them in both directions, reuses a supplied empty view and reopens the
session. The original retains 1,441 atoms. The first attempt reused a
populated view and triggered the normal additive load. The guard now
supplies an empty view to isolate identity and conversion.

On MolSysViewer `28caf58650481ef4b93edc175b02e3d418270025` plus this
guard and MolSysMT `eb3afa878471cc301a7fd75f856b8b6f81f68331`, 32
checks passed on Linux with Python 3.14.10. The processes compared the
import paths and SHA-256 digests of both packages, the native module and
the tools add-on with the launcher. The native module digest was
`237a476b25326cc6a374f65fbd070ba1bfc7bfcb0da4ebf0d3d7c9d309a8f779`.
The 181L input digest was
`d6390fe642fa865bb627635b5da136dacccc1b7ba85a331674d8ed86712344fc`.

```bash
python -B -m pytest --receptor=llm tests/integration/test_molsysmt_view_contract.py tests/integration/test_molsysmt_integration.py tests/test_view_lifecycle.py::test_181l_load_edit_extract_and_save_without_notebook_widgets tests/test_viewer_collection.py::test_molsysmt_recognizes_members_independently_of_their_collection tests/test_new_view.py
```

### Class migration preview

The initial [`migration/view-class` at `9e122d84`](https://git.uibcdf.org/MolI/molsysviewer/commit/9e122d84ddce7163a13e4767506ffb4690dcbbab)
ran in a separate checkout with the coordinated MolSysMT PR. It descends
from `38ded142`, which contains the working reference guard. The preview
exports the real `molsysviewer.viewer.View` at both paths and tests the
absence of the old alias. The public contract still has 1,035 declarations.
Normalizing the class name gives identical contract, stability and
inventory data. The native argument validator accepts the local class
directly. Other forms still use MolSysMT detection.

The 2026-12-24 paired preview used separate Git archives of MolSysViewer
`9e122d84ddce7163a13e4767506ffb4690dcbbab` and [MolSysMT #772](https://git.uibcdf.org/MolI/molsysmt/pulls/772)
at `5be0f67014474c80a4539145f5b9f07f62aa7594`. The native tree was
unchanged from `eb3afa8784` and the Rust digest matched the paired
control above. Both import orders, the 181L ligand, session and add-on
checks, the public inventory and collection ownership passed.
Linux, Python 3.14.10, 90 passed and one Jupyter test deselected.
The two fresh processes verified the actual module origins and hashes.
This first preview predates the combined 4.2 source.

```bash
python -B -m pytest --receptor=llm -m "not jupyter_runtime" tests/integration/test_molsysmt_view_contract.py tests/integration/test_molsysmt_integration.py tests/test_view_lifecycle.py::test_181l_load_edit_extract_and_save_without_notebook_widgets tests/test_viewer_collection.py tests/test_new_view.py tests/test_public_api_contract.py tests/test_public_api_inventory.py tests/test_public_entrypoint_contract.py
```

With the previous MolSysMT revision, 85 local tests passed and two were
deselected. The old detector rejected the new class and the old MolSysMT
and OpenCASTp entry points still imported `MolSysView`.
The refreshed branch combines the migration with the 4.2 base
`fc8ebd933bb99b425b361a3fbd128a2008b602e4`. It preserves the four-field
draw stamp and updates the public autosummary, executable notebooks and
developer examples. With the isolated MolSysMT candidate above, the
focused controls passed except for the public reference, which still
named the former class. The corrected reference passed all five import
and link checks. The previous OpenCASTp entry point still imports the
old class. Its owner is preparing a compatible branch.

```bash
python -B -m pytest --receptor=llm tests/test_public_api_contract.py tests/test_public_api_inventory.py tests/test_public_entrypoint_contract.py tests/test_viewer_collection.py tests/test_new_view.py tests/test_view_lifecycle.py::test_181l_load_edit_extract_and_save_without_notebook_widgets -k 'not jupyter_runtime and not molsysmt_recognizes_members' -m 'not jupyter_runtime'
```

#### Integrated source pair

On December 24 MolSysViewer advanced to
[`90eca46799ae115c74dd46228911ac63d292993c`](https://git.uibcdf.org/MolI/molsysviewer/commit/90eca46799ae115c74dd46228911ac63d292993c).
MolSysMT merged [#772](https://git.uibcdf.org/MolI/molsysmt/pulls/772)
as [`80f95425ad47db168479063a34a450aea33d84ef`](https://git.uibcdf.org/MolI/molsysmt/commit/80f95425ad47db168479063a34a450aea33d84ef).
The tested MolSysMT candidate `a48beebab551a5332f1bffcefb91a265ba5c8c96`
and the merge have the same tree `7240c24ddbef0ea2c9f1678ee17317ff6bb5cc89`.
The MolSysViewer tree was `ed90f9062f203e18d4ccd931ac24efec711df1aa`.
The preceding source pair was MolSysViewer `fc8ebd93` and MolSysMT
`f0411391`, after [#773](https://git.uibcdf.org/MolI/molsysmt/pulls/773).

The two projects ran targeted controls on Linux and Python 3.14.10.
MolSysViewer passed 102 checks with three notebook tests deselected.
MolSysMT reported 327 passed. Both fresh import orders checked 181L
and the tools add-on. The Rust module matched the digest in the
[paired control](#paired-form-control). The post-merge check used the
two live checkouts and matched the four module hashes. Dialanine gave
22 atoms and the form `molsysviewer.View`. Both public paths exported
the identical class without the former alias. MolSysMT rejected the
collection as a molecular form.

```bash
python -B -m pytest --receptor=llm -m "not jupyter_runtime and not qt_runtime" tests/integration/test_molsysmt_view_contract.py tests/integration/test_molsysmt_integration.py tests/test_view_lifecycle.py::test_181l_load_edit_extract_and_save_without_notebook_widgets tests/test_viewer_collection.py tests/test_new_view.py tests/test_public_api_contract.py tests/test_public_api_inventory.py tests/test_public_entrypoint_contract.py tests/test_public_reference_imports.py tests/test_public_api_docs.py tests/test_view_presentations.py::test_tab_requires_the_live_source_collection_and_recovers_the_same_child_on_failed_draw tests/test_argdigest_public_api.py
```

### Coordinated source changes

For paired source controls, run
[MolSysMT's receiver](https://git.uibcdf.org/MolI/molsysmt/src/commit/4c120436103b1086668e751b2431c5b71cadd73a/devtools/scripts/check_viewer_pair.py)
from its checkout. It archives both committed inputs and verifies the Rust
wheel before testing. The integrated `80f95425a` / `90eca467` pair passed
44 checks without skips. Use a fresh receipt directory for each pair.

```bash
python -B devtools/scripts/check_viewer_pair.py "$MSM_SHA" "$MSV_SHA" --receipt "$RECEIPT"
```

For a change shared with MolSysMT, agree the two candidate SHAs, the
affected behaviour and one receiving command. Use the existing paired
test for the affected boundary. One owner runs the control on the two
frozen trees and shares the selector, input identities, result and
omissions. The other owner reuses that evidence. If either tree changes,
repeat the affected controls only.

When both owners are ready, publish the tested MolSysViewer commit on
Forgejo and notify MolSysMT to integrate its PR in the same window.
Verify both published trees against the tested trees and check a fresh
import. Track client follow-up and hosted pins separately. Keep the
previous working pair available. Run the complete suite at the end
of the development plan.

## Phase 3

Compare the [three rendering strategies](view_and_viewer_work_plan.md#rendering-and-molecular-storage)
under the [transport contract](transport_state_ownership.md). Keep molecular
copies independent for this comparison.

| Task | After | State | Change and evidence |
| --- | --- | --- | --- |
| 3.1 | 0.5, 2.2 | verified | The [matched control](#collection-baseline-and-budgets) fixes the scene, renderer, viewport and resource limits before the strategy comparison. |
| 3.2 | 3.1 | verified | The [notebook receiver](#collection-draw-and-recovery) checks the initiating mount, applied scene, cancellation and immediate PNG capture with a second live output. |
| 3.3 | 3.2 | verified | The [renderer comparison](#collection-renderer-decision) covers three strategies. The [recovery controls](#collection-draw-and-recovery) cover the shared trajectory clock, hidden edits, failed restoration, camera and cavity picking. |
| 3.4 | 3.3 | verified | The [30-cycle results](#collection-renderer-decision) cover 1, 2 and 10 views, trajectory coordinates and cleanup in one Jupyter kernel. The decision includes limits and the fallback. |

```bash
python -B -m pytest --receptor=llm tests/test_camera_intent_revision.py tests/test_image_export_request.py tests/test_movie_async_ownership.py tests/test_canvas_popup_mirror.py
npm --prefix molsysviewer/js run test:e2e:endpoint-lifecycle
```

For 0.5 and 3.1 use the [reference procedure](performance/rendering_181l_20261215.md#reproduce-the-measurement)
and [physical GPU controls](performance/181l_interaction_20261215.md#reproduce-on-a-physical-gpu).
The existing driver measures the reference scene. Set `MSV_DATA` to
the verified shared data root, `MSV_RUN` to a fresh destination and
`MSV_GPU` to the allocated renderer's expected model substring.

```bash
python -B devtools/benchmarks/rendering_181l.py run "${MSV_DATA:?}" "${MSV_RUN:?}" --gpu "${MSV_GPU:?}"
python -B devtools/benchmarks/rendering_181l.py verify "${MSV_RUN:?}" --same-inputs
```

### Collection baseline and budgets

The [shared receipt](development_data.md#december-24-collection-renderer-comparison)
records the base `82ca6f13946a3fd96adc29da810e8fd1701bdbc8`, source
hashes and MolSysMT `eb3afa878471cc301a7fd75f856b8b6f81f68331`.
Linux, `MolI_dev@3.14`, Python 3.14.10, Node 24.22.3, Chromium
159.0.8154.58, ANGLE/EGL on RTX 2080 Ti device 0, 1920 × 1080, DPR 1.
The GPU samples used the browser PID. The three independent reference
launches used the recovered 181L cut with 1,441 atoms, 53 lining atoms,
two mouths and the Asp10 O anchor. Median mount time was 5,086.45 ms.
The highest orbit p95 was 16.90 ms. Mol* counted 771,455,805 bytes
before capture and 936,933,997 bytes after it.

[The driver](../devtools/benchmarks/rendering_181l.py) fixed the limits
from those launches before measuring switches. Cold mount uses 1.5 times
the slowest mount (7,732.12 ms). For an already resident scene, six times
the highest orbit p95 gives 101.4 ms. The WebGL limit is 1.25 times peak
post-capture allocation (1,171,167,496 bytes). The sampled browser RSS
limit is twice the highest post-orbit reading (2,802,560 KiB). Stop when
the WebGL limit is exceeded or the device reserve falls below 512 MiB.

### Collection draw and recovery

The [collection presenter](../molsysviewer/viewer/collection_presentation.py)
binds a request to the output and mount. A new mount restores the last
camera. The [controller](../molsysviewer/js/src/managers/viewer-controller.ts)
waits for a fresh draw with the right atom count, frame, idle scene and
current projections. [Capture requests](../molsysviewer/viewer/frontend_requests.py)
reject a second mount's reply and retire when their own canvas leaves.
[Notebook motion](../molsysviewer/js/src/managers/notebook-motion.ts)
assigns one trajectory clock per live view and relays applied frames.

JupyterLab with Chromium/SwiftShader ran the
[collection receiver](../tests/_jupyter_viewer_collection.mjs).
Cancellation during a paused draw left the old tab usable. The immediate
PNG came only from the initiating collection output, cell 6. Losing
WebGL during a hidden view's restoration rejected that switch. Retrying
restored frame 5 and camera position `[0, 0, 45]` while the pinned view
kept frame 2. The two live outputs had one playback timer. Playback
continued on the pin after switching tabs and stopped on request.
A separate physical GPU check after four switches picked the native
OpenCASTp surface and matched the 53 source atom indices.
The endpoint lifecycle test revoked the old popup and authenticated a
fresh session. The mixed popup exercise remains in phase 4.

```bash
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm tests/test_viewer_collection.py -m jupyter_runtime
```

### Collection renderer decision

[The browser driver](../molsysviewer/js/tests/perf/181l-collection.mjs)
measured controller work from selection to the correct draw. Each view
used independent molecular data and its own camera. The first column
of timings includes controller creation. Reconstructed scenes pay the
replay cost. The warm limit applies only to a resident hit. Values are
milliseconds, browser RSS in KiB and sampled framebuffer in MiB.

| Strategy and views | Switches | First | Median | p95 | Peak RSS | Settled RSS | Peak framebuffer | Contexts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Resident, 1 | 30 | 2,271.1 | 13.75 | 15.3 | 1,335,216 | 1,080,768 | 611 | 1 |
| Restore, 2 | 30 | 2,274.2 | 505.3 | 646.0 | 1,616,420 | 1,099,956 | 628 | 1 |
| Restore, 10 | 30 | 2,611.5 | 551.15 | 678.3 | 1,632,160 | 1,110,264 | 629 | 1 |
| Reopen, 10 available | 30 | 2,369.0 | 581.5 | 660.4 | 1,517,688 | 1,103,924 | 614 | 1 |
| Restore, 2 pentalanine views | 30 | 1,569.4 | 212.05 | 302.6 | 1,435,484 | 1,067,872 | 574 | 1 |

Both resident and two-entry cache strategies crossed the WebGL limit at
the first switch (1,542,911,610 bytes). Their peak sampled framebuffers
were 1,043 and 1,033 MiB. Neither produced a 30-switch percentile.
Single-controller replay kept the 181L allocation at 771,455,805 bytes
and met the cold and memory limits. Choose replay for further integration.
The current notebook still stages the candidate alongside the committed
canvas so a failed draw can leave the original usable. Before replacing
that path, require a bounded recovery of the old scene and repeat the
failure and pinned-output controls. The replay timings exclude notebook
transport. Only the one-view control measured a warm hit.

The reopen case created and disposed a controller for each cycle in one
browser. All completed runs ended with zero live retired controllers and
zero canvases after bounded collection. The trajectory case checked the
actual coordinates of each native frame against pentalanine `[0, 8, 3]`.
In one separate Jupyter kernel the [lifetime control](../tests/_jupyter_collection_lifetime.py)
opened, switched and cleared 30 collections. Each cycle returned to the
original widget registry and released its collection and two views.
The first browser probe retained all 60 controllers through its DOM
lookup. A single-cycle diagnostic removed the lookup on disposal. The
repeated 30-cycle control used weak references alone and found zero
retained controllers on the first collection. Both notebook processes
retired their browser trees. Kernel peak RSS and continuous device memory
are outside these sampled browser measurements.

The development runtime SHA-256 was
`12105677b4ecda79989c55fa9655646ca2cbf4d38ea166a3eb276fd2f0ebd7fa`.
TypeScript, 541 JS units, endpoint lifecycle and both notebook checks
passed. The focused Python selection reported 165 passed, 11 skipped
for optional publication, picking or installed inputs and four deselected.
The installed pair, hosted and visible Qt checks remain separate.

## Phase 4

Use the [popup targets](view_and_viewer_work_plan.md#popup-targets),
[router](runtime_message_router.md#session-lifecycle-and-reconnection),
[canvas contract](canvas_popup_contract.md) and [Studio contract](studio_interaction_contract.md).
Keep a collection ID separate from the existing view identity on the wire.

| Task | After | State | Change and evidence |
| --- | --- | --- | --- |
| 4.1 | 3.4 | verified | The [two-collection receiver](#independent-collection-tabs) verified output-specific draws, hidden edits, duplicate titles, keyboard focus and recovery of the original objects. |
| 4.2 | 4.1 | verified | The [result destinations](#result-destinations) cover panel and plot routing, retry by handle and focus after a late completion. |
| 4.3 | 4.1 | verified | [Canvas and Studio](#independent-popup-targets-and-transfers) track independent policies and fresh channels. Disabled tools and retry passed. |
| 4.4 | 4.2, 4.3 | verified | [Transfer and rejoin](#independent-popup-targets-and-transfers) preserve identity, reject stale draws and block unsupported pinned moves. |
| 4.5 | 4.4 | verified | The [mixed notebook and budget controls](#mixed-notebook-and-tab-budgets) passed with OpenCASTp, independent translation, changed input and 30 cold switches. |

```bash
python -B -m pytest --receptor=llm tests/test_runtime_router.py tests/test_runtime_seam_integration.py tests/test_popup_snapshot.py tests/test_studio_live_capture.py
npm --prefix molsysviewer/js run test:e2e:popup-channel
npm --prefix molsysviewer/js run test:e2e:panel-popup-welcome
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm tests/test_jupyter_live_capture.py::test_live_popup_step_before_session_save tests/test_movie_studio.py::test_live_jupyter_movie_authoring
```

These cases protect existing behaviour. Register the new mixed-window
selector and include it in the handoff. Run the interactive exercise
without requiring the future project reader.

### Independent collection tabs

The [tab strip](../molsysviewer/js/src/ui/collection-surface.ts) keeps
buttons by member identity. Left and Right wrap within one collection.
Home and End move focus to the first and last tabs. Enter and Space
request activation. The selected tab changes on draw commitment.
The [presentation](../molsysviewer/viewer/collection_presentation.py)
checks the collection, client, current generation and visible mount.
The [member router](../molsysviewer/viewer/runtime_router.py) sends the
draw with the member session, collection operation ID, generation and
ticket. The [browser router](../molsysviewer/js/src/messages/runtime-router.ts)
checks the initiating output and canvas before resolving the request.

In [the notebook case](../tests/_jupyter_collection_tabs.py), both
collections were named Study and all four members were named Trial.
On the original runtime, Right left focus on the first tab. After the
keyboard fix, a second output reset the first camera by broadcasting
a fresh structure load. Scoping the bootstrap to the new mount preserved
the camera. The stationary follower then lacked playback metadata.
The targeted frame projection now includes that state even while paused.

The [browser receiver](../tests/_jupyter_viewer_collection.mjs) verified
independent keyboard selection and a forced follower. After clearing
every output, `view.viewer.show()` recovered both collections with their
original Python members and order. The first retained pentalanine frame
5 and camera position `[0, 0, 45]`. The second retained dialanine frame 0.
The earlier receiver also passed cancellation, pinned playback, immediate
capture and context-loss recovery.

Tested on `ed2dc54e9c6159c810cc50d3d17e51b19cdbe3e6` plus this change,
with an isolated archive of MolSysMT `eb3afa878471cc301a7fd75f856b8b6f81f68331`
including its tools add-on and the Rust binary verified above.
The live migration checkout had already changed its form detector.
Linux, Python 3.14.10, JupyterLab 4.6.6, AnyWidget 0.11.0,
Node 24.22.3 and Chromium with SwiftShader. The development runtime
SHA-256 was `389df59430332b601a0951c546b8fc972d6816eff5a5fb7cc608f05142d06726`.
TypeScript, 542 JS units, widget seam and both Jupyter tests passed.
The focused Python checks reported 145 passed and three deselected.
The hosted and installed checks remain separate.

```bash
python -B -m pytest --receptor=llm -m "not jupyter_runtime and not qt_runtime" tests/test_viewer_collection.py tests/test_runtime_router.py tests/test_runtime_seam_integration.py tests/test_popup_snapshot.py tests/test_studio_live_capture.py tests/test_view_presentations.py tests/test_camera_intent_revision.py
npm --prefix molsysviewer/js run test:e2e:widget-seam
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm tests/test_viewer_collection.py::test_independent_collection_tabs_in_jupyterlab tests/test_viewer_collection.py::test_collection_switch_and_redisplay_in_jupyterlab
```

### Result destinations

The [notebook presenter](../molsysviewer/js/src/ui/presentation-surface.ts)
supplies the live collection binding. The [panel proxy](../molsysviewer/js/src/managers/viewer-controller.ts)
exposes `model.presentation_destinations()` and accepts `tab` in
`model.present_view`. The [plot](../molsysviewer/js/src/ui/result-plot-overlay.ts)
shows the same choices. A collection prefers a new tab, a pinned output
prefers notebook placement and the desktop host offers its native window.
The [provider PR](https://git.uibcdf.org/MolI/molsysmt/pulls/773) supplies
MolSysMT's own panel buttons. Its host receiving is separate.

The [presentation service](../molsysviewer/presentations.py) adopts a
result once. Only the live initiating output can request a switch. A late
result joins the collection ready for selection. Failed drawing retains
the same handle. The [plot receiver](../tests/_jupyter_result_plots.mjs)
blocked the first browser reservation, then opened the same 22-atom
result on a fresh click with a single calculation. It held a second
plot request across a keyboard switch. Its 62-atom result appeared as a
third tab while Other kept focus. Selecting it again from the source
reused the original object. The two earlier controls verified inline
placement, repeated outputs, delayed close and redisplay.

On `5f7dc727a3b8fd046a9275cc2609b35485082300` plus this change,
MolSysMT `eb3afa878471cc301a7fd75f856b8b6f81f68331`, Python 3.14.10,
JupyterLab 4.6.6 and Chromium/SwiftShader, all three notebook checks
passed. The initial runtime lacked the selector. The rebuilt runtime
SHA-256 was `ac7faf552e967c0dacec2655512800f7345efa4eb871b7ebc49832a7f3a40992`.
TypeScript and 542 JavaScript tests passed. Python reported 127 passed,
one legacy entry point skipped and six deselected. The failed-draw test
passed separately after supplying an asyncio loop. Qt offscreen passed
native window ownership. Visible Qt and installed evidence remain separate.

```bash
python -B -m pytest --receptor=llm -m "not jupyter_runtime and not qt_runtime" tests/test_view_presentations.py tests/test_result_plots.py tests/test_viewer_collection.py tests/test_view_close_failure.py tests/test_addons.py tests/test_addon_read_only_actions.py tests/test_runtime_seam_integration.py tests/test_repr_mimebundle.py
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm -m jupyter_runtime tests/test_result_plots.py
python -B -m pytest --receptor=llm tests/test_qt_presentations.py::test_native_independent_result_window_ownership
```

### Independent popup targets and transfers

The [collection surface](../molsysviewer/js/src/ui/collection-surface.ts)
keeps the initiating host while a pinned companion needs it. A follower
retires its old channel and opens a fresh authenticated endpoint in the
same native window. Studio carries the selected tool to the requested
view. A disabled tool leaves the content inert until the user enables its
provider and retries. A panel has no capture renderer of its own.

The [notebook controls](../tests/_jupyter_viewer_collection.mjs) exercised
all four policies, a rename, a disabled provider, retry, closing the canvas
first and retiring the remaining panel with its output. The first empty
scene test exposed a toolbar that waited for a trajectory notification.
The browser fixture also bypassed the canvas lifecycle callback. Applying
the initial state and routing through the widget callback restored both
the empty popup and shape-only scene. Chromium's panel popup selection and
542 JS tests passed. The live transfer initially cancelled its own ticket
on publication. The prepared draw now publishes directly and commits once.
The JupyterLab transfer passed with the same member and the failure guard
kept the source and destination intact. The headless return guard verifies
the former position and the absent-owner case. Notebook hosts require
closing a pinned companion before transfer.

```bash
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm tests/test_viewer_collection.py::test_collection_popup_targets_in_jupyterlab tests/test_viewer_collection.py::test_collection_switch_and_redisplay_in_jupyterlab
npm --prefix molsysviewer/js run test:e2e:panel-popup-welcome
```

### Mixed notebook and tab budgets

The [mixed exercise](../tests/_jupyter_collection_mixed.py) kept the
translation handle pending through a tab change. It opened the same
object once, renamed it, moved it and returned it to its former position.
OpenCASTp delivered 17 features to the original 181L while benzene held
focus. A second calculation used the previous coordinates. The molecular
change advanced the provider epoch, invalidated the old geometry and
prevented attachment of the late result. An earlier assertion checked
the coordinator revision, which remains unchanged for this partial edit.

In the [lifetime control](../tests/_jupyter_collection_lifetime.py),
30 open, switch and clear cycles retired 60 controllers with zero
remaining canvases and zero retained controllers. A separate
[physical GPU control](../tests/_jupyter_collection_budget.py) used
the verified reference MSV twice in JupyterLab. The 30 cold switches
had a median of 1,241.13 ms, p95 of 1,851.19 ms and maximum of
2,209.35 ms. Mol* reported 603,656,490 bytes across the two staged
controllers at draw completion. These are notebook measurements on
the RTX 2080 Ti, including transport and tab selection. The browser
viewport was 1920 × 1080. The cold draw and sampled WebGL counts met
the [reference limits](#collection-baseline-and-budgets). The warm
limit applies to resident hits. The unit memory peak was 672.6 MiB
across the receiving processes.

## Phase 5

Use [core and Qt qualification](core_qt_qualification.md) and the
[embedded panel contract](addon_panel_widget_contract.md#client-rendered-remote-sessions).
Keep native results, visible human observations and remote checks separate.

| Task | After | State | Change and evidence |
| --- | --- | --- | --- |
| 5.1 | 4.2 | verified | [Native results](#native-results-and-client-receiving) use one Qt event loop and independent window owners. Failure and disposal passed. |
| 5.2 | 4.4, 5.1 | verified | [Visible 181L](#native-results-and-client-receiving) passed on the physical RTX 2080 Ti. Unsupported transfer and popup controls remain gated. |
| 5.3 | 4.3 | verified | [3PTB receiving](#native-results-and-client-receiving) passed with the proposed Sabueso substitution in a temporary archive. Track client publication under 2.3. |

```bash
python -B -m pytest --receptor=llm tests/test_qt_transport_contract.py tests/test_standalone_view_ownership.py tests/test_remote_session_router.py
python -B -m pytest --receptor=llm tests/test_qt_presentations.py::test_native_independent_result_window_ownership
MOLSYSVIEWER_QT_GPU_TEST=1 python -B -m pytest --receptor=llm tests/test_qt_presentations.py::test_rendered_independent_result_window_disposal
```

The first native window test runs offscreen. Select the last command
only on a real display with the intended GPU. The Sabueso exercise needs
its own client evidence. An unavailable host leaves that observation open.

### Native results and client receiving

The [Qt factory](../molsysviewer/standalone_qt/application.py) exposes
`runtime["viewer"]` for its one native view. `show()` raises the existing
window on the application loop. Its channel owns the native binding until
closure and rejects transfer to a second Qt host. The offscreen selection
passed 39 tests including movement and closure of an independent result.
On the physical HDMI display at 1920 × 1080, Qt 6.11.2 on XCB reported
ANGLE on the NVIDIA RTX 2080 Ti. The [rendered result control](../tests/_qt_presentations_rendered.py)
checked all 1,441 source-indexed 181L coordinates before and after resizing,
requested focus, checked unavailable popouts and verified disposal after
success and failure. Six native owners retired. The development Xorg service
stopped and its socket disappeared. Human observation remains separate.

For 3PTB, Sabueso `a7f4d9fd590c4b3a817627d011855f0c4686dc24` still
imports the former class. Its owner confirmed the two substitutions in
`sabueso/explorer/_molecular.py`. The temporary archive with those changes
passed the [BindingMT host exercise](https://git.uibcdf.org/MolI/bindingmt/src/branch/main/devguide/validation/e4_qt_final_walkthrough.md)
on BindingMT `de20049f73cdd905bb04e244480a4bed2febc125` and MolSysMT
`4c120436103b1086668e751b2431c5b71cadd73a`. The Qt client retired its
iframe and reopened at the same origin. Both tables showed five rows,
`pose_1` at position 4 and frame 0. The keyboard inspector, native
filter and retained observations passed with zero CSP errors.

Sabueso then tested its local commit `79e0f55f1a4731d5c9fe5db99c7438a1380c1ec4`
against MolSysViewer `d7821ed733e16b9439fd6f73293a754bd61bb5c0` with
the same providers. The two original 3PTB inputs reopened at positions
4 and 1 with frame 0 in both openings. The reordered case preserved the
live preview through two invalid inputs. The hashes of both changed
source files matched the [Sabueso receipt](https://git.uibcdf.org/MolI/sabueso/issues/154).
The five shared files passed their manifest and the two table receipts
passed the explicit frame check. [Sabueso published the migration](https://git.uibcdf.org/MolI/sabueso/commit/79e0f55f1a4731d5c9fe5db99c7438a1380c1ec4).
Forgejo main `c75be3c192bcb3e2682813fc16fe95f311549909` contains that
commit and both tested source files match byte for byte.

```bash
data=/fast_data_2/MolI/sabueso/local_data/validation/explorer-view-2026-12-24
sha256sum "$data/SHA256SUMS"
(cd "$data" && sha256sum -c SHA256SUMS)
node ../sabueso/devtools/check_3ptb_receipt.mjs "$data/reordered.json" "$data/retained.json"
```

Expected manifest SHA-256 is
`1cb7edc07f6b84bf03c8e870015499ac902585fb0ad69278a78c97ac4941218d`.

## Phase 6

Start the [project work](view_and_viewer_work_plan.md#sessions-and-projects)
independently of visible Qt. Preserve [MSV recovery](session_reproducibility.md#the-session-file)
and distinguish the last saved view revision from the project revision.

| Task | After | State | Change and evidence |
| --- | --- | --- | --- |
| 6.1 | 2.2 | verified | The [MSVP schema](#project-recovery) covers legacy sessions, chemical state, titles, provenance and standalone scenes. |
| 6.2 | 6.1 | verified | [Offline recovery](#project-recovery) preserves order and opaque optional data and rejects broken references. |
| 6.3 | 4.4, 6.2 | verified | [Live save](#project-recovery) confirms each displayed camera, detects changes and distinguishes passive telemetry. |
| 6.4 | 4.5, 6.3 | verified | [Five-member recovery](#project-recovery) passed in a fresh kernel. Interrupted writes and late replies preserved the original bytes. |

```bash
python -B -m pytest --receptor=llm tests/test_session_bundle.py tests/test_session_h5msm_migration.py tests/test_session_member_integrity.py tests/test_session_rejection.py
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm tests/test_jupyter_live_capture.py::test_live_jupyter_work_files
```

### Project recovery

The [project reader and writer](../molsysviewer/project.py) reuse MSV for
molecular scenes. The [session manifest](../molsysviewer/session.py)
now carries optional versioned title metadata. The state retains the
scientific source maps. Members receive fresh identities on load.
`AddonSpec.project_codec` opts into portable data through a positive
integer `version`, `dump(view)` and `restore(view, data)`. Only enabled
providers receive matching input and schema versions. Other payloads
remain byte-identical on resave and appear in `viewer.project_warnings`.

The Python writer snapshots membership and scene revisions. The async
writer also requests one capture per displayed member and checks the
endpoint again before replacing the file. `viewer.project_dirty` compares
the current Python state with the last successful project save or load.
The [project guards](../tests/test_viewer_project.py) check corruption,
missing and incompatible providers, edits during writing, cancellation,
renderer loss, timeout, late replies and retry. A single MSV save leaves
the project dirty. The combined public API, remote, session, add-on and
collection selection passed 239 tests with one legacy entry point skipped
and five notebook tests deselected.

The [mixed notebook](../tests/_jupyter_collection_mixed.py) saved 181L,
its six-atom benzene, the independent translation, pentalanine `[0, 8, 3]`
and an empty view. The live save recorded two renderer snapshots. A
[fresh kernel](../tests/_jupyter_collection_recovery.py) read both files
from a new directory and checked ten distinct view identities, order,
coordinates, camera, frame and recorded provenance. The provenance
comparison uses the saved records because a new load assigns a fresh
source identity.

```bash
python -B -m pytest --receptor=llm tests/test_viewer_project.py tests/test_session_bundle.py tests/test_chemical_state_projection.py
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm tests/test_viewer_collection.py::test_collection_mixed_in_jupyterlab
```

## Phase 7

Finish the implementation plan when the nine client dispositions and
the affected human observations are recorded. The [release plan](path_to_1_0.md#documentation-review-handoff)
tracks the later qualification of the 1.0 pair.

| Task | After | State | Change and evidence |
| --- | --- | --- | --- |
| 7.1 | 2.4, 4.5, 6.4 | verified | [Public reference, migration and tutorials](#documentation-evidence) passed the documentation checks and a fresh notebook. |
| 7.2 | 7.1 | active | The [source checks](#integrated-source-checks) and [nine client dispositions](#development-reception-on-december-25) are recorded. Complete the [human walkthrough](pre_1_0_human_review.md#tabs-independent-windows-and-project-recovery). Record native host limits separately. |

Run the applicable broader checks at the integration checkpoint.
The source selections do not exercise every opt-in notebook case.

```bash
ruff check .
ruff format --check .
python -B -m pytest --receptor=llm tests/test_public_api_docs.py tests/test_public_api_inventory.py tests/test_public_api_contract.py
python -B -m pytest --receptor=llm tests/ -m "not qt_runtime"
npm --prefix molsysviewer/js run test:e2e:core
make -C docs html
```

### Documentation evidence

On December 25, `f91a6164` passed 74 documentation, public API,
inventory, import and example tests. A fresh copy of the tracked docs
built with `make -C docs html SPHINXOPTS="-W -q"`. The separate
[JupyterLab control](../tests/test_viewer_collection.py) used the actual
[collection](../docs/content/user/viewer/collections.md) and
[project](../docs/content/user/export/session.md) examples. It displayed
22 and 62 atoms, waited for activation, moved and returned the same
view, saved a live project and reopened it with the expected titles,
active view and camera. The cells used `.show()`.

The [human review cells](pre_1_0_human_review.md#tabs-independent-windows-and-project-recovery)
also passed a headless check with 181L, a +1 Å X translation and
pentalanine. The comparison verified unchanged source coordinates, the
same Python object after rejoining and the restored titles and active
view. The maintainer still needs to observe the live notebook and its
windows.

```bash
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm tests/test_viewer_collection.py::test_collection_documentation_in_jupyterlab
```

### Integrated source checks

The core Python run on December 25 collected 5,841 cases after excluding
20 Qt cases. It passed 5,277, skipped 553 and identified 11 failures. The
benchmark test replaced the global JSON encoder and interrupted the
pytest-receptor event file. The JUnit result retained the test outcomes.
The [isolated serialization test](../tests/test_benchmark.py) now patches
only the benchmark module. Its event file includes setup, call, teardown
and session completion.

At `cac84a8ae4f09ad3e64b1863f26ed747c70519a5`, the [event handler](../molsysviewer/viewer/core.py)
rejects feedback after closure before resolving a widget. Frame feedback
uses the attached transport. The tests now observe the connector before
closure, acquire a live widget before reading its router, and check both
headless recovery and explicit attachment. The protocol scan recognizes
envelope actions and the Mol* review fixtures declare UTF-8.

The eight affected files passed 184 cases, including all 11 original
failures. An additional selection passed 75 with six opt-in notebook
cases skipped. The [collection examples](../tests/test_viewer_collection.py)
and redisplay passed in two live JupyterLab checks. The pair checker passed
44/44 on this correction with MolSysMT `4c120436`. The updated files pass
Ruff lint and format. The repository-wide format check still reports 21
pre-existing files at `f91a6164`.

The [source receipts](development_data.md#december-25-collection-source-checks)
cover all 66 core browser suites on Chromium 159.0.8154.58 across
separate groups. The first process reached the 30-minute service limit
in Studio saved lists. The resumed selection passed that case and the
remaining workflows. The Movie export needed the optional
`imageio-ffmpeg` 0.6.0 wheel. Its FFmpeg 7.0.2 digest matched the
historical 181L producer. The initial Welcome test toggled Studio
before the canvas popup had finished loading. The [corrected test](../molsysviewer/js/tests/e2e/initial-welcome.e2e.ts)
at `5d1d9f32` waits for the loading overlay to disappear. It passed
on the main surface, canvas popup and detached panel. The grouped
results cover development revisions during the corrections.

### December 26 collection controls

The [notebook controls](../molsysviewer/js/src/ui/collection-tab-actions.ts)
in `df4b3d27` send member IDs and a membership revision in addition to the
output, mount and generation. The kernel owns membership. A stale request
cannot rename, reorder or detach a member. **New view** and **Duplicate view**
commit after the first draw. Abandoning an unpublished tab closes its
temporary view. Duplication uses the existing full-system extraction rules.
**Close tab** asks for confirmation and removes membership. Independent
notebook displays and Python references remain usable. Collection-owned
windows pinned to the removed member close, including when another tab is
active. Transfers between collections continue to use the Python API.

In `ceffd77c`, MSVP compares scientific signatures for every named
analysis, including hidden members and analyses without a representation.
It checks those signatures during both versions of live capture. Editing
the model can invalidate a Movie. Comparing the recipe remains possible
and the session writer still refuses the stale binding. Save failures
preserve the previous file. The two Jupyter cleanup checks in `e3201b3a`
retire the collection first to avoid creating a replacement welcome view.

The [development receipts](development_data.md#december-26-collection-review)
cover 311 project and scientific tests, 145 workflow and dependency tests,
two package checks and 717 focused Python tests. These selections overlap.
All eight JupyterLab scenarios passed, including 30 changes with zero
retained controllers at the end. TypeScript, 542 JavaScript tests, the
npm audit, 26 notebooks and strict Sphinx passed. The mechanical formatting
commit `58d7d5cf` preserves the Python syntax trees, comments and literals
of all 21 affected files. It changes source hashes. Retain older Blender
receipts against their original scripts.

The development CI baseline now recognizes `molsysviewer.View`. The
shared check passed 44/44 on clean Git exports of `58d7d5cf` and
MolSysMT `bde4e73bb`. Leave package floors and the final 1.0 pair for
the separate candidate decision. Hosted CI, final suites, human review
and editorial acceptance remain open.

### December 26 public examples and add-ons

**Done at development scope.** The first expanded run failed on 23 of
49 Markdown guides. It exposed two API defects. The quantities helpers
checked backend names against molecular forms and rejected their own
defaults. Complementary regions rejected a representation accepted by
other region operations. The fixes in `e6cccbba` exercise both routes
with normal argument validation.

The [guide tests](../tests/test_documentation_pages_run.py) in
`4adfd912` cover all 60 user Markdown pages with ordinary Python blocks.
They run 51 pages in order and five with their companion files in fresh
interpreters. The four remaining pages have separate requirements.
The collection examples ran in JupyterLab. The Movie checks ran authoring
through the structural section and exported an offline HTML movie. Live
preview, encoder output and the figure workbench keep their own host
checks. The [README](../README.md#quick-start) now starts with local
181L. The contact example checks source frames `[0, 8, 3, 0, 8]` and
counts `[1, 0, None, 1, None]`, preserving the distinction between
measured absence and gaps in coverage.

The [API resolver](../scripts/api_resolver.py) found no unresolved
references across 573 source fragments and files. This static pass
checks names, inspectable signatures and literal catalog lookups.
Strict Sphinx built the tracked documentation in a disposable copy.
All 26 placements of 13 scenes matched the site inventory. No deployment
or regeneration of the scenes was part of this check.

The [placement test](../tests/_jupyter_point_placement_tabs.py) in
`9ca2f6b3` used PharmacophoreMT `fbbf1a8d` in JupyterLab and headless
Chromium. It checked the paths and SHA-256 hashes of the selected kernel
modules at startup and after returning to A. Put `viewer.show()` last in the cell.
Use the origin plane on an empty canvas so the ray intersects it within
the clipping interval. Switching from A to B retired A’s draft without
an explicit cancel. Replayed late confirmations on both views created
nothing. A real pointer drag and confirmation on B created exactly one
revision with one point on the plane. Returning to A left zero revisions
on A, one on B and no draft. Both placement profiles and the mixed
OpenCASTp and collection documentation profiles released their processes.

The focused runs covered 234 distinct passing test cases on Linux with
Python 3.14.10, counting repeated tests once after the fixes. MolSysMT
was an active development checkout during documentation edits. These
results establish source behaviour only. Keep the hosted run, full
suites, human review and exact installed pair for their agreed checkpoints.

Repeat the principal checks in `MolI_dev@3.14` with the optional
providers available. Use a clean disposable checkout for Sphinx.

```bash
python -B scripts/api_resolver.py README.md docs/
python -B -m pytest --receptor=llm tests/test_documentation_pages_run.py tests/test_api_resolver.py tests/test_readme_quickstart_runs.py
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm tests/test_point_placement.py tests/integration/test_opencastp_panel_lifetime.py tests/test_viewer_collection.py::test_collection_mixed_in_jupyterlab tests/test_viewer_collection.py::test_collection_documentation_in_jupyterlab
python -B -m sphinx -b html -W -q docs docs/_build/html
```

## Checking a documentation handoff

After staging any new guide pages, verify the record and links from
the checkout root. Compare the pending task, dependencies and evidence
with the [checkpoint](checkpoints.md#resume-development).

```bash
python -B devtools/devguide_index.py --check
python -B -m pytest --receptor=llm tests/test_devguide_links.py tests/test_devguide_architecture_status.py tests/test_reporting_protocol.py tests/test_devguide_issue.py
git diff --check
git diff --cached --check
```
