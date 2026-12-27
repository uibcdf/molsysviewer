// Run inside the real Qt, notebook or file controller. The native pick
// buffer, canvas bounds and frontmost DOM node must all agree on the hit.
window.referenceHit = function referenceHit(c) {
    const pane = c?.comparison?.pane;
    if (!pane?.didDraw.value || !c.comparison.structure) return null;
    const canvas = c.plugin.canvas3dContext.canvas;
    const rect = canvas.getBoundingClientRect();
    for (const unit of c.comparison.structure.units) for (const atom of unit.elements) {
        const xyz = unit.conformation.position(atom, [0, 0, 0]);
        const pixel = pane.camera.project([0, 0, 0, 0], xyz);
        const x = Math.round(rect.left + pixel[0] / pane.input.pixelRatio);
        const y = Math.round(rect.bottom - pixel[1] / pane.input.pixelRatio);
        if (x <= rect.left + rect.width / 2 || document.elementFromPoint(x, y) !== canvas) continue;
        const loci = pane.getLoci(pane.identify([x - rect.left, y - rect.top])?.id).loci;
        if (loci.kind === "element-loci" && loci.elements[0]?.unit.model === unit.model) return { x, y };
    }
    return null;
};
