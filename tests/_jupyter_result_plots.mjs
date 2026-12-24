/** Actual notebook receiving for a floating card and its independent Views. */
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFile, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';

const settings = process.env.MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS;
const config = JSON.parse(await readFile(settings, 'utf8'));
const output = dirname(settings);
const { chromium } = createRequire(`${config.viewer_root}/molsysviewer/js/package.json`)('playwright');
const routing = config.profile === 'result-plot-routing';
let browser, stage = 'result plot launch';
const errors = [];
try {
    browser = await chromium.launch({ headless: true, executablePath: process.env.PW_CHROMIUM_BIN || undefined,
        args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
    const page = await browser.newPage({ viewport: { width: 1480, height: 1100 } });
    page.setDefaultTimeout(30000);
    page.on('pageerror', error => errors.push(String(error)));
    if (routing) await page.addInitScript(() => {
        const wrapped = new WeakSet();
        const managers = new WeakSet();
        window.resultPlotControllers = new WeakMap();
        let runtime;
        function interceptClose(model) {
            if (wrapped.has(model)) return;
            wrapped.add(model);
            const send = model.send.bind(model);
            model.send = (message, ...args) => {
                if (message.type === 'close' && window.holdResultClose) {
                    window.holdResultClose = false;
                    window.releaseResultClose = () => send(message, ...args);
                } else send(message, ...args);
            };
        }
        Object.defineProperty(window, '__molsysviewer_anywidget_runtime__', {
            configurable: true, get: () => runtime, set(value) {
                runtime = value;
                const entry = value?.module?.presentationSurface;
                if (!entry) return;
                const Controller = value.module.MolSysViewerController;
                const create = Controller.create;
                Controller.create = async function(...args) {
                    const controller = await create.apply(this, args);
                    const canvas = controller.canvasHost.closest('[data-molsysviewer-canvas-output]');
                    if (canvas) window.resultPlotControllers.set(canvas, controller);
                    return controller;
                };
                const collection = value.module.collectionSurface;
                value.module = { ...value.module, presentationSurface: { ...entry, render(context) {
                    interceptClose(context.model);
                    return entry.render(context);
                } }, collectionSurface: { ...collection, render(context) {
                    const manager = context.model.widget_manager;
                    if (!managers.has(manager)) {
                        managers.add(manager);
                        const load = manager.get_model.bind(manager);
                        manager.get_model = async (...args) => {
                            const model = await load(...args);
                            if (model.get('runtime_entrypoint') === 'presentationSurface') interceptClose(model);
                            return model;
                        };
                    }
                    return collection.render(context);
                } } };
            },
        });
    });
    await page.goto(`http://127.0.0.1:${config.port}/lab/tree/capture.ipynb?token=${config.token}`, { waitUntil: 'domcontentloaded' });
    const cell = index => page.locator('.jp-NotebookPanel:visible .jp-Cell').nth(index);
    await cell(0).filter({ hasText: 'import molsysviewer as msv' }).waitFor();
    const no = page.getByRole('button', { name: 'No', exact: true });
    if (await no.isVisible()) await no.click();
    const execute = async index => {
        await page.getByText(/MolSysViewer capture receiving\s*\|\s*Idle/).waitFor();
        await cell(index).locator('.cm-content').click();
        await page.getByRole('button', { name: /Run this cell and advance/ }).click();
    };
    const marker = async text => {
        await page.waitForFunction(text => document.querySelector('.jp-OutputArea-error')
            || [...document.querySelectorAll('.jp-OutputArea-output')].some(node => node.textContent.trim() === text), text);
        assert.equal(await page.locator('.jp-OutputArea-error').count(), 0, 'Notebook cell reported a Python error');
        await page.getByText(text, { exact: true }).waitFor();
    };

    async function exerciseRouting() {
        const results = index => cell(index).locator('[data-molsysviewer-result]');
        const result = (index, key) => results(index).filter({ hasText: `saved-q/${key}` });
        const point = (index, pose) => cell(index).getByRole('button', { name: `Saved pose ${pose} · Score 0.75` });
        const counts = async key => Promise.all([0, 1, 2].map(index => result(index, key).count()));
        const resultCells = [];
        const visit = async (index, pose) => {
            const key = pose.toLowerCase();
            await point(index, pose).click();
            const expected = [0, 0, 0];
            expected[index] = 1;
            await page.waitForFunction(({ key, index }) => {
                const cells = [...document.querySelectorAll('.jp-NotebookPanel .jp-Cell')];
                return cells.some((cell, cellIndex) =>
                    cellIndex === index && [...cell.querySelectorAll('[data-molsysviewer-result]')].some(
                        result => result.textContent.includes(`saved-q/${key}`) && result.querySelector('canvas'),
                    ));
            }, { key, index }, { timeout: 20000 }).catch(async error => {
                const statuses = await page.getByRole('region', { name: 'Saved result scores' })
                    .getByRole('status').allTextContents();
                throw new Error(`Result ${key} in cell ${index}. Counts ${JSON.stringify(await counts(key))}. Statuses ${JSON.stringify(statuses)}`,
                    { cause: error });
            });
            await cell(index).getByRole('region', { name: 'Saved result scores' }).getByRole('status')
                .getByText(`Opened saved-q/${key}`, { exact: true }).waitFor();
            assert.deepEqual(await counts(key), expected);
            resultCells.push(index);
        };
        const clear = async index => {
            await cell(index).locator('.cm-content').click();
            await page.keyboard.press('Control+a');
            await page.keyboard.insertText('print("cleared")');
            await execute(index);
            await cell(index).getByText('cleared', { exact: true }).waitFor();
            await cell(index).locator('[data-molsysviewer-presentation-surface]').waitFor({ state: 'detached' });
        };

        stage = 'first output';
        await execute(0);
        await point(0, 'A').waitFor();
        assert.equal(await cell(0).locator('[data-molsysviewer-presentation-surface]').count(), 1);
        await visit(0, 'A');
        stage = 'first output with a second mount of the same model';
        await execute(1);
        await point(1, 'B').waitFor();
        await visit(0, 'B');
        stage = 'first output after removing the second';
        await clear(1);
        await visit(0, 'A');
        stage = 'transfer with a delayed close';
        await page.evaluate(() => { window.holdResultClose = true; });
        await result(0, 'a').getByRole('button', { name: 'Close view', exact: true }).click();
        await page.waitForFunction(() => !!window.releaseResultClose);
        await execute(2);
        await point(2, 'A').waitFor();
        await visit(2, 'A');
        const deliverClose = () => page.evaluate(() => {
            const close = window.releaseResultClose;
            delete window.releaseResultClose;
            close();
        });
        await deliverClose();
        stage = 'second output after removing the first';
        await clear(0);
        await visit(2, 'B');
        await result(2, 'a').locator('canvas').waitFor();
        stage = 'delayed close from an actual result window';
        const handle = await result(2, 'a').getAttribute('data-molsysviewer-result');
        const source = cell(2).locator('[data-molsysviewer-canvas-output]').first();
        await source.evaluate((element, handle) => {
            // Use a real click so opening the window follows the browser's popup policy.
            const button = document.createElement('button');
            button.textContent = 'Test result in a window';
            button.onclick = async () => {
                try {
                    const controller = window.resultPlotControllers.get(element);
                    await controller.presentResult(handle, 'window');
                    button.dataset.resultWindowReady = 'true';
                } catch (error) {
                    button.textContent = String(error);
                }
            };
            element.prepend(button);
        }, handle);
        const popupEvent = page.waitForEvent('popup');
        await source.getByRole('button', { name: 'Test result in a window' }).click();
        const popup = await popupEvent;
        popup.on('pageerror', error => errors.push(String(error)));
        await source.locator('[data-result-window-ready]').waitFor();
        await popup.locator('canvas').first().waitFor();
        await page.evaluate(() => { window.holdResultClose = true; });
        await popup.close();
        await page.waitForFunction(() => !!window.releaseResultClose);
        await visit(2, 'A');
        assert.equal(await result(2, 'a').getAttribute('data-molsysviewer-result'), handle);
        await deliverClose();
        await execute(3);
        await marker('MOVED_RESULT_STILL_OPEN');
        await result(2, 'a').getByRole('button', { name: 'Close view', exact: true }).click();
        await result(2, 'a').waitFor({ state: 'detached' });
        await execute(4);
        await marker('RESULT_PLOT_DONE');
        stage = 'show after clearing the last source output';
        await clear(2);
        await execute(5);
        await point(5, 'A').waitFor();
        assert.deepEqual(errors, []);
        await writeFile(`${output}/observations.json`, JSON.stringify({
            outcome: 'passed', result_cells: resultCells, stale_close_ignored: true,
            stale_window_close_ignored: true, redisplayed: true, unexpected_page_errors: 0,
        }));
    }

    async function exerciseScores() {
    stage = 'result plot pointer';
    await execute(0);
    const card = cell(0).getByRole('region', { name: 'Saved result scores' });
    const first = card.getByRole('button', { name: 'Saved pose A · Score 0.75' });
    await first.click();
    await page.locator('[data-molsysviewer-result]').filter({ hasText: 'saved-q/a' }).locator('canvas').waitFor();

    stage = 'result plot keyboard';
    await first.focus();
    await first.press('ArrowRight');
    const second = card.getByRole('button', { name: 'Saved pose B · Score 0.75' });
    assert.equal(await second.evaluate(button => document.activeElement === button), true);
    await page.keyboard.press('Enter');
    await page.locator('[data-molsysviewer-result]').filter({ hasText: 'saved-q/b' }).locator('canvas').waitFor();

    stage = 'result plot canvas popup';
    const source = cell(0).locator('[data-molsysviewer-canvas-output]').first();
    await source.getByRole('button', { name: 'Show canvas controls' }).focus();
    await page.keyboard.press('Enter');
    const opened = page.waitForEvent('popup');
    await source.getByTitle('Open popup', { exact: true }).click();
    const popup = await opened;
    popup.on('pageerror', error => errors.push(String(error)));
    const popupCard = popup.getByRole('region', { name: 'Saved result scores' });
    const unavailable = popupCard.getByRole('button', { name: 'Unavailable pose · Score 0' });
    await unavailable.click();
    await popupCard.getByRole('status').getByText('Score 0.0 is verified. No evaluated coordinates are available.').waitFor();
    assert.doesNotMatch(await card.getByRole('status').innerText(), /No evaluated coordinates/);
    assert.equal(await page.locator('[data-molsysviewer-result]').count(), 2);
    await popup.close();

    stage = 'result plot replacement and close';
    const retired = await first.elementHandle();
    await execute(1);
    await marker('RESULT_PLOT_REPLACED');
    const refreshed = cell(0).getByRole('region', { name: 'Refreshed result scores' });
    await refreshed.waitFor();
    await retired.evaluate(button => button.click());
    await retired.dispose();
    await refreshed.getByRole('button', { name: 'Close', exact: true }).click();
    await refreshed.waitFor({ state: 'detached' });
    await execute(2);
    await marker('RESULT_PLOT_DONE');
    assert.deepEqual(errors, []);
    const { keys } = JSON.parse(await readFile(`${output}/result-plot-kernel.json`, 'utf8'));
    await writeFile(`${output}/observations.json`, JSON.stringify({
        outcome: 'passed', keys, result_plot_activations: keys.length, unexpected_page_errors: 0,
    }));
    }
    await (routing ? exerciseRouting() : exerciseScores());
} catch (error) {
    await writeFile(`${output}/observations.json`, JSON.stringify({ outcome: 'failed', stage,
        error_type: error.name, error: String(error), stack: error.stack, errors }));
    process.exitCode = 1;
} finally {
    await browser?.close();
}
