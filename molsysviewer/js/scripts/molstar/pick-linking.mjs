// #39. Mol* 5.13.1 links scene variants together, but finalizes each
// cold pick program before linking the next one. Submit just the requested
// pick variants together, after the native caller has decided to identify.
const finalize = "        return this.webgl.resources.finalizePrograms(variants, isSynchronous);";
export const pickLinking = {
  target: "lib/mol-canvas3d/helper/shader-manager.js",
  edits: [[finalize,
    `        if (isSynchronous && variants?.length === 1 && variants[0] === 'pick' && this.webgl.extensions.parallelShaderCompile) {
            this.webgl.resources.linkPrograms(variants);
        }
${finalize}`]],
};
