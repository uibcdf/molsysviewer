import assert from "node:assert";
import test from "node:test";

import { MolSysViewerController } from "../../src/managers/viewer-controller";
import { TrajectoryHandlers } from "../../src/managers/handlers/trajectory-handlers";
import { makeTrajectoryPluginMock } from "./helpers";

test("obsolete frame envelopes cannot replace the accepted cell or playback projection", async () => {
    const controller = Object.create(MolSysViewerController.prototype) as any;
    controller.contextMenu = { close() {} };
    controller.groupPanel = { clearContextInspection() {} };
    controller.refreshPanelWorkspaceChrome = controller.syncStripOverlaysForMessage = () => {};
    controller.trajectory = new TrajectoryHandlers(makeTrajectoryPluginMock() as any, {
        getLoadedStructure: () => undefined, notifyTrajectoryState() {},
    });
    controller.trajectory.setFollower(true);
    const currentBox = { definition_revision: 0, structure_index: 0 };
    const currentPlayback = { fps: 11, step_size: 2, mode: "loop", direction: "forward", playing: true };
    let box: unknown = currentBox, playback: unknown = currentPlayback;
    controller.boxDisplay = { async applyProjection(value: unknown) { box = value; } };
    const apply = controller.trajectory.applyPlaybackProjection.bind(controller.trajectory);
    controller.trajectory.applyPlaybackProjection = (value: unknown, frame: number) => { playback = value; apply(value, frame); };
    try {
        await controller.trajectory.setTrajectoryFrame({ op: "set_trajectory_frame", index: 0, navigation_revision: 8 });
        const incoming = { op: "set_trajectory_frame", index: 0, navigation_revision: 7,
            box_display: { definition_revision: 0, structure_index: 1 },
            playback_projection: { fps: 7, step_size: 1, mode: "once", direction: "backward", playing: false } };
        await controller.handleMessage(incoming, { throwOnError: true });
        assert.strictEqual(box, currentBox, "obsolete navigation must not replace the current cell");
        assert.strictEqual(playback, currentPlayback, "obsolete navigation must not replace resolved playback");
        await controller.handleMessage({ ...incoming, navigation_revision: 9 }, { throwOnError: true });
        assert.strictEqual(box, incoming.box_display, "accepted navigation retains its cell");
        assert.strictEqual(playback, incoming.playback_projection, "accepted navigation retains its playback");
        assert.strictEqual(controller.trajectory.feedbackRevision, 9);
    } finally { controller.trajectory.dispose(); }
});

test("viewer controller does not rebuild System chrome for non-invalidating messages", async () => {
    const controller = Object.create(MolSysViewerController.prototype) as MolSysViewerController & {
        state: { hideRegion(message: unknown): Promise<void> };
        syncStripOverlaysForMessage(message: unknown): void;
        refreshPanelWorkspaceChrome(): void;
    };
    let chromeRefreshes = 0;
    let stripSyncs = 0;

    controller.state = {
        async hideRegion(_message: unknown) {},
    };
    controller.syncStripOverlaysForMessage = (_message: unknown) => {
        stripSyncs += 1;
    };
    controller.refreshPanelWorkspaceChrome = () => {
        chromeRefreshes += 1;
    };

    const originalWarn = console.warn;
    console.warn = () => {};
    try {
        await controller.handleMessage({ op: "__does_not_exist__" } as never);
        await controller.handleMessage({ op: "hide_region", tag: "site" });
    } finally {
        console.warn = originalWarn;
    }

    assert.strictEqual(chromeRefreshes, 0);
    assert.strictEqual(stripSyncs, 2);
});

test("one Whole summary refreshes navigation once, after updating the scene state", async () => {
    const controller = Object.create(MolSysViewerController.prototype) as any;
    const steps: string[] = [];
    controller.state = { setWholeSummary() { steps.push("state"); } };
    controller.refreshNavigatePanel = () => steps.push("navigate");
    controller.refreshPanelWorkspaceChrome = () => steps.push("chrome");
    controller.syncStripOverlaysForMessage = () => {};
    await controller.handleMessage({ op: "set_whole_summary" }, { throwOnError: true });
    assert.deepEqual(steps, ["state", "navigate", "chrome"]);
});

test("viewer controller maps section summaries through to the Viewport panel", async () => {
    const controller = Object.create(MolSysViewerController.prototype) as any;
    let received: any = null;
    controller.groupPanel = { setSections: (items: any, settings: any) => { received = { items, settings }; } };
    controller.refreshNavigatePanel = () => {};
    controller.refreshPanelWorkspaceChrome = () => {};
    controller.syncStripOverlaysForMessage = () => {};

    await controller.handleMessage({
        op: "set_section_summaries",
        sections: [{ tag: "cut", owner: "topomt", point: [1, 2, 3], unit: "angstrom", normal: [1, 0, 0], invert: true, hidden: false }],
        active_selection_count: 3,
        system_loaded: true,
    });

    assert.deepStrictEqual(received, {
        items: [{ tag: "cut", owner: "topomt", point: [1, 2, 3], unit: "angstrom", normal: [1, 0, 0], invert: true, hidden: false }],
        settings: { activeSelectionCount: 3, systemLoaded: true },
    });
});

test("viewer controller coalesces dynamic-region frame evaluation requests", () => {
    const controller = Object.create(MolSysViewerController.prototype) as MolSysViewerController & {
        state: { hasFrameDependentDynamicRegions(): boolean };
        notify?: (message: unknown) => void;
    };
    const messages: unknown[] = [];
    let draws = 0;
    (controller as any).plugin = { canvas3d: { requestDraw() { draws++; } } };
    controller.state = { hasFrameDependentDynamicRegions: () => true };
    controller.notify = (message: unknown) => messages.push(message);
    (controller as any).dynamicRegionEvaluationInFlight = null;
    (controller as any).dynamicRegionEvaluationPendingFrame = null;
    (controller as any).dynamicRegionRequestSequence = 0;
    (controller as any).dynamicRegionRequestId = null;
    (controller as any).dynamicRegionRequests = new Map();
    (controller as any).trajectory = { getTrajectoryState: () => ({ currentFrame: 3 }) };

    (controller as any).requestDynamicRegionEvaluationForFrame(1);
    (controller as any).requestDynamicRegionEvaluationForFrame(2);
    (controller as any).requestDynamicRegionEvaluationForFrame(3);

    assert.deepStrictEqual(messages, [
        { event: "request_dynamic_region_evaluation", frame: 1, request_id: 1 },
        { event: "request_dynamic_region_evaluation", frame: 2, request_id: 2 },
    ]);

    (controller as any).handleDynamicRegionEvaluationResponse(1, 9);
    assert.equal(messages.length, 2, "a foreign response cannot retire the pending query");
    assert.equal(draws, 0);
    (controller as any).handleDynamicRegionEvaluationResponse(1, 1, false);

    assert.deepStrictEqual(messages, [
        { event: "request_dynamic_region_evaluation", frame: 1, request_id: 1 },
        { event: "request_dynamic_region_evaluation", frame: 2, request_id: 2 },
        { event: "request_dynamic_region_evaluation", frame: 3, request_id: 3 },
    ]);
    assert.equal(draws, 1, "a completed no-change evaluation must still permit a fresh capture draw");
    (controller as any).resetDynamicRegionEvaluation();
    (controller as any).requestDynamicRegionEvaluationForFrame(3);
    assert.deepStrictEqual(messages.at(-1), { event: "request_dynamic_region_evaluation", frame: 3, request_id: 4 });
    (controller as any).handleDynamicRegionEvaluationResponse(3, 2);
    assert.equal((controller as any).dynamicRegionRequestId, 4, "scene replacement invalidates an old same-frame reply");
    (controller as any).handleDynamicRegionEvaluationResponse(3, 4, true);
    assert.equal((controller as any).dynamicRegionRequestId, null);
    assert.equal(draws, 2);
    (controller as any).requestDynamicRegionEvaluationForFrame(1);
    (controller as any).requestDynamicRegionEvaluationForFrame(3);
    const count = messages.length;
    (controller as any).handleDynamicRegionEvaluationResponse(3, 6, true);
    (controller as any).handleDynamicRegionEvaluationResponse(1, 5, false);
    assert.equal(messages.length, count, "an old completion cannot restart an already applied current frame");
    assert.equal((controller as any).dynamicRegionEvaluationAppliedFrame, 3);
});

test("rapid dynamic region returns leave the final frame last in both Python and Mol*", async () => {
    for (const order of [[1, 2, 3], [2, 1, 3], [2, 3, 1], [1, 3, 2]]) {
        const controller = Object.create(MolSysViewerController.prototype) as any;
        const requests: number[] = [];
        const applied: number[] = [];
        let currentFrame = 9;
        Object.assign(controller, {
            dynamicRegionRequestSequence: 0, dynamicRegionRequests: new Map(),
            dynamicRegionEvaluationAppliedFrame: 0,
            plugin: { canvas3d: { requestDraw() {} } },
            trajectory: { getTrajectoryState: () => ({ currentFrame }) },
            state: {
                hasFrameDependentDynamicRegions: () => true,
                setDynamicRegionAtoms: ({ request_id }: { request_id: number }) => applied.push(request_id),
            },
            notify: ({ frame }: { frame: number }) => requests.push(frame),
            syncStripOverlaysForMessage() {}, refreshPanelWorkspaceChrome() {},
        });
        for (currentFrame of [9, 0, 9, 0, 9]) controller.requestDynamicRegionEvaluationForFrame(currentFrame);
        assert.deepStrictEqual(requests, [9, 0], "at most two evaluations may run concurrently");
        for (const request_id of order) {
            const frame = requests[request_id - 1];
            await controller.handleMessage({ op: "set_dynamic_region_atoms", request_id, frame, regions: [] },
                { throwOnError: true });
            assert.deepStrictEqual(requests, [9, 0, 9], "Python stores membership in query order");
        }
        assert.deepStrictEqual(applied, [3], "an older answer for the same frame cannot replace the final projection");
        assert.equal(controller.dynamicRegionEvaluationAppliedFrame, 9);
        assert.equal(controller.dynamicRegionRequests.size, 0);
    }
});

test("viewer controller does not request dynamic-region evaluation without frame-dependent regions", () => {
    const controller = Object.create(MolSysViewerController.prototype) as MolSysViewerController & {
        state: { hasFrameDependentDynamicRegions(): boolean };
        notify?: (message: unknown) => void;
    };
    const messages: unknown[] = [];
    let dynamic = false;
    controller.state = { hasFrameDependentDynamicRegions: () => dynamic };
    controller.notify = (message: unknown) => messages.push(message);
    const probe = controller as any;
    probe.interactions = { onFrame() {} };
    probe.dynamicRegionObservedFrame = null;
    probe.dynamicRegionRequests = new Map();
    probe.dynamicRegionRequestSequence = 0;
    probe.prepareFrameDependentQueries(0);
    assert.deepStrictEqual(messages, []);
    assert.equal(probe.dynamicRegionObservedFrame, null, "A model alone cannot satisfy the first dynamic summary");
    dynamic = true;
    probe.prepareFrameDependentQueries(0);
    probe.prepareFrameDependentQueries(0);
    assert.deepStrictEqual(messages, [{ event: "request_dynamic_region_evaluation", frame: 0, request_id: 1 }]);
});

test("only the requesting plot's last trajectory intent can release a capture draw", async () => {
    const controller = Object.create(MolSysViewerController.prototype) as any;
    const messages: any[] = [];
    let draws = 0;
    Object.assign(controller, {
        notify: (msg: any) => messages.push(msg),
        plugin: { canvas3d: { requestDraw() { draws++; } } },
        syncStripOverlaysForMessage() {}, refreshPanelWorkspaceChrome() {},
    });
    const first = controller.seekFromPlot(9);
    const second = controller.seekFromPlot(0);
    const last = controller.seekFromPlot(9);
    assert.deepStrictEqual(messages.map(m => m.index), [9, 0, 9]);
    assert.equal(new Set(messages.map(m => m.request_id)).size, 3);
    const reply = (request_id: string, ok = true) => controller.handleMessage({
        op: "studio_action_result", action: "set_trajectory_frame", domain: "trajectory", request_id, ok,
    }, { throwOnError: true });
    await reply(messages[0].request_id);
    await reply("other-canvas");
    assert.equal(draws, 0);
    assert.equal(controller.areFrameProjectionsCurrent(9), false);
    await reply(messages[2].request_id);
    await reply(messages[1].request_id);
    assert.deepStrictEqual(await Promise.all([first, second, last]), [false, false, true]);
    assert.equal(draws, 1);
    const refused = controller.seekFromPlot(10);
    await reply(messages[3].request_id, false);
    assert.equal(await refused, false);
    assert.equal(draws, 2);
    controller.initOptions = { hasAuthority: false };
    controller.trajectory = { setTrajectoryFrame: async (frame: number) => frame === 4 };
    assert.equal(await controller.seekFromPlot(4), true);
    assert.equal(messages.length, 4);
});

test("a frozen region still needs its outstanding frame reply before capture", () => {
    const controller = Object.create(MolSysViewerController.prototype);
    const ready = { isFrameReady: () => true };
    Object.assign(controller, {
        systemSyncState: "synchronized", plugin: { state: { data: { behaviors: { isUpdating: { value: false } } } } },
        trajectory: { isCaptureFrameReady: () => true }, boxDisplay: ready, shapes: ready, interactions: ready,
        annotations: { isGeometryCurrent: () => true }, movie: { isCaptureSafe: true },
        state: { hasFrameDependentDynamicRegions: () => false }, dynamicRegionRequests: new Map([[1, 2]]),
    });
    assert.equal(controller.areFrameProjectionsCurrent(2), false);
    controller.dynamicRegionRequests.clear();
    assert.equal(controller.areFrameProjectionsCurrent(2), true);
});

test("camera S9 diagnostic reports an inside-scene camera and ignores an outside one", () => {
    const messages: unknown[] = [];
    const controller = Object.create(MolSysViewerController.prototype);
    Object.defineProperties(controller, {
        plugin: {
            value: {
                canvas3d: {
                    boundingSphere: { radius: 10 },
                    camera: { state: { position: [0, 0, 2], target: [0, 0, 0] } },
                },
            },
            writable: true,
        },
        notify: { value: (message: unknown) => messages.push(message) },
    });
    const report = Reflect.get(controller, "reportStrandedCamera") as (after: string) => void;

    report.call(controller, "load");
    assert.deepStrictEqual(messages, [{
        event: "camera_stranded_inside_scene",
        distance: 2,
        scene_radius: 10,
        after: "load",
    }]);

    Reflect.get(controller, "plugin").canvas3d.camera.state.position = [0, 0, 20];
    report.call(controller, "representation-change");
    assert.strictEqual(messages.length, 1, "an ordinary outside-scene camera must stay silent");
});
