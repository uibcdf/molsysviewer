// MolI/molsysviewer#39. A representation can publish new clip cells before
// its render item is updated. The private renderValues copy also feeds
// getClipInfo(), so its count, variant and six uniforms must advance together.
// BaseGeometry replaces these arrays on update. Share the existing value
// boxes until the next render-item update, including for merged geometry.
export const clipState = {
  target: "lib/mol-gl/webgl/render-item.js",
  edits: [
    ["import { ValueCell } from '../../mol-util/index.js';",
     "import { ValueCell, ValueRef } from '../../mol-util/index.js';"],
    ["    const { attributeValues, defineValues, textureValues, materialTextureValues, uniformValues, materialUniformValues, bufferedUniformValues } = splitValues(schema, values);",
     `    const clipCells = values.dClipObjectCount && values.uObjectId ? [
        'dClipObjectCount', 'dClipVariant', 'uClipObjectType', 'uClipObjectInvert',
        'uClipObjectPosition', 'uClipObjectRotation', 'uClipObjectScale', 'uClipObjectTransform'
    ].map(key => {
        const source = values[key];
        const current = ValueRef.create(source.ref);
        values[key] = current;
        return { source, current };
    }) : undefined;
    const { attributeValues, defineValues, textureValues, materialTextureValues, uniformValues, materialUniformValues, bufferedUniformValues } = splitValues(schema, values);`],
    ["            resetValueChanges(valueChanges);",
     `            resetValueChanges(valueChanges);
            if (clipCells) {
                for (const { source, current } of clipCells) ValueRef.set(current, source.ref);
            }`],
  ],
};
