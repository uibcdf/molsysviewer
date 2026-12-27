import assert from "node:assert/strict";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import type { Page } from "playwright";
import { chromium } from "./e2e-browser";
import { captureCanvasPopupControllers, mountCanvasPopupFixture } from "./canvas-popup-fixture";
import { withFixtureWorkspace } from "./fixture-workspace";
import { PythonFixtureBridge } from "./python-fixture-bridge";

const dir = dirname(fileURLToPath(import.meta.url));
const family = "trajectory-comparison";

async function load(page: Page, messages: unknown[], controller = "__main") {
    await page.evaluate(async ({ messages, controller }) => {
        for (const message of messages) await (window as any)[controller].handleMessage(message, { throwOnError: true });
    }, { messages, controller });
}

async function coordinates(page: Page, side: "left" | "right") {
    return page.evaluate(side => {
        const c = (window as any).__main;
        const structure = side === "left" ? c.getStructureData() : c.comparison.structure;
        const model = structure.models[0];
        const { x, y, z } = model.atomicConformation;
        const column = model.atomicHierarchy.atomSourceIndex;
        for (let i = 0; i < column.rowCount; i++) {
            if (column.value(i) === 0) return [x[i], y[i], z[i]];
        }
        throw new Error("Missing atom 0 in comparison");
    }, side);
}

function assertPoint(actual: readonly number[], expected: readonly number[], tolerance: number) {
    assert.equal(actual.length, expected.length);
    assert.ok(actual.every((value, index) => Math.abs(value - expected[index]) < tolerance), JSON.stringify({ actual, expected }));
}

// "restored" targets the primary structure in the former reference half.
type PickTarget = "left" | "right" | "restored";

async function nativeAtomTarget(page: Page, side: PickTarget, choices?: number[]) {
    const picked = await page.waitForFunction(({ side, choices }) => {
        const w = window as any, c = w.__main;
        const pane = side === "right" ? c.comparison.pane : c.plugin.canvas3d;
        const structure = side === "right" ? c.comparison.structure : c.getStructureData();
        const rect = c.plugin.canvas3dContext.canvas.getBoundingClientRect();
        const ratio = pane.input.pixelRatio;
        for (const unit of structure.units) {
            const column = unit.model.atomicHierarchy.atomSourceIndex;
            for (const atom of unit.elements) {
                if (choices && !choices.includes(column.value(atom))) continue;
                const xyz = unit.conformation.position(atom, [0, 0, 0]);
                const pixel = pane.camera.project([0, 0, 0, 0], xyz);
                const x = pixel[0] / ratio;
                const y = rect.height - pixel[1] / ratio;
                if ((side === "left" ? x >= rect.width / 2 : x <= rect.width / 2)
                    || document.elementFromPoint(rect.left + x, rect.top + y) !== c.plugin.canvas3dContext.canvas) continue;
                const pick = pane.identify([x, y]);
                const loci = pane.getLoci(pick?.id).loci;
                if (loci.kind !== "element-loci") continue;
                const item = loci.elements[0];
                if (!item || item.unit.model !== unit.model || w.Harness.OrderedSet.size(item.indices) !== 1) continue;
                const found = item.unit.elements[w.Harness.OrderedSet.getAt(item.indices, 0)];
                if (found === atom) {
                    return { x: rect.left + x, y: rect.top + y, atom: column.value(atom), before: w.__comparisonEvents.length };
                }
            }
        }
        return false;
    }, { side, choices }, { timeout: 5000 });
    const details = await picked.jsonValue();
    await picked.dispose();
    assert.ok(details, `No atom had an unoccluded center in the ${side} viewport.`);
    return details;
}

async function pickAtom(page: Page, side: PickTarget, choices?: number[]) {
    const details = await nativeAtomTarget(page, side, choices);
    await page.mouse.click(details.x, details.y);
    const received = await page.evaluate(before => (window as any).__comparisonEvents.slice(before), details.before);
    const clicks = received.filter((event: any) => event.event === "interaction_click");
    assert.equal(clicks.length, 1, JSON.stringify({ side, details, received }));
    const [event] = clicks;
    assert.equal(event.viewport === "reference", side === "right");
    assert.equal(event.atom_index, details.atom);
    const selection = received.find((event: any) => event.event === "interaction_active_selection_changed");
    assert.equal(selection?.element_level, "atom");
    assert.deepEqual(selection.atom_indices, [details.atom]);
    if (side === "right") assert.equal(event.structure_index, 8);
    return details.atom;
}

async function checkReorderedChain(page: Page, bridge: PythonFixtureBridge) {
    const fixture = await bridge.request([], "chain-comparison");
    const chain: number[] = fixture.chain;
    assert.equal(chain.length, 1912);
    const partners = chain.filter((_, i) => i % 2 === 1).concat(chain.filter((_, i) => i % 2 === 0));
    await page.evaluate(() => (window as any).__main.setPanelMode("navigate", false));
    await load(page, [{ op: "clear_all" }, ...fixture.messages]);
    await waitForSplit(page, 0);
    const axis = await page.evaluate(partners => {
        const c = (window as any).__main;
        const primary = c.getStructureData().models[0], reference = c.comparison.structure.models[0];
        const source = primary.atomicHierarchy.atomSourceIndex, local = reference.atomicHierarchy.atomSourceIndex;
        const inverse = new Map<number, number>();
        for (let i = 0; i < source.rowCount; i++) inverse.set(source.value(i), i);
        const reordered: number[] = [];
        for (let i = 0; i < local.rowCount; i++) {
            const right = local.value(i), left = inverse.get(partners[right]);
            if (right !== i) reordered.push(right);
            for (const coord of ["x", "y", "z"]) {
                if (left === undefined || primary.atomicConformation[coord][left] !== reference.atomicConformation[coord][i]) {
                    throw new Error(`Mismatched ${coord} for reference atom ${right}`);
                }
            }
        }
        return { left: source.rowCount, right: local.rowCount, reordered };
    }, partners);
    assert.equal(axis.left, 3983);
    assert.equal(axis.right, 1912);
    assert.ok(axis.reordered.length > 0, "The fixture must exercise Mol* and source indices that differ");
    const right = await nativeAtomTarget(page, "right", axis.reordered);
    await page.mouse.click(right.x, right.y);
    await page.waitForFunction(expected => {
        const c = (window as any).__main;
        return c.currentActiveSelection?.atom_indices.length === 1 && c.currentActiveSelection.atom_indices[0] === expected;
    }, partners[right.atom], { timeout: 5000 });
    const marked = (expected: number | null) => page.waitForFunction(expected => {
        const w = window as any, pane = w.__main.comparison.pane;
        const selected: number[] = [];
        for (const obj of pane.getRenderObjects()) {
            const values = obj.values, groups = values.uGroupCount.ref.value;
            const markers = values.tMarker.ref.value.array;
            for (let i = 0; i < groups * values.instanceCount.ref.value; i++) {
                if (!(markers[i] & 2)) continue;
                const { loci } = pane.getLoci({ objectId: obj.id, groupId: i % groups, instanceId: Math.floor(i / groups) });
                const item = loci.elements[0];
                const atom = item.unit.elements[w.Harness.OrderedSet.getAt(item.indices, 0)];
                selected.push(item.unit.model.atomicHierarchy.atomSourceIndex.value(atom));
            }
        }
        return expected === null ? selected.length === 0 : selected.length === 1 && selected[0] === expected;
    }, expected, { timeout: 5000 });
    await marked(right.atom);
    const unpaired = await pickAtom(page, "left", Array.from({ length: chain[0] }, (_, i) => i));
    await marked(null);
    assert.equal(await page.evaluate(() => (window as any).__main.groupPanel.viewportPanel.pickDetail),
        `Left ${unpaired} · unmatched`);
    const left = await pickAtom(page, "left", chain);
    await marked(partners.indexOf(left));
    assert.equal(await page.evaluate(() => (window as any).__main.groupPanel.viewportPanel.pickDetail),
        `Left ${left} · Right ${partners.indexOf(left)}`);
    console.log(`[E2E TcTIM] ${axis.reordered.length} reordered, right ${right.atom} → left ${partners[right.atom]}, left ${unpaired} unmatched, left ${left} → right ${partners.indexOf(left)}`);
}

async function closeViewport(page: Page) {
    await page.evaluate(() => (window as any).__main.setPanelMode("navigate", false));
    // The DOM expands before Mol* resizes its native picking buffers.
    await page.waitForFunction(() => {
        const c = (window as any).__main, canvas = c.plugin.canvas3dContext.canvas;
        const root = document.querySelector("#root")!;
        const panes = [c.plugin.canvas3d, c.comparison.pane].filter(Boolean);
        return Math.abs(canvas.clientWidth - root.clientWidth) < 2 && panes.every(pane =>
            Math.abs(pane.camera.viewport.width / pane.input.pixelRatio - root.clientWidth / panes.length) < 2);
    });
}

async function checkIndependentSystems(page: Page, bridge: PythonFixtureBridge, workspace: string) {
    const initial = await bridge.request([], "structure-comparison");
    await load(page, [{ op: "clear_all" }]);
    await load(page, initial.initial_messages);
    await waitForSplit(page, 8);
    assertPoint(await coordinates(page, "right"), initial.coordinates[8][0], 1e-4);
    const original = await page.evaluateHandle(() => {
        const c = (window as any).__main;
        return { main: c.plugin.canvas3d, primary: c.getStructureData(), right: c.comparison.structure,
            drawn: c.comparison.pane.didDraw.value, camera: Array.from(c.plugin.canvas3d.camera.position) };
    });
    try {
        // Replace just the reference through the live Python command on the same View.
        assert.deepEqual(initial.replacement_messages.map((message: any) => message.op), ["set_trajectory_comparison"]);
        await load(page, initial.replacement_messages);
        await waitForSplit(page, 0);
        await page.waitForFunction(before => (window as any).__main.comparison.pane.didDraw.value > before.drawn,
            original, { timeout: 5000 });
        assert.deepEqual(await page.evaluate(before => {
            const c = (window as any).__main;
            return [c.plugin.canvas3d === before.main, c.getStructureData() === before.primary,
                before.right.elementCount, c.comparison.structure !== before.right,
                c.trajectory.getTrajectoryState().currentFrame];
        }, original), [true, true, 62, true, 0]);
        assertPoint((await cameraPositions(page))[0], await original.evaluate(before => before.camera as number[]), 1e-4);
    } finally { await original.dispose(); }
    assertPoint(await coordinates(page, "left"), initial.coordinates[0][0], 1e-4);
    assertPoint(await coordinates(page, "right"), initial.reference_coordinates[0], 1e-4);
    const count = await page.evaluate(() => {
        const c = (window as any).__main;
        return [c.getStructureData().elementCount, c.comparison.structure.elementCount,
            c.plugin.managers.structure.hierarchy.current.structures.length];
    });
    assert.deepEqual(count, [62, 22, 1]);
    await pickAtom(page, "left");
    const pairs: number[][] = initial.state.view.trajectory_comparison.reference.atom_pairs;
    const mapped = await nativeAtomTarget(page, "right", pairs.map(([, right]) => right));
    await page.mouse.click(mapped.x, mapped.y);
    const expected = pairs.find(([, right]) => right === mapped.atom)![0];
    await page.waitForFunction(() => (window as any).__main.groupPanel.viewportPanel.referencePick === "1 picked · 1 paired",
        undefined, { timeout: 5000 });
    const mappedEvents = await page.evaluate(before => (window as any).__comparisonEvents.slice(before), mapped.before);
    assert.deepEqual(mappedEvents.filter((event: any) => event.event === "interaction_active_selection_changed"
        || event.event === "interaction_click").map((event: any) => event.atom_indices), [[expected]]);
    await load(page, [{ op: "set_active_selection", atom_indices: [expected] }]);
    assert.equal(await page.evaluate(() => (window as any).__main.groupPanel.viewportPanel.pickDetail),
        `Right ${mapped.atom} · Left ${expected}`);
    const unmapped = await nativeAtomTarget(page, "right", initial.reference_coordinates.map((_: any, i: number) => i)
        .filter((index: number) => !pairs.some(([, right]) => right === index)));
    await page.mouse.click(unmapped.x, unmapped.y);
    await page.waitForFunction(() => (window as any).__main.groupPanel.viewportPanel.referencePick === "1 picked · 0 paired",
        undefined, { timeout: 5000 });
    const after = await page.evaluate(before => (window as any).__comparisonEvents.slice(before), unmapped.before);
    assert.ok(!after.some((event: any) => event.event === "interaction_active_selection_changed"
        || event.event === "interaction_click"));
    await page.evaluate(() => {
        const c = (window as any).__main;
        c.setPanelMode("navigate", true);
        c.groupPanel.openSection("viewport");
    });
    await page.getByText("Right · Dialanine · structure 0", { exact: true }).waitFor();
    await page.getByText("1 picked · 0 paired", { exact: true }).waitFor();
    const reopened = await bridge.request([{ reopen_comparison: resolve(workspace, "independent.msv") }], "structure-comparison");
    await load(page, reopened.initial_messages);
    await waitForSplit(page, 0);
    assert.deepEqual(reopened.state.view.trajectory_comparison, initial.state.view.trajectory_comparison);
    assertPoint(await coordinates(page, "right"), initial.reference_coordinates[0], 1e-4);
    await closeViewport(page);
    const restored = await nativeAtomTarget(page, "right", pairs.map(([, right]) => right));
    await page.mouse.click(restored.x, restored.y);
    const partner = pairs.find(([, right]) => right === restored.atom)![0];
    await page.waitForFunction(() => (window as any).__main.groupPanel.viewportPanel.pickDetail,
        undefined, { timeout: 5000 });
    assert.deepEqual(await page.evaluate(() => {
        const c = (window as any).__main;
        return [c.groupPanel.viewportPanel.pickDetail, c.currentActiveSelection?.atom_indices];
    }), [`Right ${restored.atom} · Left ${partner}`, [partner]]);
    await load(page, [{ op: "set_active_selection", atom_indices: [] }]);
    assert.equal(await page.evaluate(() => (window as any).__main.groupPanel.viewportPanel.pickDetail), "");
    console.log("[E2E independent comparison] Live reference replacement, mapped and unmatched picks, MSV recovery and shared WebGL passed");
}

async function cameraPositions(page: Page): Promise<[number[], number[]]> {
    return page.evaluate(() => {
        const c = (window as any).__main;
        return [Array.from(c.plugin.canvas3d.camera.position), Array.from(c.comparison.pane.camera.position)];
    });
}

async function rotate(page: Page, side: "left" | "right") {
    const point = await page.waitForFunction(side => {
        const canvas = document.querySelector("#root canvas");
        if (!canvas) return false;
        const rect = canvas.getBoundingClientRect();
        const x = rect.left + rect.width * (side === "left" ? 0.25 : 0.75);
        for (const ratio of [0.58, 0.45, 0.69]) {
            const y = rect.top + rect.height * ratio;
            if (document.elementFromPoint(x, y) === canvas && document.elementFromPoint(x + 45, y + 35) === canvas) return { x, y };
        }
        return false;
    }, side);
    const position = await point.jsonValue();
    await point.dispose();
    assert.ok(position);
    const { x, y } = position;
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x + 45, y + 35, { steps: 12 });
    await page.mouse.up();
}

async function waitForSplit(page: Page, frame: number) {
    await page.waitForFunction(index => {
        const c = (window as any).__main, main = c.plugin.canvas3d, right = c.comparison.pane;
        return right && c.comparison.frame === index && right.webgl === main.webgl && main.reprCount.value > 0
            && right.reprCount.value === 1 && right.didDraw.value > 0 && main.props.viewport.name === "relative-frame";
    }, frame);
}

async function checkBaseStyle(page: Page): Promise<void> {
    await load(page, [{ op: "set_whole_representation", representation: "spacefill" }]);
    const representations = () => page.evaluate(() => {
        const c = (window as any).__main;
        const primary = c.state.getComparisonStyles().map((style: any) => style.params.type.name);
        const reference = c.comparison.representations.map(({ object, params }: any) => ({
            type: params.type.name, drawn: object.data.repr.renderObjects.length > 0,
        }));
        return { primary, reference };
    });
    assert.deepEqual(await representations(), {
        primary: ["spacefill"], reference: [{ type: "spacefill", drawn: true }],
    });

    const atomIndices = await page.evaluate(() => Array.from({ length: (window as any).__main.getStructureData().elementCount }, (_, i) => i));
    await load(page, [{ op: "set_atom_colors", atom_indices: atomIndices, colors: atomIndices.map(() => 0x336699) }]);
    const colors = () => page.evaluate(() => {
        const c = (window as any).__main;
        const renderColors = (canvas: any) => {
            const object = Array.from(canvas.getRenderObjects())[0] as any;
            return Array.from(object.values.tColor.ref.value.array.slice(0, 3));
        };
        return [renderColors(c.plugin.canvas3d), renderColors(c.comparison.pane)];
    });
    assert.deepEqual(await colors(), [[0x33, 0x66, 0x99], [0x33, 0x66, 0x99]]);
    await load(page, [{ op: "clear_atom_colors" }]);
    const [primary, reference] = await colors();
    assert.deepEqual(reference, primary);
    assert.notDeepEqual(reference, [0x33, 0x66, 0x99]);
    await load(page, [{ op: "hide_whole" }]);
    assert.deepEqual(await representations(), { primary: [], reference: [] });
    await load(page, [{ op: "show_whole" }]);
    await waitForSplit(page, 8);
    assert.deepEqual(await representations(), {
        primary: ["spacefill"], reference: [{ type: "spacefill", drawn: true }],
    });
}

async function checkPopup(page: Page, workspace: string): Promise<void> {
    const widget = await page.context().newPage();
    const popupBridge = (args: string[]) => new PythonFixtureBridge(
        resolve(dir, "canvas-popup-bridge.py"), resolve(dir, "../../../.."), 90000, { args });
    const bridge = popupBridge(["--async-transport"]);
    let release: (() => Promise<void>) | undefined;
    let popup: Page | undefined;
    const errors: string[] = [];
    const onError = (error: Error) => errors.push(String(error));
    const openViewport = (endpoint: Page) => endpoint.evaluate(() => {
        const controller = (window as any).__mirrorController;
        controller.setPanelMode("navigate", true);
        controller.groupPanel.openSection("viewport");
    });
    const reference = (endpoint: Page, index: number) => endpoint.waitForFunction(index => {
        const controller = (window as any).__mirrorController;
        const pane = controller?.comparison.pane;
        return pane?.didDraw.value > 0 && controller.comparison.frame === index && pane.webgl === controller.plugin.canvas3d.webgl;
    }, index);
    try {
        widget.on("pageerror", onError);
        release = await mountCanvasPopupFixture(widget, bridge);
        await captureCanvasPopupControllers(widget);
        await openViewport(widget);
        await widget.getByRole("button", { name: "Compare frames", exact: true }).click();
        await reference(widget, 1);
        await widget.evaluate(() => (window as any).__mirrorController.setPanelMode("navigate", false));
        const opened = widget.waitForEvent("popup");
        await widget.getByTitle("Open popup", { exact: true }).click();
        popup = await opened;
        popup.on("pageerror", onError);
        await reference(popup, 1);
        await openViewport(popup);
        const right = popup.getByRole("spinbutton", { name: "Right structure" });
        await right.fill("2");
        await right.press("Tab");
        await reference(popup, 2);
        await reference(widget, 2);
        await widget.evaluate(() => (window as any).__popupWidgetModel.send({
            mirror_fixture: "reorder-frames", indices: [2, 0],
        }));
        for (const endpoint of [widget, popup]) {
            await reference(endpoint, 0);
            await endpoint.waitForFunction(() => (window as any).__mirrorController.trajectory.getTrajectoryState().currentFrame === 1);
        }
        await popup.getByRole("checkbox", { name: "Synchronize cameras" }).uncheck();
        for (const endpoint of [widget, popup]) await endpoint.waitForFunction(() => (window as any).__mirrorController.getComparisonCamera());
        const rightCamera = (endpoint: Page) => endpoint.evaluate(() => (window as any).__mirrorController.getComparisonCamera().snapshot.position);
        const widgetPosition = await rightCamera(widget);
        const popupPosition = await popup.evaluate(() => {
            const pane = (window as any).__mirrorController.comparison.pane;
            const [x, y, z] = pane.camera.position;
            const position = [x + 8, y - 5, z];
            pane.camera.setState({ position }, 0);
            pane.requestDraw();
            return position;
        });
        await popup.waitForFunction(position => (window as any).__mirrorController.getComparisonCamera()?.snapshot.position
            .every((value: number, i: number) => Math.abs(value - position[i]) < 1e-4), popupPosition);
        assertPoint(await rightCamera(widget), widgetPosition, 1e-4);
        const cameras = await popup.evaluate(() => {
            const c = (window as any).__mirrorController;
            return { primary: c.getCameraSnapshot(), reference: c.getComparisonCamera().snapshot };
        });
        assert.ok(cameras.primary.position.some((value: number, i: number) => Math.abs(value - cameras.reference.position[i]) > 1));
        await popup.evaluate(() => (window as any).__mirrorController.groupPanel.openSection("selection"));
        const picking = popup.getByRole("combobox", { name: "Canvas picking level" });
        assert.deepEqual(await picking.locator("option").allTextContents(), ["group", "atom", "chain", "entity"]);
        await picking.press("End");
        const entityPicking = (endpoint: Page) => endpoint.waitForFunction(() =>
            (window as any).__mirrorController.activeSelection.pickingLevel === "entity");
        await Promise.all([entityPicking(popup), entityPicking(widget)]);
        await popup.evaluate(() => (window as any).__mirrorController.groupPanel.openSection("export"));
        const work = popup.locator("[data-molsysviewer-work-files]");
        const path = resolve(workspace, "popup-independent-cameras.msv");
        await work.getByLabel("Work file format", { exact: true }).selectOption("session");
        await work.getByLabel("Path in Python session", { exact: true }).fill(path);
        await work.getByRole("button", { name: "Save file", exact: true }).click();
        const status = work.locator("[data-molsysviewer-work-file-status]");
        await status.filter({ hasText: /Saved experimental session/ }).or(work.getByRole("alert")).waitFor();
        assert.match(await status.innerText(), /Saved experimental session/);

        const restored = await page.context().newPage();
        const restoredBridge = popupBridge(["--session", path]);
        try {
            restored.on("pageerror", onError);
            const releaseRestored = await mountCanvasPopupFixture(restored, restoredBridge, { trajectoryLabel: "2 / 2" });
            try {
                await captureCanvasPopupControllers(restored);
                await reference(restored, 0);
                await entityPicking(restored);
                await restored.waitForFunction(expected => {
                    const c = (window as any).__mirrorController;
                    const primary = c.getCameraSnapshot(), reference = c.getComparisonCamera()?.snapshot;
                    const matches = (a: any, b: any) => a && ["position", "target", "up"].every(key =>
                        a[key].every((value: number, i: number) => Math.abs(value - b[key][i]) < 1e-4));
                    return c.trajectory.getTrajectoryState().currentFrame === 1
                        && matches(primary, expected.primary) && matches(reference, expected.reference);
                }, cameras);
                assert.deepEqual(await restored.evaluate(() => (window as any).__popupFixtureErrors), []);
            } finally { await releaseRestored(); }
        } finally {
            try { await restored.close(); } finally { await restoredBridge.close(); }
        }
        await openViewport(popup);
        await popup.getByRole("button", { name: "Close comparison", exact: true }).click();
        for (const endpoint of [widget, popup]) await endpoint.waitForFunction(() => {
            const controller = (window as any).__mirrorController;
            return !controller.comparison.pane && controller.plugin.canvas3d.props.viewport.name === "canvas";
        });
        await widget.evaluate(() => (window as any).__popupFixtureDrain());
        assert.deepEqual(await widget.evaluate(() => (window as any).__popupFixtureErrors), []);
        assert.deepEqual(errors, []);
    } finally {
        try {
            await popup?.close();
            await release?.();
            await widget.close();
        } finally { await bridge.close(); }
    }
}

async function run() {
    await withFixtureWorkspace(family, async workspace => {
        const browser = await chromium.launch();
        const bridge = new PythonFixtureBridge(resolve(dir, "studio-usability-bridge.py"), resolve(dir, "../../../.."));
        const errors: string[] = [];
        try {
            const page = await browser.newPage({ viewport: { width: 1100, height: 960 } });
            page.on("pageerror", error => errors.push(String(error)));
            await page.setContent('<div id="root" style="position:relative;width:1000px;height:750px"></div><div id="witness" style="position:relative;width:240px;height:160px"></div>');
            await page.addScriptTag({ path: resolve(dir, "harness.bundle.js") });
            await page.evaluate(async () => {
                const w = window as any;
                w.__comparisonEvents = [];
                w.__main = await w.Harness.createController("root", undefined, (event: any) => w.__comparisonEvents.push(event));
                w.__witness = await w.Harness.createController("witness");
            });
            const initial = await bridge.request([], family);
            await load(page, initial.initial_messages);
            await load(page, initial.initial_messages, "__witness");
            if (process.argv.includes("--independent-only")) {
                await checkIndependentSystems(page, bridge, workspace);
                assert.deepEqual(errors, []);
                return;
            }
            if (process.argv.includes("--chain-only")) {
                await checkReorderedChain(page, bridge);
                assert.deepEqual(errors, []);
                return;
            }
            const openViewport = () => page.evaluate(() => {
                const c = (window as any).__main;
                c.setPanelMode("navigate", true);
                c.groupPanel.openSection("viewport");
            });
            const history: any[] = [];
            const act = async (name: string, trigger: () => Promise<any>) => {
                const start = await page.evaluate(() => (window as any).__comparisonEvents.length);
                await trigger();
                const event = await page.evaluate(({ name, start }) => (window as any).__comparisonEvents.slice(start)
                    .find((event: any) => event.event === "interaction_context_action" && event.action === name), { name, start });
                assert.ok(event, `Studio did not emit ${name}`);
                history.push(event);
                const result = await bridge.request(history, family);
                await load(page, result.message_batches.at(-1));
                return result;
            };
            const setFrame = (label: string, frame: number) => async () => {
                const field = page.getByRole("spinbutton", { name: label });
                await field.fill(String(frame));
                await field.press("Tab");
            };
            const toggleSync = () => page.getByRole("checkbox", { name: "Synchronize cameras" }).click();
            await openViewport();
            await act("set_trajectory_comparison", () => page.getByRole("button", { name: "Compare frames", exact: true }).click());
            await act("set_trajectory_comparison", setFrame("Right structure", 8));
            await waitForSplit(page, 8);
            assertPoint(await coordinates(page, "left"), initial.coordinates[0][0], 1e-4);
            assertPoint(await coordinates(page, "right"), initial.coordinates[8][0], 1e-4);
            await page.locator('#root [data-molsysviewer-group-panel-tab="selection"]').click();
            const level = page.locator("#root").getByRole("combobox", { name: "Canvas picking level" });
            const selected = await act("set_picking_level", async () => { await level.focus(); await level.press("ArrowDown"); });
            assert.equal(selected.state.view.picking_level, "atom");
            await closeViewport(page);
            await pickAtom(page, "left");
            await pickAtom(page, "right");
            await openViewport();
            const navigated = await act("set_trajectory_frame", setFrame("Left structure", 3));
            assert.equal(navigated.state.view.structure_index, 3);
            assert.equal(navigated.state.view.trajectory_comparison.structure_index, 8);
            assertPoint(await coordinates(page, "left"), initial.coordinates[3][0], 1e-4);
            assertPoint(await coordinates(page, "right"), initial.coordinates[8][0], 1e-4);

            await act("set_trajectory_comparison", toggleSync);
            await closeViewport(page);
            for (const side of ["left", "right"] as const) {
                const isolated = await cameraPositions(page);
                const other = side === "left" ? 1 : 0;
                await rotate(page, side);
                await page.waitForFunction(({ side, old }) => {
                    const c = (window as any).__main;
                    const pane = side === "left" ? c.plugin.canvas3d : c.comparison.pane;
                    return pane.camera.position.some((value: number, index: number) => Math.abs(value - old[index]) > 0.05);
                }, { side, old: isolated[1 - other] });
                assertPoint((await cameraPositions(page))[other], isolated[other], 1e-5);
            }
            await openViewport();
            await act("set_trajectory_comparison", toggleSync);
            await closeViewport(page);
            for (const side of ["left", "right"] as const) {
                const before = (await cameraPositions(page))[0];
                await rotate(page, side);
                await page.waitForFunction(old => {
                    const c = (window as any).__main;
                    const primary = c.plugin.canvas3d.camera.position, reference = c.comparison.pane.camera.position;
                    return primary.some((value: number, index: number) => Math.abs(value - old[index]) > 0.05)
                        && primary.every((value: number, index: number) => Math.abs(value - reference[index]) < 1e-4);
                }, before);
            }
            await page.evaluate(() => { document.querySelector<HTMLElement>("#root")!.style.width = "832px"; });
            await page.waitForFunction(() => {
                const c = (window as any).__main, main = c.plugin.canvas3d, right = c.comparison.pane;
                return right.camera.viewport.x === main.camera.viewport.width && right.camera.viewport.width === main.camera.viewport.width
                    && Math.abs(main.camera.viewport.width / main.input.pixelRatio - 416) < 2;
            });
            await pickAtom(page, "left");
            await pickAtom(page, "right");

            const reopened = await bridge.request([...history, { reopen_comparison: resolve(workspace, "compare.msv") }], family);
            assert.equal(reopened.state.view.structure_index, 3);
            assert.deepEqual(reopened.state.view.trajectory_comparison, { structure_index: 8, sync_cameras: true });
            await openViewport();
            await act("set_trajectory_comparison", () => page.getByRole("button", { name: "Close comparison" }).click());
            await page.waitForFunction(() => {
                const { __main: c, __witness: witness } = window as any;
                return !c.comparison.pane && c.plugin.canvas3d.props.viewport.name === "canvas"
                    && !c.plugin.canvas3d.webgl.isContextLost && witness.plugin.canvas3d.reprCount.value > 0
                    && !witness.plugin.canvas3d.webgl.isContextLost;
            });
            await closeViewport(page);
            const draws = await page.evaluate(() => {
                const w = window as any;
                return [w.__main, w.__witness].map(c => {
                    const pane = c.plugin.canvas3d, before = pane.didDraw.value;
                    pane.requestDraw();
                    return before;
                });
            });
            await page.waitForFunction(before => {
                const w = window as any;
                return [w.__main, w.__witness].every((c, i) => c.plugin.canvas3d.didDraw.value > before[i]);
            }, draws, { timeout: 5000 });
            await pickAtom(page, "restored");
            await load(page, reopened.initial_messages);
            await waitForSplit(page, 8);
            assertPoint(await coordinates(page, "left"), initial.coordinates[3][0], 1e-4);
            assertPoint(await coordinates(page, "right"), initial.coordinates[8][0], 1e-4);
            assert.deepEqual(errors, []);
            console.log("[E2E trajectory comparison] shared WebGL, both frames and native atom picks, bidirectional cameras, resize and MSV restore passed");
            await checkBaseStyle(page);
            console.log("[E2E trajectory comparison] both panes drew the same base representation and per-atom colors");
            await checkPopup(page, workspace);
            console.log("[E2E trajectory comparison] popup saved both independent cameras and a fresh widget restored them");
            await checkIndependentSystems(page, bridge, workspace);
            await checkReorderedChain(page, bridge);
            assert.deepEqual(errors, []);
        } finally {
            try { await browser.close(); } finally { await bridge.close(); }
        }
    });
}

run().catch(error => { console.error(error); process.exit(1); });
