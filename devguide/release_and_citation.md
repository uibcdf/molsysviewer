# Release Citation and Zenodo Contract

This document is normative for MolSysViewer's citation and preservation lifecycle.
The operational package and runtime release procedure remains
[`docs/content/developer/releasing.md`](../docs/content/developer/releasing.md).

## Identifiers

MolSysViewer already has a working Zenodo family:

| Identifier | Role |
|---|---|
| `10.5281/zenodo.18072956` | stable concept DOI for MolSysViewer |
| `10.5281/zenodo.18072957` | version DOI for the archived `0.7.0` release |

The concept DOI is stable across releases. README badges, documentation landing
pages, `CITATION.cff`, and general project citations use it. Zenodo assigns a
distinct version DOI after ingesting each GitHub Release; use that DOI when a
paper or workflow must identify the exact archived source.

The historical `10.5281/zenodo.8092688` DOI belongs to a MolSysMT release. It is
not a MolSysViewer identifier and must not appear on current citation surfaces.

## Metadata authority

- `CITATION.cff` is the canonical user-facing citation record and powers GitHub's
  **Cite this repository** control. It owns title, authors, ORCIDs, release
  version, release date, concept DOI, license, and repository URL.
- `.zenodo.json` owns Zenodo-specific metadata. Because it exists, Zenodo's
  GitHub ingestion ignores `CITATION.cff`; shared fields must therefore agree.
- README, the documentation home page, the citation page, and the downloadable
  BibTeX are derived surfaces. They are not independent authorities.

## What is automated

Enabling MolSysViewer once in Zenodo's GitHub integration connects future
GitHub Releases to the existing DOI family. A pushed tag alone does not request
Zenodo ingestion. Publishing a GitHub Release archives its tagged snapshot and
creates a version DOI asynchronously.

Normal publication uses no Zenodo token and no additional deposition action.
Public verification uses Zenodo's unauthenticated records API. Direct deposits,
uploads, DOI reservation, and publication through the REST API require a token
and are recovery mechanisms, not a second normal path. Never use direct
deposition and GitHub ingestion for the same release.

Official references:

- [Enabling a GitHub repository in Zenodo](https://help.zenodo.org/docs/github/enable-repository/)
- [Archiving a GitHub Release](https://help.zenodo.org/docs/github/archive-software/github-upload/)
- [CITATION.cff precedence](https://help.zenodo.org/docs/github/describe-software/citation-file/)
- [.zenodo.json precedence](https://help.zenodo.org/docs/github/describe-software/zenodo-json/)
- [Zenodo REST API](https://developers.zenodo.org/)

## Preparing a release

Prepare metadata on the candidate before tagging:

```bash
python devtools/prepare_release.py X.Y.Z
python devtools/validate_citation.py --expected-version X.Y.Z
```

The preparation command updates release-specific fields in `CITATION.cff` and
the derived documentation and BibTeX surfaces. Review its diff.

**It updates files, not tests.** `tests/test_citation_release_tools.py` used to pin the
expected version as a literal, which passed for a year and then stopped the release gate
for 0.22.0 — the first release since it was written. It reads the version from
`CITATION.cff` now, so preparing a release no longer leaves a test behind. Anything else
added here that hard-codes the current version will spring the same trap, and only during
a release. It does not
create a tag, GitHub Release, Zenodo record, Conda package, or npm package.
New public releases use canonical `X.Y.Z` versions and matching tags, under
MolSysSuite's release-version policy linked in `MOLSYSSUITE_GUIDE.md`. Public
prerelease tags are disallowed. Legacy metadata-tool parsing of prerelease
strings is not permission to publish one; candidate evaluation uses exact
commits and staging artifacts.

Run the complete release gate described in the developer release guide. A
candidate commit must not use `[skip ci]`.

## Source archive checkpoints

Use annotated `archive/<description>` tags to preserve source without publishing
packages. Record the exact commit, purpose and owner in the annotation. Such a
tag is not a package version, GitHub Release, citation-preserved public release
or authorization to build/upload/promote. Keep it fixed once pushed.

The [adopted suite policy caller](checkpoints.md#molsyssuite-policy-receiving) runs on every
tag (`tags: ["**"]`). Versioningit excludes `archive/*`, preserving derivation
from canonical release tags. The npm publisher excludes archive tags and
rejects noncanonical dispatch input before package commands. Conda's existing
release/dispatch and promotion guards also require canonical release identity.
Do not create a GitHub Release or dispatch publication for an archive marker.

The 2026-10-08 checkpoint `archive/pre-0.24.1-20261008` reserves no public
0.24.1 identity. Its purpose and scoped evidence are in
[the checkpoint record](archive_tag_checkpoint_20261008.md).
`tests/test_archive_tags.py` exercises real Git/versioningit and negative Conda
route requests; `tests/test_npm_publish_workflow.py` executes the early npm
identity guard for canonical, archive and prerelease input. A later 0.24.1
release still needs its own qualified exact artifacts and authorization.

## Historical publications not being recovered — 2026-10-07

The principal maintainer closes `uibcdf/molsysviewer#82` and
`uibcdf/molsysviewer#89` as superseded by the verified 0.24.0 release. Preserve
all historical tags. Do not backfill GitHub Releases/Zenodo for 0.22.0 or
0.23.0, or npm runtimes for 0.20.1, 0.22.0 or 0.23.0, under this decision.
Those historical artifacts remain absent; this is not a retroactive delivery
claim. Old CDN exports require regeneration with a published matching runtime,
or a self-contained export from an available installation.

For each future release, the operator must review the exact tag's completed
npm workflow, verify package identity and matching CDN bytes, verify the
public Conda files and installed pair, then verify GitHub Release/Zenodo.
A pushed tag, successful build or queued workflow is not publication completion.
Record failed or pending steps and keep the publication checkpoint open until
independent public verification passes. Never silently move npm `latest` to
an older version, retag a release or duplicate a promotion to obtain green CI.
Existing version-resolution and npm injection guards protect the failures
behind the historical gaps; they do not replace this operator verification.

## Publishing and verifying

After the exact candidate passes its gates:

1. create and push the version tag on that commit;
2. verify the matching npm runtime according to the developer release guide;
3. publish the GitHub Release, which starts Zenodo ingestion and the Conda
   route check; for a staged route, dispatch the exact SHA-256 promotion
   workflow and independently verify the public package record;
4. verify the Zenodo record:

   ```bash
   gh workflow run verify-zenodo-release.yaml --repo uibcdf/molsysviewer -f version=X.Y.Z
   ```

The `verify-zenodo-release.yaml` workflow performs the fourth step after a
release is published. The verifier checks the published state, concept and
version DOIs, declared version, repository identity, and the versioned source
archive. MolSysViewer's `.zenodo.json` declares repository-level related
identifiers, so the contract does not assume that Zenodo adds a `/tree/<tag>`
identifier. Delayed ingestion is not a reason to create a duplicate manual
deposit; rerun the verifier first.

## What the 0.23.4 paired release taught us

The 2026-09-25 release paired Viewer 0.23.4 with MolSysMT 0.22.4. Its
staging and public installed-pair matrices both passed 20/20 across five
platforms and Python 3.11–3.14. These are separate pieces of evidence: a
successful staging solve does not prove public-channel availability. The
shared paired-release policy belongs in `uibcdf/molsyssuite#27`; the local
operator procedure remains in
[`docs/content/developer/releasing.md`](../docs/content/developer/releasing.md).

For a future Viewer release, freeze the exact version and candidate commit
before the expensive build. Validate the **ordinary Python wheel's**
packaged `viewer.js` version before tagging; Conda and npm rebuild the bundle
and can conceal a stale source-tree asset (`uibcdf/molsysviewer#102`). A
correction to a staged package must use a new immutable build coordinate.
After the tag, verify the tag-triggered npm publication and CDN separately
from the GitHub-Release-triggered Conda route. A second npm publish on the
Release is an error, not an extra release step (`uibcdf/molsysviewer#104`).

The 0.23.4 promotion action uploaded the exact public noarch file, but its
duplicated final verifier exited 1 after finding the right URL; independent
public package queries and installations established availability. Do not
rerun a mutating promotion merely to change a badge
(`uibcdf/molsyssuite#48`). Instead, dispatch
`.github/workflows/verify_public_conda_package.yaml` with the exact version,
build number and SHA-256; it checks the public `main` label and solver-visible
index without credentials or another promotion. The release's bounded visible
Qt and hosted E2E exception was specific to that pre-1.0 release. The strict
1.0 gate now requires hosted **core** E2E, while Qt remains experimental and
remote-only E2E belongs to post-1.0 (`uibcdf/molsysviewer#100`).

Both Zenodo source records appeared after the initial 900-second verifier
window. The Viewer verifier subsequently passed for
[0.23.4](https://doi.org/10.5281/zenodo.22959304); the sole archived file is
`uibcdf/molsysviewer-0.23.4.zip` (23,694,420 bytes,
`md5:2cfe76a5ea9ec2894964926db81c2609`). A timeout during asynchronous
ingestion is a pending observation, not proof that a deposit failed. Confirm
the public record and file inventory before any DOI claim or recovery action
(`uibcdf/molsyssuite#49`). Zenodo did not archive the Conda/npm packages.

## Recovery

- Correct metadata before tagging and rerun the exact candidate gates.
- Never silently retag a published release.
- If ingestion is delayed, rerun verification.
- If Zenodo rejects a release, inspect the repository's integration state and
  metadata before considering manual recovery.
- Preserve an incorrect published record and use Zenodo's supported controls or
  support channel. Never repoint a DOI.


## Resumable ingestion verification

Adopted under uibcdf/molsysviewer#132 and uibcdf/molsyssuite#49.
The workflow calls the common provider pinned to `2cc2d9bfe80f14a981d40bc109ecdf2af39b693b`.
Its publication probe runs once, then scheduled read-only scans run nominally
every six hours. Manual dispatch accepts an exact public tag or an empty version
to scan. No component runtime or scientific suite is installed or executed.

The fixed coverage cutoff is `2026-09-25T00:00:00Z`, including the paired release.
It is not advanced as time passes or later releases appear. Public prereleases
are included; drafts and unpublished tags are excluded. Reruns preserve the
original GitHub publication timestamp and its 72-hour intervention deadline.

Inspect the sanitized `zenodo-public-evidence` artifact and job summary:
`ingestion_pending` before the deadline is an operationally successful probe,
not completed archival. Only `verified` with distinct DOI and exact source file
inventory supports citation sign-off. `invalid` and conclusive overdue `absent`
fail; incomplete/network/service queries remain `temporarily_unavailable` and
fail separately. Scheduled runs can be delayed or dropped; maintainers inspect
overdue evidence and dispatch manually if needed. Late records remain recoverable.

The component maintainer owns overdue investigation and its local issue; an
authorized Zenodo maintainer checks account-side status before any replay or
manual deposit. The common normative policy, bounds and exceptions are routed
through MOLSYSSUITE_GUIDE.md. No release, webhook, deposit, metadata or package
promotion is mutated by verification. Existing one-off verifier helpers are
historical diagnostics; workflow evidence from the common provider owns current
archival sign-off and recovery. These checks do not establish Conda/npm archival.
