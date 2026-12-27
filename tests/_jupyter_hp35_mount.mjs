/** Observe an actual notebook mount without adding scene commands or draws. */
export function traceHp35Mount(model) {
    if (!model) return;
    const viewerId = model.get("runtime_viewer_id");
    const { atomCount, meshCount, plan, detail, benchmark } = window.hp35MountInputs;
    const trace = { events: [], draw: null };
    window.hp35MountTraces.set(viewerId, trace);
    const note = (event, fields = {}) => trace.events.push({
        event, ms: performance.now(), epoch_ms: Date.now(), ...fields,
    });

    const send = model.send;
    model.send = function (message, ...rest) {
        const event = (message?.payload ?? message)?.event;
        if (event === "ready" || event?.startsWith("structure_data_")) note(event);
        return send.call(this, message, ...rest);
    };
    const receive = (message, buffers) => {
        const op = (message?.payload ?? message)?.op;
        if (op === "structure_data_begin" || op === "structure_data_chunk") {
            note(`${op}_received`, { bytes: (buffers ?? []).reduce((sum, buffer) => sum + buffer.byteLength, 0) });
        }
    };
    model.on("msg:custom", receive);
    note("controller_start");

    return controller => {
        note("controller_ready");
        const restore = [];
        if (detail) {
            const hierarchy = controller.plugin.builders.structure.hierarchy;
            const preset = hierarchy.applyPreset;
            hierarchy.applyPreset = async function (trajectory, provider, ...args) {
                if (provider !== "default") return preset.call(this, trajectory, provider, ...args);
                note("hierarchy_preset_start", { provider });
                try {
                    return await preset.call(this, trajectory, provider, ...args);
                } finally {
                    const representations = controller.plugin.managers.structure.hierarchy.current.structures
                        .flatMap(row => row.components.flatMap(component =>
                            component.representations.map(item => item.cell.obj?.label)));
                    note("hierarchy_preset_end", { provider, representations });
                }
            };
            restore.push(() => { hierarchy.applyPreset = preset; });
            const structureStages = [
                [controller, "captureCurrentStructure", "capture_current_structure"],
                [controller.groupPanel, "setStructure", "studio_set_structure"],
                [controller, "refreshNavigatePanel", "refresh_navigation"],
                [controller.state, "onStructureLoaded", "state_structure_loaded"],
            ];
            for (const [owner, method, stage] of structureStages) {
                const action = owner[method];
                owner[method] = function (...args) {
                    note(`${stage}_start`);
                    try {
                        return action.apply(this, args);
                    } finally {
                        note(`${stage}_end`);
                    }
                };
                restore.push(() => { owner[method] = action; });
            }
            const handle = controller.handleMessage;
            const sceneOps = new Set(["set_whole_representation", "set_sections"]);
            controller.handleMessage = async function (message, ...args) {
                const op = message?.op;
                if (!sceneOps.has(op)) {
                    return handle.call(this, message, ...args);
                }
                note(`${op}_start`, { representation: message.representation });
                try {
                    return await handle.call(this, message, ...args);
                } finally {
                    note(`${op}_end`, { representation: message.representation });
                }
            };
            restore.push(() => { controller.handleMessage = handle; });
        }
        const load = controller.loadArrayNativeMolSysPayload;
        controller.loadArrayNativeMolSysPayload = async function (...args) {
            note("native_load_start");
            try {
                return await load.apply(this, args);
            } finally {
                note("native_load_end");
            }
        };
        const canvas = controller.plugin.canvas3d;
        if (benchmark) {
            const camera = canvas.camera.stateChanged.subscribe(state => note("camera_change", {
                radius: state.radius, target: state.target?.slice(), objects: canvas.getRenderObjects().length,
            }));
            const scene = controller.scene;
            const disc = scene._buildDiscVertices;
            scene._buildDiscVertices = function (...args) {
                note("section_disc", { radius: args[2], camera: canvas.camera.state.radius });
                return disc.apply(this, args);
            };
            restore.push(() => { camera.unsubscribe(); scene._buildDiscVertices = disc; });
        }
        let replay = true;
        const draw = canvas.didDraw.subscribe(() => {
            if (replay || trace.draw || !controller.canvasHost.isConnected
                || controller.plugin.state.data.behaviors.isUpdating.value || canvas.commitQueueSize.value !== 0
                || controller.getStructureData()?.elementCount !== atomCount
                || controller.scene._activeSections.length !== 1
                || controller.readMovingVisualState()?.structure_index !== 0) return;
            const stamp = { event: "first_confirmed_draw", ms: performance.now(), epoch_ms: Date.now() };
            const sample = window.readHp35Native({ indices: plan.atom_indices, viewerId });
            if (sample.selection.join(",") !== plan.active_selection.join(",") || sample.planes.length !== meshCount
                || sample.planes.some(plane => plane.count !== 1 || plane.position.some((value, axis) =>
                    Math.abs(value - plan.section_endpoints_angstrom[0][axis]) > 2e-5))) return;
            trace.events.push(stamp);
            trace.draw = sample;
            draw.unsubscribe();
            model.off("msg:custom", receive);
            model.send = send;
            for (const reset of restore) reset();
            // Schedule a real native molecular pick outside didDraw. A loaded model
            // or an empty pixel alone cannot establish picking readiness.
            if (benchmark) requestAnimationFrame(() => {
                try {
                    if (!controller.canvasHost.isConnected || controller.readMovingVisualState()?.structure_index !== 0) {
                        throw new Error("Canvas or structure changed before the first pick");
                    }
                    const surface = controller.plugin.canvas3dContext.canvas;
                    const rect = surface.getBoundingClientRect();
                    const structure = controller.getStructureData();
                    const model = structure.models[0];
                    const coords = model.atomicConformation;
                    const projected = [0, 0, 0, 0];
                    let attempts = 0;
                    note("pick_start");
                    for (let atom = 0; atom < atomCount && attempts < 256; atom += 17) {
                        canvas.camera.project(projected, [coords.x[atom], coords.y[atom], coords.z[atom]]);
                        const x = projected[0] * surface.clientWidth / surface.width;
                        const y = (surface.height - projected[1]) * surface.clientHeight / surface.height;
                        if (x < 0 || y < 0 || x >= rect.width || y >= rect.height
                            || document.elementFromPoint(rect.left + x, rect.top + y) !== surface) continue;
                        attempts++;
                        const hit = canvas.identify([x, y]);
                        if (!hit) continue;
                        const { loci } = canvas.getLoci(hit.id);
                        if (loci.kind !== "element-loci" || loci.elements[0]?.unit.model !== model) continue;
                        note("pick_confirmed");
                        trace.pick = { x, y, attempts, id: hit.id, kind: loci.kind, model: model.modelNum,
                            inTransition: canvas.camera.transition.inTransition };
                        return;
                    }
                    throw new Error("No visible molecular hit in " + attempts + " native probes");
                } catch (error) {
                    trace.pickError = error.message;
                }
            });
        });
        replay = false;
    };
}
