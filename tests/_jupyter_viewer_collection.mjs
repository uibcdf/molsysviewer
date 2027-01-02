import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFile, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';

const settings = process.env.MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS;
const config = JSON.parse(await readFile(settings, 'utf8'));
const output = dirname(settings);
const { chromium } = createRequire(`${config.viewer_root}/molsysviewer/js/package.json`)('playwright');
const errors = [];
let browser, tabHealth, stage = 'launch';
try {
    const useVulkan = process.env.MOLSYSVIEWER_COLLECTION_VULKAN === '1';
    const windows = useVulkan &&
        ['collection-tabs', 'collection-popups', 'collection-mixed', 'viewer-collection'].includes(config.profile);
    const gpuLifetime = useVulkan && config.profile === 'collection-lifetime';
    const vulkan = config.profile === 'collection-gpu-stages' || windows || gpuLifetime;
    const gpu = config.profile === 'collection-budget' || config.profile === 'collection-gpu-stages';
    const stages = config.profile === 'collection-stages' || config.profile === 'collection-gpu-stages';
    const timed = gpu || stages;
    const tabGPU = vulkan || timed ? await import('./_jupyter_tab_gpu.mjs') : null;
    const route = gpu && stages ? process.env.MOLSYSVIEWER_TAB_VULKAN ?? 'compositor' : 'compositor';
    const visible = tabGPU?.visibleVulkan(vulkan && stages) ?? false;
    browser = await chromium.launch({ headless: !visible, executablePath: process.env.PW_CHROMIUM_BIN || undefined,
        args: vulkan ? tabGPU.tabVulkanArgs(route, visible)
            : gpu ? ['--use-gl=angle', '--use-angle=gl-egl', '--disable-software-rasterizer']
            : ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
    const page = await browser.newPage({ viewport: timed ? { width: 1920, height: 1080 } : { width: 1440, height: 1050 } });
    if (gpu && stages) tabHealth = await tabGPU.watchTabGPU(browser, page, route);
    const observer = windows ? await (await import('./_jupyter_collection_windows.mjs')).observeWindows(page, output) : null;
    if (stages) {
        const { installTabClock } = await import('./_jupyter_collection_stages.mjs');
        await page.addInitScript(installTabClock);
    }
    page.setDefaultTimeout(35000);
    if (config.profile === 'collection-comparison') {
        await page.addInitScript({ path: `${config.viewer_root}/devtools/e2e/comparison-hit.js` });
    }
    page.on('pageerror', error => errors.push([stage, String(error), String(error.cause ?? '')].join(' ')));
    await page.addInitScript(({ lifetime, timed, stages, gpuLifetime, recovery }) => {
        if (gpuLifetime) window.lifetimeRenderers = [];
        if (stages) {
            window.tabContextEvents = [];
            for (const type of ['webglcontextlost', 'webglcontextrestored']) {
                window.addEventListener(type, event => {
                    const canvas = event.target.closest('[data-molsysviewer-collection-canvas]');
                    const active = canvas?.closest('[data-active-view-id]')?.dataset.activeViewId;
                    window.tabContextEvents.push({
                        type, time: performance.now(), attached: event.target.isConnected,
                        active: !!active && active === canvas?.dataset.molsysviewerCollectionCanvas,
                    });
                }, true);
            }
        }
        window.collectionRenderer = gl => {
            const info = gl.getExtension('WEBGL_debug_renderer_info');
            if (gl.isContextLost()) throw Error('WebGL context lost before renderer verification');
            if (!info) throw Error('Renderer verification requires WEBGL_debug_renderer_info');
            const renderer = gl.getParameter(info.UNMASKED_RENDERER_WEBGL);
            if (gl.isContextLost()) throw Error('WebGL context lost during renderer verification');
            return renderer;
        };
        let runtime;
        // Jupyter can keep a detached output node alive. Neither the lifetime
        // list nor a lookup through that DOM node may own its controller.
        const controllers = new WeakMap();
        window.collectionControllers = timed || recovery ? {
            get: node => controllers.get(node)?.deref(),
            set: (node, controller) => controllers.set(node, new WeakRef(controller)),
        } : controllers;
        window.retiredControllers = [];
        if (lifetime) window.drawnRadii = [];
        Object.defineProperty(window, '__molsysviewer_anywidget_runtime__', {
            configurable: true, get: () => runtime, set(value) {
                runtime = value;
                const Controller = value?.module?.MolSysViewerController;
                if (!Controller) return;
                const draw = Controller.prototype.waitForCollectionDraw;
                Controller.prototype.waitForCollectionDraw = async function (frame, atoms, signal, camera) {
                    const loss = window.loseNextCanvas;
                    window.loseNextCanvas = undefined;
                    const lose = () => {
                        const gl = this.plugin.canvas3d.webgl.gl;
                        (window.failedMounts ??= []).push({
                            controller: new WeakRef(this), canvas: new WeakRef(gl.canvas), gl: new WeakRef(gl),
                        });
                        gl.getExtension('WEBGL_lose_context').loseContext();
                        if (gl.isContextLost()) window.contextLost = loss;
                    };
                    if (loss === 'before') lose();
                    if (loss === 'waiting') {
                        // No future didDraw can tell the client this context is lost.
                        this.plugin.canvas3d.pause(true);
                        queueMicrotask(lose);
                    }
                    if (window.holdNextDraw) {
                        window.holdNextDraw = false;
                        const canvas = this.plugin.canvas3d;
                        canvas.pause(true);
                        signal.addEventListener('abort', () => {
                            canvas.pause(false);
                            window.drawAborted = true;
                        }, { once: true });
                        window.drawing = true;
                    }
                    const applied = await draw.call(this, frame, atoms, signal, camera);
                    if (loss === 'drawn') lose();
                    if (lifetime && applied === 1) {
                        const { radius, radiusMax } = this.getCameraSnapshot();
                        window.drawnRadii.push([radius, radiusMax]);
                    }
                    if (gpuLifetime) {
                        const gl = this.plugin.canvas3d.webgl.gl;
                        window.lifetimeRenderers.push(window.collectionRenderer(gl));
                    }
                    if (timed) {
                        const nodes = [...document.querySelectorAll('[data-molsysviewer-canvas-output]')];
                        const controllers = nodes.map(node => window.collectionControllers.get(node));
                        window.stagedBytes = controllers.map(c => Object.values(c.plugin.canvas3d.webgl.resources.getByteCounts())
                            .reduce((a, b) => a + b, 0));
                        window.stagedTarget = this.model.get("runtime_viewer_id");
                    }
                    return applied;
                };
                const capture = Controller.prototype.getImageDataUri;
                Controller.prototype.getImageDataUri = function (...args) {
                    const source = this.canvasHost.closest('.jp-Cell');
                    window.captures ??= [];
                    window.captures.push([...document.querySelectorAll('.jp-NotebookPanel .jp-Cell')].indexOf(source));
                    return capture.apply(this, args);
                };
                const create = Controller.create;
                Controller.create = async function (...args) {
                    const controller = await create.apply(this, args);
                    // The lifetime probe must not keep controllers through notebook DOM keys.
                    if (lifetime || timed) window.retiredControllers.push(new WeakRef(controller));
                    if (lifetime) return controller;
                    const canvas = controller.canvasHost.closest('[data-molsysviewer-canvas-output]');
                    if (canvas) window.collectionControllers.set(canvas, controller);
                    return controller;
                };
                if (stages) window.traceCollection(Controller);
            },
        });
    }, { lifetime: config.profile === 'collection-lifetime', timed, stages, gpuLifetime,
        recovery: config.profile === 'viewer-collection' });
    await page.goto(`http://127.0.0.1:${config.port}/lab/tree/capture.ipynb?token=${config.token}`,
        { waitUntil: 'domcontentloaded' });
    const cell = index => page.locator('.jp-NotebookPanel:visible .jp-Cell').nth(index);
    await cell(0).filter({ hasText: 'import molsysviewer as msv' }).waitFor();
    const no = page.getByRole('button', { name: 'No', exact: true });
    if (await no.isVisible()) await no.click();
    const execute = async index => {
        await page.getByText(/MolSysViewer capture receiving\s*\|\s*Idle/).waitFor();
        await cell(index).locator('.cm-content').click();
        await page.getByRole('button', { name: /Run this cell and advance/ }).click();
    };
    const assertOutput = async (index, label, frame, atoms, collection = true) => {
        const start = performance.now();
        const rootSelector = collection ? '[data-active-view-id]' : '[data-molsysviewer-presentation-surface]';
        const root = cell(index).locator(rootSelector);
        await root.waitFor();
        if (collection && label !== null) {
            await cell(index).getByRole('tab', { name: label, exact: true, selected: true }).waitFor();
        }
        await page.waitForFunction(({ index, rootSelector, frame, atoms }) => {
            const cell = document.querySelectorAll('.jp-NotebookPanel .jp-Cell')[index];
            const root = cell?.querySelector(rootSelector);
            const active = root?.dataset.activeViewId;
            const host = active ? [...root.children].find(child => child.dataset.molsysviewerCollectionCanvas === active) : root;
            const node = host?.querySelector('[data-molsysviewer-canvas-output]');
            const controller = node && window.collectionControllers.get(node);
            return controller?.trajectory.getTrajectoryState().currentFrame === frame
                && controller.getStructureData()?.elementCount === atoms
                && controller.plugin.canvas3dContext.canvas.getBoundingClientRect().width > 0;
        }, { index, rootSelector, frame, atoms });
        await root.locator('canvas').first().waitFor();
        if (observer) await observer.surface(page, {index, label, frame, atoms}, start);
    };
    const clear = async index => {
        await cell(index).locator('.cm-content').click();
        await page.keyboard.press('Control+a');
        await page.keyboard.insertText('print("cleared")');
        await execute(index);
        await cell(index).getByText('cleared', { exact: true }).waitFor();
        await cell(index).locator('[data-molsysviewer-collection]').waitFor({ state: 'detached' });
    };
    const mixed = config.profile === 'collection-mixed';
    const run = async (i, text) => {
        // A copy or edit may leave focus inside the widget. Run the exact
        // assertion cell and inspect its model even when its output is offscreen.
        await page.getByText(/MolSysViewer capture receiving\s*\|\s*Idle/).waitFor();
        const result = await page.evaluate(async index => {
            const app = window.jupyterapp;
            const notebook = app.shell.currentWidget.content;
            const model = notebook.widgets[index].model;
            const before = model.executionCount;
            notebook.activeCellIndex = index;
            if (notebook.activeCell.model !== model) throw new Error(`Wrong active cell for ${index}`);
            await app.commands.execute('notebook:run-cell');
            const outputs = model.outputs.toJSON();
            return {
                before, after: model.executionCount,
                errors: outputs.filter(o => o.output_type === 'error').map(o => [o.ename, o.evalue, o.traceback]),
                stdout: outputs.filter(o => o.output_type === 'stream' && o.name === 'stdout')
                    .map(o => Array.isArray(o.text) ? o.text.join('') : o.text).join(''),
            };
        }, i);
        assert.deepEqual(result.errors, [], `Cell ${i} failed in the kernel: ${JSON.stringify(result.errors)}`);
        assert.ok(result.after > (result.before ?? 0), `Cell ${i} did not run`);
        assert.ok(result.stdout.split('\n').includes(text), `Cell ${i} did not print ${text}`);
    };
    if (config.profile === 'collection-comparison') {
        const host = cell(0).locator('[data-molsysviewer-collection]');
        const button = name => host.getByRole('button', { name, exact: true });
        const select = host.getByRole('combobox', { name: 'Reference tab' });
        const index = host.getByRole('spinbutton', { name: 'Reference structure' });
        stage = 'list molecular peers of a one-structure primary';
        await execute(0);
        await assertOutput(0, 'Primary', 0, 22);
        const outputNode = host.locator('[data-molsysviewer-canvas-output]');
        const openViewport = () => outputNode.evaluate(node => {
            const c = window.collectionControllers.get(node);
            c.setPanelMode('navigate', true);
            c.groupPanel.openSection('viewport');
        });
        await openViewport();
        await host.getByTitle('Dock panel (Split)', { exact: true }).click();
        await button('Compare with…').click();
        await select.waitFor();
        assert.deepEqual(await select.locator('option').allTextContents(), ['Tab 3 · Trial', 'Tab 4 · Trial']);
        await button('Use frozen copy').click();
        const previous = host.getByText('Right · Tab 3 · Trial · structure 0 · frozen copy', { exact: true });
        await previous.waitFor();
        await host.getByTitle('Float panel', { exact: true }).click();
        stage = 'reject changed peer and preserve the first comparison';
        await button('Compare with…').click();
        await select.selectOption({ label: 'Tab 4 · Trial' });
        assert.equal(await index.inputValue(), '2');
        await run(1, 'CHANGED');
        await button('Use frozen copy').click();
        await host.getByRole('alert').filter({ hasText: 'Refresh the list' }).waitFor();
        await previous.waitFor();
        await run(2, 'REJECTED');
        stage = 'replace only the reference and close its source tab';
        await button('Refresh tabs').click();
        await select.selectOption({ label: 'Tab 4 · Trial' });
        assert.equal(await index.inputValue(), '5');
        await index.fill('8');
        await button('Use frozen copy').click();
        await page.waitForFunction(() => {
            const c = window.collectionControllers.get(document.querySelector('[data-molsysviewer-canvas-output]'));
            return c?.comparison.frame === 8 && !c.groupPanel.isExpanded();
        });
        await run(3, 'SOURCE_CLOSED');
        await assertOutput(0, 'Primary', 0, 22);
        const counts = await outputNode.evaluate(node => {
            const c = window.collectionControllers.get(node);
            const right = c.comparison.pane;
            if (c.model.get('runtime_viewer_id') !== node.closest('[data-active-view-id]').dataset.activeViewId
                || right.webgl !== c.plugin.canvas3d.webgl || !right.didDraw.value || c.comparison.frame !== 8) return [];
            return [c.getStructureData().elementCount, c.comparison.structure.elementCount];
        });
        assert.deepEqual(counts, [22, 62]);
        stage = 'pick an atom on the frozen reference after closing its source';
        await outputNode.scrollIntoViewIfNeeded();
        const target = await outputNode.evaluate(node => window.referenceHit(window.collectionControllers.get(node)));
        assert.ok(target, 'No visible molecular hit on the retained copy');
        await page.mouse.click(target.x, target.y);
        await openViewport();
        const frozen = host.getByText('Right · Tab 4 · Trial · structure 8 · frozen copy', { exact: true });
        await frozen.waitFor();
        await host.locator('[data-molsysviewer-reference-pick]').filter({ hasText: '1 picked · 0 paired' }).waitFor();
        await button('Compare with…').click();
        await host.getByText('Load a molecular system in another tab, then refresh.').waitFor();
        await button('Cancel').click();
        await frozen.waitFor();
        await button('Close comparison').click();
        await frozen.waitFor({ state: 'detached' });
        await run(4, 'RETIRED');

        stage = '181L with an independent translated reference';
        await execute(5);
        await assertOutput(5, '181L', 0, 1441);
        const scene = cell(5).locator('[data-molsysviewer-collection]');
        const controller = scene.locator('[data-molsysviewer-canvas-output]');
        const click = name => scene.getByRole('button', { name, exact: true }).click();
        const editor = scene.getByRole('textbox', { name: 'Atom pairs' });
        const style = scene.getByRole('combobox', { name: 'Right representation' });
        const cameras = scene.getByRole('checkbox', { name: 'Synchronize cameras' });
        const summary = scene.locator('[data-molsysviewer-trajectory-comparison] summary');
        await controller.evaluate(node => {
            const c = window.collectionControllers.get(node);
            c.setPanelMode('navigate', true);
            c.groupPanel.openSection('viewport');
        });
        await scene.getByTitle('Dock panel (Split)', { exact: true }).click();
        await click('Compare with…');
        await click('Use frozen copy');
        await summary.filter({ hasText: '0 pairs · 1441 unmatched left · 1441 unmatched right' }).waitFor();
        await summary.click();
        await scene.getByText('Left unmatched indices · 0–1440', { exact: true }).waitFor();
        await summary.click();
        const initial = await controller.evaluateHandle(node => {
            const c = window.collectionControllers.get(node);
            return { c, left: c.getStructureData(), right: c.comparison.structure, revision: c.comparisonRevision };
        });
        stage = 'reject malformed and ambiguous pair drafts without losing the comparison';
        await click('Edit reference');
        await style.selectOption('spacefill');
        await editor.fill('0 0\n1 2 3');
        await click('Apply reference');
        await scene.getByRole('alert').filter({ hasText: 'Line 2 needs two' }).waitFor();
        await editor.fill('0 0\n1 0');
        await click('Apply reference');
        await scene.getByRole('alert').filter({ hasText: 'both use right atom 0' }).first().waitFor();
        assert.equal(await editor.inputValue(), '0 0\n1 0');
        assert.equal(await style.inputValue(), 'spacefill');
        assert.ok(await initial.evaluate(({ c, right, revision }) =>
            c.comparison.structure === right && c.comparisonRevision === revision));
        stage = 'apply explicit links and a separate representation';
        const pairs = Array.from({ length: 1441 }, (_, i) => [i, 1440 - i]);
        await editor.fill(pairs.map(pair => pair.join(',')).join('\n'));
        await click('Apply reference');
        await summary.filter({ hasText: '1441 pairs · 0 unmatched left · 0 unmatched right' }).waitFor();
        await page.waitForFunction(({ c, left }) => c.getStructureData() === left
            && c.state.getComparisonStyles().some(style => style.params.type.name === 'cartoon')
            && c.comparison.representations.some(({ object, params }) => params.type.name === 'spacefill'
                && object.data.repr.renderObjects.length > 0), initial);
        await initial.dispose();
        stage = 'synchronize cameras without rebuilding or fitting the translated system';
        const drawn = await controller.evaluateHandle(node => {
            const c = window.collectionControllers.get(node);
            return { c, right: c.comparison.structure, repr: c.comparison.representations[0].object };
        });
        await cameras.check();
        await page.waitForFunction(({ c }) => c.comparison.settings.sync_cameras &&
            c.plugin.canvas3d.camera.position.every((v, i) => Math.abs(v - c.comparison.pane.camera.position[i]) < 1e-4), drawn);
        await run(6, 'MAPPED');
        await page.waitForFunction(({ c }) => c.state.getComparisonStyles().some(style => style.params.type.name === 'line'), drawn);
        stage = 'drop an old draft after another comparison control changes the revision';
        await click('Edit reference');
        assert.equal(await style.inputValue(), 'spacefill');
        await editor.fill('0 1');
        await cameras.uncheck();
        await scene.getByRole('alert').filter({ hasText: 'The comparison changed' }).waitFor();
        await editor.waitFor({ state: 'detached' });
        stage = 'save the mapped project with two different live cameras';
        await page.waitForFunction(({ c }) => !c.comparison.settings.sync_cameras, drawn);
        const poses = await drawn.evaluate(async ({ c }) => {
            const primary = c.plugin.canvas3d.camera, right = c.comparison.pane.camera;
            const shift = [10, -20, 5];
            const translated = values => Array.from(values, (v, i) => v + shift[i]);
            right.setState({ position: translated(primary.position), target: translated(primary.target) }, 0);
            await c.waitForComparisonDraw();
            return [primary, right].map(camera => [...camera.position, ...camera.target, ...camera.up]);
        });
        assert.ok(Math.abs(poses[1][0] - poses[0][0] - 10) < 1e-4);
        stage = 'copy both cameras and all 181L pairs after the source tab closed';
        await page.context().grantPermissions(['clipboard-read', 'clipboard-write'], { origin: new URL(page.url()).origin });
        const copy = scene.getByRole('button', { name: 'Copy Python for comparison', exact: true });
        await copy.click();
        await copy.locator('..').getByText('Python copied.', { exact: true }).waitFor();
        const copied = await page.evaluate(() => navigator.clipboard.readText());
        assert.ok(copied.includes("view.import_state(") && copied.includes("'reference_camera':")
            && copied.includes("'source_maps':") && copied.includes("'source_title': 'Translated'"));
        assert.ok(copied.includes("'atom_pairs': [" + pairs.map(pair => `[${pair.join(', ')}]`).join(', ') + "]"));
        assert.ok(!copied.includes(config.token) && !copied.includes(config.viewer_root));
        stage = 'save the mapped project';
        await run(7, 'SAVED');
        stage = 'remove links after closing the translated tab';
        await click('Edit reference');
        assert.equal((await editor.inputValue()).split('\n').length, 1441);
        await editor.fill('');
        await click('Apply reference');
        await summary.filter({ hasText: '0 pairs · 1441 unmatched left · 1441 unmatched right' }).waitFor();
        assert.ok(await drawn.evaluate(({ c, right, repr }) =>
            c.comparison.structure === right && c.comparison.representations[0].object === repr));
        await drawn.dispose();
        await run(8, 'UNLINKED');
        stage = 'reopen the saved project and verify both poses on its own canvas';
        await execute(9);
        await assertOutput(9, null, 0, 1441);
        const restored = cell(9).locator('[data-molsysviewer-canvas-output]');
        await restored.scrollIntoViewIfNeeded();
        const recovered = await restored.evaluateHandle((node, poses) => {
            const c = window.collectionControllers.get(node);
            if (c.model.get('runtime_viewer_id') !== node.closest('[data-active-view-id]').dataset.activeViewId)
                throw new Error('Wrong controller for the reopened project');
            return { c, poses };
        }, poses);
        await page.waitForFunction(({ c, poses }) => {
            const right = c.comparison.pane;
            return right?.didDraw.value && c.comparison.settings.reference.atom_pairs.length === 1441 &&
                [c.plugin.canvas3d.camera, right.camera].every((camera, side) =>
                    [...camera.position, ...camera.target, ...camera.up].every((v, i) => Math.abs(v - poses[side][i]) < 1e-4));
        }, recovered);
        stage = 'a mapped reference click reaches the recovered Python member';
        const hit = await recovered.evaluate(({ c }) => window.referenceHit(c));
        assert.ok(hit, 'No atom visible on the restored right pane');
        await page.mouse.click(hit.x, hit.y);
        await page.waitForFunction(({ c }) => c.currentActiveSelection?.atom_indices.length === 1, recovered);
        const left = await recovered.evaluate(({ c }) => c.currentActiveSelection.atom_indices[0]);
        const right = 1440 - left;
        assert.notEqual(left, right);
        await run(10, `SELECTED ${left} FROM ${right}`);
        assert.equal(await recovered.evaluate(({ c }) => c.groupPanel.viewportPanel.pickDetail),
            `Right ${right} · Left ${left}`);
        await recovered.dispose();
        await run(11, 'CLOSED');
        assert.deepEqual(errors, []);
        await writeFile(`${output}/observations.json`, JSON.stringify({ outcome: 'passed',
            stale_rejected: true, source_closed: true, reference_pick: true, atoms: counts, frame: 8,
            pairs: 1441, ambiguous_rejected: true, native_reused: true, copied_pairs: 1441, project_cameras: 2,
            recovered_pick: true, picked_pair: [left, right] }));
    } else if (config.profile === 'collection-interfaces') {
        stage = 'reopen TcTIM sets in one live notebook output';
        await run(0, 'SETS_READY');
        await assertOutput(0, 'Primary', 0, 3983);
        const host = cell(0).locator('[data-molsysviewer-collection]');
        stage = 'open Interactions in the active Studio';
        const compact = host.getByRole('combobox', { name: 'Studio section', exact: true });
        const tab = host.locator('[data-molsysviewer-group-panel-tab="interactions"]');
        if (!await tab.isVisible() && !await compact.isVisible()) {
            const controls = host.getByRole('button', { name: 'Show canvas controls', exact: true });
            await controls.focus();
            await controls.press('Enter');
            await host.getByTitle('Panel mode (N / W)', { exact: true }).click();
        }
        await tab.or(compact).filter({ visible: true }).first().waitFor();
        if (await compact.isVisible()) await compact.selectOption('interactions');
        else await tab.click();
        const card = host.locator('[data-molsysviewer-interaction-set="interface"]');
        const button = name => card.getByRole('button', { name, exact: true });
        await button('Compare interfaces').click();
        const reference = card.getByRole('combobox', { name: 'Reference interaction set' });
        const map = card.locator('[data-molsysviewer-interface-field="map"]');
        const weights = card.locator('[data-molsysviewer-interface-field="right"]');
        const choose = async () => {
            await reference.waitFor();
            assert.deepEqual(await reference.locator('option').allTextContents(), [
                'This view · interface (contacts) · 4 structures',
                'Tab 2 · Reference · interface (contacts) · 4 structures',
            ]);
            await reference.selectOption({ index: 1 });
            await map.fill('0:0,249:249');
            await weights.fill('2,1,50,100');
        };
        stage = 'reject an outdated query in a sibling tab';
        await choose();
        await run(1, 'FILTER_CHANGED');
        await button('Compare stored interfaces').click();
        await card.getByRole('alert').filter({ hasText: 'Refresh the sets' }).waitFor();
        assert.equal(await button('Download JSON').count(), 0);
        stage = 'verify the downloaded report in the originating kernel';
        await button('Refresh sets').click();
        await reference.waitFor();
        assert.equal(await map.inputValue(), '');
        assert.equal(await weights.inputValue(), '');
        await choose();
        await button('Compare stored interfaces').click();
        const table = card.getByRole('table', { name: 'Interface persistence comparison' });
        await table.waitFor();
        assert.deepEqual(await table.locator('tbody td').allTextContents(), ['0 × 249 · 50%', '0 × 249 · 0%', '-50.00']);
        const pending = page.waitForEvent('download');
        await button('Download JSON').click();
        const file = await pending;
        assert.equal(file.suggestedFilename(), 'comparison.json');
        await file.saveAs(`${output}/comparison.json`);
        await run(2, 'VERIFIED');
        assert.deepEqual(errors, []);
        await writeFile(`${output}/observations.json`, JSON.stringify({
            outcome: 'passed', stale_rejected: true, comparison_verified: true,
        }));
    } else if (config.profile === 'collection-docs') {
        await execute(0);
        await assertOutput(0, 'Dialanine', 0, 22);
        await execute(1);
        await cell(1).getByText('SELECTED', { exact: true }).waitFor();
        await assertOutput(0, 'Pentalanine', 0, 62);
        await execute(2);
        await cell(2).getByText('REJOINED', { exact: true }).waitFor();
        await assertOutput(0, 'Pentalanine', 0, 62);
        await execute(3);
        await cell(3).getByText('RECOVERED', { exact: true }).waitFor();
        await clear(0);
        assert.deepEqual(errors, []);
        await writeFile(`${output}/observations.json`, JSON.stringify({outcome: 'passed', cells: 4}));
    } else if (timed) {
        const limit = 1171167496;
        const draws = [];
        const heap = await page.context().newCDPSession(page);
        await heap.send('Performance.enable');
        const heapBytes = async () => (await heap.send('Performance.getMetrics')).metrics
            .find(row => row.name === 'JSHeapUsedSize').value;
        const inputs = JSON.parse(await readFile(`${output}/baseline-inputs.json`, 'utf8'));
        stage = 'initial tab A';
        await execute(0);
        await assertOutput(0, 'A', 0, 1441);
        const surface = () => page.evaluate(traceStages => {
            const host = document.querySelector('[data-active-view-id]');
            const current = [...host.children].find(node => node.dataset.molsysviewerCollectionCanvas === host.dataset.activeViewId);
            const controller = window.collectionControllers.get(current.querySelector('[data-molsysviewer-canvas-output]'));
            const gl = controller.plugin.canvas3d.webgl.gl;
            const structure = controller.getStructureData();
            const { x, y, z } = structure.models[0].atomicConformation;
            const sites = [0, 5, 15, structure.elementCount - 1].map(i => [x[i], y[i], z[i]]);
            return { viewer: controller.model.get('runtime_viewer_id'), target: window.stagedTarget,
                trace: traceStages ? window.readCollectionClock(controller) : undefined,
                runtime: controller.model.get('runtime_bundle_digest'), bytes: window.stagedBytes,
                sites, camera: controller.getCameraSnapshot(),
                controllers: window.retiredControllers.length,
                renderer: window.collectionRenderer(gl) };
        }, stages);
        const initial = await surface();
        const desktop = visible ? await tabGPU.desktopWitness(page) : undefined;
        const { renderer } = initial;
        const ids = { A: initial.viewer };
        const witnesses = { A: { sites: initial.sites, camera: initial.camera } };
        assert.ok(initial.sites.flat().every(Number.isFinite));
        assert.equal(initial.controllers, 1);
        assert.equal(initial.runtime, inputs.runtime);
        assert.match(renderer, vulkan ? /Vulkan.*NVIDIA.*RTX 2080 Ti/ : gpu ? /NVIDIA.*RTX 2080 Ti/ : /llvmpipe|SwiftShader/i);
        for (let index = 0; index < 30; index++) {
            const name = index % 2 ? 'A' : 'B';
            stage = `cold switch ${index + 1} to ${name}`;
            const started = performance.now();
            await cell(0).getByRole('tab', { name, exact: true }).click();
            try {
                await assertOutput(0, name, 0, 1441);
            } catch (error) {
                if (!tabHealth) console.error('Tab activation failed', await tabGPU.tabSurface(page));
                throw error;
            }
            const sample = await surface();
            const ms = performance.now() - started;
            ids[name] ??= sample.viewer;
            assert.notEqual(ids.A, ids.B);
            assert.equal(sample.runtime, inputs.runtime);
            assert.equal(sample.renderer, renderer);
            assert.equal(sample.viewer, ids[name]);
            assert.equal(sample.target, sample.viewer);
            assert.deepEqual(sample.sites, initial.sites);
            witnesses[name] ??= { sites: sample.sites, camera: sample.camera };
            for (const key of ['position', 'target', 'up']) {
                assert.ok(sample.camera[key].every((x, i) => Math.abs(x - witnesses[name].camera[key][i]) < 1e-5));
            }
            assert.equal(sample.controllers, index + 2, "a cold switch must create a new controller");
            assert.equal(sample.bytes.length, 2);
            const bytes = sample.bytes.reduce((a, b) => a + b, 0);
            draws.push({ name, bytes, ms, controllers: sample.controllers, staged: sample.bytes, trace: sample.trace });
            if (stages) console.log('Cold switch', index + 1, Math.round(ms));
            if (bytes > limit) break;
        }
        const opened = await heapBytes();
        if (stages && process.env.MOLSYSVIEWER_BENCHMARK_ORBIT === '1') {
            stage = 'sustained 181L orbit';
            const { observeSustainedOrbit } = await import('./_jupyter_sustained_orbit.mjs');
            const orbit = await observeSustainedOrbit(page, { viewer: ids.A, sites: witnesses.A.sites });
            await writeFile(`${output}/orbit.json`, JSON.stringify(orbit));
        }
        if (tabHealth) {
            const health = await tabHealth('complete');
            await writeFile(`${output}/tab-health.json`, JSON.stringify(health));
            assert.equal(health.initial.length, 1);
            assert.deepEqual(health.final, health.initial, 'The GPU process restarted');
            assert.equal(health.surface?.active, ids.A);
            assert.equal(health.surface.selected, ids.A);
            assert.equal(health.surface.controllers, 31);
            assert.deepEqual(health.surface.canvases, [{ view: ids.A, controller: ids.A, lost: false }]);
        }
        if (stages) {
            const events = await page.evaluate(() => window.tabContextEvents);
            await writeFile(`${output}/contexts.json`, JSON.stringify(events));
            assert.deepEqual(events.filter(row => (row.active || row.attached) && row.type === 'webglcontextlost'), []);
        }
        stage = 'collection cleanup';
        await clear(0);
        await execute(1);
        await cell(1).getByText('TABS_RELEASED', { exact: true }).waitFor();
        const kernel = JSON.parse(await readFile(`${output}/tab-kernel.json`, 'utf8'));
        for (const delay of [0, 250, 1000, 4000]) {
            if (delay) await new Promise(resolve => setTimeout(resolve, delay));
            await heap.send('HeapProfiler.collectGarbage');
            if (await page.evaluate(() => window.retiredControllers.every(ref => !ref.deref()))) break;
        }
        const retained = await page.evaluate(() => window.retiredControllers.filter(ref => ref.deref()).length);
        const closed = await heapBytes();
        assert.equal(retained, 0, "Controllers retained after tab teardown and GC");
        assert.equal(await page.locator('[data-molsysviewer-canvas-output]').count(), 0);
        assert.deepEqual(errors, []);
        const withinLimit = draws.length === 30 && draws.every(row => row.bytes <= limit && (stages || row.ms <= 7732.12));
        await writeFile(`${output}/observations.json`, JSON.stringify({renderer, limit, draws, kernel, retained, witnesses,
            heap: { opened, closed }, viewport: page.viewportSize(), chrome: browser.version(),
            ...(tabHealth ? { vulkanRoute: route } : {}), desktop,
            outcome: withinLimit ? (stages ? 'diagnostic' : 'passed') : 'budget_exceeded'}));
    } else if (config.profile === 'collection-popups' || mixed) {
        const confirm = async (index, marker) => {
            await cell(index).getByText(marker, { exact: true }).waitFor().catch(async error => {
                const outputs = await cell(index).locator('.jp-OutputArea-output').allInnerTexts();
                throw new Error(`Cell ${index} waiting for ${marker}: ${error.message}\n${outputs.join('\n').slice(-1200)}`);
            });
        };
        const open = async (origin, title) => {
            const button = origin.getByTitle(title, { exact: true });
            await button.waitFor({ timeout: 10000 });
            const [child] = await Promise.all([page.context().waitForEvent('page'), button.click()]);
            child.on('pageerror', error => errors.push(String(error)));
            await child.locator('[data-molsysviewer-popup-target]').waitFor();
            await child.locator('#molsysviewer-loading').waitFor({ state: 'detached' });
            return child;
        };
        const target = (win, title, policy) => win.locator('[data-molsysviewer-popup-target]')
            .filter({ hasText: title }).getByRole('combobox', { name: 'Window target' })
            .locator('option:checked').filter({ hasText: policy }).waitFor({ state: 'attached' });
        const set = (win, policy) => win.getByRole('combobox', { name: 'Window target' }).selectOption(policy);
        const endpoint = win => win.evaluate(() => window.molsysviewer_popup_channel.popupEndpointId);
        stage = 'pin canvas and Studio';
        await execute(0);
        await assertOutput(0, 'A', 0, mixed ? 1441 : 22);
        const source = cell(0).locator('[data-molsysviewer-canvas-output]');
        await source.getByRole('button', { name: 'Show canvas controls' }).focus();
        await page.keyboard.press('Enter');
        const canvas = await open(source, 'Open popup');
        await target(canvas, 'Study · A', 'Pin to view');
        const popout = canvas.getByTitle('Popout panel to external window', { exact: true });
        if (!await popout.isVisible()) {
            await canvas.locator('#molsysviewer-pop').press('n');
        }
        await popout.waitFor();
        if (observer) await observer.dock(canvas);
        await execute(1);
        await confirm(1, 'TOOL');
        const tool = '[data-molsysviewer-addon-workspace-tab="dummy"][aria-current="page"]';
        await canvas.locator(tool).waitFor({ timeout: 6000 });
        const panel = await open(canvas, 'Popout panel to external window');
        await target(panel, 'Study · A', 'Pin to view');
        await panel.locator(tool).waitFor({ timeout: 6000 });
        const old = [await endpoint(canvas), await endpoint(panel)];
        stage = 'switch while both are pinned';
        await cell(0).getByRole('tab', { name: 'B', exact: true }).click();
        await assertOutput(0, 'B', mixed ? 0 : 2, mixed ? 6 : 62);
        await execute(2);
        await confirm(2, 'PINNED');
        await target(canvas, 'Renamed · Active tab B', 'Pin to view');
        await target(panel, 'Renamed · Active tab B', 'Pin to view');
        assert.deepEqual([await endpoint(canvas), await endpoint(panel)], old);
        stage = 'follow canvas only';
        const follow = performance.now();
        await set(canvas, 'follow');
        await target(canvas, 'Study · B', 'Follow active view');
        await canvas.locator('#molsysviewer-loading').waitFor({ state: 'detached' });
        assert.notEqual(await endpoint(canvas), old[0]);
        if (observer) await observer.surface(canvas, 'follow', follow);
        assert.equal(await endpoint(panel), old[1]);
        stage = 'follow both';
        await set(panel, 'follow');
        await target(panel, 'Study · B', 'Follow active view');
        await panel.getByRole('alert').filter({ hasText: 'This tool is unavailable' }).waitFor();
        assert.ok(await panel.locator('#molsysviewer-pop').evaluate(element => element.inert));
        assert.notEqual(await endpoint(panel), old[1]);
        await execute(3);
        await confirm(3, 'FOLLOWED');
        await panel.getByRole('button', { name: 'Try again' }).click();
        await panel.locator('#molsysviewer-loading').waitFor({ state: 'detached' });
        await panel.locator(tool).waitFor({ timeout: 6000 });
        stage = 'pin canvas and follow Studio';
        await set(canvas, 'pin');
        await cell(0).getByRole('tab', { name: 'Renamed', exact: true }).click();
        await assertOutput(0, 'Renamed', 0, mixed ? 1441 : 22);
        await target(canvas, 'B · Active tab Renamed', 'Pin to view');
        await target(panel, 'Study · Renamed', 'Follow active view');
        await panel.locator('#molsysviewer-loading').waitFor({ state: 'detached' });
        stage = mixed ? 'open the independent translation' : 'save both visible cameras and reopen offline';
        await execute(4);
        if (mixed) {
            // Three native switches, a transfer and a scientific result
            // have independent deadlines inside the same kernel cell.
            const started = Date.now();
            for (const marker of ['TRANSLATION_OPENED', 'TRANSLATION_MOVED', 'ORIGINAL_FEATURES_READY', 'TRANSLATION_REJOINED']) {
                stage = `mixed project: ${marker}`;
                await confirm(4, marker);
                console.log(marker, Date.now() - started);
            }
            stage = 'return to the original 181L view';
        }
        await confirm(4, 'RETURNED');
        stage = 'preserve pinned canvas and following tool on cancelled and failed close';
        const host = cell(0).locator('[data-molsysviewer-collection]');
        const dialog = host.getByRole('dialog');
        const before = [await endpoint(canvas), await endpoint(panel)];
        await host.getByRole('tab', { name: 'B', exact: true }).press('Delete');
        await dialog.getByRole('button', { name: 'Save and close' }).waitFor();
        await dialog.getByRole('button', { name: 'Cancel' }).click();
        await host.getByRole('button', { name: 'View actions', exact: true }).click();
        await dialog.getByRole('button', { name: 'Close project…' }).click();
        await dialog.getByRole('textbox', { name: 'New project file' }).fill('../outside.msvp');
        await dialog.getByRole('button', { name: 'Save and close' }).click();
        await dialog.getByText(/Could not save/).waitFor();
        await dialog.getByRole('button', { name: 'Cancel' }).click();
        assert.deepEqual([await endpoint(canvas), await endpoint(panel)], before);
        await target(canvas, 'B · Active tab Renamed', 'Pin to view');
        await target(panel, 'Study · Renamed', 'Follow active view');
        if (mixed) {
            stage = 'pin the trajectory and recover the five-member study';
            await set(canvas, 'follow');
            await execute(5);
            await confirm(5, 'TRAJECTORY');
            await assertOutput(0, 'Trajectory', 2, 62);
            await target(canvas, 'Study · Trajectory', 'Follow active view');
            await canvas.locator('#molsysviewer-loading').waitFor({ state: 'detached' });
            await set(canvas, 'pin');
            await cell(0).getByRole('tab', { name: 'Renamed', exact: true }).click();
            await assertOutput(0, 'Renamed', 0, 1441);
            await execute(6);
            await confirm(6, 'SAVED');
            stage = 'reject stale provider results';
            await execute(7);
            await confirm(7, 'STALE_REJECTED');
            stage = 'close the external canvas first';
            await canvas.close();
            assert.ok(!panel.isClosed());
            const closed = panel.waitForEvent('close');
            stage = 'clear the notebook output and retire its panel';
            await clear(0);
            await closed;
        } else {
            stage = 'remove a background member with both companions pinned';
            await set(canvas, 'follow');
            await target(canvas, 'Study · Renamed', 'Follow active view');
            await canvas.locator('#molsysviewer-loading').waitFor({ state: 'detached' });
            await set(canvas, 'pin');
            await set(panel, 'pin');
            await cell(0).getByRole('tab', { name: 'B', exact: true }).click();
            await assertOutput(0, 'B', 2, 62);
            for (const win of [panel, canvas]) await target(win, 'Renamed · Active tab B', 'Pin to view');
            await host.getByRole('tab', { name: 'Renamed', exact: true }).press('Delete');
            await Promise.all([canvas.waitForEvent('close'), panel.waitForEvent('close'),
                dialog.getByRole('button', { name: 'Discard and close' }).click()]);
            await execute(5);
            await confirm(5, 'DETACHED');
            await cell(0).getByRole('tab', { name: 'Renamed', includeHidden: true }).waitFor({ state: 'detached' });
            await execute(6);
            await confirm(6, 'REATTACHED');
            await assertOutput(0, 'Renamed', 0, 22);
            await clear(0);
        }
        await page.waitForFunction(() => !document.querySelector('[data-molsysviewer-collection]'));
        assert.deepEqual(errors, []);
        await writeFile(`${output}/observations.json`, JSON.stringify({ outcome: 'passed',
            modes: ['pin/pin', 'follow/pin', 'follow/follow', 'pin/follow'], fresh_endpoints: true,
            disabled_provider: true, retried: true, cameras: 2, closed: true,
            ...(mixed ? { members: 5, features: 17, stale_rejected: true } : { detached_pins: 2 }) }));
    } else if (config.profile === 'collection-tabs') {
        const tab = (index, number) => cell(index).getByRole('tab', { name: `Trial (${number})`, exact: true });
        const focused = async (index, number) => {
            const button = tab(index, number);
            assert.ok(await button.evaluate(node => document.activeElement === node), `Focus left tab ${number} in cell ${index}`);
        };
        const camera = async index => cell(index).locator('[data-molsysviewer-canvas-output]').evaluate(node =>
            window.collectionControllers.get(node).getCameraSnapshot().position);
        const checkCell = async (index, text) => {
            await execute(index);
            const error = cell(index).locator('.jp-OutputArea-error');
            await cell(index).getByText(text, { exact: true }).or(error).first().waitFor();
            assert.equal(await error.count(), 0, (await error.allInnerTexts()).join('\n'));
        };
        stage = 'two independent collections with identical titles';
        await execute(0);
        await assertOutput(0, 'Trial (1)', 0, 22);
        await execute(1);
        await assertOutput(1, 'Trial (1)', 1, 62);
        await execute(2);
        await cell(2).getByText('HIDDEN_EDIT', { exact: true }).waitFor();
        const collection = index => cell(index).locator('[data-molsysviewer-collection]').getAttribute('data-molsysviewer-collection');
        const ids = [await collection(0), await collection(1)];
        assert.notEqual(ids[0], ids[1]);
        stage = 'keyboard focus without premature activation';
        await tab(0, 1).focus();
        await page.keyboard.press('ArrowRight');
        await focused(0, 2);
        assert.equal(await tab(0, 1).getAttribute('aria-selected'), 'true');
        await page.keyboard.press('Home');
        await focused(0, 1);
        await page.keyboard.press('ArrowLeft');
        await focused(0, 2);
        await page.keyboard.press('Enter');
        await assertOutput(0, 'Trial (2)', 5, 62);
        await focused(0, 2);
        assert.deepEqual(await camera(0), [0, 0, 45]);
        await assertOutput(1, 'Trial (1)', 1, 62);
        stage = 'forced follower and independent keyboard selection';
        await execute(3);
        await assertOutput(3, 'Trial (2)', 5, 62);
        assert.deepEqual(await camera(0), [0, 0, 45]);
        assert.deepEqual(await camera(3), [0, 0, 45]);
        await tab(1, 1).focus();
        await page.keyboard.press('End');
        await focused(1, 2);
        await page.keyboard.press('Space');
        await assertOutput(1, 'Trial (2)', 0, 22);
        await focused(1, 2);
        await tab(3, 2).focus();
        await page.keyboard.press('Home');
        await page.keyboard.press('Enter');
        await assertOutput(3, 'Trial (1)', 0, 22);
        await assertOutput(0, 'Trial (1)', 0, 22);
        await focused(3, 1);
        await page.keyboard.press('End');
        await page.keyboard.press('Enter');
        await assertOutput(3, 'Trial (2)', 5, 62);
        await assertOutput(0, 'Trial (2)', 5, 62);
        await focused(3, 2);
        assert.deepEqual(await camera(0), [0, 0, 45]);
        assert.deepEqual(await camera(3), [0, 0, 45]);
        await execute(4);
        await cell(4).getByText('INDEPENDENT_SELECTION', { exact: true }).waitFor();
        stage = 'clear all outputs and recover both collections';
        for (const index of [0, 1, 3]) await clear(index);
        await execute(5);
        await assertOutput(5, 'Trial (2)', 5, 62);
        await execute(6);
        await assertOutput(6, 'Trial (2)', 0, 22);
        assert.deepEqual([await collection(5), await collection(6)], ids);
        assert.deepEqual(await camera(5), [0, 0, 45]);
        await execute(7);
        await cell(7).getByText('SAME_OBJECTS', { exact: true }).waitFor();
        stage = 'rename and reorder a tab without changing its identity';
        const host = cell(5).locator('[data-molsysviewer-collection]');
        const control = name => host.getByRole('button', { name, exact: true });
        const named = name => host.getByRole('tab', { name, exact: true });
        const dialog = host.getByRole('dialog');
        const rename = async name => {
            const input = dialog.getByRole('textbox', { name: 'View title' });
            await input.fill(name);
            await input.press('Enter');
            await named(name).waitFor();
        };
        await tab(5, 2).press('F2');
        await rename('First name');
        await named('First name').dblclick();
        await rename('Peptide');
        await named('Peptide').press('Shift+ArrowLeft');
        await host.getByRole('tab').first().filter({ hasText: 'Peptide' }).waitFor();
        assert.ok(await named('Peptide').evaluate(node => node === document.activeElement));
        await assertOutput(5, 'Peptide', 5, 62);
        stage = 'duplicate the molecular view in its own tab';
        await control('View actions').click();
        await control('Duplicate view').click();
        await assertOutput(5, 'Peptide copy', 5, 62);
        await execute(8);
        await cell(8).getByText('INDEPENDENT_COPY', { exact: true }).waitFor();
        await assertOutput(8, null, 5, 62, false);
        stage = 'cancel closure, then detach active and inactive tabs';
        await host.locator('[role=tab][data-unsaved]').filter({ hasText: 'Peptide' }).first().waitFor();
        await control('Close tab').click();
        await dialog.getByText(/Unsaved work/).waitFor();
        assert.match(await dialog.innerText(), /Tab 1 · Peptide · .*movie/);
        assert.match(await dialog.innerText(), /panel drafts/);
        await page.keyboard.press('Escape');
        await dialog.waitFor({ state: 'hidden' });
        assert.ok(await control('Close tab').evaluate(node => node === document.activeElement));
        await assertOutput(5, 'Peptide copy', 5, 62);
        stage = 'do not overwrite a prior file, then save all members before detaching';
        await named('Peptide copy').press('Delete');
        const field = dialog.getByRole('textbox', { name: 'New project file' });
        await field.fill('earlier.msvp');
        await control('Save and close').click();
        await dialog.getByText(/File already exists/).waitFor();
        await control('Review again').click();
        await field.fill('reviewed.msvp');
        await control('Save and close').click();
        await assertOutput(5, 'Trial', 0, 22);
        await named('Peptide').press('Delete');
        await control('Discard and close').click();
        await named('Peptide').waitFor({ state: 'detached' });
        assert.equal(await host.getByRole('tab').count(), 0);
        stage = 'create a new view from the single-view layout';
        await control('New view').click();
        await host.getByRole('tab', { name: 'Untitled', selected: true }).waitFor();
        await execute(9);
        await cell(9).getByText('TAB_ACTIONS', { exact: true }).waitFor();
        await assertOutput(8, null, 5, 62, false);
        stage = 'close the last tab and draw a fresh welcome view';
        await named('Trial').press('Delete');
        await control('Discard and close').click();
        await named('Trial').waitFor({ state: 'detached' });
        const empty = await host.locator('[data-active-view-id]').getAttribute('data-active-view-id');
        await control('Close tab').click();
        await control('Discard and close').click();
        await host.locator(`[data-active-view-id]:not([data-active-view-id="${empty}"])`).waitFor();
        await execute(10);
        await cell(10).getByText('FRESH_WELCOME', { exact: true }).waitFor();
        stage = 'close the collection without closing independent references';
        await control('View actions').click();
        await control('Close project…').click();
        await control('Discard and close').click();
        await execute(11);
        await cell(11).getByText('PROJECT_CLOSED', { exact: true }).waitFor();
        await assertOutput(6, 'Trial (2)', 0, 22);
        await assertOutput(8, null, 5, 62, false);
        stage = 'interrupt real captures with hidden Movie, frame, provider changes and cancellation';
        await checkCell(12, 'INTERRUPTIONS');
        stage = 'preserve and restore an absent provider';
        const marker = cell(6).getByRole('tab', { name: 'Labels', exact: true });
        await marker.waitFor();
        await cell(6).locator('[role=tab]:not([data-unsaved])').filter({ hasText: 'Labels' }).waitFor();
        await checkCell(13, 'PROVIDER_RECOVERED');
        stage = 'indicate an edit made through an add-on without a View history event';
        await cell(6).locator('[role=tab][data-unsaved][aria-description$="providers"]').filter({ hasText: 'Labels' }).waitFor();
        stage = 'remove the renderer while its capture is waiting for a draw';
        const live = cell(6).locator('[data-molsysviewer-canvas-output]');
        await live.evaluate(node => {
            const c = window.collectionControllers.get(node);
            const prepare = c.prepareMovingVisualCapture.bind(c);
            c.prepareMovingVisualCapture = () => {
                prepare();
                c.plugin.canvas3d.pause(true);
                window.closeCapturePending = true;
            };
        });
        await checkCell(14, 'CAPTURE_PENDING');
        await page.waitForFunction(() => window.closeCapturePending);
        await clear(6);
        await checkCell(15, 'RENDERER_LOST');
        assert.equal(await page.locator('.jp-OutputArea-error').count(), 0);
        assert.deepEqual(errors, []);
        await writeFile(`${output}/observations.json`, JSON.stringify({ outcome: 'passed', collections: 2,
            keyboard: true, follower: true, redisplayed: true, frames: [5, 0], duplicate_titles: true,
            tab_actions: true, reviewed_close: true, interrupted_captures: 5, restored_provider: true }));
    } else if (config.profile === 'collection-lifetime') {
        stage = '30 open, switch and clear cycles';
        await execute(0);
        await page.waitForFunction(() => document.querySelector('.jp-OutputArea-error')
            || [...document.querySelectorAll('.jp-OutputArea-output')].some(node => node.textContent.trim() === 'COLLECTION_LIFETIME_DONE'),
            undefined, { timeout: 330000 });
        assert.equal(await page.locator('.jp-OutputArea-error').count(), 0);
        const heap = await page.context().newCDPSession(page);
        const retained = [];
        for (const delay of [0, 250, 1000, 4000]) {
            if (delay) await new Promise(resolve => setTimeout(resolve, delay));
            await heap.send('HeapProfiler.collectGarbage');
            retained.push(await page.evaluate(() => window.retiredControllers.filter(ref => ref.deref()).length));
            if (!retained.at(-1)) break;
        }
        assert.equal(await page.evaluate(() => window.retiredControllers.length), 60);
        assert.deepEqual(await page.evaluate(() => window.drawnRadii), Array(30).fill([7, 8]));
        const gpuEvidence = {};
        if (gpuLifetime) {
            const renderers = await page.evaluate(() => window.lifetimeRenderers);
            assert.equal(renderers.length, 60);
            assert.equal(new Set(renderers).size, 1);
            assert.match(renderers[0], /Vulkan.*NVIDIA.*RTX 2080 Ti/);
            gpuEvidence.renderer = renderers[0];
            gpuEvidence.draws = renderers.length;
        }
        assert.equal(retained.at(-1), 0, `Live controllers after GC: ${retained}`);
        assert.equal(await page.locator('[data-molsysviewer-canvas-output]').count(), 0);
        assert.deepEqual(errors, []);
        await writeFile(`${output}/observations.json`, JSON.stringify({ outcome: 'passed', cycles: 30,
            controllers: 60, remaining_canvases: 0, retained, ...gpuEvidence }));
    } else {
    stage = 'implicit collection';
    await execute(0);
    await assertOutput(0, 'Dialanine', 0, 22);
    stage = 'pinned view and follower';
    await execute(1);
    await assertOutput(1, 'Dialanine', 0, 22, false);
    await execute(2);
    await assertOutput(2, 'Dialanine', 0, 22);
    stage = 'awaited activation';
    await execute(3);
    await cell(3).getByText('PENTALANINE_DRAW_CONFIRMED', { exact: true }).waitFor();
    await assertOutput(0, 'Pentalanine', 2, 62);
    await assertOutput(2, 'Pentalanine', 2, 62);
    await assertOutput(1, 'Dialanine', 0, 22, false);
    stage = 'activation by the second collection output';
    await cell(2).getByRole('tab', { name: 'Dialanine', exact: true }).click();
    await assertOutput(2, 'Dialanine', 0, 22);
    await assertOutput(0, 'Dialanine', 0, 22);
    await execute(4);
    await cell(4).getByText('DIALANINE_TAB_CONFIRMED', { exact: true }).waitFor();
    stage = 'clear and redisplay';
    await clear(0);
    await clear(2);
    await execute(5);
    await assertOutput(5, 'Dialanine', 0, 22);
    stage = 'transfer into another live collection';
    await execute(6);
    await assertOutput(6, null, 1, 62);
    await execute(7);
    await cell(7).getByText('TRANSFER_DRAW_CONFIRMED', { exact: true }).waitFor().catch(async error => {
        const failure = await cell(7).locator('.jp-OutputArea-output').innerText({ timeout: 1000 }).catch(() => '');
        throw new Error(failure.slice(-600) || error.message);
    });
    await assertOutput(6, 'Pentalanine', 2, 62);
    await assertOutput(5, null, 0, 22);
    assert.equal(await cell(5).getByRole('tab').count(), 0);
    stage = 'pinned duplicate of the selected view';
    await execute(8);
    await assertOutput(8, 'Pentalanine', 2, 62, false);
    stage = 'cancel during a paused native draw';
    await page.evaluate(() => { window.holdNextDraw = true; });
    await execute(9);
    await page.waitForFunction(() => window.drawing === true);
    await execute(10);
    await cell(10).getByText('CANCELLED', { exact: true }).waitFor();
    await page.waitForFunction(() => window.drawAborted === true);
    await assertOutput(6, 'Pentalanine', 2, 62);
    stage = 'immediate capture after awaiting the already selected tab';
    await execute(11);
    await cell(11).getByText('CAPTURE_CONFIRMED', { exact: true }).waitFor();
    assert.deepEqual(await page.evaluate(() => window.captures), [6]);
    const losses = ['before', 'drawn', 'waiting'];
    const original = await cell(6).locator('[data-active-view-id]').getAttribute('data-active-view-id');
    for (const loss of losses) {
        stage = 'reject lost tab canvas ' + loss;
        await page.evaluate(value => { window.loseNextCanvas = value; window.contextLost = null; }, loss);
        await run(12, 'RESTORE_REJECTED');
        assert.equal(await page.evaluate(() => window.contextLost), loss);
        await assertOutput(6, 'Pentalanine', 2, 62);
        const viewport = cell(6).locator('[data-active-view-id]');
        assert.equal(await viewport.getAttribute('data-active-view-id'), original);
        assert.equal(await viewport.locator('[data-molsysviewer-collection-canvas]').count(), 1);
        assert.ok(await viewport.locator('[data-molsysviewer-canvas-output]').evaluate(node =>
            !window.collectionControllers.get(node).plugin.canvas3d.webgl.gl.isContextLost()));
    }
    stage = 'retry with updated frame and camera';
    await execute(13);
    await cell(13).getByText('RESTORE_CONFIRMED', { exact: true }).waitFor();
    await assertOutput(6, 'Reference', 5, 62);
    const camera = await cell(6).locator('[data-molsysviewer-canvas-output]').evaluate(node =>
        window.collectionControllers.get(node).getCameraSnapshot());
    assert.deepEqual(camera.position, [0, 0, 45]);
    await assertOutput(8, 'Pentalanine', 2, 62, false);
    stage = 'release all three rejected collection canvases';
    const inspector = await page.context().newCDPSession(page);
    let remaining;
    try {
        for (const delay of [0, 250, 1000, 4000]) {
            if (delay) await page.waitForTimeout(delay);
            await inspector.send('HeapProfiler.collectGarbage');
            remaining = await page.evaluate(() => window.failedMounts.map(row =>
                Object.keys(row).filter(key => row[key].deref())));
            if (remaining.every(fields => !fields.length)) break;
        }
    } finally {
        await inspector.detach();
    }
    assert.deepEqual(remaining, [[], [], []]);
    stage = 'one active playback clock for the pinned and collection outputs';
    await execute(14);
    await cell(14).getByText('PLAYING', { exact: true }).waitFor();
    await page.waitForFunction(() => {
        const cells = document.querySelectorAll('.jp-NotebookPanel .jp-Cell');
        const pair = [6, 8].map(index => window.collectionControllers.get(
            cells[index].querySelector('[data-molsysviewer-canvas-output]')));
        return pair.every(c => c?.trajectory.getTrajectoryState().isPlaying)
            && pair.filter(c => !!c.trajectory.playbackTimer).length === 1
            && pair[0].trajectory.getTrajectoryState().currentFrame > 0
            && pair[0].trajectory.getTrajectoryState().currentFrame === pair[1].trajectory.getTrajectoryState().currentFrame;
    });
    const pinned = cell(8).locator('[data-molsysviewer-canvas-output]');
    const currentFrame = () => pinned.evaluate(node => window.collectionControllers.get(node).trajectory.getTrajectoryState().currentFrame);
    await execute(15);
    await cell(15).getByText('PINNED_PLAYBACK', { exact: true }).waitFor();
    const before = await currentFrame();
    await page.waitForFunction(({ node, before }) =>
        window.collectionControllers.get(node).trajectory.getTrajectoryState().currentFrame !== before,
        { node: await pinned.elementHandle(), before });
    await execute(16);
    await cell(16).getByText('STOPPED', { exact: true }).waitFor();
    await page.waitForFunction(node => !window.collectionControllers.get(node).trajectory.getTrajectoryState().isPlaying,
        await pinned.elementHandle());
    if (observer) {
        stage = 'release the pinned and collection outputs';
        for (const index of [1, 5, 6, 8]) await clear(index);
        await execute(17);
        await cell(17).getByText('OUTPUTS_RELEASED', { exact: true }).waitFor();
        await page.waitForFunction(() => !window.liveSurfaces().length);
    }
    assert.equal(await page.locator('.jp-OutputArea-error').count(), 0);
    assert.deepEqual(errors, []);
    await writeFile(`${output}/observations.json`, JSON.stringify({ outcome: 'passed', frames: [0, 2, 0],
        pinned: true, follower: true, redisplayed: true, transferred: true, cancelled: true, capture_cells: [6],
        failed_restore: true, losses, remaining, retried_frame: 5, playback_clocks: 1 }));
    }
    if (observer) await observer.finish();
} catch (error) {
    if (tabHealth) {
        const diagnostic = await tabHealth(stage);
        await writeFile(`${output}/tab-failure.json`, JSON.stringify(diagnostic));
        console.error('Tab check failed', diagnostic);
    }
    console.error(stage, error, errors);
    process.exitCode = 1;
} finally {
    await browser?.close();
}
