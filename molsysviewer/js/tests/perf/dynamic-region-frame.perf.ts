import assert from "node:assert";
import { performance } from "node:perf_hooks";

import { MolSysViewerController } from "../../src/managers/viewer-controller";

const FRAMES = 1_000;
const FRAME_REQUEST_BUDGET_MS = 0.05;

function makeController(hasDynamicRegions: boolean) {
    const timeline = { currentFrame: 0 };
    const messages: { frame: number; request_id: number }[] = [];
    const controller = Object.assign(Object.create(MolSysViewerController.prototype), {
        state: { hasFrameDependentDynamicRegions: () => hasDynamicRegions },
        trajectory: { getTrajectoryState: () => timeline },
        plugin: {},
        notify: (message: { frame: number; request_id: number }) => messages.push(message),
        dynamicRegionRequests: new Map<number, number>(),
        dynamicRegionRequestSequence: 0,
    });
    return { controller, messages, timeline };
}

function run(): void {
    const silent = makeController(false);
    for (let frame = 0; frame < FRAMES; frame++) {
        silent.controller.requestDynamicRegionEvaluationForFrame(frame);
    }
    assert.strictEqual(silent.messages.length, 0, "plain trajectories must not emit dynamic-region requests");

    const active = makeController(true);
    const started = performance.now();
    for (let frame = 0; frame < FRAMES; frame++) {
        active.timeline.currentFrame = frame;
        active.controller.requestDynamicRegionEvaluationForFrame(frame);
        const sent = active.messages[frame];
        assert.strictEqual(sent.frame, frame);
        active.controller.handleDynamicRegionEvaluationResponse(frame, sent.request_id, true);
    }
    const elapsed = performance.now() - started;
    const perFrameMs = elapsed / FRAMES;

    assert.strictEqual(active.messages.length, FRAMES, "expected exactly one dynamic-region request per displayed frame");
    assert.strictEqual(active.controller.dynamicRegionRequests.size, 0, "acknowledged requests must be released");
    assert.ok(
        perFrameMs < FRAME_REQUEST_BUDGET_MS,
        `dynamic-region request gate ${perFrameMs.toFixed(4)}ms/frame exceeds ${FRAME_REQUEST_BUDGET_MS}ms/frame`,
    );
    console.log(JSON.stringify({ frames: FRAMES, perFrameMs, messages: active.messages.length }));
}

try {
    run();
} catch (error) {
    console.error(error);
    process.exitCode = 1;
}
