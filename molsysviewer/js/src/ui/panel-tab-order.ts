export function readPanelTabOrder(key: string): string[] | null {
    try {
        const value: unknown = JSON.parse(window.localStorage.getItem(key) ?? "null");
        if (Array.isArray(value) && value.every(item => typeof item === "string") &&
            new Set(value).size === value.length) return value;
    } catch {
        // Embedded and offline viewers may have no access to browser storage.
    }
    return null;
}

export function writePanelTabOrder(key: string, order: readonly string[]): void {
    try {
        window.localStorage.setItem(key, JSON.stringify(order));
    } catch {
        // The current panel still keeps its order when storage is unavailable.
    }
}

export function enablePanelTabReordering(container: HTMLElement, onReorder: () => void): void {
    let dragged: HTMLButtonElement | null = null;
    let dropTarget: HTMLButtonElement | null = null;

    const tabFor = (event: DragEvent): HTMLButtonElement | null => {
        const button = (event.target as Element | null)?.closest<HTMLButtonElement>("button[draggable=true]");
        return button?.parentElement === container ? button : null;
    };
    const dropBefore = (button: HTMLButtonElement, event: DragEvent): boolean => {
        const rect = button.getBoundingClientRect();
        return event.clientY < rect.top + rect.height / 2;
    };
    const clearMarker = () => {
        if (dropTarget) dropTarget.style.boxShadow = "";
        dropTarget = null;
    };
    const endDrag = () => {
        if (dragged) dragged.style.opacity = "";
        dragged = null;
        clearMarker();
    };

    container.addEventListener("dragstart", event => {
        const button = tabFor(event);
        if (!button || !event.dataTransfer) return;
        endDrag();
        dragged = button;
        event.dataTransfer.setData("application/x-molsysviewer-panel-tab", "move");
        event.dataTransfer.effectAllowed = "move";
        button.style.opacity = "0.4";
    });
    container.addEventListener("dragend", endDrag);
    container.addEventListener("dragover", event => {
        const button = tabFor(event);
        clearMarker();
        if (!dragged || !button || button === dragged) return;
        event.preventDefault();
        if (event.dataTransfer) event.dataTransfer.dropEffect = "move";
        dropTarget = button;
        const offset = dropBefore(button, event) ? "2px" : "-2px";
        button.style.boxShadow = `inset 0 ${offset} #6366f1`;
    });
    container.addEventListener("dragleave", event => {
        const button = tabFor(event);
        if (button === dropTarget && !button?.contains(event.relatedTarget as Node | null)) clearMarker();
    });
    container.addEventListener("drop", event => {
        const button = tabFor(event);
        const source = dragged;
        endDrag();
        if (!source || !button || source === button) return;
        event.preventDefault();
        const focused = source.ownerDocument.activeElement === source;
        container.insertBefore(source, dropBefore(button, event) ? button : button.nextSibling);
        if (focused) source.focus();
        onReorder();
    });
}
