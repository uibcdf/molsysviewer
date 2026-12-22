"""The strict 1.0 checks that must pass, in one command.

Gate 11 of the pre-1.0 plan asks for "the final smoke matrix and release-version
consistency checks". This is that command. It runs what can be run and **refuses to be
silent about what cannot**: a step whose prerequisite is missing is reported as `BLOCKED`
with the reason, and the gate exits non-zero. A gate that skips what it cannot do is a
gate that passes on an untested release.

    python devtools/release_gate.py             # everything runnable
    python devtools/release_gate.py --list      # what it would run, and what is blocked
    python devtools/release_gate.py --only python,version

Most checks also run in the suite: the suite catches regressions during development,
while this command reports the candidate's runnable and blocked checks together.
Use --candidate-evidence PLAN.json for the exact staging/public installed pair
and hosted core E2E evidence. Missing evidence blocks; contradictory evidence
fails. --pre-release only assesses a 0.x candidate, and declared exceptions
never become passing checks or strict 1.0 clearance (issue #103).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from release_evidence import CandidateEvidence

ROOT = Path(__file__).resolve().parents[1]
JS_ROOT = ROOT / "molsysviewer" / "js"


@dataclass
class Step:
    name: str
    what: str
    command: list[str] | None
    #: Returns a reason when the step cannot run, or None when it can.
    blocked_by: object = None
    cwd: Path = ROOT
    evidence: bool = False


def _node_available() -> str | None:
    if shutil.which("npm") is None:
        return "npm is not on PATH"
    if not (JS_ROOT / "node_modules").is_dir():
        return "molsysviewer/js/node_modules is missing; run `npm ci` in molsysviewer/js"
    return None


def _jupyter_available() -> str | None:
    missing = [
        name for name in ("jupyterlab", "ipykernel", "anywidget", "psutil") if importlib.util.find_spec(name) is None
    ]
    if missing:
        return f"live Jupyter receiving requires {', '.join(missing)}; use the test environment"
    return _node_available()


STEPS = (
    Step(
        "dependencies",
        "dependency metadata and source routes agree",
        [sys.executable, "devtools/audit_dependency_contract.py"],
    ),
    Step(
        "python",
        "the full core Python suite; experimental native Qt runs separately",
        [sys.executable, "-m", "pytest", "tests/", "-m", "not qt_runtime", "-q", "-x"],
    ),
    Step("devguide", "generated indexes are current", [sys.executable, "devtools/devguide_index.py", "--check"]),
    Step("citation", "citation and Zenodo metadata agree", [sys.executable, "devtools/validate_citation.py"]),
    # The capability audit's currency, the API inventory baseline and the wheel build are
    # covered by the suite above and are deliberately not repeated here. A gate step that
    # ran their writers instead of their checks would regenerate rather than refuse, which
    # is worse than not checking at all.
    Step(
        "version", "one version across the package, the built runtime and the npm manifest", None
    ),  # reads rather than shells out; see _check_version_consistency
    Step("typescript", "tsc is clean", ["npx", "tsc", "--noEmit"], blocked_by=_node_available, cwd=JS_ROOT),
    Step(
        "npm_audit",
        "the complete locked JS graph has no registry advisories",
        ["npm", "audit", "--audit-level=low"],
        blocked_by=_node_available,
        cwd=JS_ROOT,
    ),
    Step("js", "the JS unit suite", ["npm", "run", "test:js"], blocked_by=_node_available, cwd=JS_ROOT),
    Step("runtime", "the runtime builds", ["npm", "run", "build:runtime"], blocked_by=_node_available, cwd=JS_ROOT),
    Step("perf", "the performance gates hold", ["npm", "run", "test:perf"], blocked_by=_node_available, cwd=JS_ROOT),
    Step(
        "e2e",
        "all core E2E suites in one real browser; remote preview is post-1.0",
        ["npm", "run", "test:e2e:core"],
        blocked_by=_node_available,
        cwd=JS_ROOT,
    ),
    Step(
        "jupyter",
        "actual kernel/widget capture, perturbed-camera restoration, cancellation and timeout",
        [sys.executable, "tests/_jupyter_live_capture.py"],
        blocked_by=_jupyter_available,
    ),
    Step("conda", "the exact installed Conda pair from staging", None, evidence=True),
    Step("public_conda", "the exact installed pair and solver-visible public files", None, evidence=True),
    Step("hosted_e2e", "hosted core E2E with the exact MolSysViewer commit and MolSysMT archive", None, evidence=True),
)


def _check_version_consistency(
    reported: str | None = None,
    runtime: Path | None = None,
    manifest: Path | None = None,
) -> tuple[bool, str]:
    """The version the package reports must be the one built into the runtime.

    `viewer.js` carries the version that built it, so a runtime rebuilt from a different
    checkout than the wheel is the failure this catches — and it is invisible until a user
    reports a mismatch in the browser console.

    The three inputs are arguments so the suite can check the comparison with versions it
    chooses. Called with none, as the gate calls it, it reads this checkout — and that
    reading belongs to the gate, not to the suite: in a development checkout the two
    legitimately disagree from the first commit after a release until the runtime is
    rebuilt, and a unit test asserting otherwise fails on every developer's machine for a
    condition that only matters at publish time (uibcdf/molsysviewer#88).
    """
    if reported is None:
        import importlib

        reported = importlib.import_module("molsysviewer").__version__

    runtime = runtime or ROOT / "molsysviewer" / "viewer.js"
    manifest = manifest or JS_ROOT / "package.json"
    if not runtime.is_file():
        return False, "molsysviewer/viewer.js is missing; run `npm run build:runtime`"

    # The exact string, anywhere in the bundle. `build:runtime` writes the version that
    # built it, so an exact match is the invariant; a loose numeric match would pass on a
    # runtime built from a different checkout, which is the failure this exists to catch.
    text = runtime.read_text(encoding="utf-8", errors="replace")
    if reported not in text:
        return False, (
            f"molsysviewer reports {reported!r} and viewer.js does not carry that string; run `npm run build:runtime`"
        )

    # The npm manifest is *reported*, not enforced. `npm run build` is
    # `sync:pyversion && build:runtime`, and the publish workflow runs `npm run build`, so
    # a lagging `package.json` is repaired at publish time. Failing on it would make the
    # gate refuse a release over something CI fixes — a false gate is worse than a missing
    # check, because it teaches people to pass `--only`.
    #
    # `viewer.js` is different and is enforced above: Python packaging never runs npm, so
    # a stale runtime ships in the wheel exactly as it sits in the checkout.
    base = reported.split("+", 1)[0]
    package = json.loads(manifest.read_text(encoding="utf-8"))
    declared = package.get("version", "")
    note = (
        ""
        if declared == base
        else (f"; molsysviewer/js/package.json lags at {declared!r} — harmless, `npm run build` syncs it on publish")
    )
    return True, f"viewer.js carries {reported}{note}"


def _run(step: Step, evidence: CandidateEvidence | None = None) -> tuple[str, str, float]:
    started = time.monotonic()

    if step.blocked_by is not None:
        reason = step.blocked_by()
        if reason:
            return "BLOCKED", reason, 0.0

    if step.name == "version":
        passed, detail = _check_version_consistency()
        return ("PASS" if passed else "FAIL"), detail, time.monotonic() - started

    if step.evidence:
        state, detail = (evidence or CandidateEvidence(None, ROOT)).evaluate(step.name)
        return state, detail, time.monotonic() - started

    if step.command is None:
        return "BLOCKED", "no command and no reason declared — this is a bug in the gate", 0.0

    completed = subprocess.run(step.command, cwd=step.cwd, capture_output=True, text=True)
    elapsed = time.monotonic() - started
    if completed.returncode == 0:
        return "PASS", "", elapsed
    tail = (completed.stdout or "").strip().splitlines()[-6:]
    error = (completed.stderr or "").strip().splitlines()[-6:]
    return "FAIL", "\n".join(tail + error), elapsed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="show the steps and exit")
    parser.add_argument("--only", default="", help="comma-separated step names")
    parser.add_argument("--candidate-evidence", type=Path, help="reviewed exact candidate and run identities")
    parser.add_argument("--pre-release", action="store_true", help="assess a 0.x candidate; never clear strict 1.0")
    arguments = parser.parse_args(argv)

    names = arguments.only.split(",") if arguments.only else [step.name for step in STEPS]
    if len(names) != len(set(names)) or any(name not in {step.name for step in STEPS} for name in names):
        parser.error("--only must name distinct existing steps")

    selected = [step for step in STEPS if step.name in names]

    if arguments.list:
        for step in selected:
            reason = step.blocked_by() if step.blocked_by else None
            if step.evidence:
                reason = (
                    "exact-candidate evidence missing; supply --candidate-evidence"
                    if arguments.candidate_evidence is None
                    else None
                )
            state = f"BLOCKED — {reason}" if reason else "runnable"
            print(f"  {step.name:<11} {step.what}\n              {state}")
        return 0

    reported_version = None
    if arguments.candidate_evidence is not None:
        import importlib

        reported_version = importlib.import_module("molsysviewer").__version__
    evidence = CandidateEvidence(
        arguments.candidate_evidence, ROOT, pre_release=arguments.pre_release, reported_version=reported_version
    )
    results = []
    for step in selected:
        state, detail, elapsed = _run(step, evidence)
        results.append((step, state, detail))
        stamp = f"{elapsed:5.1f}s" if elapsed else "     -"
        print(f"[{state:<7}] {stamp}  {step.name:<11} {step.what}")
        if detail:
            for line in detail.splitlines():
                print(f"                        {line}")

    return _summarize(results, partial=bool(arguments.only), pre_release=arguments.pre_release)


def _summarize(results, *, partial=False, pre_release=False):
    failed = [s.name for s, state, _ in results if state == "FAIL"]
    blocked = [s.name for s, state, _ in results if state == "BLOCKED"]
    exceptions = [s.name for s, state, _ in results if state == "EXCEPTION"]

    print()
    print(
        f"{len(results) - len(failed) - len(blocked) - len(exceptions)} passed, "
        f"{len(failed)} failed, {len(blocked)} blocked, {len(exceptions)} exceptions"
    )

    if failed:
        print("\nRELEASE BLOCKED — failing: " + ", ".join(failed))
        return 1
    if blocked:
        print("\nRELEASE NOT CLEARED — these could not run: " + ", ".join(blocked))
        print("Each is reported above with its reason. A release needs every one of them run, not skipped.")
        return 2
    if exceptions:
        print("\nPRE-1.0 EXCEPTIONS — not passing checks: " + ", ".join(exceptions))
        print("RELEASE NOT CLEARED — exceptions never satisfy strict 1.0.")
        return 2
    if pre_release:
        print("\nSelected pre-1.0 checks passed; strict 1.0 release is not cleared.")
        return 0
    if partial:
        print("\nSelected checks passed; the complete release gate was not run.")
        return 0
    print("\nEvery gate step passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
