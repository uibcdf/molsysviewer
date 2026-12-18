import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS_ROOT = ROOT / "molsysviewer" / "js"
E2E_ROOT = JS_ROOT / "tests" / "e2e"


def test_default_e2e_command_runs_the_complete_suite():
    package = json.loads((JS_ROOT / "package.json").read_text(encoding="utf-8"))

    assert package["scripts"]["test:e2e"] == "npm run test:e2e:all"
    assert package["scripts"]["test:e2e:one"] == "npm run test:e2e:region-hide"
    assert "e2e-runner.js" in package["scripts"]["test:e2e:all"]


def test_core_and_remote_evidence_lanes_are_explicit():
    package = json.loads((JS_ROOT / "package.json").read_text(encoding="utf-8"))
    runner = (E2E_ROOT / "e2e-runner.ts").read_text(encoding="utf-8")
    workflow = (ROOT / ".github" / "workflows" / "CI_e2e.yaml").read_text(encoding="utf-8")

    assert "--lane=core" in package["scripts"]["test:e2e:core"]
    assert "--lane=portable" in package["scripts"]["test:e2e:portable"]
    assert "--lane=remote-portable" in package["scripts"]["test:e2e:remote-portable"]
    assert "--lane=server-gpu" in package["scripts"]["test:e2e:server-gpu"]
    remote_block = runner.split("const REMOTE_SUITES = new Set<string>([", 1)[1].split("])", 1)[0]
    assert set(re.findall(r'"([^"]+)"', remote_block)) == {"remote-client-rendering", "remote-input", "remote-session"}
    gpu_block = runner.split("const SERVER_GPU_SUITES = new Set<string>([", 1)[1].split("])", 1)[0]
    assert set(re.findall(r'"([^"]+)"', gpu_block)) == {"remote-session"}
    assert "SUITES.filter(suite => !REMOTE_SUITES.has(suite))" in runner
    assert "REMOTE_SUITES.has(suite) && !SERVER_GPU_SUITES.has(suite)" in runner
    assert "SUITES.filter(suite => !SERVER_GPU_SUITES.has(suite))" in runner
    assert "SUITES.filter(suite => SERVER_GPU_SUITES.has(suite))" in runner
    assert "run: npm run test:e2e:core" in workflow
    assert "run: npm run test:e2e:remote-portable" in workflow
    assert "github.event_name != 'workflow_dispatch' || inputs.e2e_lane == 'core'" in workflow
    assert "github.event_name == 'workflow_dispatch' && inputs.e2e_lane == 'remote-portable'" in workflow
    assert "E2E_ALLOW_SKIP" not in workflow


def test_e2e_runner_inventory_matches_every_scientific_suite():
    suite_paths = sorted(E2E_ROOT.glob("*.e2e.ts"))
    expected = {path.name.removesuffix(".e2e.ts") for path in suite_paths}
    package = json.loads((JS_ROOT / "package.json").read_text(encoding="utf-8"))
    runner = (E2E_ROOT / "e2e-runner.ts").read_text(encoding="utf-8")
    suite_block = runner.split("const SUITES = [", 1)[1].split("] as const;", 1)[0]
    declared = set(re.findall(r'"([^"]+)"', suite_block))

    # Hardcoded on purpose: adding an E2E file without registering it in the
    # runner (or vice versa) must be a deliberate, visible change.
    # 27 since 2026-08-01: `panel-popup-welcome`, which pins that the popped-out
    # Studio/Add-ons window shows its panels rather than the welcome card.
    # 28 since 2026-08-01: `global-reprs-across-loads`, which pins that a second
    # load does not leave the whole pointing at the structure it replaced.
    # 29 since 2026-08-02: `endpoint-lifecycle`, which pins that closing a popup
    # releases only that endpoint's transfer state (Phase 5).
    # 30 since 2026-08-06: `exported-page-framing`, which opens a real exported
    # page as a file and pins that it frames its own scene. The export inherits
    # camera authority and has no Python to ask again, and nothing had ever
    # looked at its camera.
    # 31 since 2026-09-02: `bioassembly-chain-identity`, which pins that copies
    # sharing an author chain label still build one chain of hierarchy each.
    # Mol* groups by the label's value, so a 60-copy assembly collapsed into the
    # asymmetric unit's five chains: every atom arrived and only one copy could
    # be traced as cartoon (uibcdf/molsysviewer#64).
    # 32-34 since 2026-09-04: the two remote rendering placements and the
    # normalized-input adapter. They share the normal runner/browser; only the
    # managed server-render worker owns its separate hardware-render process.
    # 35-36 since 2026-09-05: `trajectory-plot`, the first browser observation of a
    # capability the audit had derived `contract-tested` for and nothing else. It
    # asserts the card, one polyline per series with a point per frame, and the
    # labels in the document (uibcdf/molsysviewer#65).
    # `movie-playback` does the same for playback. It counts
    # *distinct* camera positions, because a runtime that jumped straight to the
    # last keyframe would still end in the right place and still report done.
    # 37 since 2026-09-06: `exported-page-colour`, three assertions that moved out
    # of `test_exported_page_opens_from_disk.py`. They embed a real export in a
    # host page and pin that it copies the surface behind its frame, which needs a
    # same-origin parent and therefore a server. Command-line headless Chrome never
    # completes a navigation to http://127.0.0.1 here, so they had been skipping
    # permanently; Playwright loads the same URL in 0.2 s
    # (uibcdf/molsysviewer#81, #77).
    # 38 since 2026-09-30: native Interactions panel and real provider bridge.
    # 39-40 since 2026-10-03: coordinate/cell edits and composite loading with
    # source-preserving session/extraction; both exercise the real provider.
    # 41-42: scientific geometry and all calculation forms keep separate bounded
    # deadlines; all three Interactions scenarios remain mandatory in core.
    # 43: the shared context-menu shell and its molecular/Studio workflows.
    # 44: controls reveal policy and Cinema lifetime in a real export/popup.
    # 45: native Studio usability and real browser PNG/HTML downloads.
    # 46: saved-list filtering, atomic marked batches and secondary drafts.
    # 47: initial molecular Welcome suppression through the real ready handshake.
    # 48-51: native box geometry, moving capture, capture lifetime and popup
    # scene bootstrap; each retains its own mandatory scientific entry.
    # 52: native font-atlas uploads, glyph pixels and GPU resource lifetime.
    # 53: DataCard native window policies, bounds and owned gesture lifetime.
    # 54-62: Movie playback, seek, legacy input, media export, appearance,
    # Studio authoring, offline web, overlay composition and the molecular story.
    # 63: persistent Studio capture remains mandatory in its bounded entry.
    # 64: detached Studio PNG retains its originating molecular canvas.
    # 65: the existing independent scientific popup mirror has its own budget.
    # 66: native synchronous picking stays valid during asynchronous GPU reads.
    # 67: two native trajectory panes, atom picks, camera sync and MSV recovery.
    # 68: independent profile rings, station radii and native mouth face picks.
    # 69: progressive Studio PNG, correlated progress and ordinary recovery.
    assert len(expected) == 69
    assert declared == expected
    build_command = package["scripts"]["build:e2e:all"]
    compiled = set(re.findall(r"tests/e2e/([^ ]+)\.e2e\.ts", build_command))
    assert compiled == expected


def test_controls_and_scientific_mirror_keep_separate_mandatory_owners():
    controls = (E2E_ROOT / "controls-visibility.e2e.ts").read_text(encoding="utf-8")
    mirror = (E2E_ROOT / "canvas-popup-mirror.e2e.ts").read_text(encoding="utf-8")
    runner = (E2E_ROOT / "e2e-runner.ts").read_text(encoding="utf-8")
    assert "await checkNotebookCanvasPopup(page, dir);" in controls
    assert "checkCanvasPopupMirror" not in controls
    assert mirror.count("await checkCanvasPopupMirror(page, dir);") == 1
    assert 'withFixtureWorkspace("canvas-popup-mirror", run).catch(' in mirror
    assert "finally { await browser.close(); }" in mirror
    assert '"controls-visibility": 300_000' in runner
    assert '"canvas-popup-mirror": 480_000' in runner


def test_all_interactions_scenarios_keep_default_deadlines_and_fresh_worker():
    """Keep the worker and operation paths as the integrated suite budget evolves."""
    scenarios = (E2E_ROOT / "interactions-subpanel-scenarios.ts").read_text(encoding="utf-8")
    for suite, mode in (
        ("interactions-subpanel", "lifecycle"),
        ("interactions-geometry", "geometry"),
        ("interactions-calculation", "calculation"),
    ):
        source = (E2E_ROOT / f"{suite}.e2e.ts").read_text(encoding="utf-8")
        assert f'runInteractionsSuite(chromium, "{mode}")' in source
    assert "new PythonFixtureBridge" in scenarios
    assert "fixtureWorker.request(events, family)" in scenarios
    assert "await fixtureWorker.close()" in scenarios
    assert "__controller?.dispose()" in scenarios
    assert 'page.goto("about:blank")' not in scenarios
    runner = (E2E_ROOT / "e2e-runner.ts").read_text(encoding="utf-8")
    assert "process.env.E2E_SUITE_TIMEOUT_MS ?? 180_000" in runner
    assert '"interactions-geometry": 360_000' in runner
    assert '"interactions-calculation": 240_000' in runner
    assert '"interactions-subpanel":' not in runner


def test_studio_core_scopes_preserve_the_complete_direct_guard():
    """Partition core timing without narrowing the historical standalone guard."""
    original = (E2E_ROOT / "studio-usability.e2e.ts").read_text(encoding="utf-8")
    live = (E2E_ROOT / "studio-live-capture.e2e.ts").read_text(encoding="utf-8")
    runner = (E2E_ROOT / "e2e-runner.ts").read_text(encoding="utf-8")
    assert 'if (!process.argv.includes("--layout-only"))' in original
    assert "await checkStudioLiveCapture(livePage, dir, downloadDir)" in original
    assert "await checkTrajectoryShapeRefresh(page, dir)" in original
    assert 'name === "studio-usability" ? ["--layout-only"] : []' in runner
    assert '"studio-live-capture": 600_000' in runner
    assert '"studio-image-export": 240_000' in runner
    assert '"studio-list-workflows": 360_000' in runner
    assert 'from "./studio-live-capture-scenarios"' in live
    assert "await checkStudioLiveCapture(page, dir, workspace)" in live
    assert "await browser.close()" in live


def test_e2e_suites_use_the_shared_browser_without_silent_success_paths():
    forbidden = (
        "process.exit(0)",
        "data-model scenarios passed",
        "skipping test",
        "skipping Selection subpanel assertions",
    )

    for path in E2E_ROOT.glob("*.e2e.ts"):
        source = path.read_text(encoding="utf-8")
        assert 'from "./e2e-browser"' in source, path.name
        for marker in forbidden:
            assert marker not in source, f"{path.name} contains {marker!r}"


def test_e2e_failures_cannot_leave_chromium_alive_until_timeout():
    """A failed assertion must terminate, not merely set a future exit code.

    ``process.exitCode = 1`` waits for the event loop to empty. A browser that
    was not closed because execution jumped into ``catch`` keeps that loop
    alive, turning a useful assertion failure into a CI timeout.
    """
    offenders = [
        path.name
        for path in E2E_ROOT.glob("*.e2e.ts")
        if re.search(r"process\.exitCode\s*=\s*1", path.read_text(encoding="utf-8"))
    ]
    assert offenders == [], (
        f"E2E catch paths must close Chromium in finally and terminate with process.exit(1); unsafe suites: {offenders}"
    )


def test_e2e_skip_is_centralized_and_requires_explicit_opt_in():
    source = (E2E_ROOT / "e2e-browser.ts").read_text(encoding="utf-8")

    assert 'process.env.E2E_ALLOW_SKIP === "1"' in source
    assert source.count("process.exit(0)") == 1
    assert "WebGL2 is unavailable" in source
    assert "Chromium launch failed" in source


def test_cell_assertions_use_the_native_symmetry_provider():
    """A provider may store/lazily compute symmetry outside its old static bag."""
    harness = (E2E_ROOT / "harness.ts").read_text(encoding="utf-8")
    assert "ModelSymmetry.Provider.get(model)" in harness
    for name in ("coordinate-edits.e2e.ts", "managed-system-edits-scenarios.ts"):
        source = (E2E_ROOT / name).read_text(encoding="utf-8")
        assert "Harness.inspectNativeModelCell(" in source
        assert "_staticPropertyData" not in source
