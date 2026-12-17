// MolI/molsysviewer#39. Each Update Tree gets a fresh progress context.
// Start its normal reporting interval before the first visual of a moving
// cut. A parent task has a different clock. Do not change global progress,
// the queue, cancellation, or the focus behavior update.
export const sectionProgress = [
  {
    target: "lib/mol-plugin-state/manager/structure/component.js",
    edits: [
      ["async setOptions(options) {", "async setOptions(options, motion) {"],
      ["            await update.commit();",
       "            await update.commit(motion === 'msv-section-motion' ? { msvSectionMotion: true } : undefined);"],
    ],
  },
  {
    target: "lib/mol-state/state.js",
    edits: [
      ["            const removed = await this.updateQueue.enqueue(params);",
       `            if (options?.msvSectionMotion === true) taskCtx.update('Moving section', true);
            const removed = await this.updateQueue.enqueue(params);`],
    ],
  },
];
