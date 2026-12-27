import assert from "node:assert";
import test from "node:test";

import { MolSysViewerController } from "../../src/managers/viewer-controller";
import { PointPlacementOverlay } from "../../src/ui/point-placement";

class FakeElement {
    public readonly style: Record<string, string> = {};
    public readonly children: FakeElement[] = [];
    public textContent = "";
    public parentElement: FakeElement | null = null;
    public readonly attributes: Record<string, string> = {};
    private content = "";

    get innerHTML() { return this.content; }
    set innerHTML(value: string) {
        this.content = value;
        for (const child of this.children) child.parentElement = null;
        this.children.length = 0;
    }

    setAttribute(name: string, value: string) {
        this.attributes[name] = value;
    }

    appendChild(child: FakeElement) {
        child.parentElement = this;
        this.children.push(child);
        return child;
    }

    remove() {
        if (!this.parentElement) return;
        const index = this.parentElement.children.indexOf(this);
        if (index >= 0) this.parentElement.children.splice(index, 1);
        this.parentElement = null;
    }
}

function installFakeDom() {
    const previousDocument = (globalThis as any).document;
    const previousBlob = (globalThis as any).Blob;
    const previousCreateObjectURL = URL.createObjectURL;
    const previousRevokeObjectURL = URL.revokeObjectURL;
    let source = "";

    (globalThis as any).document = {
        createElement: () => new FakeElement(),
    };
    (globalThis as any).Blob = class FakeBlob {
        constructor(parts: any[]) {
            source = parts.join("");
        }
    };
    URL.createObjectURL = (() => `data:text/javascript,${encodeURIComponent(source)}`) as any;
    URL.revokeObjectURL = (() => {}) as any;

    return () => {
        (globalThis as any).document = previousDocument;
        (globalThis as any).Blob = previousBlob;
        URL.createObjectURL = previousCreateObjectURL;
        URL.revokeObjectURL = previousRevokeObjectURL;
    };
}

function selectWidgetPanel(controller: any, addon: string, panel: string) {
    controller.currentWorkspace = addon;
    controller.currentWorkspacePanelByWorkspace = new Map([[addon, panel]]);
    controller.addonPanels = [{ workspaceId: addon, addon, id: panel, widget_class: "fixture.Panel" }];
}

for (const [from, panel] of [["core", "main"], ["core", "second"], ["core", "unknown"], ["probe", "second"], ["probe", "main"]]) {
    test(`explicit workspace panel navigation from ${from} to probe/${panel}`, async () => {
        const controller: any = Object.create(MolSysViewerController.prototype);
        const events: any[] = [];
        selectWidgetPanel(controller, "probe", "main");
        controller.currentWorkspace = from;
        if (from === "core") {
            controller.currentWorkspacePanelByWorkspace.clear();
        } else {
            controller.activePanelWidgetKey = "probe:main";
            controller.activePanelMountId = "previous";
        }
        controller.addonWorkspaces = [{ id: "probe", entryPanel: "main" }];
        controller.addonPanels.push({ workspaceId: "probe", addon: "probe", id: "second", widget_class: "fixture.Panel" });
        controller.addonListeners = new Map();
        controller.addonsPanel = { unmountAddonWidgetOnly() {} };
        controller.getWorkspaceOptions = () => [{ id: "core" }, { id: "probe" }];
        controller.notify = (event: any) => events.push(event);
        for (const name of ["applyWorkbenchMessage", "refreshNavigatePanel", "refreshAddonsPanel",
            "refreshPanelWorkspaceChrome", "syncStripOverlaysForMessage", "showToast", "setPanelMode", "emitPanelModeState"]) {
            controller[name] = () => {};
        }
        await controller.handleMessage({ op: "set_workspace_panel", workspace: "probe", panel });
        const expected = panel === "unknown" ? "main" : panel;
        assert.strictEqual(controller.currentWorkspacePanelByWorkspace.get("probe"), expected);
        const navigate = { event: "panel_navigate", addon: "probe", panel: expected };
        if (from === "core") {
            assert.deepStrictEqual(events, [navigate]);
        } else if (panel === "main") {
            assert.deepStrictEqual(events, []);
        } else {
            assert.deepStrictEqual(events, [
                { event: "panel_unmount", addon: "probe", panel: "main", mount_id: "previous" },
                navigate,
            ]);
        }
    });
}

test("managed synchronization emits immutable bounded addon metadata", async () => {
    const controller: any = Object.create(MolSysViewerController.prototype);
    const events: any[] = [];
    const playback: any[] = [];
    controller.addonListeners = new Map();
    controller.pointPlacement = new PointPlacementOverlay(controller.host, () => {}, () => {});
    controller.systemSyncOverlay = { setState() {} };
    controller.trajectory = { async setTrajectoryPlayback(value: any) { playback.push(value); } };
    controller.applyWorkbenchMessage = () => {};
    controller.refreshNavigatePanel = () => {};
    controller.refreshAddonsPanel = () => {};
    controller.syncStripOverlaysForMessage = () => {};
    controller.registerAddonListener("consumer", "system-sync-changed", (value: any) => events.push(value));
    await controller.handleMessage({
        op: "set_system_sync_state", state: "pending", target_revision: 2,
        integration_revision: 1, pending_operations: 1, coordinates: [99],
    } as any);
    assert.deepStrictEqual(events, [{
        state: "pending", operation_id: null, target_revision: 2,
        integration_revision: 1, pending_operations: 1, reason: null,
    }]);
    assert.ok(Object.isFrozen(events[0]));
    assert.strictEqual(playback.length, 1);
    await controller.handleMessage({ op: "set_system_sync_state", state: "synchronized", target_revision: 2 } as any);
    assert.strictEqual(events.at(-1).state, "synchronized");
    assert.strictEqual(playback.length, 1);
});

test("addon CSS survives render content replacement", async () => {
    const restore = installFakeDom();
    const controller: any = Object.create(MolSysViewerController.prototype);
    let mounted: FakeElement | undefined;
    try {
        selectWidgetPanel(controller, "css-probe", "main");
        controller.model = undefined;
        controller.activePanelMsgListeners = [];
        controller.activePanelCleanup = null;
        controller.activePanelWidgetKey = null;
        controller.addonListeners = new Map();
        controller.applyWorkbenchMessage = () => {};
        controller.refreshNavigatePanel = () => {};
        controller.refreshAddonsPanel = () => {};
        controller.syncStripOverlaysForMessage = () => {};
        controller.addonsPanel = {
            mountAddonWidget(el: FakeElement) { mounted = el; },
            unmountAddonWidget() {}, unmountAddonWidgetOnly() {},
        };
        const css = ".probe { display: flex; }";
        await controller.handleMessage({
            op: "mount_addon_panel", addon: "css-probe", panel: "main", css,
            esm: `export function render({ el }) { el.innerHTML = "<section>initial</section>"; globalThis.__cssRenderElement = el; }`,
        });
        assert.ok(mounted?.children.some(child => child.textContent === css));
        (globalThis as any).__cssRenderElement.innerHTML = "<section>next state</section>";
        assert.ok(mounted?.children.some(child => child.textContent === css));
    } finally {
        controller.cleanupActivePanelWidget();
        delete (globalThis as any).__cssRenderElement;
        restore();
    }
});

test("paused panel transport admits only declared readers and restores its mounted surface", async () => {
    const restore = installFakeDom();
    const controller: any = Object.create(MolSysViewerController.prototype);
    const events: any[] = [], readers: any[] = [];
    try {
        selectWidgetPanel(controller, "reader", "report");
        controller.activePanelMsgListeners = [];
        controller.addonListeners = new Map();
        controller.notify = (event: any) => events.push(event);
        controller.applyWorkbenchMessage = () => {};
        controller.refreshNavigatePanel = () => {};
        controller.refreshAddonsPanel = () => {};
        controller.syncStripOverlaysForMessage = () => {};
        controller.systemSyncOverlay = { setReader: (reader: any) => readers.push(reader) };
        controller.addonsPanel = { mountAddonWidget() {}, unmountAddonWidget() {}, unmountAddonWidgetOnly() {} };
        await controller.handleMessage({
            op: "mount_addon_panel", addon: "reader", panel: "report", read_only_actions: ["inspect"],
            esm: `export function render({model}) { globalThis.__receivingReaderModel = model; }`,
        });
        const model = (globalThis as any).__receivingReaderModel;
        assert.ok(readers.at(-1));
        for (const state of ["pending", "sync_failed"]) {
            events.length = 0;
            controller.systemSyncState = state;
            model.send({ type: "action", id: "inspect", payload: {} });
            model.send({ type: "action", id: "edit", payload: {} });
            model.send({ type: "action", id: "inspect", payload: [] });
            model.send({ type: "query", id: "inspect", payload: {} });
            model.set("draft", "must not mutate shared state");
            await assert.rejects(model.present_view("result", "window"), /Update the view/);
            assert.deepStrictEqual(events.map(event => event.content?.id), ["inspect"]);
            assert.strictEqual(model.get("draft"), undefined);
        }
        for (const state of ["editing", "syncing", "uncertain", "closed"]) {
            controller.systemSyncState = state;
            events.length = 0;
            model.send({ type: "action", id: "inspect", payload: {} });
            assert.deepStrictEqual(events, []);
        }
        controller.systemSyncState = "synchronized";
        model.send({ type: "query", id: "viewer.context" });
        assert.strictEqual(events.at(-1).content.type, "query");
        controller.cleanupActivePanelWidget();
        assert.strictEqual(readers.at(-1), null);
    } finally {
        controller.cleanupActivePanelWidget();
        delete (globalThis as any).__receivingReaderModel;
        restore();
    }
});

test("addon panel render cleanup runs before widget host unmount", async () => {
    const restore = installFakeDom();
    try {
        const events: string[] = [];
        const controller: any = Object.create(MolSysViewerController.prototype);
        selectWidgetPanel(controller, "topomt", "main");
        controller.model = undefined;
        controller.activePanelMsgListeners = [];
        controller.activePanelCleanup = null;
        controller.activePanelWidgetKey = null;
        controller.addonListeners = new Map();
        controller.notify = undefined;
        controller.applyWorkbenchMessage = () => {};
        controller.refreshNavigatePanel = () => {};
        controller.refreshAddonsPanel = () => {};
        controller.syncStripOverlaysForMessage = () => {};
        controller.addonsPanel = {
            mountAddonWidget(_el: HTMLElement) {
                events.push("mount");
            },
            unmountAddonWidget() {
                events.push("unmount");
            },
            unmountAddonWidgetOnly() {
                events.push("unmount_only");
            },
        };

        const reply = {
            op: "mount_addon_panel",
            addon: "topomt",
            panel: "main",
            esm: `export function render({ el }) { el.textContent = "mounted"; return () => { globalThis.__msvAddonCleanupEvents.push("cleanup"); }; }`,
        } as const;
        await controller.handleMessage(reply);

        assert.strictEqual(events.at(-1), "mount");
        events.length = 0;
        (globalThis as any).__msvAddonCleanupEvents = events;
        controller.cleanupActivePanelWidget();
        assert.deepStrictEqual(events, ["cleanup", "unmount"]);
        // The Qt queue may still deliver a reply after the workspace was left.
        controller.currentWorkspace = "core";
        await controller.handleMessage(reply);
        assert.deepStrictEqual(events, ["cleanup", "unmount"]);
    } finally {
        delete (globalThis as any).__msvAddonCleanupEvents;
        restore();
    }
});


test("backend error ack shows a frontend toast", async () => {
    const restore = installFakeDom();
    try {
        const controller: any = Object.create(MolSysViewerController.prototype);
        const host = new FakeElement();
        controller.host = host;
        controller.applyWorkbenchMessage = () => {};
        controller.refreshNavigatePanel = () => {};
        controller.refreshAddonsPanel = () => {};
        controller.syncStripOverlaysForMessage = () => {};

        await controller.handleMessage({
            op: "backend_error_occurred",
            error_type: "ValueError",
            error_message: "No region found with tag 'missing'.",
        });

        assert.strictEqual(host.children.length, 1);
        assert.strictEqual(host.children[0].attributes["data-molsysviewer-toast"], "true");
        assert.strictEqual(host.children[0].textContent, "ValueError: No region found with tag 'missing'.");
    } finally {
        restore();
    }
});

// These normalization/selection methods need no DOM or molecular substitute.
// The browser receiver separately exercises the registered provider and clicks.
test("addon navigation honors declared order and entry without resetting a valid choice", () => {
    const controller: any = Object.create(MolSysViewerController.prototype);
    const workspace_specs = [
        { addon: "z", id: "z", title: "First", order: -1, entry_panel: "system" },
        { addon: "a", id: "a", title: "Second", order: 10 },
    ];
    controller.addonWorkspaces = controller.buildAddonWorkspaceSummary({ workspace_specs });
    assert.deepStrictEqual(controller.addonWorkspaces.map((w: any) => w.id), ["z", "a"]);
    controller.addonPanels = controller.buildAddonPanelSummary({workspace_specs, panel_specs: [
        {addon: "z", id: "geometry", title: "Geometry", order: 0},
        {addon: "z", id: "system", title: "System", order: 10},
        {addon: "z", id: "last", title: "Last", order: 20},
    ]});
    assert.deepStrictEqual(controller.getWorkspacePanels("z").map((p: any) => p.id), ["geometry", "system", "last"]);
    controller.currentWorkspacePanelByWorkspace = new Map();
    assert.strictEqual(controller.ensureWorkspacePanelSelection("z"), "system");
    controller.currentWorkspacePanelByWorkspace.set("z", "geometry");
    assert.strictEqual(controller.ensureWorkspacePanelSelection("z"), "geometry");
    controller.currentWorkspacePanelByWorkspace.set("z", "retired");
    controller.addonWorkspaces[0].entryPanel = "missing";
    assert.strictEqual(controller.ensureWorkspacePanelSelection("z"), "geometry");
    assert.strictEqual(controller.ensureWorkspacePanelSelection("unknown"), null);
    const fallback = controller.buildAddonPanelSummary({workspace_specs, panel_specs: [
        {addon:"z",id:"z",title:"Z",order:NaN},
        {addon:"z",id:"a",title:"A"},
    ]});
    assert.deepStrictEqual(fallback.map((p: any) => p.id), ["a","z"]);
});
