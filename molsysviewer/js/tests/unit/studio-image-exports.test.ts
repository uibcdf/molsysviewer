import assert from "node:assert/strict";
import test from "node:test";
import { ViewportImageDownloads } from "../../src/managers/viewport-image-downloads";
import { studioPng } from "../../src/managers/studio-png";
import { StudioImageExports, isStudioImageRequest } from "../../src/managers/studio-image-exports";

const png = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB";
const request = (id = "ui-image") => ({ event: "interaction_context_action", action: "download_image",
    request_id: id, scale: 2, transparent: true, preset: "publication-light" });

function fixture(timeout = 180000) {
    const owners = new Set(["panel-a", "panel-b"]), renderers = new Set(["primary", "canvas-popup"]);
    const dispatched: { renderer: string; message: any }[] = [], delivered: { owner: string; result: any }[] = [];
    const broker = new StudioImageExports({
        ownerIsLive: owner => owners.has(owner), rendererIsLive: renderer => renderers.has(renderer),
        dispatch: (renderer, message) => { dispatched.push({ renderer, message }); return renderers.has(renderer); },
        deliver: (owner, result) => { delivered.push({ owner, result }); },
    }, timeout);
    const reply = (index = 0) => ({ ...dispatched[index].message, event: "image_export", data_uri: png });
    return { broker, owners, renderers, dispatched, delivered, reply };
}

test("Studio PNG belongs to its transport owner and associated canvas, with exact settings", () => {
    const f = fixture();
    try {
        assert.equal(f.broker.handle("panel-a", "canvas-popup", { ...request(), renderer: "primary", target_endpoint_id: "panel-b" }), true);
        assert.equal(f.dispatched[0].renderer, "canvas-popup");
        const message = f.dispatched[0].message;
        assert.equal(isStudioImageRequest(message), true);
        assert.equal(message.scale, 2); assert.equal(message.transparent, true); assert.equal(message.preset, "publication-light");
        assert.notEqual(message.request_id, "ui-image");
        assert.equal(f.broker.receive("canvas-popup", f.reply()), true);
        assert.deepEqual(f.delivered, [{ owner: "panel-a", result: { op: "studio_action_result", domain: "export",
            action: "download_image", request_id: "ui-image", target_endpoint_id: "panel-a", ok: true, image_data_uri: png } }]);
        f.broker.receive("canvas-popup", f.reply());
        assert.equal(f.delivered.length, 1, "late duplicate must never download again");
    } finally { f.broker.dispose(); }
});

test("foreign renderers and revisions cannot consume another pending PNG", () => {
    const f = fixture();
    try {
        f.broker.handle("panel-a", "primary", request());
        assert.equal(f.broker.receive("canvas-popup", f.reply()), true);
        assert.equal(f.broker.receive("primary", { ...f.reply(), capture_revision: "foreign" }), true);
        assert.equal(f.broker.receive("primary", { ...f.reply(), request_id: "foreign" }), true);
        assert.equal(f.delivered.length, 0);
        f.broker.receive("primary", f.reply()); assert.equal(f.delivered[0].result.ok, true);
        assert.equal(f.broker.receive("primary", { event: "image_export", data_uri: png }), false, "legacy Python reply stays independent");
    } finally { f.broker.dispose(); }
});

test("same UI ids in separate owners and Views remain independent; cancellation is owner-bound", () => {
    const f = fixture(), other = fixture();
    try {
        f.broker.handle("panel-a", "primary", request());
        f.broker.handle("panel-b", "canvas-popup", request());
        other.broker.handle("panel-a", "primary", request());
        const cancel = { ...request(), action: "cancel_image_download" };
        f.broker.handle("panel-b", "primary", cancel);
        assert.equal(f.dispatched[2].renderer, "canvas-popup");
        assert.equal(f.dispatched[2].message.op, "cancel_visual_state");
        assert.equal(f.delivered[0].owner, "panel-b"); assert.equal(f.delivered[0].result.ok, false);
        f.broker.receive("canvas-popup", f.reply(1)); assert.equal(f.delivered.length, 1);
        f.broker.receive("primary", f.reply()); assert.equal(f.delivered[1].owner, "panel-a");
        other.broker.receive("primary", other.reply()); assert.equal(other.delivered[0].result.ok, true);
    } finally { f.broker.dispose(); other.broker.dispose(); }
});

test("closing either endpoint cancels only related PNGs and never substitutes another canvas", () => {
    const f = fixture();
    try {
        f.broker.handle("panel-a", "canvas-popup", request());
        f.broker.handle("panel-b", "primary", request());
        f.renderers.delete("canvas-popup"); f.broker.closeEndpoint("canvas-popup");
        assert.equal(f.delivered[0].owner, "panel-a"); assert.equal(f.delivered[0].result.ok, false);
        assert.equal(f.dispatched.filter(d => d.message.op === "request_image_export").length, 2);
        f.broker.receive("canvas-popup", f.reply()); assert.equal(f.delivered.length, 1);
        f.broker.receive("primary", f.reply(1)); assert.equal(f.delivered[1].result.ok, true);
        f.broker.handle("panel-b", "primary", request("second"));
        f.owners.delete("panel-b"); f.broker.closeEndpoint("panel-b");
        assert.equal(f.dispatched.at(-1)?.message.op, "cancel_visual_state");
        assert.equal(f.delivered.length, 2, "closed requester must not receive an image/verdict");
    } finally { f.broker.dispose(); }
});

test("PNG deadline cancels the renderer, ignores late output and permits retry", async () => {
    const f = fixture(10);
    try {
        f.broker.handle("panel-a", "primary", request());
        await new Promise(resolve => setTimeout(resolve, 30));
        assert.match(f.delivered[0].result.error_message, /timed out/);
        assert.equal(f.dispatched[1].message.op, "cancel_visual_state");
        f.broker.receive("primary", f.reply()); assert.equal(f.delivered.length, 1);
        f.broker.handle("panel-a", "primary", request("retry"));
        f.broker.receive("primary", f.reply(2)); assert.equal(f.delivered[1].result.ok, true);
    } finally { f.broker.dispose(); }
});

test("unavailable origins, invalid options, busy owners and non-PNG output are explicit failures", () => {
    const f = fixture();
    try {
        f.broker.handle("panel-a", "missing", request());
        assert.match(f.delivered.at(-1)?.result.error_message, /originating canvas/);
        for (const patch of [{ scale: NaN }, { scale: 0 }, { transparent: "true" }, { preset: null }]) {
            f.broker.handle("panel-a", "primary", { ...request(), ...patch });
            assert.equal(f.delivered.at(-1)?.result.ok, false);
        }
        assert.equal(f.dispatched.length, 0);
        f.broker.handle("panel-a", "primary", request());
        f.broker.handle("panel-a", "primary", request("another"));
        assert.match(f.delivered.at(-1)?.result.error_message, /already running/);
        f.broker.receive("primary", { ...f.reply(), data_uri: "data:text/html,invalid" });
        assert.equal(f.delivered.at(-1)?.result.ok, false);
        f.broker.handle("panel-a", "primary", request("recovered"));
        f.broker.receive("primary", { ...f.reply(1), data_uri: undefined, message: "GPU limit exceeded" });
        assert.equal(f.delivered.at(-1)?.result.error_message, "GPU limit exceeded");
    } finally { f.broker.dispose(); }
});

test("disposing the widget aborts pending PNGs without a download or further work", () => {
    const f = fixture();
    f.broker.handle("panel-a", "primary", request()); f.broker.dispose(); f.broker.dispose();
    assert.equal(f.dispatched[1].message.op, "cancel_visual_state");
    f.broker.receive("primary", f.reply()); f.broker.handle("panel-a", "primary", request());
    assert.equal(f.dispatched.length, 2); assert.equal(f.delivered.length, 0);
});

const illumination = { mode: "ssgi" as const, iterations: 4, denoise: false };
const receipt = { ...illumination, schedule: "ssgi-ramp-v1" as const, sample_level: 4 };

test("only the originating canvas can report progress and complete a progressive download", () => {
    const f = fixture();
    try {
        f.broker.handle("panel-a", "primary", { ...request(), illumination: { ...illumination, iterations: 5 } });
        assert.equal(f.dispatched.length, 0);
        assert.match(f.delivered.pop()!.result.error_message, /lighting/);
        f.broker.handle("panel-a", "canvas-popup", { ...request(), illumination });
        assert.deepEqual(f.dispatched[0].message.illumination, illumination);
        const progress = { ...f.reply(), data_uri: undefined, image_progress: 2 };
        f.broker.receive("primary", progress);
        f.broker.receive("canvas-popup", { ...progress, capture_revision: "older" });
        f.broker.receive("canvas-popup", { ...progress, image_progress: 5 });
        assert.equal(f.delivered.length, 0);
        f.broker.receive("canvas-popup", progress);
        assert.equal(f.delivered[0].result.image_progress, 2);
        assert.equal(f.delivered[0].owner, "panel-a");
        f.broker.receive("canvas-popup", { ...f.reply(), illumination: receipt });
        assert.deepEqual(f.delivered[1].result.illumination, receipt);
        f.broker.receive("canvas-popup", progress);
        assert.equal(f.delivered.length, 2);
    } finally { f.broker.dispose(); }
});

test("Studio rejects missing or inconsistent tracing before opening a download link", async () => {
    const messages: string[] = [], sent: Record<string, unknown>[] = [];
    const host = new ViewportImageDownloads({
        get document(): Document { throw new Error("unexpected download"); },
        report: (_pending, message) => messages.push(message),
        send: value => sent.push(value),
    });
    try {
        await host.start({ scale: 1, preset: "current", transparent: false, illumination });
        const request_id = sent[0].request_id as string;
        host.receive({ request_id, ok: true, image_progress: 1 });
        assert.match(messages.at(-1)!, /1 \/ 4 iterations/);
        host.receive({ request_id, ok: true, image_data_uri: png });
        assert.match(messages.at(-1)!, /did not confirm/);
        assert.equal(studioPng(png), png);
        assert.throws(() => studioPng(png, undefined, receipt), /Unexpected illumination/);
        for (const bad of [{ iterations: 8 }, { denoise: true }, { sample_level: 6 }, { sample_level: false },
            { mode: "standard" }, { schedule: "adaptive" }, { other: 1 }]) {
            assert.throws(() => studioPng(png, illumination, { ...receipt, ...bad } as any), /did not confirm/);
        }
        assert.throws(() => studioPng(png, illumination, receipt), /header/);
    } finally { host.dispose(); }
});

test("the local SSGI deadline aborts the active pass and suppresses stale output", async () => {
    const reports: string[] = [];
    const host = new ViewportImageDownloads({
        get document(): Document { throw new Error("unexpected download"); },
        report: (_pending, message) => reports.push(message),
        render: async options => {
            options.onIlluminationProgress?.(1);
            await new Promise<void>(resolve => options.signal!.addEventListener("abort", () => resolve(), { once: true }));
            options.onIlluminationProgress?.(2);
            return png;
        },
    }, 5);
    await host.start({ scale: 1, transparent: false, preset: "current", illumination });
    assert.equal(reports.length, 3);
    assert.match(reports.at(-1)!, /timed out/);
    host.dispose();
});

test("a cancelled local download waits for the renderer and suppresses late success after disposal", async () => {
    const reports: [boolean, string][] = [];
    const signals: AbortSignal[] = [];
    let finish!: (uri: string) => void;
    const host = new ViewportImageDownloads({
        get document(): Document { throw new Error("unexpected download"); },
        report: (pending, message) => reports.push([pending, message]),
        render: options => {
            signals.push(options.signal!);
            return new Promise<string>(resolve => { finish = resolve; });
        },
    });
    const options = { scale: 1, transparent: true, preset: "current" };
    const first = host.start(options);
    host.cancel();
    assert.equal(signals[0].aborted, true);
    await host.start(options);
    assert.equal(signals.length, 1);
    finish(png);
    await first;
    assert.deepEqual(reports.at(-1), [false, "PNG export cancelled."]);
    const retry = host.start(options);
    assert.equal(signals.length, 2);
    host.dispose();
    assert.equal(signals[1].aborted, true);
    finish(png);
    await retry;
    await host.start(options);
    assert.equal(reports.length, 3);
});

test("a detached Studio retires its request on timeout and ignores expired and duplicate verdicts", async () => {
    const sent: Record<string, unknown>[] = [], reports: string[] = [];
    const host = new ViewportImageDownloads({
        get document(): Document { throw new Error("unexpected download"); },
        report: (_pending, message) => reports.push(message),
        send: message => sent.push(message),
    }, 5);
    const options = { scale: 1, transparent: false, preset: "current" };
    await host.start(options);
    await new Promise(resolve => setTimeout(resolve, 25));
    assert.match(reports.at(-1)!, /timed out/);
    assert.equal(sent[1].action, "cancel_image_download");
    assert.equal(sent[1].request_id, sent[0].request_id);
    await host.start(options);
    const first = sent[0].request_id as string, next = sent[2].request_id as string;
    assert.notEqual(first, next);
    host.receive({ request_id: first, ok: true, image_data_uri: png });
    assert.equal(reports.length, 3);
    host.receive({ request_id: next, ok: false, error_message: "Canvas closed" });
    host.receive({ request_id: next, ok: true, image_data_uri: png });
    assert.equal(reports.length, 4);
    assert.equal(reports.at(-1), "Canvas closed");
    host.dispose();
});
