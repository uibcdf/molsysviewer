/** Measure actual native colours and accept atom samples only after five real canvas picks. */
import type { Page } from "playwright";

export async function gallerySites(page: Page, scene: any) {
    return page.evaluate(scene => {
        const w = window as any, c = w.c;
        const { atoms, structures } = scene.messages.find((m: any) => m.op === "load_molsys_payload").payload;
        const pass = c.plugin.helpers.viewportScreenshot.imagePass;
        if (pass.width !== 2400 || pass.height !== 1800) throw new Error("Expected a 300 ppi image camera");
        const data = (ref: string) => c.plugin.state.data.cells.get(ref).obj.data;
        const region = c.state.regionIndex.get(scene.region);
        const source = c.getStructureData();
        const lining = data(region.component);
        const indices = new Set<number>();
        const colors = (scope: string, structure: any, refs: Iterable<string>) => [...refs].map(ref => {
            const cell = c.plugin.state.data.cells.get(ref);
            const { repr, sourceData } = data(ref);
            const type = cell.params.values.type.name;
            const theme = cell.params.values.colorTheme.name;
            const rows = [];
            if (!repr.state.visible) throw new Error("Hidden representation");
            for (const unit of (sourceData ?? structure).units) {
                for (const element of unit.elements) {
                    const atom = unit.model.atomicHierarchy.atomSourceIndex.value(element);
                    const location = { kind: "element-location", structure: sourceData ?? structure, unit, element };
                    const color = Number(repr.theme.color.color(location, false));
                    rows.push([atom, color]);
                    if (scope === "lining" || atoms.group_type[atom] !== "amino acid") indices.add(atom);
                }
            }
            return { scope, type, theme, rows };
        });
        const themes = [...colors("global", source, c.state.globalReprs), ...colors("lining", lining, region.representations)];
        const sites = [];
        const canvas = c.plugin.canvas3dContext.canvas;
        const rect = canvas.getBoundingClientRect();
        for (const atom of [...indices].sort((a, b) => a - b)) {
            const xyz = structures[0].coordinates[atom];
            const [x, py, z, depth] = pass._camera.project([], xyz), y = pass.height - py;
            if (!(x >= 4 && y >= 4 && x < pass.width - 4 && y < pass.height - 4 && depth > 0 && z > 0 && z < 1)) continue;
            const center = w.Harness.projectScenePosition(c, xyz);
            const factor = pass.height / rect.height;
            if (Math.abs(pass.width / 2 + (center.x - rect.left - rect.width / 2) * factor - x) > 0.5
                || Math.abs((center.y - rect.top) * factor - y) > 0.5) throw new Error("Mismatched image projection");
            const hits = [[0, 0], [2, 0], [-2, 0], [0, 2], [0, -2]].map(offset => {
                const { point, target } = w.Harness.pickScenePosition(c, xyz, offset);
                return document.elementFromPoint(point.x, point.y) === canvas ? target?.atom_index ?? null : null;
            });
            sites.push({ atom, x, y, hits });
        }
        return { themes, sites };
    }, scene);
}
