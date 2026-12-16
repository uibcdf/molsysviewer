/** Verify native mesh groups and real pointer picks on a calibrated channel. */
import assert from "node:assert/strict";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "./e2e-browser";

const browser = await chromium.launch();
try {
    const page = await browser.newPage({ viewport: { width: 1100, height: 850 } });
    const errors: string[] = [];
    page.on("pageerror", e => errors.push(String(e)));
    page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
    await page.setContent('<div id="root" style="position:relative;width:1000px;height:800px"></div>');
    await page.addScriptTag({ path: resolve(dirname(fileURLToPath(import.meta.url)), "harness.bundle.js") });
    const colors = [0x226699, 0xff3355, 0x00aabb, 0x88aa44];
    const result = await page.evaluate(async colors => {
        const w = window as any;
        w.events = [];
        const c = w.c = await w.Harness.createController("root", undefined, (event: any) => w.events.push(event));
        const apply = (msg: any) => c.handleMessage(msg, { throwOnError: true });
        const atoms = { atom_id: [1, 2, 3, 4], element_symbol: ["C", "C", "C", "C"],
            residue_id: [1, 1, 1, 1], residue_name: ["ALA", "ALA", "ALA", "ALA"], chain_id: ["A", "A", "A", "A"] };
        const coordinates = [[-3,-1.5,0], [3,-1.5,0], [3,1.5,0], [-3,1.5,0]];
        await apply({ op: "load_molsys_payload", payload: { atoms, structures: [{ coordinates }] } });
        const path = { colors, radii: [2, 0.5, 2, 1], entity_refs: [7, 4, 9, 1].map(station => ({ path: "A", station })) };
        const centers = (y: number) => [-6, -2, 2, 6].map(x => [x, y, 0]);
        await apply({ op: "add_channel_tube", options: { ...path, tag: "route", centers: centers(4.5), smoothing_subdivisions: 2 } });
        await apply({ op: "add_rings", options: { ...path, tag: "sections", centers: centers(-4.5),
            normals: colors.map(() => [1, 0, 0]), thickness: [0.15, 0.15, 0.15, 0.15] } });
        await apply({ op: "add_triangle_faces", options: { tag: "mouth", atom_triplets: [[0, 1, 2], [0, 2, 3]],
            colors: [0xff8800, 0x3399aa], entity_refs: [{ face: 27 }, { face: 8 }], draw_edges: true, edge_radius: 0.12, alpha: 0.6 } });
        await apply({ op: "add_triangle_faces", options: { tag: "mesh", atom_triplets: [[0, 1, 2]],
            vertices: [[[4, -1, 0], [7, -1, 0], [5.5, 1, 0]]], entity_refs: [{ face: 51 }] } });
        await apply({ op: "set_camera_snapshot", snapshot: { target: [0, 0, 0], position: [0, 0, 26], up: [0, 1, 0] }, duration_ms: 0 });
        const inspect = (tag: string) => {
            const [{ ref }] = w.Harness.inspectTaggedRefs(c, "shape", tag);
            const { repr } = c.plugin.state.data.cells.get(ref).obj.data;
            const { shape } = repr.getAllLoci()[0], m = shape.geometry;
            const xyz = m.vertexBuffer.ref.value, groups = m.groupBuffer.ref.value.slice(0, m.vertexCount);
            const ids = Array.from(new Set<number>(groups));
            let lastX = -Infinity, neck = 0, maxSpan = 0;
            for (let i = 0; i < m.vertexCount; i++) {
                const x = xyz[3 * i];
                lastX = Math.max(lastX, x);
                if (Math.abs(x + 2) < 1e-5) neck = Math.max(neck, Math.hypot(xyz[3 * i + 1] - 4.5, xyz[3 * i + 2]));
                maxSpan = Math.max(maxSpan, Math.abs(x - centers(0)[groups[i]][0]));
            }
            return { colors: ids.map(i => shape.getColor(i, 0)), lastX, neck, maxSpan };
        };
        return { route: inspect("route"), sections: inspect("sections") };
    }, colors);
    assert.deepEqual(result.route.colors, colors);
    assert.deepEqual(result.sections.colors, colors);
    assert.equal(result.route.lastX, 6);
    assert.ok(Math.abs(result.route.neck - 0.5) < 1e-5);
    assert.ok(result.sections.maxSpan < 0.151);
    const checkPick = async (tag: string, xyz: number[], ref: object, indices: number[]) => {
        const hit = await page.waitForFunction(({ tag, xyz }) => {
            const w = window as any;
            const pick = w.Harness.pickScenePosition(w.c, xyz);
            if (pick.owner?.tag === tag) return { ...pick.point, start: w.events.length };
        }, { tag, xyz }, { timeout: 10000 });
        const { x, y, start } = await hit.jsonValue();
        await page.mouse.click(x, y);
        const event = await page.waitForFunction(({ tag, start }) => (window as any).events.slice(start)
            .find((e: any) => e.event === "interaction_click" && e.tag === tag), { tag, start }, { timeout: 5000 });
        const pick = await event.jsonValue();
        assert.deepEqual(pick.entity_ref, ref);
        assert.deepEqual(pick.atom_indices, indices);
        console.log("[Channel profile]", pick.shape_name, pick.entity_ref, pick.atom_indices);
    };
    await checkPick("route", [-2, 4.5, 0], { path: "A", station: 4 }, []);
    await checkPick("sections", [2, -4.5, 2], { path: "A", station: 9 }, []);
    await checkPick("mouth", [-1, 0.5, 0], { face: 8 }, [0, 2, 3]);
    await checkPick("mouth", [0, 1.5, 0], { face: 8 }, [2, 3]);
    await checkPick("mesh", [5.5, 0, 0], { face: 51 }, []);
    // A restored or moved section draws a translucent disc in front of the
    // channel. Only its two DOM handles should intercept pointer gestures.
    for (const z of [0.2, 0.3]) {
        const disc = await page.evaluate(async z => {
            const w = window as any, c = w.c;
            await c.handleMessage({ op: "set_sections", sections: [
                { tag: "cut", point: [0, 0, z], normal: [0, 0, 1], invert: false },
            ] }, { throwOnError: true });
            const [{ ref }] = w.Harness.inspectTaggedRefs(c, "shape", "__msv_sgizmo_cut");
            const { repr } = c.plugin.state.data.cells.get(ref).obj.data;
            return repr.renderObjects.map(({ state }: any) => [state.visible, state.pickable]);
        }, z);
        assert.deepEqual(disc, [[true, false]]);
        await checkPick("mouth", [-1, 0.5, 0], { face: 8 }, [0, 2, 3]);
    }
    await page.evaluate(() => (window as any).c.handleMessage({ op: "set_sections", sections: [] }));
    // Change representation without reusing any of the previous hit tags.
    await page.evaluate(async () => {
        const c = (window as any).c;
        for (const tag of ["route", "sections"]) await c.handleMessage({ op: "clear_shapes_by_tag", tag });
        for (const [style, y] of [["surface", 4.5], ["rings", -4.5]] as const) {
            await c.handleMessage({ op: "add_channel_tube", options: {
                tag: style, tube_style: style, centers: [-6, -2, 2, 6].map(x => [x, y, 0]),
                radii: [2, 0.5, 2, 1], color_by: "radius", palette: [0xff3355, 0x117744],
                entity_refs: [7, 4, 9, 1].map(station => ({ path: "A", station })),
            } }, { throwOnError: true });
        }
    });
    await checkPick("rings", [2, -4.5, 2], { path: "A", station: 9 }, []);
    await checkPick("surface", [2, 4.5, 0], { path: "A", station: 9 }, []);
    await page.evaluate(async () => {
        const c = (window as any).c;
        await c.handleMessage({ op: "clear_shapes_by_tag", tag: "surface" });
        await c.handleMessage({ op: "add_channel_tube", options: {
            tag: "joint", centers: [-6, 0, 0, 6].map(x => [x, 4.5, 0]), radii: [1, 1, 1, 1],
            entity_refs: [10, 319, 187, 20].map(station => ({ station })), smoothing_subdivisions: 3,
        } }, { throwOnError: true });
    });
    await checkPick("joint", [-1.5, 4.5, 0], { station: 319 }, []);
    await checkPick("joint", [1.5, 4.5, 0], { station: 187 }, []);
    await page.evaluate(() => (window as any).c.dispose());
    assert.deepEqual(errors, []);
} finally {
    await browser.close();
}
