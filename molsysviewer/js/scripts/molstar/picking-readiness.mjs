// #389. A clean scene can still have a pending asynchronous pick read.
const identify = "    identify(x, y, camera, frame) {\n        this.prepare();\n        if (this.dirty) {";
// #427. A screen pick belongs to one pixel layout, even when two layouts
// have the same area. Release the old fence before changing the read arrays.
const resize = "        if (pickWidth !== this.pickWidth || pickHeight !== this.pickHeight) {";
const poll = `        return {
            tryGet: () => {
                const status = this.buffers.check();`;
export const pickingReadiness = {
  target: "lib/mol-canvas3d/helper/pick-helper.js",
  edits: [
    [identify, identify.replace("if (this.dirty)", "if (this.dirty || !this.buffers.ready)")],
    [resize,
     `        const layout = this.molsysviewerPickLayout;
        if (!layout || layout.ratio !== this.pickRatio || !Viewport.equals(layout, this.viewport)) {
            this.molsysviewerPickLayout = { x, y, width, height, ratio: this.pickRatio };
            if (this.buffers.fenceSync !== null) this.webgl.gl.deleteSync(this.buffers.fenceSync);
            this.buffers.reset();`],
    // An old closure must never poll a replacement fence, including A -> B -> A.
    [poll,
     `        const layout = this.molsysviewerPickLayout;
        return {
            tryGet: () => {
                if (layout !== this.molsysviewerPickLayout) return;
                const status = this.buffers.check(!this.dirty);`],
  ],
};
