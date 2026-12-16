// #356. Only BasicData keys in this cache need a weak lifetime.
// Keep native component extraction and the generic memoize1 unchanged.
export const componentCache = {
  target: "lib/mol-model-formats/structure/basic/properties.js",
  edits: [
    ["const getUniqueComponentNames = memoize1((data) => {", [
      "const uniqueComponentNamesCache = new WeakMap();",
      "const getUniqueComponentNames = (data) => {",
      "    if (uniqueComponentNamesCache.has(data)) return uniqueComponentNamesCache.get(data);",
    ].join("\n")],
    ["    return uniqueNames;\n});", [
      "    uniqueComponentNamesCache.set(data, uniqueNames);",
      "    return uniqueNames;",
      "};",
    ].join("\n")],
  ],
};
