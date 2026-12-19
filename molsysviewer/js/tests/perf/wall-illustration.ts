/** Disposable 181L print experiment. Use native canvas settings and observe the actual SSGI pass. */
import assert from "node:assert/strict";
import type { Page } from "playwright";

type Recipe = {
    fill: { ambient: number; diffuse: number } | null;
    outline: { threshold: number; color: number; includeTransparent: boolean } | null;
    ignoreOutline: boolean;
    scales: Record<number, number>;
};

export async function illustrated<T>(page: Page, recipe: Recipe, ppi: number, capture: () => Promise<T>) {
    const original = await page.evaluate(() => {
        const w = window as any, cv = w.c.plugin.canvas3d;
        w.artSettings = () => {
            const { renderer, postprocessing, illumination } = cv.props;
            const { light, ambientIntensity } = renderer;
            return structuredClone({
                renderer: { light, ambientIntensity },
                postprocessing: { outline: postprocessing.outline },
                illumination: { ignoreOutline: illumination.ignoreOutline },
            });
        };
        return w.artSettings();
    });
    try {
        await page.evaluate(async ({ recipe, ppi }) => {
            const w = window as any, c = w.c, cv = c.plugin.canvas3d;
            const options = w.artSettings();
            if (recipe.fill) {
                if (options.renderer.light.length !== 1) throw new Error("Unexpected light count");
                options.renderer.ambientIntensity = recipe.fill.ambient;
                options.renderer.light[0].intensity = recipe.fill.diffuse;
            }
            if (recipe.outline) {
                options.postprocessing.outline = { name: "on", params: { ...recipe.outline, scale: recipe.scales[ppi] } };
            }
            options.illumination.ignoreOutline = recipe.ignoreOutline;
            cv.setProps(options);
            await w.draw();
            // Accessing the screenshot getter during tracing would reset its settings.
            const pass = c.plugin.helpers.viewportScreenshot.imagePass;
            w.artReceipt = () => {
                const { light, ambientIntensity, ambientColor } = pass.renderer.props;
                const props = pass.props, values = pass.illuminationPass.composeRenderable.values;
                if (!props.illumination.enabled || !props.transparentBackground) throw new Error("Wrong native pass");
                const enabled = !!values.dOutlineEnable.ref.value;
                const outline = props.postprocessing.outline;
                const ignoreOutline = props.illumination.ignoreOutline;
                if (enabled !== (outline.name === "on" && !ignoreOutline)) throw new Error("Unexpected outline state");
                return structuredClone({
                    light, ambientIntensity, ambientColor, outline, ignoreOutline,
                    antialiasing: props.postprocessing.antialiasing, pixelRatio: cv.webgl.pixelRatio,
                    radius: enabled ? values.dOutlineScale.ref.value : null,
                    transparent: enabled ? !!values.dTransparentOutline.ref.value : null,
                });
            };
        }, { recipe, ppi });
        return await capture();
    } finally {
        const restored = await page.evaluate(async original => {
            const w = window as any;
            delete w.artReceipt;
            w.c.plugin.canvas3d.setProps(original);
            await w.draw();
            const result = w.artSettings();
            delete w.artSettings;
            return result;
        }, original);
        assert.deepEqual(restored, original);
    }
}
