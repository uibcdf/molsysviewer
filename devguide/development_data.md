# Shared development data

Keep code, documentation, tests and other inputs that are versioned with
MolSysViewer in the checkout and deliver them through Forgejo. Put reusable
development inputs and retained validation evidence managed outside Git in
the component's shared area.

On Ixtlilton, use `/fast_data_2/MolI/molsysviewer/local_data/`. The site alias
`/storage/ssd-work/MolI` reaches the same storage. Other hosts use their
configured shared-data root or a verified copy of the required files. Read
shared inputs in place so developer clones can reuse the same bytes. An
optional `local_data` link from a clone can point to that directory. Git
ignores the link and its contents. The regular test suite uses the tracked
fixtures and installed dependencies specified by each test.
[Ixtlilton site profile](https://git.uibcdf.org/MolI/MolI-git/src/branch/main/devguide/entornos/uibcdf/README.md#datos-de-desarrollo-compartidos)

The site grants access through `moli-users`. Use setgid directories (`2770`)
and `umask 0007` for collaborative creation. The top-level site directory
sets the group inherited by new files. Retained receipts go in shared data
or alongside the versioned record in Forgejo. Use temporary run workspaces
for browser profiles and credentials. Retain the useful, shareable parts of
diagnostics in the receipt. Regenerable, disposable files can remain in the
checkout while locally useful. Review them during
[task closeout](temporary_resource_lifecycle.md#disposable-environments-and-caches).
[Site permissions](https://git.uibcdf.org/MolI/MolI-Infraestructura/issues/2)

## Verify inputs from a clone

Run this from the MolSysViewer checkout. Set `data_root` to the shared root
for the host running the check. The [SHA-256 manifest](development_data.sha256)
lists paths relative to the component's `local_data` directory.

```bash
checkout=$(pwd)
data_root=/fast_data_2/MolI
(
    cd "$data_root/molsysviewer/local_data" || exit 1
    sha256sum --check "$checkout/devguide/development_data.sha256"
)
```

For an evidence directory, verify its manifest from inside that directory
with `sha256sum --check SHA256SUMS`. The checkout manifest records each
evidence manifest's hash.

Use a new path for a new revision of an already qualified input. Record the
producer and its revision, relative path and SHA-256 before replacing a local
copy with the verified shared input. Review active runs before retiring old
copies. A compatibility link can preserve a path named by a retained receipt.
[MolI data verification procedure](https://git.uibcdf.org/MolI/MolI-git/src/branch/main/MOLI_GIT_GUIDE.md#shared-development-data)

## MolSysViewer 0.25 rehearsal

The `qualification/0.25/visual/` directory contains the seven frozen MSV files
from the December 2026 visual rehearsal. They cover the pentalanine signed
torsion with a missing value, TcTIM contact persistence, TIM correspondence
and the four 181L cavity representations. These filenames identify this
reviewed set. The manifest identifies each exact MSV archive. The installed
Linux review used the following wheels from `qualification/0.25/wheels/linux-review/`.
[Review and fixture scope](next_tag_0_25.md#december-3-source-and-visual-review)

| Component | Wheel version | Producer revision |
| --- | --- | --- |
| MolSysViewer | `0.24.0+568.g3796c9e4` | `3796c9e4704f649fa1e0ea4be3eb365e31f184e8` |
| MolSysMT | `0.23.0+1123.g3b9ecaf4a` | `3b9ecaf4a2e8d21689384ab805c6717639fa7347` |
| OpenCASTp | `0.1.0+349.g169c15d` | `169c15db967fae8a329fb521c2b4198203da1df3` |

The MolSysViewer wheel `0.25.0+3.g2a85400f` from `2a85400f59aeff6d03586a5aa064d91b5709c5c9`
is in `qualification/0.25/wheels/installed-pair/`. The receiver used it for
the later exact Linux wheel-pair check with MolSysMT `600e76ad4`.
[Installed receiving record](pending_proposals/molsysmt_tools_addon_receiving.md#exact-development-wheels-in-jupyterlab)

### Validation evidence

The shared `qualification/0.25/evidence/` directory holds the following records.

| Directory | Evidence |
| --- | --- |
| `installed-600e76ad4-2a85400f/` | Original JUnit reports, import and kernel receipts, the seven continuous checks and the 30 recovery cycles. `pair-shared.json` selects the same wheel bytes at the shared paths. `pair.json` and `original.sha256` preserve the original run record. |
| `pocket-style-387/` | Tests and browser diagnostics for the `bf4785bf` rehearsal of [MolSysViewer #387](https://git.uibcdf.org/MolI/molsysviewer/issues/387). `evidence/review-source.bundle` preserves that revision for replay from MolSysViewer `4f11fb4c`. |
| `molsysmt-manual-697-701/` | Source integration receipts for MolSysMT #697 through #701 and the follow-up Build/signature checks. The review bundles use MolSysMT `a8bf1f17a` or its recorded descendants. The associated MolSysViewer revision is `4f11fb4c`. |
| `rehearsal-0.25/` | Review patches, scientific inputs, preflight JUnit and import reports, visual captures, and Linux/Python 3.14 qualification receipts for the `8d016bbc` source tag and its rehearsals. The archive preserves the original relative paths under `qualification/`. |

## Sabueso Qt add-on receiving

`qualification/issue-390/qt-3ptb-843b802f.json` records the original 3PTB
archive, imported modules and served runtime for the BindingMT Docking
Explorer review. The original client blocked the panel module. The fixed
client restored all five pose rows and `pose_1` at position 4 and frame 0
after closing and reopening the model. The native interaction filter
preserved the stored three hydrogen bonds and two hydrophobic observations.
[MolSysViewer #390](https://git.uibcdf.org/MolI/molsysviewer/issues/390) · [Sabueso #154](https://git.uibcdf.org/MolI/sabueso/issues/154)

## December 5 installed Linux preflight

`qualification/pre-1.0/2026-12-05-linux/` holds the three MolSysViewer wheels
used for the original and corrected observations on Ixtlilton. The common
MolSysMT wheel remains in that component's shared area. `receiving.json`
identifies each run's wheel, renderer, import hashes, media checks and scene
inventory. `pair-shared.json` selects the corrected wheels for MolSysMT's
installed Jupyter guard. `SHA256SUMS` covers the retained artifacts. The small source
bundle preserves the original comparison wheel's producer `092e10d0`;
the two subsequent producers `4b8c50ec` and `925b4d96` are on Forgejo.
[Checkpoint and remaining acceptance](checkpoints.md#december-5-installed-linux-preflight)

## December 11 installed integrity checks

`qualification/pre-1.0/2026-12-11-integrity/` contains the Linux development
wheel for MolSysViewer [61f37ee0](https://git.uibcdf.org/MolI/molsysviewer/src/commit/61f37ee0d3c3c11354144c2cdfc102944d06ae0f),
`pair-shared.json`, `verified.json` and `SHA256SUMS`. Check the outer manifest
above, then the inner one. Verify the MolSysMT wheel against the separate
digest in the pair receipt before reuse. It stays in MolSysMT's shared area.

The MolSysViewer wheel has SHA-256
`824212a35a04a67494db38a8db643279ffa7cfb98b4f9a1c0357c4ca78505d01`.
Its runtime matches the Git blob committed in
[30221296](https://git.uibcdf.org/MolI/molsysviewer/src/commit/302212969093085f325a5309e4576fc29a6a9ac9).
Build from an isolated source tree with dependencies directly under
`molsysviewer/js/node_modules`. A symlink to another checkout produced a
different bundle with the same embedded version. Byte equality was checked
again after rebuilding and repeating the tests.

The receipt lists the 43 passing cases, loaded module hashes and the two
[shared session checks](next_tag_0_26.md). The environment inherited
supporting packages from `MolI_dev@3.14`. Both scientific distributions
and the add-on loaded from the temporary environment's own site-packages.
The environment has been retired.
