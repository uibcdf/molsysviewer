import { createSecureRuntimeId } from "../messages/popup-channel";
import { mountPresentation } from "./presentation-surface";

type CanvasBinding = {
    id: string;
    draw(ticket: string, signal: AbortSignal, bind: () => void): Promise<number>;
};
export const collectionCanvases = new WeakMap<HTMLElement, CanvasBinding>();

type Target = { id: string; model_id: string };
type CollectionState = {
    title: string;
    tabs: Array<{ id: string; title: string }>;
    active: Target;
    generation: number;
};
type Surface = { target: Target; host: HTMLElement; canvas: CanvasBinding; dispose: () => void };
type Switch = {
    target: Target;
    ticket: string;
    abort: AbortController;
    explicit: boolean;
    surface?: Surface;
    host?: HTMLElement;
    timer: ReturnType<typeof setTimeout>;
};

async function findCanvas(source: HTMLElement, signal: AbortSignal): Promise<CanvasBinding> {
    const selector = "[data-molsysviewer-canvas-output]";
    while (!signal.aborted) {
        const root = source.matches(selector) ? source : source.querySelector<HTMLElement>(selector);
        const canvas = root && collectionCanvases.get(root);
        if (canvas) return canvas;
        await new Promise(resolve => setTimeout(resolve, 25));
    }
    throw signal.reason;
}

export const collectionSurface = {
    render({ model, el }: { model: any; el: HTMLElement }) {
        const clientId = createSecureRuntimeId("collection-output");
        const manager = model.widget_manager;
        if (!manager?.get_model || !manager?.create_view) throw new Error("This notebook cannot present collection views.");
        el.dataset.molsysviewerCollection = String(model.get("collection_id"));
        const navigation = document.createElement("div");
        navigation.setAttribute("role", "tablist");
        navigation.style.cssText = "display:flex;flex-wrap:wrap;gap:4px;margin-bottom:4px";
        const viewport = document.createElement("div");
        viewport.style.position = "relative";
        const status = document.createElement("span");
        status.setAttribute("role", "status");
        const retry = document.createElement("button");
        retry.textContent = "Retry";
        retry.hidden = true;
        el.append(navigation, viewport, status, retry);

        let current: Surface | undefined, pending: Switch | undefined, disposed = false;
        const state = (): CollectionState => model.get("state");
        const send = (type: string, content = {}) => model.send({ type, client_id: clientId, ...content });

        function retireSwitch() {
            if (!pending) return;
            const operation = pending;
            pending = undefined;
            clearTimeout(operation.timer);
            operation.abort.abort();
            if (operation.surface && operation.surface !== current) operation.surface.dispose();
            else if (!operation.surface) operation.host?.remove();
        }

        function refreshTabs() {
            const { tabs, title } = state();
            navigation.setAttribute("aria-label", title);
            const buttons = tabs.map((tab, index) => {
                const button = document.createElement("button");
                button.type = "button";
                button.setAttribute("role", "tab");
                button.dataset.viewId = tab.id;
                const duplicate = tabs.some(other => other.id !== tab.id && other.title === tab.title);
                button.textContent = duplicate ? `${tab.title} (${index + 1})` : tab.title;
                button.setAttribute("aria-selected", String(current?.target.id === tab.id));
                button.disabled = !current;
                button.onclick = () => {
                    if (!current) return;
                    send("select", { view_id: tab.id, mount_id: current.canvas.id, ticket: createSecureRuntimeId("tab") });
                };
                return button;
            });
            navigation.replaceChildren(...(buttons.length > 1 ? buttons : []));
            navigation.style.display = buttons.length > 1 ? "flex" : "none";
        }

        function install(operation: Switch, generation: number) {
            if (pending !== operation || !operation.surface || state().active.id !== operation.target.id) return;
            const previous = current;
            current = operation.surface;
            current.host.style.cssText = "";
            current.host.inert = false;
            current.host.removeAttribute("aria-hidden");
            viewport.dataset.activeViewId = current.target.id;
            if (previous && previous !== current) previous.dispose();
            retireSwitch();
            status.textContent = "";
            retry.hidden = true;
            refreshTabs();
            send("mounted", { view_id: current.target.id, mount_id: current.canvas.id, ticket: operation.ticket, generation });
        }

        async function prepare(target: Target, ticket: string, explicit: boolean) {
            retireSwitch();
            const abort = new AbortController();
            const timer = setTimeout(() => abort.abort(new Error("The view did not finish drawing.")), 30000);
            const operation = pending = { target, ticket, explicit, abort, timer } as Switch;
            let host: HTMLElement | undefined;
            try {
                if (current?.target.id === target.id) {
                    operation.surface = current;
                } else {
                    host = document.createElement("div");
                    operation.host = host;
                    host.dataset.molsysviewerCollectionCanvas = target.id;
                    host.inert = true;
                    host.setAttribute("aria-hidden", "true");
                    // The candidate must draw at the real width while it waits for commitment.
                    host.style.cssText = "position:absolute;inset:0 auto auto 0;width:100%;opacity:0;pointer-events:none";
                    viewport.append(host);
                    const sourceModel = await manager.get_model(target.model_id);
                    abort.signal.throwIfAborted();
                    const child = await mountPresentation({ model: sourceModel, el: host }, clientId + ":" + ticket);
                    const dispose = () => { child.dispose(); host!.remove(); };
                    try {
                        const canvas = await findCanvas(child.source, abort.signal);
                        child.source.style.width = "100%";
                        const height = model.get("viewport_height");
                        if (height) child.source.style.height = height;
                        operation.surface = { target, canvas, dispose, host };
                    } catch (error) {
                        dispose();
                        throw error;
                    }
                }
                abort.signal.throwIfAborted();
                const canvas = operation.surface.canvas;
                const generation = state().generation;
                const identity = { view_id: target.id, mount_id: canvas.id, ticket, generation };
                const frame = await canvas.draw(ticket, abort.signal, () => send("bind", identity));
                if (pending !== operation || disposed) return;
                if (explicit) send("drawn", { ...identity, structure_index: frame });
                else install(operation, generation);
            } catch (error) {
                if (pending !== operation || disposed) return;
                const mountId = operation.surface?.canvas.id ?? "unbound";
                retireSwitch();
                host?.remove();
                status.textContent = "Could not display this view.";
                retry.hidden = explicit || !!current && current.target.id === state().active.id;
                if (explicit) send("failed", { view_id: target.id, mount_id: mountId, ticket });
                else if (!current) send("unmounted");
                // A follower's old canvas cannot accept edits to the retired target.
                if (!explicit && current) current.host.inert = true;
            }
        }

        function synchronize() {
            if (disposed) return;
            refreshTabs();
            const active = state().active;
            if (pending?.target.id === active.id) return;
            if (!current || current.target.id !== active.id) {
                void prepare(active, createSecureRuntimeId("follow"), false);
            }
        }

        function message(value: any) {
            if (disposed || value?.client_id !== clientId) return;
            if (value.type === "prepare") void prepare({ id: value.id, model_id: value.model_id }, value.ticket, true);
            if (value.type === "abort" && pending?.ticket === value.ticket) {
                retireSwitch();
                synchronize();
            }
            if (value.type === "commit" && pending && pending.ticket === value.ticket) install(pending, value.generation);
            if (value.type === "failed") status.textContent = "Could not switch views.";
        }
        retry.onclick = () => { send("mounting"); synchronize(); };
        model.on("change:state", synchronize);
        model.on("msg:custom", message);
        send("mounting");
        synchronize();
        return () => {
            disposed = true;
            model.off("change:state", synchronize);
            model.off("msg:custom", message);
            retireSwitch();
            current?.dispose();
            send("unmounted");
            el.replaceChildren();
        };
    },
};
