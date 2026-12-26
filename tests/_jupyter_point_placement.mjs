/** Exercise native pointer drag, explicit confirmation and canvas lifetime. */
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFile, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';

const settings = process.env.MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS;
const config = JSON.parse(await readFile(settings, 'utf8'));
const output = dirname(settings);
const { chromium } = createRequire(`${config.viewer_root}/molsysviewer/js/package.json`)('playwright');
const overlay = name => name.getByRole('region', { name: 'Place a point on the work plane' });

async function drag(canvas, surface, x = 0.42) {
    const root = overlay(canvas);
    const confirm = root.getByRole('button', { name: 'Confirm point' });
    const ghost = root.locator('[data-molsysviewer-placement-ghost]');
    await root.scrollIntoViewIfNeeded();
    const bounds = await root.boundingBox();
    assert.ok(bounds);
    const start = { x: bounds.x + bounds.width * x, y: bounds.y + bounds.height * 0.48 };
    assert.ok(await root.evaluate((element, point) => document.elementFromPoint(point.x, point.y) === element, start),
        'The pointer must reach the placement surface.');
    assert.equal(await confirm.isEnabled(), false);
    await surface.mouse.move(start.x, start.y);
    await ghost.waitFor({ state: 'visible' }).catch(async error => {
        const status = await root.locator('[data-molsysviewer-placement-position]').innerText();
        throw new Error(`Placement preview is missing: ${status}`, { cause: error });
    });
    const from = await ghost.boundingBox();
    await surface.mouse.down();
    await surface.mouse.move(start.x + 50, start.y + 17, { steps: 5 });
    assert.equal(await confirm.isEnabled(), false);
    await surface.mouse.up();
    await root.getByRole('button', { name: 'Confirm point' }).and(root.locator('button:enabled')).waitFor();
    const to = await ghost.boundingBox();
    assert.ok(from && to && Math.abs(to.x - from.x) > 40);
    await confirm.click();
    await root.waitFor({ state: 'detached' });
}

let browser, stage = 'point placement launch';
const errors = [];
try {
    browser = await chromium.launch({ headless: true, executablePath: process.env.PW_CHROMIUM_BIN || undefined,
        args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
    const page = await browser.newPage({ viewport: { width: 1480, height: 1100 } });
    page.setDefaultTimeout(30000);
    page.on('pageerror', error => errors.push(String(error)));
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
        // The cell can scroll out of the notebook's virtualized DOM during a switch.
        const status = await page.waitForFunction(text => {
            const cells = window.jupyterapp.shell.currentWidget.content.widgets;
            for (const cell of cells) {
                for (const item of cell.model.outputs?.toJSON() ?? []) {
                    if (item.output_type === 'error') return { failure: item.ename, details: item.traceback.slice(-3) };
                    if (item.output_type === 'stream' && String(item.text).trim() === text) return { found: true };
                }
            }
        }, text);
        const result = await status.jsonValue();
        if (result.failure) throw new Error(`${text}: ${result.failure} ${result.details.join(' ').slice(-1500)}`);
    };

    if (config.profile === 'point-placement-tabs') {
        stage = 'point placement tabs';
        const active = async name => {
            await cell(0).getByRole('tab', { name, exact: true, selected: true }).waitFor();
            const canvas = cell(0).locator('[data-molsysviewer-canvas-output]:visible');
            await canvas.locator('canvas').first().waitFor();
            await canvas.getByRole('button', { name: 'Show canvas controls' }).waitFor({ state: 'attached' });
            return canvas;
        };
        await execute(0);
        await marker('PLACEMENT_TABS');
        const source = await active('A');
        await execute(1);
        await marker('PLACEMENT_ARMED');
        await overlay(source).waitFor();
        stage = 'point placement switch';
        await cell(0).getByRole('tab', { name: 'B', exact: true }).click();
        const target = await active('B');
        assert.equal(await overlay(target).count(), 0);
        await execute(2);
        await marker('PLACEMENT_SWITCHED');
        stage = 'point placement confirm';
        await drag(target, page, 0.3);
        await execute(3);
        await marker('PLACEMENT_COMMITTED');
        await cell(0).getByRole('tab', { name: 'A', exact: true }).click();
        assert.equal(await overlay(await active('A')).count(), 0);
        await execute(4);
        await marker('PLACEMENT_DONE');
        assert.deepEqual(errors, []);
        const receipt = JSON.parse(await readFile(`${output}/placement-kernel.json`, 'utf8'));
        assert.deepEqual(receipt, { revisions: [0, 1], commits: 1 });
        await writeFile(`${output}/observations.json`, JSON.stringify({ outcome: 'passed', point_placement_cases: 3 }));
    } else {
        stage = 'point placement empty';
        await execute(0);
        const source = cell(0).locator('[data-molsysviewer-canvas-output]').first();
        await source.locator('canvas').first().waitFor({ state: 'visible' });
        await source.getByRole('button', { name: 'Show canvas controls' }).waitFor({ state: 'attached' });
        await execute(1);
        await drag(source, page);
        stage = 'point placement cancel';
        await execute(2);
        const armed = overlay(source);
        await armed.waitFor();
        await armed.press('Escape');
        await armed.waitFor({ state: 'detached' });

        stage = 'point placement loaded popup';
        await execute(3);
        await marker('PLACEMENT_LOADED');
        await source.getByRole('button', { name: 'Show canvas controls' }).focus();
        await page.keyboard.press('Enter');
        const opened = page.waitForEvent('popup');
        await source.getByTitle('Open popup', { exact: true }).click();
        const popup = await opened;
        popup.on('pageerror', error => errors.push(String(error)));
        await popup.locator('#molsysviewer-loading').waitFor({ state: 'detached' });
        await execute(4);
        await popup.bringToFront();
        await drag(popup, popup);

        stage = 'point placement close popup';
        await execute(5);
        await overlay(popup).waitFor();
        await popup.close();
        // Wait for the popup manager's normal closed-window detector to retire
        // the endpoint before the kernel checks its released draft.
        const popupControl = source.getByTitle('Open popup', { exact: true });
        await source.getByRole('button', { name: 'Show canvas controls' }).focus();
        await page.keyboard.press('Enter');
        await popupControl.waitFor();
        await execute(6);
        await overlay(source).waitFor();
        stage = 'point placement clear output';
        // Clear the actual notebook output through its model, which runs anywidget's
        // renderer cleanup while keeping the View and kernel alive.
        await page.evaluate(() => window.jupyterapp.shell.currentWidget.content.widgets[0].model.outputs.clear());
        await overlay(source).waitFor({ state: 'detached' });
        stage = 'point placement kernel';
        await execute(7);
        await marker('PLACEMENT_DONE');
        assert.deepEqual(errors, []);
        const receipt = JSON.parse(await readFile(`${output}/placement-kernel.json`, 'utf8'));
        assert.deepEqual(receipt, { confirmed: 2, structures: [null, 2] });
        await writeFile(`${output}/observations.json`, JSON.stringify({ outcome: 'passed', point_placement_cases: 5 }));
    }
} catch (error) {
    await writeFile(`${output}/observations.json`, JSON.stringify({ outcome: 'failed', stage, error_type: error.name,
        error: String(error), stack: error.stack, errors }));
    process.exitCode = 1;
} finally {
    await browser?.close();
}
