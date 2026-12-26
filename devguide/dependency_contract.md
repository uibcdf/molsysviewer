# Dependency contract audit

`pyproject.toml` is authoritative for runtime requirements and Python bounds.
`devtools/dependency_contract.toml` inventories their secondary routes without
duplicating versions: one noarch Conda recipe, development/test/docs environments
and the Python 3.14 source-pair environment. The latter supplies MolSysMT from
an exact checkout instead of the solver. The packaging environment is excluded
with a reason; its Packaging dependency is used by the metadata reader itself.

Run `python devtools/audit_dependency_contract.py`. It is read-only, does not
import MolSysViewer or scientific providers, and exits 1 on drift or unsupported
input. Recipes preserve all canonical constraints exactly. Environments may
strengthen simple version intervals; missing or weaker constraints fail. Empty,
duplicate, conditional, URL and unsupported dependency declarations fail closed.
New managed environments, recipes or sibling checkouts require classification.
Discovered inventory keys use repository-relative paths with `/` on every host;
native file access and installed-source paths retain their platform semantics.
Only `actions/checkout@...` steps declare workflow source checkouts. A
verification action's `repository` argument identifies external evidence and
must not be interpreted as a local installation route (`uibcdf/molsysviewer#136`).

After installing a controlled local source, run the same audit with
`--installed-source 'molsysmt=/path/to/checkout@FULL_SHA'`. It requires a clean
checkout at that commit, an installed version satisfying the public requirement
and local installation provenance pointing to that checkout. It does not import
the provider or verify its scientific capabilities. VCS URL installs are outside
this bounded local-checkout route and are refused.

The local-origin record identifies the installation path; it does not hash
installed Python or native code. CI must perform this check immediately after
installing the exact checkout. Artifact hashes and installed scientific/API
verification continue to belong to the separate candidate qualification.

The Conda workflow checks metadata before wheel construction and package upload.
The `dependencies` step runs first in the local release gate; metadata-only CI
runs independently of the scientific suite. Source-pair CI additionally checks
the installed exact provider before native-resource and scientific consumers.

Metadata consistency, source identity and installed API compatibility are
separate evidence. Preserve the installed-pair release checks and the compatible
published-provider gate for Interactions (`uibcdf/molsysviewer#114`). A controlled
source result neither changes public floors nor establishes a public installer
route. This local adoption is tracked by `uibcdf/molsysviewer#106`; it does not
declare platform-wide adoption of `uibcdf/moli#21`.

## Development and frozen source candidates

Python 3.14 source-pair CI runs on qualifying main pushes and PRs using the
same path filters and exact provider pin. The development baseline uses
MolSysMT `bde4e73bb815dc70d7a1ef562ee9b2fd79409fbe` with the
`molsysviewer.View` form. Neither checkout receives a candidate tag on
these events. Both run the installed-source audit, native checks,
installed-pair scientific tests and complete MolSysViewer suite. Notebook
execution includes the home page and the content tree. A manual frozen
run requires an explicit `molsysmt_version` and checks the two candidate
tags against the exact source commits. A development check never qualifies an installed public
artifact or authorizes moving a published tag (`uibcdf/molsysviewer#137`).

For automatic development events, install both source candidates first, then
run `npm run build:runtime` and reinstall the Viewer before source validation.
This binds the bundled runtime to the development version without rewriting JS
package metadata or introducing a release tag. Manual frozen-candidate events
retain the declared canonical version. Any temporary tag created for an
installation is removed before release-history and capability checks; an
existing tag is not removed. The workflow ordering is guarded by
`tests/test_source_workflow_coverage.py`; the development tagging policy is
guarded by `tests/test_python_ecosystem_contract.py`.

For a manual development handoff, use `source_receiving=true` with the exact
provider commit. It builds/reinstalls the development runtime and assigns no
candidate version tags to either source. This mode preserves the same origin,
native, Python, browser and notebook checks and original per-platform JUnit.
The default false mode retains frozen-candidate handling. The
[2026-11-02 review](runtime_dependency_review_20261102.md) records runtime floor
rationale, optionality, actual delivery routes and remaining release prerequisites.

The scientific source baseline also supplies the pinned provider's own runtime
floors and runs `python -m pip check` immediately after both installations.
This catches dependency metadata contradictions introduced by `--no-deps`;
it does not replace exact origin checks or behavioral qualification. Test
fixture dependencies such as RDKit belong to the test/development environments,
not to the mandatory Viewer runtime requirements (`uibcdf/molsysviewer#161`).

The test environment also supplies JupyterLab, ipykernel and psutil for the
actual live-kernel/browser work-file regression under #319. They remain
test-only dependencies. Core browser CI invokes that guard explicitly, and the
strict release gate has a separate `jupyter` step: the optional local pytest
profile's skip cannot satisfy it. Only safe command receipts are uploaded;
raw localhost-server/browser logs can contain ephemeral credentials and remain
in the guarded receiving directory.

## JavaScript registry advisories

After a clean `npm ci`, core browser CI and the local release gate require
`npm audit --audit-level=low` for the entire locked graph, including development
dependencies. A registry/acquisition failure is not a clean audit. Preserve the
before/after JSON when repairing advisories and inspect compatible transitive
updates without implicitly updating Mol* (`uibcdf/molsysviewer#242`). The offline
guard in `tests/test_javascript_dependency_audit.py` checks the affected ranges
observed on 2026-10-13 at every lockfile depth; the live audit finds later notices.
Neither a clean audit nor severity alone proves browser exploitability.

The 2026-11-02 review additionally qualifies test-exclude-scoped glob/minimatch
overrides under #289. They affect only coverage tooling; remove them when its
maintained dependency ranges admit unaffected versions and requalify traversal,
unit execution and the full audit.

On 2026-12-02 the live audit reported three affected packages in the coverage
toolchain. The lockfile now selects `cross-spawn` 7.1.2, `glob` 14.0.7,
`minimatch` 11.0.10 and the latter tools' `@isaacs/nonrecursive-glob-match`
1.1.0. A clean install returned zero registry advisories. All 498 unit tests
passed, including actual file traversal with exclusions and negation. The
coverage run measured 1,184 executed functions in 121 production source files.
The locked Mol* runtime stayed at 5.13.1. [Offline regression guard](../tests/test_javascript_dependency_audit.py)

JavaScript source coverage uses linked esbuild maps and c8 post-remap filtering
under #290. Accept only reports whose source records resolve to existing
`molsysviewer/js/src/**/*.ts`, whose LCOV line/function counters agree with the
JSON summary, and whose real local-UI-model functions were executed. A successful
test exit, an existing file or an all-lines-hit/zero-function report is
insufficient. `tests/test_js_source_coverage.py` exercises real mapped/unmapped
production code and rejected reports. This is unit-bundle coverage, not an
all-source, browser, artifact or scientific qualification; no new percentage
threshold is imposed.
