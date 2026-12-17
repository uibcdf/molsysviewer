// #39. The native cache keeps programs for reuse until context disposal.
// Track live render items on its private entry so abandoned variants leave
// the submission queue without evicting the program or changing shader keys.
export const pendingPrograms = {
  target: "lib/mol-gl/webgl/resources.js",
  edits: [
    [`        if (program.variant !== 'compute') {
            pendingPrograms.add(program);
        }
        return wrap('program', program);
    }, (program) => {`,
     `        return { program: wrap('program', program), users: 0 };
    }, ({ program }) => {`],
    ["            return wrapCached(programCache.get({ defineValues, shaderCode, schema }));",
     `            const ref = programCache.get({ defineValues, shaderCode, schema });
            const entry = ref.value;
            const { program } = entry;
            entry.users += 1;
            if (entry.users === 1 && program.variant !== 'compute' && !program.isReady()) {
                pendingPrograms.add(program);
            }
            let released = false;
            return {
                ...program,
                destroy: () => {
                    if (released) return;
                    released = true;
                    ref.free();
                    entry.users -= 1;
                    if (entry.users === 0) pendingPrograms.delete(program);
                }
            };`],
  ],
};
