// src/index.ts

import { MolSysViewerController, suppressCanvasContextMenu } from "./managers/viewer-controller";
import { handleFrontendRequest, isFrontendControl, isFrontendRequest, isStudioWorkFileResult,
    VisualStateCaptureRequests, captureAtScenePrefix, needsCaptureReservation } from "./messages/frontend-requests";
import { ViewerMessage } from "./messages/viewer-messages";
import { trajectorySyncToAuthority } from "./messages/trajectory-intent";
import { frontendSceneProjection, FRONTEND_CONTEXT_ACTIONS } from "./messages/frontend-scene-projection";
import { bootPopup } from "./popup/popup-logic";
import { PopupHostManager } from "./managers/popup-host";
import { StudioImageExports } from "./managers/studio-image-exports";
import { PopupSceneSnapshots } from "./messages/popup-scene-snapshots";
import { resultSurface } from "./ui/presentation-surface";
export { presentationSurface } from "./ui/presentation-surface";
import { collectionCanvases } from "./ui/collection-surface";
import { matchesCollectionDraw, type RuntimeEnvelope } from "./messages/runtime-router";
import { createSecureRuntimeId } from "./messages/popup-channel";
export { collectionSurface } from "./ui/collection-surface";
import { guardCollectionDraw, waitForCanvasDraw } from "./managers/canvas-draw";
import { captureStructuralGeometry } from "./messages/structural-geometry";
import { CameraSync, CameraSyncState } from "./managers/camera-sync";
import { syncTrajectoryFrames } from "./managers/trajectory-sync";
import { attachNotebookMotion } from "./managers/notebook-motion";
import { mountControls } from "./ui/controls";
import { createLocalUiModel } from "./ui/local-ui-model";
import { createLogger } from "./utils/logger";
import type {
    LoadMolSysArrayPayloadMessage,
    StructureDataBeginMessage,
    StructureDataCancelMessage,
    StructureDataChunkMessage,
} from "./messages/array-native-transport";
import {
    ArrayNativeStreamReceiver,
    bindStreamEventToEndpoint,
} from "./messages/array-native-stream";
import { TOPOLOGY_VERSION } from "./messages/typed-topology";
import { PopupReplayLog } from "./messages/popup-replay-log";
import { WidgetEnvelopeAdapter } from "./messages/widget-envelope";
import { ownFrameQuery } from "./messages/frame-query";
import { ownStudioCaptureIntent } from "./messages/studio-capture-intent";
import { MovieWebPlayer } from "./managers/movie-web-player";
import { ACTION_CATEGORIES, FRONTEND_AUTHORITATIVE } from "./messages/runtime-actions";

export { RemoteInputAdapter } from "./messages/remote-input-adapter";
export { bootRenderWorker } from "./remote/render-worker-entrypoint";
export { bootRemoteBrowserClient } from "./remote/browser-client-entrypoint";
export { bootRemoteRenderedClient } from "./remote/client-rendering-entrypoint";
export { RemoteWorkbench } from "./remote/remote-workbench";
export { ProjectedTrajectoryControls } from "./ui/projected-trajectory-controls";
export { RemoteFileControls } from "./ui/remote-file-controls";
export { compileMovieTimeline } from "./managers/movie-timeline";

function ownCanvasEvent(message: Record<string, unknown>, endpoint: string): Record<string, unknown> {
    if (message.event === "result_plot_selected" || message.event === "result_plot_closed") {
        return { ...message, _result_plot_endpoint_id: endpoint };
    }
    if (message.event === "point_placement_confirmed" || message.event === "point_placement_cancelled") {
        return { ...message, _point_placement_endpoint_id: endpoint };
    }
    return ownFrameQuery(message, endpoint);
}

/**
 * Given an `interaction_measurement_created` event, build the corresponding
 * `add_*_measurement` op that can be replayed in another canvas.
 * Returns null if the event is not a recognised measurement event.
 */
function buildMeasurementOpFromInteractionEvent(event: any): ViewerMessage | null {
    if (!event || event.event !== "interaction_measurement_created") return null;
    const action: string = event.action;
    const op =
        action === "distance" ? "add_distance_measurement" :
        action === "angle"    ? "add_angle_measurement"    :
        action === "dihedral" ? "add_dihedral_measurement" :
        null;
    if (!op) return null;
    return {
        op,
        tag: event.tag,
        options: {
            tag: event.tag,
            picks_atom_indices: event.picks_atom_indices ?? [],
            endpoint_policy: event.endpoint_policy,
            endpoint_kinds: event.endpoint_kinds,
            endpoint_labels: event.endpoint_labels,
            endpoint_atom_indices: event.endpoint_atom_indices,
        },
    } as unknown as ViewerMessage;
}

const parseInitialTrajectoryInfo = (msgs: ViewerMessage[] | undefined) => {
    let frameCount: number | undefined = undefined;
    let multipleStructures = false;
    let hasStructures = false;
    if (!Array.isArray(msgs)) return { frameCount, multipleStructures, hasStructures };
    for (const msg of msgs) {
        if (!msg || typeof msg !== "object") continue;
        if ((msg as any).op === "load_molsys_payload") {
            hasStructures = true;
            const payload = (msg as any).payload;
            const structures = payload?.structures;
            if (Array.isArray(structures)) {
                frameCount = structures.length;
                multipleStructures = structures.length > 1;
            }
            if ((msg as any).multiple_structures === true) {
                multipleStructures = true;
            } else if ((msg as any).multiple_structures === false && frameCount === undefined) {
                multipleStructures = false;
            }
        } else if ((msg as any).op === "load_molsys_payload_ref") {
            hasStructures = true;
            if (typeof (msg as any).n_structures === "number") {
                frameCount = (msg as any).n_structures;
                multipleStructures = (frameCount ?? 0) > 1;
            } else if ((msg as any).multiple_structures === true) {
                multipleStructures = true;
            }
        }
    }
    return { frameCount, multipleStructures, hasStructures };
};

/**
 * Say that a control needs a session, on a page that has none.
 *
 * An exported page builds the same Studio a notebook does — since
 * `panel_mode_style` defaults to `integrated`, that is now every export — but its
 * channel to Python is a callback that goes nowhere. Its panels *display*
 * correctly, because the scene travels with the page; what they cannot do is
 * *act*, and until now a click simply did nothing at all.
 *
 * Only for commands, and only for the ones that need an authority to take
 * effect: `frontend_authoritative` actions — a measurement, a section drag, an
 * active-selection pick — are performed by the browser and merely reported, so
 * they work here and must not be reported as failures. Events and acks are
 * informational and are dropped as before.
 */
export function needsRunningSession(msg: unknown): boolean {
    const name = typeof (msg as any)?.event === "string" ? (msg as any).event : "";
    if (!name) return false;
    if (name === "interaction_context_action" && FRONTEND_CONTEXT_ACTIONS.has((msg as any).action)) return false;
    // Events and acks are informational: nothing was asked of anybody.
    if (ACTION_CATEGORIES.get(name) !== "command") return false;
    // The browser already did these and is only reporting them.
    return !FRONTEND_AUTHORITATIVE.has(name);
}

function makeMissingAuthorityReporter(el: HTMLElement) {
    let toast: HTMLDivElement | undefined;
    let timer: number | undefined;

    return (msg: any) => {
        if (!needsRunningSession(msg)) return;

        const detail = typeof msg?.action === "string" && msg.action ? `“${msg.action}” ` : "";
        const message =
            `${detail}needs a running MolSysViewer session, and this is an exported view: `
            + "there is no Python behind it. Open the scene in a Jupyter notebook or in the "
            + "MolSysViewer desktop application to do this.";

        console.warn("[MolSysViewer]", message);

        if (!toast) {
            toast = document.createElement("div");
            toast.setAttribute("data-molsysviewer-needs-session", "true");
            Object.assign(toast.style, {
                position: "absolute", left: "50%", bottom: "18px", transform: "translateX(-50%)",
                maxWidth: "min(560px, 90%)", zIndex: "2100", padding: "10px 14px",
                borderRadius: "8px", font: "12px/1.5 system-ui, sans-serif",
                background: "rgba(28, 28, 30, 0.94)", color: "#f5f5f7",
                boxShadow: "0 6px 24px rgba(0,0,0,0.35)", textAlign: "center",
            });
            el.appendChild(toast);
        }
        // Built as nodes rather than markup: the message is ours, but a page that
        // assembles HTML from message fields is one field away from not being.
        toast.replaceChildren();
        toast.appendChild(document.createTextNode(message + " "));
        const more = document.createElement("a");
        more.href = "https://www.uibcdf.org/molsysviewer";
        more.target = "_blank";
        more.rel = "noopener noreferrer";
        more.textContent = "How to run it";
        Object.assign(more.style, { color: "#8ab4f8", textDecoration: "underline", whiteSpace: "nowrap" });
        toast.appendChild(more);
        toast.style.display = "block";
        if (timer) clearTimeout(timer);
        timer = window.setTimeout(() => { if (toast) toast.style.display = "none"; }, 7000) as unknown as number;
    };
}

/** Injected at build time from `molsysviewer/_version.py`. */
declare const __MOLSYSVIEWER_VERSION__: string;

/**
 * Say so when a scene and the runtime rendering it come from different releases.
 *
 * A shared runtime is one file serving every view on a site. Regenerate one view
 * after upgrading MolSysViewer — which is how a documentation site evolves, one
 * figure at a time — and that file is replaced for **all** of them, so the pages
 * nobody touched now carry scenes older than the code interpreting them.
 *
 * This is not the dead-CDN failure returning. There the page did not load and
 * said so. Here it loads perfectly and renders a molecule; only the reading of
 * the scene may have moved, and the reader has no way to know. Quieter is worse.
 *
 * Compared on the release, not the exact build: a development install rebuilds
 * its runtime constantly against an unchanged `X.Y.Z`, and warning on that would
 * train everyone to ignore the warning that matters.
 *
 * It reports and then renders. Refusing to draw would punish the many pages that
 * are merely a patch apart for the sake of the few that are not, and the scene is
 * usually fine — what is not fine is not being told.
 */
function reportSceneRuntimeMismatch(el: HTMLElement, canvasTarget: HTMLElement, sceneVersion: unknown) {
    const runtimeVersion = typeof __MOLSYSVIEWER_VERSION__ === "string" ? __MOLSYSVIEWER_VERSION__ : "";
    if (typeof sceneVersion !== "string" || !sceneVersion || !runtimeVersion) return;

    const release = (version: string) => version.split("+")[0].split(".dev")[0];
    if (release(sceneVersion) === release(runtimeVersion)) return;

    const message =
        `This view was exported by MolSysViewer ${sceneVersion} and is being rendered ` +
        `by ${runtimeVersion}. It may not look as its author saw it. Regenerating the ` +
        `view with the installed version removes this notice.`;
    console.error("[MolSysViewer]", message);

    const notice = document.createElement("div");
    notice.setAttribute("data-molsysviewer-version-mismatch", "true");
    notice.textContent = message;
    Object.assign(notice.style, {
        position: "absolute", left: "0", right: "0", bottom: "0", zIndex: "2000",
        display: "flex", alignItems: "center", justifyContent: "space-between", gap: "8px",
        padding: "6px 10px", font: "12px/1.4 system-ui, sans-serif",
        background: "rgba(120, 53, 15, 0.92)", color: "#fff",
    });
    const dismiss = document.createElement("button");
    dismiss.type = "button";
    dismiss.textContent = "Dismiss";
    dismiss.setAttribute("aria-label", "Dismiss version mismatch warning");
    Object.assign(dismiss.style, {
        flex: "none", padding: "4px 8px", font: "inherit", cursor: "pointer",
        color: "inherit", background: "transparent", border: "1px solid currentColor", borderRadius: "4px",
    });
    dismiss.addEventListener("click", () => {
        const restoreFocus = document.activeElement === dismiss;
        notice.remove();
        if (restoreFocus) {
            canvasTarget.tabIndex = -1;
            canvasTarget.focus({ preventScroll: true });
        }
    });
    notice.appendChild(dismiss);
    el.appendChild(notice);
}

// Re-export bootPopup so it is available in the bundle's public interface
export { bootPopup };
export { MolSysViewerController }; // Export Controller for Popup context usage
export { mountControls }; // Shared controls provider for popup module consumers.
export async function bootDocsView(opts: {
    el: HTMLElement;
    initialMessages?: ViewerMessage[];
    ui?: any;
    runtimeUrl?: string;
    runtimeSource?: string;
}) {
    const debug = !!opts.ui?.debug_js;
    const sendLog = (level: string, ...args: any[]) => {
        if (!debug) return;
        // eslint-disable-next-line no-console
        console.log("[MolSysViewer docs]", level, ...args);
    };

    const ui = opts.ui || {};
    const hasAuthority = ui.host_event_transport === "url-scheme";
    const primaryEndpoint = typeof ui.runtime_session_id === "string"
        ? `widget-host:${ui.runtime_session_id}` : "primary";
    const visualStateCaptures = new VisualStateCaptureRequests();
    const cameraSyncState = new CameraSyncState();
    let docsMessageQueue = Promise.resolve();
    let docsDisposed = false;
    window.addEventListener("pagehide", () => {
        docsDisposed = true;
        visualStateCaptures.dispose();
    }, { once: true });
    const model = createLocalUiModel(ui, values => {
        if (!hasAuthority) return;
        const keys = ["viewer_mode", "controls_mode", "panel_mode_style", "show_controls",
            "autohide_controls", "autohide_scope", "controls_position", "controls_position_fullscreen", "addon_states"];
        notifyHost({ event: "qt_ui_state", values: Object.fromEntries(keys.filter(key => key in values).map(key => [key, values[key]])) });
    });
    let initialMessages = Array.isArray(opts.initialMessages) ? opts.initialMessages : [];
    if (typeof ui.messages_url === "string" && ui.messages_url) {
        const url = new URL(ui.messages_url, window.location.href);
        const response = await fetch(url);
        if (!response.ok) throw new Error(`Could not load exported scene: HTTP ${response.status}.`);
        const data = await response.json();
        if (data?.format !== "molsysviewer-messages" || data?.version !== 1 || !Array.isArray(data?.messages)) {
            throw new Error("Unsupported exported scene document.");
        }
        initialMessages = data.messages;
    }
    for (const message of initialMessages) cameraSyncState.receive(message);
    const popupReplay = new PopupReplayLog(initialMessages);
    const notifyHost = (event: Record<string, any>) => {
        if (docsDisposed) return;
        if (!event || typeof event !== "object") return;
        if (ui.host_event_transport !== "url-scheme") return;
        try {
            const payload = encodeURIComponent(JSON.stringify(event));
            const url = `molsysviewer://event?payload=${payload}`;
            void fetch(url).catch((error) => {
                console.error("[MolSysViewer docs] Could not notify host:", error);
            });
        } catch (error) {
            console.error("[MolSysViewer docs] Could not notify host:", error);
        }
    };

    const messageMeta = (msg: ViewerMessage) => ({
        id: (msg as any)?.id,
        generation: (msg as any)?.generation,
        op: (msg as any)?.op,
    });

    const notifyRenderReady = (msg: ViewerMessage) => {
        const meta = messageMeta(msg);
        window.requestAnimationFrame(() => {
            window.requestAnimationFrame(() => {
                notifyHost({ event: "render_ready", ...meta });
            });
        });
    };

    (window as any).__molsysviewerDocsHandleMessage = async (msg: ViewerMessage) => {
        if (docsDisposed) return;
        // Live Qt uses the same requester-owned query replies as the widget.
        // A popup reply must neither render nor enter the primary replay log.
        const targetEndpoint = (msg as any)?.target_endpoint_id;
        if (typeof targetEndpoint === "string" && targetEndpoint
            && targetEndpoint !== primaryEndpoint && targetEndpoint !== "primary") {
            const mode = targetEndpoint === popupMgr.popupEndpointId("canvas") ? "canvas"
                : targetEndpoint === popupMgr.popupEndpointId("panel") ? "panel" : null;
            if (mode) popupMgr.sendTo(mode, "molsysviewer-sync-op", msg);
            return;
        }
        cameraSyncState.receive(msg);
        const meta = messageMeta(msg);
        const capture = hasAuthority && needsCaptureReservation(msg)
            ? visualStateCaptures.reserve(msg) : undefined;
        const perform = async () => { try {
            if (hasAuthority && isFrontendControl(msg)) {
                visualStateCaptures.cancel(msg);
                notifyHost({ event: "message_ack", phase: "handled", ...meta });
                return;
            }
            const controller = await controllerPromise;
            if (hasAuthority && (msg as any)?.op === "set_host_ui") {
                for (const [key, value] of Object.entries((msg as any).values || {})) model.set(key, value);
            } else if (hasAuthority && (msg as any)?.op === "commit_scene") {
                const canvas = controller.plugin.canvas3d;
                if (!canvas) throw new Error("The Qt host has no WebGL canvas.");
                await waitForCanvasDraw(canvas);
                // Let WebEngine present the completed draw before native status
                // or capture reports this generation as visible.
                await new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve())));
            } else if (hasAuthority && isFrontendRequest(msg)) {
                if (!needsCaptureReservation(msg) || capture) {
                    if (capture) await captureAtScenePrefix(controller, msg, notifyHost, capture);
                    else await handleFrontendRequest(controller, msg, notifyHost);
                }
            } else if (hasAuthority && isStudioWorkFileResult(msg)) {
                // Qt delivers these controls outside its scene transport queue.
                await controller.handleMessage(msg, { throwOnError: true });
            } else if (await cameraSync?.handleMessage(msg)) {
                // Private camera protocol, applied through the resolved-reset hook.
            } else {
                await controller.handleMessage(msg, { throwOnError: true });
                popupReplay.record(msg);
            }
            notifyHost({ event: "message_ack", phase: "handled", ...meta });
            if ((msg as any)?.op === "load_molsys_payload" || (msg as any)?.op === "load_molsys_payload_ref" || (msg as any)?.op === "load_molsys_array_payload_ref") {
                notifyHost({ event: "structure_ready", ...meta });
                notifyRenderReady(msg);
            }
        } catch (error) {
            const message = error instanceof Error ? error.message : String(error);
            notifyHost({ event: "message_error", phase: "handled", error: message, ...meta });
            throw error;
        } };
        if (isFrontendControl(msg) || isStudioWorkFileResult(msg)) return perform();
        const pending = docsMessageQueue.then(perform);
        docsMessageQueue = pending.catch(() => {});
        return pending;
    };

    // Setup DOM
    const hostEl = opts.el;
    hostEl.innerHTML = "";
    // A print viewport can be shorter than the interactive host's minimum.
    const printGeometry = ui.headless_image?.structural_geometry;
    if (printGeometry) hostEl.style.minHeight = "0";
    const target = document.createElement("div");
    Object.assign(target.style, {
        width: "100%", height: "100%", minHeight: printGeometry ? "0" : "300px", position: "relative",
        touchAction: "none", cursor: "default", overflow: "hidden"
    });

    setupWidgetResizer(hostEl, target, (w, h) => {
        hostEl.style.height = `${h}px`;
        target.style.height = `${h}px`;
        controllerPromise.then(c => {
            c.plugin.canvas3d?.requestResize();
        });
    });

    // Track user interaction for camera sync logic
    let isUserInteracting = false;
    let cameraSync: CameraSync | undefined;
    let wheelTimeout: ReturnType<typeof window.setTimeout> | null = null;
    const onPointerDown = () => { isUserInteracting = true; };
    const onPointerUpOrCancel = () => { isUserInteracting = false; };
    const onWheel = () => {
        isUserInteracting = true;
        if (wheelTimeout) clearTimeout(wheelTimeout);
        wheelTimeout = setTimeout(() => { isUserInteracting = false; }, 200);
    };

    target.addEventListener("pointerdown", onPointerDown);
    window.addEventListener("pointerup", onPointerUpOrCancel);
    window.addEventListener("pointercancel", onPointerUpOrCancel);
    target.addEventListener("wheel", onWheel, { passive: true });

    hostEl.appendChild(target);

    const trajInfo = parseInitialTrajectoryInfo(initialMessages);

    // Initialize Controller with frontend scene projection and backend diagnostics.
    const panelModeStyle = model.get("panel_mode_style") as string;
    const missingAuthority = makeMissingAuthorityReporter(hostEl);
    const controllerPromise = MolSysViewerController.create(target, message => {
        if (hasAuthority) {
            notifyHost(ownStudioCaptureIntent(ownCanvasEvent(message, primaryEndpoint), primaryEndpoint, primaryEndpoint));
            return;
        }
        const projection = frontendSceneProjection(message);
        if (projection) {
            popupReplay.record(projection);
            popupMgr.send("molsysviewer-sync-op", projection);
        }
        missingAuthority(message);
    }, undefined, {
        panelModeStyle,
        model,
        hasInitialStructures: trajInfo.hasStructures,
        // Static exports have no Python. The local Qt shell explicitly supplies
        // the live URL-scheme connector instead of inheriting that limitation.
        hasAuthority,
    });

    // Popup manager: an exported page hands over whichever way it got the
    // runtime. A shared page knows a URL; a self-contained one carries the
    // source, and the popup window builds its own blob from it — a URL to a
    // blob made here would not resolve there when the page came from disk.
    const runtimeSource = typeof opts.runtimeSource === "string" ? opts.runtimeSource : "";
    const popupMgr = new PopupHostManager({
        moduleUrl: typeof opts.runtimeUrl === "string" ? opts.runtimeUrl : undefined,
        source: runtimeSource,
        viewerId: typeof ui.runtime_viewer_id === "string" ? ui.runtime_viewer_id : undefined,
        sessionId: typeof ui.runtime_session_id === "string" ? ui.runtime_session_id : undefined,
        onEndpointClosed: (mode, endpointId) => {
            if (hasAuthority) notifyHost({ event: "popup_endpoint_closed", mode, popup_endpoint_id: endpointId });
        },
    });

    // Without one of the two the popup has no runtime to boot, and a button that
    // opens an empty window is worse than no button.
    const enablePopout = !!ui.enable_popout && (!!opts.runtimeUrl || !!runtimeSource);

    // Build UI Controls & Setup Sync
    controllerPromise.then(c => {
        popupMgr.setController(c);
        // If initial messages include a MolSys payload, pre-seed the frame count so the
        // trajectory bar can appear immediately (avoids a brief "buttons first, bar later" flicker).
        if (trajInfo.frameCount !== undefined) {
            c.trajectory.setExpectedFrameCount(trajInfo.frameCount);
        }

        applyExportedBackground(c, typeof ui.background_mode === "string" ? ui.background_mode : "auto");
        reportSceneRuntimeMismatch(hostEl, target, ui.scene_version);

        // An exported page has no Python and no test harness, so nothing outside
        // it could observe whether its scene ended up framed — the one property
        // that decides whether the page is usable on arrival. The page already
        // publishes `__molsysviewerDocsHandleMessage`; this is the same kind of
        // handle, and `tests/test_exported_page_opens_from_disk.py` reads the
        // camera through it.
        (window as any).__molsysviewerDocsController = c;

        const sendSync = (msg: ViewerMessage) => {
            if (!msg) return;
            if (hasAuthority && msg.op === "set_trajectory_playback" && msg.action === undefined) {
                const action = trajectorySyncToAuthority(msg);
                if (action) notifyHost(action);
                return;
            }
            popupReplay.record(msg);
            popupMgr.send("molsysviewer-sync-op", msg);
        };
        mountControls(
            c,
            model,
            sendSync,
            target,
            enablePopout ? () => popupMgr.open() : undefined,
            {
                initialHasTrajectory: trajInfo.multipleStructures || (trajInfo.frameCount ?? 0) > 1,
                initialFrameCount: trajInfo.frameCount,
            }
        );

        if (hasAuthority) {
            // Qt has no browser chrome to provide Escape's fullscreen fallback.
            // Shared menu/tool/selection handlers retain the first refusal.
            const exitFullscreen = (event: KeyboardEvent) => {
                if (event.key === "Escape" && !event.defaultPrevented && document.fullscreenElement) {
                    event.preventDefault();
                    void document.exitFullscreen();
                }
            };
            window.addEventListener("keydown", exitFullscreen);
            window.addEventListener("pagehide", () => window.removeEventListener("keydown", exitFullscreen), { once: true });
        }

        for (const trait of ["viewer_mode", "controls_mode", "panel_mode_style", "show_controls", "autohide_controls", "autohide_scope", "controls_position", "controls_position_fullscreen"]) {
            model.on(`change:${trait}`, () => popupMgr.send("molsysviewer-sync-ui", {
                viewerMode: c.getViewerMode(), controlsMode: c.getControlsMode(), panelModeStyle: c.getPanelModeStyle(),
                showControls: model.get("show_controls"), autohide: model.get("autohide_controls"),
                autohideScope: model.get("autohide_scope"), controlsPosition: model.get("controls_position"),
                controlsPositionFullscreen: model.get("controls_position_fullscreen"),
            }));
        }

        cameraSync = new CameraSync(c, {
            enabled: () => popupMgr.isReady,
            interacting: () => isUserInteracting,
            send: snapshot => popupMgr.send("molsysviewer-sync-camera", snapshot),
        }, cameraSyncState);
        const releaseTrajectorySync = syncTrajectoryFrames(c, () => popupMgr.isReady,
            message => popupMgr.send("molsysviewer-sync-op", message));
        window.addEventListener("pagehide", () => {
            cameraSync?.dispose(); releaseTrajectorySync();
        }, { once: true });

    });

    // Handle Incoming Messages (Popup -> Host)
    const messageHandler = async (ev: MessageEvent) => {
        const popupMessage = popupMgr.receive(ev);
        if (!popupMessage) return;
        const { type } = popupMessage;
        const data: any = popupMessage.data;
        if (type === "molsysviewer-sync-camera") cameraSyncState.receivePeer(data);
        const controller = await controllerPromise;
        try {
            switch (type) {
                case "molsysviewer-pop-ready":
                    if (hasAuthority) notifyHost({
                        event: "popup_endpoint_opened",
                        mode: popupMessage.channel.mode,
                        popup_endpoint_id: popupMessage.channel.popupEndpointId,
                    });
                    popupMgr.isReady = true;
                    popupMgr.send("molsysviewer-initial-sync", {
                        messages: popupReplay.snapshot("canvas"),
                        trajectoryFrame: controller.trajectory.getTrajectoryState().currentFrame,
                        boxDisplay: controller.boxDisplay.projection,
                        playback: controller.trajectory.getPlaybackSnapshot(),
                        navigationRevision: controller.trajectory.feedbackRevision,
                        cameraSnapshot: controller.getCameraSnapshot(),
                        cameraSnapshotRevision: cameraSync?.completedRevision,
                        isSpinActive: controller.isSpinActive,
                        isSwingActive: controller.isSwingActive,
                        isDarkMode: controller.isDarkMode,
                        autohide: model.get("autohide_controls") !== false,
                        autohideScope: model.get("autohide_scope"),
                        showControls: model.get("show_controls"),
                        controlsPosition: model.get("controls_position"),
                        controlsPositionFullscreen: model.get("controls_position_fullscreen"),
                        viewerMode: controller.getViewerMode(),
                        controlsMode: controller.getControlsMode(),
                        panelModeStyle: controller.getPanelModeStyle(),
                    });
                    break;
                case "molsysviewer-sync-op":
                    if (data) await controller.handleMessage(data as ViewerMessage);
                    if (data) {
                        // The popup already applied its relative step optimistically.
                        // Project the resulting frame instead of advancing it again.
                        const projection = data.op === "step_trajectory"
                            ? { op: "set_trajectory_frame", index: controller.trajectory.getTrajectoryState().currentFrame }
                            : data;
                        popupReplay.record(projection as ViewerMessage);
                        popupMgr.send("molsysviewer-sync-op", projection);
                    }
                    break;
                case "molsysviewer-popup-ui":
                    for (const trait of Object.keys(controller.getCanvasUiState())) {
                        if (data?.[trait] !== undefined) model.set(trait, data[trait]);
                    }
                    model.save_changes();
                    break;
                case "molsysviewer-popup-interaction":
                    {
                        if (hasAuthority) {
                            notifyHost(ownStudioCaptureIntent(ownCanvasEvent(data, popupMessage.channel.popupEndpointId),
                                popupMessage.channel.popupEndpointId,
                                popupMessage.channel.mode === "canvas" ? popupMessage.channel.popupEndpointId : primaryEndpoint));
                            break;
                        }
                        const projection = frontendSceneProjection(data);
                        if (projection) {
                            await controller.handleMessage(projection);
                            popupReplay.record(projection);
                            popupMgr.send("molsysviewer-sync-op", projection);
                        }
                        missingAuthority(data);
                    }
                    break;
                case "molsysviewer-sync-camera":
                    docsMessageQueue = docsMessageQueue.then(async () => { await cameraSync?.apply(data); })
                        .catch(error => console.error("[MolSysViewer docs] Camera projection failed:", error));
                    await docsMessageQueue;
                    break;
                case "molsysviewer-log-from-popout":
                    sendLog("info", "[Popout Log]:", data?.msg);
                    break;
            }
        } catch (e) {
            console.error("[MolSysViewer docs] Error handling popout message:", e);
        }
    };
    window.addEventListener("message", messageHandler);

    // Replay initial messages
    try {
        const controller = await controllerPromise;
        for (const msg of initialMessages) {
            if (msg && !(await cameraSync?.handleMessage(msg))) await controller.handleMessage(msg, { throwOnError: true });
        }
        const canvas = controller.plugin.canvas3d;
        if (!canvas) throw new Error("Exported scene has no WebGL canvas.");
        await Promise.all([waitForCanvasDraw(canvas), controller.waitForComparisonDraw()]);
        if (printGeometry) {
            const { cameraSnapshot } = ui.headless_image;
            await controller.setCameraSnapshot(cameraSnapshot, 0);
            canvas.commit(true);
            const capture = await captureStructuralGeometry(controller, {
                ...printGeometry, projection: cameraSnapshot.mode,
            });
            hostEl.dataset.molsysviewerGeometry = JSON.stringify(capture);
        } else if (ui.headless_image) {
            const png = await controller.getImageDataUri({
                ...ui.headless_image,
                onIllumination: record => { hostEl.dataset.molsysviewerIllumination = JSON.stringify(record); },
            });
            if (typeof png !== "string" || !png.startsWith("data:image/png;base64,")) {
                throw new Error(png && typeof png === "object" ? png.message : "Mol* did not produce a PNG.");
            }
            hostEl.dataset.molsysviewerPng = png;
        }
        if (ui.movie_presentation !== undefined) {
            if (hasAuthority) throw new Error("A portable Movie cannot own a live Python host.");
            const player = new MovieWebPlayer(controller, target, ui.movie_presentation);
            (window as any).__molsysviewerDocsMovie = player;
            window.addEventListener("pagehide", () => player.dispose(), { once: true });
            await player.initialize();
        }
        notifyHost({ event: "ready", capabilities: {
            array_native_molsys_ref: [1], visual_state_capture: [1, 2], point_placement: [1], movie_preview: [1], movie_frame_capture: [1], movie_overlay_capture: [1], movie_appearance: [1], movie_environment_capture: [1],
        } });
    } catch (err) {
        console.error("[MolSysViewer docs] Init error:", err);
        const message = err instanceof Error ? err.message : String(err);
        notifyHost({ event: "frontend_error", phase: "init", error: message });
        visualStateCaptures.dispose();
        (await controllerPromise).dispose();
        throw err;
    }
}

/**
 * Make an exported view follow the reader's light/dark preference.
 *
 * A published view is read inside somebody else's page, and a bright white box
 * on a dark documentation site is the complaint that brought this up. The page
 * cannot ask the host what theme it is in — an iframe is a separate document,
 * and reaching across is either blocked or requires the host to cooperate — but
 * it can ask the *reader*, and that is the same signal the host itself uses by
 * default: `prefers-color-scheme` follows the browser or the operating system.
 *
 * So no protocol, no configuration, and no export-time decision baked into a
 * file that may be read years later on a screen nobody has seen. It also works
 * for a self-contained file opened on its own, where there is no host at all.
 *
 * What it does **not** cover: a site whose theme was switched by hand against
 * the reader's system preference. That needs the host to say so, and is the
 * `postMessage` half of MolSysMT's proposal — not implemented, because it needs
 * cooperation from every host and this needs none.
 *
 * Only exported pages call this. In a notebook the surrounding application owns
 * the theme, and JupyterLab's own dark mode is not this media query.
 */
/**
 * The colour an exported view sits on, decided where the view is read.
 *
 * A published view lands inside somebody else's page and is looked at on a
 * screen its author never saw, so the choice cannot be made at export time. The
 * page asks, in this order:
 *
 * 1. **The page around it**, when there is one and it is same-origin — which it
 *    is on any published site, because a view and the page embedding it are
 *    served together. The host document is readable, so the view copies its
 *    actual background colour and watches it for changes. (Two files opened from
 *    a disk are two *opaque* origins, so this step is unavailable there and the
 *    next one answers instead.) This is what makes a documentation theme's own
 *    light/dark switch work: it is a decision of the *site*, invisible to any
 *    media query, and asking the host directly needs no cooperation from it —
 *    no `postMessage`, no agreed protocol, no theme-specific attribute name.
 * 2. **The reader's preference**, when there is no host to ask: a standalone
 *    file, or an embed from another domain where reading across is refused.
 *
 * Lighting follows the same answer, by luminance. Dark mode is not only a
 * background: it swaps the key light to white, and a molecule lit for a bright
 * page reads badly on a dark one whatever colour is behind it.
 */
function applyExportedBackground(controller: any, mode: string) {
    const transparent = mode === "transparent";

    let appliedDark: boolean | undefined;
    let appliedColour: number | undefined;

    /** Cheap: one renderer property, and the alpha clear it must not lose. */
    const paintSurface = (colour?: number) => {
        const canvas3d = controller.plugin?.canvas3d;
        if (!canvas3d) return;
        if (transparent) {
            canvas3d.setProps({ transparentBackground: true });
        } else if (colour !== undefined) {
            canvas3d.setProps({
                renderer: { ...(canvas3d.props?.renderer ?? {}), backgroundColor: colour },
            });
        }
    };

    /**
     * Expensive: `toggleBackground` rewrites the whole renderer, lights included,
     * so it runs only when the *mode* actually flips — once per theme switch, not
     * once per frame of its animation. It also wipes what `paintSurface` set,
     * which is why that is re-applied after it and never only at boot.
     */
    const paint = (dark: boolean, colour?: number) => {
        if (dark === appliedDark) {
            paintSurface(colour);
            return;
        }
        appliedDark = dark;
        void Promise.resolve(controller.toggleBackground(dark ? "dark" : "light"))
            .then(() => paintSurface(colour));
    };

    // Fixed by the author: neither the host nor the reader is consulted.
    if (mode === "white" || mode === "dark") {
        paint(mode === "dark");
        return;
    }

    const prefersDark = () => !!window.matchMedia?.("(prefers-color-scheme: dark)").matches;

    const host = readableHostDocument();
    if (host) {
        const applyFromHost = () => {
            const colour = hostBackgroundColour(host);
            if (colour === undefined) {
                // Nothing to copy: the surface behind us is a gradient, an image,
                // or transparent all the way up. Transparency still applies — that
                // case is exactly what it is for — and only the lighting needs a
                // guess, so fall back to the reader for that.
                if (appliedColour === undefined && appliedDark !== undefined) return;
                appliedColour = undefined;
                paint(prefersDark());
                return;
            }
            if (colour === appliedColour) return;
            appliedColour = colour;
            paint(isDarkColour(colour), transparent ? undefined : colour);
        };

        applyFromHost();

        // A theme switch is an attribute change on the host, but the colour it
        // produces may arrive later: themes animate. Re-read a few times rather
        // than trusting the first frame, which would copy the colour being left.
        //
        // Timers, deliberately, and not `requestAnimationFrame`. Following the
        // animation frame by frame would remove the small jump this leaves, and
        // it was written that way for a day — but rAF only runs while the
        // document paints, and an embedded view spends much of its life scrolled
        // out of view or in a background tab. Measured: a theme switch with the
        // frame not painting was then never followed at all. Correctness over
        // smoothness, on a path whose smooth answer is `background="transparent"`.
        const observer = new MutationObserver(() => {
            for (const delay of [0, 120, 400]) window.setTimeout(applyFromHost, delay);
        });
        observer.observe(host.documentElement, { attributes: true });
        if (host.body) observer.observe(host.body, { attributes: true });
        return;
    }

    // No host to ask: the reader's own preference is the only signal left.
    const query = window.matchMedia?.("(prefers-color-scheme: dark)");
    if (!query) {
        paint(false);
        return;
    }
    paint(query.matches);
    const onChange = (event: MediaQueryListEvent) => paint(event.matches);
    if (typeof query.addEventListener === "function") {
        query.addEventListener("change", onChange);
    } else if (typeof (query as any).addListener === "function") {
        (query as any).addListener(onChange);
    }
}

/** The embedding document, when there is one and it lets us read it. */
function readableHostDocument(): Document | undefined {
    try {
        if (window.parent === window) return undefined;
        const doc = window.parent.document;
        // Touching it is the test: a cross-origin parent throws here.
        return doc?.documentElement ? doc : undefined;
    } catch {
        return undefined;
    }
}

/**
 * The colour painted *behind this frame*, as 0xRRGGBB, or undefined if none is.
 *
 * Not the host's `<body>`: what sits behind an embedded view is usually not the
 * page itself but whatever container it was dropped into, and containers are
 * exactly what a documentation theme styles. `pydata-sphinx-theme` paints the
 * wrapper around a notebook's HTML output in dark mode —
 * `div.cell_output .text_html { background-color: var(--pst-color-text-base) }`,
 * `#222832`, with padding and a rounded corner — so a view that copied the body's
 * near-black sat inside a grey rectangle a shade lighter than itself, and one
 * that cleared with alpha showed that grey instead of the page.
 *
 * So walk out from our own frame and take the first ancestor that actually paints
 * something. That is the surface we are on, and matching it is what makes the
 * seam disappear without the site having to override its own theme.
 */
function hostBackgroundColour(host: Document): number | undefined {
    const view = host.defaultView;
    if (!view) return undefined;

    let element: Element | null = null;
    try {
        element = (window.frameElement as Element | null)?.parentElement ?? null;
    } catch {
        element = null;
    }
    if (!element) element = host.body;

    while (element) {
        const parsed = parseCssColour(view.getComputedStyle(element).backgroundColor);
        // Transparent means the colour comes from further out, so keep going.
        if (parsed !== undefined) return parsed;
        element = element.parentElement;
    }
    return undefined;
}

function parseCssColour(value: string | undefined): number | undefined {
    if (!value) return undefined;
    const match = value.match(/rgba?\(([^)]+)\)/);
    if (!match) return undefined;
    const parts = match[1].split(",").map(part => parseFloat(part.trim()));
    if (parts.length < 3 || parts.some(part => Number.isNaN(part))) return undefined;
    if (parts.length > 3 && parts[3] === 0) return undefined;
    const [r, g, b] = parts;
    return ((r & 255) << 16) | ((g & 255) << 8) | (b & 255);
}

function isDarkColour(colour: number): boolean {
    const r = (colour >> 16) & 255, g = (colour >> 8) & 255, b = colour & 255;
    // Rec. 601 luma: cheap, and the question is only which way the page reads.
    return (0.299 * r + 0.587 * g + 0.114 * b) < 128;
}

function setupWidgetResizer(
    host: HTMLElement,
    target: HTMLElement,
    onResize: (width: number, height: number) => void
) {
    host.style.position = "relative";
    
    const handle = document.createElement("div");
    Object.assign(handle.style, {
        position: "absolute",
        left: "0",
        right: "0",
        bottom: "0",
        height: "8px",
        cursor: "ns-resize",
        background: "rgba(255, 255, 255, 0.04)",
        borderTop: "1px solid rgba(255, 255, 255, 0.08)",
        zIndex: "1000",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        transition: "background 150ms"
    });
    
    const dots = document.createElement("div");
    Object.assign(dots.style, {
        width: "24px",
        height: "3px",
        borderRadius: "1.5px",
        background: "rgba(255, 255, 255, 0.2)",
        transition: "background 150ms"
    });
    handle.appendChild(dots);

    handle.addEventListener("mouseenter", () => {
        handle.style.background = "rgba(255, 255, 255, 0.12)";
        dots.style.background = "rgba(255, 255, 255, 0.5)";
    });
    handle.addEventListener("mouseleave", () => {
        handle.style.background = "rgba(255, 255, 255, 0.04)";
        dots.style.background = "rgba(255, 255, 255, 0.2)";
    });

    let releaseDrag: (() => void) | undefined;
    const onPointerDown = (e: PointerEvent) => {
        e.preventDefault();
        releaseDrag?.();
        const startY = e.clientY;
        const startHeight = host.clientHeight;
        
        const onPointerMove = (moveEvent: PointerEvent) => {
            const deltaY = moveEvent.clientY - startY;
            const newHeight = Math.max(300, startHeight + deltaY);
            onResize(host.clientWidth, newHeight);
        };

        const onPointerUp = () => {
            window.removeEventListener("pointermove", onPointerMove);
            window.removeEventListener("pointerup", onPointerUp);
            window.removeEventListener("pointercancel", onPointerUp);
            releaseDrag = undefined;
        };

        releaseDrag = onPointerUp;
        window.addEventListener("pointermove", onPointerMove);
        window.addEventListener("pointerup", onPointerUp);
        window.addEventListener("pointercancel", onPointerUp);
    };
    handle.addEventListener("pointerdown", onPointerDown);

    host.appendChild(handle);
    return () => {
        releaseDrag?.();
        handle.removeEventListener("pointerdown", onPointerDown);
        handle.remove();
    };
}

/**
 * NOTE FOR AUTOMATION AGENTS:
 * The generated bundle lives at ../viewer.js and should be rebuilt manually.
 * Do not edit viewer.js directly; modify TS sources under js/src/ instead.
 */
export function render({ model, el, runtimeSource }: { model: any; el: HTMLElement; runtimeSource?: string }) {
        el.dataset.molsysviewerCanvasOutput = "true";
        const collectionMountId = createSecureRuntimeId("view-mount");
        const collectionDraws = new Map<string, (envelope: RuntimeEnvelope) => void>();
        const debug = !!model.get("debug_js");
        let disposed = false;
        const visualStateCaptures = new VisualStateCaptureRequests();
        const cameraSyncState = new CameraSyncState();
        const releaseRuntime: Array<() => void> = [];

        // R1 seam: every browser->Python message goes through sendToPython, which
        // envelopes control messages (raw/data-plane pass through). The widget.py
        // bootstrap (request_widget_runtime_source) runs before this adapter and
        // stays raw by design. Rejected messages are observable and never sent.
        const envelopeAdapter = new WidgetEnvelopeAdapter(
            String(model.get("runtime_viewer_id") || ""),
            String(model.get("runtime_session_id") || ""),
            model.get("runtime_endpoint_id") ? {
                endpointId: String(model.get("runtime_endpoint_id")),
                actorId: String(model.get("runtime_actor_id") || ""),
                actorKind: model.get("runtime_actor_kind") || undefined,
            } : undefined,
        );
        const reportContractRejection = (seam: string, reason: string, detail: string) => {
            if (disposed) return;
            console.error(`[MolSysViewer] runtime contract rejected ${seam} (${reason}): ${detail}`);
            const diagnostic = envelopeAdapter.wrapOutbound({
                event: "runtime_contract_rejected",
                seam,
                reason,
                detail,
            });
            if (diagnostic.kind === "send") model.send(diagnostic.message);
        };
        let sendLog: ReturnType<typeof createLogger>;
        /** Sends to Python; returns the envelope messageId so a request can be
         *  correlated to its answer, or null when the adapter rejected it. */
        const sendToPython = (message: Record<string, unknown>): string | null => {
            if (disposed) return null;
            const result = envelopeAdapter.wrapOutbound(message);
            if (result.kind === "send") {
                model.send(result.message);
                return (result.message as { messageId?: string }).messageId ?? null;
            }
            reportContractRejection("widget-outbound", result.reason, result.detail);
            return null;
        };
        sendLog = createLogger(model, debug, sendToPython);
        sendToPython({ event: "widget_canvas_lifecycle", mount_id: collectionMountId, mounted: true });

        // The transport owns endpoint identity. Studio payloads cannot choose
        // another canvas or another window as the owner of a pending save.
        const pendingWorkFileSaves = new Map<string, { requestId: string; owner: string; canvas: string }>();
        let studioImages: StudioImageExports | undefined;
        const workFileKey = (owner: string, requestId: string) => JSON.stringify([owner, requestId]);
        const sendEndpointAction = (message: Record<string, unknown>, owner: string, canvas: string) => {
            if (studioImages?.handle(owner, canvas, message)) return null;
            message = ownCanvasEvent(message, owner);
            if (message.event === "result_plot_selected") message = { ...message, canvas_mount_id: collectionMountId };
            message = ownStudioCaptureIntent(message, owner, canvas);
            const correlated = message.event === "interaction_context_action"
                && typeof message.request_id === "string" && message.request_id.trim() !== "";
            if (correlated && owner === envelopeAdapter.widgetHostEndpoint
                && ["load_systems", "restore_work_file", "cancel_opening"].includes(String(message.action))) {
                message = { ...message, canvas_mount_id: collectionMountId };
            }
            const owned = correlated ? { ...message, _studio_owner_endpoint_id: owner } : message;
            if (message.event !== "interaction_context_action"
                || (message.action !== "save_work_file" && message.action !== "cancel_work_file")) {
                return sendToPython(owned);
            }
            const stamped = { ...owned, _work_file_owner_endpoint_id: owner, _capture_endpoint_id: canvas };
            if (message.action === "save_work_file" && typeof message.request_id === "string") {
                pendingWorkFileSaves.set(workFileKey(owner, message.request_id), { requestId: message.request_id, owner, canvas });
            }
            return sendToPython(stamped);
        };
        // A panel endpoint retains the canvas it came from even if that canvas
        // closes. A later save then refuses instead of sampling the notebook.
        const panelCanvasEndpoints = new Map<string, string>();

        // R2: the canonical popup scene snapshot is built by Python from live
        // state. The host requests it on popup ready and resolves the pending
        // promise when the correlated projection arrives.
        const pendingSceneSnapshots = new PopupSceneSnapshots();
        /** Cancel requests owned by an endpoint that went away, instead of
         *  leaving them pending until their timeout. */
        const cancelSceneSnapshotsFor = (mode: "canvas" | "panel") => {
            pendingSceneSnapshots.cancel(mode);
        };
        const requestPopupSceneSnapshot = (
            mode: "canvas" | "panel",
            popupEndpointId: string | null,
        ) => {
            const messageId = sendToPython({
                event: "request_popup_scene_snapshot",
                mode,
                popup_endpoint_id: popupEndpointId,
            });
            return pendingSceneSnapshots.request(messageId, mode, popupEndpointId);
        };

        const initialMessages = model.get("initial_messages") as ViewerMessage[] | undefined;
        const trajInfo = parseInitialTrajectoryInfo(initialMessages);

        // Avoid retaining superseded molecular generations and current-state
        // updates. Non-reducible scene operations remain replayable until a
        // canonical Python scene projection replaces this journal.
        // R2: the interactive path bootstraps popups from Python's canonical
        // snapshot, so it keeps no replay journal. Recording one cost memory that
        // grew with the session, and falling back to it could have shown a popup a
        // scene Python no longer had. bootDocsView still uses PopupReplayLog: a
        // static HTML export has no Python to ask.
        // Serialize message handling to preserve order when many messages arrive at once
        // (e.g. flush of pending messages right after "ready").
        let messageQueue: Promise<void> = Promise.resolve();

        // 1. Setup DOM
        const target = document.createElement("div");
        target.tabIndex = 0;
        target.classList.add("molsysviewer-host");
        Object.assign(target.style, {
            width: "100%", height: "100%", minHeight: "300px", position: "relative",
            touchAction: "none", cursor: "default", overflow: "hidden", outline: "none" // Default cursor, focus outline hidden
        });
        const releaseNotebookContextMenuSuppression = suppressCanvasContextMenu(el, target);
        
        // Track user interaction for "Master/Slave" camera sync logic
        let isUserInteracting = false;
        let cameraSync: CameraSync | undefined;
        let wheelTimeout: ReturnType<typeof window.setTimeout> | null = null;

        const onPointerDown = () => { 
            // target.style.cursor = "grabbing"; // No change, keep default
            isUserInteracting = true;
        };
        const onPointerUpOrCancel = () => { 
            // target.style.cursor = "grab"; // No change, keep default
            isUserInteracting = false;
        };
        const onWheel = () => {
            isUserInteracting = true;
            if (wheelTimeout) clearTimeout(wheelTimeout);
            wheelTimeout = setTimeout(() => { isUserInteracting = false; }, 200);
        };

        target.addEventListener("pointerdown", onPointerDown);
        window.addEventListener("pointerup", onPointerUpOrCancel);
        window.addEventListener("pointercancel", onPointerUpOrCancel);
        target.addEventListener("wheel", onWheel, { passive: true }); // Make sure this line is not cut off
        
        target.tabIndex = 0;
        el.appendChild(target);

        // Setup interactive resizing
        releaseRuntime.push(setupWidgetResizer(el, target, (w, h) => {
            el.style.height = `${h}px`;
            target.style.height = `${h}px`;
            
            sendToPython({ event: "widget_resize", height: h, width: w });
            controllerPromise.then(c => {
                c.plugin.canvas3d?.requestResize();
            });
        }));

        // 2. Initialize Popup Manager. The popup source is resolved lazily so the
        // notebook state does not need a second synced copy of the AnyWidget bundle.
        const legacyPopupJsSource = model.get("popup_js_source");
        const esmSource = model.get("_esm");
        const esmLooksLikeFullRuntime =
            typeof esmSource === "string" &&
            esmSource.includes("bootPopup") &&
            esmSource.includes("MolSysViewerController");
        const cachedWidgetRuntime = (globalThis as any).__molsysviewer_anywidget_runtime__;
        let popupJsSourceCache =
            typeof runtimeSource === "string" && runtimeSource
                ? runtimeSource
                : typeof cachedWidgetRuntime?.source === "string" && cachedWidgetRuntime.source
                    ? cachedWidgetRuntime.source
                    : esmLooksLikeFullRuntime
                        ? esmSource
                        : typeof legacyPopupJsSource === "string" ? legacyPopupJsSource : "";
        let pendingPopupSource: Promise<string> | null = null;
        let resolvePendingPopupSource: ((source: string) => void) | null = null;
        let rejectPendingPopupSource: ((reason?: unknown) => void) | null = null;
        let popupSourceTimer: ReturnType<typeof window.setTimeout> | null = null;

        const requestPopupSource = (): Promise<string> => {
            if (popupJsSourceCache) return Promise.resolve(popupJsSourceCache);
            if (pendingPopupSource) return pendingPopupSource;
            pendingPopupSource = new Promise<string>((resolve, reject) => {
                resolvePendingPopupSource = resolve;
                rejectPendingPopupSource = reject;
                popupSourceTimer = setTimeout(() => {
                    reject(new Error("Timed out waiting for MolSysViewer popup source"));
                    pendingPopupSource = null;
                    resolvePendingPopupSource = null;
                    rejectPendingPopupSource = null;
                    popupSourceTimer = null;
                }, 10000);
                sendToPython({ event: "request_popup_source" });
            });
            return pendingPopupSource;
        };

        const popupMgr = new PopupHostManager({
            source: popupJsSourceCache || undefined,
            sourceProvider: requestPopupSource,
            viewerId: model.get("runtime_viewer_id"),
            sessionId: model.get("runtime_session_id"),
            supportsStudioImages: true,
            onEndpointClosed: (mode, endpointId) => {
                studioImages?.closeEndpoint(endpointId);
                cancelSceneSnapshotsFor(mode);
                panelCanvasEndpoints.delete(endpointId);
                if (mode === "canvas") (el as any).molsysviewerOnPopupClosed?.();
                sendToPython({
                    event: "popup_endpoint_closed",
                    mode,
                    popup_endpoint_id: endpointId,
                });
            },
            onContractRejection: rejection => reportContractRejection(
                rejection.seam,
                rejection.reason,
                rejection.detail,
            ),
        });
        const enablePopout = !!model.get("enable_popout");
        const closeCanvasPopup = () => popupMgr.close("canvas");
        const openCanvasPopup = async (win: Window) => {
            await controllerPromise;
            const existing = popupMgr.focusCanvasWindow(win);
            if (existing) return existing;
            await popupMgr.open("canvas", win);
            const deadline = Date.now() + 30000;
            while (!popupMgr.isReady && !win.closed && !disposed && Date.now() < deadline) {
                await new Promise(resolve => setTimeout(resolve, 50));
            }
            if (!popupMgr.isReady || win.closed || disposed) {
                win.close();
                throw new Error("The result window did not become ready. Try again without recalculating.");
            }
            return win;
        };
        (el as any).molsysviewerClosePopup = closeCanvasPopup;
        (el as any).molsysviewerOpenPopup = openCanvasPopup;
        releaseRuntime.push(() => {
            // A notebook may retain the output element after its widget closes.
            // Retire only this render's API, preserving a later mount's owners.
            if ((el as any).molsysviewerClosePopup === closeCanvasPopup) delete (el as any).molsysviewerClosePopup;
            if ((el as any).molsysviewerOpenPopup === openCanvasPopup) delete (el as any).molsysviewerOpenPopup;
        });
        const openPanelPopup = (preopenedWindow?: Window | null, panel?: "navigate" | "addons",
            captureEndpointId = envelopeAdapter.widgetHostEndpoint) => {
            controllerPromise.then(async c => {
                // A reserved window came from the external canvas, which owns
                // its own shell handoff. Do not move the notebook's local UI.
                const wasOpen = popupMgr.isPanelOpen;
                const opening = popupMgr.open("panel", preopenedWindow, {
                    panel, restoreHostPanel: !preopenedWindow, tool: preopenedWindow ? undefined : c.getPopupTool(),
                });
                const endpointId = popupMgr.popupEndpointId("panel");
                if (!wasOpen && endpointId) panelCanvasEndpoints.set(endpointId, captureEndpointId);
                void opening;
            });
        };

        // 3. Initialize Controller
        const panelModeStyle = (model.get("panel_mode_style") as string) || "drawer";
        let releasePointPlacement: (() => void) | undefined;
        const controllerPromise = MolSysViewerController.create(target, msg => {
            sendEndpointAction(msg, envelopeAdapter.widgetHostEndpoint, envelopeAdapter.widgetHostEndpoint);
            // Sync interactive measurements to popup: the host already has them (created in-place),
            // so we retain the equivalent add_*_measurement op and forward it to any
            // open popup so it reflects the same measurement without going through Python round-trip.
            if (msg?.event === "interaction_measurement_created") {
                const op = buildMeasurementOpFromInteractionEvent(msg);
                if (op) {
                    popupMgr.send("molsysviewer-sync-op", op);
                }
            }
            // Sync section gizmo position to popup when user drags in host canvas.
            if (msg?.event === "section_moved") {
                const syncOp = { op: "sync_section_position", tag: msg.tag, point: msg.point, normal: msg.normal };
                popupMgr.send("molsysviewer-sync-op", syncOp);
            }
        }, undefined, {
            panelModeStyle, 
            model,
            hasInitialStructures: trajInfo.hasStructures || model.get("has_molecular_system") === true,
            onPanelPopClick: enablePopout ? () => openPanelPopup() : undefined
        });
        // Local image requests share the same scene barrier and cancellation
        // owner as Python captures, without forging a Python inbound envelope.
        const queueFrontendRequest = (msg: any, send: (event: any) => void) => {
            if (needsCaptureReservation(msg)) {
                const capture = visualStateCaptures.reserve(msg);
                if (!capture) return;
                messageQueue = messageQueue.then(async () => {
                    try {
                        const c = await controllerPromise;
                        await captureAtScenePrefix(c, msg, send, capture);
                    } catch (error) { capture.release(); throw error; }
                }).catch(error => console.error("[MolSysViewer] Frontend capture failed:", error));
            } else {
                controllerPromise.then(c => handleFrontendRequest(c, msg, send))
                    .catch(error => console.error("[MolSysViewer] Frontend request failed:", error));
            }
        };
        const sendCameraFeedback = (comparison_camera?: unknown) => {
            const drawn = cameraSync?.drawnFeedback();
            if (!drawn && !comparison_camera) return;
            sendToPython({ event: "camera_snapshot", canvas_mount_id: collectionMountId, ...drawn,
                ...(comparison_camera ? { comparison_camera } : {}) });
        };
        const sendFrontendReply = (event: any) => {
            if (event.event === "camera_snapshot") {
                sendCameraFeedback(event.comparison_camera);
                return;
            }
            if (!studioImages?.receive(envelopeAdapter.widgetHostEndpoint, event)) sendToPython(event);
        };
        studioImages = new StudioImageExports({
            ownerIsLive: owner => !disposed && !!popupMgr.isPanelOpen && popupMgr.popupEndpointId("panel") === owner,
            rendererIsLive: renderer => !disposed && ((renderer === envelopeAdapter.widgetHostEndpoint
                && !el.closest("[data-molsysviewer-collection-canvas]")?.hasAttribute("inert"))
                || (renderer === popupMgr.popupEndpointId("canvas") && popupMgr.isEndpointReady(renderer))),
            dispatch: (renderer, request) => {
                if (disposed) return false;
                if (renderer === envelopeAdapter.widgetHostEndpoint) {
                    if (el.closest("[data-molsysviewer-collection-canvas]")?.hasAttribute("inert")) return false;
                    if (isFrontendControl(request)) visualStateCaptures.cancel(request);
                    else queueFrontendRequest(request, sendFrontendReply);
                    return true;
                }
                if (renderer !== popupMgr.popupEndpointId("canvas") || !popupMgr.isEndpointReady(renderer)) return false;
                popupMgr.sendTo("canvas", "molsysviewer-sync-op", request);
                return true;
            },
            deliver: (owner, result) => {
                if (!disposed && popupMgr.isPanelOpen && popupMgr.popupEndpointId("panel") === owner) {
                    popupMgr.sendTo("panel", "molsysviewer-sync-op", result);
                }
            },
        });
        const arrayNativeStream = new ArrayNativeStreamReceiver(
            event => sendToPython(event),
            async (begin, payload) => {
                const controller = await controllerPromise;
                await controller.loadArrayNativeMolSysPayload(payload, begin.label);
            },
        );

        // 4. Build UI Controls & Setup Sync
        controllerPromise.then(c => {
            releasePointPlacement = () => c.cancelPointPlacement();
            if (disposed) { c.dispose(); return; }
            c.presentResult = (id, destination) => {
                const surface = resultSurface(el);
                return surface ? surface.open(id, destination)
                    : Promise.reject(new Error("Display the source view again to open its result."));
            };
            c.resultTab = () => resultSurface(el)?.tab();
            c.collectionOutput = !!resultSurface(el)?.collection;
            // Auto-expand Jupyter/VS Code cell output area to prevent scrolling of molsysviewer.
            // This is a strictly local change traversing up only our widget's parent chain.
            const removeOutputLimits = () => {
                let parent: HTMLElement | null = target.parentElement;
                while (parent) {
                    if (parent.classList.contains("jp-OutputArea-child") || 
                        parent.classList.contains("jp-OutputArea-output") || 
                        parent.classList.contains("jp-OutputArea") || 
                        parent.classList.contains("output_subarea") ||
                        parent.classList.contains("vscode-notebook-cell-output-container") ||
                        parent.classList.contains("cell-output-ipywidget")) {
                        parent.style.maxHeight = "none";
                    }
                    if (parent.parentElement) {
                        parent = parent.parentElement;
                    } else {
                        const root = parent.getRootNode();
                        parent = root instanceof ShadowRoot ? (root.host as HTMLElement) : null;
                    }
                }
            };
            removeOutputLimits();
            setTimeout(removeOutputLimits, 100);
            setTimeout(removeOutputLimits, 500);

            c.onTogglePanelModeOverride = () => {
                if (popupMgr.panelWin && !popupMgr.panelWin.closed) {
                    popupMgr.close("panel");
                    return true;
                }
                return false;
            };

            // Pre-seed the expected frame count from the initial message buffer so the
            // trajectory bar can appear immediately (avoids a brief "buttons first, bar later" flicker).
            if (trajInfo.frameCount !== undefined) {
                c.trajectory.setExpectedFrameCount(trajInfo.frameCount);
            }

            mountControls(
                c, model, (msg) => {
                    popupMgr.send("molsysviewer-sync-op", msg);
                    const authorityAction = trajectorySyncToAuthority(msg);
                    if (authorityAction) sendToPython(authorityAction);
                }, target, enablePopout ? () => popupMgr.open("canvas") : undefined,
                { initialHasTrajectory: trajInfo.multipleStructures || (trajInfo.frameCount ?? 0) > 1,
                    initialFrameCount: trajInfo.frameCount },
            );
            popupMgr.setController(c);

            releaseRuntime.push(attachNotebookMotion(String(model.get("runtime_session_id") || ""), {
                controller: c,
                enqueue: message => enqueueMessage(message),
            }));
            releaseRuntime.push(syncTrajectoryFrames(c, () => popupMgr.isReady,
                message => popupMgr.send("molsysviewer-sync-op", message)));

            model.on("change:controls_mode", () => {
                popupMgr.send("molsysviewer-sync-ui", { controlsMode: model.get("controls_mode") });
            });
            model.on("change:viewer_mode", () => {
                popupMgr.send("molsysviewer-sync-ui", { viewerMode: model.get("viewer_mode") });
            });
            model.on("change:panel_mode_style", () => {
                popupMgr.send("molsysviewer-sync-ui", { panelModeStyle: model.get("panel_mode_style") });
            });

            if (c.sharedShell) {
                c.sharedShell.onLayoutChange = (state) => {
                    // Window layout is local; canvas preferences use trait projections.
                    c.triggerLayoutChange(state);
                };
            }

            // 5. Setup Camera Sync (Host -> Popup)
            if (c.plugin.canvas3d) {
                let cameraSnapshotTimer: ReturnType<typeof window.setTimeout> | null = null;
                const c3d = c.plugin.canvas3d;
                cameraSync = new CameraSync(c, {
                    enabled: () => popupMgr.isReady,
                    interacting: () => isUserInteracting,
                    send: snapshot => popupMgr.send("molsysviewer-sync-camera", snapshot),
                }, cameraSyncState);
                releaseRuntime.push(() => cameraSync?.dispose());

                const scheduleCameraSnapshot = () => {
                    if (cameraSnapshotTimer) clearTimeout(cameraSnapshotTimer);
                    cameraSnapshotTimer = setTimeout(() => {
                        sendCameraFeedback();
                        cameraSnapshotTimer = null;
                    }, 300);
                };

                const onCameraFrame = () => {
                    scheduleCameraSnapshot();
                };
                let cameraSubscription: { unsubscribe(): void } | undefined;
                releaseRuntime.push(() => {
                    if (cameraSnapshotTimer) window.clearTimeout(cameraSnapshotTimer);
                    cameraSubscription?.unsubscribe();
                });

                // Force usage of didDraw for reliable interactive sync, matching the popup's working logic
                if (c3d.didDraw) {
                    cameraSubscription = c3d.didDraw.subscribe(onCameraFrame);
                    console.log("[MolSysViewer] Host: Sync via didDraw (interactive camera movements).");
                } else if (c3d.camera.stateChanged) {
                    cameraSubscription = c3d.camera.stateChanged.subscribe(onCameraFrame);
                    console.log("[MolSysViewer] Host: Sync via camera.stateChanged (fallback).");
                } else {
                    console.warn("[MolSysViewer] Host: No suitable camera event found for sync.");
                }
            } else {
                console.warn("[MolSysViewer] Host: plugin.canvas3d is undefined. Camera sync disabled.");
            }
        });

        // 6. Handle Incoming Messages (Popup -> Host)
        const messageHandler = async (ev: MessageEvent) => {
            // Self-cleaning: remove listener if widget is removed from DOM
            if (!document.body.contains(el)) {
                window.removeEventListener("message", messageHandler);
                return;
            }

            const popupMessage = popupMgr.receive(ev);
            if (!popupMessage) return;
            const { type } = popupMessage;
            const data: any = popupMessage.data;
            if (type === "molsysviewer-sync-camera") cameraSyncState.receivePeer(data);

            const controller = await controllerPromise;

            try {
                switch (type) {
                    case "molsysviewer-pop-ready": {
                        popupMgr.isReady = true;
                        popupMgr.beginBootstrap("canvas");
                        // R2: bootstrap from Python's canonical current-scene
                        // projection, after its endpoint's molecular application.
                        const endpointId = popupMgr.popupEndpointId("canvas");
                        const request = requestPopupSceneSnapshot(
                            "canvas",
                            endpointId,
                        );
                        const canvasSnapshot = await request.promise;
                        if (!request.isCurrent() || popupMgr.popupEndpointId("canvas") !== endpointId) break;
                        // Endpoint-targeted: this bootstrap carries molecular data
                        // and must never reach a panel popup.
                        if (!canvasSnapshot.ok) {
                            sendLog("error", "[MolSysViewer] canvas popup bootstrap: Python did not answer the scene snapshot request");
                            popupMgr.failBootstrap("canvas");
                            popupMgr.sendTo("canvas", "molsysviewer-initial-sync", { bootstrapError: canvasSnapshot.reason });
                            break;
                        }
                        try {
                            popupMgr.sendTo("canvas", "molsysviewer-initial-sync", {
                                messages: canvasSnapshot.messages,
                                trajectoryFrame: controller.trajectory.getTrajectoryState().currentFrame,
                                boxDisplay: controller.boxDisplay.projection,
                                playback: controller.trajectory.getPlaybackSnapshot(),
                                navigationRevision: controller.trajectory.feedbackRevision,
                                cameraSnapshot: controller.getCameraSnapshot(),
                                cameraSnapshotRevision: cameraSync?.completedRevision,
                                isSpinActive: controller.isSpinActive,
                                isSwingActive: controller.isSwingActive,
                                isDarkMode: controller.isDarkMode,
                                autohide: !!model.get("autohide_controls"),
                                autohideScope: model.get("autohide_scope"),
                                showControls: model.get("show_controls"),
                                controlsPosition: model.get("controls_position"),
                                controlsPositionFullscreen: model.get("controls_position_fullscreen"),
                                viewerMode: controller.getViewerMode(),
                                controlsMode: controller.getControlsMode(),
                                panelModeStyle: controller.getPanelModeStyle(),
                                isAmbient: controller.sharedShell?.isAmbient,
                                isSplit: controller.sharedShell?.isSplit,
                            });
                        } finally {
                            popupMgr.completeBootstrap("canvas");
                        }
                        break;
                    }

                    case "molsysviewer-panel-ready": {
                        popupMgr.isPanelReady = true;
                        popupMgr.beginBootstrap("panel");
                        // R2: canonical UI-only projection from Python.
                        const endpointId = popupMgr.popupEndpointId("panel");
                        const request = requestPopupSceneSnapshot(
                            "panel",
                            endpointId,
                        );
                        const panelSnapshot = await request.promise;
                        if (!request.isCurrent() || popupMgr.popupEndpointId("panel") !== endpointId) break;
                        if (!panelSnapshot.ok) {
                            sendLog("error", "[MolSysViewer] panel popup bootstrap: Python did not answer the scene snapshot request");
                            popupMgr.failBootstrap("panel");
                            popupMgr.sendTo("panel", "molsysviewer-initial-sync", { bootstrapError: panelSnapshot.reason });
                            break;
                        }
                        // The System subpanel is the one Studio section built from
                        // the structure rather than from a Python summary. The panel
                        // snapshot carries no geometry by design, so the hierarchy
                        // the host already derived is relayed instead — one entry per
                        // group, and a single producer of the shape.
                        lastRelayedHierarchy = controller.getHierarchyItems();
                        try {
                            popupMgr.sendTo("panel", "molsysviewer-initial-sync", {
                                messages: panelSnapshot.messages,
                                hierarchyItems: lastRelayedHierarchy,
                                cameraSnapshot: controller.getCameraSnapshot(),
                                cameraSnapshotRevision: cameraSync?.completedRevision,
                                isSpinActive: controller.isSpinActive,
                                isSwingActive: controller.isSwingActive,
                                isDarkMode: controller.isDarkMode,
                                autohide: !!model.get("autohide_controls"),
                                autohideScope: model.get("autohide_scope"),
                                showControls: model.get("show_controls"),
                                controlsPosition: model.get("controls_position"),
                                controlsPositionFullscreen: model.get("controls_position_fullscreen"),
                                viewerMode: controller.getViewerMode(),
                                controlsMode: controller.getControlsMode(),
                                panelModeStyle: controller.getPanelModeStyle(),
                                isAmbient: controller.sharedShell?.isAmbient,
                                isSplit: controller.sharedShell?.isSplit,
                            });
                        } finally {
                            popupMgr.completeBootstrap("panel");
                        }
                        break;
                    }

                    case "molsysviewer-sync-op":
                        // The host applies a popup intent once, then projects the result
                        // to every popup endpoint, including the source.
                        if (data) await controller.handleMessage(data as ViewerMessage);
                        if (data) popupMgr.send("molsysviewer-sync-op", data);
                        break;

                    case "molsysviewer-popup-ui":
                        // Only canvas preferences cross this authenticated seam.
                        for (const trait of Object.keys(controller.getCanvasUiState())) {
                            if (data?.[trait] !== undefined) model.set(trait, data[trait]);
                        }
                        model.save_changes();
                        break;

                    case "molsysviewer-popup-panel":
                        {
                            const sourceWindow = ev.source as Window & { __molsysviewer_pending_panel_window?: Window | null };
                            const reserved = sourceWindow.__molsysviewer_pending_panel_window;
                            delete sourceWindow.__molsysviewer_pending_panel_window;
                            if (reserved && !reserved.closed && popupMessage.channel.mode === "canvas") {
                                openPanelPopup(reserved, data?.panel, popupMessage.channel.popupEndpointId);
                            }
                        }
                        break;

                    case "molsysviewer-structure-data-ack":
                        // The popup acknowledges its own stream; Python drives the
                        // next chunk from these, so they must reach the authority.
                        if (data) {
                            const sourceMode = popupMessage.channel.mode;
                            const endpointId = popupMgr.popupEndpointId(sourceMode);
                            if (endpointId) pendingSceneSnapshots.structure(endpointId, data);
                            if (data.event === "structure_data_json_complete") {
                                if (!pendingSceneSnapshots.has(sourceMode)) popupMgr.completeBootstrap(sourceMode);
                                break;
                            }
                            if (endpointId) {
                                sendToPython(bindStreamEventToEndpoint(data, endpointId));
                            }
                            if (data.event === "structure_data_complete") {
                                if (!pendingSceneSnapshots.has(sourceMode)) popupMgr.completeBootstrap(sourceMode);
                            }
                        }
                        break;

                    case "molsysviewer-sync-camera":
                        // Apply camera from popup ONLY if user is NOT interacting with host
                        messageQueue = messageQueue.then(async () => { await cameraSync?.apply(data); })
                            .catch(error => console.error("[MolSysViewer] Camera projection failed:", error));
                        await messageQueue;
                        break;

                    case "molsysviewer-popup-interaction":
                        if (data) {
                            // Correlate with the authenticated sending endpoint;
                            // a PNG payload cannot name another renderer/owner.
                            if (studioImages?.receive(popupMessage.channel.popupEndpointId, data)) break;
                            const panelEvent = ["panel_navigate", "panel_unmount", "panel_suspend", "addon_panel_action"].includes(data.event);
                            const endpointId = popupMessage.channel.popupEndpointId;
                            sendEndpointAction(panelEvent
                                ? { ...data, _panel_endpoint_id: popupMessage.channel.popupEndpointId }
                                : data.event === "visual_state_snapshot" || data.event === "image_export"
                                    ? { ...data, _capture_endpoint_id: popupMessage.channel.popupEndpointId }
                                    : data,
                                endpointId,
                                popupMessage.channel.mode === "panel"
                                    ? panelCanvasEndpoints.get(endpointId) ?? endpointId
                                    : endpointId);
                        }
                        // 2. Apply to the host canvas (popup already has it, so do NOT re-sync to popup).
                        if (data) {
                            const op = buildMeasurementOpFromInteractionEvent(data);
                            if (op) enqueueMessage(op, { syncToPopup: false });
                        }
                        // 3. Sync section gizmo position to host when user drags in popup.
                        if (data?.event === "section_moved") {
                            const syncOp = { op: "sync_section_position", tag: data.tag, point: data.point, normal: data.normal };
                            enqueueMessage(syncOp as any, { syncToPopup: false });
                        }
                        break;

                    case "molsysviewer-log-from-popout":
                        if (debug) sendLog("info", "[Popout Log]:", data?.msg);
                        break;

                    case "molsysviewer-runtime-contract-rejected":
                        sendToPython({
                            event: "runtime_contract_rejected",
                            seam: data?.seam ?? "popup",
                            reason: data?.reason ?? "unknown",
                            detail: data?.detail ?? "unknown",
                        });
                        break;
                }
            } catch (e) {
                console.error("[MolSysViewer Host] Error handling popout message:", e);
            }
        };
        
        window.addEventListener("message", messageHandler);

        // Identity of the hierarchy last relayed to an open panel popup, so a
        // structure change reaches it without re-sending on every message.
        let lastRelayedHierarchy: unknown = null;

        const enqueueMessage = (msg: ViewerMessage, opts?: { syncToPopup?: boolean; authorityCamera?: boolean }) => {
            if (opts?.authorityCamera) cameraSyncState.receive(msg);
            messageQueue = messageQueue
                .then(async () => {
                    if (!msg || typeof msg !== "object") return;
                    if (debug && msg.op !== "show_studio_cycles_still") sendLog("info", "[MolSysViewer] msg from Python:", msg);
                    const controller = await controllerPromise;
                    if (!(await cameraSync?.handleMessage(msg))) await controller.handleMessage(msg);
                    if (opts?.syncToPopup) popupMgr.send("molsysviewer-sync-op", msg);
                    if (popupMgr.isPanelOpen) {
                        const items = controller.getHierarchyItems();
                        if (items !== lastRelayedHierarchy) {
                            lastRelayedHierarchy = items;
                            popupMgr.sendTo("panel", "molsysviewer-sync-hierarchy", { items });
                        }
                    }
                })
                .catch((error) => {
                    console.error("[MolSysViewer] Error handling message:", msg, error);
                    sendLog("error", "[MolSysViewer] Error handling message:", msg, error);
                });
        };

        // 7. Handle Python Messages
        const initialReady = (async () => {
            try {
                const initialMessages = model.get("initial_messages") as ViewerMessage[] | undefined;
                if (Array.isArray(initialMessages) && initialMessages.length) {
                    for (const msg of initialMessages) {
                        if (msg) {
                            enqueueMessage(msg, { syncToPopup: false, authorityCamera: true });
                        }
                    }
                    await messageQueue;
                }
                // D4: a canvas popup now receives its own typed generation,
                // streamed to its endpoint and relayed by the host, so enabling
                // popout no longer forces the whole viewer onto the JSON path.
                const binaryStructureData = [1];
                sendToPython({
                    event: "ready",
                    canvas_mount_id: collectionMountId,
                    capabilities: {
                        binary_structure_data: binaryStructureData,
                        binary_topology: [TOPOLOGY_VERSION],
                        max_buffer_bytes: 16 * 1024 * 1024,
                        transferable_array_buffer: false,
                        visual_state_capture: [1, 2],
                        structural_geometry_capture: [1],
                        structural_annotation_capture: [1],
                        point_placement: [1],
                        movie_preview: [1],
                        movie_frame_capture: [1],
                        movie_overlay_capture: [1],
                        movie_appearance: [1],
                        movie_environment_capture: [1],
                    },
                });
            } catch (err) {
                console.error("[MolSysViewer] Init error:", err);
                sendLog("error", "[MolSysViewer] Init error:", err);
            }
        })();

        collectionCanvases.set(el, {
            id: collectionMountId,
            popups: popupMgr,
            async draw(request, parent, bind) {
                await initialReady;
                parent.throwIfAborted();
                const controller = await controllerPromise;
                const { ticket } = request;
                return guardCollectionDraw(controller.plugin.canvas3dContext, parent, signal => new Promise<number>((resolve, reject) => {
                    const cancel = () => {
                        collectionDraws.delete(ticket);
                        reject(signal.reason);
                    };
                    signal.addEventListener("abort", cancel, { once: true });
                    collectionDraws.set(ticket, envelope => {
                        if (!matchesCollectionDraw(envelope, request, collectionMountId)) return;
                        const message = envelope.payload as any;
                        collectionDraws.delete(ticket);
                        // Freeze the queued scene prefix before awaiting the draw.
                        const draw = messageQueue.then(() => {
                            signal.throwIfAborted();
                            return controller.waitForCollectionDraw(message.structure_index, message.n_atoms, signal, message.camera);
                        });
                        draw.then(resolve, reject).finally(() => signal.removeEventListener("abort", cancel));
                    });
                    try { bind(); } catch (error) {
                        collectionDraws.delete(ticket);
                        signal.removeEventListener("abort", cancel);
                        reject(error);
                    }
                }));
            },
        });

        console.log("[MolSysViewer] widget render init");
        sendLog("info", "[MolSysViewer] widget render init");

        const onCustomMsg = (
            msg:
                | ViewerMessage
                | LoadMolSysArrayPayloadMessage
                | StructureDataBeginMessage
                | StructureDataChunkMessage
                | StructureDataCancelMessage,
            buffers?: DataView[],
        ) => {
            // R1 seam: unwrap and validate Python->browser envelopes. `raw` keeps
            // the existing dispatch for bootstrap/data-plane; a rejected envelope is
            // observable and dropped; the command-duplicate ack is consumed here.
            const inbound = envelopeAdapter.unwrapInbound(msg);
            if (inbound.kind === "rejected") {
                reportContractRejection("widget-inbound", inbound.reason, inbound.detail);
                return;
            }
            if (inbound.kind === "message") {
                const event = (inbound.message as any).event;
                if (event === "command_duplicate_ack") return;
                if (inbound.envelope.action === "draw_collection_mount") {
                    collectionDraws.get(inbound.envelope.correlationId ?? "")?.(inbound.envelope);
                    return;
                }
                if (event === "popup_scene_snapshot") {
                    // Consumed at the seam: resolve the request that asked for it.
                    const correlationId = inbound.envelope.correlationId;
                    pendingSceneSnapshots.resolve(correlationId, (inbound.message as any).messages);
                    return;
                }
                msg = inbound.message as typeof msg;
            }
            const captureMount = (msg as any).canvas_mount_id;
            if (captureMount !== undefined && captureMount !== collectionMountId) return;
            if (msg.op === "studio_action_result") {
                const result = msg as any;
                if (result.action === "save_work_file" || (result.action === "cancel_work_file" && result.ok)) {
                    const owner = typeof result.target_endpoint_id === "string" && result.target_endpoint_id
                        ? result.target_endpoint_id : envelopeAdapter.widgetHostEndpoint;
                    pendingWorkFileSaves.delete(workFileKey(owner, result.request_id));
                }
            }
            // Endpoint-specific requests/projections are relayed, never sampled
            // by the host. Structure chunks remain transient while forwarding.
            const relayTarget = (msg as any)?.target_endpoint_id;
            if (typeof relayTarget === "string" && relayTarget && relayTarget !== envelopeAdapter.widgetHostEndpoint) {
                const mode = relayTarget === popupMgr.popupEndpointId("canvas") ? "canvas"
                    : relayTarget === popupMgr.popupEndpointId("panel") ? "panel"
                    : null;
                if (!mode) {
                    // A closed Studio has nobody left to consume its final
                    // save/cancel verdict. Endpoint closure is expected here.
                    if (msg.op === "studio_action_result" || msg.op === "measurement_series"
                        || msg.op === "system_load_result" || msg.op === "opening_progress"
                        || msg.op === "backend_error_occurred" || isFrontendControl(msg)) return;
                    sendLog("error", `[MolSysViewer] relay target is not an open endpoint: ${relayTarget}`);
                    return;
                }
                const structural = msg.op === "structure_data_begin" || msg.op === "structure_data_chunk"
                    || msg.op === "structure_data_cancel" || msg.op === "load_molsys_payload";
                if (!structural) {
                    popupMgr.sendTo(mode, "molsysviewer-sync-op", msg);
                    return;
                }
                if (msg.op === "structure_data_begin") popupMgr.beginBootstrap(mode);
                pendingSceneSnapshots.structure(relayTarget, msg);
                popupMgr.sendTo(mode, "molsysviewer-structure-data", {
                    message: msg,
                    buffers: buffers ?? [],
                });
                return;
            }
            if (isFrontendControl(msg)) {
                visualStateCaptures.cancel(msg);
                return;
            }
            if (isStudioWorkFileResult(msg)) {
                controllerPromise.then(c => { if (!disposed) return c.handleMessage(msg); })
                    .catch(error => console.error("[MolSysViewer] File verdict delivery failed:", error));
                return;
            }
            if (
                msg && (
                    msg.op === "structure_data_begin" ||
                    msg.op === "structure_data_chunk" ||
                    msg.op === "structure_data_cancel"
                )
            ) {
                messageQueue = messageQueue
                    .then(() => arrayNativeStream.handle(msg, buffers ?? []))
                    .catch((error) => {
                        console.error("[MolSysViewer] Error handling array-native stream:", error);
                        sendLog("error", "[MolSysViewer] Error handling array-native stream:", error);
                    });
                return;
            }
            if (msg && msg.op === "load_molsys_array_payload") {
                messageQueue = messageQueue
                    .then(async () => {
                        const controller = await controllerPromise;
                        await controller.handleArrayNativeMolSysMessage(msg, buffers ?? []);
                    })
                    .catch((error) => {
                        console.error("[MolSysViewer] Error handling array-native payload:", error);
                        sendLog("error", "[MolSysViewer] Error handling array-native payload:", error);
                    });
                return;
            }
            if (msg && (msg as any).op === "popup_source") {
                const source = typeof (msg as any).source === "string" ? (msg as any).source : "";
                if (popupSourceTimer) {
                    window.clearTimeout(popupSourceTimer);
                    popupSourceTimer = null;
                }
                pendingPopupSource = null;
                if (source) {
                    popupJsSourceCache = source;
                    resolvePendingPopupSource?.(source);
                } else {
                    rejectPendingPopupSource?.(new Error("MolSysViewer popup source response was empty"));
                }
                resolvePendingPopupSource = null;
                rejectPendingPopupSource = null;
                return;
            }
            if (isFrontendRequest(msg)) {
                queueFrontendRequest(msg, captureMount === undefined ? sendFrontendReply
                    : event => sendFrontendReply({ ...event, canvas_mount_id: collectionMountId }));
                return;
            }
            const panelLocal = msg.op === "mount_addon_panel" || msg.op === "addon_panel_message"
                || msg.op === "studio_action_result"
                || msg.op === "show_studio_cycles_still"
                || msg.op === "set_studio_cycles_state"
                || relayTarget === envelopeAdapter.widgetHostEndpoint;
            enqueueMessage(msg, { syncToPopup: !panelLocal, authorityCamera: true });
        };

        model.on("msg:custom", onCustomMsg);
        
        // Sync autohide setting to popup
        for (const trait of ["autohide_controls", "autohide_scope", "show_controls", "controls_position", "controls_position_fullscreen"]) {
            model.on(`change:${trait}`, () => popupMgr.send("molsysviewer-sync-ui", {
                autohide: !!model.get("autohide_controls"), autohideScope: model.get("autohide_scope"),
                showControls: model.get("show_controls"), controlsPosition: model.get("controls_position"),
                controlsPositionFullscreen: model.get("controls_position_fullscreen"),
            }));
        }

        // RETURN CLEANUP FUNCTION (supported by anywidget)
        return () => {
            if (disposed) return;
            console.log("[MolSysViewer] Disposing widget...");
            // Endpoint/stream cancellations still leave before the wire closes.
            for (const endpoint of pendingWorkFileSaves.values()) {
                sendEndpointAction({ event: "interaction_context_action", action: "cancel_work_file", request_id: endpoint.requestId },
                    endpoint.owner, endpoint.canvas);
            }
            pendingWorkFileSaves.clear();
            releasePointPlacement?.();
            pendingSceneSnapshots.dispose();
            studioImages?.dispose();
            visualStateCaptures.dispose();
            popupMgr.dispose();
            arrayNativeStream.dispose();
            sendToPython({ event: "widget_canvas_lifecycle", mount_id: collectionMountId, mounted: false });
            collectionCanvases.delete(el);
            collectionDraws.clear();
            disposed = true;
            for (const release of releaseRuntime.splice(0)) release();
            if (wheelTimeout) window.clearTimeout(wheelTimeout);
            
            // 1. Remove global listeners
            window.removeEventListener("message", messageHandler);
            window.removeEventListener("pointerup", onPointerUpOrCancel);
            window.removeEventListener("pointercancel", onPointerUpOrCancel);
            target.removeEventListener("pointerdown", onPointerDown);
            target.removeEventListener("wheel", onWheel);
            releaseNotebookContextMenuSuppression();

            // 2. Remove model listeners
            model.off("msg:custom", onCustomMsg);

            if (popupSourceTimer) {
                window.clearTimeout(popupSourceTimer);
                popupSourceTimer = null;
            }
            rejectPendingPopupSource?.(new Error("MolSysViewer widget disposed while waiting for popup source"));
            pendingPopupSource = null;
            resolvePendingPopupSource = null;
            rejectPendingPopupSource = null;

            // 3. Dispose Mol* plugin to free WebGL context
            controllerPromise.then(c => {
                try {
                    c.dispose();
                    console.log("[MolSysViewer] Mol* controller disposed.");
                } catch (e) {
                    console.error("[MolSysViewer] Error disposing plugin:", e);
                } finally {
                    target.remove();
                }
            });

        };
}

export default { render };
