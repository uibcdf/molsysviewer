// #39. Mol* 5.13.1 links compute variants on acquisition. Match the define
// order and non-enumerable variant in createProgramVariant. Drop the borrowed
// reference immediately. The native cache owns the program through disposal.
const declaration = "export class MarkingPass {";
export const markingPreparation = {
  target: "lib/mol-canvas3d/passes/marking.js",
  edits: [[declaration, declaration + `
    molsysviewerPrepareSsao() {
        const schema = { ...OverlaySchema };
        Object.defineProperty(schema, 'dRenderVariant', { value: DefineSpec('string') });
        const program = this.webgl.resources.program({
            dMarkingShading: ValueCell.create('ssao'),
            dRenderVariant: ValueCell.create('compute')
        }, OverlayShaderCode, schema);
        program.destroy();
    }`]],
};
