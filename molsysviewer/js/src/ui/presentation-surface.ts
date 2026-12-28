/** Independent View presentation; molecular data stay in each View's own model. */
import { createSecureRuntimeId } from "../messages/popup-channel";
export type Destination = "tab" | "notebook" | "window";
export type TabTarget = { collection_id: string; client_id: string; generation: number; mount_id: string };
type OpenResult = (id: string, destination: Destination) => Promise<string | void>;
const surfaces = new WeakMap<HTMLElement, { open: OpenResult; tab: () => TabTarget | undefined; collection: boolean }>();

export function resultSurface(source: HTMLElement) {
    for (let host: HTMLElement | null = source; host; host = host.parentElement) {
        const surface = surfaces.get(host);
        if (surface) return surface;
    }
}

type PresentationModel = {
    get(key: string): unknown;
    on(event: string, listener: () => void): void;
    off(event: string, listener: () => void): void;
};

// The manager can resolve get_model while AnyWidget is still loading the
// surface module. Let the first post-open update through before drawing.
export async function waitForPresentation(model: PresentationModel, signal: AbortSignal) {
    signal.throwIfAborted();
    if (model.get("collection_ready") !== false) return;
    await new Promise<void>((resolve, reject) => {
        const event = "change:collection_ready";
        function cleanup() {
            model.off(event, ready);
            signal.removeEventListener("abort", cancel);
        }
        function ready() {
            if (!model.get("collection_ready")) return;
            cleanup();
            resolve();
        }
        function cancel() {
            cleanup();
            reject(signal.reason);
        }
        model.on(event, ready);
        signal.addEventListener("abort", cancel);
    });
}

export const presentationSurface = {
    async render(context: { model: any; el: HTMLElement }) {
        const clientId = createSecureRuntimeId("presentation");
        const lifecycle = (type: "mounting" | "unmounted") => context.model.send({ type, client_id: clientId });
        lifecycle("mounting");
        try {
            const mounted = await mountPresentation(context, clientId);
            return () => {
                try {
                    mounted.dispose();
                } finally {
                    lifecycle("unmounted");
                }
            };
        } catch (error) {
            lifecycle("unmounted");
            throw error;
        }
    },
};

export async function mountPresentation({ model, el }: { model: any; el: HTMLElement }, clientId: string,
    tab?: () => TabTarget | undefined) {
        el.dataset.molsysviewerPresentationSurface = "true";
        const manager = model.widget_manager;
        if (!manager?.get_model || !manager?.create_view) throw new Error("This notebook cannot present child widgets.");
        const sourceHost = document.createElement("div");
        const resultsHost = document.createElement("div");
        el.append(sourceHost, resultsHost);
        const sourceModel = await manager.get_model(model.get("source_id"));
        const sourceView = await manager.create_view(sourceModel);
        sourceHost.appendChild(sourceView.el);
        sourceView.trigger?.("displayed");
        let disposed = false, sequence = 0, queue = Promise.resolve();
        const entries = new Map<string, any>();
        const reservations = new Map<string, Window>();
        const requests = new Map<number, { resultId: string; resolve(notice?: string): void; reject(error: Error): void; timer: any }>();

        async function popupApi(element: HTMLElement, selector: string): Promise<any> {
            const deadline = Date.now() + 30000;
            while (!disposed && Date.now() < deadline) {
                const api = element.matches(selector) ? element : element.querySelector(selector);
                if (typeof (api as any)?.molsysviewerOpenPopup === "function") return api;
                await new Promise(resolve => setTimeout(resolve, 50));
            }
            throw new Error("The result canvas is not ready. Try opening it again.");
        }
        const openCanvasPopup = async (win: Window) => {
            const api = await popupApi(sourceView.el, "[data-molsysviewer-canvas-output]");
            api.molsysviewerOnPopupClosed = () => (el as any).molsysviewerOnPopupClosed?.();
            return api.molsysviewerOpenPopup(win);
        };
        const closeCanvasPopup = async () => {
            const api = await popupApi(sourceView.el, "[data-molsysviewer-canvas-output]");
            api.molsysviewerClosePopup();
        };
        (el as any).molsysviewerOpenPopup = openCanvasPopup;
        (el as any).molsysviewerClosePopup = closeCanvasPopup;

        const open: OpenResult = (resultId, destination) => {
            if (disposed) return Promise.reject(new Error("The notebook output has been removed."));
            const target = destination === "tab" ? tab?.() : undefined;
            if (!target && destination !== "notebook" && destination !== "window")
                return Promise.reject(new Error("Choose a supported result destination."));
            if (destination === "window") {
                const existing = entries.get(resultId)?.win;
                const win = existing && !existing.closed ? existing : window.open("", "_blank", "width=960,height=720");
                if (!win) return Promise.reject(new Error("The browser blocked the window. Allow popups and try again; the result is retained."));
                if (!existing || existing.closed) {
                    win.document.title = "Molecular result";
                    win.document.body.textContent = "Opening molecular result…";
                }
                win.focus();
                reservations.set(resultId, win);
            }
            const request = ++sequence;
            return new Promise<string | void>((resolve, reject) => {
                const timer = setTimeout(() => {
                    requests.delete(request);
                    releaseReservation(resultId);
                    reject(new Error("Presentation did not complete. The result can be recovered from Python."));
                }, 60000);
                requests.set(request, { resultId, resolve, reject, timer });
                model.send({ type: "show", id: resultId, destination, request_id: request, client_id: clientId,
                    ...(target ? { tab: target } : {}) });
            });
        };
        surfaces.set(sourceHost, { open, tab: tab ?? (() => undefined), collection: !!tab });

        function closeResult(resultId: string, request: number) {
            if (!disposed) model.send({ type: "close", id: resultId, request_id: request, client_id: clientId });
        }

        function releaseReservation(resultId: string) {
            const win = reservations.get(resultId);
            reservations.delete(resultId);
            if (win && entries.get(resultId)?.win !== win) win.close();
        }

        function retireResult(resultId: string) {
            releaseReservation(resultId);
            const entry = entries.get(resultId);
            if (!entry) return;
            entry.retired = true;
            entry.win?.close();
            entry.view.remove();
            entry.element.remove();
            entries.delete(resultId);
        }

        function bindingIsCurrent(item: any): boolean {
            return !disposed && (model.get("items") || []).some((value: any) =>
                value.id === item.id && value.client_id === clientId && value.request_id === item.request_id);
        }

        async function synchronize() {
            if (disposed) return;
            const items = (model.get("items") || []).filter((item: any) => item.client_id === clientId);
            const live = new Set(items.map((item: any) => item.id));
            for (const key of entries.keys()) if (!live.has(key)) retireResult(key);
            for (const item of items) {
                if (!bindingIsCurrent(item)) continue;
                let entry = entries.get(item.id);
                try {
                    if (!entry) {
                        const widget = await manager.get_model(item.model_id);
                        const view = await manager.create_view(widget);
                        if (!bindingIsCurrent(item)) {
                            view.remove(); continue;
                        }
                        const element = document.createElement("section");
                        element.dataset.molsysviewerResult = item.id;
                        const header = document.createElement("div");
                        header.style.cssText = "display:flex;align-items:center;gap:12px;padding:12px 0;font:14px system-ui";
                        const title = document.createElement("strong"); title.textContent = item.title;
                        const close = document.createElement("button"); close.textContent = "Close view";
                        close.style.cssText = "font:inherit;padding:5px 10px;border:1px solid #87909b;border-radius:6px;background:transparent;color:inherit;cursor:pointer";
                        header.append(title, close); element.append(header, view.el); resultsHost.appendChild(element);
                        view.trigger?.("displayed");
                        entry = { view, element, close, win: null, request: null, retired: false };
                        entries.set(item.id, entry);
                        await popupApi(view.el, "[data-molsysviewer-presentation-surface]");
                    }
                    if (!bindingIsCurrent(item)) continue;
                    if (entry.request === item.request_id) continue;
                    entry.request = item.request_id;
                    entry.close.onclick = () => closeResult(item.id, item.request_id);
                    if (item.destination === "window") {
                        const win = reservations.get(item.id);
                        if (!win || win.closed) throw new Error("Click Open in new window to grant browser permission.");
                        if (!entry.win || entry.win.closed) {
                            // Keep the authority rendered at a real size. Its external
                            // canvas uses the same qualified popup transport as other Views.
                            entry.element.style.cssText = "position:fixed;left:-100000px;top:0;width:960px;height:520px";
                            const child = await popupApi(entry.view.el, "[data-molsysviewer-presentation-surface]");
                            if (!bindingIsCurrent(item)) continue;
                            const opened = await child.molsysviewerOpenPopup(win);
                            if (entry.retired) { (opened || win).close(); continue; }
                            entry.win = opened || win;
                            entry.win.document.title = item.title;
                        } else entry.win.focus();
                        const child = await popupApi(entry.view.el, "[data-molsysviewer-presentation-surface]");
                        child.molsysviewerOnPopupClosed = () => {
                            if (!entry.retired && entry.request === item.request_id) closeResult(item.id, item.request_id);
                        };
                        reservations.delete(item.id);
                    } else {
                        // Moving the same authority back keeps its data/controls;
                        // closing its external mirror must not close the View.
                        if (entry.win) {
                            const child = await popupApi(entry.view.el, "[data-molsysviewer-presentation-surface]");
                            delete child.molsysviewerOnPopupClosed;
                            await child.molsysviewerClosePopup();
                        }
                        entry.win?.close(); entry.win = null;
                        entry.element.style.cssText = "";
                        if (sourceHost.contains(document.activeElement)) entry.element.scrollIntoView({ block: "nearest" });
                    }
                    const hiddenByFullscreen = item.destination === "notebook" && document.fullscreenElement
                        && !document.fullscreenElement.contains(entry.element);
                    model.send({ type: "shown", id: item.id, request_id: item.request_id, client_id: clientId,
                        notice: hiddenByFullscreen ? "Result added to the notebook. Leave fullscreen to see it." : "" });
                } catch (error) {
                    releaseReservation(item.id);
                    model.send({ type: "shown", id: item.id, request_id: item.request_id, client_id: clientId, error: String(error) });
                }
            }
            sourceHost.hidden = model.get("source_closed") === true;
        }
        const changed = () => { queue = queue.then(synchronize).catch(error => console.error("Result presentation failed", error)); };
        const response = (message: any) => {
            if (message?.type !== "response" || message.client_id !== clientId) return;
            const pending = requests.get(message.request_id);
            if (!pending) return;
            clearTimeout(pending.timer); requests.delete(message.request_id);
            if (message.closed === pending.resultId) retireResult(pending.resultId);
            if (message.error) {
                releaseReservation(pending.resultId);
                pending.reject(new Error(message.error));
            } else pending.resolve(message.notice);
        };
        model.on("change:items", changed); model.on("change:source_closed", changed); model.on("msg:custom", response);
        await synchronize();
        const dispose = () => {
            disposed = true;
            surfaces.delete(sourceHost);
            model.off("change:items", changed); model.off("change:source_closed", changed); model.off("msg:custom", response);
            for (const pending of requests.values()) { clearTimeout(pending.timer); pending.reject(new Error("The notebook output was removed.")); }
            for (const win of reservations.values()) win.close();
            for (const entry of entries.values()) { entry.win?.close(); entry.view.remove(); }
            if ((el as any).molsysviewerOpenPopup === openCanvasPopup) delete (el as any).molsysviewerOpenPopup;
            if ((el as any).molsysviewerClosePopup === closeCanvasPopup) delete (el as any).molsysviewerClosePopup;
            sourceView.remove(); el.replaceChildren();
        };
        return { source: sourceView.el as HTMLElement, dispose };
}
