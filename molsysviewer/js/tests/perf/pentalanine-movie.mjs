/** Receive the saved Movie against the same measured conformers used by Cycles. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { chromium } from "playwright";

const [directory, packet] = process.argv.slice(2);
assert.ok(directory && packet, "Supply the Movie output and the verified pentalanine source JSON.");
const plan = JSON.parse(await readFile(resolve(directory, "plan.json"), "utf8"));
const sourceBytes = await readFile(packet);
assert.equal(createHash("sha256").update(sourceBytes).digest("hex"), plan.source.packet_sha256);
const source = JSON.parse(sourceBytes);
const browser = await chromium.launch({
    executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
    args: ["--enable-gpu", "--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"],
});
function degrees([p0, p1, p2, p3]) {
    const difference = (a, b) => a.map((value, i) => value - b[i]);
    const dot = (a, b) => a.reduce((sum, value, i) => sum + value * b[i], 0);
    const cross = ([x, y, z], [a, b, c]) => [y * c - z * b, z * a - x * c, x * b - y * a];
    const a = difference(p1, p0), b = difference(p2, p1), c = difference(p3, p2);
    const n1 = cross(a, b), n2 = cross(b, c);
    return Math.atan2(dot(cross(n1, n2), b) / Math.hypot(...b), dot(n1, n2)) * 180 / Math.PI;
}
try {
    const page = await browser.newPage({ viewport: { width: 1024, height: 768 } });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.context().setOffline(true);
    await page.goto(pathToFileURL(resolve(directory, "movie.html")).href);
    const ready = () => page.waitForSelector('[data-molsysviewer-movie-ready="true"]', { timeout: 45_000 });
    await ready();
    const observations = [];
    async function compare(time, frame, load) {
        const index = source.source_structures.indexOf(frame);
        const observed = await page.evaluate(async time => {
            const player = window.__molsysviewerDocsMovie;
            await player.seek(time);
            const c = window.__molsysviewerDocsController;
            const structure = c.getStructureData(), model = structure.models[0];
            const { x, y, z } = model.atomicConformation;
            const gl = c.plugin.canvas3d.webgl.gl;
            return {
                time_ms: player.state.time_ms, structure_index: c.trajectory.getTrajectoryState().currentFrame,
                atom_count: structure.elementCount, coordinates: Array.from(x, (value, i) => [value, y[i], z[i]]),
                atom_names: Array.from(x, (_, i) => model.atomicHierarchy.atoms.label_atom_id.value(i)),
                measurement: c.measurements.getSpec("pentalanine-phi"),
                plot_index: Number(document.querySelector('[data-molsysviewer-plot-navigation="pentalanine-phi"] input')?.value),
                renderer: gl.getParameter(gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL),
            };
        }, time);
        assert.match(observed.renderer, /NVIDIA/);
        assert.equal(observed.time_ms, time);
        assert.equal(observed.structure_index, index);
        assert.equal(observed.plot_index, index);
        assert.equal(observed.atom_count, plan.source.atom_count);
        assert.deepEqual(observed.atom_names, source.atoms.map(([name]) => name));
        assert.deepEqual(observed.measurement, { kind: "dihedral", atom_indices: plan.source.quartet });
        let maximumError = 0;
        for (const [i, position] of observed.coordinates.entries()) {
            for (const [axis, coordinate] of position.entries()) {
                maximumError = Math.max(maximumError, Math.abs(coordinate - source.coordinates_angstrom[index][i][axis]));
            }
        }
        assert.ok(maximumError < 2e-6, `Conformer coordinates differ by ${maximumError} Å`);
        const phi = degrees(plan.source.quartet.map(atom => observed.coordinates[atom]));
        assert.ok(Math.abs(phi - source.phi_degrees[index]) < 5e-5);
        observations.push({ load, time, frame, local_index: index, plot_index: observed.plot_index,
            phi_degrees: phi, max_coordinate_error_angstrom: maximumError, renderer: observed.renderer });
    }
    for (const [time, frame] of [[0, 0], [999, 0], [1000, 8], [1999, 8], [2000, 3], [1100, 8], [0, 0]]) {
        await compare(time, frame, "opened");
    }
    await page.reload();
    await ready();
    for (const [time, frame] of [[2200, 3], [1000, 8], [0, 0]]) await compare(time, frame, "reopened");
    assert.deepEqual(errors, []);
    await writeFile(resolve(directory, "native-observations.json"),
        JSON.stringify({ chrome: browser.version(), observations }, null, 2) + "\n");
    console.log("Pentalanine: native coordinates, atom quartet and phi matched in all ten draws.");
} finally {
    await browser.close();
}
