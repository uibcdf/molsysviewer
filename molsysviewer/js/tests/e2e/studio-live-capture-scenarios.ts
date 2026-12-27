import assert from "node:assert/strict";
import { access, readFile } from "node:fs/promises";
import { resolve } from "node:path";
import type { Page } from "playwright";
import { PythonFixtureBridge } from "./python-fixture-bridge";
import { captureCanvasPopupControllers, mountCanvasPopupFixture } from "./canvas-popup-fixture";
import { checkStudioCancelBeforeDraw } from "./studio-before-draw-scenarios";
import { checkStudioCameraIntent } from "./studio-camera-intent-scenarios";
import { installCameraPacketHold } from "./camera-packet-hold";
import { observeBoxDraws, boxDrawMark, expectBoxDraw, disposeBoxDraws } from "./studio-box-display-scenarios";
import { checkStudioCaptureInDraw } from "./studio-capture-draw-scenario";

/** Actual widget/authority receiving, including correlated canvas and file bytes. */
export async function checkStudioLiveCapture(page: Page, dir: string, workspace: string) {
    const progress = (phase: string) => console.log(`[E2E Studio live] ${phase}`);
    const bridge = new PythonFixtureBridge(resolve(dir, "studio-live-capture-bridge.py"), resolve(dir, "../../../.."),
        90000, { args: ["--exercise-session-size-advisory"] });
    const errors: string[] = [];
    const onError = (error: Error) => errors.push(String(error));
    page.on("pageerror", onError);
    let release: (() => Promise<void>) | undefined;
    let popup: Page | undefined;
    let panel: Page | undefined;
    try {
        release = await mountCanvasPopupFixture(page, bridge);
        await captureCanvasPopupControllers(page, true, `(${installCameraPacketHold.toString()})();`);
        progress("persistent widget authority loaded");
        await page.evaluate(() => {
            const w = window as any, model = w.__popupWidgetModel;
            const transport: any = w.__studioCaptureTransport = { inbound: [], outbound: [], peerCameras: [], held: [], hold: false };
            window.addEventListener("message", event => {
                const wire = event.data;
                if (wire?.envelope?.action === "molsysviewer-sync-camera" && wire.channel?.mode === "canvas") {
                    transport.peerCameras.push(structuredClone(wire.envelope.payload));
                }
            });
            const send = model.send.bind(model);
            // Only the transport is observed/delayed. Every held reply was
            // sampled by the real renderer through the production handler.
            model.send = (message: any) => {
                const event = message.payload ?? message;
                if (event.action === "save_work_file") transport.lastSaveEnvelope = structuredClone(message);
                if (event.event === "visual_state_snapshot" || ["structure_data_begin_ack", "structure_data_chunk_ack", "structure_data_complete", "structure_data_failed"].includes(event.event)
                    || (event.event === "interaction_context_action"
                    && typeof event.request_id === "string")) transport.outbound.push(structuredClone(event));
                if (transport.hold && event.event === "visual_state_snapshot") transport.held.push(message);
                else send(message);
            };
            model.on("msg:custom", (message: any) => {
                const content = message.payload ?? message;
                if (["request_visual_state", "cancel_visual_state", "opening_progress", "system_load_result", "studio_action_result", "set_camera_snapshot", "reset_view", "zoom", "set_trajectory_frame",
                    "structure_data_begin", "structure_data_chunk", "structure_data_cancel"].includes(content.op)) transport.inbound.push(structuredClone(content));
            });
            w.__studioReleaseCapture = () => {
                transport.hold = false;
                for (const message of transport.held.splice(0)) send(message);
            };
            w.__studioDeliverCapture = (requestId: string) => {
                const index = transport.held.findIndex((message: any) => message.payload.request_id === requestId);
                if (index < 0) throw new Error("The requested real capture reply is not held.");
                send(transport.held.splice(index, 1)[0]);
            };
        });
        const drain = async () => {
            await page.evaluate(() => (window as any).__popupFixtureDrain());
            assert.deepEqual(await page.evaluate(() => (window as any).__popupFixtureErrors), []);
        };
        const identity = (endpoint: Page) => endpoint.evaluate(() => {
            const channel = (window as any).molsysviewer_popup_channel;
            return { popup: !!channel, endpoint: channel?.popupEndpointId
                ?? `widget-host:${(window as any).__popupWidgetModel.get("runtime_session_id")}` };
        });
        const observeRuntime = async (endpoint: Page) => endpoint.evaluate(() => {
            const w = window as any, c = w.__mirrorController;
            const operations: {
                phase: string; message: unknown; at: number; camera: unknown; trajectory: unknown;
                transition?: boolean; sceneBounds?: { center: number[]; radius: number };
            }[] = w.__studioAppliedOps = [];
            const observe = (phase: string, message?: any) => {
                const bounds = c.plugin.canvas3d?.boundingSphere;
                operations.push({ phase, message, at: performance.now(),
                    camera: c.getCameraSnapshot(), trajectory: c.trajectory.getTrajectoryState(),
                    transition: c.plugin.canvas3d?.camera.transition.inTransition,
                    sceneBounds: bounds ? { center: [...bounds.center], radius: bounds.radius } : undefined,
                });
            };
            const handle = c.handleMessage.bind(c);
            c.handleMessage = async (...args: any[]) => {
                const relevant = ["clear_all", "set_camera_snapshot", "reset_view", "zoom", "set_trajectory_frame"].includes(args[0]?.op);
                if (relevant) observe("message-begin", args[0]);
                try { return await handle(...args); }
                finally { if (relevant) observe("message-end", args[0]); }
            };
            const load = c.loadArrayNativeMolSysPayload.bind(c);
            c.loadArrayNativeMolSysPayload = async (...args: any[]) => {
                observe("array-load-begin");
                try { return await load(...args); }
                finally { observe("array-load-end"); }
            };
        });
        await observeRuntime(page);
        await observeBoxDraws(page);
        const openWork = async (owner: Page) => {
            await owner.bringToFront();
            if (await owner.evaluate(() => !!(window as any).molsysviewer_init_options?.isPanelOnly)) {
                // The adopted panel uses the popup's native window.open, so it
                // deliberately needs no controller instrumentation of its own.
                const navigation = owner.getByLabel("Studio section", { exact: true });
                if (await navigation.isVisible()) await navigation.selectOption("export");
                else await owner.locator('[data-molsysviewer-group-panel-tab="export"]').click();
            } else {
                await owner.evaluate(() => {
                    const c = (window as any).__mirrorController;
                    c.setPanelMode("navigate", true);
                    c.groupPanel.openSection("export");
                });
            }
            const work = owner.locator('[data-molsysviewer-work-files]');
            await work.waitFor({ state: "visible" });
            return work;
        };
        const rotate = async (canvas: Page) => {
            await canvas.bringToFront();
            await canvas.evaluate(() => (window as any).__mirrorController.setPanelMode("navigate", false));
            const before = await canvas.evaluate(() => (window as any).__mirrorController.getCameraSnapshot().position);
            const box = await canvas.locator("canvas").boundingBox(); assert.ok(box);
            const start = { x: box.x + box.width * .55, y: box.y + box.height * .65 };
            assert.ok(await canvas.evaluate(point => document.elementFromPoint(point.x, point.y)?.tagName === "CANVAS", start),
                "rotation must hit the visible molecular canvas");
            await canvas.mouse.move(start.x, start.y);
            await canvas.mouse.down();
            await canvas.mouse.move(box.x + box.width * .7, box.y + box.height * .72, { steps: 14 });
            await canvas.mouse.up();
            await canvas.waitForFunction(previous => (window as any).__mirrorController.getCameraSnapshot().position
                .some((value: number, index: number) => Math.abs(value - previous[index]) > 1e-4), before);
            return before;
        };
        const changeFrame = async (canvas: Page) => {
            const current = await canvas.evaluate(() => (window as any).__mirrorController.trajectory.getTrajectoryState().currentFrame);
            const next = current === 2 ? current - 1 : current + 1;
            await canvas.locator(`[data-molsysviewer-trajectory-step="${current === 2 ? "previous" : "next"}"]`).click();
            await canvas.waitForFunction(index => (window as any).__mirrorController.trajectory.getTrajectoryState().currentFrame === index, next);
            await drain();
            return next;
        };
        const awaitResult = async (owner: Page, action: string, before: number) => {
            await page.waitForFunction(({ action, before }) => (window as any).__studioCaptureTransport.inbound.slice(before)
                .some((message: any) => message.op === "studio_action_result" && message.action === action), { action, before });
            await drain();
            await owner.getByLabel("Path in Python session", { exact: true }).waitFor({ state: "visible" });
            await owner.waitForFunction(() => document.querySelector<HTMLInputElement>('[data-molsysviewer-work-file-path]')?.disabled === false);
            assert.ok(await owner.getByLabel("Path in Python session", { exact: true }).isEnabled());
            return page.evaluate(({ action, before }) => (window as any).__studioCaptureTransport.inbound.slice(before)
                .find((message: any) => message.op === "studio_action_result" && message.action === action), { action, before });
        };
        const submit = async (owner: Page, action: "save_work_file" | "restore_work_file") => {
            const before = await page.evaluate(() => (window as any).__studioCaptureTransport.inbound.length);
            const work = await openWork(owner);
            if (action === "save_work_file") await work.getByRole("button", { name: "Save file", exact: true }).click();
            else {
                await work.getByRole("button", { name: "Restore file…", exact: true }).click();
                await work.getByRole("button", { name: "Confirm restore", exact: true }).click();
            }
            return awaitResult(owner, action, before);
        };
        const restoreAndCompare = async (owner: Page, canvas: Page, saved: any) => {
            const work = await openWork(owner);
            const draft = {
                path: await work.getByLabel("Path in Python session", { exact: true }).inputValue(),
                kind: await work.getByLabel("Work file format", { exact: true }).inputValue(),
                overwrite: await work.getByLabel("Allow overwriting an existing file", { exact: true }).isChecked(),
            };
            await rotate(canvas);
            await changeFrame(canvas);
            const changed = await canvas.evaluate(() => (window as any).__mirrorController.getCameraSnapshot());
            assert.notDeepEqual(changed.position, saved.view.camera.position);
            const boxMark = await boxDrawMark(canvas);
            const result = await submit(owner, "restore_work_file");
            assert.equal(result.ok, true);
            const ownerIdentity = await identity(owner);
            const intent = await page.evaluate(requestId => (window as any).__studioCaptureTransport.outbound
                .find((event: any) => event.action === "restore_work_file" && event.request_id === requestId), result.request_id);
            assert.equal(intent._studio_owner_endpoint_id, ownerIdentity.endpoint);
            assert.equal(result.target_endpoint_id, ownerIdentity.endpoint);
            if (draft.kind === "session") {
                const stages = await page.evaluate(requestId => (window as any).__studioCaptureTransport.inbound
                    .filter((m: any) => m.op === "opening_progress" && m.request_id === requestId)
                    .map((m: any) => [m.stage, m.target_endpoint_id]), result.request_id);
                assert.deepEqual(stages, ["queued", "reading_manifest", "extracting_system", "reading_system",
                    "checking_session", "reading_sources", "checking_identity", "checking_scene"]
                    .map(stage => [stage, ownerIdentity.endpoint]));
            }
            try {
                await canvas.waitForFunction(saved => {
                    const c = (window as any).__mirrorController, camera = c.getCameraSnapshot();
                    return c.trajectory.getTrajectoryState().currentFrame === saved.view.structure_index
                        && ["position", "target", "up"].every(key => camera[key].every((value: number, index: number) =>
                            Math.abs(value - saved.view.camera[key][index]) < 1e-5));
                }, saved);
            } catch (error) {
                const windows = await Promise.all([page, popup, panel].filter((endpoint): endpoint is Page => !!endpoint)
                    .map(endpoint => endpoint.evaluate(() => {
                        const w = window as any, c = w.__mirrorController;
                        const channel = w.molsysviewer_popup_channel;
                        return { channel: channel ? { mode: channel.mode, popupEndpointId: channel.popupEndpointId,
                            hostEndpointId: channel.hostEndpointId, viewerId: channel.viewerId, sessionId: channel.sessionId } : undefined,
                            camera: c?.getCameraSnapshot(),
                            trajectory: c?.trajectory.getTrajectoryState(), transition: c?.plugin.canvas3d?.camera.transition.inTransition,
                            sceneBounds: c?.plugin.canvas3d?.boundingSphere, frameRequestToken: c?.frameRequestToken,
                            hasIntentionalViewpoint: c?.state?.hasIntentionalViewpoint(),
                            structures: c?.plugin.managers.structure.hierarchy.current.structures.map((entry: any) => ({
                                ref: entry.cell.transform.ref, elements: entry.cell.obj?.data.elementCount,
                                modelNums: entry.cell.obj?.data.models.map((model: any) => model.modelNum),
                            })), applied: w.__studioAppliedOps, transport: w.__studioCaptureTransport,
                        };
                    })));
                const authority = await bridge.request([{ studio_inspect: true }]);
                console.error("[E2E Studio live restore diagnostic]", JSON.stringify({ draft, expected: saved.view, windows,
                    authority: authority.authority_state.view }));
                await page.screenshot({ path: resolve(dir, "../../../../.pytest_cache/robustness-20261106/studio-live-restore-primary-failure.png") });
                await popup?.screenshot({ path: resolve(dir, "../../../../.pytest_cache/robustness-20261106/studio-live-restore-popup-failure.png") });
                throw error;
            }
            await expectBoxDraw(canvas, saved.box_display.structure_index, boxMark, saved.view.camera);
            assert.ok(await owner.locator('[data-molsysviewer-work-files]').isVisible(), "restore returns to its requesting controls");
            assert.equal(await work.getByLabel("Path in Python session", { exact: true }).inputValue(), draft.path);
            assert.equal(await work.getByLabel("Work file format", { exact: true }).inputValue(), draft.kind);
            assert.equal(await work.getByLabel("Allow overwriting an existing file", { exact: true }).isChecked(), draft.overwrite);
            assert.ok((await work.locator('[data-molsysviewer-work-file-status]').innerText())
                .includes(`Restored ${draft.kind === "state" ? "scene state" : "experimental session"}`));
        };
        const saveAndInspect = async (owner: Page, canvas: Page, path: string, kind: "state" | "session") => {
            await rotate(canvas);
            const frame = await changeFrame(canvas);
            const boxMark = await boxDrawMark(canvas);
            const work = await openWork(owner);
            await work.getByLabel("Work file format", { exact: true }).selectOption(kind);
            const advisory = work.locator('[data-molsysviewer-session-size-warning]');
            if (kind === "session") {
                await advisory.waitFor({ state: "visible" });
                assert.match(await advisory.innerText(), /saves 3 structures of 62 atoms/);
            } else {
                await advisory.waitFor({ state: "hidden" });
            }
            await work.getByLabel("Path in Python session", { exact: true }).fill(path);
            const outboundStart = await page.evaluate(() => (window as any).__studioCaptureTransport.outbound.length);
            const result = await submit(owner, "save_work_file");
            assert.equal(result.ok, true, JSON.stringify(result));
            assert.ok((await work.locator('[data-molsysviewer-work-file-status]').innerText())
                .includes(`Saved ${kind === "state" ? "scene state" : "experimental session"}`));
            const observed = await page.evaluate(start => {
                const t = (window as any).__studioCaptureTransport;
                const outbound = t.outbound.slice(start);
                const save = outbound.find((event: any) => event.action === "save_work_file");
                const snapshot = outbound.find((event: any) => event.event === "visual_state_snapshot");
                const request = t.inbound.find((message: any) => message.op === "request_visual_state" && message.request_id === snapshot?.request_id);
                return { save, snapshot, request };
            }, outboundStart);
            assert.ok(observed.request && observed.snapshot, "save must obtain its own real renderer reply");
            assert.equal(observed.snapshot.capture_revision, observed.request.capture_revision);
            assert.equal(observed.snapshot.ok, true);
            assert.equal(observed.snapshot.structure_index, frame);
            const canvasIdentity = await identity(canvas), ownerIdentity = await identity(owner);
            assert.equal(observed.save._capture_endpoint_id, canvasIdentity.endpoint);
            assert.equal(observed.save._work_file_owner_endpoint_id, ownerIdentity.endpoint);
            assert.equal(observed.save._studio_owner_endpoint_id, ownerIdentity.endpoint);
            if (canvasIdentity.popup) {
                assert.equal(observed.request.target_endpoint_id, canvasIdentity.endpoint);
                assert.equal(observed.snapshot._capture_endpoint_id, canvasIdentity.endpoint);
            } else {
                assert.equal(observed.request.target_endpoint_id ?? canvasIdentity.endpoint, canvasIdentity.endpoint);
                assert.equal(observed.snapshot._capture_endpoint_id ?? canvasIdentity.endpoint, canvasIdentity.endpoint);
            }
            assert.equal(result.request_id, observed.save.request_id);
            assert.equal(result.target_endpoint_id ?? (ownerIdentity.popup ? undefined : ownerIdentity.endpoint), ownerIdentity.endpoint);
            const inspected = await bridge.request([{ studio_artifact: path, file_kind: kind }]);
            const saved = inspected.saved_state;
            assert.deepEqual(saved.view.camera, observed.snapshot.snapshot, "disk camera equals the correlated live reply exactly");
            assert.equal(saved.view.structure_index, frame);
            assert.equal(saved.box_display.structure_index, frame);
            assert.equal(saved.box_display.color, 0xff0000);
            assert.equal(saved.box_display.alpha, .7);
            assert.ok(Math.abs(saved.box_display.width_angstrom - 1.25) < 1e-12);
            await expectBoxDraw(canvas, frame, boxMark, saved.view.camera);
            assert.ok(saved.annotations.some((annotation: any) => annotation.tag === "live-note"));
            if (kind === "state") assert.deepEqual(JSON.parse(await readFile(path, "utf8")), saved);
            else {
                assert.equal((await readFile(path)).subarray(0, 2).toString(), "PK");
                assert.equal(inspected.session_manifest.format, "molsysviewer-session");
                assert.ok(inspected.session_members.includes("structure.h5msm"));
            }
            return saved;
        };

        let work = await openWork(page);
        const fileKind = work.getByLabel("Work file format", { exact: true });
        const advisory = work.locator('[data-molsysviewer-session-size-warning]');
        await fileKind.selectOption("session");
        await advisory.waitFor({ state: "visible" });
        assert.match(await advisory.innerText(), /Save a scene state JSON/);
        await fileKind.selectOption("state");
        await advisory.waitFor({ state: "hidden" });
        const missing = resolve(workspace, "missing-directory", "review.json");
        await work.getByLabel("Path in Python session", { exact: true }).fill(missing);
        assert.equal((await submit(page, "save_work_file")).ok, false);
        assert.equal(await work.locator('[data-molsysviewer-work-file-status]').getAttribute("role"), "alert");
        assert.equal(await work.getByLabel("Path in Python session", { exact: true }).inputValue(), missing);

        const primaryState = resolve(workspace, "primary-review.json");
        const saved = await saveAndInspect(page, page, primaryState, "state");
        const bytes = await readFile(primaryState, "utf8");
        assert.equal((await submit(page, "save_work_file")).ok, false, "existing files require explicit overwrite");
        assert.equal(await readFile(primaryState, "utf8"), bytes);
        await work.getByLabel("Allow overwriting an existing file", { exact: true }).check();
        await page.evaluate(() => {
            const c = (window as any).__mirrorController;
            c.groupPanel.openSection("viewport"); c.groupPanel.openSection("export");
        });
        assert.equal(await work.getByLabel("Path in Python session", { exact: true }).inputValue(), primaryState);
        assert.equal(await work.getByLabel("Work file format", { exact: true }).inputValue(), "state");
        assert.equal(await work.getByLabel("Allow overwriting an existing file", { exact: true }).isChecked(), true);
        const restoreCount = await page.evaluate(() => (window as any).__studioCaptureTransport.outbound.filter((event: any) => event.action === "restore_work_file").length);
        await work.getByRole("button", { name: "Restore file…", exact: true }).click();
        await work.getByRole("button", { name: "Cancel", exact: true }).click();
        assert.equal(await work.getByRole("button", { name: "Confirm restore", exact: true }).count(), 0);
        assert.equal(await page.evaluate(() => (window as any).__studioCaptureTransport.outbound.filter((event: any) => event.action === "restore_work_file").length), restoreCount);
        await restoreAndCompare(page, page, saved);
        const overwritten = await saveAndInspect(page, page, primaryState, "state");
        assert.notDeepEqual(overwritten.view.camera.position, saved.view.camera.position);
        const primarySession = await saveAndInspect(page, page, resolve(workspace, "primary-review.msv"), "session");
        const beforeCancel = await bridge.request([{ studio_inspect: true }]);
        await bridge.request([{ busy_readers: true }]);
        try {
            work = await openWork(page);
            await work.getByRole("button", { name: "Restore file…", exact: true }).click();
            await work.getByRole("button", { name: "Confirm restore", exact: true }).click();
            await work.getByText("Waiting for a reader…", { exact: true }).waitFor();
            await work.getByRole("button", { name: "Cancel opening", exact: true }).click();
            await work.locator("[data-molsysviewer-work-file-status]").filter({ hasText: /cancelled/i }).waitFor();
            assert.ok(await work.getByLabel("Path in Python session", { exact: true }).isEnabled());

            await page.evaluate(() => (window as any).__mirrorController.groupPanel.openSystemLoading());
            const loading = page.locator("[data-molsysviewer-system-load]");
            await loading.locator("[data-molsysviewer-load-operation]").selectOption("replace");
            await loading.locator('[data-molsysviewer-load-field="source"]').fill("181L");
            await loading.locator("[data-molsysviewer-load-submit]").click();
            await loading.getByText("Waiting for a reader…", { exact: true }).waitFor();
            await loading.getByRole("button", { name: "Cancel opening", exact: true }).click();
            await loading.locator("[data-molsysviewer-load-status]").filter({ hasText: /cancelled/i }).waitFor();
            assert.ok(await loading.locator("[data-molsysviewer-load-submit]").isEnabled());
            assert.equal(await loading.locator('[data-molsysviewer-load-field="source"]').inputValue(), "181L");
        } finally {
            await bridge.request([{ busy_readers: false }]);
        }
        await drain();
        const afterCancel = await bridge.request([{ studio_inspect: true }]);
        assert.deepEqual(afterCancel.authority_state, beforeCancel.authority_state);
        progress("cancelled MSV and molecular replacement preserved the live scene");
        await restoreAndCompare(page, page, primarySession);
        progress("primary state/session roundtrips and file controls passed");
        await checkStudioCaptureInDraw({ page, path: resolve(workspace, "completed-draw-review.json"), openWork, awaitResult });
        progress("saved camera/frame belongs to the completed draw before a later native camera change");

        // Cancel a pending capture, then deliver its real late reply. No writer
        // may be entered after the authoritative cancellation acknowledgment.
        work = await openWork(page);
        const cancelled = resolve(workspace, "cancelled-review.json");
        await work.getByLabel("Work file format", { exact: true }).selectOption("state");
        await work.getByLabel("Path in Python session", { exact: true }).fill(cancelled);
        await page.evaluate(() => { (window as any).__studioCaptureTransport.hold = true; });
        await work.getByRole("button", { name: "Save file", exact: true }).click();
        await page.waitForFunction(() => (window as any).__studioCaptureTransport.held.length === 1);
        assert.ok(await work.getByLabel("Path in Python session", { exact: true }).isDisabled());
        await work.getByRole("button", { name: "Cancel save", exact: true }).click();
        await work.locator('[data-molsysviewer-work-file-status]').filter({ hasText: /cancelled/i }).waitFor();
        assert.ok(await work.getByLabel("Path in Python session", { exact: true }).isEnabled());
        await page.evaluate(() => (window as any).__studioReleaseCapture());
        await drain();
        await assert.rejects(access(cancelled), { code: "ENOENT" });
        assert.equal(await work.getByLabel("Path in Python session", { exact: true }).inputValue(), cancelled);
        progress("pending cancellation rejected its late renderer reply without writing");
        await checkStudioCancelBeforeDraw({ page, owner: page, canvas: page, path: resolve(workspace, "cancel-before-primary-draw.json"), openWork, identity, drain });
        progress("primary cancellation before a real draw released its controls and scene queue");

        await page.evaluate(() => (window as any).__mirrorController.setPanelMode("navigate", false));
        const opened = page.waitForEvent("popup");
        await page.getByTitle("Open popup", { exact: true }).click();
        popup = await opened;
        popup.on("pageerror", onError);
        await popup.waitForFunction(() => !!(window as any).__mirrorController);
        await popup.locator("#molsysviewer-loading").waitFor({ state: "hidden" });
        await popup.waitForFunction(() => {
            const c = (window as any).__mirrorController;
            return c.getStructureData()?.elementCount > 0 && c.plugin.canvas3d?.reprCount.value > 0;
        });
        await observeRuntime(popup);
        await observeBoxDraws(popup);
        await checkStudioCancelBeforeDraw({ page, owner: popup, canvas: popup, path: resolve(workspace, "cancel-before-popup-draw.json"), openWork, identity, drain });
        progress("canvas popup cancellation before a real draw released its controls and scene queue");

        // A primary verdict with the same id must not complete another
        // window's pending GUI save. Both snapshots come from real renderers.
        const collisionPopupPath = resolve(workspace, "collision-popup.json");
        const collisionPrimaryPath = resolve(workspace, "collision-primary.json");
        const popupWork = await openWork(popup);
        await popupWork.getByLabel("Path in Python session", { exact: true }).fill(collisionPopupPath);
        await popup.evaluate(() => {
            const w = window as any, c = w.__mirrorController;
            const handle = c.handleMessage.bind(c);
            w.__studioCollisionCameraReceived = false;
            c.handleMessage = async (...args: any[]) => {
                const result = await handle(...args);
                if (args[0]?.op === "set_camera_snapshot") w.__studioCollisionCameraReceived = true;
                return result;
            };
        });
        await page.evaluate(() => { (window as any).__studioCaptureTransport.hold = true; });
        await popupWork.getByRole("button", { name: "Save file", exact: true }).click();
        await page.waitForFunction(() => (window as any).__studioCaptureTransport.held.length === 1);
        const collision = await page.evaluate(path => {
            const w = window as any, t = w.__studioCaptureTransport;
            const envelope = t.lastSaveEnvelope;
            const owner = envelope.payload._work_file_owner_endpoint_id;
            if (!owner || owner === envelope.endpointId) throw new Error("The pending save must belong to the real popup.");
            const requestId = envelope.payload.request_id, primary = envelope.endpointId;
            // This is another authenticated host intention over the fixture's
            // real comm, deliberately sharing only the domain request id.
            w.__popupWidgetModel.send({ ...envelope, messageId: `primary-collision:${envelope.messageId}`,
                payload: { ...envelope.payload, request_id: requestId, path,
                    _studio_owner_endpoint_id: primary, _work_file_owner_endpoint_id: primary, _capture_endpoint_id: primary } });
            return { requestId, popup: owner, primary };
        }, collisionPrimaryPath);
        await page.waitForFunction(() => (window as any).__studioCaptureTransport.held.length === 2);
        const collisionReplies = await page.evaluate(popupId => {
            const t = (window as any).__studioCaptureTransport;
            const popup = t.held.find((message: any) => message.payload._capture_endpoint_id === popupId)?.payload;
            const primary = t.held.find((message: any) => message.payload._capture_endpoint_id !== popupId)?.payload;
            if (!popup || !primary) throw new Error("Both real renderer replies are required.");
            (window as any).__studioDeliverCapture(primary.request_id);
            return { popup, primary };
        }, collision.popup);
        await page.waitForFunction(collision => (window as any).__studioCaptureTransport.inbound.some((message: any) =>
            message.op === "studio_action_result" && message.request_id === collision.requestId
            && message.target_endpoint_id === collision.primary && message.ok), collision);
        // A same-value camera projection supplies a real popup queue barrier.
        // Any incorrectly broadcast primary verdict would precede this op.
        await page.evaluate(snapshot => (window as any).__popupWidgetModel.send({ mirror_fixture: "camera", snapshot }), collisionReplies.primary.snapshot);
        await popup.waitForFunction(() => (window as any).__studioCollisionCameraReceived);
        await drain();
        assert.ok(await popupWork.getByLabel("Path in Python session", { exact: true }).isDisabled(), "a primary result cannot unlock a popup save with the same id");
        assert.doesNotMatch(await popupWork.locator('[data-molsysviewer-work-file-status]').innerText(), /Saved scene state/);
        await assert.rejects(access(collisionPopupPath), { code: "ENOENT" });
        assert.deepEqual(JSON.parse(await readFile(collisionPrimaryPath, "utf8")).view.camera, collisionReplies.primary.snapshot);
        await page.evaluate(() => (window as any).__studioReleaseCapture());
        await popup.waitForFunction(() => document.querySelector<HTMLInputElement>('[data-molsysviewer-work-file-path]')?.disabled === false);
        await drain();
        assert.ok((await popupWork.locator('[data-molsysviewer-work-file-status]').innerText()).includes("Saved scene state"));
        assert.deepEqual(JSON.parse(await readFile(collisionPopupPath, "utf8")).view.camera, collisionReplies.popup.snapshot);
        progress("same-id primary verdict left the popup save pending until its own reply");

        for (const kind of ["state", "session"] as const) {
            const file = resolve(workspace, `popup-review.${kind === "state" ? "json" : "msv"}`);
            const captured = await saveAndInspect(popup, popup, file, kind);
            await restoreAndCompare(popup, popup, captured);
            progress(`canvas popup ${kind} roundtrip passed`);
        }

        // Correlated Studio ownership also applies to ordinary list actions.
        // Their controls must receive the verdict after Python changes the real scene.
        await popup.evaluate(() => (window as any).__mirrorController.groupPanel.openSection("annotations"));
        const management = popup.locator('[data-molsysviewer-list-management="annotations"]');
        if (!await management.evaluate((element: HTMLDetailsElement) => element.open)) await management.locator(":scope > summary").click();
        const marked = popup.locator('[data-molsysviewer-list-mark="annotations:live-note"]');
        for (const operation of ["hide", "show"]) {
            await marked.check();
            const before = await page.evaluate(() => (window as any).__studioCaptureTransport.inbound.length);
            await popup.locator(`[data-molsysviewer-list-batch="annotations:${operation}"]`).click();
            await page.waitForFunction(before => (window as any).__studioCaptureTransport.inbound.slice(before)
                .some((message: any) => message.op === "studio_action_result" && message.action === "batch_scene_objects"), before);
            const received = await page.evaluate(before => {
                const t = (window as any).__studioCaptureTransport;
                const result = t.inbound.slice(before).find((message: any) => message.op === "studio_action_result" && message.action === "batch_scene_objects");
                return { result, intent: t.outbound.find((event: any) => event.action === "batch_scene_objects" && event.request_id === result.request_id) };
            }, before);
            assert.equal(received.result.ok, true, JSON.stringify(received.result));
            const owner = await identity(popup);
            assert.equal(received.intent._studio_owner_endpoint_id, owner.endpoint);
            assert.equal(received.result.target_endpoint_id, owner.endpoint);
            await popup.waitForFunction(hidden => {
                const c = (window as any).__mirrorController;
                return c.annotationSummaries.find((annotation: any) => annotation.tag === "live-note")?.hidden === hidden
                    && document.querySelector<HTMLInputElement>('[data-molsysviewer-list-mark="annotations:live-note"]')?.disabled === false
                    && document.querySelector<HTMLElement>('[data-molsysviewer-group-panel-section="annotations"]')?.innerText.includes("Completed.");
            }, operation === "hide");
        }
        progress("popup correlated batch hide/show received only its owning verdicts");
        await openWork(popup);
        // This canvas reserves the adopted panel through its own window.open.
        // Observe that window's real controller creation as well as the host's.
        await captureCanvasPopupControllers(popup, false);
        const detached = popup.waitForEvent("popup");
        await popup.getByTitle("Popout panel to external window", { exact: true }).click();
        panel = await detached;
        panel.on("pageerror", onError);
        await panel.locator("#molsysviewer-loading").waitFor({ state: "hidden" });
        await panel.locator('[data-molsysviewer-group-panel-tab="export"]').waitFor({ state: "attached" });
        assert.equal(await panel.locator("canvas").isVisible(), false);
        assert.equal(await panel.evaluate(() => (window as any).__mirrorController.plugin.animationLoop.isAnimating), false,
            "Studio-only native rendering stays stopped");
        assert.equal(await popup.evaluate(() => (window as any).__mirrorController.plugin.animationLoop.isAnimating), true,
            "the originating molecular canvas keeps rendering");
        let detachedSaved: any;
        for (const kind of ["state", "session"] as const) {
            const file = resolve(workspace, `detached-review.${kind === "state" ? "json" : "msv"}`);
            const captured = await saveAndInspect(panel, popup, file, kind);
            detachedSaved = captured;
            await restoreAndCompare(panel, popup, captured);
            progress(`detached Studio ${kind} roundtrip used its originating canvas`);
        }
        const beforeCopy = await page.evaluate(() => (window as any).__studioCaptureTransport.outbound.length);
        const navigation = panel.getByLabel("Studio section", { exact: true });
        if (await navigation.isVisible()) await navigation.selectOption("viewport");
        else await panel.locator('[data-molsysviewer-group-panel-tab="viewport"]').click();
        await panel.getByRole("button", { name: "Copy Python for camera", exact: true }).click();
        await page.waitForFunction(() => (window as any).__studioCaptureTransport.inbound.some((m: any) =>
            m.op === "studio_action_result" && m.action === "copy_camera_python"));
        await drain();
        const copy = await page.evaluate(start => {
            const t = (window as any).__studioCaptureTransport;
            const events = t.outbound.slice(start);
            return {
                intent: events.find((m: any) => m.action === "copy_camera_python"),
                reply: events.find((m: any) => m.event === "visual_state_snapshot"),
                result: t.inbound.find((m: any) => m.op === "studio_action_result" && m.action === "copy_camera_python"),
            };
        }, beforeCopy);
        assert.ok(copy.result.ok, JSON.stringify(copy.result));
        assert.equal(copy.result.request_id, copy.intent.request_id);
        assert.equal(copy.result.target_endpoint_id, (await identity(panel)).endpoint);
        assert.equal(copy.intent._capture_endpoint_id, (await identity(popup)).endpoint);
        assert.equal(copy.reply._capture_endpoint_id, copy.intent._capture_endpoint_id);
        assert.match(copy.result.python_code, /^view\.camera\.set_snapshot\(/);
        assert.ok(copy.result.python_code.includes(`'mode': '${copy.reply.snapshot.mode}'`));
        await panel.getByText(/Python copied\.|Select and copy the Python code\./).waitFor();
        await openWork(panel);
        progress("detached Copy Python received the camera from its own canvas");
        await checkStudioCameraIntent({ page, owner: panel, canvas: popup, saved: detachedSaved, openWork, rotate, drain });
        progress("old genuine camera packet refused; new input and partial/nonunit-up camera intents completed on real draws");
        await checkStudioCancelBeforeDraw({ page, owner: panel, canvas: popup, path: resolve(workspace, "cancel-before-origin-draw.json"), openWork, identity, drain });
        progress("detached Studio cancellation released its owner and originating canvas before a draw");
        assert.deepEqual(errors, []);
        console.log("[E2E Studio] persistent primary/popup/detached saves captured exact camera/frame, restored perturbed scenes, and cancelled without writing");
    } finally {
        await disposeBoxDraws(page);
        if (popup) await disposeBoxDraws(popup);
        await panel?.close();
        await popup?.close();
        await page.evaluate(async () => {
            (window as any).__popupWidgetDispose?.();
            await (window as any).__popupFixtureDrain?.();
        }).catch(() => {});
        await release?.();
        await bridge.close();
        page.off("pageerror", onError);
    }
}
