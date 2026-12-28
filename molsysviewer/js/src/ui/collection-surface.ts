import { createSecureRuntimeId } from "../messages/popup-channel";
import { mountPresentation, waitForPresentation } from "./presentation-surface";
import { createTabActions, markProjectTab } from "./collection-tab-actions";
import type { CollectionDraw } from "../messages/runtime-router";
import type { PopupHostManager } from "../managers/popup-host";
import type { PopupMode, PopupPolicy, PopupTarget } from "../messages/popup-channel";

type CanvasBinding = {
    id: string;
    popups: PopupHostManager;
    draw(request: CollectionDraw, signal: AbortSignal, bind: () => void): Promise<number>;
};
export const collectionCanvases = new WeakMap<HTMLElement, CanvasBinding>();

type Target = { id: string; model_id: string };
type CollectionState = {
    title: string;
    revision: number;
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
        const collectionId = String(model.get("collection_id"));
        const manager = model.widget_manager;
        if (!manager?.get_model || !manager?.create_view) throw new Error("This notebook cannot present collection views.");
        el.dataset.molsysviewerCollection = collectionId;
        const navigation = document.createElement("div");
        navigation.setAttribute("role", "tablist");
        const viewport = document.createElement("div");
        viewport.style.position = "relative";
        viewport.id = clientId + "-panel";
        const status = document.createElement("span");
        status.setAttribute("role", "status");
        const retry = document.createElement("button");
        retry.textContent = "Retry";
        retry.hidden = true;

        let current: Surface | undefined, pending: Switch | undefined, disposed = false;
        const parked = new Map<string, Surface>();
        const windows = new Map<PopupMode, { surface: Surface; policy: PopupPolicy; win: Window }>();
        const state = (): CollectionState => model.get("state");
        const send = (type: string, content = {}) =>
            model.send({ type, collection_id: collectionId, client_id: clientId, ...content });
        const actions = createTabActions(navigation, state, (action, id, revision, fields) => {
            if (disposed || !current || pending || current.target.id !== state().active.id || revision !== state().revision) return;
            status.textContent = "";
            send("edit_tab", { action, view_id: id, mount_id: current.canvas.id, revision,
                generation: state().generation, ticket: createSecureRuntimeId("edit"), ...fields });
        });
        el.append(actions.bar, viewport, status, retry);
        let renameAfterDraw: string | undefined;

        function select(id: string) {
            if (!current || disposed) return;
            if (current.target.id === id && !pending) return;
            send("select", { view_id: id, mount_id: current.canvas.id,
                generation: state().generation, ticket: createSecureRuntimeId("tab") });
        }

        function park(surface: Surface) {
            if ([...windows.values()].some(slot => slot.surface === surface)) {
                surface.host.inert = true;
                surface.host.style.cssText = "position:absolute;inset:0 auto auto 0;width:100%;opacity:0;pointer-events:none";
                surface.host.setAttribute("aria-hidden", "true");
                parked.set(surface.target.id, surface);
            } else {
                parked.delete(surface.target.id);
                surface.dispose();
            }
        }

        function retarget(mode: PopupMode) {
            const slot = windows.get(mode);
            if (!slot || !current || slot.policy !== "follow" || slot.surface === current) return;
            const previous = slot.surface;
            const win = previous.canvas.popups.releaseWindow(mode);
            if (!win) return;
            slot.surface = current;
            void current.canvas.popups.open(mode, win, { restoreHostPanel: false });
            if (parked.has(previous.target.id)) park(previous);
        }

        function connectPopups(surface: Surface) {
            const popups = surface.canvas.popups;
            popups.collectionTarget = (mode, win) => {
                const previous = windows.get(mode);
                if (previous && previous.win !== win) previous.surface.canvas.popups.close(mode);
                const slot = previous?.win === win ? previous : { surface, policy: "pin" as PopupPolicy, win };
                windows.set(mode, slot);
                reportPins();
                const title = (id: string) => buttons.get(id)?.textContent ?? "";
                const target = (): PopupTarget => ({
                    collection: state().title, title: title(surface.target.id), active: title(state().active.id),
                    policy: slot.policy, canFollow: !!current && !disposed,
                    select(policy) {
                        if (windows.get(mode) !== slot || slot.surface !== surface || disposed) return;
                        slot.policy = policy;
                        reportPins();
                        retarget(mode);
                        refreshPopups();
                    },
                    show: () => select(surface.target.id),
                });
                return target;
            };
            popups.collectionClosed = mode => {
                if (windows.get(mode)?.surface !== surface) return;
                windows.delete(mode);
                reportPins();
                if (!disposed && parked.has(surface.target.id)) park(surface);
            };
        }

        function reportPins() {
            if (disposed) return;
            const pins: Partial<Record<PopupMode, string>> = {};
            for (const [mode, slot] of windows) {
                if (slot.policy === "pin") pins[mode] = slot.surface.target.id;
            }
            send("pinned", { windows: pins });
        }

        function refreshPopups() {
            for (const { win } of windows.values()) {
                if (!win.closed) (win as any).molsysviewer_refresh_target?.();
            }
        }

        function retireSwitch() {
            if (!pending) return;
            const operation = pending;
            pending = undefined;
            clearTimeout(operation.timer);
            operation.abort.abort();
            if (operation.surface && operation.surface !== current) park(operation.surface);
            else if (!operation.surface) operation.host?.remove();
        }

        const buttons = new Map<string, HTMLButtonElement>();
        function indicate() {
            const changes = model.get("project_status") ?? {};
            actions.indicate(changes);
            const categories = new Map<string, string[]>();
            for (const item of changes.views ?? []) categories.set(item.id, item.changes);
            for (const [id, button] of buttons) markProjectTab(button, categories.get(id));
        }
        function focusTab(button: HTMLButtonElement) {
            for (const item of buttons.values()) item.tabIndex = item === button ? 0 : -1;
            button.focus({ preventScroll: true });
            button.scrollIntoView({ block: "nearest", inline: "nearest" });
        }

        navigation.onkeydown = event => {
            if (event.altKey || event.ctrlKey || event.metaKey || !current) return;
            const tabs = Array.from(navigation.querySelectorAll("button"));
            const index = tabs.findIndex(tab => tab === event.target);
            if (index < 0) return;
            const last = tabs.length - 1;
            const id = tabs[index].dataset.viewId!;
            if (event.key === "F2" || event.key === "Delete"
                || (event.shiftKey && (event.key === "ArrowLeft" || event.key === "ArrowRight"))) {
                event.preventDefault();
                event.stopPropagation();
                if (event.repeat || pending) return;
                if (event.key === "F2") actions.open(id, "rename");
                else if (event.key === "Delete") actions.open(id, "close");
                else actions.shift(id, event.key === "ArrowLeft" ? "left" : "right");
                return;
            }
            let next: number;
            switch (event.key) {
                case "ArrowRight": next = index === last ? 0 : index + 1; break;
                case "ArrowLeft": next = index === 0 ? last : index - 1; break;
                case "Home": next = 0; break;
                case "End": next = last; break;
                case "Enter":
                case " ":
                    event.preventDefault();
                    event.stopPropagation();
                    if (!event.repeat) tabs[index].click();
                    return;
                default: return;
            }
            event.preventDefault();
            event.stopPropagation();
            focusTab(tabs[next]);
        };
        navigation.addEventListener("focusout", event => {
            if (event.relatedTarget instanceof Node && navigation.contains(event.relatedTarget)) return;
            for (const [id, button] of buttons) button.tabIndex = id === current?.target.id ? 0 : -1;
        });

        function refreshTabs() {
            const { tabs, title } = state();
            actions.update(!pending && current?.target.id === state().active.id);
            navigation.setAttribute("aria-label", title);
            const focused = navigation.contains(document.activeElement) ? document.activeElement : null;
            const present = new Set(tabs.map(tab => tab.id));
            // A detached view can stay alive in Python, but its pins belong to this output.
            for (const [mode, slot] of windows) {
                if (slot.policy === "pin" && !present.has(slot.surface.target.id)) {
                    slot.surface.canvas.popups.close(mode);
                }
            }
            for (const [id, button] of buttons) {
                if (present.has(id)) continue;
                button.remove();
                buttons.delete(id);
            }
            for (const [index, tab] of tabs.entries()) {
                let button = buttons.get(tab.id);
                if (!button) {
                    button = document.createElement("button");
                    buttons.set(tab.id, button);
                    button.type = "button";
                    button.id = clientId + "-" + tab.id;
                    button.setAttribute("role", "tab");
                    button.setAttribute("aria-controls", viewport.id);
                    button.dataset.viewId = tab.id;
                    button.style.cssText = "flex:none;white-space:nowrap;cursor:pointer";
                    button.setAttribute("aria-keyshortcuts", "F2 Delete Shift+ArrowLeft Shift+ArrowRight");
                    button.onclick = event => { if (event.detail < 2) select(tab.id); };
                    button.ondblclick = () => {
                        if (current?.target.id === tab.id) actions.open(tab.id, "rename");
                        else renameAfterDraw = tab.id;
                    };
                }
                if (navigation.children[index] !== button) navigation.insertBefore(button, navigation.children[index] ?? null);
                const duplicate = tabs.some(other => other.id !== tab.id && other.title === tab.title);
                const label = duplicate ? `${tab.title} (${index + 1})` : tab.title;
                if (button.textContent !== label) button.textContent = label;
                const active = current?.target.id === tab.id;
                button.setAttribute("aria-selected", String(active));
                button.style.borderBottom = active ? "3px solid currentColor" : "3px solid transparent";
                button.disabled = !current;
                button.tabIndex = (focused?.isConnected ? focused === button : active) ? 0 : -1;
            }
            navigation.style.display = buttons.size > 1 ? "flex" : "none";
            indicate();
            const selected = current && buttons.get(current.target.id);
            if (tabs.length > 1 && selected) {
                viewport.setAttribute("role", "tabpanel");
                viewport.setAttribute("aria-labelledby", selected.id);
                if (focused && !focused.isConnected) focusTab(selected);
                else if (focused instanceof HTMLButtonElement && document.activeElement !== focused) focusTab(focused);
            } else {
                viewport.removeAttribute("role");
                viewport.removeAttribute("aria-labelledby");
            }
        }

        function install(operation: Switch, generation: number) {
            if (pending !== operation || !operation.surface || state().active.id !== operation.target.id
                || state().generation !== generation) return;
            const previous = current;
            current = operation.surface;
            current.host.style.cssText = "";
            current.host.inert = false;
            current.host.removeAttribute("aria-hidden");
            viewport.dataset.activeViewId = current.target.id;
            parked.delete(current.target.id);
            if (previous && previous !== current) park(previous);
            retireSwitch();
            status.textContent = "";
            retry.hidden = true;
            refreshTabs();
            if (renameAfterDraw === current.target.id) actions.open(current.target.id, "rename");
            renameAfterDraw = undefined;
            for (const mode of windows.keys()) retarget(mode);
            refreshPopups();
            send("mounted", { view_id: current.target.id, mount_id: current.canvas.id, ticket: operation.ticket, generation });
        }

        async function prepare(target: Target, ticket: string, explicit: boolean) {
            retireSwitch();
            const abort = new AbortController();
            const timer = setTimeout(() => abort.abort(new Error("The view did not finish drawing.")), 30000);
            const operation = pending = { target, ticket, explicit, abort, timer } as Switch;
            actions.update(false);
            let host: HTMLElement | undefined;
            try {
                const retained = parked.get(target.id);
                if (current?.target.id === target.id) {
                    operation.surface = current;
                } else if (retained) {
                    operation.surface = retained;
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
                    await waitForPresentation(sourceModel, abort.signal);
                    abort.signal.throwIfAborted();
                    const child = await mountPresentation({ model: sourceModel, el: host }, clientId + ":" + ticket, () => {
                        if (disposed || !host || current?.host !== host || current.target.id !== state().active.id) return;
                        return { collection_id: collectionId, client_id: clientId,
                            generation: state().generation, mount_id: current.canvas.id };
                    });
                    const dispose = () => { child.dispose(); host!.remove(); };
                    try {
                        const canvas = await findCanvas(child.source, abort.signal);
                        child.source.style.width = "100%";
                        const height = model.get("viewport_height");
                        if (height) child.source.style.height = height;
                        operation.surface = { target, canvas, dispose, host };
                        connectPopups(operation.surface);
                    } catch (error) {
                        dispose();
                        throw error;
                    }
                }
                abort.signal.throwIfAborted();
                const canvas = operation.surface.canvas;
                const generation = state().generation;
                const identity = { view_id: target.id, mount_id: canvas.id, ticket, generation };
                const frame = await canvas.draw({ collectionId, clientId, generation, ticket },
                    abort.signal, () => send("bind", identity));
                if (pending !== operation || disposed) return;
                if (explicit) send("drawn", { ...identity, structure_index: frame });
                else install(operation, generation);
            } catch (error) {
                if (pending !== operation || disposed) return;
                renameAfterDraw = undefined;
                const mountId = operation.surface?.canvas.id ?? "unbound";
                retireSwitch();
                host?.remove();
                status.textContent = "Could not display this view.";
                actions.update(current?.target.id === state().active.id);
                retry.hidden = explicit || !!current && current.target.id === state().active.id;
                if (explicit) send("failed", { view_id: target.id, mount_id: mountId, ticket, generation: state().generation });
                else if (!current) send("unmounted");
                // A follower's old canvas cannot accept edits to the retired target.
                if (!explicit && current) current.host.inert = true;
            }
        }

        function synchronize() {
            if (disposed) return;
            refreshTabs();
            refreshPopups();
            const active = state().active;
            if (pending?.target.id === active.id) return;
            if (!current || current.target.id !== active.id) {
                void prepare(active, createSecureRuntimeId("follow"), false);
            }
        }

        function message(value: any) {
            if (disposed || value?.collection_id !== collectionId || value.client_id !== clientId) return;
            if (value.type === "collection_closed") {
                dispose();
                el.textContent = "Project closed.";
                return;
            }
            actions.receive(value);
            if (value.type === "prepare") void prepare({ id: value.id, model_id: value.model_id }, value.ticket, true);
            if (value.type === "abort" && pending?.ticket === value.ticket) {
                renameAfterDraw = undefined;
                retireSwitch();
                synchronize();
            }
            if (value.type === "commit" && pending && pending.ticket === value.ticket) install(pending, value.generation);
            if (value.type === "failed") status.textContent = "Could not switch views.";
            if (value.type === "edit_failed") status.textContent = "Could not update this tab. Check the active view and try again.";
            if (value.type === "empty_view") status.textContent = "Load a molecular system before duplicating this view.";
        }
        retry.onclick = () => { send("mounting"); synchronize(); };
        model.on("change:state", synchronize);
        model.on("change:project_status", indicate);
        model.on("msg:custom", message);
        send("mounting");
        synchronize();
        function dispose() {
            if (disposed) return;
            disposed = true;
            model.off("change:state", synchronize);
            model.off("change:project_status", indicate);
            model.off("msg:custom", message);
            actions.dispose();
            retireSwitch();
            current?.dispose();
            for (const surface of parked.values()) surface.dispose();
            parked.clear();
            windows.clear();
            send("unmounted");
            el.replaceChildren();
        }
        return dispose;
    },
};
