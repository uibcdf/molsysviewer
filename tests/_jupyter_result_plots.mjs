/** Actual notebook receiving for a floating card and its independent Views. */
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFile, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';

const settings = process.env.MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS;
const config = JSON.parse(await readFile(settings, 'utf8'));
const output = dirname(settings);
const { chromium } = createRequire(`${config.viewer_root}/molsysviewer/js/package.json`)('playwright');
let browser, stage = 'result plot launch';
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
        await page.waitForFunction(text => document.querySelector('.jp-OutputArea-error')
            || [...document.querySelectorAll('.jp-OutputArea-output')].some(node => node.textContent.trim() === text), text);
        assert.equal(await page.locator('.jp-OutputArea-error').count(), 0, 'Notebook cell reported a Python error');
        await page.getByText(text, { exact: true }).waitFor();
    };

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
} catch (error) {
    await writeFile(`${output}/observations.json`, JSON.stringify({ outcome: 'failed', stage,
        error_type: error.name, error: String(error), stack: error.stack, errors }));
    process.exitCode = 1;
} finally {
    await browser?.close();
}
