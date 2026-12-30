import assert from 'node:assert/strict';
import { writeFile } from 'node:fs/promises';

// Keep weak references only. A diagnostic must not keep a closed WebGL context alive.
function observeContexts() {
    const contexts = new WeakMap();
    const create = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (...args) {
        const gl = create.apply(this, args);
        if (gl && ['webgl', 'webgl2'].includes(args[0])) contexts.set(this, gl);
        return gl;
    };
    window.liveSurfaces = () => Array.from(document.querySelectorAll('canvas')).flatMap(canvas => {
        const gl = contexts.get(canvas);
        if (!gl || gl.isContextLost()) return [];
        const {left, width, height} = canvas.getBoundingClientRect();
        const debug = gl.getExtension('WEBGL_debug_renderer_info');
        return [{left, width, height, renderer: gl.getParameter(debug.UNMASKED_RENDERER_WEBGL)}];
    });
}

export async function observeWindows(page, output) {
    await page.context().addInitScript(observeContexts);
    const rows = [];
    async function surface(win, action, start) {
        const surfaces = await win.evaluate(() => window.liveSurfaces());
        assert.ok(surfaces.length, 'Expected a live WebGL surface');
        for (const {renderer} of surfaces) assert.match(renderer, /Vulkan.*NVIDIA.*RTX 2080 Ti/);
        rows.push({action, ms: performance.now() - start, surfaces});
        return surfaces;
    }
    return {
        surface,
        async dock(win) {
            const initial = await surface(win, 'popup', performance.now());
            assert.equal(initial.length, 1);
            const start = performance.now();
            await win.getByTitle('Dock panel (Split)', {exact: true}).click();
            await win.waitForFunction(width => window.liveSurfaces()[0]?.width < width * 0.8, initial[0].width);
            const docked = await surface(win, 'dock', start);
            assert.ok(docked[0].left > initial[0].left && docked[0].width > 0);
            const floating = performance.now();
            await win.getByTitle('Float panel', {exact: true}).click();
            await win.waitForFunction(width => window.liveSurfaces()[0]?.width === width, initial[0].width);
            await surface(win, 'float', floating);
        },
        async finish() {
            assert.ok(rows.length);
            assert.equal(page.context().pages().length, 1);
            assert.deepEqual(await page.evaluate(() => window.liveSurfaces()), []);
            await writeFile(output + '/windows.json', JSON.stringify({rows, remaining: 0}));
        },
    };
}
