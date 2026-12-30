import { PluginContext } from "molstar/lib/mol-plugin/context.js";
import { DefaultPluginSpec } from "molstar/lib/mol-plugin/spec.js";
import { StructureElement } from "molstar/lib/mol-model/structure.js";
import { OrderedSet } from "molstar/lib/mol-data/int.js";

// One carbon, one representation and one selection. No Jupyter or MolSysViewer.
const pdb = "HETATM    1  C1  LIG A   1       1.250   2.000   3.000  1.00 10.00           C  \nEND\n";

export async function run(marking: boolean) {
    const host = document.querySelector<HTMLDivElement>("#stage")!;
    const element = document.createElement("canvas");
    element.style.cssText = "width:100%;height:100%;display:block";
    host.appendChild(element);
    const plugin = new PluginContext(DefaultPluginSpec());
    await plugin.init();
    try {
        if (!await plugin.initViewerAsync(element, host)) throw Error("Mol* initialization failed");
        const canvas = plugin.canvas3d!, gl = canvas.webgl.gl;
        const debug = gl.getExtension("WEBGL_debug_renderer_info");
        const renderer = gl.getParameter(debug!.UNMASKED_RENDERER_WEBGL);
        if (!/Vulkan.*NVIDIA.*RTX 2080 Ti/.test(renderer)) throw Error("Unexpected renderer: " + renderer);

        const events: { event: string; time: number }[] = [];
        element.addEventListener("webglcontextlost", () => events.push({ event: "lost", time: performance.now() }));
        element.addEventListener("webglcontextrestored", () => events.push({ event: "restored", time: performance.now() }));

        const builders = plugin.builders.structure;
        const raw = await plugin.builders.data.rawData({ data: pdb });
        const trajectory = await builders.parseTrajectory(raw, "pdb");
        const model = await builders.createModel(trajectory, { modelIndex: 0 });
        const structure = await builders.createStructure(model, { name: "model", params: {} });
        const component = await builders.tryCreateComponentStatic(structure, "all");
        const data = structure.cell!.obj!.data;
        if (!component || data.elementCount !== 1) throw Error("Expected one atom");
        await builders.representation.addRepresentation(component, { type: "spacefill", color: "element-symbol" });

        canvas.setProps({ marking: { enabled: marking } });
        canvas.commit(true);
        canvas.requestCameraReset({ durationMs: 0 });
        canvas.requestDraw();
        const deadline = performance.now() + 12000;
        while (!canvas.didDraw.value || !canvas.getRenderObjects().length || canvas.camera.transition.inTransition) {
            if (performance.now() > deadline) throw Error("First native draw timed out");
            await new Promise(resolve => requestAnimationFrame(resolve));
        }
        if (gl.isContextLost() || events.length) throw Error("Context lost before selection");

        let first: number | undefined;
        const subscription = canvas.didDraw.subscribe(() => {
            const marked = canvas.getRenderObjects().some(object =>
                object.values.tMarker?.ref.value.array.some((value: number) => value & 2));
            if (marked) first ??= performance.now();
        });
        try {
            const indices = OrderedSet.ofSingleton(0 as StructureElement.UnitIndex);
            const loci = StructureElement.Loci(data, [{ unit: data.units[0], indices }]);
            plugin.managers.interactivity.lociSelects.select({ loci }, false);
            // Allow the browser to deliver asynchronous context events after didDraw.
            await new Promise(resolve => setTimeout(resolve, 1500));
            return { renderer, marking, atoms: data.elementCount, objects: canvas.getRenderObjects().length,
                selected: plugin.managers.structure.selection.getStructure(data)?.elementCount,
                first, events, lost: gl.isContextLost(), occlusion: canvas.props.postprocessing.occlusion.name };
        } finally {
            subscription.unsubscribe();
        }
    } finally {
        plugin.dispose();
    }
}
