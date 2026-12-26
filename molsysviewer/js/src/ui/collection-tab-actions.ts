type TabAction = "new" | "duplicate" | "rename" | "left" | "right" | "close";
type Tab = { id: string; title: string };
type TabState = { revision: number; tabs: Tab[]; active: { id: string } };

/** Notebook actions are requests. Only a kernel state update changes the tabs. */
export function createTabActions(
    navigation: HTMLElement,
    state: () => TabState,
    submit: (action: TabAction, id: string, revision: number, title?: string) => void,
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
    const dismiss = () => dialog.close();
    function open(id: string, mode: "actions" | "rename" | "close") {
        const snapshot = state();
        const index = snapshot.tabs.findIndex(tab => tab.id === id);
        if (index === -1) return;
        const tab = snapshot.tabs[index];
        revision = snapshot.revision;
        const title = mode === "actions" ? "View actions" : mode === "rename" ? "Rename view" : "Close tab";
        dialog.setAttribute("aria-label", title);
        const duplicate = snapshot.tabs.some(other => other.id !== id && other.title === tab.title);
        heading.textContent = title + " · " + tab.title + (duplicate ? " (" + (index + 1) + ")" : "");
        const cancel = button("Cancel", dismiss);
        const commit = (action: TabAction, name?: string) => {
            dismiss();
            submit(action, tab.id, snapshot.revision, name);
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
        } else if (mode === "close") {
            const notice = document.createElement("span");
            notice.textContent = "This removes the tab from every display of this collection and closes its pinned " +
                "windows. Unsaved work may be lost. Python references to the view remain usable.";
            form.replaceChildren(notice, cancel, button("Close tab", () => commit("close")));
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
            form.replaceChildren(rename, copy, left, right, note, cancel);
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
    bar.append(label, navigation, add, actions, close, dialog);
    return {
        bar, open,
        shift(id: string, direction: "left" | "right") {
            submit(direction, id, state().revision);
        },
        update(ready: boolean) {
            const snapshot = state();
            if (dialog.open && revision !== snapshot.revision) dismiss();
            label.hidden = snapshot.tabs.length !== 1;
            label.textContent = label.hidden ? "" : snapshot.tabs[0].title;
            for (const control of [add, actions, close]) control.disabled = !ready;
        },
    };
}
