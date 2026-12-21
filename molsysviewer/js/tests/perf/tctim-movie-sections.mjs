/** Compare both native TcTIM clip planes with the inputs received by Cycles. */
import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { chromium } from "playwright";

const directory = process.argv[2];
assert.ok(directory, "Supply the TcTIM Movie output directory.");
const plan = JSON.parse(await readFile(resolve(directory, "plan.json"), "utf8"));
const browser = await chromium.launch({
    executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
    args: ["--enable-gpu", "--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"],
});
try {
    const page = await browser.newPage({ viewport: { width: 1024, height: 768 } });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.context().setOffline(true);
    const ready = () => page.waitForSelector('[data-molsysviewer-movie-ready="true"]', { timeout: 45_000 });
    await page.goto(pathToFileURL(resolve(directory, "movie.html")).href);
    await ready();
    const observations = [];
    async function compare(index, load) {
        const frame = plan.frames[index];
        const rendered = JSON.parse(await readFile(resolve(directory, `${String(index).padStart(2, "0")}.json`), "utf8"));
        assert.deepEqual(rendered.live_sections, frame.live_sections);
        const native = await page.evaluate(async at => {
            const player = window.__molsysviewerDocsMovie;
            await player.seek(at);
            const c = window.__molsysviewerDocsController;
            const gl = c.plugin.canvas3d.webgl.gl;
            const options = c.plugin.managers.structure.component.state.options;
            return {
                time_ms: player.state.time_ms,
                atoms: c.getStructureData()?.elementCount,
                model: c.trajectory.getTrajectoryState().currentFrame,
                camera: c.getCameraSnapshot(),
                renderer: gl.getParameter(gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL),
                tags: c.scene._activeSections.map(row => row.tag),
                planes: options.clipObjects.objects.map(clip => ({
                    type: clip.type, invert: clip.invert, position: Array.from(clip.position),
                    axis: Array.from(clip.rotation.axis), angle: clip.rotation.angle,
                })),
            };
        }, frame.time_ms);
        assert.equal(native.time_ms, frame.time_ms);
        assert.equal(native.atoms, plan.atoms);
        assert.equal(native.model, 0);
        assert.equal(native.camera.mode, plan.camera.mode);
        assert.ok(Math.abs(native.camera.fov - plan.camera.fov) < 1e-6);
        for (const axis of ["target", "position", "up"]) {
            assert.ok(native.camera[axis].every((coordinate, i) => Math.abs(coordinate - plan.camera[axis][i]) < 1e-5));
        }
        assert.match(native.renderer, /NVIDIA/);
        assert.deepEqual(native.tags, rendered.live_sections.map(row => row.tag));
        assert.equal(native.planes.length, rendered.live_sections.length);
        for (const [i, plane] of native.planes.entries()) {
            const expected = rendered.live_sections[i];
            assert.equal(plane.type, "plane");
            assert.equal(plane.invert, expected.invert);
            assert.deepEqual(plane.position, expected.point_angstrom);
            const [x, y, z] = plane.axis;
            const angle = plane.angle * Math.PI / 180;
            const sine = Math.sin(angle), cosine = Math.cos(angle);
            const correction = y * (1 - cosine);
            const normal = [-z * sine + x * correction, cosine + y * correction, x * sine + z * correction];
            assert.ok(normal.every((coordinate, axis) => Math.abs(coordinate - expected.normal[axis]) < 1e-12));
        }
        observations.push({ index, load, native });
    }
    for (const index of [0, 5, 2, 1, 4, 3, 0]) await compare(index, "first");
    await page.reload();
    await ready();
    for (const index of [5, 1, 0]) await compare(index, "reopened");
    assert.deepEqual(errors, []);
    await writeFile(resolve(directory, "native-observations.json"),
        JSON.stringify({ chrome: browser.version(), observations }, null, 2) + "\n");
    console.log("TcTIM: both native planes matched Cycles in all ten draws.");
} finally {
    await browser.close();
}
