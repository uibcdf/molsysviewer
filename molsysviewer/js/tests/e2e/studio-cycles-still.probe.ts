import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { setTimeout as pause } from "node:timers/promises";
import { chromium } from "./e2e-browser";
import { withFixtureWorkspace } from "./fixture-workspace";
import { PythonFixtureBridge } from "./python-fixture-bridge";
import { captureCanvasPopupControllers, mountCanvasPopupFixture } from "./canvas-popup-fixture";
import { nativeState, openExport } from "./studio-image-tools";

const dir = dirname(fileURLToPath(import.meta.url));
const selector = "[data-molsysviewer-cycles-still]";

async function run() {
    const data = process.env.MOLSYSVIEWER_RENDERING_DATA;
    const blender = process.env.MOLSYSVIEWER_181L_BLENDER;
    assert.ok(data && blender, "Select the frozen 181L data and verified Blender executable");
    const base = resolve(data, "qualification/pre-1.0");
    const output = process.env.MOLSYSVIEWER_STUDIO_CYCLES_EVIDENCE;
    await withFixtureWorkspace("studio-cycles-still", async workspace => {
        const browser = await chromium.launch();
        const bridge = new PythonFixtureBridge(resolve(dir, "studio-cycles-still-bridge.py"), resolve(dir, "../../../.."), 90000, {
            args: [
                "--session", resolve(base, "2026-12-15-181l-publication/publication-egl/181L-publication.msv"),
                "--project", resolve(base, "2026-12-20-181l-editable-blender/181L.blend"),
                "--blender", blender,
                "--optix-png", resolve(base, "2026-12-20-181l-cycles-optix/181L-optix.png"),
                "--optix-receipt", resolve(base, "2026-12-20-181l-cycles-optix/render.json"),
            ],
        });
        let release: (() => Promise<void>) | undefined;
        try {
            const page = await browser.newPage({ viewport: { width: 1360, height: 900 }, acceptDownloads: true });
            const errors: string[] = [];
            page.on("pageerror", error => errors.push(error.message));
            release = await mountCanvasPopupFixture(page, bridge, {
                trajectoryLabel: null,
                beforeRender: async page => {
                    await page.locator("#notebook").evaluate((element: HTMLElement) => {
                        Object.assign(element.style, { width: "1320px", height: "848px" });
                    });
                },
            });
            await captureCanvasPopupControllers(page);
            await page.waitForFunction(() => {
                const c = (window as any).__mirrorController;
                return c?.getStructureData()?.elementCount === 1441
                    && c.getCameraSnapshot().position[0] === 32 && !c.plugin.canvas3d.camera.transition.inTransition;
            });
            await openExport(page);
            const before = await nativeState(page);
            assert.deepEqual(before.camera.position, [32, -5, 60]);
            const setCamera = async (camera: typeof before.camera) => {
                await page.evaluate(async pose => {
                    const c = (window as any).__mirrorController;
                    await c.setCameraSnapshot(pose, 0);
                }, camera);
                await page.waitForFunction(expected => {
                    const c = (window as any).__mirrorController;
                    return !c.plugin.canvas3d.camera.transition.inTransition
                        && c.getCameraSnapshot().position.every((v: number, i: number) => Math.abs(v - expected[i]) < 1e-5);
                }, camera.position);
            };
            const start = page.getByRole("button", { name: "Render with Cycles (CPU)" });
            const inspect = () => bridge.request([{ cycles_fixture: "inspect" }]);
            const phase = (expected: string, timeout = 15_000) =>
                page.locator(`[data-molsysviewer-cycles-phase="${expected}"]`).waitFor({ timeout });
            const waitForChild = async () => {
                const deadline = performance.now() + 6000;
                do {
                    const running = (await inspect()).children;
                    if (running.length) return running;
                    await pause(35);
                } while (performance.now() < deadline);
                throw new Error("No real Blender process was observed");
            };
            const capture = { ...before.camera, position: [37, -2, 60], up: [0, 1, 0] };
            await setCamera(capture);
            const frozen = (await nativeState(page)).camera;
            await start.click();
            await phase("rendering");
            const firstChild = await waitForChild();
            const rotation = { ...before.camera, position: [57, 19, 53], up: [0, 1, 0] };
            await setCamera(rotation);
            const moved = await nativeState(page);
            assert.notDeepEqual(moved.camera.position, before.camera.position);
            assert.equal(await page.locator(`${selector} img`).count(), 0);
            const movedWhileRendering = (await inspect()).children.some((pid: number) => firstChild.includes(pid));
            assert.ok(movedWhileRendering, "The live camera must move before the CPU render finishes");
            await phase("complete", 90_000);
            const cpu = (await inspect()).receipt;
            assert.equal(cpu.source.source_frame, 0);
            assert.equal(cpu.device, "CPU");
            assert.equal(cpu.samples, 96);
            assert.deepEqual(cpu.live_camera, Object.fromEntries(
                ["position", "target", "up", "mode", "fov"].map(key => [key, frozen[key]])));
            assert.equal(cpu.source_session_sha256, createHash("sha256").update(await readFile(
                resolve(base, "2026-12-15-181l-publication/publication-egl/181L-publication.msv"))).digest("hex"));

            async function check(receipt: any, device: string) {
                const still = page.locator(selector);
                await still.waitFor();
                await page.waitForFunction(sha => document.querySelector("[data-molsysviewer-cycles-sha256]")
                    ?.getAttribute("data-molsysviewer-cycles-sha256") === sha, receipt.png_sha256);
                assert.match(await still.locator("[data-molsysviewer-cycles-device]").innerText(), new RegExp(device));
                assert.match(await still.locator("[data-molsysviewer-cycles-camera]").innerText(), /181L publication camera.*source frame 0/);
                const image = await still.locator("img").evaluate((img: HTMLImageElement) => ({
                    url: img.src, size: [img.naturalWidth, img.naturalHeight],
                }));
                assert.deepEqual(image.size, [800, 600]);
                assert.equal(createHash("sha256").update(Buffer.from(image.url.split(",")[1], "base64")).digest("hex"), receipt.png_sha256);
                const matrix = (await still.locator("[data-molsysviewer-cycles-transform]").textContent())!
                    .split("\n").map(row => row.trim().split(/\s+/).map(Number));
                assert.deepEqual(matrix, receipt.camera_world);
                assert.deepEqual((await nativeState(page)).camera, moved.camera);
                return { device, matrix, png_sha256: receipt.png_sha256 };
            }

            const cpuResult = await check(cpu, "CPU");
            if (output) await page.screenshot({ path: resolve(output, "studio-live-cpu.png") });
            await start.click();
            await phase("rendering");
            const cancelledChildren = await waitForChild();
            await page.getByRole("button", { name: "Cancel Cycles render" }).click();
            await phase("cancelled");
            const cancelled = await inspect();
            assert.deepEqual(cancelled.children, []);
            assert.equal(cancelled.receipt.png_sha256, cpu.png_sha256);
            await check(cpu, "CPU");

            await bridge.request([{ cycles_fixture: "change-scene" }]);
            await start.click();
            await phase("error");
            assert.match(await page.locator(selector).getByRole("status").innerText(), /differs from the prepared Cycles scene/);
            const changed = await inspect();
            assert.deepEqual(changed.children, []);
            assert.equal(changed.receipt.png_sha256, cpu.png_sha256);
            await check(cpu, "CPU");
            const optix = (await bridge.request([{ cycles_fixture: "deliver-optix" }])).receipt;
            const optixResult = await check(optix, "OptiX");
            assert.notDeepEqual(cpuResult.matrix, optixResult.matrix);
            const forward = frozen.target.map((value: number, i: number) => value - frozen.position[i]);
            const length = Math.hypot(...forward);
            const worldForward = [forward[0], -forward[2], forward[1]].map(value => value / length);
            assert.ok(worldForward.every((value, i) => Math.abs(-cpuResult.matrix[i][2] - value) < 1e-6));
            const saved = await inspect();
            assert.equal(saved.stored_preview, false);
            const still = page.locator(selector);
            await still.scrollIntoViewIfNeeded();
            const thumbnail = await still.locator("img").boundingBox();
            assert.ok(thumbnail && thumbnail.height <= 440);
            if (output) await page.screenshot({ path: resolve(output, "studio-optix.png") });
            const download = page.waitForEvent("download");
            await page.getByRole("link", { name: "Download Cycles PNG" }).click();
            const file = await download;
            assert.equal(file.suggestedFilename(), "molsysviewer-cycles.png");
            await file.saveAs(resolve(workspace, "download.png"));
            assert.equal(createHash("sha256").update(await readFile(resolve(workspace, "download.png"))).digest("hex"), optix.png_sha256);
            if (output) {
                await writeFile(resolve(output, "studio-receiving.json"), JSON.stringify({
                    browser: browser.version(), before: before.camera, frozen, moved: moved.camera,
                    after: (await nativeState(page)).camera, movedWhileRendering,
                    cpuReceipt: cpu, cancelledChildren, childrenAfterCancel: cancelled.children,
                    mismatchedSceneRefused: changed.children.length === 0 && changed.receipt.png_sha256 === cpu.png_sha256,
                    results: [cpuResult, optixResult], storedPreview: saved.stored_preview,
                }, null, 2) + "\n");
            }
            await page.getByRole("button", { name: "Dismiss Cycles still" }).click();
            await page.locator(`${selector} img`).waitFor({ state: "detached" });
            assert.deepEqual((await nativeState(page)).camera, moved.camera);
            assert.deepEqual(errors, []);
            console.log("[E2E Cycles Studio] live CPU camera, running child cancelled, changed scene refused, archived OptiX received");
        } finally {
            await release?.();
            await browser.close();
            await bridge.close();
        }
    });
}

await run();
