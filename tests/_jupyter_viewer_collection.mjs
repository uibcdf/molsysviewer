import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFile, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';

const settings = process.env.MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS;
const config = JSON.parse(await readFile(settings, 'utf8'));
const output = dirname(settings);
const { chromium } = createRequire(`${config.viewer_root}/molsysviewer/js/package.json`)('playwright');
const errors = [];
let browser, stage = 'launch';
try {
    browser = await chromium.launch({ headless: true, executablePath: process.env.PW_CHROMIUM_BIN || undefined,
        args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
    const page = await browser.newPage({ viewport: { width: 1440, height: 1050 } });
    page.setDefaultTimeout(35000);
    page.on('pageerror', error => errors.push(String(error)));
    await page.addInitScript(() => {
        let runtime;
        window.collectionControllers = new WeakMap();
        Object.defineProperty(window, '__molsysviewer_anywidget_runtime__', {
            configurable: true, get: () => runtime, set(value) {
                runtime = value;
                const Controller = value?.module?.MolSysViewerController;
                if (!Controller) return;
                const create = Controller.create;
                Controller.create = async function (...args) {
                    const controller = await create.apply(this, args);
                    const canvas = controller.canvasHost.closest('[data-molsysviewer-canvas-output]');
                    if (canvas) window.collectionControllers.set(canvas, controller);
                    return controller;
                };
            },
        });
    });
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
    };
    const clear = async index => {
        await cell(index).locator('.cm-content').click();
        await page.keyboard.press('Control+a');
        await page.keyboard.insertText('print("cleared")');
        await execute(index);
        await cell(index).getByText('cleared', { exact: true }).waitFor();
        await cell(index).locator('[data-molsysviewer-collection]').waitFor({ state: 'detached' });
    };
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
    await cell(7).getByText('TRANSFER_DRAW_CONFIRMED', { exact: true }).waitFor();
    await assertOutput(6, 'Pentalanine', 2, 62);
    await assertOutput(5, null, 0, 22);
    assert.equal(await cell(5).getByRole('tab').count(), 0);
    assert.equal(await page.locator('.jp-OutputArea-error').count(), 0);
    assert.deepEqual(errors, []);
    await writeFile(`${output}/observations.json`, JSON.stringify({ outcome: 'passed', frames: [0, 2, 0],
        pinned: true, follower: true, redisplayed: true, transferred: true }));
} catch (error) {
    console.error(stage, error, errors);
    process.exitCode = 1;
} finally {
    await browser?.close();
}
