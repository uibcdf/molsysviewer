// #39. A screen pick reads the entire viewport, but its result closure
// captures one pixel. Retarget that closure before consuming a moved hover.
// The native helper reuses the pending buffers while the scene stays clean.
const request = "        if (xyChanged) {\n            this.pickData = this.canvasAsyncIdentify(this.getTarget());";
const poll = "        if (this.pickData) {";
const modify = "        this.modifiers = modifiers;\n        this.events.hover.next(";
export const hoverTarget = {
  target: "lib/mol-canvas3d/helper/interaction-events.js",
  edits: [
    ["    handleMove() {",
     `    molsysviewerScreenHover() {
        return !this.ray && !this.props.convertCoordsToRay && !this.input.pointerLock;
    }
    molsysviewerScreenMoved() {
        return this.molsysviewerReenter || this.startX !== this.endX || this.startY !== this.endY;
    }
    handleMove() {`],
    [request,
     `        if (xyChanged || (this.molsysviewerReenter && this.molsysviewerScreenHover())) {
            this.molsysviewerReenter = false;
            this.pickData = this.canvasAsyncIdentify(this.getTarget());`],
    [poll,
     `        if (this.pickData && !this.isInteracting && this.molsysviewerScreenHover() && this.molsysviewerScreenMoved()) {
            if (t - this.prevT <= 1000 / this.props.maxFps) return;
            this.prevT = t;
            this.handleMove();
        }
${poll}`],
    ["    leave() {",
     `    leave() {
        if (this.molsysviewerScreenHover()) {
            this.pickData = undefined;
            this.molsysviewerReenter = true;
        }`],
    // Drag updates startX/Y independently. Do not revive a pre-drag hover.
    ["            this.isInteracting = true;",
     `            this.isInteracting = true;
            if (this.molsysviewerScreenHover()) this.pickData = undefined;`],
    [modify,
     `        this.modifiers = modifiers;
        if (this.molsysviewerScreenHover() && (this.molsysviewerScreenMoved() || this.pickData)) return;
        this.events.hover.next(`],
  ],
};
