/** Select the two overlapping 181L regions through the real System sequence. */
import assert from "node:assert/strict";

function install() {
    const c = window.inputController.deref(), canvas = c.plugin.canvas3d;
    const structure = c.getStructureData(), surface = c.plugin.canvas3dContext.canvas;
    const camera = JSON.stringify(canvas.camera.getSnapshot());
    const select = name => "[data-molsysviewer-" + name + "]";
    const tab = key => document.querySelector('[data-molsysviewer-group-panel-tab="' + key + '"]');
    const rows = () => [...document.querySelectorAll(select("group-item"))];
    const center = el => {
        const r = el.getBoundingClientRect();
        const pt = [r.left + r.width / 2, r.top + r.height / 2];
        if (!el.contains(document.elementFromPoint(...pt))) throw Error("Covered control: " + el.title);
        return pt;
    };
    const atoms = s => s?.units.flatMap(u => Array.from(u.elements, i => u.model.atomicHierarchy.atomSourceIndex.value(i)));
    const resources = () => Object.values(canvas.webgl.resources.getByteCounts()).reduce((a, b) => a + b, 0);
    let armed, pending, resolve, timer;
    const finish = row => {
        if (armed !== row) return;
        clearTimeout(timer);
        armed = undefined;
        resolve(row);
    };
    const next = row => requestAnimationFrame(() => {
        row.next = performance.now();
        row.frame = c.readMovingVisualState()?.structure_index;
        row.active = surface.isConnected && !canvas.webgl.gl.isContextLost() && c.getStructureData() === structure
            && c.groupPanel.isExpanded() && !canvas.camera.transition.inTransition
            && JSON.stringify(canvas.camera.getSnapshot()) === camera;
        row.bytes = resources();
        finish(row);
    });
    function note(e) {
        const row = armed;
        if (!row || !e.isTrusted) return;
        const now = performance.now();
        if (e.type === "pointerdown") {
            const target = row.kind === "range" ? rows()[row.start] : tab(row.kind);
            if (!target.contains(e.target)) return;
            row.stamp = e.timeStamp;
            row.down = now;
        } else if (row.down && e.pointerType === "mouse") {
            row.up = now;
            if (row.kind === "range") {
                row.preview = rows().flatMap((button, i) => button.style.outline ? [i] : []);
                return;
            }
            requestAnimationFrame(() => {
                const section = document.querySelector('[data-molsysviewer-group-panel-section="' + row.kind + '"]');
                if (!section.getBoundingClientRect().width) return;
                if (row.kind === "system") {
                    const groups = rows();
                    row.count = groups.length;
                    row.points = groups.slice(0, 3).map(center);
                    row.marks = groups.slice(0, 3).map(el => [el.dataset.groupName, el.title]);
                } else {
                    row.cards = [...section.querySelectorAll(select("region-card"))].map(el =>
                        [el.dataset.molsysviewerRegionCard, el.dataset.molsysviewerRegionHidden, el.dataset.molsysviewerRegionEnabled]);
                }
                row.ready = performance.now();
                next(row);
            });
        }
    }
    for (const event of ["pointerdown", "pointerup"]) window.addEventListener(event, note, true);
    const sub = canvas.didDraw.subscribe(() => {
        const row = armed;
        if (row?.kind !== "range" || !row.up || row.ready) return;
        row.ready = performance.now();
        const s = c.currentActiveSelection;
        row.level = s?.element_level;
        row.groups = s?.group_indices;
        row.atoms = s?.atom_indices;
        row.marked = atoms(c.plugin.managers.structure.selection.getStructure(structure));
        row.released = !document.querySelector(select("group-drag"));
        next(row);
    });
    window.stripProbe = {
        arm(kind, start) {
            armed = { kind, start };
            pending = new Promise(accept => {
                resolve = accept;
                timer = setTimeout(() => finish(Object.assign(armed, { timeout: true })), 12000);
            });
            return kind === "range" ? null : center(tab(kind));
        },
        result: () => pending,
        snapshot() {
            const regions = [...c.state.regionIndex].map(([tag, region]) => {
                const ref = region.component?.ref ?? region.component;
                const data = c.plugin.state.data.cells.get(ref)?.obj?.data;
                const visible = region.representations.map(ref => {
                    const cell = c.plugin.state.data.cells.get(ref);
                    return cell?.obj && !cell.state.isHidden ? cell.transform.params.type.name : null;
                });
                return { tag, indices: region.atomIndices, component: atoms(data), visible };
            });
            return { view: c.model.get("runtime_viewer_id"), runtime: c.model.get("runtime_bundle_digest"),
                camera: canvas.camera.getSnapshot(), samples: canvas.props.multiSample.mode, regions, bytes: resources() };
        },
        stop() {
            sub.unsubscribe();
            for (const event of ["pointerdown", "pointerup"]) window.removeEventListener(event, note, true);
            delete window.stripProbe;
        },
    };
}

export async function exercise(page, run, report, config) {
    const comparison = config.profile === "studio-comparison";
    const layers = comparison || config.profile === "studio-layers" ? await import("./_jupyter_studio_layers.mjs") : null;
    report.stage = "region setup";
    await run(1);
    await page.waitForFunction(count => {
        const c = window.inputController.deref();
        return c.state.regionIndex.size === count && [...c.state.regionIndex.values()].every(r => r.representations.length)
            && !c.plugin.state.data.behaviors.isUpdating.value;
    }, layers ? 4 : 2);
    await page.evaluate(() => {
        const c = window.inputController.deref();
        c.setPanelMode("navigate", true);
        if (!c.groupPanel.openSection("regions")) throw Error("Missing Regions tab");
    });
    await page.locator('[data-molsysviewer-region-card="first"]').waitFor();
    if (layers) {
        await layers.ready(page, config.viewer_root, comparison);
        report.beforeLayers = await page.evaluate(layers.snapshot);
        assert.equal(!!report.beforeLayers.partner, comparison);
    }
    await page.evaluate(install);
    report.scene = await page.evaluate(() => window.stripProbe.snapshot());
    const actions = report.actions = [];
    async function trial(kind, start, points) {
        report.stage = kind;
        const pt = await page.evaluate(([kind, start]) => window.stripProbe.arm(kind, start), [kind, start]);
        if (kind === "range") {
            await page.mouse.move(...points[start]);
            await page.mouse.down();
            try { await page.mouse.move(...points[start + 1], { steps: 2 }); }
            finally { await page.mouse.up(); }
        } else await page.mouse.click(...pt);
        const row = await page.evaluate(() => window.stripProbe.result());
        actions.push(row);
        assert.ok(row.active && row.frame === 0 && row.bytes <= 1_171_167_496, JSON.stringify(row));
        if (kind === "range") {
            const tag = start ? "second" : "first";
            const expected = report.scene.regions.find(r => r.tag === tag).indices;
            assert.deepEqual(row.preview, [start, start + 1]);
            assert.deepEqual(row.atoms, expected);
            assert.deepEqual(row.marked, expected);
            if (layers) {
                row.partner = await page.evaluate(layers.markers);
                assert.deepEqual(row.partner.atoms, comparison ? expected : []);
            }
        }
        return row.points;
    }
    for (let i = 0; i < 102; i++) {
        const points = await trial("system", i % 2);
        await trial("range", i % 2, points);
        await trial("regions", i % 2);
        if ((i - 1) % 25 === 0) console.log("Studio", i - 1, Math.round(actions.at(-2).ready - actions.at(-2).up));
    }
    report.after = await page.evaluate(() => {
        const after = window.stripProbe.snapshot();
        window.stripProbe.stop();
        return after;
    });
    if (layers) report.afterLayers = await page.evaluate(layers.snapshot);
    await run(2);
}
