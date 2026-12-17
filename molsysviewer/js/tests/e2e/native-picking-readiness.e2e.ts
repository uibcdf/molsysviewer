import assert from 'node:assert/strict';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from "./e2e-browser";
import { withFixtureWorkspace } from './fixture-workspace';
const dir = dirname(fileURLToPath(import.meta.url));
async function run() {
    const browser = await chromium.launch();
    try {
        const page = await browser.newPage({ viewport: { width: 700, height: 550 } });
        await page.setContent('<!doctype html><body></body>');
        await page.addScriptTag({ path: resolve(dir, 'harness.bundle.js') });
        const result = await page.evaluate(() => (window as any).Harness.probeNativePickingReadiness());
        for (const observed of [result.primary, result.peer]) {
            assert.ok(observed.before);
            assert.deepEqual(observed.first.id, observed.before);
            assert.ok(observed.first.linked >= 2, 'Expected separate mesh and line programs.');
            if (observed.first.parallel) {
                assert.equal(observed.first.beforeLookup, observed.first.linked,
                    'The first location lookup waited before submitting all pick programs.');
            } else {
                assert.equal(observed.first.beforeLookup, 1, 'Keep native linking without parallel compilation.');
            }
            assert.deepEqual(observed.during, observed.before);
            assert.deepEqual(observed.resolved, observed.before);
            assert.deepEqual(observed.after, observed.before);
            assert.deepEqual(observed.late, observed.before, 'A slow GPU fence lost the visible sphere.');
            assert.equal(observed.cameraUnchanged, true);
            assert.equal(observed.cameraTransition, false);
        }
        assert.deepEqual(result.witness, result.primary.before);
        assert.equal(result.witnessCameraUnchanged, true);
        console.log('[E2E native picking] link order, pending and late reads, unchanged cameras and peer disposal pass',
            { parallel: result.primary.first.parallel });
    } finally { await browser.close(); }
}
withFixtureWorkspace('native-picking-readiness', run).catch(error => { console.error(error); process.exit(1); });
