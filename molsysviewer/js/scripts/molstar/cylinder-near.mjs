// MolI/molsysviewer#39. Adapt the near-plane guard in Mol* 59fa18bd3
// to the ordinary (non-reversed) 5.13.1 WebGL clip space. Only the
// proxy is clamped. The fragment shader still rejects true hits outside
// the near and far limits and writes the analytical surface depth.
export const cylinderNear = {
  target: "lib/mol-gl/shader/cylinders.vert.js",
  edits: [[
    `        mvPosition.z -= 2.0 * (length(vEnd - vStart) + vSize); // avoid clipping
        gl_Position.z = (uProjection * mvPosition).z;`,
    "        gl_Position.z = -gl_Position.w;",
  ]],
};
