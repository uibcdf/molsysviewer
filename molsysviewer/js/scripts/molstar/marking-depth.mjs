// MolI/molsysviewer#433. ANGLE Vulkan can fail to create the marking
// pipeline when this lookup is nested under uMarkingDepthTest. Keep the
// mask comparison conditional and sample the same texel in the mask branch.
export const markingDepth = {
  target: "lib/mol-gl/shader/chunks/apply-marking.glsl.js",
  edits: [[
    `    if (uMarkingDepthTest) {
        float markingDepth = unpackRGBAToDepthWithAlpha(texture2D(tDepth, gl_FragCoord.xy / uDrawingBufferSize)).x;`,
    `    vec4 markingDepthSample = texture2D(tDepth, gl_FragCoord.xy / uDrawingBufferSize);
    if (uMarkingDepthTest) {
        float markingDepth = unpackRGBAToDepthWithAlpha(markingDepthSample).x;`,
  ]],
};
