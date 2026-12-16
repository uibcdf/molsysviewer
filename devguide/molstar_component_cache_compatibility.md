# Mol* component-cache compatibility

MolSysViewer's build applies a narrow lifetime repair to the private native
component-name cache. The [cache module](../molsysviewer/js/scripts/molstar/component-cache.mjs)
targets only the reviewed npm Mol* 5.13.1 source. The
[shared builder](../molsysviewer/js/scripts/molstar-compatibility.mjs) checks
the [version and SHA-256](../molsysviewer/js/scripts/reviewed-component-cache.json).
Runtime, unit and browser-harness builds use the same adapter. Unknown
versions or changed imported source fail the build for review. Installed
`node_modules` files are never edited; the dependency version and lock remain
unchanged by this repair. The explicit dependency upgrade is separately
qualified under [#372](pending_proposals/qualify_molstar_5_13_1_pre_1_0.md).

For absent/empty `chem_comp`, the original `getUniqueComponentNames` uses
`memoize1`'s unbounded strong Map keyed by BasicData. The key retains atom_site
and coordinate storage. The repair changes only that private cache to weak
object keys. It leaves generic `memoize1`, component definitions and numeric
data unchanged. It does not copy, detach or erase coordinate buffers.

Upstream already documents this as `01/B1 = 04/B1`; it is not a new discovery.
The [independent review](molstar_component_cache_report_review_20261112.json)
receives exact unmodified npm 5.4.1 and public 5.13.1 reproductions plus
current-source controls. The
[receiving record](molstar_component_cache_receiving_20261112.json) separates
working source, actual Jupyter before/after and still-pending broader gates.
The actual-host guard is
`tests/test_jupyter_live_capture.py::test_live_jupyter_controller_release`;
that earlier receipt retains its original provider identity. The current
5.13.1 source additionally passes native/repaired chemistry, five independent
table/buffer lifetime controls and consumed-module origin assertions in
`tests/test_molstar_compatibility.py`. Neither scope alone qualifies the whole
migration or an installed artifact.

The source retirement defect is resolved under #356. Current 5.13.1 runtime
receiving `826` passes that same actual-Jupyter guard; `809` separately receives
the canonical thirty-cycle lifetime/metrology protocol. The
[closeout](prolonged_receiving_closeout_20261114.json) retains their distinct
inputs and host-memory limits. Native replacement monitoring remains #363;
closing the source defect does not remove the adaptation or qualify the
complete #372 migration/installed candidate.

This is a temporary provider-compatibility adaptation owned by MolSysViewer's
maintainers under uibcdf/molsysviewer#356. Diego requested local tracking
instead of another upstream report; uibcdf/molsysviewer#363 owns monitoring
and eventual removal. No upstream issue/PR is published or authorized.
Review by **2026-12-12**, or earlier at the next dependency/release checkpoint.
The removal condition is a published native replacement received against the
same lifetime and independent-view controls, with applicable combined gates.
The adopted public 5.13.1 migration is scoped under #372; #115 retains later
v6/evolution and native-replacement work. Neither this exception nor the small passing guard
certifies the full prolonged campaign, installed artifacts or a release.
