/** Resolve every saved channel and mouth group through the Mol* picking path. */
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "./e2e-browser";
import { fixtureEnvironment, withFixtureWorkspace } from "./fixture-workspace";

const dir = dirname(fileURLToPath(import.meta.url));
if (!process.argv[2]) throw new Error("Pass the MolSysViewer local_data directory");
const scenes = await withFixtureWorkspace("channel-picks", async work => {
    const file = resolve(work, "scenes.json");
    execFileSync(process.env.PYTHON ?? "python", [
        "-B", resolve(dir, "channel-picks-fixture.py"), resolve(process.argv[2]), file,
    ], { env: fixtureEnvironment(work), timeout: 120000 });
    return JSON.parse(readFileSync(file, "utf8"));
});

const browser = await chromium.launch();
try {
    const page = await browser.newPage({ viewport: { width: 1100, height: 850 } });
    const errors: string[] = [];
    page.on("pageerror", error => errors.push(String(error)));
    for (const scene of scenes) {
        await page.goto("about:blank");
        await page.setContent('<div id="root" style="position:relative;width:1000px;height:750px"></div>');
        await page.addScriptTag({ path: resolve(dir, "harness.bundle.js") });
        const groups = await page.evaluate(async ({ messages, tags }) => {
            const harness = (window as any).Harness;
            const controller = await harness.createController("root");
            try {
                for (const message of messages) await controller.handleMessage(message, { throwOnError: true });
                return tags.map((tag: string) => {
                    const refs = harness.inspectTaggedRefs(controller, "shape", tag);
                    if (refs.length !== 1) throw new Error(`Expected one rendered shape for ${tag}`);
                    const { repr } = controller.plugin.state.data.cells.get(refs[0].ref).obj.data;
                    const { shape } = repr.getAllLoci()[0], mesh = shape.geometry;
                    const vertices = mesh.vertexBuffer.ref.value.subarray(0, 3 * mesh.vertexCount);
                    if (!vertices.every(Number.isFinite)) throw new Error(`Nonfinite vertices for ${tag}`);
                    const ids = new Set<number>(mesh.groupBuffer.ref.value.subarray(0, mesh.vertexCount));
                    return Array.from(ids, i => {
                        const { click, hover, context } = harness.pickShapeGroup(controller, tag, i);
                        return { i, color: shape.getColor(i, 0), atoms: click.atom_indices,
                            refs: [click.entity_ref, hover.entity_ref, context.entity_ref] };
                    });
                });
            } finally {
                controller.dispose();
            }
        }, { messages: scene.messages, tags: scene.shapes.map((s: { tag: string }) => s.tag) });
        for (const [index, options] of scene.shapes.entries()) {
            const rows = groups[index];
            assert.equal(rows.length, options.entity_refs.length, options.tag);
            for (const { i, color, atoms, refs } of rows) {
                assert.ok(i >= 0 && i < rows.length && Number.isInteger(i));
                for (const ref of refs) assert.deepEqual(ref, options.entity_refs[i], `${options.tag} group ${i}`);
                if (options.atom_triplets) {
                    assert.deepEqual(atoms, options.atom_triplets[i]);
                    assert.equal(color, options.colors[i]);
                }
            }
            console.log(scene.name, options.tag, rows.length, "groups verified");
        }
    }
    assert.deepEqual(errors, []);
} finally {
    await browser.close();
}
