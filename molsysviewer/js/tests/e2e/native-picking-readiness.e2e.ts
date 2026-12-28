import assert from 'node:assert/strict';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from "./e2e-browser";
import type { Page } from 'playwright';
import { withFixtureWorkspace } from './fixture-workspace';
const dir = dirname(fileURLToPath(import.meta.url));
async function checkHoverTargets(page: Page) {
    const surface = await page.evaluateHandle(() => (window as any).Harness.createHoverSurface());
    try {
        const [x, y] = await surface.evaluate(s => [s.left, s.top]);
        const centre = () => page.mouse.move(x + 240, y + 180);
        const corner = () => page.mouse.move(x + 8, y + 8);
        const leave = () => page.mouse.move(x + 510, y + 180);
        const issue = () => surface.evaluate(s => s.tick());
        const drain = () => surface.evaluate(s => [...s.tick(), ...s.tick()]);
        const hit = { page: [240, 180], kind: 'group-loci' };
        const empty = { page: [8, 8], kind: 'empty-loci' };
        await centre();
        assert.deepEqual(await issue(), []);
        await corner();
        assert.deepEqual(await drain(), [empty], 'A pending sphere hit followed the pointer to the background.');
        await centre();
        assert.deepEqual(await issue(), []);
        await leave();
        await corner();
        assert.deepEqual(await drain(), [empty], 'A previous visit survived leaving the canvas.');
        await centre();
        assert.deepEqual(await drain(), [hit]);
        await leave();
        await centre();
        assert.deepEqual(await drain(), [{ page: null, kind: 'empty-loci' }, hit],
            'Re-entering at the same pixel must identify the sphere again.');
        await corner();
        await page.keyboard.down('Shift');
        assert.deepEqual(await drain(), [empty], 'A modifier replayed the last hit at the new position.');
        await page.keyboard.up('Shift');
        assert.deepEqual(await drain(), [empty], 'A modifier at rest must still update hover.');
        await centre();
        assert.deepEqual(await issue(), []);
        await page.mouse.down();
        await corner();
        assert.deepEqual(await drain(), [], 'A drag must not consume the pre-drag hover.');
        await page.mouse.up();
        await centre();
        assert.deepEqual(await drain(), [hit]);
    } finally {
        await surface.evaluate(s => s.dispose());
        await surface.dispose();
    }
}

async function checkProgramOwnership(page: Page) {
    const result = await page.evaluate(() => (window as any).Harness.probeNativeProgramOwnership());
    assert.ok(result.shared && result.pending, 'Expected two render items sharing pending programs.');
    assert.ok(result.retained, 'Releasing one handle prevented picking the surviving sphere.');
    assert.equal(result.links, 0, 'Linked an unowned marking program.');
    assert.equal(result.unusedReady, false, 'Finalized an unowned marking program.');
    assert.ok(result.reused && result.ready, 'Reacquisition failed to schedule the cached program.');
    assert.ok(result.picked, 'Picking changed after restoring the marked sphere.');
    assert.match(result.initial, /^data:image\/png;base64,/);
    assert.ok(result.initial !== result.firstMark && result.initial !== result.marked);
    assert.ok(result.marked === result.restored, 'Settled highlight changed after restoration.');
    assert.equal(result.remaining, 0);
    assert.ok(result.programs > 0);
    assert.equal(result.undisposed, 0, 'Native programs survived disposal.');
}

async function checkAnimationVariants(page: Page) {
    const frames = await page.evaluate(() => (window as any).Harness.probeNativeAnimationVariants());
    const still = frames[0].first;
    assert.match(still, /^data:image\/png;base64,/);
    const states = [
        ['static', false, false], ['wiggle', true, false], ['tumble', false, true],
        ['both', true, true], ['layer', true, false], ['restored', false, false],
    ] as const;
    assert.equal(frames.length, states.length);
    for (const [index, [name, wiggle, tumble]] of states.entries()) {
        const frame = frames[index];
        assert.equal(frame.name, name);
        assert.deepEqual(frame.uniforms, [wiggle, tumble], `Unexpected active uniforms for ${name}.`);
        assert.ok(frame.paused === still, `Global pause changed the original image for ${name}.`);
        if (wiggle || tumble) {
            assert.ok(frame.first !== frame.second, `No movement for ${name}.`);
        } else {
            assert.ok(frame.first === still && frame.second === still, `Static pixels changed for ${name}.`);
        }
    }
}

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
        await checkHoverTargets(page);
        await checkAnimationVariants(page);
        await checkProgramOwnership(page);
        await page.evaluate(() => (window as any).Harness.probeNativeClipCommit());
        console.log('[E2E native picking] link order, pending reads, resize, cameras, peer disposal, hover, animation, shared programs and clips pass',
            { parallel: result.primary.first.parallel });
    } finally { await browser.close(); }
}
withFixtureWorkspace('native-picking-readiness', run).catch(error => { console.error(error); process.exit(1); });
