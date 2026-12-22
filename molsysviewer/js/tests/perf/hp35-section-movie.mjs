/** Check the saved HP35 scale Movie against independent frozen coordinates. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { chromium } from "playwright";

const [directory, fixture] = process.argv.slice(2);
assert.ok(directory && fixture, "Supply the Movie output directory and frozen scale fixture.");
const plan = JSON.parse(await readFile(resolve(directory, "authoring.json"), "utf8"));
const digest = bytes => createHash("sha256").update(bytes).digest("hex");
const manifest = await readFile(resolve(fixture, "SHA256SUMS"), "utf8");
assert.equal(digest(manifest), plan.fixture_manifest_sha256);
const source = await readFile(resolve(fixture, "array-0.bin"));
assert.equal(digest(source), manifest.split("\n").find(line => line.endsWith("  array-0.bin")).split(" ")[0]);
const artifact = resolve(directory, "movie.html");
assert.equal(digest(await readFile(artifact)), plan.offline_html_sha256);
const atomCount = 104856;
const expectedCoordinates = index => plan.atom_indices.map(atom => [0, 1, 2].map(axis =>
    source.readFloatLE(4 * ((index * 3 + axis) * atomCount + atom))));

function within(actual, expected, tolerance, label) {
    assert.equal(actual.length, expected.length, label);
    const error = Math.max(...actual.map((coordinate, axis) => Math.abs(coordinate - expected[axis])));
    assert.ok(error <= tolerance, `${label}: expected ${expected}, received ${actual} (max error ${error})`);
    return error;
}

function readNative(indices) {
    const player = window.__molsysviewerDocsMovie;
    const c = window.__molsysviewerDocsController;
    const structure = c.getStructureData();
    const { x, y, z } = structure.models[0].atomicConformation;
    const canvas = c.plugin.canvas3d, gl = canvas.webgl.gl;
    const members = new Set(canvas.getRenderObjects());
    const meshes = [...c.state.globalReprs]
        .flatMap(ref => c.plugin.state.data.cells.get(ref).obj.data.repr.renderObjects)
        .filter(object => object.type === "mesh" && members.has(object) && object.state.visible
            && object.values.drawCount.ref.value > 0);
    const planes = meshes.map(({ values }) => {
        const [qx, qy, qz, qw] = values.uClipObjectRotation.ref.value;
        return {
            count: values.dClipObjectCount.ref.value,
            type: values.uClipObjectType.ref.value[0],
            invert: Boolean(values.uClipObjectInvert.ref.value[0]),
            position: Array.from(values.uClipObjectPosition.ref.value.slice(0, 3)),
            normal: [2 * (qx * qy - qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz + qx * qw)],
        };
    });
    return {
        time_ms: player.state.time_ms, frame: c.trajectory.getTrajectoryState().currentFrame,
        ready_frame: c.readMovingVisualState()?.structure_index,
        atom_count: structure.elementCount, coordinates: indices.map(i => [x[i], y[i], z[i]]),
        selection: [...new Set(c.activeSelection.getCurrentItems().flatMap(item => item.atom_indices))].sort((a, b) => a - b),
        sections: c.scene._activeSections.map(row => row.tag), planes,
        renderer: gl.getParameter(gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL),
    };
}

const browser = await chromium.launch({
    executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
    args: ["--enable-gpu", "--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"],
});
const observations = [];
const failures = [];
let browserProcesses;
let openMs, reloadMs;
const errors = [];
try {
    const page = await browser.newPage({ viewport: { width: 1120, height: 800 } });
    page.on("pageerror", error => errors.push(error.message));
    await page.context().setOffline(true);
    const cdp = await browser.newBrowserCDPSession();
    const ready = () => page.waitForSelector('[data-molsysviewer-movie-ready="true"]', { timeout: 60_000 });
    const opening = performance.now();
    await page.goto(pathToFileURL(artifact).href, { timeout: 60_000 });
    await ready();
    openMs = performance.now() - opening;
    browserProcesses = (await cdp.send("SystemInfo.getProcessInfo")).processInfo;
    console.log(`Chromium GPU PID ${browserProcesses.find(row => row.type === "GPU")?.id}`);

    async function compare(label, time) {
        const started = performance.now();
        if (time !== undefined) await page.evaluate(time => window.__molsysviewerDocsMovie.seek(time), time);
        const elapsed = performance.now() - started;
        const native = await page.evaluate(readNative, plan.atom_indices);
        const row = { label, ...(time === undefined ? {} : { seek_ms: elapsed }), ...native };
        observations.push(row);
        try {
            if (time !== undefined) assert.equal(native.time_ms, time);
            const [, expectedFrame] = plan.structure_keys.findLast(([at]) => at <= native.time_ms);
            assert.match(native.renderer, /NVIDIA/);
            assert.equal(native.frame, expectedFrame);
            assert.equal(native.ready_frame, expectedFrame);
            assert.equal(native.atom_count, atomCount);
            row.max_coordinate_error_angstrom = Math.max(...expectedCoordinates(expectedFrame).map((position, i) =>
                within(native.coordinates[i], position, 2e-5, `atom ${plan.atom_indices[i]}`)));
            assert.deepEqual(native.sections, [plan.section_tag]);
            assert.equal(native.planes.length, 24, "Expected one visible native cartoon mesh per HP35 copy");
            const fraction = native.time_ms / plan.duration_ms;
            const [start, stop] = plan.section_endpoints_angstrom;
            const point = start.map((value, axis) => value + fraction * (stop[axis] - value));
            const angle = fraction * Math.atan2(plan.section_normals[1][1], plan.section_normals[1][0]);
            const normal = [Math.cos(angle), Math.sin(angle), 0];
            for (const plane of native.planes) {
                assert.equal(plane.count, 1, "Expected one clip plane per mesh");
                assert.equal(plane.type, 1);
                assert.equal(plane.invert, false);
                within(plane.position, point, 2e-5, "native clip anchor");
                within(plane.normal, normal, 2e-6, "native clip normal");
            }
            assert.deepEqual(native.selection, plan.active_selection);
        } catch (error) {
            failures.push({ label, time_ms: native.time_ms, error: error.message });
        }
    }

    for (const at of [0, 1699, 1700, 3400, 5100, 2990, 0]) await compare("opened", at);
    await page.screenshot({ path: resolve(directory, "beginning.png") });
    await page.getByRole("button", { name: "Play", exact: true }).click();
    await page.waitForFunction(() => window.__molsysviewerDocsMovie.state.time_ms >= 1700, undefined, { timeout: 25_000 });
    await page.evaluate(() => window.__molsysviewerDocsMovie.pause());
    await compare("paused");
    assert.equal(await page.evaluate(() => window.__molsysviewerDocsMovie.state.playing), false);
    await page.getByRole("button", { name: "Play", exact: true }).click();
    await page.waitForFunction(duration => {
        const state = window.__molsysviewerDocsMovie.state;
        return !state.playing && state.time_ms === duration;
    }, plan.duration_ms, { timeout: 30_000 });
    await compare("played to end");
    await page.screenshot({ path: resolve(directory, "ending.png") });
    const reloading = performance.now();
    await page.reload({ timeout: 60_000 });
    await ready();
    reloadMs = performance.now() - reloading;
    for (const at of [6800, 3400, 1700, 0]) await compare("reloaded", at);
    assert.deepEqual(errors, []);
    assert.deepEqual(failures, []);
    console.log(`HP35 scale Movie matched all ${observations.length} native controls.`);
} finally {
    await writeFile(resolve(directory, "native-observations.json"), JSON.stringify({
        chrome: browser.version(), browser_processes: browserProcesses, open_ms: openMs, reload_ms: reloadMs,
        observations, failures, page_errors: errors,
    }, null, 2) + "\n");
    await browser.close();
}
