/** Inspect the live Mol* layers without requesting an extra draw. */
import { createRequire } from "node:module";
import { join } from "node:path";

export async function ready(page, root, comparison, { readPicks = false } = {}) {
    if (comparison || readPicks) {
        // Use the installed Mol* implementation for both interval and array loci.
        const js = join(root, "molsysviewer", "js");
        const req = createRequire(join(js, "package.json"));
        const helper = req("esbuild").buildSync({
            stdin: {
                contents: 'import { OrderedSet } from "molstar/lib/mol-data/int"; window.localIndices = OrderedSet.toArray;',
                resolveDir: js,
            },
            bundle: true, write: false, platform: "browser", format: "iife",
        });
        await page.addScriptTag({ content: helper.outputFiles[0].text });
    }
    await page.waitForFunction(compare => {
        const c = window.inputController.deref(), cells = c.plugin.state.data.cells;
        const shapes = [...cells.values()].filter(x => x.obj?.data?.sourceData?.tag === "neighbors");
        const labels = Array.from(c.annotations.refsByTag.get("ring-label") ?? [], ref => cells.get(ref))
            .filter(x => x?.obj?.data?.repr);
        if (shapes.length !== 1 || labels.length !== 1 || [...shapes, ...labels].some(x => x.state.isHidden)) return false;
        if (compare && (!c.comparison.pane?.reprCount.value || !c.comparison.pane.didDraw.value ||
                c.comparison.structure?.elementCount !== 1441)) return false;
        return !c.plugin.state.data.behaviors.isUpdating.value && !c.plugin.canvas3d.camera.transition.inTransition;
    }, comparison);
}

export function snapshot() {
    const c = window.inputController.deref(), cells = c.plugin.state.data.cells, cmp = c.comparison;
    const edges = [...cells.values()].find(cell =>
        cell.obj?.data?.sourceData?.tag === "neighbors" && !cell.state.isHidden).obj.data;
    const region = tag => cells.get(c.state.regionIndex.get(tag).representations[0]).obj.data.repr;
    const geometry = repr => repr.renderObjects.map(obj => [obj.type, obj.values.drawCount.ref.value, obj.state.visible]);
    const pane = p => ({
        viewport: [p.camera.viewport.x, p.camera.viewport.width, p.camera.viewport.height],
        width: p.webgl.gl.drawingBufferWidth, camera: p.camera.getSnapshot(), near: p.camera.near, far: p.camera.far,
        draw: p.didDraw.value, resources: p.webgl.resources.getByteCounts(),
    });
    // Plain atom labels are native structure measurements. Locate the representation by ref.
    const nodes = Array.from(c.annotations.refsByTag.get("ring-label"), ref => cells.get(ref));
    const native = nodes.find(x => x?.obj?.data?.repr && !x.state.isHidden);
    const summary = c.annotationSummaries.find(item => item.tag === "ring-label");
    const result = {
        main: pane(c.plugin.canvas3d),
        label: {
            tag: summary.tag, text: summary.text, kind: summary.kind, custom: native.transform.params.customText,
            atoms: c.annotations.specsByTag.get("ring-label")?.atom_indices,
            geometry: geometry(native.obj.data.repr).filter(([, n, visible]) => visible && n > 0).map(([kind]) => kind),
        },
        lining: geometry(region("lining")),
        colours: region("ring").renderObjects.map(({ type, values }) =>
            [type, values.dColorType?.ref.value, Array.from(values.tColor.ref.value.array.slice(0, 18))]),
        links: edges.sourceData.links.map(({ start, end, indexedEdge }) => [start, end, indexedEdge]),
        edges: geometry(edges.repr),
    };
    const reference = cmp.structure?.models[0];
    if (reference) {
        const { atomSourceIndex: idx, atoms } = reference.atomicHierarchy, { x, y, z } = reference.atomicConformation;
        result.partner = {
            ...pane(cmp.pane), pairs: cmp.reference.atom_pairs, sync: cmp.settings.sync_cameras,
            representation: cmp.reference.representation,
            atoms: Array.from({ length: idx.rowCount }, (_, i) =>
                [idx.value(i), atoms.label_atom_id.value(i), x[i], y[i], z[i]]),
        };
    }
    return result;
}

export function markers() {
    const { comparison } = window.inputController.deref(), pane = comparison.pane;
    const atoms = [];
    for (const obj of pane?.getRenderObjects() ?? []) {
        const v = obj.values, groups = v.uGroupCount.ref.value, buffer = v.tMarker.ref.value.array;
        for (let i = 0; i < groups * v.instanceCount.ref.value; i++) {
            // Mol* stores highlight in bit 0 and selection in bit 1.
            if (!(buffer[i] & 2)) continue;
            const pick = { objectId: obj.id, groupId: i % groups, instanceId: Math.floor(i / groups) };
            const { loci } = pane.getLoci(pick);
            for (const { unit, indices } of loci.elements) {
                for (const index of window.localIndices(indices)) {
                    atoms.push(unit.model.atomicHierarchy.atomSourceIndex.value(unit.elements[index]));
                }
            }
        }
    }
    return { stored: comparison.selectedAtoms, atoms: atoms.sort((a, b) => a - b) };
}
