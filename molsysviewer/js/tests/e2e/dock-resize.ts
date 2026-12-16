import assert from "node:assert/strict";
import type { Page } from "playwright";

/** Check the actual Mol* surface and a work-plane overlay across a reversal. */
export async function checkDockResize(page: Page): Promise<void> {
    const result = await page.evaluate(async () => {
        const c = (window as any).__controller;
        const cv = c.plugin.canvas3d;
        const host: HTMLElement = c.canvasHost;
        const canvas: HTMLCanvasElement = c.plugin.canvas3dContext.canvas;
        if (c.groupPanel.isExpanded() || c.canvasInsetAnimFrame !== null) throw Error("Expected a closed dock");
        const startWidth = host.offsetWidth;
        const endWidth = startWidth - c.groupPanel.panelContentWidth;
        const ratio = cv.input.pixelRatio;
        const camera = cv.camera.getSnapshot();
        const target = Array.from(camera.target) as number[];
        const structure = c.getStructureData();
        const frame = c.trajectory.getTrajectoryState().currentFrame;
        await c.handleMessage({
            op: "set_point_placement", placement_id: "dock-resize", structure_index: frame,
            plane: { point: target, normal: target.map((x, i) => camera.position[i] - x), unit: "angstrom" },
        }, { throwOnError: true });
        const overlay = host.querySelector<HTMLElement>("[data-molsysviewer-point-placement]");
        if (!overlay) throw Error("Missing work plane");
        const sizes: number[] = [];
        const observe = () => {
            const width = host.offsetWidth;
            if (width !== canvas.clientWidth || Math.round(width * ratio) !== canvas.width
                || width !== overlay.offsetWidth || host.offsetHeight !== canvas.clientHeight
                || Math.round(host.offsetHeight * ratio) !== canvas.height) {
                throw Error("Host, overlay and canvas dimensions disagree: " +
                    [width, overlay.offsetWidth, canvas.clientWidth, canvas.width, ratio]);
            }
            sizes.push(width);
        };
        const slide = async (expanded: boolean, interrupt = false) => {
            const start = performance.now();
            // A software draw may outlast a slide. Queue these before the
            // controller's callbacks to sample two precise points in time
            // while keeping real animation frames, layout and Mol* resizing.
            if (interrupt) requestAnimationFrame(now => {
                c.canvasInsetStart = now + 5;
                requestAnimationFrame(next => {
                    c.canvasInsetStart = next - c.canvasInsetDuration / 2;
                });
            });
            c.groupPanel.setExpanded(expanded);
            do {
                const timestamp = await new Promise<number>(requestAnimationFrame);
                if (performance.now() - start > 5000) throw Error("Studio resize stalled");
                observe();
                if (interrupt && timestamp < c.canvasInsetStart && host.offsetWidth !== startWidth) {
                    throw Error("Early frame resized the canvas to " + host.offsetWidth);
                }
                if (interrupt && host.offsetWidth < startWidth && c.canvasInsetAnimFrame !== null) return;
            } while (c.canvasInsetAnimFrame !== null || c.groupPanel.root.getAnimations().length);
        };
        await slide(true, true);
        const reversedAt = sizes.length;
        await slide(false);
        const closed = sizes.length;
        await slide(true);
        const viewport = await (window as any).Harness.readCanvasDraw(cv,
            () => [cv.camera.viewport.width, cv.camera.viewport.height], 10000);
        if (structure !== c.getStructureData() || c.trajectory.getTrajectoryState().currentFrame !== frame) {
            throw Error("A dock slide changed the displayed structure");
        }
        const rect = canvas.getBoundingClientRect();
        const x = rect.left + rect.width / 2, y = rect.top + rect.height / 2;
        return { sizes, reversedAt, closed, startWidth, endWidth, ratio, viewport, target, frame, x, y,
            surface: [canvas.width, canvas.height], hit: document.elementFromPoint(x, y) === overlay };
    });
    const { sizes, reversedAt, closed, startWidth, endWidth, ratio, target, frame, x, y } = result;
    assert.equal(ratio, 1.25);
    assert.equal(sizes[0], startWidth);
    assert.ok(sizes[reversedAt - 1] > endWidth && sizes[reversedAt - 1] < startWidth, JSON.stringify(result));
    assert.ok(sizes.every(w => w >= endWidth && w <= startWidth), JSON.stringify(sizes));
    for (const [from, to, direction] of [[0, reversedAt, -1], [reversedAt - 1, closed, 1], [closed - 1, sizes.length, -1]]) {
        for (let i = from + 1; i < to; i++) assert.ok((sizes[i] - sizes[i - 1]) * direction >= 0, JSON.stringify(sizes));
    }
    assert.equal(sizes[closed - 1], startWidth);
    assert.equal(sizes.at(-1), endWidth);
    assert.deepEqual(result.viewport, result.surface);
    assert.ok(result.hit);
    await page.mouse.click(x, y);
    const ghost = await page.locator("[data-molsysviewer-placement-ghost]").boundingBox();
    assert.ok(ghost && Math.abs(ghost.x + ghost.width / 2 - x) <= 1 && Math.abs(ghost.y + ghost.height / 2 - y) <= 1);
    await page.getByRole("button", { name: "Confirm point" }).click();
    const point = await page.evaluate(() => (window as any).__messages.find((m: any) =>
        m.event === "point_placement_confirmed" && m.placement_id === "dock-resize"));
    assert.equal(point.structure_index, frame);
    assert.equal(point.unit, "angstrom");
    assert.ok(target.every((v, i) => Math.abs(v - point.position[i]) < 0.05), JSON.stringify({ target, point }));
    await page.evaluate(() => (window as any).__controller.groupPanel.setExpanded(false));
    await page.waitForFunction(() => {
        const c = (window as any).__controller;
        return c.canvasInsetAnimFrame === null && !c.groupPanel.root.getAnimations().length;
    });
    console.log("[E2E] Dock widths at 1.25x", JSON.stringify({ sizes, reversedAt, closed, surface: result.surface }));
}
