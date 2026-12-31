"""The two work queues are coordinated with the issue board, and stay that way.

`devguide/reporting_protocol.md` is the rule; this is the part of it that can be checked
without the network. It is deliberately small: the protocol was adopted by writing the
front matter and opening the issues first, and a validator written before the data exists
is written against a guess.

What it does **not** check: that each issue exists and that its state agrees with the
document. That needs a token, so it stays out of the suite.
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path, PurePosixPath

import pytest

ROOT = Path(__file__).resolve().parents[1]
DEVGUIDE = ROOT / "devguide"

QUEUES = (
    "pending_bugs",
    "pending_bugs/post_1.0",
    "pending_proposals",
    "pending_proposals/post_1.0",
)

#: The open set, then the closed set. A document in the closed set belongs under archive/.
OPEN_STATUSES = frozenset({"open", "active", "blocked", "partial"})
CLOSED_STATUSES = frozenset({"resolved", "withdrawn", "superseded"})
VERIFICATIONS = frozenset({"reproduced", "measured", "inspected", "upstream", "asserted"})
SEVERITIES = frozenset({"critical", "high", "medium", "low"})

ISSUE = re.compile(r"^(?:MolI|uibcdf)/[\w.-]+#\d+$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PYTHON_IDENTIFIER = re.compile(r"^[A-Za-z_]\w*$")
GUARD_POLICY_EFFECTIVE_DATE = "2026-09-20"
PYTEST_ROOTS = (PurePosixPath("tests"), PurePosixPath("devtools/tests"))
INTERACTIONS_BROWSER_GUARD = "molsysviewer/js/tests/e2e/interactions-calculation.e2e.ts"
COMPOSITE_LOAD_BROWSER_GUARD = "molsysviewer/js/tests/e2e/composite-load.e2e.ts"
INITIAL_WELCOME_BROWSER_GUARD = "molsysviewer/js/tests/e2e/initial-welcome.e2e.ts"
MOVIE_BROWSER_GUARD = "molsysviewer/js/tests/e2e/movie-playback.e2e.ts"
MOVIE_STUDIO_BROWSER_GUARD = "molsysviewer/js/tests/e2e/movie-studio.e2e.ts"
TRAJECTORY_PLOT_BROWSER_GUARD = "molsysviewer/js/tests/e2e/trajectory-plot.e2e.ts"
CONTEXT_MENU_BROWSER_GUARD = "molsysviewer/js/tests/e2e/context-menu.e2e.ts"
CONTROLS_BROWSER_GUARD = "molsysviewer/js/tests/e2e/controls-visibility.e2e.ts"
DRAWERS_BROWSER_GUARD = "molsysviewer/js/tests/e2e/group-panel-interaction.e2e.ts"
SCIENTIFIC_MIRROR_BROWSER_GUARD = "molsysviewer/js/tests/e2e/canvas-popup-mirror.e2e.ts"
MANAGED_EDITS_BROWSER_GUARD = "molsysviewer/js/tests/e2e/coordinate-edits.e2e.ts"
WORKSPACE_BROWSER_GUARD = "molsysviewer/js/tests/e2e/panel-popup-welcome.e2e.ts"
STUDIO_LIST_BROWSER_GUARD = "molsysviewer/js/tests/e2e/studio-list-workflows.e2e.ts"
STUDIO_BROWSER_GUARD = "molsysviewer/js/tests/e2e/studio-usability.e2e.ts"
STUDIO_IMAGE_BROWSER_GUARD = "molsysviewer/js/tests/e2e/studio-image-export.e2e.ts"
MOVING_CAPTURE_BROWSER_GUARD = "molsysviewer/js/tests/e2e/moving-state-capture.e2e.ts"
CAPTURE_LIFECYCLE_BROWSER_GUARD = "molsysviewer/js/tests/e2e/moving-capture-lifecycle.e2e.ts"
BOX_TRAJECTORY_BROWSER_GUARD = "molsysviewer/js/tests/e2e/box-trajectory.e2e.ts"
ANNOTATIONS_BROWSER_GUARD = "molsysviewer/js/tests/e2e/annotations-interaction.e2e.ts"
FONT_ATLAS_BROWSER_GUARD = "molsysviewer/js/tests/e2e/font-atlas-uploads.e2e.ts"
NATIVE_PICKING_BROWSER_GUARD = "molsysviewer/js/tests/e2e/native-picking-readiness.e2e.ts"
DATACARD_BROWSER_GUARD = "molsysviewer/js/tests/e2e/datacard-lifecycle.e2e.ts"
REGIONS_BROWSER_GUARD = "molsysviewer/js/tests/e2e/region-hide.e2e.ts"
POPUP_BOOTSTRAP_BROWSER_GUARD = "molsysviewer/js/tests/e2e/popup-scene-bootstrap.e2e.ts"
EXPORTED_PAGE_FRAMING_BROWSER_GUARD = "molsysviewer/js/tests/e2e/exported-page-framing.e2e.ts"
GROUP_PANEL_UNIT_GUARD = "molsysviewer/js/tests/unit/group-panel.test.ts"
ADDON_PANEL_UNIT_GUARD = "molsysviewer/js/tests/unit/addon-panel-lifecycle.test.ts"
STATE_HANDLER_UNIT_GUARD = "molsysviewer/js/tests/unit/state-handler.test.ts"
FRAME_READINESS_UNIT_GUARD = "molsysviewer/js/tests/unit/viewer-controller-message-refresh.test.ts"
STREAM_UNIT_GUARD = "molsysviewer/js/tests/unit/array-native-stream.test.ts"
MESSAGE_TOLL_GUARD = "molsysviewer/js/tests/perf/message-toll.perf.ts"


def validate_guard(root: Path, selector: str) -> list[str]:
    """Resolve the default Python and explicitly adopted frontend profiles."""
    if selector == MESSAGE_TOLL_GUARD:
        js_root = root / "molsysviewer/js"
        try:
            scripts = json.loads((js_root / "package.json").read_text(encoding="utf-8"))["scripts"]
            steps = [step.strip().split() for step in scripts["test:perf"].split("&&")]
        except (OSError, ValueError, KeyError) as error:
            return [f"guard {selector!r} cannot be indexed: {error}"]
        source = (root / selector).relative_to(js_root)
        if (
            (js_root / source).is_file()
            and len(steps) >= 3
            and steps[0] == ["npm", "run", "build:harness"]
            and "build:harness" in scripts
            and steps[1][:2] == ["npx", "esbuild"]
            and source.as_posix() in steps[1]
            and "--outdir=tests/perf" in steps[1]
            and steps[2] == ["node", source.with_suffix(".js").as_posix()]
        ):
            return []
        return [f"guard {selector!r} does not resolve to test:perf"]
    if selector in {
        GROUP_PANEL_UNIT_GUARD,
        ADDON_PANEL_UNIT_GUARD,
        STATE_HANDLER_UNIT_GUARD,
        FRAME_READINESS_UNIT_GUARD,
        STREAM_UNIT_GUARD,
    }:
        js_root = root / "molsysviewer/js"
        try:
            entry = (root / selector).read_text(encoding="utf-8")
            index = (js_root / "tests/unit/index.test.ts").read_text(encoding="utf-8")
            builder = (js_root / "scripts/build-test-bundles.mjs").read_text(encoding="utf-8")
            scripts = json.loads((js_root / "package.json").read_text(encoding="utf-8"))["scripts"]
        except (OSError, ValueError, KeyError) as error:
            return [f"guard {selector!r} cannot be indexed: {error}"]
        owner_requirements = {
            STREAM_UNIT_GUARD: (
                'from "../../src/messages/array-native-stream";' in entry,
                "new ArrayNativeStreamReceiver(" in entry,
                "cannot drop a partial popup transfer" in entry,
                "retires outstanding completion even on generation reuse" in entry,
                'import "./array-native-stream.test";' in index,
            ),
            GROUP_PANEL_UNIT_GUARD: (
                'import { GroupPanel } from "../../src/ui/group-panel";' in entry,
                'test("GroupPanel test DOM resolves scoped options and preserves prepend order"' in entry,
                'import "./group-panel.test";' in index,
            ),
            ADDON_PANEL_UNIT_GUARD: (
                'import { MolSysViewerController } from "../../src/managers/viewer-controller";' in entry,
                'test("addon CSS survives render content replacement"' in entry,
                'import "./addon-panel-lifecycle.test";' in index,
            ),
            FRAME_READINESS_UNIT_GUARD: (
                'import { MolSysViewerController } from "../../src/managers/viewer-controller";' in entry,
                'test("a frozen region still needs its outstanding frame reply before capture"' in entry,
                "assert.equal(controller.areFrameProjectionsCurrent(2), false);" in entry,
                "assert.equal(controller.areFrameProjectionsCurrent(2), true);" in entry,
                'import "./viewer-controller-message-refresh.test";' in index,
            ),
            STATE_HANDLER_UNIT_GUARD: (
                'import { StateHandlers } from "../../src/managers/handlers/state-handlers";' in entry,
                'test("state handler styles a newly-created bare region without rebuilding its component"' in entry,
                'test("state handler reset_representation removes the visual instead of adding cartoon"' in entry,
                'import "./state-handler.test";' in index,
            ),
        }[selector]
        requirements = (
            'import test from "node:test";' in entry,
            *owner_requirements,
            scripts.get("build:test:js") == "node scripts/build-test-bundles.mjs unit",
            'entryPoints: [path.join(root, "tests/unit/index.test.ts")]' in builder,
            'outfile: path.join(root, "tests/unit/dist-index.js")' in builder,
            'platform: "node"' in builder,
            'format: "esm"' in builder,
            "const target = targets[process.argv[2]];" in builder,
            "await build({ ...target, bundle: true, plugins: [molstarCompatibilityPlugin()] });" in builder,
            "npm run build:test:js" in scripts.get("test:js", ""),
            "node --test tests/unit/dist-index.js" in scripts.get("test:js", ""),
        )
        return [] if all(requirements) else [f"guard {selector!r} does not resolve to its documented unit lane"]
    if selector not in (
        INTERACTIONS_BROWSER_GUARD,
        COMPOSITE_LOAD_BROWSER_GUARD,
        INITIAL_WELCOME_BROWSER_GUARD,
        MOVIE_BROWSER_GUARD,
        MOVIE_STUDIO_BROWSER_GUARD,
        TRAJECTORY_PLOT_BROWSER_GUARD,
        CONTEXT_MENU_BROWSER_GUARD,
        CONTROLS_BROWSER_GUARD,
        DRAWERS_BROWSER_GUARD,
        SCIENTIFIC_MIRROR_BROWSER_GUARD,
        MANAGED_EDITS_BROWSER_GUARD,
        WORKSPACE_BROWSER_GUARD,
        STUDIO_BROWSER_GUARD,
        STUDIO_IMAGE_BROWSER_GUARD,
        STUDIO_LIST_BROWSER_GUARD,
        MOVING_CAPTURE_BROWSER_GUARD,
        CAPTURE_LIFECYCLE_BROWSER_GUARD,
        BOX_TRAJECTORY_BROWSER_GUARD,
        ANNOTATIONS_BROWSER_GUARD,
        FONT_ATLAS_BROWSER_GUARD,
        NATIVE_PICKING_BROWSER_GUARD,
        DATACARD_BROWSER_GUARD,
        REGIONS_BROWSER_GUARD,
        POPUP_BOOTSTRAP_BROWSER_GUARD,
        EXPORTED_PAGE_FRAMING_BROWSER_GUARD,
    ):
        return validate_pytest_guard(root, selector)
    js_root = root / "molsysviewer/js"
    try:
        entry = (root / selector).read_text(encoding="utf-8")
        owner = (js_root / "tests/e2e/interactions-subpanel-scenarios.ts").read_text(encoding="utf-8")
        runner = (js_root / "tests/e2e/e2e-runner.ts").read_text(encoding="utf-8")
        scripts = json.loads((js_root / "package.json").read_text(encoding="utf-8"))["scripts"]
    except (OSError, ValueError, KeyError) as error:
        return [f"guard {selector!r} cannot be indexed: {error}"]
    name = Path(selector).name.removesuffix(".e2e.ts")
    requirements = (
        'import { chromium } from "./e2e-browser";' in entry,
        "process.exit(1)" in entry,
        f'"{name}"' in runner,
        f"tests/e2e/{name}.e2e.ts" in scripts.get("build:e2e:all", ""),
        "build:harness" in scripts.get("test:e2e:core", ""),
        "build:e2e:all" in scripts.get("test:e2e:core", ""),
        "e2e-runner.js --lane=core" in scripts.get("test:e2e:core", ""),
    )
    if selector == INTERACTIONS_BROWSER_GUARD:
        requirements += (
            'import { runInteractionsSuite } from "./interactions-subpanel-scenarios";' in entry,
            'runInteractionsSuite(chromium, "calculation").catch' in entry,
            "export async function runInteractionsSuite(" in owner,
        )
    elif selector == MOVING_CAPTURE_BROWSER_GUARD:
        requirements += (
            'import { checkMovingCapture } from "./moving-capture-scenarios";' in entry,
            "await checkMovingCapture(page," in entry,
            "run().catch(" in entry,
            (js_root / "tests/e2e/moving-capture-scenarios.ts").is_file(),
            (js_root / "tests/e2e/moving-capture-bridge.py").is_file(),
            (js_root / "tests/e2e/annotation-presentation-scenarios.ts").is_file(),
            (js_root / "tests/e2e/moving-canvas-observer.ts").is_file(),
            (js_root / "tests/e2e/moving-work-file-ui.ts").is_file(),
        )
    elif selector == CAPTURE_LIFECYCLE_BROWSER_GUARD:
        requirements += (
            'import { checkMovingCapture } from "./moving-capture-scenarios";' in entry,
            '"lifetimes");' in entry,
            '"freeze");' in entry,
            "run().catch(" in entry,
            (js_root / "tests/e2e/moving-capture-lifecycle-scenarios.ts").is_file(),
            (js_root / "tests/e2e/moving-capture-bridge.py").is_file(),
            (js_root / "tests/e2e/canvas-popup-bridge.py").is_file(),
            "moving-capture-lifecycle.e2e.js" in scripts.get("test:e2e:capture-lifecycle", ""),
        )
    elif selector == COMPOSITE_LOAD_BROWSER_GUARD:
        requirements += (
            "async function checkProgressiveWelcome(" in entry,
            "await checkProgressiveWelcome(page, fixture);" in entry,
            "run().catch(" in entry,
            (js_root / "tests/e2e/composite-load-bridge.py").is_file(),
        )
    elif selector == INITIAL_WELCOME_BROWSER_GUARD:
        requirements += (
            'import { PythonFixtureBridge } from "./python-fixture-bridge";' in entry,
            "beforeRender: observeInitialRender" in entry,
            "new MutationObserver(count)" in entry,
            "canvas3d.didDraw.subscribe" in entry,
            '"--invalid"' in entry,
            '"--empty"' in entry,
            'withFixtureWorkspace("initial-welcome", run).catch(' in entry,
            (js_root / "tests/e2e/initial_welcome_fixture.py").is_file(),
            (js_root / "tests/e2e/canvas-popup-fixture.ts").is_file(),
        )
    elif selector == CONTEXT_MENU_BROWSER_GUARD:
        requirements += (
            "function objectBridge(" in entry,
            "select_picked_interaction" in entry,
            "Inspect This Interaction…" in entry,
            "run().catch(" in entry,
        )
    elif selector == STUDIO_LIST_BROWSER_GUARD:
        requirements += (
            'import { PythonFixtureBridge } from "./python-fixture-bridge";' in entry,
            '"batch_scene_objects"' in entry,
            '"unfinished selection"' in entry,
            '"studio_action_result"' in entry,
            "run().catch(" in entry,
            (js_root / "tests/e2e/studio-usability-bridge.py").is_file(),
        )
    elif selector == STUDIO_BROWSER_GUARD:
        requirements += (
            'import { checkStudioLiveCapture } from "./studio-live-capture-scenarios";' in entry,
            "await checkStudioLiveCapture(livePage, dir, downloadDir);" in entry,
            'import { checkTrajectoryShapeRefresh } from "./trajectory-shape-refresh-scenarios";' in entry,
            "await checkTrajectoryShapeRefresh(page, dir);" in entry,
            'import { PythonFixtureBridge } from "./python-fixture-bridge";' in entry,
            "await page.waitForEvent" in entry or 'page.waitForEvent("download")' in entry,
            "bytes.readUInt32BE(16)" in entry,
            "assert.equal(downloads, 1)" in entry,
            "run().catch(" in entry,
            (js_root / "tests/e2e/studio-usability-bridge.py").is_file(),
            (js_root / "tests/e2e/studio-live-capture-scenarios.ts").is_file(),
            (js_root / "tests/e2e/studio-live-capture-bridge.py").is_file(),
            (js_root / "tests/e2e/canvas-popup-bridge.py").is_file(),
            (js_root / "tests/e2e/trajectory-shape-refresh-scenarios.ts").is_file(),
        )
    elif selector == STUDIO_IMAGE_BROWSER_GUARD:
        requirements += (
            'from "./canvas-popup-fixture"' in entry,
            "studio-live-capture-bridge.py" in entry,
            "await captureCanvasPopupControllers" in entry,
            "async function holdNativeReply" in entry,
            "assert.deepEqual(actual, referencePixels)" in entry,
            "the first real PNG pass must wait for both native SMAA uploads" in entry,
            "[[160, 560], [66, 33]]" in entry,
            "assert.equal(local.animating, false" in entry,
            "assert.equal(unrelated.length, 0" in entry,
            'name: "Cancel PNG"' in entry,
            "await popup.close()" in entry,
            "run().catch(" in entry,
            (js_root / "tests/e2e/studio-live-capture-bridge.py").is_file(),
        )
    elif selector == POPUP_BOOTSTRAP_BROWSER_GUARD:
        requirements += (
            'import { checkMovingCapture } from "./moving-capture-scenarios";' in entry,
            'await checkMovingCapture(page, dirname(fileURLToPath(import.meta.url)), "bootstrap");' in entry,
            "run().catch(" in entry,
            (js_root / "tests/e2e/moving-capture-scenarios.ts").is_file(),
            (js_root / "tests/e2e/moving-capture-bridge.py").is_file(),
            (js_root / "tests/e2e/moving-canvas-observer.ts").is_file(),
        )
    elif selector == EXPORTED_PAGE_FRAMING_BROWSER_GUARD:
        requirements += (
            "await checkDirectSidecarReplay(page, origin, fixture);" in entry,
            "await MolSysViewerController.create(" in entry,
            "canvas.didDraw.subscribe(" in entry,
            "direct sidecar replay must recognize the host camera revision" in entry,
            (js_root / "tests/e2e/exported-page-artifact-bridge.py").is_file(),
        )
    elif selector == BOX_TRAJECTORY_BROWSER_GUARD:
        requirements += (
            'import { checkBoxTrajectory } from "./box-trajectory-scenarios";' in entry,
            "await checkBoxTrajectory(page, dirname(fileURLToPath(import.meta.url)));" in entry,
            "run().catch(" in entry,
            (js_root / "tests/e2e/box-trajectory-scenarios.ts").is_file(),
            (js_root / "tests/e2e/box-trajectory-bridge.py").is_file(),
            (js_root / "tests/e2e/canvas-popup-fixture.ts").is_file(),
        )
    elif selector == DATACARD_BROWSER_GUARD:
        requirements += (
            "checkCards(context, fixture)" in entry,
            "checkWindowPolicies(context, fixture)" in entry,
            "datacard-title-fixture.py" in entry,
            "require-trusted-types-for" in entry,
            "allow-scripts allow-same-origin" in entry,
            "requestFullscreen()" in entry,
            "__cardResources.listeners" in entry,
            (js_root / "tests/e2e/datacard-title-fixture.py").is_file(),
        )
    elif selector == NATIVE_PICKING_BROWSER_GUARD:
        try:
            native = (js_root / "tests/e2e/native-picking-readiness-scenarios.ts").read_text(encoding="utf-8")
        except OSError as error:
            return [f"guard {selector!r} cannot be indexed: {error}"]
        requirements += (
            "Harness.probeNativePickingReadiness()" in entry,
            "assert.deepEqual(observed.during, observed.before)" in entry,
            "assert.equal(result.witnessCameraUnchanged, true)" in entry,
            "withFixtureWorkspace('native-picking-readiness', run).catch" in entry,
            "const pending = c.asyncIdentify(point);" in native,
            "const during = c.identify(point);" in native,
            "await checkPickResize(second);" in native,
            "const prior = await resolvedId(pending, 5000);" in native,
            "second.dispose(); second = undefined;" in native,
            "from 'molstar/lib/mol-plugin/context'" in native,
        )
    elif selector == FONT_ATLAS_BROWSER_GUARD:
        try:
            browser = (js_root / "tests/e2e/font-atlas-browser.ts").read_text(encoding="utf-8")
        except OSError as error:
            return [f"guard {selector!r} cannot be indexed: {error}"]
        requirements += (
            "Harness.checkFontAtlasResourceLifecycle()" in entry,
            "font-atlas-bridge.py" in entry,
            "observed.uploads, 0" in entry,
            "readAlphaTexture(context, texture)" in browser,
            "WEBGL_lose_context" in browser,
            "context.handleContextRestored()" in browser,
            (js_root / "tests/e2e/font-atlas-bridge.py").is_file(),
        )
    elif selector == ANNOTATIONS_BROWSER_GUARD:
        requirements += (
            'resolve(__dirname, "annotation-callout-bridge.py")' in entry,
            "structuredClone(cell.obj.data.sourceData)" in entry,
            "coordinate-only callout movement must not reupload the unchanged font texture" in entry,
            "text.textCenters.slice(offset, offset + 3)" in entry,
            "close(text.textSphereCenter, position)" in entry,
            "a background change must add or remove the native background quad" in entry,
            "run().catch(" in entry,
            (js_root / "tests/e2e/annotation-callout-bridge.py").is_file(),
            "annotations-interaction.e2e.js" in scripts.get("test:e2e:annotations", ""),
        )
    elif selector == REGIONS_BROWSER_GUARD:
        requirements += (
            'resolve(__dirname, "annotation-callout-bridge.py")' in entry,
            "an initially empty region must retain its definition" in entry,
            "style changes while empty must survive materialization" in entry,
            "a late dynamic reply must not recreate a deleted region" in entry,
            "assert.equal(emptyCycle.refilled.atoms, 2)" in entry,
            "assert.equal(emptyCycle.filled.visible, false)" in entry,
            "run().catch(" in entry,
            (js_root / "tests/e2e/annotation-callout-bridge.py").is_file(),
        )
    elif selector == WORKSPACE_BROWSER_GUARD:
        requirements += (
            'import { checkShapeOnlyWorkspace } from "./shape-only-workspace-scenarios";' in entry,
            "await checkShapeOnlyWorkspace(page, __dirname);" in entry,
            "run().catch(" in entry,
            (js_root / "tests/e2e/shape-only-workspace-scenarios.ts").is_file(),
            (js_root / "tests/e2e/shape_only_workspace_fixture.py").is_file(),
            (js_root / "tests/e2e/canvas-popup-fixture.ts").is_file(),
        )
    elif selector == MANAGED_EDITS_BROWSER_GUARD:
        try:
            receiving = (js_root / "tests/e2e/managed-system-edits-scenarios.ts").read_text(encoding="utf-8")
            fixture = (js_root / "tests/e2e/managed-system-edits-bridge.py").read_text(encoding="utf-8")
        except OSError as error:
            return [f"guard {selector!r} has no managed-edit receiving owner: {error}"]
        requirements += (
            'import { checkManagedSystemEdits } from "./managed-system-edits-scenarios";' in entry,
            "await checkManagedSystemEdits(page.context());" in entry,
            'import { checkCentroidMeasurements } from "./centroid-measurements-scenarios";' in entry,
            "await checkCentroidMeasurements(page.context(), dir);" in entry,
            (js_root / "tests/e2e/centroid-measurements-scenarios.ts").is_file(),
            (js_root / "tests/e2e/centroid-measurements-bridge.py").is_file(),
            "PythonFixtureBridge" in receiving,
            'read_only_actions = ("inspect",)' in fixture,
            'msv.demo["pentalanine"]' in fixture,
            'first.keyboard.type("retained native reader")' in receiving,
            'report.unit, "nm"' in receiving,
        )
    elif selector == SCIENTIFIC_MIRROR_BROWSER_GUARD:
        try:
            receiving = (js_root / "tests/e2e/canvas-popup-mirror-scenarios.ts").read_text(encoding="utf-8")
        except OSError as error:
            return [f"guard {selector!r} has no scientific mirror receiving owner: {error}"]
        requirements += (
            "await checkCanvasPopupMirror(page, dir);" in entry,
            'withFixtureWorkspace("canvas-popup-mirror", run).catch(' in entry,
            "PythonFixtureBridge" in receiving,
            'await fixture("update-label")' in receiving,
            'await nativePick(peer, "annotation", "mirror-label"' in receiving,
            "gpu.asyncIdentify(local)" in receiving,
            "value & 2" in receiving,
            (js_root / "tests/e2e/canvas-popup-bridge.py").is_file(),
        )
    elif selector == DRAWERS_BROWSER_GUARD:
        requirements += (
            "controller.getActivePanel()" in entry,
            'm.event === "panel_mode_state"' in entry,
            "assert.deepEqual(changes.map(change => change.events)" in entry,
            "run().catch(" in entry,
        )
    elif selector == CONTROLS_BROWSER_GUARD:
        try:
            mirror = (js_root / "tests/e2e/canvas-popup-mirror.e2e.ts").read_text(encoding="utf-8")
        except OSError as error:
            return [f"guard {selector!r} has no scientific mirror entry: {error}"]
        requirements += (
            "spawnSync(" in entry,
            "view.export.html(" in entry,
            'await selectMode("Cinema")' in entry,
            'page.waitForEvent("popup")' in entry,
            'getByLabel("Controls reveal area")' in entry,
            'withFixtureWorkspace("controls-visibility", run).catch(' in entry,
            'from "./fixture-workspace";' in entry,
            (js_root / "tests/e2e/fixture-workspace.ts").is_file(),
            "await checkCanvasPopupMirror(page, dir);" in mirror,
            'withFixtureWorkspace("canvas-popup-mirror", run).catch(' in mirror,
            "canvas-popup-mirror.e2e.ts" in scripts.get("build:e2e:all", ""),
            '"canvas-popup-mirror"' in runner,
            (js_root / "tests/e2e/canvas-popup-mirror-scenarios.ts").is_file(),
            (js_root / "tests/e2e/canvas-popup-fixture.ts").is_file(),
            (js_root / "tests/e2e/canvas-popup-bridge.py").is_file(),
        )
    elif selector == MOVIE_STUDIO_BROWSER_GUARD:
        requirements += (
            'import { PythonFixtureBridge } from "./python-fixture-bridge";' in entry,
            'withFixtureWorkspace("movie-studio", async workspace =>' in entry,
            "async function checkMovieKeyboard(page: Page)" in entry,
            "await checkMovieKeyboard(page);" in entry,
            "await checkMovieKeyboard(popup);" in entry,
            "await checkMovieKeyboard(panel);" in entry,
            "afterNavigation.recipe, beforeNavigation.recipe" in entry,
            "Keyboard submission must preserve the exact requested key time and structure" in entry,
            "assert.equal(decoded.width, 1280);" in entry,
            (js_root / "tests/e2e/movie-studio-bridge.py").is_file(),
            "run().catch(" in entry,
        )
    elif selector == TRAJECTORY_PLOT_BROWSER_GUARD:
        try:
            receiving = (js_root / "tests/e2e/trajectory-plot-authority-scenarios.ts").read_text(encoding="utf-8")
        except OSError as error:
            return [f"guard {selector!r} has no plot-authority receiving owner: {error}"]
        requirements += (
            'import { checkTrajectoryPlotAuthority, checkTrajectoryPlotPrecision } from "./trajectory-plot-authority-scenarios";'
            in entry,
            "await checkTrajectoryPlotAuthority(page.context(), __dirname);" in entry,
            "await checkTrajectoryPlotPrecision(page.context(), __dirname);" in entry,
            "export async function checkTrajectoryPlotAuthority(" in receiving,
            "export async function checkTrajectoryPlotPrecision(" in receiving,
            "PythonFixtureBridge" in receiving,
            "await svg.click({ position });" in receiving,
            "await mountCanvasPopupFixture(" in receiving,
            "await rendered(staticPage, 1, state.coordinates, navigation);" in receiving,
            'await slider.press("End");' in receiving,
            (js_root / "tests/e2e/trajectory-plot-bridge.py").is_file(),
        )
    else:
        requirements += (
            "movie_playback_done" in entry,
            "result.atCompletion" in entry,
            "Completion preceded the final camera draw" in entry,
            "run().catch(" in entry,
        )
    return [] if all(requirements) else [f"guard {selector!r} does not resolve to its documented browser lane"]


def _is_test_class(node: ast.ClassDef) -> bool:
    if node.name.startswith("Test"):
        return True
    return any(
        (isinstance(base, ast.Name) and base.id.endswith("TestCase"))
        or (isinstance(base, ast.Attribute) and base.attr.endswith("TestCase"))
        for base in node.bases
    )


def _test_functions(nodes: list[ast.stmt]) -> dict[str, ast.AST]:
    return {
        node.name: node
        for node in nodes
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")
    }


def validate_pytest_guard(root: Path, selector: str) -> list[str]:
    """Validate the safe static pytest selector subset used by MolSysSuite."""

    if any(character.isspace() for character in selector) or any(
        token in selector for token in (",", "(", ")", "*", "?")
    ):
        return [f"guard {selector!r} uses unsupported selector syntax"]
    parts = selector.split("::")
    if not 1 <= len(parts) <= 3 or any(not part for part in parts):
        return [f"guard {selector!r} uses unsupported selector syntax"]
    if any("[" in part or "]" in part for part in parts[1:]):
        return [
            (
                f"guard {selector!r}: parameterized selectors are not supported by "
                "the static Python profile; name the unparameterized test or the module"
            )
        ]

    relative = PurePosixPath(parts[0])
    if (
        relative.is_absolute()
        or ".." in relative.parts
        or relative.suffix != ".py"
        or not any(relative.is_relative_to(base) for base in PYTEST_ROOTS)
    ):
        return [f"guard {selector!r} must name a safe Python file under tests/ or devtools/tests/"]
    target = root.joinpath(*relative.parts)
    if not target.is_file():
        return [f"guard {selector!r} names a file that does not exist"]
    try:
        tree = ast.parse(target.read_text(encoding="utf-8"), filename=str(target))
    except (OSError, SyntaxError) as error:
        return [f"guard {selector!r} cannot be statically indexed: {error}"]

    functions = _test_functions(tree.body)
    classes = {node.name: node for node in tree.body if isinstance(node, ast.ClassDef) and _is_test_class(node)}
    if len(parts) == 1:
        if functions or any(_test_functions(node.body) for node in classes.values()):
            return []
        return [f"guard {selector!r} does not resolve to a collected test"]
    if not all(PYTHON_IDENTIFIER.fullmatch(part) for part in parts[1:]):
        return [f"guard {selector!r} uses unsupported selector syntax"]
    if len(parts) == 2 and parts[1] in functions:
        return []
    if len(parts) == 3:
        class_node = classes.get(parts[1])
        if class_node is not None and parts[2] in _test_functions(class_node.body):
            return []
    return [f"guard {selector!r} does not resolve to a collected test"]


def _documents() -> list[Path]:
    found = []
    for queue in QUEUES:
        directory = DEVGUIDE / queue
        if directory.is_dir():
            found += [p for p in sorted(directory.glob("*.md")) if p.name != "README.md"]
    return found


def _front_matter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), (
        f"{path.relative_to(ROOT)} has no front matter; every queue entry needs one "
        "(see devguide/reporting_protocol.md)"
    )
    block = text.split("---\n", 2)[1]
    fields: dict[str, str] = {}
    for line in block.splitlines():
        if ":" in line and not line.startswith((" ", "#")):
            key, _, value = line.partition(":")
            fields[key.strip()] = value.strip()
    return fields


DOCUMENTS = _documents()


def _prospective_resolved_archives() -> list[Path]:
    archive = DEVGUIDE / "archive"
    found: list[Path] = []
    for path in sorted(archive.glob("*.md")):
        if path.name == "README.md" or not path.read_text(encoding="utf-8").startswith("---\n"):
            continue
        fields = _front_matter(path)
        if fields.get("status") == "resolved" and fields.get("closed", "") >= GUARD_POLICY_EFFECTIVE_DATE:
            found.append(path)
    return found


def test_the_queues_are_not_empty():
    """A guard that passes because it found nothing is not a guard."""
    assert len(DOCUMENTS) >= 20


@pytest.mark.parametrize("path", DOCUMENTS, ids=lambda p: str(p.relative_to(DEVGUIDE)))
def test_every_queue_entry_carries_a_well_formed_header(path):
    fields = _front_matter(path)

    for required in ("summary", "issue", "status", "opened", "verification", "area"):
        assert fields.get(required), f"{required} is missing or empty"

    assert ISSUE.match(fields["issue"]), f"issue must use MolI or uibcdf as its owner, got {fields['issue']!r}"
    assert DATE.match(fields["opened"]), f"opened must be ISO, got {fields['opened']!r}"
    assert fields["verification"] in VERIFICATIONS, fields["verification"]
    assert fields["status"] in OPEN_STATUSES | CLOSED_STATUSES, fields["status"]


@pytest.mark.parametrize("path", DOCUMENTS, ids=lambda p: str(p.relative_to(DEVGUIDE)))
def test_a_closed_entry_does_not_sit_in_an_open_queue(path):
    """The closed set belongs under `archive/`. Leaving one here is how a finished
    entry goes on reading as work — the failure the whole devguide compaction was about."""
    fields = _front_matter(path)

    assert fields["status"] not in CLOSED_STATUSES, (
        f"status is {fields['status']!r}; move the document to devguide/archive/"
    )
    assert not fields.get("closed"), "closed is set while the entry is still in the queue"


@pytest.mark.parametrize(
    "path",
    [p for p in DOCUMENTS if "pending_bugs" in p.parts],
    ids=lambda p: str(p.relative_to(DEVGUIDE)),
)
def test_a_bug_declares_its_severity(path):
    fields = _front_matter(path)

    assert fields.get("severity") in SEVERITIES, (
        f"severity must be one of {sorted(SEVERITIES)}, got {fields.get('severity')!r}"
    )


@pytest.mark.parametrize("path", DOCUMENTS, ids=lambda p: str(p.relative_to(DEVGUIDE)))
def test_a_blocked_entry_names_what_it_waits_on(path):
    """`blocked` without `blocked_by` is a status nobody can act on."""
    fields = _front_matter(path)

    if fields["status"] == "blocked":
        assert fields.get("blocked_by", "[]") != "[]", "blocked must name what it waits on in blocked_by"


def test_no_queue_entry_is_a_plan_or_an_inventory():
    """Only single-theme reports live here; that is where we differ from MolSysMT.

    An issue for an eleven-phase plan is an issue that never closes, so the plan and the
    two audit inventories were moved out on 2026-08-14. Pinned by name because putting
    one back would be easy and would quietly break the one-theme-one-issue rule.
    """
    moved_out = {
        "pre_1_0_architecture_rework_and_hardening_master_plan.md",
        "what_needs_a_human_2026_08.md",
        "open_items_after_the_2026_08_smoke_round.md",
        "transport_popup_audit_followups_2026_08.md",
    }
    names = {path.name for path in DOCUMENTS}

    assert not (names & moved_out), f"plans and inventories are not queue entries: {names & moved_out}"


def test_the_protocol_is_written_down():
    protocol = DEVGUIDE / "reporting_protocol.md"

    assert protocol.is_file()
    text = protocol.read_text(encoding="utf-8")
    assert "it deserves an issue" in text
    assert "Archive, never delete" in text


# --- the governance that makes the protocol apply from now on -----------------------


def test_an_agent_is_routed_to_the_protocol():
    """A rule nobody is sent to is a rule nobody follows.

    The protocol was written before this test existed, and for one commit nothing pointed
    at it except the handoff. `CLAUDE.md` delegates to `AGENTS.md`, so routing from there
    and from the devguide index is enough.
    """
    for path in ("AGENTS.md", "devguide/README.md"):
        text = (ROOT / path).read_text(encoding="utf-8")
        assert "reporting_protocol.md" in text, f"{path} does not route to the protocol"


def test_the_report_template_exists_and_starts_unfilled():
    """`issue: #000` is deliberate: a copy that forgets the number fails the header check.

    A template pre-filled with a real issue number is worse than none — it would be
    copied, committed, and point a reader at somebody else's theme.
    """
    template = DEVGUIDE / "templates" / "report.md"

    assert template.is_file()
    text = template.read_text(encoding="utf-8")
    assert text.startswith("---\n")
    assert "MolI/molsysviewer#000" in text
    assert ISSUE.match("MolI/molsysviewer#000") is not None  # well formed, but a placeholder


def test_the_issue_forms_exist_and_carry_the_right_labels():
    """An incoming report should arrive labelled and marked for triage.

    `needs-triage` on both is what the protocol's "attending a report that came from
    outside" step removes; without it, an unattended report is indistinguishable from one
    we have already reproduced.
    """
    directory = ROOT / ".github" / "ISSUE_TEMPLATE"

    for name, kind in (("bug_report.md", "bug"), ("proposal.md", "proposal")):
        form = directory / name
        assert form.is_file(), f"{name} is missing"
        header = form.read_text(encoding="utf-8").split("---")[1]
        assert f"labels: {kind}, needs-triage" in header, f"{name} labels: {header!r}"


def test_the_issue_form_config_offers_the_routes_that_keep_the_board_meaningful():
    """Three things that must not become issues: usage questions, exploits, MolSysMT.

    The board is now the state record — one issue per devguide document — so a usage
    question arriving as an issue dilutes what the board means at a glance.
    """
    config = (ROOT / ".github" / "ISSUE_TEMPLATE" / "config.yml").read_text(encoding="utf-8")

    assert "discussions" in config, "usage questions have nowhere to go"
    assert "security/advisories/new" in config, "no private route for an exploitable finding"
    assert "MolSysMT/issues" in config, "selection syntax and formats belong upstream"


def test_the_protocol_states_the_corrections_and_security_rules():
    """Both were missing from the first adoption pass and are the two cheapest to lose."""
    text = (DEVGUIDE / "reporting_protocol.md").read_text(encoding="utf-8")

    assert "Do not edit the original claim" in text
    assert "not opened as a public issue" in text


def test_the_generated_indexes_are_current():
    """The indexes are rendered from front matter, so a stale one means an unrun command.

    This exists because the hand-written version failed: the proposals index went on
    describing four documents as queue entries after they had been moved out, and it was
    corrected by hand — the third or fourth hand-edit of these lists in a week. A
    hand-written index of documents that already describe themselves is two independent
    authoritative lists, and one of them will be wrong.
    """
    import subprocess
    import sys

    completed = subprocess.run(
        [sys.executable, str(ROOT / "devtools" / "devguide_index.py"), "--check"],
        capture_output=True,
        text=True,
        cwd=ROOT,
        timeout=120,
    )

    assert completed.returncode == 0, (
        completed.stderr or completed.stdout
    ).strip() or "devguide_index.py --check failed"


def test_issue_index_routes_current_and_historical_issues_to_their_hosts():
    import runpy

    render_issue_link = runpy.run_path(str(ROOT / "devtools" / "devguide_index.py"))["_issue_link"]
    assert render_issue_link("MolI/molsysviewer#374") == "[#374](https://git.uibcdf.org/MolI/molsysviewer/issues/374)"
    assert render_issue_link("uibcdf/molsysviewer#344") == "[#344](https://github.com/uibcdf/molsysviewer/issues/344)"


def test_the_board_check_exists_and_refuses_to_write_state_into_a_document():
    """`devguide_issue.py sync` may set labels and nothing else.

    The front matter is the source. A tool that read state back from the board would make
    the board authoritative for something the document owns, and the two would then agree
    for the wrong reason. Opening and closing stay by hand because the two comments the
    protocol specifies are judgement, not templating.
    """
    tool = ROOT / "devtools" / "devguide_issue.py"

    assert tool.is_file()
    source = tool.read_text(encoding="utf-8")
    assert "never reads state back into a document" in source
    assert "issue create" not in source, "opening is a human act"
    assert "issue close" not in source, "closing is a human act"


def test_state_handler_unit_guard_resolves_its_runner(tmp_path):
    assert validate_guard(ROOT, STATE_HANDLER_UNIT_GUARD) == []
    assert validate_guard(tmp_path, STATE_HANDLER_UNIT_GUARD)
    assert validate_guard(ROOT, STATE_HANDLER_UNIT_GUARD + "::run")


@pytest.mark.parametrize("broken", ["entry", "runner", "missing_builder"])
def test_unit_guard_rejects_a_shared_build_route_that_loses_its_owner(tmp_path, broken):
    """An addressable guard needs the real canonical bundle and its runner."""
    js_root = ROOT / "molsysviewer/js"
    target = tmp_path / "molsysviewer/js"
    files = [
        "tests/unit/state-handler.test.ts",
        "tests/unit/index.test.ts",
        "scripts/build-test-bundles.mjs",
        "package.json",
    ]
    for relative in files:
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text((js_root / relative).read_text(encoding="utf-8"), encoding="utf-8")
    assert validate_guard(tmp_path, STATE_HANDLER_UNIT_GUARD) == []
    if broken == "entry":
        path = target / "scripts/build-test-bundles.mjs"
        path.write_text(
            path.read_text(encoding="utf-8").replace("tests/unit/index.test.ts", "tests/unit/other.test.ts"),
            encoding="utf-8",
        )
    elif broken == "runner":
        path = target / "package.json"
        metadata = json.loads(path.read_text(encoding="utf-8"))
        metadata["scripts"]["test:js"] = "node --test tests/unit/other.js"
        path.write_text(json.dumps(metadata), encoding="utf-8")
    else:
        (target / "scripts/build-test-bundles.mjs").unlink()
    assert validate_guard(tmp_path, STATE_HANDLER_UNIT_GUARD)


def test_the_protocol_records_the_flat_archive_as_a_decision():
    """Declined on 2026-08-14. Written down so nobody re-proposes it in six months."""
    text = (DEVGUIDE / "reporting_protocol.md").read_text(encoding="utf-8")

    assert "archive stays flat" in text
    assert "moving them breaks references" in text


@pytest.mark.parametrize(
    "path",
    _prospective_resolved_archives(),
    ids=lambda path: str(path.relative_to(DEVGUIDE)),
)
def test_newly_resolved_archive_guards_are_addressable(path: Path) -> None:
    fields = _front_matter(path)
    guard = fields.get("guard", "")
    if guard:
        assert validate_guard(ROOT, guard) == []


def test_performance_guard_requires_a_fresh_build_and_execution(tmp_path):
    assert validate_guard(ROOT, MESSAGE_TOLL_GUARD) == []
    path = tmp_path / MESSAGE_TOLL_GUARD
    path.parent.mkdir(parents=True)
    path.touch()
    package = path.parents[2] / "package.json"
    scripts = json.loads((ROOT / "molsysviewer/js/package.json").read_text(encoding="utf-8"))["scripts"]
    steps = scripts["test:perf"].split("&&")
    for missing in range(3):
        script = "&&".join(steps[:missing] + steps[missing + 1 :])
        package.write_text(json.dumps({"scripts": {**scripts, "test:perf": script}}), encoding="utf-8")
        assert validate_guard(tmp_path, MESSAGE_TOLL_GUARD)


def test_browser_guard_resolves_its_build_entrypoint_and_core_lane() -> None:
    assert validate_guard(ROOT, INTERACTIONS_BROWSER_GUARD) == []
    assert validate_guard(ROOT, COMPOSITE_LOAD_BROWSER_GUARD) == []
    assert validate_guard(ROOT, INITIAL_WELCOME_BROWSER_GUARD) == []
    assert validate_guard(ROOT, MOVIE_BROWSER_GUARD) == []
    assert validate_guard(ROOT, MOVIE_STUDIO_BROWSER_GUARD) == []
    assert validate_guard(ROOT, TRAJECTORY_PLOT_BROWSER_GUARD) == []
    assert validate_guard(ROOT, CONTEXT_MENU_BROWSER_GUARD) == []
    assert validate_guard(ROOT, CONTROLS_BROWSER_GUARD) == []
    assert validate_guard(ROOT, DRAWERS_BROWSER_GUARD) == []
    assert validate_guard(ROOT, SCIENTIFIC_MIRROR_BROWSER_GUARD) == []
    assert validate_guard(ROOT, MANAGED_EDITS_BROWSER_GUARD) == []
    assert validate_guard(ROOT, WORKSPACE_BROWSER_GUARD) == []
    assert validate_guard(ROOT, STUDIO_BROWSER_GUARD) == []
    assert validate_guard(ROOT, STUDIO_IMAGE_BROWSER_GUARD) == []
    assert validate_guard(ROOT, MOVING_CAPTURE_BROWSER_GUARD) == []
    assert validate_guard(ROOT, CAPTURE_LIFECYCLE_BROWSER_GUARD) == []
    assert validate_guard(ROOT, BOX_TRAJECTORY_BROWSER_GUARD) == []
    assert validate_guard(ROOT, ANNOTATIONS_BROWSER_GUARD) == []
    assert validate_guard(ROOT, FONT_ATLAS_BROWSER_GUARD) == []
    assert validate_guard(ROOT, NATIVE_PICKING_BROWSER_GUARD) == []
    assert validate_guard(ROOT, DATACARD_BROWSER_GUARD) == []
    assert validate_guard(ROOT, REGIONS_BROWSER_GUARD) == []
    assert validate_guard(ROOT, POPUP_BOOTSTRAP_BROWSER_GUARD) == []
    assert validate_guard(ROOT, EXPORTED_PAGE_FRAMING_BROWSER_GUARD) == []


def test_group_panel_unit_guard_is_bounded_and_registered() -> None:
    assert validate_guard(ROOT, GROUP_PANEL_UNIT_GUARD) == []
    assert validate_guard(Path("/nonexistent"), GROUP_PANEL_UNIT_GUARD)
    assert validate_guard(ROOT, GROUP_PANEL_UNIT_GUARD + "::FakeElement")


def test_addon_panel_unit_guard_is_bounded_and_registered() -> None:
    assert validate_guard(ROOT, ADDON_PANEL_UNIT_GUARD) == []
    assert validate_guard(Path("/nonexistent"), ADDON_PANEL_UNIT_GUARD)
    assert validate_guard(ROOT, ADDON_PANEL_UNIT_GUARD + "::FakeElement")
    assert validate_guard(ROOT, "molsysviewer/js/tests/unit/loader-handler.test.ts")


def test_browser_guard_rejects_missing_or_unadopted_targets(tmp_path: Path) -> None:
    assert validate_guard(tmp_path, INTERACTIONS_BROWSER_GUARD)
    assert validate_guard(tmp_path, COMPOSITE_LOAD_BROWSER_GUARD)
    assert validate_guard(tmp_path, INITIAL_WELCOME_BROWSER_GUARD)
    assert validate_guard(ROOT, INITIAL_WELCOME_BROWSER_GUARD + "::checkInitialView")
    assert validate_guard(tmp_path, MOVIE_BROWSER_GUARD)
    assert validate_guard(tmp_path, MOVIE_STUDIO_BROWSER_GUARD)
    assert validate_guard(ROOT, MOVIE_STUDIO_BROWSER_GUARD + "::run")
    assert validate_guard(tmp_path, TRAJECTORY_PLOT_BROWSER_GUARD)
    assert validate_guard(ROOT, TRAJECTORY_PLOT_BROWSER_GUARD + "::run")
    assert validate_guard(tmp_path, CONTROLS_BROWSER_GUARD)
    assert validate_guard(tmp_path, DRAWERS_BROWSER_GUARD)
    assert validate_guard(ROOT, DRAWERS_BROWSER_GUARD + "::run")
    assert validate_guard(tmp_path, MANAGED_EDITS_BROWSER_GUARD)
    assert validate_guard(ROOT, MANAGED_EDITS_BROWSER_GUARD + "::run")
    assert validate_guard(tmp_path, WORKSPACE_BROWSER_GUARD)
    assert validate_guard(ROOT, WORKSPACE_BROWSER_GUARD + "::run")
    assert validate_guard(tmp_path, STUDIO_BROWSER_GUARD)
    assert validate_guard(tmp_path, STUDIO_IMAGE_BROWSER_GUARD)
    assert validate_guard(ROOT, STUDIO_IMAGE_BROWSER_GUARD + "::run")
    assert validate_guard(tmp_path, MOVING_CAPTURE_BROWSER_GUARD)
    assert validate_guard(tmp_path, CAPTURE_LIFECYCLE_BROWSER_GUARD)
    assert validate_guard(ROOT, CAPTURE_LIFECYCLE_BROWSER_GUARD + "::run")
    assert validate_guard(tmp_path, BOX_TRAJECTORY_BROWSER_GUARD)
    assert validate_guard(tmp_path, ANNOTATIONS_BROWSER_GUARD)
    assert validate_guard(tmp_path, FONT_ATLAS_BROWSER_GUARD)
    assert validate_guard(tmp_path, NATIVE_PICKING_BROWSER_GUARD)
    assert validate_guard(ROOT, NATIVE_PICKING_BROWSER_GUARD + "::run")
    assert validate_guard(tmp_path, DATACARD_BROWSER_GUARD)
    assert validate_guard(ROOT, DATACARD_BROWSER_GUARD + "::run")
    assert validate_guard(ROOT, FONT_ATLAS_BROWSER_GUARD + "::run")
    assert validate_guard(ROOT, ANNOTATIONS_BROWSER_GUARD + "::run")
    assert validate_guard(tmp_path, REGIONS_BROWSER_GUARD)
    assert validate_guard(ROOT, REGIONS_BROWSER_GUARD + "::run")
    assert validate_guard(tmp_path, POPUP_BOOTSTRAP_BROWSER_GUARD)
    assert validate_guard(ROOT, POPUP_BOOTSTRAP_BROWSER_GUARD + "::run")
    assert validate_guard(ROOT, BOX_TRAJECTORY_BROWSER_GUARD + "::run")
    assert validate_guard(ROOT, MOVING_CAPTURE_BROWSER_GUARD + "::run")
    assert validate_guard(ROOT, STUDIO_BROWSER_GUARD + "::run")
    assert validate_guard(ROOT, CONTROLS_BROWSER_GUARD + "::run")
    assert validate_guard(ROOT, MOVIE_BROWSER_GUARD + "::run")
    assert validate_guard(ROOT, COMPOSITE_LOAD_BROWSER_GUARD + "::checkProgressiveWelcome")
    assert validate_guard(ROOT, "molsysviewer/js/tests/e2e/interactions-geometry.e2e.ts")
    assert validate_guard(ROOT, INTERACTIONS_BROWSER_GUARD + "::checkCalculationAndDisplayScopes")


def test_pytest_guard_rejects_a_missing_file(tmp_path: Path) -> None:
    errors = validate_pytest_guard(tmp_path, "tests/test_missing.py")

    assert any("file that does not exist" in error for error in errors)


def test_pytest_guard_rejects_a_missing_node_and_parameter_id(tmp_path: Path) -> None:
    test_file = tmp_path / "tests/test_example.py"
    test_file.parent.mkdir()
    test_file.write_text("def test_present():\n    pass\n", encoding="utf-8")

    missing = validate_pytest_guard(tmp_path, "tests/test_example.py::test_absent")
    parameterized = validate_pytest_guard(tmp_path, "tests/test_example.py::test_present[param]")

    assert any("does not resolve" in error for error in missing)
    assert any("parameterized selectors are not supported" in error for error in parameterized)


def test_pytest_guard_accepts_a_module_function_and_class_method(tmp_path: Path) -> None:
    test_file = tmp_path / "tests/test_example.py"
    test_file.parent.mkdir()
    test_file.write_text(
        "def test_function():\n    pass\n\nclass TestGroup:\n    def test_method(self):\n        pass\n",
        encoding="utf-8",
    )

    for selector in (
        "tests/test_example.py",
        "tests/test_example.py::test_function",
        "tests/test_example.py::TestGroup::test_method",
    ):
        assert validate_pytest_guard(tmp_path, selector) == []
