import assert from "node:assert/strict";
import test from "node:test";

import { PopupReplayLog } from "../../src/messages/popup-replay-log";
import type { ViewerMessage } from "../../src/messages/viewer-messages";

function message(op: string, extra: Record<string, unknown> = {}): ViewerMessage {
    return { op, ...extra } as ViewerMessage;
}

test("popup replay keeps only the current molecular generation", () => {
    const replay = new PopupReplayLog();
    replay.record(message("load_molsys_payload", { label: "old" }));
    replay.record(message("hide_whole", { target: "whole" }));
    replay.record(message("load_molsys_payload", { label: "current" }));
    replay.record(message("show_whole", { target: "whole" }));

    assert.deepEqual(replay.snapshot("canvas"), [
        message("load_molsys_payload", { label: "current" }),
        message("show_whole", { target: "whole" }),
    ]);
});

test("popup replay coalesces high-frequency current-state projections", () => {
    const replay = new PopupReplayLog([
        message("load_molsys_payload"),
    ]);
    for (let index = 0; index < 1000; index += 1) {
        replay.record(message("set_trajectory_frame", { index }));
        replay.record(message("set_shape_summaries", { index }));
    }

    assert.equal(replay.size, 3);
    assert.deepEqual(replay.snapshot("canvas").slice(1), [
        message("set_trajectory_frame", { index: 999 }),
        message("set_shape_summaries", { index: 999 }),
    ]);
});

test("late canvas playback combines timing edits with the latest play or pause action", () => {
    const replay = new PopupReplayLog([{ op: "set_trajectory_playback", fps: 30, step: 1, mode: "once" }]);
    replay.record({ op: "set_trajectory_playback", action: "play" });
    replay.record({ op: "set_trajectory_playback", fps: 6, step: 2 });
    assert.deepEqual(replay.snapshot("canvas"), [
        { op: "set_trajectory_playback", fps: 6, step: 2, mode: "once", action: "play" },
    ]);
    replay.record({ op: "set_trajectory_playback", action: "stop" });
    assert.deepEqual(replay.snapshot("canvas"), [
        { op: "set_trajectory_playback", fps: 6, step: 2, mode: "once", action: "stop" },
    ]);
});

test("panel popup bootstrap contains only explicit UI projections", () => {
    const replay = new PopupReplayLog([
        message("load_molsys_payload", { payload: { structures: [] } }),
        message("partial_coordinates_update", { coordinates: [1, 2, 3] }),
        message("set_whole_representation", { representation: "cartoon" }),
        message("set_region_summaries", { regions: [] }),
    ]);

    assert.deepEqual(replay.snapshot("panel"), [
        message("set_region_summaries", { regions: [] }),
    ]);
});

test("PopupReplayLog excludes transient HTML downloads and Studio replies from every snapshot", () => {
    const log = new PopupReplayLog();
    log.record({ op: "set_trajectory_frame", index: 2 });
    log.record({ op: "html_export_ready", request_id: "download", html: "<html>runtime</html>" });
    log.record({ op: "studio_action_result", request_id: "creation", action: "create_shape", domain: "shapes", ok: true });
    log.record({ op: "show_studio_cycles_still", still: { image_data_uri: "data:image/png;base64,iVBORw0KGgo=" } });
    log.record({ op: "system_file_browse_result", request_id: "picker", ok: true, kind: "selection", paths: ["/private/input.pdb"] });
    log.record({ op: "system_load_result", request_id: "load", ok: true, n_atoms: 22 });
    assert.equal(log.size, 1);
    assert.deepEqual(log.snapshot("canvas"), [{ op: "set_trajectory_frame", index: 2 }]);
    assert.deepEqual(log.snapshot("panel"), []);
});

test("popup replay never transfers another window's addon widget or state", () => {
    const log = new PopupReplayLog([
        message("mount_addon_panel", { addon: "review", panel: "one", esm: "private widget" }),
        message("addon_panel_message", { addon: "review", panel: "one", content: { type: "state" } }),
        message("set_addon_runtime_summary", { addons: ["review"] }),
    ]);
    assert.equal(log.size, 1);
    for (const mode of ["canvas", "panel"] as const) {
        assert.deepEqual(log.snapshot(mode), [message("set_addon_runtime_summary", { addons: ["review"] })]);
    }
});

test("box frame refreshes keep one current replay record without clear/add flicker", () => {
    const log = new PopupReplayLog();
    const box = (frame: number, revision = 1) => message("add_network_links", { options: {
        tag: "__msv_box", box_display: { definition_revision: revision, structure_index: frame, frame_update: true },
    } });
    for (let frame = 0; frame < 1000; frame++) {
        log.record(message("clear_shapes_by_tag", { tag: "__msv_box", box_frame_update: 1 }));
        log.record(box(frame));
    }
    assert.equal(log.size, 1);
    assert.deepEqual(log.snapshot("canvas"), [box(999)]);
    log.record(box(0, 2));
    log.record(box(1, 1));
    assert.deepEqual(log.snapshot("canvas"), [box(0, 2)], "older definitions cannot replace newer style/cell data");
    log.record(message("clear_shapes_by_tag", { tag: "__msv_box" }));
    assert.deepEqual(log.snapshot("canvas"), [message("clear_shapes_by_tag", { tag: "__msv_box" })]);
    log.record(box(2, 3));
    assert.deepEqual(log.snapshot("canvas"), [box(2, 3)]);
    assert.deepEqual(log.snapshot("panel"), []);
});
