import { checkStudioCardDefaults } from "./studio-card-scenarios";
import { checkStudioReplay } from "./studio-replay-scenarios";
import { checkStudioLiveCapture } from "./studio-live-capture-scenarios";
import { checkTrajectoryShapeRefresh } from "./trajectory-shape-refresh-scenarios";
import assert from "node:assert/strict";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { chromium } from "./e2e-browser";
import { PythonFixtureBridge } from "./python-fixture-bridge";
import type { Download, Page } from "playwright";

const dir = dirname(fileURLToPath(import.meta.url));

async function checkRepresentationCopy(page: Page, bridge: PythonFixtureBridge) {
    const initial = (await bridge.request([], "copy-styles")).initial_messages;
    const secure = "http://localhost/studio-copy-python";
    const insecure = "http://molsysviewer.test/studio-copy-python";
    const apply = (messages: unknown[]) => page.evaluate(async messages => {
        const controller = (window as any).__controller;
        for (const message of messages) await controller.handleMessage(message, { throwOnError: true });
    }, messages);
    const mount = async (url: string, scene = initial) => {
        await page.route(url, route => route.fulfill({
            contentType: "text/html",
            body: '<div id="root" style="position:relative;width:1050px;height:760px"></div>',
        }));
        await page.goto(url);
        await page.addScriptTag({ path: resolve(dir, "harness.bundle.js") });
        await page.evaluate(() => (window as any).Harness.createController("root", { panelModeStyle: "floating-unified" }));
        await apply(scene);
        await page.evaluate(() => {
            const controller = (window as any).__controller;
            controller.setPanelMode("navigate", true);
            controller.groupPanel.openSection("whole");
        });
    };
    const copy = page.getByRole("button", { name: "Copy Python", exact: true });
    await page.context().grantPermissions(["clipboard-read", "clipboard-write"], { origin: new URL(secure).origin });
    await mount(secure);
    await page.getByText(/Scene style: Ball And Stick Element CPK/).waitFor();
    await copy.click();
    await page.getByText("Python copied.", { exact: true }).waitFor();
    const named = await page.evaluate(() => navigator.clipboard.readText());
    assert.match(named, /view\.styles\.apply\(style=Style\(name='Ball And Stick Element CPK'/);
    assert.ok(named.includes("'color_scheme': 'element_cpk'"));
    await page.getByLabel("Representation", { exact: true }).selectOption("spacefill");
    const action = await page.evaluate(() => (window as any).__messages.findLast((message: any) =>
        message.action === "set_whole_representation"));
    assert.equal(action?.representation, "spacefill");
    const [messages] = (await bridge.request([action])).message_batches;
    const snippet = messages.find((message: any) => message.op === "set_whole_summary")?.representation_python;
    assert.match(snippet, /^view\.whole\.set_representation\('spacefill', /);
    await apply(messages);
    await copy.click();
    await page.getByText("Python copied.", { exact: true }).waitFor();
    assert.equal(await page.evaluate(() => navigator.clipboard.readText()), snippet);

    const tag = "copy-pocket";
    const regionActions = [
        { action: "create_region_from_query", tag, expression: "atom_index in [0, 3]", representation: "inherit" },
        { action: "set_region_representation", tag, representation: "line", params: { alpha: 0.55, quality: "high" } },
    ];
    const regionSetup = (await bridge.request(regionActions)).message_batches.flat();
    const openRegion = async () => {
        await apply(regionSetup);
        await page.evaluate(() => (window as any).__controller.groupPanel.openSection("regions"));
        await page.locator(`[data-molsysviewer-region-style="${tag}"]`).click();
    };
    const style = page.locator(`[data-molsysviewer-region-style-composer="${tag}"]`);
    const requestRegion = async () => {
        await style.getByRole("button", { name: "Copy Python", exact: true }).click();
        return page.evaluate(() => (window as any).__messages.findLast((message: any) => message.action === "copy_region_python"));
    };
    await openRegion();
    const secureRequest = await requestRegion();
    const secureReply = (await bridge.request([...regionActions, secureRequest])).message_batches.at(-1);
    const expectedRegion = secureReply.find((message: any) => message.action === "copy_region_python").python_code;
    assert.match(expectedRegion, /view\.regions\.add\(atom_indices=\[0, 3\].*\nregion\.set_representation\('line', alpha=0\.55, quality='high'\)/);
    await apply(secureReply);
    await style.getByText("Python copied.", { exact: true }).waitFor();
    assert.equal(await page.evaluate(() => navigator.clipboard.readText()), expectedRegion);

    const focusActions = [
        { action: "apply_selection_query", expression: "atom_index in [1, 2]", syntax: "MolSysMT", op: "replace" },
        { action: "apply_selection_focus_style", preset: "element-cpk" },
        { action: "apply_selection_query", expression: "atom_index in [4, 5]", syntax: "MolSysMT", op: "replace" },
        { action: "apply_selection_focus_style", preset: "chain-id" },
        { action: "clear_selection" },
    ];
    const focusSetup = (await bridge.request(focusActions)).message_batches.flat();
    const focus = page.locator("[data-molsysviewer-selection-focus]");
    const openFocus = async () => {
        await apply(focusSetup);
        await page.evaluate(() => (window as any).__controller.groupPanel.openSection("selection"));
        assert.ok(await focus.getByRole("button", { name: "Apply focus style" }).isDisabled());
    };
    const requestFocus = async (tag: string) => {
        await focus.getByRole("button", { name: `Copy Python for focus overlay ${tag}`, exact: true }).click();
        const action = await page.evaluate(() => (window as any).__messages.findLast((message: any) =>
            message.action === "copy_focus_python"));
        assert.equal(action.tag, tag);
        return action;
    };
    await openFocus();
    const first = await requestFocus("focus1");
    const second = await requestFocus("focus2");
    const replies = (await bridge.request([...focusActions, first, second])).message_batches;
    await apply(replies.at(-1));
    await focus.getByText("Python copied.", { exact: true }).waitFor();
    await apply(replies.at(-2));
    const copied = await page.evaluate(() => navigator.clipboard.readText());
    assert.match(copied, /view\.styles\.focus\(.*tag='focus2', atom_indices=\[4, 5\]\)/);
    assert.ok(copied.includes("'color_scheme': 'chain_default'"));

    await mount(insecure);
    await apply(messages);
    await copy.click();
    await page.getByText("Select and copy the Python code.", { exact: true }).waitFor();
    const code = page.getByRole("textbox", { name: "Python representation code", exact: true });
    assert.equal(await code.inputValue(), snippet);
    assert.ok(await code.evaluate((field: HTMLTextAreaElement) => field.readOnly
        && document.activeElement === field && field.selectionStart === 0 && field.selectionEnd === field.value.length));

    await openRegion();
    const oldRequest = await requestRegion();
    const currentRequest = await requestRegion();
    assert.equal(currentRequest.tag, tag);
    assert.notEqual(currentRequest.request_id, oldRequest.request_id);
    const batches = (await bridge.request([...regionActions, oldRequest, currentRequest])).message_batches;
    await apply(batches.at(-2));
    assert.ok(await style.getByText("Preparing Python code…", { exact: true }).isVisible());
    await apply(batches.at(-1));
    const regionCode = style.getByRole("textbox", { name: "Python region code", exact: true });
    await regionCode.waitFor();
    assert.equal(await regionCode.inputValue(), expectedRegion);
    assert.ok(await regionCode.evaluate((field: HTMLTextAreaElement) => field.readOnly
        && document.activeElement === field && field.selectionStart === 0 && field.selectionEnd === field.value.length));
    await openFocus();
    const fallback = await requestFocus("focus1");
    const obsolete = { action: "remove_focus_overlay", tag: "focus1" };
    const focusBatches = (await bridge.request([...focusActions, fallback, obsolete])).message_batches;
    await apply(focusBatches.at(-2));
    const focusCode = focus.getByRole("textbox", { name: "Python focus code focus1", exact: true });
    await focusCode.waitFor();
    assert.match(await focusCode.inputValue(), /tag='focus1', atom_indices=\[1, 2\]/);
    assert.ok(await focusCode.evaluate((field: HTMLTextAreaElement) => field.readOnly
        && document.activeElement === field && field.selectionStart === 0 && field.selectionEnd === field.value.length));
    const late = await requestFocus("focus1");
    const lateReply = (await bridge.request([...focusActions, late])).message_batches.at(-1);
    await apply(focusBatches.at(-1));
    await apply(lateReply);
    assert.equal(await focus.getByRole("textbox").count(), 0);
    assert.equal(await focus.getByRole("button", { name: /Copy Python for focus overlay/ }).count(), 1);
    console.log("[E2E Studio Copy Python] Whole, Regions and focus styles passed clipboard and selected-text checks");

    const objects = await bridge.request([], "copy-objects");
    await mount(insecure + "-objects", objects.initial_messages);
    await apply(objects.selection_messages);
    const copyObject = async (title: string, action: string, expected: RegExp) => {
        await page.getByRole("button", { name: "Copy Python for " + title, exact: true }).click();
        const request = await page.evaluate(name => (window as any).__messages.findLast((m: any) => m.action === name), action);
        assert.ok(request?.request_id, action);
        const [batch] = (await bridge.request([request], "copy-objects")).message_batches;
        await apply(batch);
        const field = page.locator("textarea[readonly]:focus");
        await field.waitFor();
        assert.match(await field.inputValue(), expected);
        assert.ok(await field.evaluate((el: HTMLTextAreaElement) => el.selectionEnd === el.value.length && el.selectionStart === 0));
    };
    await copyObject("atom colors", "copy_whole_colors_python", /view\.whole\.set_color\('#336699'\)/);
    await page.evaluate(() => (window as any).__controller.groupPanel.openSection("selection"));
    await copyObject("active selection", "copy_active_selection_python", /view\.active_selection\.set\(\[0, 1\]\)/);
    await copyObject("saved selection saved", "copy_saved_selection_python", /view\.selections\.add\('saved', atom_indices=\[4, 0\]\)/);
    await page.evaluate(() => (window as any).__controller.groupPanel.openSection("measures"));
    await page.locator('[data-molsysviewer-measurement-edit-toggle="gap"]').click();
    await copyObject("measurement gap", "copy_measurement_python", /view\.measurements\.add_distance\(\[1\], \[5\], tag='gap'/);
    console.log("[E2E Studio Copy Python] atom colors, active and saved selections and measurement passed selected-text checks");
}

async function checkNavigationOrder(page: Page) {
    const url = "http://molsysviewer.test/navigation";
    await page.route(url, route => route.fulfill({
        contentType: "text/html",
        body: '<div id="root" style="position:relative;width:1050px;height:760px"></div>',
    }));
    const workspaces = [
        { id: "external", addon: "external" },
        { id: "opencastp", addon: "opencastp" },
        { id: "elastnetmt", addon: "elastnetmt" },
        { id: "pharmacophoremt", addon: "pharmacophoremt" },
        { id: "bindingmt", addon: "bindingmt" },
        { id: "topomt", addon: "topomt" },
        { id: "molsysmt-tools", addon: "molsysmt" },
    ];
    const summary = {
        op: "set_addon_runtime_summary",
        workspace_specs: workspaces.map((item, order) => ({ ...item, title: item.addon, order })),
        panel_specs: workspaces.map(({ addon }) => ({ id: "panel", title: "Panel", addon })),
    };
    const mount = async () => {
        await page.goto(url);
        await page.addScriptTag({ path: resolve(dir, "harness.bundle.js") });
        await page.evaluate(async summary => {
            const controller = await (window as any).Harness.createController("root", { panelModeStyle: "floating-unified" });
            await controller.handleMessage(summary, { throwOnError: true });
            controller.setPanelMode("addons", true);
        }, summary);
    };
    const addonAttribute = "data-molsysviewer-addon-workspace-tab";
    const tabs = page.locator(`[${addonAttribute}]`);
    const tab = (id: string) => page.locator(`[${addonAttribute}="${id}"]`);
    const readOrder = () => tabs.evaluateAll((buttons, attribute) => buttons.map(button => button.getAttribute(attribute)),
        addonAttribute);
    await mount();
    const preferred = ["molsysmt-tools", "topomt", "bindingmt", "pharmacophoremt", "elastnetmt", "opencastp", "external", "core"];
    assert.deepEqual(await readOrder(), preferred);
    assert.equal(await tab("core").getAttribute("draggable"), null);
    await tab("opencastp").dragTo(tab("molsysmt-tools"), { targetPosition: { x: 15, y: 4 } });
    const customized = ["opencastp", ...preferred.filter(id => id !== "opencastp")];
    assert.deepEqual(await readOrder(), customized);
    await tab("topomt").click();
    assert.equal(await tab("topomt").getAttribute("aria-current"), "page");
    assert.deepEqual(await readOrder(), customized, "Navigating between workspaces preserves the user's order");
    assert.deepEqual(await page.locator('select[aria-label="Addon workspace"] option')
        .evaluateAll(options => options.map(option => (option as HTMLOptionElement).value)), customized);
    await mount();
    assert.deepEqual(await readOrder(), customized, "A fresh controller restores the browser preference");

    await page.evaluate(() => (window as any).__controller.setPanelMode("navigate", true));
    const studioAttribute = "data-molsysviewer-group-panel-tab";
    const load = page.locator(`[${studioAttribute}="load"]`);
    const selections = page.locator(`[${studioAttribute}="selection"]`);
    await selections.dragTo(load, { targetPosition: { x: 15, y: 4 } });
    assert.equal(await page.locator(`[${studioAttribute}]`).first().getAttribute(studioAttribute), "selection");
    assert.deepEqual(await readOrder(), customized, "Studio and Add-ons retain independent preferences");
    await page.evaluate(() => (window as any).__controller.dispose());
}

async function run() {
    if (process.argv.includes("--replay-only")) {
        const browser = await chromium.launch();
        try {
            await checkStudioReplay(await browser.newPage({ viewport: { width: 1200, height: 900 } }), dir);
        } finally {
            await browser.close();
        }
        return;
    }
    const bridge = new PythonFixtureBridge(resolve(dir, "studio-usability-bridge.py"), resolve(dir, "../../../.."));
    const browser = await chromium.launch();
    const downloadDir = await mkdtemp(resolve(tmpdir(), "msv-studio-downloads-"));
    // A shared /tmp filename can belong to a different user or concurrent job.
    const reviewDir = process.env.MOLSYSVIEWER_STUDIO_DIAGNOSTICS_DIR || downloadDir;
    try {
        const page = await browser.newPage({ viewport: { width: 1200, height: 900 }, acceptDownloads: true });
        const errors: string[] = [];
        page.on("pageerror", error => errors.push(String(error)));
        if (process.argv.includes("--copy-only")) {
            await checkRepresentationCopy(page, bridge);
            assert.deepEqual(errors, []);
            return;
        }
        const fixture = await bridge.request();
        await page.setContent('<div id="root" style="position:relative;width:1050px;height:760px"></div>');
        await page.addScriptTag({ path: resolve(dir, "harness.bundle.js") });
        const apply = (messages: unknown[]) => page.evaluate(async messages => {
            for (const msg of messages) await (window as any).__controller.handleMessage(msg, { throwOnError: true });
        }, messages);
        await page.evaluate(async () => {
            await (window as any).Harness.createController("root", { panelModeStyle: "floating-unified" });
        });
        await apply(fixture.initial_messages);
        await page.waitForFunction(() => (window as any).__controller.plugin.canvas3d?.reprCount.value > 0);
        await page.evaluate(() => (window as any).__controller.setPanelMode("navigate", true));
        await checkStudioCardDefaults(page);
        assert.match((await page.locator('[data-molsysviewer-group-panel-tab="export"]').getAttribute("title"))!, /PNG.*HTML/);
        assert.match((await page.locator('[data-molsysviewer-group-panel-tab="layers"]').getAttribute("title"))!, /visibility/);
        assert.match((await page.locator('[data-molsysviewer-group-settings-btn]').getAttribute("title"))!, /controls hide automatically/);
        const section = (key: string) => page.locator(`[data-molsysviewer-group-panel-section="${key}"]`);
        const open = (key: string) => page.evaluate(key => (window as any).__controller.groupPanel.openSection(key), key);
        const dragHandle = () => page.evaluate(() => {
            const header = (window as any).__controller.sharedShell.headerElement as HTMLElement;
            const rect = header.getBoundingClientRect(), y = rect.y + rect.height / 2;
            for (let x = rect.x + 4; x < rect.right; x += 4) {
                const hit = document.elementFromPoint(x, y);
                if (hit && header.contains(hit) && !hit.closest("button, input, select")) return { x, y };
            }
            throw new Error("Floating panel header has no drag area");
        });

        await open("interactions");
        const form = page.locator('[data-molsysviewer-interaction-form="true"]');
        assert.equal(await form.evaluate((element: HTMLDetailsElement) => element.open), false);
        assert.ok(await page.locator('[data-molsysviewer-interactions-experimental="true"]').isVisible());
        assert.ok(await page.locator('[data-molsysviewer-interaction-set="hbonds"]').isVisible());
        await form.locator(":scope > summary").focus(); await page.keyboard.press("Enter");
        assert.ok(await form.evaluate((element: HTMLDetailsElement) => element.open));
        await page.getByLabel("Calculate atoms", { exact: true }).selectOption("a");
        assert.ok(await page.locator('[data-molsysviewer-interaction-filters="true"]').evaluate((element: HTMLDetailsElement) => element.open));
        await page.getByLabel("Calculate atoms", { exact: true }).focus();
        await apply(fixture.initial_messages.filter((message: any) => message.op === "set_interaction_summaries"));
        assert.ok(await page.getByLabel("Calculate atoms", { exact: true }).evaluate(element => element === element.ownerDocument.activeElement));
        assert.match(await page.locator('[data-molsysviewer-interaction-calculation-coverage]').innerText(), /Only the current structure/);
        await page.locator('[data-molsysviewer-interaction-field="calc-structures"]').fill("all");
        assert.match(await page.locator('[data-molsysviewer-interaction-calculation-coverage]').innerText(), /All loaded structures/);
        await form.locator(":scope > summary").click();

        const tips = section("interactions").locator('[data-molsysviewer-workflow-help="interactions"]');
        assert.equal(await tips.evaluate((el: HTMLDetailsElement) => el.open), false);
        await tips.locator(":scope > summary").click();
        await apply(fixture.initial_messages.filter((message: any) => message.op === "set_interaction_summaries"));
        assert.ok(await tips.evaluate((el: HTMLDetailsElement) => el.open));
        const layerTag = fixture.initial_messages.find((message: any) => message.op === "set_interaction_summaries").interactions[0].layer_tag;
        const toggleLayer = { action: "set_layer_visibility", tag: layerTag, hidden: true };
        const layerHidden = await bridge.request([toggleLayer]);
        await apply(layerHidden.message_batches[0]);
        assert.match(await section("interactions").innerText(), /0\/1 sets visible/);
        assert.match(await page.locator('[data-molsysviewer-interaction-set="hbonds"]').innerText(), /Hidden by layer/);
        await apply((await bridge.request([toggleLayer, { ...toggleLayer, hidden: false }])).message_batches[1]);
        assert.match(await section("interactions").innerText(), /1\/1 sets visible/);

        // A coordinate annotation has no atom indices: Focus still uses its live owner.
        await open("annotations");
        const absoluteFocus = page.locator('[data-molsysviewer-annotation-focus="absolute-note"]');
        assert.ok(await absoluteFocus.isEnabled()); await absoluteFocus.click();
        const focusAction = await page.evaluate(() => [...(window as any).__messages].reverse().find((msg: any) => msg.action === "focus_annotation"));
        assert.equal(focusAction.tag, "absolute-note");
        await apply((await bridge.request([focusAction])).message_batches[0]);
        await page.waitForFunction(() => {
            const target = (window as any).__controller.plugin.canvas3d.camera.state.target;
            return [10, 20, 30].every((value, index) => Math.abs(target[index] - value) < 0.01);
        });

        await open("export");
        // Deferred file saves are covered below through a persistent widget authority.
        assert.equal(await page.getByLabel("Resolution Scale", { exact: true }).inputValue(), "1.5");
        assert.equal(await page.getByLabel("Transparent Background", { exact: true }).isChecked(), false);
        const dimensions = await page.evaluate(() => {
            const gl = (window as any).__controller.plugin.canvas3d.webgl.gl;
            return [Math.round(gl.drawingBufferWidth * 1.5), Math.round(gl.drawingBufferHeight * 1.5)];
        });
        assert.ok((await page.locator('[data-molsysviewer-export-dimensions]').innerText()).includes(`${dimensions[0]} × ${dimensions[1]} px`));
        // Native checkbox keyboard activation must survive the real Python reply.
        await page.getByLabel("Transparent Background", { exact: true }).focus();
        await page.keyboard.press("Space");
        const figureAction = await page.evaluate(() => [...(window as any).__messages].reverse().find((msg: any) => msg.action === "set_figure_spec"));
        assert.ok(figureAction, JSON.stringify(await page.evaluate(() => ({
            active: document.activeElement?.outerHTML.slice(0, 500),
            checkbox: document.querySelector('input[aria-label="Transparent Background"]')?.outerHTML,
            events: (window as any).__messages.slice(-4),
        }))));
        assert.ok(figureAction.figure_variants.includes("transparent"));
        const figureReply = await bridge.request([figureAction]); await apply(figureReply.message_batches[0]);
        assert.ok(await page.getByLabel("Transparent Background", { exact: true }).isChecked());
        assert.ok(await page.getByLabel("Transparent Background", { exact: true }).evaluate(element => element === element.ownerDocument.activeElement));
        // Retain bounded input/render evidence for the unresolved hosted timeout.
        await page.evaluate(() => {
            (window as any).__studioPngInput = [];
            (window as any).__studioPngTasks = [];
            (window as any).__controller.plugin.managers.task.events.progress.subscribe((event: any) => {
                const p = event.progress.root.progress;
                if (p.taskName !== "Generate Image" && p.taskName !== "Render PNG image") return;
                const tasks = (window as any).__studioPngTasks;
                tasks.push({ message: p.message, elapsedMs: Math.round(performance.now() - p.startedTime), current: p.current, max: p.max });
                if (tasks.length > 8) tasks.shift();
            });
            for (const type of ["pointerdown", "pointerup", "click"]) document.addEventListener(type, event => {
                const target = event.target as HTMLElement | null;
                if (target?.closest('[data-molsysviewer-export-image]')) (window as any).__studioPngInput.push({ type, connected: target.isConnected });
            }, true);
        });
        // Listen before input, but time file delivery only after rendering. The
        // hosted software renderer needs >30s for this unchanged high-quality
        // image; the existing suite deadline still bounds the entire operation.
        const pngDownloads: Download[] = [];
        const capturePng = (download: Download) => pngDownloads.push(download);
        page.on("download", capturePng);
        // Cancel in the same turn, even on a fast GPU. A retry must yield exactly one file.
        const cancelled = await page.evaluate(() => {
            document.querySelector<HTMLButtonElement>("[data-molsysviewer-export-image]")!.click();
            const cancel = document.querySelector<HTMLButtonElement>("[data-molsysviewer-cancel-image]")!;
            const offered = cancel.style.display !== "none";
            cancel.click();
            return offered;
        });
        assert.equal(cancelled, true);
        await page.waitForFunction(() => document.querySelector("[data-molsysviewer-export-image-status]")
            ?.textContent === "PNG export cancelled.");
        assert.equal(pngDownloads.length, 0);
        const png = await (async () => {
            try {
                const pngButton = page.getByRole("button", { name: "Download PNG Image", exact: true });
                await pngButton.scrollIntoViewIfNeeded();
                const box = (await pngButton.boundingBox())!;
                await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2); await page.mouse.down();
                // A real resize must not remove the button between down and click.
                await page.evaluate(() => {
                    const c = (window as any).__controller, gl = c.plugin.canvas3d.webgl.gl;
                    c.groupPanel.setImageDimensions(gl.drawingBufferWidth + 1, gl.drawingBufferHeight);
                    c.groupPanel.setImageDimensions(gl.drawingBufferWidth, gl.drawingBufferHeight);
                });
                await page.mouse.up();
                await page.waitForFunction(() => {
                    const button = document.querySelector<HTMLButtonElement>('[data-molsysviewer-export-image]');
                    return !!button && !button.disabled;
                }, null, { timeout: Number(process.env.E2E_SUITE_TIMEOUT_MS ?? 180_000) });
                assert.equal(await page.locator('[data-molsysviewer-export-image-status]').innerText(), "PNG download started.");
                return pngDownloads[0] ?? await page.waitForEvent("download", { timeout: 30_000 });
            } catch (error) {
                const diagnostic = await page.evaluate(() => ({
                    input: (window as any).__studioPngInput,
                    status: document.querySelector('[data-molsysviewer-export-image-status]')?.textContent,
                    disabled: document.querySelector<HTMLButtonElement>('[data-molsysviewer-export-image]')?.disabled,
                    tasks: (window as any).__studioPngTasks,
                    contextLost: (window as any).__controller.plugin.canvas3d.webgl.gl.isContextLost(),
                    background: (window as any).__controller.plugin.canvas3d.props.postprocessing.background.variant.name,
                    illumination: (window as any).__controller.plugin.canvas3d.props.illumination.enabled,
                    imageCanvas: [(window as any).__controller.plugin.helpers.viewportScreenshot.canvas.width,
                        (window as any).__controller.plugin.helpers.viewportScreenshot.canvas.height],
                    imagePassSize: (window as any).__controller.plugin.helpers.viewportScreenshot._imagePass
                        ? [(window as any).__controller.plugin.helpers.viewportScreenshot._imagePass._width,
                            (window as any).__controller.plugin.helpers.viewportScreenshot._imagePass._height] : null,
                    drawingBuffer: [(window as any).__controller.plugin.canvas3d.webgl.gl.drawingBufferWidth,
                        (window as any).__controller.plugin.canvas3d.webgl.gl.drawingBufferHeight],
                }));
                throw new Error(`PNG download failed: ${JSON.stringify({ ...diagnostic, pageErrors: errors.slice(-4) })}; ${String(error)}`);
            } finally { page.off("download", capturePng); }
        })();
        assert.equal(pngDownloads.length, 1);
        assert.equal(png.suggestedFilename(), "molsysviewer.png");
        const pngPath = resolve(downloadDir, "figure.png"); await png.saveAs(pngPath);
        const bytes = await readFile(pngPath);
        assert.deepEqual([bytes.readUInt32BE(16), bytes.readUInt32BE(20)], dimensions);
        const alpha = await page.evaluate(async data => {
            const image = new Image(); image.src = `data:image/png;base64,${data}`; await image.decode();
            const canvas = document.createElement("canvas"); canvas.width = canvas.height = 1;
            const ctx = canvas.getContext("2d")!; ctx.drawImage(image, 0, 0);
            return ctx.getImageData(0, 0, 1, 1).data[3];
        }, bytes.toString("base64"));
        assert.equal(alpha, 0, "Transparent Background must reach the actual PNG pixels");

        let downloads = 0; page.on("download", () => downloads++);
        await page.getByRole("button", { name: "Download HTML View", exact: true }).click();
        const htmlAction = await page.evaluate(() => [...(window as any).__messages].reverse().find((msg: any) => msg.action === "export_html"));
        assert.ok(htmlAction.request_id);
        const htmlReply = (await bridge.request([htmlAction])).message_batches[0];
        const htmlReady = page.waitForEvent("download"); await apply(htmlReply);
        const html = await htmlReady; assert.equal(html.suggestedFilename(), "molsysviewer.html");
        const htmlPath = resolve(downloadDir, "view.html"); await html.saveAs(htmlPath);
        const text = await readFile(htmlPath, "utf8");
        assert.match(text, /id="molsysviewer-messages"/);
        assert.match(text, /id="molsysviewer-runtime-source"/);
        await apply(htmlReply); // Shared/replayed reply must not download twice.
        assert.equal(downloads, 1);

        // Inspect the actual downloaded standalone file: scene metadata remains
        // truthful, and missing authority must never strand a pending creation.
        const exported = await page.context().newPage();
        exported.on("pageerror", error => errors.push(String(error)));
        await exported.goto(pathToFileURL(htmlPath).href);
        await exported.waitForFunction(() => (window as any).__molsysviewerDocsController?.plugin.canvas3d?.reprCount.value > 0);
        const openExported = (key: string) => exported.evaluate(key => {
            const c = (window as any).__molsysviewerDocsController;
            c.setPanelMode("navigate", true); c.groupPanel.openSection(key);
        }, key);
        await openExported("export");
        const offlineWork = exported.locator('[data-molsysviewer-work-files]');
        assert.ok(await offlineWork.getByRole("button", { name: "Save file", exact: true }).isDisabled());
        assert.ok(await offlineWork.getByRole("button", { name: "Restore file…", exact: true }).isDisabled());
        assert.match(await offlineWork.innerText(), /requires a live Python session/);
        await openExported("annotations");
        assert.ok(await exported.locator('[data-molsysviewer-annotation-focus="absolute-note"]').isDisabled());
        const exportedAnnotations = exported.locator('[data-molsysviewer-group-panel-section="annotations"]');
        assert.ok(!(await exportedAnnotations.innerText()).includes("Load a structure first."));
        await openExported("shapes");
        const exportedShapes = exported.locator('[data-molsysviewer-group-panel-section="shapes"]');
        const shapeCreation = exportedShapes.locator('details[data-molsysviewer-disclosure="creation"]');
        if (!await shapeCreation.evaluate((element: HTMLDetailsElement) => element.open)) await shapeCreation.locator(":scope > summary").click();
        await exportedShapes.getByText("Coordinates", { exact: true }).click();
        await exportedShapes.getByLabel("Shape tag", { exact: true }).fill("offline-draft");
        await exportedShapes.getByRole("button", { name: "Create Shape", exact: true }).click();
        assert.match(await exportedShapes.innerText(), /needs a running MolSysViewer session/);
        assert.equal(await exportedShapes.getByRole("button", { name: "Creating…", exact: true }).count(), 0);
        assert.equal(await exportedShapes.getByLabel("Shape tag", { exact: true }).inputValue(), "offline-draft");
        await openExported("interactions");
        assert.ok(await exported.locator('[data-molsysviewer-interaction-create]').isDisabled());
        await exported.close();

        // A dragged and resized floating card retains its bounds through layout toggles.
        const header = await dragHandle();
        await page.mouse.move(header.x, header.y); await page.mouse.down();
        await page.mouse.move(header.x + 50, header.y + 30); await page.mouse.up();
        const bounds = () => page.evaluate(() => {
            const panel = (window as any).__controller.sharedShell.panel;
            return { left: panel.style.left, top: panel.style.top, width: panel.style.width, height: panel.style.height };
        });
        // Native CSS resize is a deliberate geometry choice, too.
        const card = await page.evaluate(() => {
            const rect = (window as any).__controller.sharedShell.panel.getBoundingClientRect();
            return { x: rect.right - 3, y: rect.bottom - 3 };
        });
        await page.mouse.move(card.x, card.y); await page.mouse.down();
        await page.mouse.move(card.x - 40, card.y - 30); await page.mouse.up();
        const floating = await bounds();
        await page.evaluate(() => {
            const c = (window as any).__controller;
            c.setPanelMode("navigate", false); c.setPanelMode("navigate", true);
        });
        assert.deepEqual(await bounds(), floating, "Reopening must retain deliberately placed/resized geometry");
        if (await page.getByTitle("Lock background", { exact: true }).isVisible()) {
            await page.getByTitle("Lock background", { exact: true }).click();
        }
        await page.getByTitle("Unlock background (Ambient)", { exact: true }).click(); assert.deepEqual(await bounds(), floating);
        await page.getByTitle("Lock background", { exact: true }).click(); assert.deepEqual(await bounds(), floating);
        await page.getByTitle("Minimize", { exact: true }).click();
        await page.getByTitle("Restore", { exact: true }).click(); assert.deepEqual(await bounds(), floating);
        await page.getByTitle("Dock panel (Split)", { exact: true }).click();
        await page.getByTitle("Float panel", { exact: true }).click(); assert.deepEqual(await bounds(), floating);

        await page.evaluate(() => document.getElementById("root")!.style.width = "480px");
        await page.waitForFunction(() => document.querySelector<HTMLElement>('[data-molsysviewer-group-panel-left]')!.style.display === "none");
        const navigation = page.getByLabel("Studio section", { exact: true }); assert.ok(await navigation.isVisible());
        await navigation.selectOption("settings"); assert.ok(await section("settings").isVisible());
        assert.ok(await page.getByRole("switch", { name: "Autohide Controls", exact: true }).isVisible());
        await open("export");
        assert.ok(await navigation.evaluate(element => element === element.ownerDocument.activeElement));
        await navigation.selectOption("shapes"); assert.ok(await section("shapes").isVisible());
        assert.ok(await page.getByLabel("Shape type", { exact: true }).isVisible());
        assert.ok(await page.locator('[data-molsysviewer-group-panel-right]').evaluate(element => element.clientWidth > 300));
        await page.screenshot({ path: resolve(reviewDir, "msv-studio-review-compact.png") });
        await page.evaluate(() => (window as any).__controller.setPanelMode("addons", true));
        await page.waitForFunction(() => document.querySelector<HTMLElement>('[data-molsysviewer-addons-panel-left]')!.style.display === "none");
        assert.ok(await page.getByLabel("Addon workspace", { exact: true }).isVisible());
        // Addons are discovered from the real provider, not hardcoded absences.
        // The optional MolSysMT tools addon has been restored since this guard
        // was introduced; keep the responsive manager assertion below.
        const addonManifest = fixture.initial_messages.find((message: any) => message.op === "set_addon_runtime_summary");
        assert.ok(addonManifest, "The real fixture must provide its addon catalogue");
        for (const addon of addonManifest.addon_records) {
            assert.equal(await page.locator(`[data-molsysviewer-addon-card="${addon.name}"]`).count(), 1);
        }
        assert.ok((await page.locator('[data-molsysviewer-addons-panel-right]').innerText()).includes("Add-ons manager"));
        await page.evaluate(() => (window as any).__controller.setPanelMode("navigate", true));
        assert.equal(await navigation.inputValue(), "shapes");
        await page.evaluate(() => document.getElementById("root")!.style.width = "1050px");
        // Host growth preserves the clamped card size until the user resizes it.
        const shellWidth = await bounds(); assert.ok(parseFloat(shellWidth.width) <= 460);
        await navigation.selectOption("whole");
        assert.equal(await section("whole").locator('select:not([aria-label]):not([aria-labelledby])').count(), 0);
        await page.screenshot({ path: resolve(reviewDir, "msv-studio-review-wide.png") });

        // Disposal during a drag must stop both global drag and host resize work.
        const endHeader = await dragHandle();
        await page.mouse.move(endHeader.x, endHeader.y); await page.mouse.down();
        const disposed = await page.evaluate(() => {
            const c = (window as any).__controller; (window as any).__disposedPanel = c.sharedShell.panel;
            c.dispose(); return (window as any).__disposedPanel.getAttribute("style");
        });
        await page.mouse.move(30, 30); await page.mouse.up();
        await page.evaluate(() => new Promise<void>(resolve => {
            const host = document.getElementById("root")!;
            const observer = new ResizeObserver(() => { observer.disconnect(); requestAnimationFrame(() => requestAnimationFrame(() => resolve())); });
            observer.observe(host); host.style.width = "250px";
        }));
        assert.equal(await page.evaluate(() => (window as any).__disposedPanel.getAttribute("style")), disposed);
        assert.deepEqual(errors, []);
        // The direct historical entry retains complete receiving by default.
        // Core selects layout explicitly and runs the same persistent capture
        // owner in its separately bounded mandatory entry.
        if (!process.argv.includes("--layout-only")) {
            const livePage = await page.context().newPage();
            try { await checkStudioLiveCapture(livePage, dir, downloadDir); }
            finally { await livePage.close(); }
        }
        await checkTrajectoryShapeRefresh(page, dir);
        await checkNavigationOrder(page);
        await checkRepresentationCopy(page, bridge);
        assert.deepEqual(errors, []);
        console.log("[E2E Studio] real PNG/HTML downloads, transparency, native labels, compact navigation, floating bounds, disposal and discovered addon catalogue passed");
    } finally {
        try { await browser.close(); } finally {
            try { await bridge.close(); } finally { await rm(downloadDir, { recursive: true, force: true }); }
        }
    }
}

run().catch(error => { console.error(error); process.exit(1); });
