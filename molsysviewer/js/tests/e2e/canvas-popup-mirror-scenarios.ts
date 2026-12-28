import assert from "node:assert/strict";
import { resolve } from "node:path";
import type { Page } from "playwright";
import { PythonFixtureBridge } from "./python-fixture-bridge";
import { captureCanvasPopupControllers, mountCanvasPopupFixture } from "./canvas-popup-fixture";

/** Scientific mirror receiving guard, with native GPU picks and a real authority. */
export async function checkCanvasPopupMirror(page: Page, dir: string) {
    const started = Date.now();
    const progress = (phase: string) => console.log(`[E2E popup mirror] ${phase}: ${Math.round((Date.now() - started) / 1000)}s`);
    progress("starting real scientific receiving");
    const bridge = new PythonFixtureBridge(resolve(dir, "canvas-popup-bridge.py"), resolve(dir, "../../../.."));
    const errors: string[] = [];
    const onError = (error: Error) => errors.push(String(error));
    page.on("pageerror", onError);
    let popup: Page | undefined;
    let releaseFixture: (() => Promise<void>) | undefined;
    try {
        releaseFixture = await mountCanvasPopupFixture(page, bridge);
        await captureCanvasPopupControllers(page);
        const opened = page.waitForEvent("popup");
        await page.getByTitle("Open popup", { exact: true }).click();
        popup = await opened;
        popup.on("pageerror", onError);
        await popup.waitForFunction(() => !!(window as any).__mirrorController);
        await popup.locator("#molsysviewer-loading").waitFor({ state: "hidden" });
        progress("widget and popup loaded");
        const peer = popup;
        const cameraEqual = async () => {
            await peer.bringToFront();
            await peer.waitForFunction(() => {
                const a = (window.opener as any).__mirrorController.getCameraSnapshot();
                const b = (window as any).__mirrorController.getCameraSnapshot();
                return ["position", "target", "up"].every(key => a[key].every((v: number, i: number) => Math.abs(v - b[key][i]) < 1e-5));
            });
        };
        const frameEqual = async () => peer.waitForFunction(() => {
            const a = (window.opener as any).__mirrorController.trajectory.getTrajectoryState();
            const b = (window as any).__mirrorController.trajectory.getTrajectoryState();
            return a.currentFrame === b.currentFrame;
        });
        const fixture = async (action: string, details = {}) => {
            await page.evaluate(message => (window as any).__popupWidgetModel.send(message), { mirror_fixture: action, ...details });
            await page.evaluate(() => (window as any).__popupFixtureDrain());
            assert.deepEqual(await page.evaluate(() => (window as any).__popupFixtureErrors), []);
        };
        const menu = async (canvas: Page, label: string, view = false) => {
            await canvas.bringToFront();
            const bounds = await canvas.locator("canvas").boundingBox(); assert.ok(bounds);
            await canvas.mouse.click(bounds.x + 20, bounds.y + bounds.height - 30, { button: "right" });
            const context = canvas.locator('[data-molsysviewer-context-menu="true"]');
            await context.waitFor({ state: "visible" });
            if (view) await context.locator('[data-molsysviewer-context-submenu="View"]').click();
            await context.getByRole("menuitem", { name: label, exact: true }).first().click();
        };
        await cameraEqual();
        await fixture("seed");
        for (const canvas of [page, peer]) await canvas.waitForFunction(() => {
            const c = (window as any).__mirrorController;
            return c.interactionSummaries.some((x: any) => x.tag === "mirror-hbonds" && x.n_observations > 0)
                && c.shapeSummaries.some((x: any) => x.tag === "mirror-sphere");
        });

        // Different atom subsets within the same group must converge, including
        // public Python changes after native/user-driven selections.
        for (const [canvas, indices] of [[peer, [0, 1, 2]], [page, [4, 5]]] as [Page, number[]][]) {
            await canvas.evaluate(indices => {
                const c = (window as any).__mirrorController;
                c.activeSelection.setFromAtomIndices(indices, c.getStructureData());
            }, indices);
            for (const endpoint of [page, peer]) await endpoint.waitForFunction(indices =>
                JSON.stringify((window as any).__mirrorController.currentActiveSelection.atom_indices) === JSON.stringify(indices), indices);
        }
        await fixture("selection", { indices: [0, 1] });
        for (const canvas of [page, peer]) await canvas.waitForFunction(() =>
            JSON.stringify((window as any).__mirrorController.currentActiveSelection.atom_indices) === "[0,1]");
        progress("calculated scene and exact selections received");

        // Camera focus/reset and pointer/wheel updates must include their final
        // applied viewpoint, rather than stopping at pointerup.
        for (const canvas of [page, peer]) {
            const side = canvas === page ? "primary" : "popup";
            progress(`camera ${side} drag started`);
            await canvas.bringToFront();
            const beforeDrag = await canvas.evaluate(() => (window as any).__mirrorController.getCameraSnapshot().position);
            const bounds = await canvas.locator("canvas").boundingBox(); assert.ok(bounds);
            const start = { x: bounds.x + bounds.width * .55, y: bounds.y + bounds.height * .6 };
            assert.ok(await canvas.evaluate(({ x, y }) =>
                document.elementFromPoint(x, y) === (window as any).__mirrorController.plugin.canvas3dContext.canvas, start),
            `The ${side} molecular canvas must receive the drag after Studio reports its closed state`);
            await canvas.mouse.move(start.x, start.y);
            await canvas.mouse.down();
            await canvas.mouse.move(bounds.x + bounds.width * .7, bounds.y + bounds.height * .65, { steps: 14 });
            await canvas.mouse.up();
            await canvas.waitForFunction(before => (window as any).__mirrorController.getCameraSnapshot().position
                .some((v: number, i: number) => Math.abs(v - before[i]) > 1e-4), beforeDrag);
            await cameraEqual();
            progress(`camera ${side} drag received`);
            await canvas.bringToFront();
            await canvas.mouse.move(bounds.x + bounds.width * .6, bounds.y + bounds.height * .6);
            const beforeWheel = await canvas.evaluate(() => (window as any).__mirrorController.getCameraSnapshot().position);
            await canvas.mouse.wheel(0, 180);
            await canvas.waitForFunction(before => (window as any).__mirrorController.getCameraSnapshot().position
                .some((v: number, i: number) => Math.abs(v - before[i]) > 1e-4), beforeWheel);
            await cameraEqual();
            progress(`camera ${side} wheel received`);
            for (const action of ["Focus All", "Reset Camera"]) {
                const before = await canvas.evaluate(() => (window as any).__mirrorController.getCameraSnapshot().position);
                await menu(canvas, action);
                await canvas.waitForFunction(before => {
                    const c = (window as any).__mirrorController;
                    return !c.plugin.canvas3d.camera.transition.inTransition && c.getCameraSnapshot().position
                        .some((v: number, i: number) => Math.abs(v - before[i]) > 1e-4);
                }, before);
                await cameraEqual();
                progress(`camera ${side} ${action} received`);
            }
        }
        for (const [canvas, start, stop, flag] of [
            [peer, "Start Automatic Rotation", "Stop Automatic Rotation", "isSpinActive"],
            [page, "Start Swing", "Stop Swing", "isSwingActive"],
        ] as [Page, string, string, string][]) {
            await menu(canvas, start, true);
            for (const endpoint of [page, peer]) await endpoint.waitForFunction(flag => (window as any).__mirrorController[flag], flag);
            assert.equal(await peer.evaluate(() => (window as any).__mirrorController.plugin.canvas3d.props.trackball.animate.name), "off");
            await menu(canvas, stop, true);
            for (const endpoint of [page, peer]) await endpoint.waitForFunction(flag => !(window as any).__mirrorController[flag], flag);
            await cameraEqual();
        }

        progress("bidirectional camera and single motion clock received");
        // Isolate a visible shape and label for real GPU picking. The snapshot
        // comes through Python and is shared; no synthetic loci are supplied.
        const snapshot = await page.evaluate(() => (window as any).__mirrorController.getCameraSnapshot());
        const beforePickingCamera = await Promise.all([page, peer].map(endpoint =>
            endpoint.evaluate(() => (window as any).__mirrorController.plugin.canvas3d.didDraw.value)));
        // Mol* clamps radius to its local scene bound. Centre the depth interval
        // between the z=0 label and z=30 sphere instead of relying on an
        // unrelated hidden unit cell to enlarge that bound (#402).
        await fixture("camera", { snapshot: { ...snapshot, position: [0, 0, 135], target: [0, 0, 15], up: [0, 1, 0], radius: 50, radiusMax: 100 } });
        await cameraEqual();
        for (const canvas of [page, peer]) await canvas.addScriptTag({ path: resolve(dir, "harness.bundle.js") });
        for (const [index, endpoint] of [page, peer].entries()) {
            await endpoint.waitForFunction(before =>
                (window as any).__mirrorController.plugin.canvas3d.didDraw.value > before, beforePickingCamera[index]);
            const clipping = await endpoint.evaluate(() => {
                const c = (window as any).__mirrorController, camera = c.plugin.canvas3d.camera;
                return [["shape", "mirror-sphere"], ["annotation", "mirror-label"]].map(([kind, tag]) => {
                    const objects = (window as any).Harness.inspectTaggedRefs(c, kind, tag).flatMap((entry: any) =>
                        c.plugin.state.data.cells.get(entry.ref)?.obj?.data?.repr?.renderObjects ?? []);
                    const bounds = objects.filter((object: any) => object.values.drawCount.ref.value > 0
                        && object.values.boundingSphere.ref.value.radius > 0).map((object: any) => {
                        const { center, radius } = object.values.boundingSphere.ref.value, m = camera.view;
                        const depth = -(m[2] * center[0] + m[6] * center[1] + m[10] * center[2] + m[14]);
                        return { front: depth - radius, back: depth + radius };
                    });
                    return { kind, tag, near: camera.near, far: camera.far, bounds };
                });
            });
            assert.ok(clipping.every(item => item.bounds.length > 0 && item.bounds.every((bound: any) =>
                bound.front > item.near && bound.back < item.far)),
            `Native picking fixture must leave complete object bounds inside its clipping planes: ${JSON.stringify(clipping)}`);
        }
        const nativePick = async (canvas: Page, kind: string, tag: string, position: number[]) => {
            await canvas.bringToFront();
            // Updating a label commits a new representation before the next
            // render invalidates the old GPU pick image. Wait for the actual
            // new hit, not just the Python/Studio text summary.
            const picked = await canvas.waitForFunction(({ kind, tag, position }) => {
                const c = (window as any).__mirrorController;
                const center = (window as any).Harness.projectScenePosition(c, position);
                const rect = c.plugin.canvas3dContext.canvas.getBoundingClientRect();
                const gpu = c.plugin.canvas3d;
                const observation = {
                    kind, tag, position, center,
                    rect: { x: rect.x, y: rect.y, width: rect.width, height: rect.height },
                    draws: gpu.didDraw.value,
                    pixelRatio: c.plugin.canvas3dContext.webgl.pixelRatio,
                    devicePixelRatio: window.devicePixelRatio,
                    viewport: { ...gpu.camera.viewport },
                    contextLost: c.plugin.canvas3dContext.webgl.isContextLost,
                    hitCount: 0,
                    owners: [] as Array<{ kind?: string; tag?: string }>,
                    hits: [] as Array<{ objectId: number; instanceId: number; groupId: number; lociKind?: string }>,
                };
                (window as any).__nativePickObservation = observation;
                for (const dx of [0, 4, 8, 12, 20, 30, -4, -8]) for (const dy of [0, 3, -3, 6, -6]) {
                    // MouseEvent delivers integer screen coordinates here.
                    // Probe that same pixel, including at a label's edge.
                    const x = Math.floor(center.x + dx), y = Math.floor(center.y + dy);
                    const hit = gpu.identify([x - rect.left, y - rect.top]);
                    if (!hit) continue;
                    const loci = gpu.getLoci(hit.id).loci;
                    const owner = loci?.shape ? c.state.findShapeOwner(loci.shape.sourceData) : null;
                    observation.hitCount++;
                    if (observation.hits.length < 8) observation.hits.push({
                        objectId: hit.id.objectId, instanceId: hit.id.instanceId,
                        groupId: hit.id.groupId, lociKind: loci?.kind,
                    });
                    if (owner && observation.owners.length < 8) observation.owners.push({ kind: owner.kind, tag: owner.tag });
                    if (owner?.kind === kind && owner?.tag === tag) return { x, y };
                }
                return false;
            }, { kind, tag, position }).catch(async error => {
                const diagnostic = await canvas.evaluate(({ kind, tag }) => {
                    const c = (window as any).__mirrorController;
                    return {
                        lastProbe: (window as any).__nativePickObservation,
                        camera: c.getCameraSnapshot(),
                        refs: (window as any).Harness.inspectTaggedRefs(c, kind, tag).slice(0, 8).map((entry: any) => {
                            const data = c.plugin.state.data.cells.get(entry.ref)?.obj?.data;
                            return {
                                ref: entry.ref,
                                loci: (data?.repr?.getAllLoci?.() ?? []).slice(0, 8).map((l: any) => ({
                                    kind: l.kind, shapeId: l.shape?.id, groupCount: l.shape?.groupCount,
                                    owner: l.shape ? c.state.findShapeOwner(l.shape.sourceData) : undefined,
                                })),
                                objects: (data?.repr?.renderObjects ?? []).slice(0, 8).map((ro: any) => ({
                                    id: ro.id, type: ro.type, visible: ro.state.visible, pickable: ro.state.pickable,
                                    drawCount: ro.values.drawCount?.ref.value,
                                })),
                            };
                        }),
                    };
                }, { kind, tag }).catch(diagnosticError => ({ unavailable: true, errorType: diagnosticError?.name ?? "Error" }));
                throw new Error(`Native GPU pick ${kind}:${tag} failed: ${JSON.stringify(diagnostic)}`, { cause: error });
            });
            const point = await picked.jsonValue() as { x: number; y: number };
            assert.ok(point, `native GPU pick must find ${kind}:${tag}`);
            await canvas.mouse.click(point.x, point.y);
            for (const endpoint of [page, peer]) await endpoint.waitForFunction(({ kind, tag }) => {
                const c = (window as any).__mirrorController;
                const item = c.activeSelection.getCurrentItems().find((x: any) => x.source_kind === kind && x.tag === tag);
                if (!item) return false;
                const loci = item._loci;
                if (!loci?.shape) return false;
                const refs = (window as any).Harness.inspectTaggedRefs(c, kind, tag);
                return refs.some((entry: any) => c.plugin.state.data.cells.get(entry.ref)?.obj?.data?.repr?.renderObjects
                    .some((ro: any) => ro.values.tMarker?.ref.value.array.some((value: number) => (value & 2) !== 0)));
            }, { kind, tag }).catch(async error => {
                const state = await endpoint.evaluate(({ kind, tag }) => {
                    const c = (window as any).__mirrorController;
                    return { items: c.activeSelection.getCurrentItems().map((item: any) => ({
                        ...item, lociKind: item._loci?.kind, shapeId: item._loci?.shape?.id,
                    })), refs: (window as any).Harness.inspectTaggedRefs(c, kind, tag).map((entry: any) => {
                        const repr = c.plugin.state.data.cells.get(entry.ref)?.obj?.data?.repr;
                        return { ...entry, shapeIds: repr?.getAllLoci?.().map((l: any) => l.shape?.id),
                            markers: repr?.renderObjects.map((ro: any) => Array.from(ro.values.tMarker?.ref.value.array ?? [])) };
                    }) };
                }, { kind, tag });
                throw new Error(`Native selection ${kind}:${tag} did not mark ${endpoint === page ? "original" : "popup"}: ${JSON.stringify(state)}`, { cause: error });
            });
            return point;
        };
        await nativePick(peer, "shape", "mirror-sphere", [30, 30, 30]);
        await nativePick(page, "annotation", "mirror-label", [0, 30, 0]);
        await fixture("update-label");
        for (const endpoint of [page, peer]) await endpoint.waitForFunction(() =>
            (window as any).__mirrorController.annotationSummaries.find((x: any) => x.tag === "mirror-label")?.text === "Mirror revised");
        const revisedPoint = await nativePick(peer, "annotation", "mirror-label", [0, 30, 0]);
        const revisedPicking = await peer.evaluate(async point => {
            const c = (window as any).__mirrorController, gpu = c.plugin.canvas3d;
            const loop = c.plugin.animationLoop, running = loop.isAnimating;
            const rect = c.plugin.canvas3dContext.canvas.getBoundingClientRect();
            const local = [point.x - rect.left, point.y - rect.top];
            const camera = JSON.stringify(gpu.camera.getSnapshot());
            const describe = (hit: any) => {
                const loci = gpu.getLoci(hit?.id).loci;
                const owner = loci?.shape ? c.state.findShapeOwner(loci.shape.sourceData) : null;
                return { id: hit?.id ?? null, kind: owner?.kind, tag: owner?.tag };
            };
            loop.stop();
            try {
                const before = describe(gpu.identify(local));
                gpu.requestDraw(); gpu.tick(performance.now(), { isSynchronous: true });
                const pending = gpu.asyncIdentify(local);
                if (!pending) throw new Error("The revised-label control requires a native asynchronous pick read.");
                // Same native task and point, without injecting a click/locus.
                const during = describe(gpu.identify(local));
                let resolved: any = "pending";
                const deadline = performance.now() + 5000;
                while (resolved === "pending" && performance.now() < deadline) {
                    resolved = pending.tryGet();
                    if (resolved === "pending") await new Promise<void>(resolve => requestAnimationFrame(() => resolve()));
                }
                if (resolved === "pending") throw new Error("The revised-label native pick read did not complete.");
                return { before, during, resolved: describe(resolved), after: describe(gpu.identify(local)),
                    cameraUnchanged: camera === JSON.stringify(gpu.camera.getSnapshot()) };
            } finally { if (running) loop.start(); }
        }, revisedPoint);
        for (const observed of [revisedPicking.before, revisedPicking.during, revisedPicking.resolved, revisedPicking.after]) {
            assert.equal(observed.kind, "annotation");
            assert.equal(observed.tag, "mirror-label");
            assert.deepEqual(observed.id, revisedPicking.before.id);
        }
        assert.equal(revisedPicking.cameraUnchanged, true);
        console.log("[E2E popup mirror] revised annotation native pending/synchronous pick " + JSON.stringify(revisedPicking));
        for (const endpoint of [page, peer]) assert.equal(await endpoint.evaluate(() => {
            const c = (window as any).__mirrorController;
            const refs = (window as any).Harness.inspectTaggedRefs(c, "annotation", "mirror-label");
            return refs.length === 1 && refs.every((entry: any) => c.plugin.state.data.tree.transforms.has(entry.ref));
        }), true, "label replacement retains only its live representation reference");
        for (const canvas of [page, peer]) assert.equal(await canvas.evaluate(() => {
            const c = (window as any).__mirrorController;
            const shape = c.state.resolveObjectLoci("interaction", "mirror-hbonds")?.shape;
            const data = shape.sourceData.interaction;
            const identity = { kind: "interaction", analysis_name: data.analysis_name,
                analysis_revision: data.analysis_revision, query_revision: data.query_revision,
                frame: data.frame, occurrence_index: data.observations[0].occurrence_index };
            const groups = [{ ids: [0], instance: 0 }];
            return !!c.state.resolveObjectLoci("interaction", "mirror-hbonds", groups, identity)
                && !c.state.resolveObjectLoci("interaction", "mirror-hbonds", groups, { ...identity, frame: identity.frame + 1 });
        }), true, "an old occurrence must not select a reused graphical group on another frame");

        progress("native picks and edited annotation markers received");
        // Dock/ambient are window-local in both directions. Shared preferences
        // continue to use the existing trait projection guard.
        for (const canvas of [peer, page]) {
            await canvas.bringToFront();
            await canvas.getByTitle("Panel mode (N / W)", { exact: true }).click();
            await canvas.getByTitle("Dock panel (Split)", { exact: true }).click();
            assert.equal(await canvas.evaluate(() => (window as any).__mirrorController.sharedShell.isSplit), true);
            const other = canvas === peer ? page : peer;
            assert.equal(await other.evaluate(() => (window as any).__mirrorController.sharedShell.isSplit), false);
            await canvas.getByTitle("Float panel", { exact: true }).click();
            await canvas.locator("canvas").focus(); await canvas.keyboard.press("Escape");
        }
        progress("window-local Dock received");
        await fixture("hide");
        for (const canvas of [page, peer]) await canvas.waitForFunction(() => {
            const c = (window as any).__mirrorController;
            return c.shapeSummaries.find((x: any) => x.tag === "mirror-sphere")?.hidden
                && c.annotationSummaries.find((x: any) => x.tag === "mirror-label")?.hidden;
        });
        await fixture("show");
        await fixture("fps", { fps: 8 });
        // Verify the playback engine's actual rate in each endpoint, including while live.
        for (const endpoint of [page, peer]) await endpoint.waitForFunction(() =>
            (window as any).__mirrorController.trajectory.getTrajectoryState().fps === 8);
        progress("shared scene visibility and playback rate received");

        // With derived geometry in flight, stop must leave both actual frames
        // and each set's frame-specific geometry at the authority's final frame.
        for (const canvas of [peer, page]) {
            await canvas.bringToFront();
            await canvas.locator('[data-molsysviewer-trajectory-playback="play"]').click();
            for (const endpoint of [page, peer]) await endpoint.waitForFunction(() => (window as any).__mirrorController.trajectory.getTrajectoryState().isPlaying);
            await fixture("fps", { fps: 12 });
            for (const endpoint of [page, peer]) await endpoint.waitForFunction(() =>
                (window as any).__mirrorController.trajectory.getTrajectoryState().isPlaying
                && (window as any).__mirrorController.trajectory.getTrajectoryState().fps === 12);
            await canvas.locator('[data-molsysviewer-trajectory-playback="play"]').click();
            for (const endpoint of [page, peer]) await endpoint.waitForFunction(() => !(window as any).__mirrorController.trajectory.getTrajectoryState().isPlaying);
            await page.evaluate(() => (window as any).__popupFixtureDrain());
            await frameEqual();
            for (const endpoint of [page, peer]) await endpoint.waitForFunction(() => {
                const c = (window as any).__mirrorController;
                const frame = c.trajectory.getTrajectoryState().currentFrame;
                return c.interactionSummaries.find((x: any) => x.tag === "mirror-hbonds")?.frame === frame;
            });
            const stoppedFrame = await page.evaluate(() => (window as any).__mirrorController.trajectory.getTrajectoryState().currentFrame);
            await peer.evaluate(async () => { for (let i = 0; i < 12; i++) await new Promise(requestAnimationFrame); });
            await frameEqual();
            assert.equal(await peer.evaluate(() => (window as any).__mirrorController.trajectory.getTrajectoryState().currentFrame), stoppedFrame);
            progress(`stopped ${canvas === page ? "primary" : "popup"} trajectory geometry received`);
        }
        await cameraEqual();
        assert.deepEqual(errors, []);
        progress("local layout and stopped trajectory geometry received");
        assert.deepEqual(await page.evaluate(() => (window as any).__popupFixtureErrors), []);
        console.log("[E2E popup mirror] bidirectional focus/reset/drag/wheel, single motion/playback clocks, exact atom subsets, native shape/annotation picks and markers, local Dock, scene objects and frame-specific hbonds converge");
    } finally {
        page.off("pageerror", onError);
        await page.evaluate(async () => { (window as any).__popupWidgetDispose?.(); await (window as any).__popupFixtureDrain?.(); });
        await bridge.close();
        await releaseFixture?.();
        if (popup && !popup.isClosed()) await popup.close();
    }
}
