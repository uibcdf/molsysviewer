import type { PluginContext } from "molstar/lib/mol-plugin/context";

/** Start linking after the last dock inset. Mol* still owns drawing and finalization. */
export function prepareMarking(plugin: PluginContext): void {
    const canvas = plugin.canvas3d;
    if (!canvas?.webgl.extensions.parallelShaderCompile || canvas.webgl.isContextLost
        || !canvas.props.marking.enabled) return;

    canvas.webgl.resources.linkPrograms(["marking"]);
    const { renderer, postprocessing, illumination } = canvas.props;
    if (!renderer.colorMarker || !(renderer.highlightStrength > 0 || renderer.selectStrength > 0)
        || illumination.enabled || !postprocessing.enabled || postprocessing.occlusion.name !== "on") return;

    const draw = plugin.canvas3dContext?.passes.draw;
    if (!draw) return;
    // Only the reviewed MolSysViewer build adds this method. A plain Mol*
    // consumer keeps the public link request and acquires the overlay on use.
    const marking: typeof draw.marking & { molsysviewerPrepareSsao?(): void } = draw.marking;
    marking.molsysviewerPrepareSsao?.();
}
