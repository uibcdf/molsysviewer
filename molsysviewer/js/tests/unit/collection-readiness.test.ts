import assert from "node:assert/strict";
import { EventEmitter, getEventListeners } from "node:events";
import test from "node:test";
import { Subject } from "rxjs";
import type { Canvas3DContext } from "molstar/lib/mol-canvas3d/canvas3d";
import { guardCollectionDraw } from "../../src/managers/canvas-draw";
import { waitForPresentation } from "../../src/ui/presentation-surface";

const changed = "change:collection_ready";

test("a collection candidate rejects context loss before the browser dispatches it", async () => {
    const contextLost = new Subject<number>();
    const webgl = { isContextLost: false };
    const context = { contextLost, webgl } as unknown as Canvas3DContext;
    const parent = new AbortController();
    await assert.rejects(guardCollectionDraw(context, parent.signal, async () => {
        webgl.isContextLost = true;
        return 5;
    }), /canvas was lost/);
    await assert.rejects(guardCollectionDraw(context, parent.signal, async () => assert.fail()), /canvas was lost/);
    assert.equal(contextLost.observers.length, 0);
    webgl.isContextLost = false;
    assert.equal(await guardCollectionDraw(context, parent.signal, async () => 5), 5);
    assert.equal(contextLost.observers.length, 0);
});

test("only the affected collection draw is cancelled and releases its loss subscription", async () => {
    const contextLost = new Subject<number>();
    const context = { contextLost, webgl: { isContextLost: false } } as unknown as Canvas3DContext;
    const parent = new AbortController();
    const wait = () => guardCollectionDraw(context, parent.signal, signal =>
        new Promise((_, reject) => signal.addEventListener("abort", () => reject(signal.reason), { once: true })));
    const pending = wait();
    assert.equal(contextLost.observers.length, 1);
    contextLost.next(1);
    await assert.rejects(pending, /canvas was lost/);
    assert.equal(contextLost.observers.length, 0);
    assert.equal(parent.signal.aborted, false);
    const next = wait();
    parent.abort();
    await assert.rejects(next, { name: "AbortError" });
    assert.equal(contextLost.observers.length, 0);
});

test("cold collection outputs wait for one initialized presentation independently", async () => {
    let ready = false;
    const model = Object.assign(new EventEmitter(), {
        get(key: string) { assert.equal(key, "collection_ready"); return ready; },
    });
    const old = new AbortController(), current = new AbortController();
    const retired = waitForPresentation(model, old.signal);
    let mounted = false;
    const live = waitForPresentation(model, current.signal).then(() => { mounted = true; });
    assert.equal(model.listenerCount(changed), 2);
    const error = new Error("superseded");
    old.abort(error);
    await assert.rejects(retired, reason => reason === error);
    assert.equal(getEventListeners(old.signal, "abort").length, 0);
    assert.equal(model.listenerCount(changed), 1);
    assert.equal(mounted, false);

    ready = true;
    model.emit(changed);
    await live;
    assert.equal(mounted, true);
    assert.equal(model.listenerCount(changed), 0);
    assert.equal(getEventListeners(current.signal, "abort").length, 0);
});

test("ready and legacy collection surfaces need no new update, retired switches cannot mount", async () => {
    const controller = new AbortController();
    for (const value of [true, undefined]) {
        const model = Object.assign(new EventEmitter(), { get: () => value });
        await waitForPresentation(model, controller.signal);
        assert.equal(model.listenerCount(changed), 0);
    }
    controller.abort();
    const model = Object.assign(new EventEmitter(), { get: () => true });
    await assert.rejects(waitForPresentation(model, controller.signal), { name: "AbortError" });
});
