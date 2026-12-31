import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { delimiter, dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { chromium } from "./e2e-browser";
import { fixtureEnvironment, withFixtureWorkspace } from "./fixture-workspace";
import type { Page } from "playwright";
import type { MolSysViewerController } from "../../src/managers/viewer-controller";

const __dirname = dirname(fileURLToPath(import.meta.url));

async function checkStripAfterSeek(page: Page) {
    await page.evaluate(async () => {
        const harness = (window as any).Harness;
        const controller = await harness.createController("root");
        await harness.loadArrayNativeFixture(controller);
    });
    try {
        await page.locator("[data-molsysviewer-group-panel-toggle]").click();
        const residue = page.locator("[data-molsysviewer-group-item]");
        await residue.waitFor();
        // Keep the hierarchy mounted while GLY moves by 5 Å along x.
        const shift = await page.evaluate(async () => {
            const controller: MolSysViewerController = (window as any).__controller;
            const x = () => controller.getStructureData()!.models[0].atomicConformation.x[0];
            const start = x();
            await controller.handleMessage({ op: "set_trajectory_frame", index: 1 }, { throwOnError: true });
            controller.plugin.managers.interactivity.lociHighlights.addProvider(({ loci }) => {
                if (loci.kind === "element-loci") {
                    (window as any).__stripHighlight = loci.structure === controller.getStructureData();
                }
            });
            return x() - start;
        });
        assert.equal(shift, 5);
        await residue.hover();
        assert.equal(await page.evaluate(() => (window as any).__stripHighlight), true);
        await residue.dblclick();
        await page.waitForFunction(() => (window as any).__controller.plugin.canvas3d.camera.state.target[0] >= 5);
        await residue.click({ button: "right" });
        assert.equal(await page.evaluate(() => {
            const controller = (window as any).__controller;
            return controller.lastContextLoci?.structure === controller.getStructureData();
        }), true);
    } finally {
        await page.evaluate(() => (window as any).__controller.dispose());
    }
}

async function checkCappedPeptide(page: Page, workspace: string) {
    const fixture = spawnSync(process.env.PYTHON || "python", [
        resolve(__dirname, "capped-peptide-bridge.py"), workspace,
    ], {
        env: { ...fixtureEnvironment(workspace), PYTHONPATH: resolve(__dirname, "../../../..") },
        encoding: "utf8", maxBuffer: 8 * 1024 * 1024,
    });
    assert.equal(fixture.status, 0, fixture.stderr || fixture.stdout);
    const results = await page.evaluate(async ({ payload, axes, restored }) => {
        const harness = (window as any).Harness;
        const controller: MolSysViewerController = await harness.createController("root");
        const load = (atoms: typeof payload.atoms) => controller.handleMessage({
            op: "load_molsys_payload", payload: { ...payload, atoms },
        }, { throwOnError: true });
        function inspect() {
            const structure = controller.getStructureData()!;
            const { data, subtype } = structure.models[0].entities;
            const polymer = [];
            for (const unit of structure.units) {
                const hierarchy = unit.model.atomicHierarchy;
                for (let i = 0; i < unit.elements.length; i++) {
                    const e = unit.elements[i];
                    const chain = hierarchy.chainAtomSegments.index[e];
                    const entity = hierarchy.index.getEntityFromChain(chain);
                    if (data.type.value(entity) === "polymer") polymer.push(hierarchy.atomSourceIndex.value(e));
                }
            }
            const styles: { name: string; hidden: boolean }[] = harness.inspectScene(controller).wholeReprs;
            return {
                polymer: polymer.sort((a, b) => a - b),
                types: Array.from(data.type.toArray()), subtypes: Array.from(subtype.toArray()),
                styles: styles.filter(r => !r.hidden).map(r => r.name).sort(),
            };
        }
        try {
            await controller.loadArrayNativeMolSysPayload({
                atoms: payload.atoms, bonds: payload.bonds, nAtoms: payload.atoms.atom_id.length,
                nStructures: 1, coordinates: new Float32Array(axes),
            }, "HP35");
            const array = inspect();
            const atoms = payload.atoms;
            await load(atoms);
            const json = inspect();
            await load({
                ...atoms, entity_types: ["water", "ion", "peptide"],
                entity_index: atoms.entity_index.map((i: number) => [2, 0, 1][i]),
            });
            const reordered = inspect();
            const controls = [];
            for (const patch of [
                { entity_types: undefined },
                { entity_types: ["small molecule", "water", "ion"] },
                { entity_index: [null, ...atoms.entity_index.slice(1)] },
                { entity_id: atoms.entity_id.map(() => "duplicate") },
            ]) {
                await load({ ...atoms, ...patch });
                controls.push(inspect().polymer.length);
            }
            for (const message of restored) await controller.handleMessage(message, { throwOnError: true });
            return { array, json, reordered, controls, session: inspect() };
        } finally { controller.dispose(); }
    }, JSON.parse(fixture.stdout));
    assert.deepEqual(results.array, results.json);
    assert.deepEqual(results.reordered, results.json);
    assert.deepEqual(results.json.types, ["polymer", "water", "non-polymer"]);
    assert.deepEqual(results.json.subtypes, ["polypeptide(L)", "other", "ion"]);
    assert.deepEqual(results.json.polymer, Array.from({ length: 605 }, (_, i) => i));
    assert.deepEqual(results.json.styles, ["ball-and-stick", "ball-and-stick", "cartoon"]);
    assert.deepEqual(results.controls, [0, 0, 0, 0]);
    assert.deepEqual(results.session, { ...results.json, styles: ["ball-and-stick"] });
}

async function checkTypedTopology(page: Page, workspace: string) {
    const env = fixtureEnvironment(workspace);
    const fixture = spawnSync(process.env.PYTHON || "python", [resolve(__dirname, "typed-topology-bridge.py")], {
        env: { ...env, PYTHONPATH: [resolve(__dirname, "../../../.."), env.PYTHONPATH].filter(Boolean).join(delimiter) },
        encoding: "utf8", maxBuffer: 8 * 1024 * 1024,
    });
    assert.equal(fixture.status, 0, fixture.stderr || fixture.stdout);
    for (const [name, sample] of Object.entries<any>(JSON.parse(fixture.stdout))) {
        const result = await page.evaluate(async sample => {
            const harness = (window as any).Harness;
            const controller: MolSysViewerController = await harness.createController("root");
            const snapshots: any[] = [];
            const events: string[] = [];
            const receiver = new harness.ArrayNativeStreamReceiver(
                (event: any) => events.push(event.event),
                async (_begin: unknown, payload: any) => {
                    const decoded = structuredClone(payload);
                    await controller.loadArrayNativeMolSysPayload(payload);
                    const model = controller.getStructureData()!.models[0];
                    const h = model.atomicHierarchy;
                    snapshots.push({
                        atoms: decoded.atoms, bonds: decoded.bonds,
                        time: decoded.time && Array.from(decoded.time), box: decoded.box && Array.from(decoded.box),
                        coordinates: Array.from(decoded.coordinates),
                        source: Array.from(h.atomSourceIndex.toArray()),
                        names: Array.from(h.atoms.label_atom_id.toArray()),
                        elements: Array.from(h.atoms.type_symbol.toArray()),
                        alternatives: Array.from(h.atoms.label_alt_id.toArray()),
                        labels: Array.from(h.chains.auth_asym_id.toArray()),
                        residues: Array.from(h.residues.auth_seq_id.toArray()),
                        x: Array.from(model.atomicConformation.x),
                    });
                },
            );
            const data = (value: string) => new DataView(Uint8Array.from(atob(value), c => c.charCodeAt(0)).buffer);
            try {
                for (const [i, metadata] of [sample.old, sample.new].entries()) {
                    const id = {
                        protocol_version: 1, viewer_id: "gold", session_id: "same",
                        stream_id: "structures:main", generation: i ? 4 : 1,
                    };
                    const begin = { ...id, op: "structure_data_begin", chunk_count: 1, metadata };
                    const chunk = {
                        ...id, op: "structure_data_chunk", chunk_id: 0, structure_start: 0,
                        structure_count: metadata.n_structures, structural_arrays: metadata.structural_arrays,
                    };
                    const reject = async (patch: object, reason: string) => {
                        try {
                            await receiver.handle({ ...chunk, ...patch }, sample.axes.map(data));
                        } catch (error) {
                            if (error instanceof Error && error.message.includes(reason)) return;
                            throw error;
                        }
                        throw new Error("Accepted a retired or foreign coordinate chunk");
                    };
                    if (i) {
                        const previous = controller.getStructureData();
                        const model = previous?.models[0];
                        await receiver.handle({ ...begin, generation: 2 }, sample.topology.map(data));
                        await receiver.handle({ ...id, op: "structure_data_cancel", generation: 2 });
                        await reject({ generation: 2 }, "no active generation");
                        // A failed retry must not erase the last committed scene.
                        await receiver.handle({ ...begin, generation: 3 }, sample.topology.map(data));
                        await reject({ generation: 3, structure_count: metadata.n_structures + 1 }, "declared structure range");
                        await reject({ generation: 3 }, "no active generation");
                        if (!model || controller.getStructureData() !== previous ||
                            controller.getStructureData()?.models[0] !== model || snapshots.length !== 1) {
                            throw new Error("Lost previous scene during cancellation or failed retry");
                        }
                    }
                    await receiver.handle(begin, i ? sample.topology.map(data) : []);
                    // A popup retiring its own generation must leave the main load intact.
                    await receiver.handle({ ...id, op: "structure_data_cancel", target_endpoint_id: "popup" });
                    await reject({ session_id: "retired" }, "identity or generation");
                    await receiver.handle(chunk, sample.axes.map(data));
                }
                return { snapshots, events };
            } finally {
                receiver.dispose();
                controller.dispose();
            }
        }, sample);
        const success = ["structure_data_begin_ack", "structure_data_chunk_ack", "structure_data_complete"];
        assert.deepEqual(result.events, [...success, "structure_data_begin_ack",
            "structure_data_begin_ack", "structure_data_error", ...success]);
        const [old, typed] = result.snapshots;
        assert.deepEqual(typed, old, name);
        assert.deepEqual(typed.atoms, sample.old.atoms);
        assert.deepEqual(typed.bonds, sample.old.bonds);
        const n = sample.old.n_atoms;
        assert.deepEqual(typed.source.toSorted((a: number, b: number) => a - b), Array.from({ length: n }, (_, i) => i));
        assert.deepEqual(typed.x, typed.source.map((i: number) => typed.coordinates[i]));
        if (name === "repeated") {
            assert.equal(typed.names[typed.source.indexOf(2)], "A3");
            assert.equal(typed.names[typed.source.indexOf(3)], "nan");
            assert.equal(typed.elements[typed.source.indexOf(4)], "X");
            assert.deepEqual(typed.atoms.atom_name.slice(0, 4), ["αβ", "", null, "nan"]);
            assert.equal(typed.atoms.element_symbol[4], null);
        }
        if (name === "ordered") {
            // ns to ps may round by one float64 step. The old/new comparison above is exact.
            assert.equal(typed.time.length, 3);
            [8000, 0, 3000].forEach((expected, i) =>
                assert.ok(Math.abs(typed.time[i] - expected) <= Number.EPSILON * expected));
            assert.deepEqual([typed.box[0], typed.box[9], typed.box[18]], [40, 30, 50]);
        }
        if (name === "1bnf") {
            for (let axis = 0; axis < 3; axis++) {
                assert.equal(typed.coordinates[axis * n + 480], Math.fround(sample.canonical[axis]));
            }
        }
    }
}

async function run(workspace: string): Promise<void> {
    const browser = await chromium.launch();
    try {
        const page = await browser.newPage({ viewport: { width: 900, height: 700 } });
        const errors: string[] = [];
        page.on("pageerror", error => errors.push(String(error)));
        page.on("console", message => {
            if (message.type() === "error") errors.push(message.text());
        });
        await page.setContent(
            '<!doctype html><html><body><div id="root" style="width:800px;height:600px"></div></body></html>',
        );
        await page.addScriptTag({ path: resolve(__dirname, "harness.bundle.js") });
        await page.waitForFunction(() => Boolean((window as any).Harness));

        const result = await page.evaluate(async () => {
            const harness = (window as any).Harness;
            const controller = await harness.createController("root");
            await controller.handleMessage({ op: "clear_all", awaiting_structure: true });
            const welcome = () => document.querySelectorAll('[data-molsysviewer-welcome-card="true"]').length;
            const pendingWelcome = welcome();
            const loaded = await harness.loadArrayNativeFixture(controller);
            const loadedWelcome = welcome();
            await controller.handleMessage({ op: "clear_all" });
            const clearedWelcome = welcome();
            await controller.handleMessage({ op: "clear_all", awaiting_structure: true });
            let decodeFailed = false;
            try {
                await controller.handleArrayNativeMolSysMessage({ op: "load_molsys_array_payload" }, []);
            } catch { decodeFailed = true; }
            const result = { loaded, welcome: [pendingWelcome, loadedWelcome, clearedWelcome, welcome()], decodeFailed };
            controller.dispose();
            return { ...result, afterDispose: welcome() };
        });

        assert.equal(result.decodeFailed, true);
        assert.equal(result.afterDispose, 0, "the retired viewer must release its welcome card before host reuse");
        assert.deepEqual(result.welcome, [0, 0, 1, 1], "native completion and decoding failure release the pending state");
        assert.deepEqual(result.loaded, {
            atomCount: 3,
            frameCount: 2,
            firstAtomX: 0,
            events: [
                "structure_data_begin_ack",
                "structure_data_chunk_ack",
                "structure_data_chunk_ack",
                "structure_data_complete",
            ],
        });
        await checkStripAfterSeek(page);
        await checkCappedPeptide(page, workspace);
        await checkTypedTopology(page, workspace);
        assert.deepEqual(errors, []);
        console.log("[E2E array-native] typed buffers created a 3-atom, 2-structure Mol* trajectory");
        console.log("[E2E HP35] both transports preserve 605 polymer atoms and session replay restores the explicit style");
    } finally {
        await browser.close();
    }
}

withFixtureWorkspace("array-native", run).catch(error => {
    console.error(error);
    process.exit(1);
});
