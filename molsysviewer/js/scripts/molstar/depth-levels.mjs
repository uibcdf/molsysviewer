// #39. On restore the resource manager has already recreated these handles.
// Release the superseded levels exactly as setViewport does on a resize.
const reset = "        this.frameLag = 0;\n        this.levelData.length = 0;";
export const depthLevels = {
  target: "lib/mol-canvas3d/passes/hi-z.js",
  edits: [[reset, `        this.frameLag = 0;
        for (const td of this.levelData) {
            td.framebuffer.destroy();
            td.texture.destroy();
        }
        this.levelData.length = 0;`]],
};
