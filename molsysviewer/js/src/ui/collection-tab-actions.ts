import { createSecureRuntimeId } from "../messages/popup-channel";

type TabAction = "new" | "duplicate" | "rename" | "left" | "right" | "review_close" | "cancel_close" | "close";
type Tab = { id: string; title: string };
type TabState = { title: string; revision: number; tabs: Tab[]; active: { id: string } };
type ProjectStatus = { collection?: string[]; views?: Array<Tab & { changes: string[] }> };
type CloseReply = {
    type: string; ticket: string; review: string; lines: string[]; blocked: string; omissions: string; message: string;
};

export function markProjectTab(element: HTMLElement, changes?: string[]) {
    const dirty = !!changes?.length;
    element.toggleAttribute("data-unsaved", dirty);
    element.style.boxShadow = dirty ? "inset 0 3px 0 #d59014" : "";
    if (dirty) {
        const description = "Unsaved changes · " + changes!.join(", ");
        element.title = description;
        element.setAttribute("aria-description", description);
    } else {
        element.removeAttribute("title");
        element.removeAttribute("aria-description");
    }
}

/** Notebook actions are requests. Only a kernel state update changes the tabs. */
export function createTabActions(
    navigation: HTMLElement,
    state: () => TabState,
    submit: (action: TabAction, id: string, revision: number, fields?: Record<string, unknown>) => void,
) {
    const bar = document.createElement("div");
    bar.style.cssText = "display:flex;align-items:center;gap:4px;margin-bottom:4px";
    navigation.style.cssText = "display:flex;overflow-x:auto;gap:4px;padding:3px;flex:1;min-width:0";
    const label = document.createElement("span");
    label.style.cssText = "flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis";
    const dialog = document.createElement("dialog");
    dialog.style.cssText = "color:var(--jp-ui-font-color1,CanvasText);background:var(--jp-layout-color1,Canvas);" +
        "border:1px solid var(--jp-border-color2,#888);border-radius:8px;padding:16px;max-width:min(380px,90vw)";
    dialog.onkeydown = event => event.stopPropagation();
    const heading = document.createElement("strong");
    heading.style.cssText = "display:block;overflow-wrap:anywhere;margin-bottom:12px";
    const form = document.createElement("form");
    form.style.cssText = "display:flex;align-items:center;flex-wrap:wrap;justify-content:flex-end;gap:8px";
    dialog.append(heading, form);

    function button(text: string, click: () => void, name?: string) {
        const control = document.createElement("button");
        control.type = "button";
        control.textContent = text;
        control.style.cssText = "flex:none;white-space:nowrap;cursor:pointer;padding:4px 8px;border-radius:4px";
        control.onclick = click;
        if (name) {
            control.setAttribute("aria-label", name);
            control.title = name;
        }
        return control;
    }

    let revision: number | undefined;
    let review: { ticket: string; receive: (value: CloseReply) => void; cancel: () => void } | undefined;
    const dismiss = () => {
        review?.cancel();
        review = undefined;
        dialog.close();
    };
    dialog.oncancel = event => { event.preventDefault(); dismiss(); };
    function open(id: string, mode: "actions" | "rename" | "close" | "project") {
        const snapshot = state();
        const index = snapshot.tabs.findIndex(tab => tab.id === id);
        if (index === -1) return;
        const tab = snapshot.tabs[index];
        revision = snapshot.revision;
        const title = mode === "actions" ? "View actions" : mode === "rename" ? "Rename view"
            : mode === "project" ? "Close project" : "Close tab";
        dialog.setAttribute("aria-label", title);
        const duplicate = snapshot.tabs.some(other => other.id !== id && other.title === tab.title);
        heading.textContent = title + " · " + (mode === "project" ? snapshot.title :
            tab.title + (duplicate ? " (" + (index + 1) + ")" : ""));
        const cancel = button("Cancel", dismiss);
        const commit = (action: TabAction, name?: string) => {
            dismiss();
            submit(action, tab.id, snapshot.revision, { title: name });
        };
        form.onsubmit = event => event.preventDefault();
        let initial: HTMLElement = cancel;
        if (mode === "rename") {
            const input = document.createElement("input");
            input.setAttribute("aria-label", "View title");
            input.style.cssText = "width:100%;box-sizing:border-box;padding:6px";
            input.value = tab.title;
            const save = button("Rename", () => form.requestSubmit());
            input.oninput = () => { save.disabled = !input.value.trim(); };
            form.onsubmit = event => {
                event.preventDefault();
                if (input.value.trim()) commit("rename", input.value.trim());
            };
            form.replaceChildren(input, cancel, save);
            initial = input;
        } else if (mode === "close" || mode === "project") {
            const scope = mode === "project" ? "project" : "tab";
            const ticket = createSecureRuntimeId("close");
            const request = (action: TabAction, fields = {}) =>
                submit(action, id, snapshot.revision, { ticket, scope, ...fields });
            const note = document.createElement("div");
            note.style.cssText = "width:100%;overflow-wrap:anywhere;line-height:1.45";
            note.textContent = (scope === "project"
                ? "This closes all displays of this project and their companion windows."
                : "This removes the tab from every display and closes its pinned windows.") +
                " Python references to the views remain usable.";
            const result = document.createElement("div");
            result.style.cssText = "width:100%;overflow-wrap:anywhere;white-space:pre-line;max-height:28vh;overflow:auto";
            result.setAttribute("role", "status");
            result.textContent = "Checking for unsaved changes…";
            const filename = document.createElement("input");
            filename.type = "text";
            filename.value = "project.msvp";
            filename.maxLength = 160;
            filename.style.cssText = "box-sizing:border-box;width:100%;padding:6px;margin-top:4px";
            filename.setAttribute("aria-label", "New project file");
            const destination = document.createElement("label");
            destination.style.width = "100%";
            destination.append("New .msvp file in the kernel directory. Existing files are kept.", filename);
            const scopeNote = document.createElement("small");
            scopeNote.style.cssText = "width:100%;line-height:1.4";
            form.replaceChildren(note, result, cancel);
            const retry = button("Review again", () => {
                review?.cancel();
                open(id, mode);
            });
            const failed = (reason: string) => {
                result.textContent = reason;
                form.replaceChildren(note, result, cancel, retry);
                cancel.focus();
            };
            let timeout = window.setTimeout(() => failed("No reply from the kernel."), 30000);
            review = {
                ticket,
                cancel: () => { window.clearTimeout(timeout); request("cancel_close"); },
                receive(value) {
                    window.clearTimeout(timeout);
                    if (value.type === "close_failed") return failed(value.message);
                    const dirty = value.lines.length > 0;
                    result.textContent = dirty ? "Unsaved work\n" + value.lines.join("\n") : "No unsaved project changes.";
                    scopeNote.textContent = "Save includes the whole project before closing. " + value.omissions;
                    const decide = (decision: "save" | "discard") => {
                        result.textContent = decision === "save" ? "Capturing and saving the project…" : "Closing…";
                        form.replaceChildren(result, cancel);
                        cancel.focus();
                        timeout = window.setTimeout(() => {
                            request("cancel_close");
                            failed("The kernel did not confirm the operation. Check the project before retrying.");
                        }, 45000);
                        request("close", { review: value.review, decision, filename: filename.value.trim() });
                    };
                    const discard = button(dirty ? "Discard and close" : title, () => decide("discard"));
                    const save = button("Save and close", () => decide("save"));
                    if (value.blocked) {
                        result.textContent += "\n" + value.blocked;
                        save.disabled = true;
                    } else {
                        filename.oninput = () => { save.disabled = !filename.value.trim().toLowerCase().endsWith(".msvp"); };
                    }
                    form.replaceChildren(note, result, scopeNote, ...(value.blocked ? [] : [destination]), cancel, discard, save);
                    cancel.focus();
                },
            };
            request("review_close");
        } else {
            const rename = button("Rename view", () => open(id, "rename"));
            const left = button("Move left", () => commit("left"));
            const right = button("Move right", () => commit("right"));
            left.disabled = index === 0;
            right.disabled = index === snapshot.tabs.length - 1;
            const copy = button("Duplicate view", () => commit("duplicate"));
            const note = document.createElement("small");
            note.textContent = "Duplicate view copies the molecular system and compatible scene settings. " +
                "Movie recipes and add-on drafts stay with the original.";
            form.replaceChildren(rename, copy, left, right, note, button("Close project…", () => open(id, "project")), cancel);
            initial = rename;
        }
        if (!dialog.open) dialog.showModal();
        initial.focus();
        if (initial instanceof HTMLInputElement) initial.select();
    }

    const add = button("+ New view", () => submit("new", state().active.id, state().revision), "New view");
    const actions = button("⋯", () => open(state().active.id, "actions"), "View actions");
    const close = button("×", () => open(state().active.id, "close"), "Close tab");
    for (const control of [actions, close]) control.setAttribute("aria-haspopup", "dialog");
    const indicator = document.createElement("span");
    indicator.style.cssText = "color:#b97a0a;font-weight:bold;cursor:help;font-size:16px";
    indicator.setAttribute("role", "img");
    indicator.textContent = "●";
    indicator.hidden = true;
    bar.append(label, navigation, indicator, add, actions, close, dialog);
    return {
        bar, open,
        receive(value: CloseReply) {
            if (review?.ticket === value.ticket && (value.type === "close_review" || value.type === "close_failed")) {
                review?.receive(value);
            }
        },
        dispose: dismiss,
        indicate(changes: ProjectStatus) {
            const rows = changes.views ?? [];
            const summary = [...(changes.collection ?? []), ...rows.map(row => row.title + " · " + row.changes.join(", "))];
            indicator.hidden = !summary.length;
            indicator.title = "Unsaved project changes\n" + summary.join("\n");
            indicator.setAttribute("aria-label", indicator.title);
            markProjectTab(label, rows.find(row => row.id === state().active.id)?.changes);
        },
        shift(id: string, direction: "left" | "right") {
            submit(direction, id, state().revision);
        },
        update(ready: boolean) {
            const snapshot = state();
            if (dialog.open && (revision !== snapshot.revision || !ready)) dismiss();
            label.hidden = snapshot.tabs.length !== 1;
            label.textContent = label.hidden ? "" : snapshot.tabs[0].title;
            for (const control of [add, actions, close]) control.disabled = !ready;
        },
    };
}
