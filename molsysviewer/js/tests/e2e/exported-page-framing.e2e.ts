import { withFixtureWorkspace, fixtureEnvironment } from "./fixture-workspace";
/**
 * An exported page has to frame its own scene.
 *
 * Contract S9 sets `manualReset`, which removes Mol*'s own camera reset —
 * including the rescue that used to hide an unframed viewer. In a notebook
 * Python is there to ask again. An exported page has nobody: if
 * `frameLoadedStructure` does not run here, the reader opens the file and finds
 * the structure a speck at the camera's default distance, with no way back but
 * "Reset view".
 *
 * Nothing had ever opened a real exported page in a browser and looked at its
 * camera. `export-replay.e2e.ts` replays the export *sequence* through the test
 * harness, which is a different thing: the harness builds the controller itself,
 * so it cannot show what `bootDocsView` does.
 *
 * **Why this lives here and not in the Python suite.** The framing loop measures
 * its own deadline with `Date.now()`, and Chrome's `--virtual-time-budget` — the
 * only way a `--dump-dom` run can wait for anything — fast-forwards that clock
 * without running the frames that resolve a camera reset. Measured under it, the
 * same page reported framed in one run and unframed in the next, purely from
 * where the virtual clock landed. Playwright waits in real time, so the number
 * means what it says.
 *
 * Mutation-verified by commenting out the `frameLoadedStructure` call in
 * `captureCurrentStructure` and rebuilding the runtime. It fails — but at the
 * *content* assertion, not the radius one: `frameLoadedStructure` is also the
 * only thing that calls `requestDraw`, so an idle headless canvas never commits
 * and the scene never reports a bounding sphere at all. Expect that message
 * rather than "never framed its scene" if this ever turns red for that reason.
 */
import assert from "node:assert";
import process from "node:process";
import { spawnSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";
import { dirname, resolve, extname, join } from "node:path";
import { createServer } from "node:http";
import { mkdir, readFile, readdir, rename, writeFile } from "node:fs/promises";
import type { Page } from "playwright";
import { chromium } from "./e2e-browser";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

/** Mol*'s own default. A camera that has never framed anything reports this. */
const MOLSTAR_DEFAULT_RADIUS_MAX = 10;

async function checkDirectSidecarReplay(page: Page, origin: string, fixture: { directory: string; camera: unknown }) {
    await writeFile(join(fixture.directory, "direct-replay.html"),
        '<!doctype html><html><body><div id="replay" style="width:800px;height:600px"></div></body></html>');
    const revisionWarnings: string[] = [];
    await page.goto(origin + "/direct-replay.html");
    page.on("console", message => {
        if (message.type() === "warning" && message.text().includes("unknown op: set_camera_sync_revision")) {
            revisionWarnings.push(message.text());
        }
    });
    const seed = await page.evaluate(async sidecar => {
        const runtime = new URL("/assets/viewer.js", location.href).href;
        const { MolSysViewerController } = await import(runtime);
        const scene = await (await fetch(sidecar)).json();
        const controller = await MolSysViewerController.create(document.getElementById("replay")!);
        for (const message of scene.messages) await controller.handleMessage(message, { throwOnError: true });
        const canvas = controller.plugin.canvas3d;
        let requested = false;
        const subscription = canvas.didDraw.subscribe(() => {
            if (!requested) return;
            const { position, target, up } = canvas.camera.state;
            (window as any).__directCameraDraw = { position: Array.from(position), target: Array.from(target), up: Array.from(up) };
            subscription.unsubscribe();
        });
        requested = true;
        canvas.requestDraw();
        return scene.messages.find((message: { op: string }) => message.op === "set_camera_sync_revision");
    }, "/" + encodeURIComponent("view #1 %.html.messages.json"));
    assert.deepEqual(seed, { op: "set_camera_sync_revision", camera_revision: 0 });
    const draw = await page.waitForFunction(() => (window as any).__directCameraDraw, undefined, { timeout: 30000 });
    assert.deepEqual(await draw.jsonValue(), fixture.camera, "direct replay must draw the saved camera");
    assert.deepEqual(revisionWarnings, [], "direct sidecar replay must recognize the host camera revision");
    console.log("[E2E exported-page-framing] direct controller accepts the sidecar and draws its saved camera");
}

async function checkActualArtifacts(page: Page, workspace: string) {
    const produced = spawnSync(process.env.PYTHON_BIN || "python",
        [resolve(__dirname, "exported-page-artifact-bridge.py")],
        { encoding: "utf8", env: fixtureEnvironment(workspace), cwd: resolve(__dirname, "../../../..") });
    assert.equal(produced.status, 0, produced.stderr || produced.stdout);
    const fixture = JSON.parse(produced.stdout);
    assert.ok(fixture.images > 0, "the artifact must exercise real periodic observations");
    const server = createServer(async (request, response) => {
        try {
            const pathname = decodeURIComponent(new URL(request.url!, "http://localhost").pathname);
            if (pathname === "/favicon.ico") { response.writeHead(204); response.end(); return; }
            const file = join(fixture.directory, pathname);
            response.setHeader("Content-Type", extname(file) === ".js" ? "text/javascript"
                : extname(file) === ".json" ? "application/json" : "text/html");
            response.end(await readFile(file));
        } catch { response.writeHead(404); response.end(); }
    });
    await new Promise<void>(resolve => server.listen(0, "127.0.0.1", resolve));
    try {
        const address = server.address();
        assert.ok(address && typeof address !== "string");
        const origin = `http://127.0.0.1:${address.port}`;
        const network: string[] = [];
        await page.route(/^https?:/, async route => {
            const url = route.request().url();
            if (url.startsWith(origin + "/")) await route.continue();
            else { network.push(url); await route.abort(); }
        });
        await checkDirectSidecarReplay(page, origin, fixture);
        // Observe the actual Mol* draw at the instant readiness is declared. The
        // wrapper calls the real handler and only records its completed operation.
        await page.addInitScript(() => {
            let controller: any;
            let draws = 0;
            let lastMessageDraws = 0;
            Object.defineProperty(window, "__molsysviewerDocsController", {
                configurable: true, get: () => controller,
                set: value => {
                    controller = value;
                    controller.plugin.canvas3d.didDraw.subscribe(() => { draws++; });
                    const handle = controller.handleMessage.bind(controller);
                    controller.handleMessage = async (...args: any[]) => {
                        await handle(...args);
                        lastMessageDraws = draws;
                    };
                },
            });
            new MutationObserver(() => {
                if (document.getElementById("molsysviewer-root")?.dataset.molsysviewerRendered === "true") {
                    (window as any).__drawAtReady ??= { draws, lastMessageDraws };
                }
            }).observe(document, { subtree: true, attributes: true, attributeFilter: ["data-molsysviewer-rendered"] });
        });
        for (const url of [pathToFileURL(join(fixture.directory, "inline.html")).href,
                          origin + "/" + encodeURIComponent("view #1 %.html")]) {
            await page.goto(url);
            await page.waitForSelector('[data-molsysviewer-rendered="true"]', { timeout: 60000 });
            console.log(`[E2E exported-page-framing]   artifact restored: ${url}`);
            const initial = await page.evaluate(() => {
                const c = (window as any).__molsysviewerDocsController;
                const refs = (kind: string, tag: string) => [...c.state.tagIndex.get(`${kind}\0${tag}`) ?? []]
                    .map((ref: any) => c.plugin.state.data.cells.get(ref));
                const region = c.state.regionIndex.get("saved-region");
                return {
                    atoms: c.plugin.managers.structure.hierarchy.current.structures[0].cell.obj.data.elementCount,
                    frame: c.trajectory.getTrajectoryState().currentFrame,
                    regionHidden: region.hidden,
                    regionTypes: region.representations.map((ref: string) => c.plugin.state.data.cells.get(ref).transform.params.type.name),
                    sphere: refs("shape", "saved-sphere").some((cell: any) => cell?.obj && !cell.state.isHidden),
                    label: c.annotations.hasTag("saved-label"), distance: c.measurements.hasTag("saved-distance"),
                    saved: c.savedSelections.map((item: any) => item.tag),
                    draw: (window as any).__drawAtReady,
                    camera: Object.fromEntries(["position", "target", "up"].map(key =>
                        [key, Array.from(c.plugin.canvas3d.camera.state[key])])),
                };
            });
            assert.equal(initial.atoms, fixture.atoms);
            assert.equal(initial.frame, 2);
            assert.equal(initial.regionHidden, true);
            assert.deepEqual(initial.regionTypes, ["spacefill"]);
            assert.ok(initial.sphere && initial.label && initial.distance);
            assert.ok(initial.saved.includes("saved-selection"));
            assert.deepEqual(initial.camera, fixture.camera, "exported page must draw the saved camera");
            assert.ok(initial.draw.draws > initial.draw.lastMessageDraws,
                "readiness must follow a new draw after the final scene operation");
            for (const frame of [2, 3, 0]) {
                if (frame !== 2) {
                    await page.evaluate((index: number) => {
                        const input = document.querySelector('[data-molsysviewer-trajectory-frame="true"]') as HTMLInputElement;
                        input.value = String(index);
                        input.dispatchEvent(new Event("input", { bubbles: true }));
                    }, frame);
                }
                await page.waitForFunction((index: number) => {
                    const c = (window as any).__molsysviewerDocsController;
                    return [...c.state.tagIndex.get("interaction\0real-hb") ?? []].some((ref: any) =>
                        c.plugin.state.data.cells.get(ref)?.obj?.data?.sourceData?.interaction?.frame === index);
                }, frame);
                const mesh = await page.evaluate(() => {
                    const c = (window as any).__molsysviewerDocsController;
                    const ref = [...c.state.tagIndex.get("interaction\0real-hb")][0];
                    const cell = c.plugin.state.data.cells.get(ref);
                    return { ...cell.obj.data.sourceData, hidden: cell.state.isHidden === true };
                });
                assert.equal(mesh.hidden, false);
                const expected = fixture.expected.filter((item: any) => item.frame === frame);
                assert.equal(mesh.links.length, expected.length);
                for (let index = 0; index < expected.length; index++) {
                    const occurrence = mesh.interaction.observations[index].occurrence_index;
                    const wanted = expected.find((item: any) => item.occurrence === occurrence);
                    assert.ok(wanted);
                    for (let axis = 0; axis < 3; axis++) {
                        assert.ok(Math.abs(mesh.links[index].start[axis] - wanted.start[axis] * 10) < 1e-6);
                        assert.ok(Math.abs(mesh.links[index].end[axis] - wanted.end[axis] * 10) < 1e-6);
                    }
                }
                console.log(`[E2E exported-page-framing]   periodic frame ${frame} checked`);
            }
            // A Python-owned scene mutation must explain why it cannot run.
            const revealArea = await page.getByRole("button", { name: "Show canvas controls", exact: true }).boundingBox();
            assert.ok(revealArea);
            await page.mouse.move(revealArea.x + revealArea.width / 2, revealArea.y + revealArea.height / 2);
            await page.getByRole("button", { name: "Panel mode (N / W)", exact: true }).click();
            await page.locator('[data-molsysviewer-group-panel-tab="regions"]').click();
            await page.locator('button[data-molsysviewer-region-visibility="saved-region"]').click();
            await page.waitForSelector('[data-molsysviewer-needs-session="true"]');
            assert.equal(await page.evaluate(() => (window as any).__molsysviewerDocsController.state.regionIndex.get("saved-region").hidden), true);
        }
        const sidecar = join(fixture.directory, "view #1 %.html.messages.json");
        const original = await readFile(sidecar, "utf8");
        for (const invalid of ["missing", "json", "format", "version", "messages", "replay"]) {
            if (invalid === "missing") await rename(sidecar, sidecar + ".saved");
            else {
                const document = JSON.parse(original);
                if (invalid === "format") document.format = "unrelated-data";
                if (invalid === "version") document.version = 999;
                if (invalid === "messages") document.messages = {};
                if (invalid === "replay") document.messages.push({ op: "set_interaction_frame", tag: "invalid", style: { radius_unit: "angstrom" } });
                await writeFile(sidecar, invalid === "json" ? "not JSON" : JSON.stringify(document));
            }
            await page.goto(origin + "/" + encodeURIComponent("view #1 %.html"));
            await page.waitForSelector('[data-molsysviewer-error="true"]', { timeout: 60000 });
            assert.equal(await page.locator('[data-molsysviewer-rendered="true"]').count(), 0);
            if (invalid === "missing") await rename(sidecar + ".saved", sidecar);
        }
        await writeFile(sidecar, original);
        assert.deepEqual(network, [], "artifacts must not require third-party network resources");
        console.log("[E2E exported-page-framing] actual inline/shared artifacts, PBC geometry, controls and failure states pass");
    } finally {
        server.closeAllConnections();
        await new Promise<void>((resolve, reject) => server.close(error => error ? reject(error) : resolve()));
    }
}

async function run(workspace: string) {
    console.log("[E2E exported-page-framing] Scenario: an exported page frames its scene");

    const python = spawnSync(
        process.env.PYTHON_BIN || "python",
        [resolve(__dirname, "exported-page-framing-bridge.py")],
        { encoding: "utf8", env: fixtureEnvironment(workspace), cwd: resolve(__dirname, "../../../..") },
    );
    assert.strictEqual(python.status, 0, python.stderr || python.stdout);
    const exported = JSON.parse(python.stdout);
    console.log(`[E2E exported-page-framing]   exported ${exported.n_atoms} atoms to ${exported.page}`);

    const browser = await chromium.launch({
        headless: true,
        executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
        chromiumSandbox: false,
        args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox"],
    } as any);
    try {
        const page = await browser.newPage({ viewport: { width: 900, height: 700 } });
        const errors: string[] = [];
        page.on("pageerror", err => errors.push(String(err)));

        // Open the same artifact a reader can receive and move on its own.
        const download = join(workspace, "download");
        const filename = "view #1 %.html";
        await mkdir(download);
        await rename(exported.page, join(download, filename));
        assert.deepEqual(await readdir(download), [filename]);
        const fileUrl = pathToFileURL(join(download, filename)).href;
        const externalRequests: string[] = [];
        const observeRequest = (request: { url: () => string }) => {
            const url = request.url();
            if (url !== fileUrl && /^(?:https?|file):/.test(url)) externalRequests.push(url);
        };
        page.on("request", observeRequest);
        await page.context().setOffline(true);
        await page.goto(fileUrl);

        await page.waitForFunction(
            () => !!(window as any).__molsysviewerDocsController,
            { timeout: 60000 },
        );

        const measured = await page.evaluate(async () => {
            const controller = (window as any).__molsysviewerDocsController;
            const canvas3d: any = controller?.plugin?.canvas3d;
            const wait = (ms: number) => new Promise(r => setTimeout(r, ms));

            const sample = () => {
                const state = canvas3d.camera.state;
                const sceneRadius = (canvas3d.boundingSphere?.radius ?? 0)
                    * (canvas3d.props?.sceneRadiusFactor ?? 1);
                return {
                    radiusMax: state.radiusMax,
                    sceneRadius,
                    distance: Math.hypot(
                        state.position[0] - state.target[0],
                        state.position[1] - state.target[1],
                        state.position[2] - state.target[2],
                    ),
                };
            };

            const deadline = Date.now() + 45000;
            let last = null as null | ReturnType<typeof sample>;
            while (Date.now() < deadline) {
                if (canvas3d && (canvas3d.boundingSphere?.radius ?? 0) > 0) {
                    last = sample();
                    // Framed is `radiusMax` agreeing with the scene radius; the
                    // controller uses the same test, for the same reason.
                    if (Math.abs(last.radiusMax - last.sceneRadius) / last.sceneRadius < 0.1) {
                        // Hold, so a transient agreement cannot pass for a settled one.
                        await wait(2000);
                        return { ...sample(), sawContent: true };
                    }
                }
                await wait(200);
            }
            return last ? { ...last, sawContent: true } : { sawContent: false };
        });

        assert.ok(measured.sawContent, "the exported page never produced a scene with content");
        const { radiusMax, sceneRadius, distance } = measured as any;
        console.log(
            `[E2E exported-page-framing]   radiusMax=${radiusMax.toFixed(2)} `
            + `sceneRadius=${sceneRadius.toFixed(2)} distance=${distance.toFixed(1)}`,
        );

        assert.ok(sceneRadius > 0, "the scene reported no radius");
        assert.ok(
            Math.abs(radiusMax - sceneRadius) / sceneRadius < 0.1,
            `the exported page never framed its scene: radiusMax ${radiusMax} against a scene `
            + `radius of ${sceneRadius}. ${radiusMax === MOLSTAR_DEFAULT_RADIUS_MAX
                ? "That is Mol*'s default, i.e. a camera that never framed anything."
                : ""}`,
        );
        assert.ok(
            distance < sceneRadius * 6,
            `framed, then left at distance ${distance} from a scene of radius ${sceneRadius}`,
        );

        const afterRepresentationChange = await page.evaluate(async () => {
            const controller = (window as any).__molsysviewerDocsController;
            const handleMessage = (window as any).__molsysviewerDocsHandleMessage;
            const wait = (ms: number) => new Promise(r => setTimeout(r, ms));
            const representationNames = () => Array.from(
                (controller as any).state?.globalReprs ?? [],
            ).map((ref: any) => controller.plugin.state.data.cells.get(ref))
                .filter(Boolean)
                .map((cell: any) => cell.transform?.params?.type?.name)
                .filter((name: any) => typeof name === "string");

            await handleMessage({
                op: "set_whole_representation",
                representation: "spacefill",
                preset: null,
                params: {},
            });

            const deadline = Date.now() + 30000;
            while (Date.now() < deadline && !representationNames().includes("spacefill")) {
                await wait(100);
            }
            await wait(1000);

            const canvas3d: any = controller.plugin.canvas3d;
            const state = canvas3d.camera.state;
            const changedSceneRadius = (canvas3d.boundingSphere?.radius ?? 0)
                * (canvas3d.props?.sceneRadiusFactor ?? 1);
            return {
                representationNames: representationNames(),
                sceneRadius: changedSceneRadius,
                distance: Math.hypot(
                    state.position[0] - state.target[0],
                    state.position[1] - state.target[1],
                    state.position[2] - state.target[2],
                ),
            };
        });

        assert.deepStrictEqual(
            afterRepresentationChange.representationNames,
            ["spacefill"],
            "the exported page did not replace the rendered whole representation",
        );
        assert.ok(
            afterRepresentationChange.sceneRadius > 0
                && afterRepresentationChange.distance < afterRepresentationChange.sceneRadius * 6,
            "the exported page lost usable framing after changing the whole representation",
        );

        assert.deepStrictEqual(errors, [], "the exported page raised errors while framing");
        assert.deepEqual(externalRequests, [], "the standalone file requested a network or sibling asset");
        page.off("request", observeRequest);
        await page.context().setOffline(false);
        console.log("[E2E exported-page-framing]   initial and post-representation framing are usable");
        await checkActualArtifacts(page, workspace);
    } finally {
        await browser.close();
    }

    console.log("[E2E exported-page-framing] passed");
}

withFixtureWorkspace("exported-page-framing", run).catch(error => {
    console.error(error);
    process.exit(1);
});
