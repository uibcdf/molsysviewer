import assert from "node:assert";
import { execFile } from "node:child_process";
import process from "node:process";
import type { Page } from "playwright";
import { captureCanvasPopupControllers, mountCanvasPopupFixture } from "./canvas-popup-fixture";
import { PythonFixtureBridge } from "./python-fixture-bridge";
import { chromium } from "./e2e-browser";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const bridge = resolve(__dirname, "measures-subpanel-bridge.py");

function runBridge(input?: unknown): Promise<any> {
    return new Promise((resolveBridge, rejectBridge) => {
        const child = execFile(
            process.env.PYTHON || "python",
            [bridge],
            { encoding: "utf8", cwd: resolve(__dirname, "../../../.."), maxBuffer: 8 * 1024 * 1024 },
            (error, stdout, stderr) => {
                if (error) {
                    rejectBridge(new Error(stderr || stdout || String(error)));
                    return;
                }
                resolveBridge(JSON.parse(stdout));
            },
        );
        child.stdin?.end(input === undefined ? "" : JSON.stringify(input));
    });
}

async function applyMessages(page: any, messages: unknown[]) {
    await page.evaluate(async payload => {
        const controller = (window as any).__controller;
        for (const message of payload) await controller.handleMessage(message);
    }, messages);
}

async function checkWindowOwnership(page: Page) {
    const fixture = new PythonFixtureBridge(resolve(__dirname, "canvas-popup-bridge.py"), resolve(__dirname, "../../../.."));
    let release: (() => Promise<void>) | undefined;
    const inspect = async (owner: Page) => {
        await owner.evaluate(() => {
            const w = window as any, c = w.__mirrorController, panel = c.groupPanel;
            const receive = panel.updateMeasurementSeries.bind(panel);
            w.__receivedSeries = [];
            panel.updateMeasurementSeries = (reply: any) => {
                w.__receivedSeries.push([reply.tag, reply.requestId]);
                receive(reply);
            };
            c.setPanelMode("navigate", true);
            panel.openSection("measures");
        });
        await owner.locator('[data-molsysviewer-measurement-series-toggle="window-distance"]').click();
        await owner.locator('[data-molsysviewer-measurement-series="window-distance"]').waitFor();
    };
    try {
        release = await mountCanvasPopupFixture(page, fixture);
        await captureCanvasPopupControllers(page);
        await page.evaluate(() => (window as any).__mirrorController.notify({
            event: "interaction_context_action", action: "create_measurement",
            tag: "window-distance", kind: "distance", picks: [[0], [5]], endpoint_policy: "atom",
        }));
        await inspect(page);
        const opened = page.waitForEvent("popup");
        await page.getByTitle("Popout panel to external window", { exact: true }).click();
        const panel = await opened;
        await panel.locator("#molsysviewer-loading").waitFor({ state: "hidden" });
        await panel.waitForFunction(() => !!(window as any).__mirrorController);
        await inspect(panel);
        await page.evaluate(() => (window as any).__popupFixtureDrain());
        for (const owner of [page, panel]) {
            assert.deepEqual(await owner.evaluate(() => (window as any).__receivedSeries), [["window-distance", 1]]);
        }
        assert.deepEqual(await page.evaluate(() => (window as any).__popupFixtureErrors), []);
        await panel.close();
    } finally {
        await release?.();
        await fixture.close();
    }
}

async function run() {
    console.log("[E2E measures-subpanel] preparing Python fixture");
    const initial = await runBridge();
    assert.notStrictEqual(initial.expected_text[0], initial.expected_text[1],
        "the real trajectory fixture must distinguish frames at the displayed precision");
    console.log("[E2E measures-subpanel] launching Chromium");
    const browser = await chromium.launch({
        headless: true,
        executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
        chromiumSandbox: false,
        args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox"],
    } as any);
    const page = await browser.newPage({ viewport: { width: 1100, height: 800 } });
    try {
        await page.setContent('<div id="root" style="width:1000px;height:760px"></div>');
        await page.addScriptTag({ path: resolve(__dirname, "harness.bundle.js") });
        console.log("[E2E measures-subpanel] loading Mol* scene");
        await page.evaluate(async () => {
            const controller = await (window as any).Harness.createController("root");
            (window as any).__controller = controller;
        });
        await applyMessages(page, initial.initial_messages);
        console.log("[E2E measures-subpanel] checking panel and frame value");

        await page.locator('[data-molsysviewer-group-panel-toggle="true"]').click();
        await page.locator('[data-molsysviewer-group-panel-tab="measures"]').click();
        const value = page.locator('[data-molsysviewer-measurement-value="d1"]');
        assert.strictEqual(await value.innerText(), initial.expected_text[0]);

        await applyMessages(page, initial.frame_messages);
        assert.strictEqual(await value.innerText(), initial.expected_text[1], "the row kept the frame-zero value");

        await page.locator('[data-molsysviewer-measurement-series-toggle="signed"]').click();
        const request = await page.evaluate(() => (window as any).__messages.findLast((event: any) =>
            event.action === "request_measurement_series" && event.tag === "signed"));
        assert.ok(Number.isInteger(request.request_id));
        const series = await runBridge({ frame: 1, event: request });
        await applyMessages(page, series.messages);
        const text = await page.locator('[data-molsysviewer-measurement-series="signed"]').innerText();
        assert.match(text, /2\/3 valid · Circular mean -?\d+\.\d{2} .* · R 0\.\d{3}/);
        const table = page.getByRole("table", { name: "Measurement values near the current frame" });
        const rows = table.locator("tbody tr");
        assert.equal(await rows.count(), 3);
        assert.deepEqual(await rows.nth(1).locator("td").allTextContents(), ["1", "—", "undefined geometry"]);
        assert.equal(await table.getByRole("button", { name: "Go to frame 1" }).getAttribute("aria-current"), "true");
        await table.getByRole("button", { name: "Go to frame 2" }).click();
        const seek = await page.evaluate(() => (window as any).__messages.findLast((event: any) =>
            event.action === "set_trajectory_frame"));
        const moved = await runBridge({ frame: 1, event: seek });
        assert.equal(moved.frame, 2);
        await applyMessages(page, moved.messages);
        const refreshed = await page.evaluate(() => (window as any).__messages.findLast((event: any) =>
            event.action === "request_measurement_series" && event.tag === "signed"));
        assert.notEqual(refreshed.request_id, request.request_id);
        await applyMessages(page, series.messages);
        assert.equal(await table.count(), 0, "a late frame-one reply must not reappear on frame two");
        await applyMessages(page, (await runBridge({ frame: 2, event: refreshed })).messages);
        assert.equal(await table.getByRole("button", { name: "Go to frame 2" }).getAttribute("aria-current"), "true");

        await page.locator('[data-molsysviewer-measurement-visibility="d1"]').click();
        await page.locator('[data-molsysviewer-measurement-delete="d1"]').click();
        const actions = await page.evaluate(() => ((window as any).__messages || []).filter((message: any) =>
            message.event === "interaction_context_action"
            && ["toggle_measurement_visibility", "delete_measurement"].includes(message.action)
        ));
        assert.deepStrictEqual(actions.map((item: any) => item.action), [
            "toggle_measurement_visibility", "delete_measurement",
        ]);

        const lifecycleEvents = [
            actions[0],
            { ...actions[0] }, // show again so delete + undo must restore a rendered node
            actions[1],
        ];
        const lifecycle = await runBridge(lifecycleEvents);
        console.log("[E2E measures-subpanel] replaying Python lifecycle messages");
        assert.deepStrictEqual(lifecycle.states, [
            { contains: true, visible: false },
            { contains: true, visible: true },
            { contains: false, visible: null },
            { contains: true, visible: true },
        ]);

        let refs = await page.evaluate(() =>
            (window as any).Harness.inspectTaggedRefs((window as any).__controller, "measurement", "d1")
        );
        assert.ok(refs.length > 0 && refs.every((item: any) => item.exists));
        let retired = refs.map((item: any) => item.ref);
        const removedFromMolStar = async (references: string[]) => page.evaluate(references =>
            references.every(ref => !(window as any).__controller.plugin.state.data.cells.has(ref)), references);
        await applyMessages(page, lifecycle.message_batches[0]);
        assert.deepStrictEqual(await page.evaluate(() =>
            (window as any).Harness.inspectTaggedRefs((window as any).__controller, "measurement", "d1")), [],
        "hide kept deleted refs registered");
        assert.ok(await removedFromMolStar(retired), "hide left an existing measurement node in Mol*");

        await applyMessages(page, lifecycle.message_batches[1]);
        refs = await page.evaluate(() =>
            (window as any).Harness.inspectTaggedRefs((window as any).__controller, "measurement", "d1")
        );
        assert.ok(refs.some((item: any) => item.exists), "show did not rebuild the native measurement node");
        assert.ok(refs.every((item: any) => item.exists), "show retained deleted refs");
        assert.ok(refs.every((item: any) => !retired.includes(item.ref)), "show reused retired Mol* refs");
        retired = refs.map((item: any) => item.ref);

        await applyMessages(page, lifecycle.message_batches[2]);
        refs = await page.evaluate(() =>
            (window as any).Harness.inspectTaggedRefs((window as any).__controller, "measurement", "d1")
        );
        assert.deepStrictEqual(refs, [], "delete kept retired refs registered");
        assert.ok(await removedFromMolStar(retired), "delete left existing measurement nodes in Mol*");

        await applyMessages(page, lifecycle.message_batches[3]);
        refs = await page.evaluate(() =>
            (window as any).Harness.inspectTaggedRefs((window as any).__controller, "measurement", "d1")
        );
        assert.ok(refs.some((item: any) => item.exists), "undo did not restore the measurement node");
        console.log("[E2E measures-subpanel] checking identical request IDs in the widget and detached Studio");
        await page.evaluate(() => (window as any).__controller.dispose());
        await checkWindowOwnership(page);
        console.log("[E2E measures-subpanel] passed");
    } finally {
        await browser.close();
    }
}

run().catch(error => {
    console.error(error);
    process.exit(1);
});
