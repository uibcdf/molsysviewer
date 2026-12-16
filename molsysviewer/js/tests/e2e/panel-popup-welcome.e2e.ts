/**
 * The popped-out Studio/Add-ons window must show its panels, not the welcome card.
 *
 * Reported by hand on 2026-07-31: the panel popup opened with the Studio and
 * Add-ons buttons in its header and nothing underneath them — only the welcome
 * card, which does not belong there at all.
 *
 * The same premise, one level in, was hiding the panels themselves: both are
 * revealed by `captureCurrentStructure`, which a panel-only endpoint never reaches,
 * so the window showed its two header buttons over nothing. That is asserted here
 * too, because the two defects are one mistake made twice.
 *
 * The cause is a premise that holds for a viewer and not for this window.
 * `updateWelcomeState` reads "no structure" as "empty viewer, invite the user to
 * load something". A panel-only endpoint has its canvas hidden and never loads a
 * structure — the panel snapshot carries UI state and deliberately no geometry
 * (`popup_snapshot.py::_build_panel_snapshot`), so having none is its normal
 * condition. The card is absolutely positioned over the host element, so it
 * covers the panels; its "Load Crambin" button would load into a canvas the user
 * cannot see.
 */
import assert from "node:assert";
import process from "node:process";
import { chromium } from "./e2e-browser";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import { checkShapeOnlyWorkspace } from "./shape-only-workspace-scenarios";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

async function run() {
    const envBin = process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome";
    const browser = await chromium.launch({ headless: true, executablePath: envBin } as any);
    const page = await browser.newPage();
    const errors: string[] = [];
    page.on("pageerror", err => errors.push(String(err)));

    await page.goto("about:blank");
    await page.setContent(
        `<!doctype html><html><body>`
        + `<div id="panel" style="width: 420px; height: 600px;"></div>`
        + `<div id="viewer" style="width: 800px; height: 600px;"></div>`
        + `</body></html>`,
    );
    await page.addScriptTag({ path: resolve(__dirname, "harness.bundle.js") });
    await page.waitForFunction(() => typeof (window as any).Harness !== "undefined");

    console.log("[E2E panel-popup-welcome] Scenario: panel-only endpoint shows no welcome card");

    const result = await page.evaluate(async () => {
        const panel = await (window as any).Harness.createController("panel", {
            isPanelOnly: true,
            panelModeStyle: "split",
        });
        await new Promise(r => setTimeout(r, 400));
        const panelCards = document
            .getElementById("panel")!
            .querySelectorAll('[data-molsysviewer-welcome-card="true"]').length;

        // A real viewer with nothing loaded still gets the card: the fix must not
        // remove the affordance where it belongs.
        const viewer = await (window as any).Harness.createController("viewer");
        await new Promise(r => setTimeout(r, 400));
        const viewerCards = document
            .getElementById("viewer")!
            .querySelectorAll('[data-molsysviewer-welcome-card="true"]').length;

        // System is the one Studio section built from the structure rather than
        // from a Python summary, so the panel snapshot alone leaves it empty. The
        // host relays the hierarchy it already derived; assert it lands.
        const pdb = [
            "ATOM      1  N   MET A   1      11.104  13.207   8.551  1.00 20.00           N",
            "ATOM      2  CA  MET A   1      12.560  13.329   8.276  1.00 20.00           C",
            "ATOM      3  N   ALA A   2      13.189  11.956   8.001  1.00 20.00           N",
            "ATOM      4  CA  ALA A   2      12.589  10.935   8.353  1.00 20.00           C",
            "END",
        ].join("\n");
        await viewer.handleMessage({
            op: "load_structure_from_string", data: pdb, format: "pdb", label: "hier",
        });
        for (let i = 0; i < 60; i++) {
            const st = (viewer as any).plugin.managers.structure.hierarchy.current.structures[0]?.cell.obj?.data;
            if (st && st.elementCount > 0) break;
            await new Promise(r => setTimeout(r, 100));
        }
        const relayed = viewer.getHierarchyItems();
        const root = document.getElementById("panel")!;
        panel.setHierarchyItems(structuredClone(relayed));
        const panelText = root.textContent ?? "";

        // Replay into an existing strip with new item identities. Count inserted
        // residues, including those that might have been built and discarded.
        const strip = root.querySelector("[data-molsysviewer-group-strip-row]")!;
        const atoms = relayed[0].atom_indices;
        for (const text of ["First", "Second"]) {
            panel.groupPanel.addLabelOverlay({ op: "add_label", tag: text, options: { text, atom_indices: atoms } });
        }
        panel.groupPanel.setRegionMarks([{ tag: "Site", atom_indices: atoms }]);
        const observer = new MutationObserver(() => {});
        observer.observe(strip, { childList: true });
        panel.setHierarchyItems(structuredClone(relayed));
        const inserted = observer.takeRecords().flatMap(record => Array.from(record.addedNodes))
            .filter((node): node is Element => node instanceof Element)
            .reduce((count, node) => count + node.querySelectorAll("[data-molsysviewer-group-item]").length, 0);
        observer.disconnect();
        const first = strip.querySelector("button[data-molsysviewer-group-item]")!;
        const replay = {
            inserted, title: first.getAttribute("title"),
            labels: first.querySelector("[data-molsysviewer-group-label]")?.textContent?.trim(),
            region: first.querySelector("[data-molsysviewer-group-regions]")?.textContent,
        };

        // A detached panel receives its initial mode as a controller message.
        await panel.handleMessage({ op: "set_panel_mode", panel: "addons", expanded: true });

        return {
            panelCards, viewerCards, panelReady: !!panel, viewerReady: !!viewer,
            panelAnimating: panel.plugin.animationLoop.isAnimating,
            viewerAnimating: viewer.plugin.animationLoop.isAnimating,
            relayedCount: Array.isArray(relayed) ? relayed.length : -1, replay,
            panelShowsHierarchy: panelText.includes("MET") && panelText.includes("ALA"),
            panelStudioVisible: (panel as any).groupPanel?.isVisible?.() ?? null,
            panelAddonsVisible: (panel as any).addonsPanel?.isVisible?.() ?? null,
            // The pop-out window should open at the size of the panel it came out
            // of. The viewer host here is 800x600, so the floating panel's own rule
            // uses the shared proportional floating-card size.
            popupSize: (viewer as any).getPanelPopupSize?.() ?? null,
            floatingWidthRule: 800 * 0.86,
            screenWidth: window.screen?.availWidth ?? null,
        };
    });

    assert.deepEqual(result.replay, { inserted: 2, title: "First\nSecond\nRegions: Site", labels: "2L", region: "R" });
    const panelRoot = page.locator("#panel");
    assert.equal(await panelRoot.locator('[data-molsysviewer-panel-stack-current="addons"]').isVisible(), true,
        "the shared header must select the panel opened by replay");
    await panelRoot.locator('[data-molsysviewer-panel-stack-option="navigate"]').click();
    await panelRoot.locator('[data-molsysviewer-group-panel-body="true"]').waitFor({ state: "visible" });
    console.log("[E2E panel-popup-welcome] Replayed Add-ons mode and Studio return verified");

    // ── The size the controller computes is the size the window opens at ─────
    // Asserted through `PopupHostManager.open` with `window.open` intercepted,
    // because the number alone proves nothing: the line that consumes it in
    // `popup-host.ts` was mutable with every suite still green.
    const opened = await page.evaluate(async () => {
        const controller = (window as any).__controller
            ?? await (window as any).Harness.createController("viewer");
        const panel = await (window as any).Harness.probePopupOpenFeatures(controller, "panel");
        const canvas = await (window as any).Harness.probePopupOpenFeatures(controller, "canvas");
        return { panel, canvas };
    });

    assert.ok(
        opened.panel.computed && opened.panel.computed.width > 0,
        "the controller computed no panel popup size",
    );
    assert.strictEqual(
        opened.panel.features,
        `width=${opened.panel.computed.width},height=${opened.panel.computed.height}`,
        "the panel window did not open at the size the controller computed: "
        + `features were ${opened.panel.features}`,
    );
    assert.strictEqual(
        opened.canvas.features,
        "width=960,height=720",
        "the canvas popup must keep its own fixed size, not the panel's",
    );
    console.log(`[E2E panel-popup-welcome]   panel window opens with ${opened.panel.features}`);

    assert.strictEqual(result.panelAnimating, false, "a UI-only panel must not run a native render loop");
    assert.strictEqual(result.viewerAnimating, true, "the molecular canvas must retain its native render loop");
    assert.strictEqual(
        result.panelCards,
        0,
        "the panel-only popup must not show the welcome card: it covers the panels "
        + "that are the whole reason the window exists",
    );
    assert.strictEqual(
        result.viewerCards,
        1,
        "an empty viewer must still show the welcome card",
    );
    assert.strictEqual(
        result.panelStudioVisible, true,
        "the Studio panel must be visible in a panel-only window: it is revealed by "
        + "captureCurrentStructure, which never runs there, so it waited for a "
        + "structure that is not coming and showed nothing",
    );
    assert.strictEqual(
        result.panelAddonsVisible, true,
        "the Add-ons panel must be visible in a panel-only window, for the same reason",
    );
    assert.ok(
        result.popupSize && result.popupSize.width >= result.floatingWidthRule,
        `the panel popup opens ${result.popupSize?.width}px wide where the floating `
        + `panel it came from is ${result.floatingWidthRule}px: the same content `
        + "arrives in a shape it was not laid out for",
    );
    assert.ok(
        result.popupSize.width <= (result.screenWidth ?? Infinity),
        "the popup must still fit on the screen",
    );
    assert.ok(
        result.relayedCount >= 2,
        `the host derived ${result.relayedCount} hierarchy items; the relay has nothing to carry`,
    );
    assert.ok(
        result.panelShowsHierarchy,
        "the System subpanel must render from the relayed hierarchy: it is the one "
        + "Studio section built from the structure, and a panel-only window has none "
        + "by design, so without the relay it stays empty while every other subpanel "
        + "populates from the snapshot",
    );

    const hierarchyRelays = await page.evaluate(
        () => (window as any).Harness.probePanelHierarchyRefreshAtWidgetSeam(),
    );
    assert.ok(hierarchyRelays.length >= 2, "the widget seam did not relay both hierarchies");
    assert.ok(
        hierarchyRelays[0].includes("MET") && hierarchyRelays[0].includes("ALA"),
        `the first hierarchy relay was wrong: ${hierarchyRelays[0]}`,
    );
    const latestHierarchy = hierarchyRelays[hierarchyRelays.length - 1];
    assert.ok(
        latestHierarchy.includes("GLY") && latestHierarchy.includes("SER")
            && !latestHierarchy.includes("MET") && !latestHierarchy.includes("ALA"),
        `the panel hierarchy did not refresh after the second structure: ${latestHierarchy}`,
    );
    assert.deepStrictEqual(errors, [], `page errors: ${errors.join(" | ")}`);

    await checkShapeOnlyWorkspace(page, __dirname);
    console.log("[E2E panel-popup-welcome] PASS");
    await browser.close();
}

run().catch(err => { console.error(err); process.exit(1); });
