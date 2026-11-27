/** Receive native glyph picks through the actual notebook and canvas popup. */
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFile, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';

const settings = process.env.MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS;
const config = JSON.parse(await readFile(settings, 'utf8'));
const output = dirname(settings);
const { chromium } = createRequire(`${config.viewer_root}/molsysviewer/js/package.json`)('playwright');

function observeControllers() {
    function observe(module) {
        const Controller = module.MolSysViewerController;
        const create = Controller.create;
        Controller.create = async function (...args) {
            const controller = await create.apply(this, args);
            const canvas = controller.plugin.canvas3dContext.canvas;
            const owner = canvas.ownerDocument.defaultView;
            owner.__siteController = controller;
            owner.__siteRawClicks = [];
            controller.plugin.behaviors.interaction.click.subscribe(event => {
                const hit = event.current?.loci;
                owner.__siteRawClicks.push({ kind: hit?.kind, point: event.page, shift: event.modifiers?.shift });
            });
            return controller;
        };
    }
    let runtime;
    Object.defineProperty(window, '__molsysviewer_anywidget_runtime__', {
        configurable: true, get: () => runtime, set(value) {
            runtime = value;
            if (value?.module?.MolSysViewerController) observe(value.module);
        },
    });
    const open = window.open.bind(window);
    window.open = (...args) => {
        const popup = open(...args);
        if (!popup) return popup;
        const append = popup.Node.prototype.appendChild;
        popup.Node.prototype.appendChild = function (node) {
            if (node.tagName === 'SCRIPT' && node.type === 'module' && node.textContent.includes('await boot(module)')) {
                node.textContent = node.textContent.replace('await boot(module)', `(${observe})(module);await boot(module)`);
            }
            return append.call(this, node);
        };
        return popup;
    };
}

function sitePoint({ worldX: x, settle = false }) {
        const controller = window.__siteController;
    const canvas3d = controller?.plugin.canvas3d;
    if (!canvas3d || canvas3d.camera.transition.inTransition || document.getElementById('molsysviewer-loading')) {
        window.__siteProjection = undefined;
        return;
    }
    const canvas = controller.plugin.canvas3dContext.canvas;
    const [width, height] = [canvas.width, canvas.height];
    const rect = canvas.getBoundingClientRect();
    const { projectionView: m, viewport } = canvas3d.camera;
    const w = m[3] * x + m[15];
    const gx = viewport.x + ((m[0] * x + m[12]) / w + 1) * viewport.width / 2;
    const gy = viewport.y + ((m[1] * x + m[13]) / w + 1) * viewport.height / 2;
    const point = {
        x: Math.round(rect.left + gx * rect.width / width),
        y: Math.round(rect.top + (height - gy) * rect.height / height),
    };
    if (settle) {
        // Popup replay can request a new native draw after revealing the canvas.
        const prior = window.__siteProjection;
        const now = performance.now();
        if (prior?.worldX !== x || prior.x !== point.x || prior.y !== point.y) {
            window.__siteProjection = { ...point, worldX: x, time: now };
            return;
        }
        if (now - prior.time < 350) return;
    }
    if (document.elementFromPoint(point.x, point.y) !== canvas) return;
    const hit = canvas3d.getLoci(canvas3d.identify([point.x - rect.left, point.y - rect.top])?.id);
    if (hit.loci?.kind === 'group-loci' && hit.loci.shape.sourceData?.kind === 'pharmacophore') return point;
}

async function pick(surface, site, shift = false) {
    const worldX = site === 'saved:a' ? -20 : 20;
    const projected = await surface.waitForFunction(sitePoint, { worldX, settle: true });
    const { x, y } = await projected.jsonValue();
    await projected.dispose();
    await surface.mouse.move(x, y);
    const before = await surface.evaluate(() => window.__siteRawClicks.length);
    if (shift) await surface.keyboard.down('Shift');
    try {
        await surface.mouse.click(x, y);
    } finally {
        if (shift) await surface.keyboard.up('Shift');
    }
    await surface.waitForFunction(({ key, multiple, before }) => {
        const items = window.__siteController.currentActiveSelection?.items;
        return window.__siteRawClicks.length > before
            && items?.length === (multiple ? 2 : 1) && items.some(item => item.entity_ref === key);
    }, { key: site, multiple: shift, before }).catch(async error => {
        const observed = await surface.evaluate(({ x, y }) => ({
            clicks: window.__siteRawClicks.slice(-5),
            selected: window.__siteController.currentActiveSelection?.items.map(item => item.entity_ref),
            hitElement: document.elementFromPoint(x, y)?.tagName,
            focused: document.hasFocus(),
            pixelRatio: window.devicePixelRatio,
        }), { x, y });
        const latest = await surface.evaluate(sitePoint, { worldX });
        throw new Error(`Expected native selection of ${site} at (${x}, ${y}): ${JSON.stringify({ ...observed, latest })}`, { cause: error });
    });
}

let browser, stage = 'site picks launch';
const errors = [];
try {
    browser = await chromium.launch({ headless: true, executablePath: process.env.PW_CHROMIUM_BIN || undefined,
        args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
    const page = await browser.newPage({ viewport: { width: 1480, height: 1100 } });
    page.setDefaultTimeout(30000);
    page.on('pageerror', error => errors.push(String(error)));
    await page.addInitScript(observeControllers);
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

    stage = 'site picks notebook';
    await execute(0);
    const source = cell(0).locator('[data-molsysviewer-canvas-output]').first();
    await source.locator('canvas').first().scrollIntoViewIfNeeded();
    await pick(page, 'saved:a');
    await pick(page, 'saved:b', true);
    const selected = await page.evaluate(() => window.__siteController.currentActiveSelection.items.map(item => item.entity_ref));
    assert.deepEqual(selected, ['saved:a', 'saved:b']);

    stage = 'site picks popup';
    await source.getByRole('button', { name: 'Show canvas controls' }).focus();
    await page.keyboard.press('Enter');
    const opened = page.waitForEvent('popup');
    await source.getByTitle('Open popup', { exact: true }).click();
    const popup = await opened;
    popup.on('pageerror', error => errors.push(String(error)));
    await popup.bringToFront();
    await pick(popup, 'saved:b');
    await pick(popup, 'saved:a');
    stage = 'site picks kernel';
    await execute(1);
    await page.waitForFunction(() => document.querySelector('.jp-OutputArea-error')
        || [...document.querySelectorAll('.jp-OutputArea-output')].some(node => node.textContent.trim() === 'SITE_PICKS_DONE'));
    assert.equal(await page.locator('.jp-OutputArea-error').count(), 0, 'The kernel rejected the observed picks.');
    await popup.close();
    assert.deepEqual(errors, []);
    const { keys } = JSON.parse(await readFile(`${output}/site-picks-kernel.json`, 'utf8'));
    await writeFile(`${output}/observations.json`, JSON.stringify({ outcome: 'passed', site_pick_cases: keys.length }));
} catch (error) {
    await writeFile(`${output}/observations.json`, JSON.stringify({ outcome: 'failed', stage, error_type: error.name,
        error: String(error), stack: error.stack, errors }));
    process.exitCode = 1;
} finally {
    await browser?.close();
}
