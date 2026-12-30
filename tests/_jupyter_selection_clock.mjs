/** Observe one controller on the page clock, without requesting an extra frame. */
export function observeSelection(id) {
    const c = window.__captureControllers.find(v => !v.disposed && v.model.get("runtime_viewer_id") === id);
    const model = c.model, canvas = c.plugin.canvas3d;
    const original = c.handleMessage, send = model.send;
    const completed = [];
    let pending;
    const now = () => performance.now();
    const incoming = event => {
        const msg = event?.payload ?? event;
        if (msg.op === "set_active_selection") {
            if (pending) throw Error("Overlapping selection");
            pending = {atoms: msg.atom_indices, received: now()};
        }
        if (pending && msg.op === "request_visual_state") {
            pending.request = now();
            pending.id = msg.request_id;
        }
    };
    model.on("msg:custom", incoming);
    c.handleMessage = async function (msg, ...args) {
        if (msg.op !== "set_active_selection") return original.call(this, msg, ...args);
        const row = pending;
        if (!row) throw Error("Missing incoming selection");
        row.apply = now();
        const result = await original.call(this, msg, ...args);
        row.applied = now();
        return result;
    };
    const draw = canvas.didDraw.subscribe(() => {
        if (!pending || pending.apply === undefined) return;
        const stamp = now();
        const selected = c.plugin.managers.structure.selection.getStructure(c.getStructureData());
        const atoms = selected?.units.flatMap(u => Array.from(u.elements,
            i => u.model.atomicHierarchy.atomSourceIndex.value(i))) ?? [];
        if (atoms.length !== 1 || atoms[0] !== pending.atoms[0]) return;
        const marked = canvas.getRenderObjects().filter(obj => obj.state.visible &&
            obj.values.tMarker?.ref.value.array.some(value => value & 2)).length;
        if (!marked) return;
        pending.firstDraw ??= stamp;
        pending.marked = marked;
        if (pending.request !== undefined && stamp >= pending.request) pending.captureDraw = stamp;
    });
    model.send = function (event, ...args) {
        const msg = event?.payload ?? event;
        if (pending && msg.event === "visual_state_snapshot") {
            pending.matched = msg.ok && pending.id === msg.request_id && msg.structure_index === 0;
            pending.reply = now();
            delete pending.id;
            completed.push(pending);
            pending = undefined;
        }
        return send.call(this, event, ...args);
    };
    window.selectionClock = {
        read() {
            if (pending || completed.length !== 1) throw Error("Missing marked draw");
            const row = completed.shift();
            if (!row.matched || row.captureDraw === undefined) {
                throw Error("Unmatched selection capture: " + JSON.stringify(row));
            }
            return row;
        },
        diagnostic() {
            return {pending: pending && {...pending, id: undefined}, completed,
                contextLost: canvas.webgl.gl.isContextLost(), draw: canvas.didDraw.value};
        },
        stop() {
            draw.unsubscribe();
            model.off("msg:custom", incoming);
            model.send = send;
            c.handleMessage = original;
            delete window.selectionClock;
        },
    };
}
