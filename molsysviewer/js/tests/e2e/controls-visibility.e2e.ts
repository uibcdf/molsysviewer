import { withFixtureWorkspace, fixtureEnvironment } from "./fixture-workspace";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { chromium } from "./e2e-browser";
import { checkNotebookCanvasPopup } from "./canvas-popup-scenarios";
import { captureCanvasPopupControllers } from "./canvas-popup-fixture";
import { checkHelpLayout } from "./help-layout-scenarios";

const dir = dirname(fileURLToPath(import.meta.url));

async function run(workspace: string) {
    // The actual Python export, embedded runtime, real trajectory and popup boot.
    const fixture = spawnSync(process.env.PYTHON || process.env.PYTHON_BIN || "python", ["-c", `
import json, tempfile
from pathlib import Path
import molsysviewer as msv
view = msv.new_view(msv.demo["pentalanine"].molsys, structure_indices=[0, 8, 3])
view.set_controls_visible(True, autohide=True)
output = Path(tempfile.mkdtemp(prefix="msv-controls-review-")) / "controls.html"
view.export.html(str(output), include_popout=True)
view.close()
single = output.with_name("single-structure.html")
view = msv.new_view(msv.demo["pentalanine"].molsys, structure_indices=0)
view.set_controls_visible(True, autohide=True)
view.export.html(str(single))
view.close()
print(json.dumps({"page": str(output), "single": str(single)}))
`], { env: fixtureEnvironment(workspace), cwd: resolve(dir, "../../../.."), encoding: "utf8" });
    assert.equal(fixture.status, 0, fixture.stderr || fixture.stdout);
    const artifact = JSON.parse(fixture.stdout);
    const browser = await chromium.launch();
    try {
        const page = await browser.newPage({ viewport: { width: 1100, height: 720 } });
        await page.addInitScript(() => {
            const starts = new WeakMap<HTMLElement, number>();
            const finished = new WeakSet<HTMLElement>();
            const hiding = new WeakSet<HTMLElement>();
            (window as any).__controlsDiscoveries = [];
            (window as any).__controlsFades = [];
            new MutationObserver(() => {
                for (const element of document.querySelectorAll<HTMLElement>(
                    '.molsysviewer-controls, [data-molsysviewer-trajectory-controls="true"]',
                )) {
                    if (element.style.visibility === "visible") {
                        hiding.delete(element);
                        if (!starts.has(element)) starts.set(element, performance.now());
                    }
                    if (element.style.visibility === "hidden" && starts.has(element) && !hiding.has(element)) {
                        hiding.add(element);
                        if (!finished.has(element)) {
                        finished.add(element);
                        (window as any).__controlsDiscoveries.push({
                            kind: element.classList.contains("molsysviewer-controls") ? "buttons" : "cinema",
                            duration: performance.now() - starts.get(element)!,
                        });
                        }
                        const fade: any = {
                            kind: element.classList.contains("molsysviewer-controls") ? "buttons" : "cinema",
                            samples: [], complete: false,
                        };
                        (window as any).__controlsFades.push(fade);
                        const sample = () => {
                            if (!element.isConnected || element.style.visibility !== "hidden") return;
                            const style = getComputedStyle(element);
                            const bounds = element.getBoundingClientRect();
                            const hit = document.elementFromPoint(bounds.x + bounds.width / 2, bounds.y + bounds.height / 2);
                            fade.samples.push({
                                opacity: Number(style.opacity), visible: style.visibility === "visible",
                                inert: element.inert, intercepts: !!hit && element.contains(hit), y: bounds.y,
                                childrenVisible: [...element.querySelectorAll("button, input, span")]
                                    .every(child => getComputedStyle(child).visibility === "visible"),
                            });
                            if (style.visibility === "hidden") fade.complete = true;
                            else requestAnimationFrame(sample);
                        };
                        sample();
                    }
                }
            }).observe(document, { subtree: true, childList: true, attributes: true, attributeFilter: ["style"] });
        });
        const errors: string[] = [];
        page.on("pageerror", error => errors.push(String(error)));
        page.on("console", message => {
            if (["error", "warning"].includes(message.type())) console.error(`[host ${message.type()}] ${message.text()}`);
        });
        await page.goto(pathToFileURL(artifact.page).href);
        await page.waitForFunction(() => { const canvas = (window as any).__molsysviewerDocsController?.plugin.canvas3d; return canvas?.reprCount.value > 0 && canvas.didDraw.value > 0; });
        await page.locator("#molsysviewer-root").evaluate(el => {
            el.style.width = "850px"; el.style.height = "560px";
        });
        await page.waitForFunction(() => document.querySelector("canvas")!.clientWidth <= 850);
        const controls = page.locator(".molsysviewer-controls");
        const host = await page.locator("canvas").boundingBox();
        assert.ok(host);
        const away = async () => { await page.mouse.move(host.x + host.width * 0.8, host.y + host.height / 2); };
        const reveal = async () => {
            const area = await page.getByRole("button", { name: "Show canvas controls", exact: true }).boundingBox();
            assert.ok(area);
            await page.mouse.move(area.x + area.width / 2, area.y + area.height / 2);
            await page.waitForFunction(() => document.querySelector<HTMLElement>(".molsysviewer-controls")?.style.visibility === "visible");
        };
        const hidden = () => page.waitForFunction(() => {
            const element = document.querySelector(".molsysviewer-controls");
            return element && getComputedStyle(element).visibility === "hidden";
        });
        const revealByKey = async (key: "Enter" | "Space") => {
            await page.getByRole("button", { name: "Show canvas controls", exact: true }).focus();
            await page.keyboard.press(key);
            try {
                await page.waitForFunction(() => document.querySelector(".molsysviewer-controls")?.contains(document.activeElement));
            } catch (error) {
                const state = await page.evaluate(() => {
                    const surface = document.querySelector<HTMLElement>(".molsysviewer-controls")!;
                    const button = surface.querySelector<HTMLButtonElement>("button:not([disabled])");
                    return {
                        active: document.activeElement?.getAttribute("aria-label") || document.activeElement?.tagName,
                        visibility: surface.style.visibility,
                        computedVisibility: getComputedStyle(surface).visibility,
                        inert: surface.inert,
                        buttonVisibility: button && getComputedStyle(button).visibility,
                    };
                });
                throw new Error(`Keyboard controls reveal failed (${key}): ${JSON.stringify(state)}; ${String(error)}`);
            }
        };
        const checkFade = async (kind: string, offset = 0) => {
            await page.waitForFunction(({ kind, offset }) => (window as any).__controlsFades.slice(offset).some((fade: any) => fade.kind === kind && fade.complete), { kind, offset });
            const fade = await page.evaluate(({ kind, offset }) => (window as any).__controlsFades.slice(offset).find((fade: any) => fade.kind === kind && fade.complete), { kind, offset });
            const partial = fade.samples.filter((sample: any) => sample.opacity > 0 && sample.opacity < 1);
            assert.ok(partial.length > 0, `${kind} must paint intermediate opacity`);
            assert.ok(partial.every((sample: any) => sample.visible && sample.childrenVisible), `${kind} must fade as one visible group`);
            assert.ok(fade.samples.every((sample: any) => sample.inert && !sample.intercepts), `${kind} must not intercept input while fading`);
            assert.equal(fade.samples.at(-1).opacity, 0);
            if (kind === "cinema") assert.ok(fade.samples.at(-1).y > partial[0].y, "Cinema must slide downward while fading");
        };
        await away();
        await hidden();
        const initialDiscovery = await page.evaluate(() => (window as any).__controlsDiscoveries[0]);
        assert.equal(initialDiscovery?.kind, "buttons");
        assert.ok(initialDiscovery.duration >= 1800, `initial discovery lasted ${initialDiscovery.duration} ms`);
        // Initial discovery is timed above. Molecular startup can block painting
        // beyond a full CSS transition, so measure the fade after render readiness
        // and a committed visible frame, with the same behavioral assertions.
        await reveal();
        await page.waitForFunction(() => getComputedStyle(document.querySelector(".molsysviewer-controls")!).opacity === "1");
        await page.evaluate(() => new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
        const fadeOffset = await page.evaluate(() => (window as any).__controlsFades.length);
        await away();
        await hidden();
        await checkFade("buttons", fadeOffset);

        // Reverse a fully hidden surface with both activation keys. Focus must
        // survive the delayed CSS visibility commit and reach a real button.
        for (const key of ["Enter", "Space"] as const) {
            await revealByKey(key);
            assert.equal(await controls.evaluate(el => (el as HTMLElement).inert), false);
            await away();
            await hidden();
        }

        // A frame update must not override the visibility preference.
        await page.evaluate(async () => {
            const c = (window as any).__molsysviewerDocsController;
            await c.handleMessage({ op: "set_trajectory_frame", index: 1 });
        });
        await hidden();
        await reveal();
        await controls.locator('[title="Panel mode (N / W)"]').click();
        const lockBackground = page.getByTitle("Lock background", { exact: true });
        await lockBackground.waitFor({ state: "visible" });
        const beforeStudioDrag = await page.evaluate(() =>
            (window as any).__molsysviewerDocsController.getCameraSnapshot().position);
        // Use the live canvas and hit-test the whole path: mode/layout changes
        // and a larger Studio card invalidate the earlier cached rectangle.
        const gesture = await page.evaluate(() => {
            const canvas = document.querySelector("canvas")!, rect = canvas.getBoundingClientRect();
            for (const x of [rect.left + 8, rect.right - 8]) {
                const from = rect.top + rect.height * 0.4, to = rect.top + rect.height * 0.6;
                if (Array.from({ length: 9 }, (_, i) => from + (to - from) * i / 8)
                    .every(y => document.elementFromPoint(x, y) === canvas)) return { x, from, to };
            }
            throw new Error(`No exposed canvas rotation strip: ${JSON.stringify(rect.toJSON())}`);
        });
        await page.mouse.move(gesture.x, gesture.from);
        await page.mouse.down();
        await page.mouse.move(gesture.x, gesture.to, { steps: 8 });
        await page.mouse.up();
        await page.waitForFunction(before => {
            const after = (window as any).__molsysviewerDocsController.getCameraSnapshot().position;
            return after.some((value: number, index: number) => Math.abs(value - before[index]) > 0.001);
        }, beforeStudioDrag);
        await lockBackground.click();
        const unlockBackground = page.getByTitle("Unlock background (Ambient)", { exact: true });
        await unlockBackground.waitFor({ state: "visible" });
        await page.getByTitle("Close (Esc)", { exact: true }).click();
        await reveal();
        await controls.locator('[title="Panel mode (N / W)"]').click();
        assert.ok(await unlockBackground.isVisible(), "reopening Studio preserves an explicit lock choice");
        await unlockBackground.click();
        await page.locator('[data-molsysviewer-group-settings-btn="true"]').click();
        const autohideSwitch = page.getByRole("switch", { name: "Autohide Controls", exact: true });
        await autohideSwitch.focus();
        await page.keyboard.press("Space");
        assert.equal(await autohideSwitch.getAttribute("aria-checked"), "false");
        assert.ok(await autohideSwitch.evaluate(element => element === document.activeElement));
        await page.keyboard.press("Enter");
        assert.equal(await autohideSwitch.getAttribute("aria-checked"), "true");
        await page.getByLabel("Controls reveal area").selectOption("canvas");
        await page.getByTitle("Close (Esc)", { exact: true }).click();
        await away();
        await page.waitForFunction(() => document.querySelector<HTMLElement>(".molsysviewer-controls")?.style.visibility === "visible");
        await page.mouse.move(1098, 718);
        await hidden();

        // Explicit visibility overrides hover; disabling autohide is persistent.
        await page.evaluate(() => {
            const model = (window as any).__molsysviewerDocsController.model;
            model.set("show_controls", false);
        });
        await away();
        await hidden();
        await page.evaluate(() => {
            const model = (window as any).__molsysviewerDocsController.model;
            model.set("show_controls", true);
            model.set("autohide_controls", false);
        });
        await page.mouse.move(1098, 718);
        assert.equal(await controls.evaluate(el => (el as HTMLElement).style.visibility), "visible");
        await page.evaluate(() => {
            const model = (window as any).__molsysviewerDocsController.model;
            model.set("autohide_scope", "controls");
            model.set("autohide_controls", true);
        });

        // Dock/float and fullscreen retain the same explicit reveal scope.
        await reveal();
        await controls.locator('[title="Panel mode (N / W)"]').click();
        await page.getByTitle("Dock panel (Split)", { exact: true }).click();
        await away();
        await hidden();
        await reveal();
        await page.getByTitle("Float panel", { exact: true }).click();
        await page.getByTitle("Close (Esc)", { exact: true }).click();
        await away();
        await hidden();
        await reveal();
        await controls.getByTitle("Fullscreen", { exact: true }).click();
        await page.waitForFunction(() => !!document.fullscreenElement);
        await away();
        await hidden();
        await reveal();
        await controls.getByTitle("Exit Fullscreen", { exact: true }).click();
        await page.waitForFunction(() => !document.fullscreenElement);

        // A keyboard user can discover the hidden controls and reach a button.
        await away();
        await hidden();
        await page.keyboard.press("Tab");
        await revealByKey("Enter");
        await away();
        await hidden();

        const baseline = await page.evaluate(() => {
            const c = (window as any).__molsysviewerDocsController;
            return { trajectory: c.trajectory.trajectoryListeners.size, layout: c.layoutChangeListeners.length };
        });
        const selectMode = async (mode: string) => {
            await page.mouse.click(host.x + host.width - 20, host.y + host.height / 2, { button: "right" });
            const menu = page.locator('[data-molsysviewer-context-menu="true"]');
            await menu.locator('[data-molsysviewer-context-submenu="View"]').click();
            assert.equal(await menu.getByRole("menuitem", { name: /^Classic(?: ✓)?$/ }).count(), 0,
                "retired Classic controls must not be offered in the context menu");
            await menu.getByRole("menuitem", { name: new RegExp(`^${mode}(?: ✓)?$`) }).click();
        };
        for (let iteration = 0; iteration < 3; iteration++) {
            await selectMode("Cinema");
            assert.equal(await controls.count(), 0);
            assert.equal(await page.locator('[data-molsysviewer-trajectory-controls="true"]').count(), 1);
            if (iteration === 0) {
                await away();
                await page.waitForFunction(() => {
                    const element = document.querySelector('[data-molsysviewer-trajectory-controls="true"]');
                    return element && getComputedStyle(element).visibility === "hidden";
                });
                const discovery = await page.evaluate(() => (window as any).__controlsDiscoveries.at(-1));
                assert.equal(discovery.kind, "cinema");
                assert.ok(discovery.duration >= 1800, `Cinema discovery lasted ${discovery.duration} ms`);
                await checkFade("cinema");
            }
            await page.keyboard.press("h");
            assert.equal(await page.locator(".molsysviewer-help-card").count(), 1);
            assert.equal(await page.locator(".molsysviewer-help-card").isVisible(), true);
            await page.keyboard.press("h");
            await selectMode("Standard");
            assert.equal(await controls.count(), 1);
            if (iteration === 0) {
                await away();
                assert.equal(await controls.evaluate(el => (el as HTMLElement).style.visibility), "visible");
                // Hiding explicitly wins even during the new mode's introduction.
                await page.evaluate(() => (window as any).__molsysviewerDocsController.model.set("show_controls", false));
                await hidden();
                await page.evaluate(() => (window as any).__molsysviewerDocsController.model.set("show_controls", true));
                assert.equal(await controls.evaluate(el => (el as HTMLElement).style.visibility), "visible");
                await hidden();
            }
        }
        await checkHelpLayout(page);
        assert.deepEqual(await page.evaluate(() => {
            const c = (window as any).__molsysviewerDocsController;
            return { trajectory: c.trajectory.trajectoryListeners.size, layout: c.layoutChangeListeners.length };
        }), baseline);
        assert.equal(await page.locator('[data-molsysviewer-controls-hotspot="true"]').count(), 1);

        // The production popup consumes the same preferences and renderer.
        await reveal();
        const popupReady = page.waitForEvent("popup");
        await page.evaluate(() => {
            (window as any).__controlsReviewMessages = [];
            window.addEventListener("message", event => {
                const envelope = event.data?.envelope;
                if (envelope) (window as any).__controlsReviewMessages.push(envelope.action);
            });
        });
        await captureCanvasPopupControllers(page);
        await controls.getByTitle("Open popup", { exact: true }).click();
        const popup = await popupReady;
        popup.on("pageerror", error => errors.push(String(error)));
        popup.on("console", message => {
            if (["error", "warning"].includes(message.type())) console.error(`[popup ${message.type()}] ${message.text()}`);
        });
        try {
            await popup.waitForFunction(() => document.querySelector('[data-molsysviewer-trajectory-controls="true"]')?.textContent?.includes("/ 3"));
        } catch (error) {
            console.error({ pageErrors: errors, popupText: await popup.locator("body").innerText(),
                received: await page.evaluate(() => (window as any).__controlsReviewMessages) });
            throw error;
        }
        await popup.mouse.move(500, 300);
        await popup.waitForFunction(() => document.querySelector<HTMLElement>(".molsysviewer-controls")?.style.visibility === "hidden");
        const popupReveal = await popup.getByRole("button", { name: "Show canvas controls", exact: true }).boundingBox();
        assert.ok(popupReveal);
        // Revealing deliberately puts the actual controls above the hotspot.
        await popup.mouse.move(popupReveal.x + popupReveal.width / 2, popupReveal.y + popupReveal.height / 2);
        await popup.waitForFunction(() => document.querySelector<HTMLElement>(".molsysviewer-controls")?.style.visibility === "visible");
        const previousFrame = Number(await popup.locator('[data-molsysviewer-trajectory-frame="true"]').inputValue());
        await popup.getByTitle("Next Step", { exact: true }).click();
        const nextFrame = (previousFrame + 1) % 3;
        for (const canvas of [page, popup]) await canvas.waitForFunction(frame =>
            document.querySelector<HTMLInputElement>('[data-molsysviewer-trajectory-frame="true"]')?.value === String(frame), nextFrame);
        await popup.waitForFunction(() => !!(window as any).__mirrorController);
        await popup.getByRole("button", { name: "Playback settings" }).click();
        const timing = popup.getByRole("form", { name: "Playback settings" });
        assert.equal(await timing.getByLabel("Frames per second").evaluate(input => input === document.activeElement), true);
        await timing.getByLabel("Frames per second").fill("0");
        await timing.getByRole("button", { name: "Apply" }).click();
        assert.equal(await timing.isVisible(), true, "invalid timing must keep the form open");
        await timing.getByLabel("Frames per second").fill("6");
        await timing.getByLabel("Structure stride").fill("2");
        await timing.getByLabel("Structure stride").press("Enter");
        await timing.waitFor({ state: "hidden" });
        for (const endpoint of [page, popup]) await endpoint.waitForFunction(() => {
            const state = (window as any).__mirrorController.trajectory.getTrajectoryState();
            return state.fps === 6 && state.step === 2 && !state.isPlaying;
        });
        await popup.getByTitle("Next Step", { exact: true }).click();
        const strideFrame = (nextFrame + 2) % 3;
        for (const endpoint of [page, popup]) await endpoint.waitForFunction(frame =>
            document.querySelector<HTMLInputElement>('[data-molsysviewer-trajectory-frame="true"]')?.value === String(frame), strideFrame);
        const popupCanvas = await popup.locator("canvas").boundingBox(); assert.ok(popupCanvas);
        await popup.mouse.click(popupCanvas.x + 20, popupCanvas.y + popupCanvas.height - 30, { button: "right" });
        const exportedMenu = popup.locator('[data-molsysviewer-context-menu="true"]');
        await exportedMenu.locator('[data-molsysviewer-context-submenu="View"]').click();
        await exportedMenu.getByRole("menuitem", { name: "Start Automatic Rotation", exact: true }).click();
        for (const endpoint of [page, popup]) await endpoint.waitForFunction(() => (window as any).__mirrorController.isSpinActive);
        await popup.mouse.click(popupCanvas.x + 20, popupCanvas.y + popupCanvas.height - 30, { button: "right" });
        await exportedMenu.locator('[data-molsysviewer-context-submenu="View"]').click();
        await exportedMenu.getByRole("menuitem", { name: "Stop Automatic Rotation", exact: true }).click();
        for (const endpoint of [page, popup]) await endpoint.waitForFunction(() => !(window as any).__mirrorController.isSpinActive);
        await popup.waitForFunction(() => {
            const a = (window.opener as any).__mirrorController.getCameraSnapshot();
            const b = (window as any).__mirrorController.getCameraSnapshot();
            return a.position.every((v: number, i: number) => Math.abs(v - b.position[i]) < 1e-5);
        });
        for (const [source, indices] of [[popup, [0, 1]], [page, [4, 5]]] as [typeof page, number[]][]) {
            await source.evaluate(indices => {
                const c = (window as any).__mirrorController;
                c.activeSelection.setFromAtomIndices(indices, c.getStructureData());
            }, indices);
            for (const endpoint of [page, popup]) await endpoint.waitForFunction(indices =>
                JSON.stringify((window as any).__mirrorController.currentActiveSelection.atom_indices) === JSON.stringify(indices), indices);
        }
        assert.equal(await page.locator('[data-molsysviewer-needs-session="true"]').count(), 0);
        await reveal();
        await controls.getByTitle("Play Trajectory", { exact: true }).click();
        await page.waitForFunction(() => (window as any).__mirrorController.trajectory.getTrajectoryState().isPlaying);
        await controls.getByRole("button", { name: "Playback settings" }).click();
        const playingTiming = controls.getByRole("form", { name: "Playback settings" });
        await playingTiming.getByLabel("Frames per second").fill("4");
        await playingTiming.getByRole("button", { name: "Apply" }).click();
        for (const endpoint of [page, popup]) await endpoint.waitForFunction(() => {
            const state = (window as any).__mirrorController.trajectory.getTrajectoryState();
            return state.isPlaying && state.fps === 4 && state.step === 2;
        });
        await reveal();
        await controls.getByTitle("Pause Trajectory", { exact: true }).click();
        await page.waitForFunction(() => !(window as any).__mirrorController.trajectory.getTrajectoryState().isPlaying);
        await selectMode("Cinema");
        await popup.waitForFunction(() => !document.querySelector(".molsysviewer-controls"));
        assert.equal(await popup.locator('[data-molsysviewer-trajectory-controls="true"]').count(), 1);
        await popup.close();
        await page.locator("#molsysviewer-root").evaluate(root => { root.style.width = "320px"; });
        await page.waitForFunction(() => document.querySelector("canvas")!.clientWidth <= 320);
        const cinemaReveal = await page.getByRole("button", { name: "Show trajectory controls" }).boundingBox();
        assert.ok(cinemaReveal);
        await page.mouse.move(cinemaReveal.x + cinemaReveal.width / 2, cinemaReveal.y + cinemaReveal.height / 2);
        const cinemaSettingsButton = page.getByRole("button", { name: "Playback settings" });
        await cinemaSettingsButton.click();
        const cinemaSettings = page.getByRole("form", { name: "Playback settings" });
        assert.equal(await cinemaSettings.getByLabel("Structure stride").inputValue(), "2");
        const formInsideCanvas = await cinemaSettings.evaluate(form => {
            const rect = form.getBoundingClientRect();
            const host = document.querySelector("#molsysviewer-root")!.getBoundingClientRect();
            return rect.left >= host.left && rect.right <= host.right && rect.top >= host.top && rect.bottom <= host.bottom;
        });
        assert.ok(formInsideCanvas, "playback settings must fit a narrow Cinema canvas");
        await cinemaSettings.getByRole("button", { name: "Apply" }).focus();
        await page.keyboard.press("Escape");
        await cinemaSettings.waitFor({ state: "hidden" });
        assert.equal(await cinemaSettingsButton.evaluate(button => button === document.activeElement), true);

        // Single structures retain hidden trajectory buttons in the DOM. They
        // must be skipped when choosing the first keyboard-accessible control.
        await page.goto(pathToFileURL(artifact.single).href);
        await page.waitForFunction(() => (window as any).__molsysviewerDocsController?.plugin.canvas3d?.didDraw.value > 0);
        await page.mouse.move(500, 300);
        await hidden();
        assert.equal(await page.locator('[data-molsysviewer-trajectory-controls="true"]').isVisible(), false);
        await revealByKey("Enter");
        assert.ok(await controls.getByTitle("Panel mode (N / W)", { exact: true }).evaluate(element => element === document.activeElement));
        assert.deepEqual(errors, []);
        console.log("[E2E controls] actual Python export/popup: whole-group fade, inert fading input, Cinema slide, two-second discovery, preset cycles, scopes, Settings, Dock/fullscreen, keyboard and stable subscriptions pass");
        await checkNotebookCanvasPopup(page, dir);
    } finally { await browser.close(); }
}
withFixtureWorkspace("controls-visibility", run).catch(error => { console.error(error); process.exit(1); });
