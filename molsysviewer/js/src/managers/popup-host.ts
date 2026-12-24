import {
    createPopupChannelIdentity,
    createSecureRuntimeId,
    decodePopupEvent,
    encodePopupMessage,
    popupTargetOrigin,
    type PopupChannelIdentity,
    type PopupMode,
    type PopupTarget,
    type PopupWireMessage,
} from "../messages/popup-channel";
import {
    RUNTIME_PROTOCOL_VERSION,
    RuntimeMessageRouter,
    type RuntimeDirection,
    type RuntimeEnvelope,
} from "../messages/runtime-router";
import { popupActionAllows } from "../messages/runtime-actions";
import { isFrontendControl, isStudioWorkFileResult } from "../messages/frontend-requests";

type PopupSourceProvider = () => string | Promise<string>;

type PopupHostOptions = {
    source?: string;
    moduleUrl?: string;
    sourceProvider?: PopupSourceProvider;
    viewerId?: string;
    sessionId?: string;
    supportsStudioImages?: boolean;
    /** Fired when a popup endpoint goes away, so the host can cancel work it
     *  owns (pending requests, retained buffers) instead of leaking it. */
    onEndpointClosed?: (mode: PopupMode, endpointId: string) => void;
    /** Reports a manifest refusal through the host's observable diagnostic seam. */
    onContractRejection?: (rejection: {
        seam: "popup-host-inbound" | "popup-host-outbound";
        reason: string;
        detail: string;
    }) => void;
};

export class PopupHostManager {
    collectionTarget?: (mode: PopupMode, win: Window) => () => PopupTarget;
    collectionClosed?: (mode: PopupMode) => void;
    windowFor(mode: PopupMode) { return mode === "canvas" ? this.popoutWin : this.panelWin; }

    /** Retire the authenticated route while keeping its native window for a fresh bootstrap. */
    releaseWindow(mode: PopupMode): Window | null {
        const win = this.windowFor(mode);
        if (!win || win.closed) return null;
        this.closureObservers.get(mode)?.();
        if (mode === "panel") {
            const popup = win as any;
            popup.molsysviewer_requested_tool = popup.molsysviewer_read_tool?.() ?? popup.molsysviewer_requested_tool;
        }
        (win as any).molsysviewer_retire_popup?.();
        this.close(mode, true);
        return win;
    }

    private popoutWin: Window | null = null;
    public panelWin: Window | null = null;
    public isReady = false;
    public isPanelReady = false;

    private viewerJsSource: string;
    private readonly viewerModuleUrl?: string;
    private readonly viewerSourceProvider?: PopupSourceProvider;
    private readonly viewerId: string;
    private readonly sessionId: string;
    private readonly authorityEndpointId: string;
    private readonly hostEndpointId: string;
    private readonly router: RuntimeMessageRouter;
    private messageCounter = 0;
    private readonly channels = new Map<PopupMode, PopupChannelIdentity>();
    private readonly onEndpointClosed?: (mode: PopupMode, endpointId: string) => void;
    private readonly onContractRejection?: PopupHostOptions["onContractRejection"];
    private readonly supportsStudioImages: boolean = false;
    private readonly bootstrapping = new Set<PopupMode>();
    private readonly failedBootstraps = new Set<PopupMode>();
    private readonly bootstrapQueues = new Map<PopupMode, Array<{ type: string; data: any }>>();
    private readonly closureObservers = new Map<PopupMode, () => void>();

    /** Endpoint id of the live popup for `mode`, or null when none is open. */
    popupEndpointId(mode: PopupMode): string | null {
        return this.channels.get(mode)?.popupEndpointId ?? null;
    }

    isEndpointReady(endpoint: string): boolean {
        for (const [mode, channel] of this.channels) if (channel.popupEndpointId === endpoint) {
            const win = mode === "canvas" ? this.popoutWin : this.panelWin;
            return !!win && !win.closed && (mode === "canvas" ? this.isReady : this.isPanelReady)
                && !this.bootstrapping.has(mode) && !this.failedBootstraps.has(mode);
        }
        return false;
    }

    beginBootstrap(mode: PopupMode): void {
        this.failedBootstraps.delete(mode);
        if (this.bootstrapping.has(mode)) return;
        this.bootstrapping.add(mode);
        this.bootstrapQueues.set(mode, []);
    }

    completeBootstrap(mode: PopupMode): void {
        this.bootstrapping.delete(mode);
        const queued = this.bootstrapQueues.get(mode) ?? [];
        this.bootstrapQueues.delete(mode);
        for (const { type, data } of queued) this.sendTo(mode, type, data);
    }

    failBootstrap(mode: PopupMode): void {
        this.bootstrapping.delete(mode);
        this.bootstrapQueues.delete(mode);
        this.failedBootstraps.add(mode);
    }

    constructor(viewer: string | PopupHostOptions) {
        if (typeof viewer === "string") {
            this.viewerJsSource = viewer;
            this.viewerId = createSecureRuntimeId("view");
            this.sessionId = createSecureRuntimeId("session");
            this.authorityEndpointId = `python:${this.viewerId}`;
            this.hostEndpointId = `widget-host:${this.sessionId}`;
            this.router = this.createRouter();
            return;
        }
        this.viewerJsSource = viewer.source ?? "";
        this.viewerModuleUrl = viewer.moduleUrl;
        this.viewerSourceProvider = viewer.sourceProvider;
        this.viewerId = viewer.viewerId || createSecureRuntimeId("view");
        this.sessionId = viewer.sessionId || createSecureRuntimeId("session");
        this.authorityEndpointId = `python:${this.viewerId}`;
        this.hostEndpointId = `widget-host:${this.sessionId}`;
        this.onEndpointClosed = viewer.onEndpointClosed;
        this.onContractRejection = viewer.onContractRejection;
        this.supportsStudioImages = viewer.supportsStudioImages === true;
        this.router = this.createRouter();
    }

    private async resolveViewerJsSource(): Promise<string> {
        if (this.viewerJsSource) return this.viewerJsSource;
        if (!this.viewerSourceProvider) return "";
        const source = await this.viewerSourceProvider();
        this.viewerJsSource = source || "";
        return this.viewerJsSource;
    }

    private controller?: any;

    setController(controller: any) {
        this.controller = controller;
    }

    get isCanvasOpen() {
        return this.popoutWin && !this.popoutWin.closed;
    }

    get isPanelOpen() {
        return this.panelWin && !this.panelWin.closed;
    }

    /** Reuse the live canvas window without toggling or replacing its channel. */
    focusCanvasWindow(reservation?: Window): Window | null {
        const current = this.popoutWin;
        if (!current || current.closed) return null;
        if (reservation && reservation !== current) reservation.close();
        current.focus();
        return current;
    }

    async open(mode: "canvas" | "panel" = "canvas", preopenedWindow?: Window | null,
        panelOptions: { panel?: "navigate" | "addons"; restoreHostPanel?: boolean; tool?: unknown } = {}) {
        const isOpen = mode === "canvas" ? this.isCanvasOpen : this.isPanelOpen;
        if (isOpen) {
            preopenedWindow?.close();
            this.close(mode);
            return;
        }
        // A closed native window may be replaced before its fallback poll.
        // Retire that endpoint and its observer before assigning a new owner.
        if (this.channels.has(mode)) this.close(mode);

        let resolvedModuleUrl: string | null = null;
        if (this.viewerModuleUrl) {
            try {
                resolvedModuleUrl = new URL(this.viewerModuleUrl, window.location.href).href;
                fetch(resolvedModuleUrl, { cache: "force-cache" }).catch(() => {});
            } catch (e) {
                resolvedModuleUrl = null;
            }
        }

        // The panel window opens at the size of the panel it came out of, rather
        // than a fixed 450x800 that was about half its width. See
        // `MolSysViewerController.getPanelPopupSize`.
        let features = "width=960,height=720";
        if (mode === "panel") {
            const size = this.controller?.getPanelPopupSize?.() ?? { width: 950, height: 800 };
            features = `width=${size.width},height=${size.height}`;
        }
        const win = preopenedWindow || window.open("", "_blank", features);
        if (!win) return;
        // A canvas popup may reserve this window during its own click gesture.
        // The notebook remains its authenticated host and bootstrap authority.
        if (preopenedWindow) win.opener = window;

        if (mode === "canvas") {
            this.popoutWin = win;
            this.isReady = false;
        } else {
            this.panelWin = win;
            this.isPanelReady = false;
        }

        const channel = createPopupChannelIdentity(
            this.viewerId,
            this.sessionId,
            mode,
            this.authorityEndpointId,
            this.hostEndpointId,
        );
        this.channels.set(mode, channel);
        this.router.registerEndpoint({
            endpointId: channel.popupEndpointId,
            role: mode === "canvas" ? "canvas-popup" : "panel-popup",
        });
        (win as Window & { molsysviewer_popup_channel?: PopupChannelIdentity })
            .molsysviewer_popup_channel = channel;
        const target = this.collectionTarget?.(mode, win);
        if (mode === "panel" && panelOptions.tool) (win as any).molsysviewer_requested_tool = panelOptions.tool;
        const endpoint = channel.popupEndpointId;
        if (mode === "panel" && panelOptions.restoreHostPanel !== false) {
            (win as any).molsysviewer_on_panel_mounted = () => {
                if (this.popupEndpointId("panel") !== endpoint || !this.controller) return;
                this.controller.saveHostPanelState();
                this.controller.setCanvasVisibility(true);
                this.controller.sharedShell?.setVisible(false);
            };
        }
        (win as any).molsysviewer_popup_target = target && (() =>
            this.popupEndpointId(mode) === endpoint ? target() : undefined);

        if (this.controller) {
            (win as any).molsysviewer_present_result = this.controller.presentResult
                || (window as any).molsysviewer_present_result;
            (win as any).molsysviewer_result_tab = this.controller.resultTab
                || (window as any).molsysviewer_result_tab;
            (win as any).molsysviewer_init_options = {
                viewerMode: this.controller.getViewerMode(),
                controlsMode: this.controller.getControlsMode(),
                uiState: this.controller.getCanvasUiState?.(),
                panelModeStyle: mode === "panel" ? "split" : this.controller.getPanelModeStyle(),
                isAmbient: this.controller.sharedShell?.isAmbient,
                isSplit: this.controller.sharedShell?.isSplit,
                isPanelOnly: mode === "panel",
                supportsStudioImages: this.supportsStudioImages,
                activePanel: panelOptions.panel ?? this.controller.getActivePanel() ?? "navigate",
                enablePanelPopout: this.controller.canPopoutPanel?.() ?? false,
                hasAuthority: this.controller.hasPythonAuthority?.() ?? true,
            };
        }
        
        const doc = win.document;
        
        doc.open();
        doc.write(`
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>${mode === "canvas" ? "MolSysViewer Popout" : "MolSysViewer Panel"}</title>
  <style>
    html, body { margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: #121216; }
    #molsysviewer-pop { position: relative; width: 100%; height: 100%; min-height: 300px; }
    #molsysviewer-loading { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; color: #fff; font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; font-size: 14px; letter-spacing: 0.2px; background: #121216; z-index: 1000; transition: opacity 240ms ease; }
    #molsysviewer-loading .spinner { width: 28px; height: 28px; border-radius: 999px; border: 3px solid rgba(255,255,255,0.12); border-top-color: rgba(255,255,255,0.45); animation: molsysviewer-spin 0.9s linear infinite; }
    #molsysviewer-loading button { padding: 8px 16px; border: 1px solid #666; border-radius: 6px; color: #fff; background: #303038; font: inherit; cursor: pointer; }
    @keyframes molsysviewer-spin { to { transform: rotate(360deg); } }
  </style>
  ${resolvedModuleUrl ? `<link rel="modulepreload" href="${resolvedModuleUrl}">` : ""}
</head>
<body>
  <div id="molsysviewer-loading"><div class="spinner"></div><div>Loading...</div></div>
  <div id="molsysviewer-pop"></div>
</body>
</html>
        `);
        doc.close();
        this.observeClosure(mode, win, channel, panelOptions.restoreHostPanel !== false);

        try {
            const scriptEl = doc.createElement("script");
            scriptEl.type = "module";
            if (this.viewerModuleUrl) {
                scriptEl.textContent = `
                    (async () => {
                        try {
                            const module = await import("${resolvedModuleUrl ?? ""}");
                            const boot = module.bootPopup || (module.default && module.default.bootPopup);
                            if (boot) {
                                await boot(module);
                            } else {
                                console.error("MolSysViewer Popout: bootPopup not found in module");
                            }
                        } catch (e) {
                            console.error("MolSysViewer Popout: Boot failed", e);
                        }
                    })();
                `;
            } else {
                const viewerJsSource = await this.resolveViewerJsSource();
                if (win.closed || this.channels.get(mode)?.popupEndpointId !== channel.popupEndpointId) return;
                if (!viewerJsSource) {
                    throw new Error("No viewer source code provided to PopupHostManager");
                }
                const popWin = win as Window & typeof globalThis;
                const popBlob = new popWin.Blob([viewerJsSource], { type: "text/javascript" });
                const popBlobUrl = popWin.URL.createObjectURL(popBlob);

                console.log("[MolSysViewer Host] Injected viewer source to popup as:", popBlobUrl);

                scriptEl.textContent = `
                    (async () => {
                        try {
                            const module = await import("${popBlobUrl}");
                            const boot = module.bootPopup || (module.default && module.default.bootPopup);
                            if (boot) {
                                await boot(module);
                            } else {
                                console.error("MolSysViewer Popout: bootPopup not found in module");
                            }
                        } catch (e) {
                            console.error("MolSysViewer Popout: Boot failed", e);
                        } finally {
                            URL.revokeObjectURL("${popBlobUrl}");
                        }
                    })();
                `;
            }
            doc.body.appendChild(scriptEl);

        } catch (err) {
            console.error("[MolSysViewer Host] Failed to inject viewer to popup:", err);
        }
    }

    private observeClosure(mode: PopupMode, win: Window, channel: PopupChannelIdentity, restoreHostPanel: boolean) {
        // Native pagehide arrives before potentially expensive renderer teardown.
        // A timer alone can leave a capture owned by an already closing popup.
        // Keep polling as a fallback for disappearance without a lifecycle event.
        let interval: number | undefined;
        const onPageHide = () => checkClosed(true);
        const stopObserving = () => {
            win.removeEventListener("pagehide", onPageHide);
            if (interval !== undefined) window.clearInterval(interval);
            interval = undefined;
            if (this.closureObservers.get(mode) === stopObserving) this.closureObservers.delete(mode);
        };
        const checkClosed = (pageHidden = false) => {
            // A newer window may already own this mode. An old monitor must
            // never clear its channel or continue polling its replacement.
            if (this.channels.get(mode)?.popupEndpointId !== channel.popupEndpointId) {
                this.router.unregisterEndpoint(channel.popupEndpointId);
                stopObserving();
                return;
            }
            if (mode === "canvas") {
                if (pageHidden || !this.popoutWin || this.popoutWin.closed) {
                    const current = this.channels.get("canvas");
                    this.popoutWin = null;
                    this.isReady = false;
                    this.channels.delete("canvas");
                    this.router.unregisterEndpoint(channel.popupEndpointId);
                    stopObserving();
                    this.bootstrapping.delete("canvas");
                    this.failedBootstraps.delete("canvas");
                    this.bootstrapQueues.delete("canvas");
                    if (current?.popupEndpointId === channel.popupEndpointId) {
                        this.onEndpointClosed?.("canvas", channel.popupEndpointId);
                        this.collectionClosed?.("canvas");
                    }
                }
            } else {
                if (pageHidden || !this.panelWin || this.panelWin.closed) {
                    const current = this.channels.get("panel");
                    this.panelWin = null;
                    this.isPanelReady = false;
                    this.channels.delete("panel");
                    this.router.unregisterEndpoint(channel.popupEndpointId);
                    stopObserving();
                    this.bootstrapping.delete("panel");
                    this.failedBootstraps.delete("panel");
                    this.bootstrapQueues.delete("panel");
                    if (current?.popupEndpointId === channel.popupEndpointId) {
                        this.onEndpointClosed?.("panel", channel.popupEndpointId);
                        this.collectionClosed?.("panel");
                    }
                    // A preopened panel can belong to a different canvas endpoint.
                    // That endpoint owns restoring its shell, not this notebook.
                    if (this.controller && restoreHostPanel) {
                        this.controller.restoreHostPanelState();
                    }
                }
            }
        };
        this.closureObservers.set(mode, stopObserving);
        win.addEventListener("pagehide", onPageHide, { once: true });
        interval = window.setInterval(() => checkClosed(), 1000);
    }

    close(mode: "canvas" | "panel" = "canvas", keepWindow = false) {
        // Explicit host closure owns the verdict. Remove the native listener
        // first so a synchronous pagehide cannot report this endpoint twice.
        this.closureObservers.get(mode)?.();
        if (mode === "canvas") {
            if (this.popoutWin) {
                const channel = this.channels.get("canvas");
                if (!keepWindow) this.popoutWin.close();
                this.popoutWin = null;
                this.isReady = false;
                this.channels.delete("canvas");
                if (channel) this.router.unregisterEndpoint(channel.popupEndpointId);
                this.bootstrapping.delete("canvas");
                this.failedBootstraps.delete("canvas");
                this.bootstrapQueues.delete("canvas");
                if (channel) this.onEndpointClosed?.("canvas", channel.popupEndpointId);
            }
        } else {
            if (this.panelWin) {
                const channel = this.channels.get("panel");
                if ((this.panelWin as any).molsysviewer_on_panel_mounted
                    && (this.panelWin as any).molsysviewer_panel_mounted) {
                    this.controller?.restoreHostPanelState();
                }
                if (!keepWindow) this.panelWin.close();
                this.panelWin = null;
                this.isPanelReady = false;
                this.channels.delete("panel");
                if (channel) this.router.unregisterEndpoint(channel.popupEndpointId);
                this.bootstrapping.delete("panel");
                this.failedBootstraps.delete("panel");
                this.bootstrapQueues.delete("panel");
                if (channel) this.onEndpointClosed?.("panel", channel.popupEndpointId);
            }
        }
        if (!keepWindow) this.collectionClosed?.(mode);
    }

    dispose(): void {
        this.close("canvas");
        this.close("panel");
        this.channels.clear();
    }

    /**
     * Deliver to exactly one popup endpoint.
     *
     * `send` fans out to every open popup, which is right for shared scene
     * projections but wrong for anything endpoint-specific: a canvas bootstrap
     * carries molecular data, and a panel popup must never receive it. Returns
     * false when that endpoint is not open.
     */
    sendTo(mode: PopupMode, type: string, data: any): boolean {
        const direction: RuntimeDirection =
            type === "molsysviewer-sync-camera" ? "event" : "projection";
        const target = mode === "canvas" ? this.popoutWin : this.panelWin;
        const ready = mode === "canvas" ? this.isReady : this.isPanelReady;
        const channel = this.channels.get(mode);
        if (!ready || !target || target.closed || !channel) return false;
        const lifecycle = type === "molsysviewer-sync-op"
            && (isFrontendControl(data) || isStudioWorkFileResult(data));
        // A later retry receives a new authoritative snapshot. Do not build an
        // unbounded backlog or render partial scene updates after failure.
        if (this.failedBootstraps.has(mode) && !lifecycle && type !== "molsysviewer-initial-sync") return false;
        if (type === "molsysviewer-sync-op" && isFrontendControl(data)) {
            // A canceled capture may not have crossed the bootstrap barrier yet.
            // Remove that exact ticket before sending its lifecycle control.
            const queued = this.bootstrapQueues.get(mode);
            if (queued) this.bootstrapQueues.set(mode, queued.filter(entry => !(entry.type === "molsysviewer-sync-op"
                && ["request_visual_state", "request_image_export"].includes(entry.data?.op) && entry.data.request_id === data.request_id
                && entry.data.capture_revision === data.capture_revision)));
        }
        if (
            this.bootstrapping.has(mode)
            && !lifecycle
            && type !== "molsysviewer-initial-sync"
            && type !== "molsysviewer-structure-data"
        ) {
            this.bootstrapQueues.get(mode)?.push({ type, data });
            return true;
        }
        try {
            this.postToPopup(target, channel, type, data, direction);
            return true;
        } catch (e) {
            console.warn(`[MolSysViewer Host] ${mode} popup message failed`, e);
            return false;
        }
    }

    send(type: string, data: any) {
        this.sendTo("canvas", type, data);
        this.sendTo("panel", type, data);
    }

    receive(event: MessageEvent): {
        type: string;
        data: unknown;
        envelope: RuntimeEnvelope;
        channel: PopupChannelIdentity;
    } | null {
        const mode =
            event.source === this.popoutWin ? "canvas"
            : event.source === this.panelWin ? "panel"
            : null;
        if (!mode) return null;
        const channel = this.channels.get(mode);
        const expectedSource = mode === "canvas" ? this.popoutWin : this.panelWin;
        if (!channel || !expectedSource) return null;
        const wire = decodePopupEvent(
            event,
            expectedSource,
            channel,
            new Set([channel.popupEndpointId]),
        );
        if (!wire) return null;
        const routed = this.router.route(wire.envelope);
        if (routed.status !== "accepted") return null;
        // Same guard inbound: a popup cannot invent an action, nor send one in a
        // direction the manifest does not grant it.
        if (!popupActionAllows(wire.envelope.action, wire.envelope.direction)) {
            this.onContractRejection?.({
                seam: "popup-host-inbound",
                reason: "undeclared-popup-action",
                detail: `${wire.envelope.action}:${wire.envelope.direction}`,
            });
            console.warn(
                `[MolSysViewer Host] refused popup action ${wire.envelope.action} `
                + `as ${wire.envelope.direction}: not declared in runtime_actions.json`,
            );
            return null;
        }
        return {
            type: routed.envelope.action,
            data: routed.envelope.payload,
            envelope: routed.envelope,
            channel,
        };
    }

    private targetOrigin(): string {
        return popupTargetOrigin(window.location);
    }

    private createRouter(): RuntimeMessageRouter {
        const router = new RuntimeMessageRouter(this.viewerId, this.sessionId);
        router.registerEndpoint({ endpointId: this.authorityEndpointId, role: "python" });
        router.registerEndpoint({ endpointId: this.hostEndpointId, role: "widget-host" });
        return router;
    }

    private postToPopup(
        target: Window,
        channel: PopupChannelIdentity,
        action: string,
        payload: unknown,
        direction: RuntimeDirection = "projection",
    ): void {
        const envelope: RuntimeEnvelope = {
            protocolVersion: RUNTIME_PROTOCOL_VERSION,
            viewerId: this.viewerId,
            sessionId: this.sessionId,
            endpointId:
                direction === "projection"
                    ? this.authorityEndpointId
                    : this.hostEndpointId,
            targetEndpointId: channel.popupEndpointId,
            messageId: `${this.hostEndpointId}:${++this.messageCounter}`,
            direction,
            action,
            payload,
        };
        // The popup channel now has the guard the widget seam already had: an
        // action nobody declared, or one travelling in a direction it may not,
        // is refused instead of being relayed on trust.
        if (!popupActionAllows(action, direction)) {
            this.onContractRejection?.({
                seam: "popup-host-outbound",
                reason: "undeclared-popup-action",
                detail: `${action}:${direction}`,
            });
            throw new Error(
                `Popup action ${action} may not travel as ${direction} `
                + "(not declared in runtime_actions.json)",
            );
        }
        const routed = this.router.route(envelope);
        if (routed.status !== "accepted") {
            const detail =
                routed.status === "rejected"
                    ? routed.detail
                    : `duplicate message ${routed.envelope.messageId}`;
            throw new Error(`Popup projection rejected: ${detail}`);
        }
        target.postMessage(encodePopupMessage(channel, envelope), this.targetOrigin());
    }
}
