import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import type { BrowserContext, Frame, Page } from "playwright";
import { PythonFixtureBridge } from "./python-fixture-bridge";
import { captureCanvasPopupControllers, mountCanvasPopupFixture } from "./canvas-popup-fixture";
import { fixtureEnvironment, withFixtureWorkspace } from "./fixture-workspace";

async function clickSample(page: Page, sample: number, tag = "authority-plot") {
    const svg = page.locator(`[data-molsysviewer-datacard="${tag}"] svg:has(polyline)`);
    await svg.waitFor({ state: "visible" });
    const position = await svg.evaluate((node, sample) => {
        const values = node.querySelector("polyline")!.getAttribute("points")!.split(/\s+/)[sample].split(",").map(Number);
        const point = (node as SVGSVGElement).createSVGPoint();
        [point.x, point.y] = values;
        const screen = point.matrixTransform((node as SVGSVGElement).getScreenCTM()!);
        const rect = node.getBoundingClientRect();
        return { x: screen.x - rect.left, y: screen.y - rect.top };
    }, sample);
    await svg.click({ position });
}

async function inspect(bridge: PythonFixtureBridge, source: Page) {
    // The fixture transport delivers replies to the widget before resolving
    // request(), consuming its messages. Observe that actual delivery once;
    // replaying the response would duplicate scene commands and callbacks.
    await source.evaluate(() => {
        const w = window as any;
        if (w.__plotStateInspection) throw new Error("A plot inspection is already active");
        const observation = w.__plotStateInspection = {
            count: 0, record: undefined as any,
            receive(message: any) {
                const content = message.protocolVersion === undefined ? message : message.payload;
                if (content?.op !== "trajectory_plot_fixture_state") return;
                observation.count++;
                if (observation.count === 1) observation.record = content;
            },
        };
        w.__popupWidgetModel.on("msg:custom", observation.receive);
    });
    try {
        await bridge.request([{ plot_fixture: "inspect" }]);
        const observation = await source.evaluate(() => {
            const { count, record } = (window as any).__plotStateInspection;
            return { count, record };
        });
        assert.ok(observation.record, "The real Python authority must return an explicit current-state observation");
        assert.equal(observation.count, 1, "A plot inspection must reach its widget exactly once");
        return observation.record;
    } finally {
        if (!source.isClosed()) await source.evaluate(() => {
            const w = window as any;
            w.__popupWidgetModel.off("msg:custom", w.__plotStateInspection.receive);
            delete w.__plotStateInspection;
        });
    }
}

async function clickAndReceive(page: Page, source: Page, sample: number, tag = "authority-plot") {
    const before = await source.evaluate(() => (window as any).__plotAuthorityIntents.length);
    await clickSample(page, sample, tag);
    await receivePlotSeek(page, source, before, sample);
}

async function receivePlotSeek(page: Page, source: Page, before: number, sample: number) {
    // A popup posts asynchronously to its opener. Draining an empty host queue
    // cannot acknowledge a message that has not arrived there yet.
    await source.waitForFunction(({ before, sample }) => (window as any).__plotAuthorityIntents
        .slice(before).some((event: any) => event.index === sample), { before, sample });
    await source.evaluate(() => (window as any).__popupFixtureDrain());
    const sent = await source.evaluate(before => (window as any).__plotAuthorityIntents.slice(before), before);
    assert.equal(sent.length, 1, "One plot gesture must submit exactly one seek");
    assert.ok(typeof sent[0].requestId === "string" && sent[0].requestId.length > 0);
    // Even a seek to the current frame needs a reply on its originating surface.
    await page.waitForFunction(() => {
        const controller = (window as any).__mirrorController;
        return controller && !controller.pendingPlotSeek;
    });
}

async function capturePlotIntents(source: Page) {
    await source.evaluate(() => {
        const w = window as any;
        const model = w.__popupWidgetModel;
        const send = model.send.bind(model);
        const intents: { index: number; requestId: string }[] = [];
        w.__plotAuthorityIntents = intents;
        model.send = (message: any) => {
            const event = message.protocolVersion === undefined ? message : message.payload;
            if (event?.event === "interaction_context_action" && event.action === "set_trajectory_frame") {
                intents.push({ index: event.index, requestId: event.request_id });
            }
            return send(message);
        };
    });
}

async function rendered(page: Page | Frame, index: number, coordinates: number[][][], exportedSlider?: string) {
    await page.waitForFunction(({ index, coordinates, exportedSlider }) => {
        const controller = (window as any).__mirrorController;
        if (controller?.trajectory.getTrajectoryState().currentFrame !== index) return false;
        // In a standalone export the model can be ready before the plot subscriber.
        // End on a range still at its maximum would produce no input event.
        if (exportedSlider) {
            const input = document.querySelector<HTMLInputElement>(exportedSlider);
            if (controller !== (window as any).__molsysviewerDocsController || input?.value !== String(index)
                || !input.getAttribute("aria-valuetext")?.startsWith(`Structure ${index + 1} of ${coordinates.length}; index ${index};`)) return false;
        }
        const structure = controller.getStructureData();
        if (!structure) return false;
        const atoms = new Map<number, number[]>();
        for (const unit of structure.units) for (const atom of unit.elements) {
            atoms.set(atom, Array.from(unit.conformation.position(atom, [0, 0, 0])));
        }
        return atoms.size === coordinates[index].length && coordinates[index].every((point, atom) =>
            point.every((value, dimension) => Math.abs(value - atoms.get(atom)![dimension]) < 2e-4));
    }, { index, coordinates, exportedSlider });
}

async function calculationDetails(page: Page, expected: any) {
    const details = page.locator('[data-molsysviewer-plot-context="authority-plot"]');
    await details.waitFor({ state: "visible" });
    if (!await details.evaluate(element => (element as HTMLDetailsElement).open)) await details.locator("summary").click();
    const raw = details.locator('[data-molsysviewer-series-observation="0"]');
    await raw.waitFor({ state: "visible" });
    assert.deepEqual(JSON.parse(await raw.innerText()), { context: expected,
        original_observation_rows: [0, 1, 2], original_observation_count: 3 });
    assert.equal(await details.locator("b[data-observation-marker]").count(), 0, "Producer context must remain literal text");
    await details.locator("summary").click();
}

async function waitForStaticController(target: Page | Frame) {
    // This is initialization state, not a completed draw. Native Chromium
    // suspends animation frames in display:none iframes while module/timer
    // work can still create the controller. Keep the 30-second bound and let
    // the separate native-coordinate assertions receive actual rendering.
    await target.waitForFunction(() => !!(window as any).__molsysviewerDocsController
        || document.getElementById("molsysviewer-root")?.getAttribute("data-molsysviewer-error") === "true",
    undefined, { polling: 100, timeout: 30000 });
}

/** Observe this real page before navigation; retain a bounded failure before its owner closes it. */
async function staticBootstrap(page: Page, report: (observation: any) => void = observation =>
    console.error("[E2E trajectory plot static bootstrap]", JSON.stringify(observation))) {
    const events: Array<{ kind: string; text: string }> = [];
    const record = (kind: string, text: string) => {
        if (events.length < 16) events.push({ kind, text: text.slice(0, 1200) });
    };
    page.on("pageerror", error => record("pageerror", String(error)));
    page.on("console", message => { if (message.type() === "error") record("console", message.text()); });
    page.on("requestfailed", request => record("requestfailed", `${new URL(request.url()).protocol} ${request.failure()?.errorText}`));
    // Distinguish a late initialization from a ready controller that the
    // default animation-frame poller did not observe. Never change bootstrap,
    // force a draw, or extend the existing readiness deadline.
    await page.addInitScript(() => {
        const w = window as any;
        const trace = w.__plotBootstrapTrace = {
            started: Date.now(), firstController: null as number | null,
            samples: 0, animationFrames: 0, lastAnimationFrame: null as number | null,
            visibility: document.visibilityState,
        };
        const timer = setInterval(() => {
            trace.samples++;
            if (w.__molsysviewerDocsController && trace.firstController === null) trace.firstController = Date.now();
            if (trace.samples >= 140) clearInterval(timer);
        }, 250);
        const frame = () => {
            trace.animationFrames++;
            trace.lastAnimationFrame = Date.now();
            if (Date.now() - trace.started < 35000) requestAnimationFrame(frame);
        };
        requestAnimationFrame(frame);
    });
    const snapshot = async () => {
        const state = await page.evaluate(() => {
            const root = document.getElementById("molsysviewer-root");
            return { epoch_ms: Date.now(), visibility: document.visibilityState,
                timing: (window as any).__plotBootstrapTrace,
                readyState: document.readyState, controller: !!(window as any).__molsysviewerDocsController,
                rendered: root?.getAttribute("data-molsysviewer-rendered"),
                failed: root?.getAttribute("data-molsysviewer-error"),
                message: root?.getAttribute("data-molsysviewer-error") ? root.textContent?.slice(0, 1200) : undefined,
                canvases: document.querySelectorAll("canvas").length };
        });
        return { phase: "static-bootstrap", ...state, events: [...events] };
    };
    return async () => {
        try {
            await waitForStaticController(page);
            assert.equal((await snapshot()).controller, true,
                "The independent exported page must initialize its own controller");
        } catch (error) {
            try { report(await snapshot()); }
            catch (diagnosticError) { console.error("[E2E static bootstrap diagnostic unavailable]", String(diagnosticError)); }
            throw error;
        }
    };
}

/** A real exported molecular page can initialize before its iframe is shown. */
async function hiddenStaticBootstrap(context: BrowserContext, workspace: string, coordinates: number[][][]) {
    const host = resolve(workspace, "hidden-plot.html");
    await writeFile(host, '<!doctype html><html><body><iframe style="display:none" src="plot.html"></iframe></body></html>');
    const page = await context.newPage();
    const errors: string[] = [];
    page.on("pageerror", error => errors.push(String(error)));
    try {
        const attached = page.waitForEvent("frameattached");
        const navigation = page.goto(pathToFileURL(host).href, { waitUntil: "commit" });
        const frame = await attached;
        // Start while this actual frame is navigating, before the export's
        // asynchronous controller appears. No scene, readiness flag or native
        // clock is replaced, and the iframe remains display:none throughout.
        const ready = waitForStaticController(frame);
        await Promise.all([navigation, ready]);
        assert.equal(await page.locator("iframe").evaluate(node => getComputedStyle(node).display), "none");
        assert.equal(await frame.evaluate(() => !!(window as any).__molsysviewerDocsController), true);
        await page.locator("iframe").evaluate(node => {
            node.style.cssText = "display:block;width:1000px;height:720px";
        });
        await frame.evaluate(() => { (window as any).__mirrorController = (window as any).__molsysviewerDocsController; });
        await rendered(frame, 2, coordinates);
        assert.deepEqual(errors, []);
        console.log("[E2E trajectory plot] native hidden-iframe bootstrap and revealed molecular coordinates passed");
    } finally { await page.close(); }
}

/** A real click must reach the retained Python owner, not just a local playhead. */
export async function checkTrajectoryPlotAuthority(context: BrowserContext, dir: string) {
    await withFixtureWorkspace("plot-authority", async workspace => {
        const bridge = new PythonFixtureBridge(resolve(dir, "trajectory-plot-bridge.py"), resolve(dir, "../../../.."),
            90000, { args: ["--static-path", resolve(workspace, "plot.html"),
                "--unavailable-runtime-path", resolve(workspace, "unavailable-runtime.html")], env: fixtureEnvironment(workspace) });
        const source = await context.newPage();
        const errors: string[] = [];
        source.on("pageerror", error => errors.push(String(error)));
        let popup: Page | undefined;
        let release: (() => Promise<void>) | undefined;
        try {
            release = await mountCanvasPopupFixture(source, bridge, { trajectoryLabel: "3 / 3" });
            await captureCanvasPopupControllers(source);
            await capturePlotIntents(source);
            let state = await inspect(bridge, source);
            assert.equal(state.index, 2);
            assert.deepEqual(state.callbacks, []);
            await rendered(source, 2, state.coordinates);
            const observation = state.plot_records[0].series[0].observation;
            assert.equal(observation.schema, "molsysviewer.test_observation@1");
            await calculationDetails(source, observation);
            const cardOpened = source.waitForEvent("popup");
            await source.locator('[data-molsysviewer-datacard="authority-plot"]')
                .getByTitle("Popout card to external window", { exact: true }).click();
            const cardPopup = await cardOpened;
            cardPopup.on("pageerror", error => errors.push(String(error)));
            try { await calculationDetails(cardPopup, observation); }
            finally { await cardPopup.close(); }
            await calculationDetails(source, observation);

            await clickAndReceive(source, source, 1);
            state = await inspect(bridge, source);
            assert.equal(state.index, 1, "Plot click reached Mol* but did not update Python's current structure");
            assert.deepEqual(state.callbacks.map((event: any) => event.frame), [1]);
            await rendered(source, 1, state.coordinates);
            const distance = Math.hypot(...state.coordinates[1][0].map((value: number, dimension: number) =>
                value - state.coordinates[1][5][dimension]));
            assert.ok(Math.abs(state.current_distance - distance) < 1e-9);

            await clickAndReceive(source, source, 1);
            state = await inspect(bridge, source);
            assert.deepEqual(state.callbacks.map((event: any) => event.frame), [1], "Repeated selection emitted duplicate Python callbacks");

            const opened = source.waitForEvent("popup");
            await source.getByTitle("Open popup", { exact: true }).click();
            popup = await opened;
            popup.on("pageerror", error => errors.push(String(error)));
            await popup.waitForFunction(() => !!(window as any).__mirrorController);
            await popup.locator("#molsysviewer-loading").waitFor({ state: "hidden" });
            await rendered(popup, 1, state.coordinates);
            await calculationDetails(popup, observation);
            await clickAndReceive(popup, source, 2);
            state = await inspect(bridge, source);
            assert.equal(state.index, 2);
            assert.deepEqual(state.callbacks.map((event: any) => event.frame), [1, 2]);
            for (const endpoint of [source, popup]) await rendered(endpoint, 2, state.coordinates);

            await source.evaluate(() => {
                (window as any).__popupWidgetModel.send({ plot_fixture: "go", index: 0 });
                return (window as any).__popupFixtureDrain();
            });
            state = await inspect(bridge, source);
            assert.equal(state.index, 0);
            assert.deepEqual(state.callbacks.map((event: any) => event.frame), [1, 2, 0]);
            for (const endpoint of [source, popup]) await rendered(endpoint, 0, state.coordinates);
            assert.equal(state.plot_count, 1);
            assert.equal(state.is_playing, false);
            // Repeated and reversed x positions still represent three distinct
            // molecular structures. Native keyboard input selects by index.
            await plotFixtureAction(source, { plot_fixture: "keyboard" });
            const expectedCallbacks = [1, 2, 0];
            for (const endpoint of [source, popup]) {
                const slider = endpoint.locator('[data-molsysviewer-plot-navigation="authority-plot"] input');
                // Reproduce a notebook shortcut handler that cancels navigation.
                await slider.evaluate(input => {
                    document.addEventListener("keydown", event => {
                        if (event.target === input && !event.ctrlKey) event.preventDefault();
                    });
                    document.addEventListener("keydown", event => {
                        if (event.target === input && event.ctrlKey) input.dataset.shortcut = event.key;
                    });
                    input.dispatchEvent(new KeyboardEvent("keydown", { key: "Home", ctrlKey: true, bubbles: true }));
                });
                assert.equal(await slider.getAttribute("data-shortcut"), "Home");
                for (const [key, frame] of [["End", 2], ["ArrowLeft", 1], ["Home", 0]] as const) {
                    const mark = await source.evaluate(() => (window as any).__plotAuthorityIntents.length);
                    await slider.focus(); await slider.press(key);
                    await receivePlotSeek(endpoint, source, mark, frame);
                    state = await inspect(bridge, source); expectedCallbacks.push(frame);
                    assert.equal(state.index, frame);
                    assert.deepEqual(state.callbacks.map((event: any) => event.frame), expectedCallbacks);
                    assert.deepEqual(state.plot_records[0].x, [4, 4, 0]);
                    for (const target of [source, popup]) {
                        await rendered(target, frame, state.coordinates);
                        assert.equal(await target.locator('[data-molsysviewer-plot-navigation="authority-plot"] input').inputValue(), String(frame));
                    }
                    const readout = await slider.getAttribute("aria-valuetext");
                    assert.ok(readout?.includes(`Structure ${frame + 1} of 3; index ${frame}; x: ${state.plot_records[0].x[frame]}`));
                    assert.ok(readout?.includes(String(state.plot_records[0].series[0].values[frame])));
                    assert.ok(readout?.includes("Å"));
                }
            }
            const staticPage = await context.newPage();
            staticPage.on("pageerror", error => errors.push(String(error)));
            try {
                const receiveBootstrap = await staticBootstrap(staticPage);
                await staticPage.goto(pathToFileURL(state.static_path).href);
                await receiveBootstrap();
                await captureCanvasPopupControllers(staticPage);
                const navigation = '[data-molsysviewer-plot-navigation="authority-plot"] input';
                await rendered(staticPage, 2, state.coordinates, navigation);
                await calculationDetails(staticPage, observation);
                await clickSample(staticPage, 1);
                await rendered(staticPage, 1, state.coordinates, navigation);
                const missingSession = staticPage.locator('[data-molsysviewer-needs-session="true"]');
                assert.equal(await missingSession.count(), 0);
                const slider = staticPage.locator(navigation);
                await slider.focus();
                assert.equal(await slider.inputValue(), "1");
                await slider.press("End");
                await rendered(staticPage, 2, state.coordinates, navigation);
                assert.equal(await missingSession.count(), 0);
                // The exported file is self-contained and independent of the
                // retained notebook authority, including its public callbacks.
                state = await inspect(bridge, source);
                assert.equal(state.index, 0);
                assert.deepEqual(state.callbacks.map((event: any) => event.frame), expectedCallbacks);
            } finally { await staticPage.close(); }
            await hiddenStaticBootstrap(context, workspace, state.coordinates);
            // A real explicit unavailable runtime must preserve its native load
            // error and visible failure before retiring the page. This checks
            // the receiver, not the cause of the older hosted timeout.
            const unavailablePage = await context.newPage();
            try {
                let failure: any;
                const receiveBootstrap = await staticBootstrap(unavailablePage, observation => { failure = observation; });
                await unavailablePage.goto(pathToFileURL(state.unavailable_runtime_path).href);
                await assert.rejects(receiveBootstrap, /independent exported page must initialize its own controller/);
                assert.equal(unavailablePage.isClosed(), false, "Bootstrap evidence must be captured before page retirement");
                assert.equal(failure.controller, false); assert.equal(failure.failed, "true");
                assert.ok(failure.message.includes("MolSysViewer failed to load"));
                // An opaque file origin can be refused by CORS before the
                // filesystem is consulted (ERR_FAILED), rather than reporting
                // ERR_FILE_NOT_FOUND. Retain the actual native error, not an
                // assumed filesystem cause.
                const nativeErrors = failure.events.filter((event: any) => event.kind === "requestfailed");
                assert.ok(nativeErrors.some((event: any) => /^file: net::ERR_[A-Z_]+$/.test(event.text)), JSON.stringify(failure));
                assert.ok(failure.events.some((event: any) => event.kind === "console" && event.text.includes("Failed to load runtime")), JSON.stringify(failure));
                console.log("[E2E trajectory plot] real unavailable-runtime diagnostics captured before page retirement:", JSON.stringify(nativeErrors));
            } finally { await unavailablePage.close(); }
            assert.deepEqual(await source.evaluate(() => (window as any).__popupFixtureErrors), []);
            assert.deepEqual(errors, []);
            console.log("[E2E trajectory plot] actual source/popup clicks, Python callbacks, physical structures, reverse navigation and independent static HTML passed");
        } finally {
            if (popup && !popup.isClosed()) await popup.close();
            if (release) await release();
            await source.close();
            await bridge.close();
        }
    });
}

interface PrecisionControl {
    name: string;
    x: number[];
    y: number[];
    unit?: string;
    x_fractions: number[];
    y_fractions: number[];
    records: any[];
    state_restored: boolean;
}

async function plotFixtureAction(source: Page, action: Record<string, unknown>) {
    await source.evaluate(action => {
        const w = window as any;
        w.__popupWidgetModel.send(action);
        return w.__popupFixtureDrain();
    }, action);
    assert.deepEqual(await source.evaluate(() => (window as any).__popupFixtureErrors), [],
        "The real Python fixture rejected a public trajectory-plot operation");
}

async function precisionRendered(page: Page, control: PrecisionControl, frame: number) {
    const svg = page.locator('[data-molsysviewer-datacard="precision-plot"] svg:has(polyline)');
    await svg.waitFor({ state: "visible" });
    const expectedRaw = `x: ${control.x[frame]} · y: ${control.y[frame]}`;
    await page.waitForFunction(expected => document.querySelector(
        '[data-molsysviewer-datacard="precision-plot"] [data-molsysviewer-plot-value="readout"]',
    )?.getAttribute("aria-label") === expected, expectedRaw);
    // Resolve and measure in the same browser task. An element handle selected
    // before a public update can refer to the retired SVG: its numeric points
    // remain, but native getBBox() returns zero for that disconnected tree.
    const observation = await page.evaluate(() => {
        const node = document.querySelector<SVGSVGElement>('[data-molsysviewer-datacard="precision-plot"] svg:has(polyline)');
        if (!node) throw new Error("The current precision plot has no SVG.");
        const axisNode = node.querySelector("path")!;
        const axis = axisNode.getBBox();
        const rect = (element: Element) => {
            const value = element.getBoundingClientRect();
            return { x: value.x, y: value.y, width: value.width, height: value.height,
                left: value.left, right: value.right, top: value.top, bottom: value.bottom };
        };
        const elementState = (element: Element) => {
            const style = getComputedStyle(element);
            return { tag: element.tagName, id: element.id, class: element.getAttribute("class"),
                isConnected: element.isConnected, display: style.display, visibility: style.visibility,
                opacity: style.opacity, contentVisibility: style.contentVisibility, overflow: style.overflow,
                position: style.position, transform: style.transform, bounds: rect(element) };
        };
        const ancestors = [];
        for (let element = node.parentElement; element; element = element.parentElement) {
            ancestors.push(elementState(element));
        }
        const viewBox = (node as SVGSVGElement).viewBox.baseVal;
        const numeric = (name: string) => {
            const text = node.querySelector<SVGTextElement>(`[data-molsysviewer-plot-value="${name}"]`)!;
            const bounds = text.getBBox();
            return {
                display: text.querySelector("tspan")!.textContent!, raw: text.querySelector("title")!.textContent!,
                accessible: text.getAttribute("aria-label"), tabIndex: text.getAttribute("tabindex"),
                left: bounds.x, right: bounds.x + bounds.width,
            };
        };
        return {
            axis: { left: axis.x, top: axis.y, width: axis.width, height: axis.height },
            points: node.querySelector("polyline")!.getAttribute("points")!.trim().split(/\s+/)
                .map(point => point.split(",").map(Number)),
            min: numeric("x-min"), max: numeric("x-max"), readout: numeric("readout"),
            width: (node as SVGSVGElement).viewBox.baseVal.width,
            text: node.textContent!,
            layout: {
                endpointURL: location.href, endpoint: window.opener ? "canvas-popup" : "source",
                documentVisibility: document.visibilityState, documentHasFocus: document.hasFocus(),
                svg: elementState(node), viewBox: { x: viewBox.x, y: viewBox.y, width: viewBox.width, height: viewBox.height },
                axis: { ...elementState(axisNode), d: axisNode.getAttribute("d"),
                    initialBBox: { x: axis.x, y: axis.y, width: axis.width, height: axis.height } },
                ancestors,
            },
        };
    });
    // Keep the original atomic observation even when a later assertion fails.
    // The receiving command owns this log; it contains no notebook/server data.
    console.log("B2_PRECISION_OBSERVATION " + JSON.stringify({ case: control.name, frame, ...observation }));
    assert.equal(observation.layout.svg.isConnected, true, "measure the current plot generation");
    assert.ok(observation.axis.width > 0 && observation.axis.height > 0,
        `${control.name}: the current connected SVG must have a measurable native axis`);
    // The oracle is produced from exact represented floats using Python Decimal;
    // observed axis bounds come from the browser's SVG, not copied layout math.
    assert.equal(observation.points.length, control.x.length);
    for (let sample = 0; sample < control.x.length; sample++) {
        const [x, y] = observation.points[sample];
        assert.ok(Number.isFinite(x) && Number.isFinite(y), `${control.name}: finite data produced invalid SVG geometry`);
        const xFraction = (x - observation.axis.left) / observation.axis.width;
        const yFraction = (observation.axis.top + observation.axis.height - y) / observation.axis.height;
        assert.ok(Math.abs(xFraction - control.x_fractions[sample]) < 1e-10,
            `${control.name} sample ${sample}: X ${xFraction} != Decimal ${control.x_fractions[sample]}`);
        assert.ok(Math.abs(yFraction - control.y_fractions[sample]) < 1e-10,
            `${control.name} sample ${sample}: Y ${yFraction} != Decimal ${control.y_fractions[sample]}`);
    }
    const minimum = Math.min(...control.x);
    const maximum = Math.max(...control.x);
    assert.equal(observation.min.raw, String(minimum));
    assert.equal(observation.max.raw, String(maximum));
    if (minimum !== maximum) assert.notEqual(observation.min.display, observation.max.display,
        `${control.name}: unequal X limits collapsed to one visible label`);
    if (minimum !== maximum) assert.notEqual(Number(observation.min.display), Number(observation.max.display),
        `${control.name}: unequal X limits only differed in notation`);
    for (const value of [observation.min, observation.max, observation.readout]) {
        assert.equal(value.accessible, value.raw);
        assert.equal(value.tabIndex, "0");
        assert.ok(value.left >= 0 && value.right <= observation.width,
            `${control.name}: numeric text is clipped by the card: ${JSON.stringify(value)}`);
    }
    assert.equal(observation.readout.raw, expectedRaw, `${control.name}: full raw readout was lost`);
    const visible = /^x: (\S+) · y: (\S+)$/.exec(observation.readout.display);
    assert.ok(visible, `Unexpected numeric readout ${observation.readout.display}`);
    for (const [raw, displayed] of [[control.x[frame], visible[1]], [control.y[frame], visible[2]]] as const) {
        assert.ok(Number.isFinite(Number(displayed)));
        if (raw === 0) assert.equal(displayed, "0");
        else {
            assert.notEqual(Number(displayed), 0, `${control.name}: a nonzero sample was displayed as zero`);
            assert.equal(Math.sign(Number(displayed)), Math.sign(raw));
        }
    }
    if (control.name === "tiny") assert.equal(visible[2], ["1e-4", "2e-4", "5e-4"][frame]);
    if (control.name === "angstrom") assert.equal(visible[2], ["0.001", "0.002", "0.005"][frame]);
    if (control.unit) assert.ok(observation.text.includes(`Numeric control (${control.unit})`));
    const readout = svg.locator('[data-molsysviewer-plot-value="readout"]');
    await readout.focus();
    assert.equal(await readout.evaluate(node => node === document.activeElement), true,
        "The full raw accessible value must also be keyboard reachable");
}

/** Real molecular rendering, exact Decimal geometry, retained raw data and popup receiving. */
export async function checkTrajectoryPlotPrecision(context: BrowserContext, dir: string) {
    await withFixtureWorkspace("plot-precision", async workspace => {
        const bridge = new PythonFixtureBridge(resolve(dir, "trajectory-plot-bridge.py"), resolve(dir, "../../../.."),
            90000, { args: ["--state-path", resolve(workspace, "precision.json")], env: fixtureEnvironment(workspace) });
        const source = await context.newPage();
        const errors: string[] = [];
        source.on("pageerror", error => errors.push(String(error)));
        let popup: Page | undefined;
        let release: (() => Promise<void>) | undefined;
        const cases = ["tiny", "angstrom", "signed", "large-offset", "negative-offset", "unordered-offset", "wide",
            "asymmetric-wide", "subnormal", "adjacent", "lower-notation-threshold", "upper-notation-threshold",
            "extreme-adjacent", "constant", "broad"];
        try {
            release = await mountCanvasPopupFixture(source, bridge, { trajectoryLabel: "3 / 3" });
            await captureCanvasPopupControllers(source);
            await capturePlotIntents(source);
            for (const name of cases) {
                await plotFixtureAction(source, { plot_fixture: "precision", case: name });
                let state = await inspect(bridge, source);
                const control: PrecisionControl = state.precision;
                assert.equal(control.name, name);
                assert.equal(control.records.length, 1, `${name}: the public plot operation must retain exactly one card`);
                assert.deepEqual(control.records[0].x, control.x);
                assert.deepEqual(control.records[0].series[0].values, control.y);
                for (let frame = 0; frame < 3; frame++) {
                    await plotFixtureAction(source, { plot_fixture: "go", index: frame });
                    await rendered(source, frame, state.coordinates);
                    await precisionRendered(source, control, frame);
                }
                if (name === "large-offset") {
                    // A deliberate public update retires the prior SVG. This
                    // native control preserves the exact float/Decimal oracle
                    // while distinguishing old geometry from the live plot.
                    const previous = await source.locator('[data-molsysviewer-datacard="precision-plot"] svg:has(polyline)').elementHandle();
                    assert.ok(previous);
                    try {
                        await plotFixtureAction(source, { plot_fixture: "precision", case: name });
                        const retired = await previous.evaluate(node => ({
                            connected: node.isConnected,
                            width: node.querySelector("path")!.getBBox().width,
                            points: node.querySelector("polyline")!.getAttribute("points"),
                        }));
                        console.log("B2_RETIRED_SVG_CONTROL " + JSON.stringify(retired));
                        assert.equal(retired.connected, false);
                        assert.equal(retired.width, 0);
                        assert.ok(retired.points?.trim(), "a retired SVG can retain numeric points without drawable bounds");
                        const replaced = await inspect(bridge, source);
                        assert.deepEqual(replaced.precision.records, control.records);
                        await precisionRendered(source, control, 2);
                    } finally { await previous.dispose(); }
                }
                if (["tiny", "angstrom", "signed", "large-offset", "wide", "subnormal"].includes(name)) {
                    await plotFixtureAction(source, { plot_fixture: "restore-precision" });
                    state = await inspect(bridge, source);
                    assert.equal(state.precision.state_restored, true);
                    assert.deepEqual(state.precision.records, control.records, `${name}: file restore changed raw plot data`);
                    await precisionRendered(source, control, 2);
                }
            }

            const opened = source.waitForEvent("popup");
            await source.getByTitle("Open popup", { exact: true }).click();
            popup = await opened;
            popup.on("pageerror", error => errors.push(String(error)));
            await popup.waitForFunction(() => !!(window as any).__mirrorController);
            await popup.locator("#molsysviewer-loading").waitFor({ state: "hidden" });
            for (const name of ["large-offset", "signed", "angstrom"]) {
                await plotFixtureAction(source, { plot_fixture: "precision", case: name });
                const state = await inspect(bridge, source);
                const control: PrecisionControl = state.precision;
                assert.equal(control.records.length, 1, `${name}: the popup fixture must retain exactly one card`);
                await plotFixtureAction(source, { plot_fixture: "go", index: 0 });
                for (const endpoint of [source, popup]) {
                    await rendered(endpoint, 0, state.coordinates);
                    await precisionRendered(endpoint, control, 0);
                }
                await clickAndReceive(popup, source, 1, "precision-plot");
                const received = await inspect(bridge, source);
                assert.equal(received.index, 1, `${name}: popup sample click did not reach the Python frame owner`);
                assert.equal(received.callbacks.at(-1).frame, 1);
                for (const endpoint of [source, popup]) {
                    await rendered(endpoint, 1, state.coordinates);
                    await precisionRendered(endpoint, control, 1);
                }
                await plotFixtureAction(source, { plot_fixture: "restore-precision" });
                const restored = await inspect(bridge, source);
                assert.deepEqual(restored.precision.records, control.records);
                for (const endpoint of [source, popup]) await precisionRendered(endpoint, control, 1);
            }
            assert.deepEqual(await source.evaluate(() => (window as any).__popupFixtureErrors), []);
            assert.deepEqual(errors, []);
            console.log(`[E2E trajectory plot] ${cases.length} Decimal/binary64 precision controls, raw access, actual frames, state files and canvas popup passed`);
        } finally {
            if (popup && !popup.isClosed()) await popup.close();
            if (release) await release();
            await source.close();
            await bridge.close();
        }
    });
}
