"""Guard the affected ranges found in the locked runtime and coverage tools."""

import json
from pathlib import Path

import yaml
from packaging.specifiers import SpecifierSet
from packaging.version import Version

ROOT = Path(__file__).resolve().parents[1]

# Union of affected ranges reported by npm on 2026-10-13 for this dependency
# graph (uibcdf/molsysviewer#242). This offline regression guard complements
# the live registry audit; it cannot enumerate future or other-major advisories.
# body-parser 2.x also includes GHSA-27r3-jxmh-p828 (uibcdf/molsysviewer#266).
# The 2026-11-02 coverage graph adds GHSA-3g3m-2fjr-6pw4 and
# GHSA-g3hv-75wg-m249 (uibcdf/molsysviewer#289).
# The 2026-12-02 audit adds GHSA-ghv9-86vm-4v8m (cross-spawn),
# GHSA-qxr8-q827-836c (glob) and three overlapping minimatch ranges ending
# at 11.0.7 (GHSA-cf2h-pxjq-68xw, GHSA-c859-jr93-m5j4, GHSA-hqmv-qgp3-jx75).
# The 2026-12-26 audit adds GHSA-rfgr-cjwv-66j6 in the coverage tools.
KNOWN_AFFECTED = {
    "body-parser": ">=2.0.0,<2.4.0",
    "brace-expansion": ">=2.0.0,<2.1.7",
    "compression": "<1.8.2",
    "cross-spawn": ">=7.0.0,<7.1.0",
    "form-data": ">=4.0.0,<4.0.6",
    "immutable": ">=5.0.0-beta.1,<5.1.8",
    "glob": ">=9.0.0,<=14.0.5",
    "minimatch": "<=11.0.7",
    "path-to-regexp": ">=8.0.0,<8.4.0",
    "proxy-addr": ">=1.1.0,<2.0.8",
    "qs": "<6.16.0",
    "semver": ">=7.0.0,<7.8.6",
}


def test_lockfile_excludes_observed_advisory_ranges_at_every_depth():
    lock = json.loads((ROOT / "molsysviewer/js/package-lock.json").read_text())
    affected = []
    for path, entry in lock["packages"].items():
        name = path.rsplit("node_modules/", 1)[-1]
        if name in KNOWN_AFFECTED and SpecifierSet(KNOWN_AFFECTED[name]).contains(
            Version(entry["version"]), prereleases=True
        ):
            affected.append(f"{path}@{entry['version']}")
    assert affected == [], affected


def test_live_registry_audit_is_required_before_browser_and_release_qualification():
    workflow = yaml.safe_load((ROOT / ".github/workflows/CI_e2e.yaml").read_text())
    steps = workflow["jobs"]["e2e"]["steps"]
    install = next(i for i, s in enumerate(steps) if s.get("run") == "npm ci")
    audit = next(i for i, s in enumerate(steps) if s.get("run") == "npm audit --audit-level=low")
    build = next(i for i, s in enumerate(steps) if "npm run build:harness" in s.get("run", ""))
    assert install < audit < build
    assert steps[audit]["working-directory"] == "molsysviewer/js"
    assert not steps[audit].get("continue-on-error", False)
