import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import type { Page } from "playwright";

export const pngButton = (page: Page) => page.getByRole("button", { name: "Download PNG Image", exact: true });
export const status = (page: Page) => page.locator("[data-molsysviewer-export-image-status]");

export async function openExport(page: Page) {
    await page.evaluate(() => {
        const c = (window as any).__mirrorController;
        c.setPanelMode("navigate", true); c.groupPanel.openSection("export");
    });
    await pngButton(page).waitFor();
}

export async function detach(source: Page) {
    await openExport(source);
    const opened = source.waitForEvent("popup");
    await source.getByTitle("Popout panel to external window", { exact: true }).click();
    const panel = await opened;
    await panel.locator("#molsysviewer-loading").waitFor({ state: "hidden" });
    await panel.waitForFunction(() => !!(window as any).__mirrorController);
    await openExport(panel);
    assert.match(await panel.locator("[data-molsysviewer-export-dimensions]").innerText(), /originating canvas/);
    return panel;
}

export async function nativeState(page: Page) {
    return page.evaluate(() => {
        const c = (window as any).__mirrorController, gl = c.plugin.canvas3d.webgl.gl;
        return { atoms: c.getStructureData()?.elementCount ?? 0, representations: c.plugin.canvas3d.reprCount.value,
            size: [gl.drawingBufferWidth, gl.drawingBufferHeight], animating: c.plugin.animationLoop.isAnimating,
            camera: c.getCameraSnapshot(), frame: c.trajectory.getTrajectoryState().currentFrame,
            background: c.plugin.canvas3d.props.renderer.backgroundColor,
            screenshot: c.plugin.helpers.viewportScreenshot?.values };
    });
}

export async function decode(page: Page, uri: string) {
    const decoded = await page.evaluate(async uri => {
        const image = new Image(); image.src = uri; await image.decode();
        const canvas = document.createElement("canvas"); canvas.width = image.width; canvas.height = image.height;
        const ctx = canvas.getContext("2d")!; ctx.drawImage(image, 0, 0);
        const bytes = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
        let visible = 0, transparent = 0, binary = "";
        for (let i = 3; i < bytes.length; i += 4) { if (bytes[i]) visible++; else transparent++; }
        for (let i = 0; i < bytes.length; i += 8192) binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
        return { width: image.width, height: image.height, visible, transparent, pixels: btoa(binary) };
    }, uri);
    const { pixels, ...summary } = decoded;
    return { ...summary, sha256: createHash("sha256").update(Buffer.from(pixels, "base64")).digest("hex") };
}
