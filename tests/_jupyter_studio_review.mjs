/** Drive Studio through the widget that owns the visible notebook canvas. */
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFile, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';

const settings = process.env.MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS;
const output = dirname(settings);
const config = JSON.parse(await readFile(settings, 'utf8'));
const js = config.viewer_root + '/molsysviewer/js';
const { chromium } = createRequire(js + '/package.json')('playwright');

// Observe creation without changing the controller, messages or picking path.
function observeController() {
    let runtime;
    Object.defineProperty(window, '__molsysviewer_anywidget_runtime__', {
        configurable: true, get: () => runtime, set(value) {
            runtime = value;
            const Controller = value?.module?.MolSysViewerController;
            if (!Controller) return;
            const create = Controller.create;
            Controller.create = async function (...args) {
                const controller = await create.apply(this, args);
                window.studioReview = controller;
                return controller;
            };
        },
    });
}

// Search from the center. Only accept a native atomic hit on an unobscured pixel.
function visibleAtom() {
    const { plugin } = window.studioReview;
    const canvas = plugin.canvas3dContext.canvas;
    const rect = canvas.getBoundingClientRect();
    const { OrderedSet } = window.Harness;
    for (let r = 0; r <= 6; r++) {
        for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) {
            if (Math.max(Math.abs(i), Math.abs(j)) !== r) continue;
            const x = Math.round(rect.left + rect.width * (0.5 + i / 16));
            const y = Math.round(rect.top + rect.height * (0.5 + j / 16));
            if (document.elementFromPoint(x, y) !== canvas) continue;
            const hit = plugin.canvas3d.identify([x - rect.left, y - rect.top]);
            if (!hit) continue;
            const loci = plugin.canvas3d.getLoci(hit.id).loci;
            if (loci.kind !== 'element-loci' || loci.elements.length !== 1) continue;
            const [{ unit, indices }] = loci.elements;
            if (OrderedSet.size(indices) !== 1) continue;
            const index = unit.elements[OrderedSet.getAt(indices, 0)];
            return { x, y, atom: unit.model.atomicHierarchy.atomSourceIndex.value(index) };
        }
    }
}

function labelAtoms() {
    const c = window.studioReview;
    const { OrderedSet } = window.Harness;
    const refs = c.state.tagIndex.get('annotation\u0000picked') ?? [];
    return [...refs].flatMap(ref => {
        const repr = c.plugin.state.data.cells.get(ref)?.obj?.data?.repr;
        return repr?.getAllLoci().flatMap(({ shape }) => shape.sourceData.infos.flatMap(({ loci }) =>
            loci.elements.flatMap(({ unit, indices }) => Array.from({ length: OrderedSet.size(indices) }, (_, i) =>
                unit.model.atomicHierarchy.atomSourceIndex.value(unit.elements[OrderedSet.getAt(indices, i)]))))) ?? [];
    });
}

let browser, page, stage = 'studio startup';
const errors = [];
try {
    browser = await chromium.launch({ headless: true, executablePath: process.env.PW_CHROMIUM_BIN || undefined,
        args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
    page = await browser.newPage({ viewport: { width: 1600, height: 1200 } });
    page.setDefaultTimeout(30000);
    page.on('pageerror', error => errors.push(String(error)));
    await page.addInitScript(observeController);
    await page.goto(`http://127.0.0.1:${config.port}/lab/tree/capture.ipynb?token=${config.token}`,
        { waitUntil: 'domcontentloaded' });
    const cell = index => page.locator('.jp-NotebookPanel:visible .jp-Cell').nth(index);
    const host = cell(1);
    await cell(0).filter({ hasText: 'import molsysviewer as msv' }).waitFor();
    const no = page.getByRole('button', { name: 'No', exact: true });
    if (await no.isVisible()) await no.click();
    const execute = async (index, marker) => {
        await page.getByText(/MolSysViewer capture receiving\s*\|\s*Idle/).waitFor();
        await cell(index).locator('.cm-content').click();
        await page.getByRole('button', { name: /Run this cell and advance/ }).click();
        if (!marker) return;
        await cell(index).getByText(marker, { exact: true }).or(cell(index).locator('.jp-OutputArea-error')).first().waitFor();
        assert.equal(await cell(index).locator('.jp-OutputArea-error').count(), 0, 'Notebook error');
    };
    await execute(0);
    await execute(1);
    await page.waitForFunction(() => window.studioReview?.isDarkMode || document.querySelector('.jp-OutputArea-error'));
    assert.equal(await page.locator('.jp-OutputArea-error').count(), 0);
    await page.addScriptTag({ path: js + '/tests/e2e/harness.bundle.js' });
    assert.equal(await host.evaluate(root => root.contains(window.studioReview.plugin.canvas3dContext.canvas)), true);
    stage = 'studio load';
    const panel = host.locator('[data-molsysviewer-group-panel="true"]');
    if (!await panel.isVisible()) {
        await host.getByRole('button', { name: 'Show canvas controls', exact: true }).focus();
        await page.keyboard.press('Enter');
        await host.getByTitle('Panel mode (N / W)', { exact: true }).click();
    }
    const field = host.locator('[data-molsysviewer-load-source="0"] [data-molsysviewer-load-field="source"]');
    if (!await field.isVisible()) await host.locator('[data-molsysviewer-group-panel-tab="load"]').click();
    await field.fill(JSON.parse(await readFile(output + '/source.json', 'utf8')));
    await field.press('Enter');
    await page.waitForFunction(() => window.studioReview.getStructureData()?.elementCount > 256);
    const split = host.getByTitle('Dock panel (Split)', { exact: true });
    if (await split.isVisible()) await split.click();
    const docked = await page.waitForFunction(() => {
        const c = window.studioReview;
        const rect = c.plugin.canvas3dContext.canvas.getBoundingClientRect();
        const dock = c.sharedShell.panel.getBoundingClientRect();
        const parent = c.sharedShell.root.parentElement.getBoundingClientRect();
        const native = c.plugin.canvas3d;
        if (Math.abs(dock.right - rect.left) > 1 || Math.abs(parent.right - rect.right) > 1 ||
            native.camera.viewport.width !== native.webgl.gl.drawingBufferWidth) return false;
        return { right: dock.right, width: dock.width, left: rect.left, canvas: rect.width,
            dark: c.isDarkMode, background: c.plugin.canvas3d.props.renderer.backgroundColor,
            atoms: c.getStructureData().elementCount };
    });
    const layout = await docked.jsonValue();
    assert.ok(layout.width > 0 && layout.canvas > 0 && layout.right <= layout.left + 1, JSON.stringify(layout));
    assert.ok(layout.dark && layout.background === 0x101010, JSON.stringify(layout));

    stage = 'studio measurements';
    await host.locator('[data-molsysviewer-panel-stack-option="addons"]').click();
    await host.locator('[data-molsysviewer-addon-workspace-tab="molsysmt"]').click();
    await host.locator('[data-molsysviewer-addon-panel-tab="structure"]').click();
    await host.locator('[data-tool-group]').selectOption({ label: 'Measurements' });
    await host.locator('.msm-analysis [data-task]').selectOption('distances');
    await host.locator('.msm-analysis [data-first]').waitFor();

    stage = 'studio plot';
    await execute(2, 'STUDIO_PLOT');
    const card = host.getByRole('region', { name: '181L distances' });
    const points = card.locator('[data-molsysviewer-result-plot-area] button');
    await points.first().waitFor();
    assert.equal(await points.count(), 256);
    await points.first().press('End');
    assert.equal(await points.last().evaluate(node => document.activeElement === node), true);
    await page.keyboard.press('Enter');
    await card.getByText('Received atom-256', { exact: true }).waitFor();
    await card.getByRole('button', { name: 'Close', exact: true }).click();
    await card.waitFor({ state: 'detached' });

    stage = 'studio picking';
    await execute(3, 'STUDIO_PICK');
    await host.locator('[data-molsysviewer-panel-stack-option="navigate"]').click();
    await host.locator('[data-molsysviewer-group-panel-tab="selection"]').click();
    await host.getByLabel('Canvas picking level', { exact: true }).selectOption('atom');
    await host.evaluate(root => {
        const canvas = window.studioReview.plugin.canvas3dContext.canvas;
        if (!root.contains(canvas)) throw new Error('The Studio canvas changed owners');
        canvas.scrollIntoView({ block: 'center' });
    });
    const pixel = await page.waitForFunction(visibleAtom);
    const hit = await pixel.jsonValue();
    await page.mouse.click(hit.x, hit.y);
    await page.waitForFunction(() => window.studioReview.currentActiveSelection?.atom_indices?.length === 1);
    assert.deepEqual(await page.evaluate(() => window.studioReview.currentActiveSelection.atom_indices), [hit.atom]);

    stage = 'studio annotation';
    await execute(4, 'STUDIO_LABEL');
    await page.waitForFunction(() => window.studioReview.state.tagIndex.get('annotation\u0000picked')?.size);
    const labels = await page.evaluate(labelAtoms);
    assert.deepEqual(labels, [hit.atom]);

    stage = 'studio figure';
    await execute(5, 'STUDIO_DONE');
    const kernel = JSON.parse(await readFile(output + '/studio-kernel.json', 'utf8'));
    assert.equal(kernel.atom, hit.atom);
    assert.equal(kernel.atoms, layout.atoms);
    assert.deepEqual(errors, []);
    await writeFile(output + '/observations.json', JSON.stringify({
        outcome: 'passed', browser: browser.version(), layout, hit, labels, kernel, unexpected_page_errors: 0,
    }));
} catch (error) {
    const kernel = await page?.locator('.jp-OutputArea-error').allTextContents().catch(() => []);
    await writeFile(output + '/observations.json', JSON.stringify({ outcome: 'failed', stage,
        error_type: error.name, error: String(error), stack: error.stack, kernel, errors }));
    process.exitCode = 1;
} finally {
    await browser?.close();
}
