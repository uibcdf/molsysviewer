import assert from "node:assert/strict";
import { EventEmitter, getEventListeners } from "node:events";
import test from "node:test";
import { waitForPresentation } from "../../src/ui/presentation-surface";

const changed = "change:collection_ready";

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
