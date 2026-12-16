import { groupRange, type GroupSelectionItem, type SelectionModifiers } from "../managers/active-selection";

/** Keep the entire gesture local. Only a valid release emits a selection. */
export class GroupStripDrag {
    private cancelGesture?: () => void;
    private suppressClickOn?: HTMLButtonElement;

    constructor(
        private readonly row: HTMLElement,
        private readonly buttons: Map<GroupSelectionItem, HTMLButtonElement>,
        private readonly commit: (item: GroupSelectionItem, modifiers: SelectionModifiers) => void,
    ) {
        row.addEventListener("click", event => {
            if (!this.suppressClickOn?.contains(event.target as Node)) return;
            this.suppressClickOn = undefined;
            if (event.detail) {
                event.preventDefault();
                event.stopImmediatePropagation();
            }
        }, true);
    }

    cancel(): void {
        this.cancelGesture?.();
        this.suppressClickOn = undefined;
    }

    start(down: PointerEvent, button: HTMLButtonElement, start: GroupSelectionItem, groups: GroupSelectionItem[]): void {
        if (down.button !== 0 || !down.isPrimary || down.pointerType === "touch" ||
            (down.target as Element).closest("[data-molsysviewer-group-label]")) return;
        this.cancel();
        const doc = button.ownerDocument;
        const win = doc.defaultView!;
        const root = button.getRootNode() as Document | ShadowRoot;
        const id = down.pointerId;
        const listeners = new AbortController();
        const options = { signal: listeners.signal, capture: true };
        let preview: GroupSelectionItem[] = [];
        let target: GroupSelectionItem | undefined;
        let pointer = down;
        let animation = 0;

        const clear = () => {
            for (const item of preview) this.buttons.get(item)!.style.outline = "";
            preview = [];
        };
        const update = () => {
            const hit = root.elementFromPoint(pointer.clientX, pointer.clientY)?.closest("[data-molsysviewer-group-item]");
            const next = hit && this.row.contains(hit) ? groups.find(item => this.buttons.get(item) === hit) : undefined;
            if (target === next) return;
            clear();
            target = next;
            if (!target || target === start) return;
            const range = groupRange(groups, start, target);
            if (!range.every(item => this.buttons.has(item))) return;
            preview = range;
            for (const item of preview) this.buttons.get(item)!.style.outline = "2px solid #67e8f9";
        };
        const scroll = () => {
            animation = 0;
            const rect = this.row.getBoundingClientRect();
            const { clientX: x, clientY: y } = pointer;
            if (x < rect.left || x > rect.right || y < rect.top || y > rect.bottom) return;
            const before = this.row.scrollTop;
            this.row.scrollTop += y < rect.top + 16 ? -6 : y > rect.bottom - 16 ? 6 : 0;
            if (this.row.scrollTop !== before) {
                update();
                animation = win.requestAnimationFrame(scroll);
            }
        };
        const cancel = () => {
            this.cancelGesture = undefined;
            listeners.abort();
            button.removeAttribute("data-molsysviewer-group-drag");
            win.cancelAnimationFrame(animation);
            clear();
            if (button.hasPointerCapture(id)) button.releasePointerCapture(id);
        };
        this.cancelGesture = cancel;
        button.setPointerCapture(id);
        button.setAttribute("data-molsysviewer-group-drag", "true");
        // In a notebook, subsequent moves can target intermediate rows.
        // Follow only this pointer in its own window.
        win.addEventListener("pointermove", event => {
            if (event.pointerId !== id) return;
            pointer = event;
            if (!this.suppressClickOn && Math.hypot(event.clientX - down.clientX, event.clientY - down.clientY) < 5) return;
            this.suppressClickOn = button;
            update();
            if (!animation) animation = win.requestAnimationFrame(scroll);
        }, options);
        win.addEventListener("pointerup", event => {
            if (event.pointerId !== id) return;
            pointer = event;
            update();
            const end = preview.length > 1 ? target : undefined;
            if (end) this.suppressClickOn = button;
            cancel();
            if (end) this.commit(end, { shift: down.shiftKey, alt: false, rangeStart: start });
        }, options);
        win.addEventListener("pointercancel", event => { if (event.pointerId === id) cancel(); }, options);
        button.addEventListener("lostpointercapture", event => { if (event.pointerId === id) cancel(); }, options);
        // Moving focus from the tab to a residue also dispatches a blur
        // in capture phase. Only losing the window should cancel a gesture.
        win.addEventListener("blur", cancel, { signal: listeners.signal });
        win.addEventListener("keydown", event => {
            if (event.key !== "Escape") return;
            event.preventDefault();
            event.stopPropagation();
            this.suppressClickOn = button;
            cancel();
        }, options);
    }
}
