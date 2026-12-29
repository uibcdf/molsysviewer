// Test-only, loaded into either WebEngine or a JupyterLab page before the file.
// Observe the first useful draw. Never force a render or change the camera.
window.watchStartup = function (c, trace) {
    const canvas = c.plugin.canvas3d, gl = canvas.webgl.gl, surface = c.plugin.canvas3dContext.canvas;
    const undo = [];
    const { ms } = trace;
    const wrap = (owner, name, observe) => {
        const original = owner[name];
        if (typeof original !== "function") throw new Error("Missing " + name);
        const own = Object.getOwnPropertyDescriptor(owner, name);
        owner[name] = function (...args) { return observe(original.bind(this), args); };
        undo.push(() => {
            if (own) Object.defineProperty(owner, name, own);
            else delete owner[name];
        });
    };
    if (window.__molsysviewerDocsController === c) {
        wrap(window, "__molsysviewerDocsHandleMessage", (call, args) => {
            if (args[0].op === "load_molsys_payload") ms.received = performance.now();
            return call(...args);
        });
    } else {
        const receive = (message, buffers) => {
            const op = (message?.payload ?? message)?.op;
            if (op !== "structure_data_begin" && op !== "structure_data_chunk") return;
            ms.received = performance.now();
            trace.buffers = (trace.buffers ?? 0)
                + (buffers ?? []).reduce((total, data) => total + data.byteLength, 0);
        };
        c.model.on("msg:custom", receive);
        undo.push(() => c.model.off("msg:custom", receive));
    }
    for (const method of ["loadMolSysPayload", "loadArrayNativeMolSysPayload"]) {
        wrap(c.loader, method, (call, args) => {
            ms.nativeStart = performance.now();
            trace.method = method;
            return call(...args).finally(() => { ms.nativeEnd = performance.now(); });
        });
    }
    const uploads = trace.uploads = { calls: 0, ms: 0 };
    for (const method of ["bufferData", "bufferSubData", "texImage2D", "texSubImage2D"]) {
        wrap(gl, method, (call, args) => {
            const start = performance.now();
            const result = call(...args);
            uploads.ms += performance.now() - start;
            uploads.calls++;
            return result;
        });
    }
    function identify(structure) {
        if (!c.canvasHost.isConnected) throw new Error("Detached controller host");
        if (!c.canvasHost.contains(surface)) throw new Error("Foreign canvas");
        if (gl.isContextLost()) throw new Error("Lost WebGL context");
        if (c.getStructureData() !== structure) throw new Error("Replaced structure");
        if (structure.models.length !== 1) throw new Error("Unexpected model count");
        if (c.trajectory.getTrajectoryState().currentFrame !== 0) throw new Error("Wrong trajectory frame");
        ms.firstCheck ??= performance.now();
        trace.frame = c.readMovingVisualState()?.structure_index;
        // A new projection can start between didDraw and this animation frame.
        // Wait for the same scene, leaving the elapsed time on the clock.
        if (trace.frame === undefined && performance.now() - ms.firstCheck < 3000) {
            trace.pendingFrames = (trace.pendingFrames ?? 0) + 1;
            return false;
        }
        if (trace.frame !== 0) throw new Error("Unexpected frame " + trace.frame);
        const [model] = structure.models;
        const rect = surface.getBoundingClientRect();
        trace.bounds = [rect.left, rect.top, rect.width, rect.height];
        let attempts = 0;
        ms.firstProbe ??= performance.now();
        ms.pickStart = performance.now();
        for (const unit of structure.units) for (const atom of unit.elements) {
            const p = canvas.camera.project([0, 0, 0, 0], unit.conformation.position(atom, [0, 0, 0]));
            const x = p[0] * surface.clientWidth / surface.width;
            const y = (surface.height - p[1]) * surface.clientHeight / surface.height;
            if (x < 0 || x >= rect.width || y < 0 || y >= rect.height) continue;
            const top = document.elementFromPoint(rect.left + x, rect.top + y);
            if (top !== surface) continue;
            if (++attempts > 256) throw new Error("Molecular pick probe limit");
            const hit = canvas.identify([x, y]);
            if (!hit) continue;
            const { loci } = canvas.getLoci(hit.id);
            if (loci.kind !== "element-loci" || loci.elements[0]?.unit.model !== model) continue;
            ms.hit = performance.now();
            trace.pick = { x, y, attempts, id: hit.id, kind: loci.kind, moving: canvas.camera.transition.inTransition };
            const ext = gl.getExtension("WEBGL_debug_renderer_info");
            trace.renderer = ext && gl.getParameter(ext.UNMASKED_RENDERER_WEBGL);
            trace.buffer = [surface.width, surface.height];
            trace.viewport = [innerWidth, innerHeight, devicePixelRatio];
            trace.resources = canvas.webgl.resources.getByteCounts();
            trace.camera = canvas.camera.getSnapshot();
            trace.representations = c.plugin.managers.structure.hierarchy.current.structures
                .flatMap(s => s.components.flatMap(item => item.representations.map(r => r.cell.obj?.label)));
            const { atomSourceIndex, atoms } = model.atomicHierarchy;
            trace.atoms = [];
            for (const u of structure.units) for (const e of u.elements) {
                trace.atoms.push([atomSourceIndex.value(e), atoms.label_atom_id.value(e),
                    ...u.conformation.position(e, [0, 0, 0])]);
            }
            trace.done = true;
            return;
        }
        // JupyterLab may still be laying out the output on the first draw.
        // Keep that delay in the measurement. Never repeat a missed native hit.
        if (!attempts && performance.now() - ms.firstProbe < 3000) {
            trace.occludedFrames = (trace.occludedFrames ?? 0) + 1;
            return false;
        }
        throw new Error("No molecular hit in " + attempts + " probes");
    }
    const draw = canvas.didDraw.subscribe(() => {
        if (!ms.nativeEnd || !c.canvasHost.isConnected || c.plugin.state.data.behaviors.isUpdating.value
            || canvas.commitQueueSize.value || !canvas.getRenderObjects().length) return;
        const structure = c.getStructureData();
        if (!structure?.elementCount) return;
        const stamp = performance.now();
        ms.firstDraw ??= stamp;
        // An initial draw can precede the projection of the first structure.
        // Match the completed-draw reader used for HP35 before testing a hit.
        if (c.readMovingVisualState()?.structure_index !== 0 || canvas.camera.transition.inTransition) return;
        ms.draw = stamp;
        draw.unsubscribe();
        for (const restore of undo) restore();
        requestAnimationFrame(function probe() {
            try {
                if (identify(structure) === false) requestAnimationFrame(probe);
            } catch (error) { trace.error = error.message; }
        });
    });
    return trace;
};
