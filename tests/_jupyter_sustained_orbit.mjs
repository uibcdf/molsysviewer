/** Continuous trusted input after cold 181L returns. didDraw measures application work only. */
import assert from 'node:assert/strict';

export async function observeSustainedOrbit(page, expected) {
    const { x, y } = await page.evaluate(({ viewer, sites }) => {
        const host = document.querySelector('[data-active-view-id]');
        const active = [...host.children].find(n => n.dataset.molsysviewerCollectionCanvas === host.dataset.activeViewId);
        const controller = window.collectionControllers.get(active.querySelector('[data-molsysviewer-canvas-output]'));
        const canvas = controller.plugin.canvas3d;
        const surface = controller.plugin.canvas3dContext.canvas;
        const { left, top, width, height } = surface.getBoundingClientRect();
        const x = Math.round(left + width * .48), y = Math.round(top + height * .5);
        for (let i = -6; i <= 72; i++) {
            if (document.elementFromPoint(x + i, y) !== surface) throw Error('Orbit track is covered');
        }
        const camera = () => canvas.camera.getSnapshot();
        const check = () => {
            const structure = controller.getStructureData();
            const positions = structure.models[0].atomicConformation;
            const sample = [0, 5, 15, structure.elementCount - 1].map(i =>
                [positions.x[i], positions.y[i], positions.z[i]]);
            if (controller.model.get('runtime_viewer_id') !== viewer || !active.isConnected
                || host.dataset.activeViewId !== active.dataset.molsysviewerCollectionCanvas
                || structure.elementCount !== 1441 || controller.trajectory.getTrajectoryState().currentFrame !== 0
                || JSON.stringify(sample) !== JSON.stringify(sites)) throw Error('Changed 181L orbit source');
        };
        check();
        const inputs = [], draws = [];
        const before = camera();
        const record = evt => {
            if (evt.buttons === 1 && evt.isTrusted && evt.target === surface) inputs.push({
                x: evt.clientX - x, y: evt.clientY - y, stamp: evt.timeStamp, time: performance.now(),
            });
        };
        document.addEventListener('pointermove', record, true);
        const subscription = canvas.didDraw.subscribe(() => {
            if (!inputs.length) return;
            const current = camera();
            const previous = draws.at(-1)?.camera ?? before;
            if (current.position.some((v, i) => Math.abs(v - previous.position[i]) > 1e-7)) {
                draws.push({ time: performance.now(), received: inputs.length, camera: current });
            }
        });
        window.endOrbitProbe = () => {
            document.removeEventListener('pointermove', record, true);
            subscription.unsubscribe();
            delete window.endOrbitProbe;
            check();
            return { inputs, draws, before, after: camera(), width, height, dpr: devicePixelRatio };
        };
        return { x, y };
    }, expected);
    // Establish the drag origin. Subsequent moves never wait for a molecular draw.
    const commanded = [0], sent = [];
    const cdp = await page.context().newCDPSession(page);
    try {
        await page.mouse.move(x - 6, y);
        await page.mouse.down();
        await page.mouse.move(x, y);
        const start = performance.now();
        const pending = [];
        for (let i = 1; i <= 120; i++) {
            const offset = 6 * (12 - Math.abs(i % 24 - 12));
            const delay = start + i * 1000 / 60 - performance.now();
            if (delay > 0) await new Promise(resolve => setTimeout(resolve, delay));
            sent.push(performance.now() - start);
            pending.push(cdp.send('Input.dispatchMouseEvent', {
                type: 'mouseMoved', x: x + offset, y, button: 'left', buttons: 1, pointerType: 'mouse',
            }));
            commanded.push(offset);
            if (i % 30 === 0) console.log('Orbit commands', i, Math.round(performance.now() - start));
        }
        await Promise.all(pending);
    } finally {
        await cdp.detach();
        await page.mouse.up();
    }
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
    const result = await page.evaluate(() => window.endOrbitProbe());
    assert.equal(result.dpr, 1);
    assert.ok(result.draws.length > 0, 'No camera change during trusted input');
    return { ...result, commanded, sent, viewer: expected.viewer };
}
