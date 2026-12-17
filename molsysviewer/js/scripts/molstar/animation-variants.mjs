// #39. Backport the static vertex guards from Mol* 4937a3ff2 (MIT).
// Retain the 5.13.1 uniforms, texture layout and tumble seed. The layer
// can add displacement even when the uniform amplitude is zero.
export const animationVariants = [
  {
    target: "lib/mol-geo/geometry/animation.js",
    edits: [
      ["export function createAnimationValues(props) {\n    return {",
       `export function createAnimationValues(props) {
    return {
        dWiggleAnimation: ValueCell.create(props.wiggleAmplitude > 0),
        dTumbleAnimation: ValueCell.create(props.tumbleAmplitude > 0),`],
      ["export function updateAnimationValues(values, props) {",
       `export function updateAnimationValues(values, props) {
    ValueCell.updateIfChanged(values.dWiggleAnimation, props.wiggleAmplitude > 0);
    ValueCell.updateIfChanged(values.dTumbleAnimation, props.tumbleAmplitude > 0);`],
    ],
  },
  {
    target: "lib/mol-gl/renderable/schema.js",
    edits: [
      ["export const AnimationSchema = {",
       `export const AnimationSchema = {
    dWiggleAnimation: DefineSpec('boolean'),
    dTumbleAnimation: DefineSpec('boolean'),`],
    ],
  },
  {
    target: "lib/mol-gl/shader/chunks/common-animation.glsl.js",
    edits: [
      ["    if (!uEnableAnimation) return pos;",
       "    #if defined(dWiggleAnimation) || defined(dWiggle)\n    if (!uEnableAnimation) return pos;"],
      ["\n    return pos;", "\n    #endif\n    return pos;"],
      ["    if (!uEnableAnimation) return transform;",
       "    #ifdef dTumbleAnimation\n    if (!uEnableAnimation) return transform;"],
      ["\n    return transform;", "\n    #endif\n    return transform;"],
    ],
  },
];
