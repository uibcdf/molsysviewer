// #389. A clean scene can still have a pending asynchronous pick read.
const identify = "    identify(x, y, camera, frame) {\n        this.prepare();\n        if (this.dirty) {";
export const pickingReadiness = {
  target: "lib/mol-canvas3d/helper/pick-helper.js",
  edits: [
    [identify, identify.replace("if (this.dirty)", "if (this.dirty || !this.buffers.ready)")],
    // Only a still-current screen pick can keep waiting for its original GPU read.
    ["const status = this.buffers.check();", "const status = this.buffers.check(!this.dirty);"],
  ],
};
