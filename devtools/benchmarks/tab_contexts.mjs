// Host control for #442. Uses two WebGL2 canvases without MolSysViewer or Mol*.
import { createRequire } from 'node:module';
import { writeFile } from 'node:fs/promises';
import { desktopWitness, gpuProcesses, tabVulkanArgs, visibleVulkan } from '../../tests/_jupyter_tab_gpu.mjs';

const { chromium } = createRequire(new URL('../../molsysviewer/js/package.json', import.meta.url))('playwright');
const [output, route = 'compositor'] = process.argv.slice(2);
if (!output || !['compositor', 'angle', 'software'].includes(route)) {
    throw Error('Pass a fresh JSON path and compositor, angle or software.');
}
const visible = visibleVulkan(route !== 'software');
const args = route !== 'software'
    ? tabVulkanArgs(route, visible)
    : ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'];
const browser = await chromium.launch({ headless: !visible, executablePath: process.env.PW_CHROMIUM_BIN, args });
const report = { chrome: browser.version(), route, samples: [], processes: [], ok: false };
try {
    const session = await browser.newBrowserCDPSession();
    const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
    if (visible) report.desktop = await desktopWitness(page);
    await page.exposeFunction('note', row => report.samples.push(row));
    report.processes.push(await gpuProcesses(session));
    const passed = await page.evaluate(async hardware => {
        const held = [], contexts = [];
        const data = new Float32Array(1 << 20);
        data.fill(.45);
        for (let i = 0; i < 2; i++) {
            const canvas = document.body.appendChild(document.createElement('canvas'));
            canvas.width = 1488;
            canvas.height = 480;
            canvas.addEventListener('webglcontextlost', () => window.note({ i, event: 'webglcontextlost' }));
            const gl = canvas.getContext('webgl2', {
                alpha: true, preserveDrawingBuffer: true, antialias: true, stencil: true,
            });
            const ext = gl?.getExtension('WEBGL_debug_renderer_info');
            const renderer = ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : null;
            await window.note({ i, renderer, lost: gl?.isContextLost() ?? null, size: [gl?.drawingBufferWidth, gl?.drawingBufferHeight] });
            // Context loss can arrive while the initial renderer sample crosses CDP.
            // Keep the first failed check even when we never reach the first readback.
            if (gl?.drawingBufferWidth !== 1488 || gl.drawingBufferHeight !== 480 || gl.isContextLost()) {
                await window.note({ i, stage: 'before-clear', lost: gl?.isContextLost() ?? null,
                    size: [gl?.drawingBufferWidth, gl?.drawingBufferHeight], error: gl?.getError() ?? null });
                return false;
            }
            if (!renderer || !(hardware ? /Vulkan.*NVIDIA.*RTX 2080 Ti/ : /SwiftShader|llvmpipe/i).test(renderer))
                return false;
            contexts.push(gl);
            // The first clear and readback have no user buffer allocation.
            for (let j = 0; j <= 8; j++) {
                if (j) {
                    const buffer = gl.createBuffer();
                    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
                    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
                    held.push(buffer);
                }
                gl.clearColor(1 - i, i, 0, 1);
                gl.clear(gl.COLOR_BUFFER_BIT);
                const pixel = new Uint8Array(4);
                gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
                await new Promise(resolve => setTimeout(resolve, 80));
                const error = gl.getError();
                const lost = contexts.some(c => c.isContextLost());
                await window.note({ i, j, error, lost, pixel: [...pixel] });
                if (error || lost || pixel[1 - i] || pixel[i] !== 255 || pixel[2] || pixel[3] !== 255) return false;
            }
        }
        return held.length === 16 && held.every(Boolean);
    }, route !== 'software');
    await new Promise(resolve => setTimeout(resolve, 800));
    report.processes.push(await gpuProcesses(session));
    report.ok = passed && !report.samples.some(x => x.event || x.lost) &&
        report.processes[0].length === 1 && report.processes[1].length === 1 &&
        report.processes[0][0] === report.processes[1][0];
} finally {
    await browser.close();
    await writeFile(output, JSON.stringify(report), { flag: 'wx' });
}
console.log(route, report.ok, report.processes, report.samples.at(-1));
if (!report.ok) process.exitCode = 1;
