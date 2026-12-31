/** Clock the real Movie capture requests in the notebook's browser clock. */
import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import { join } from "node:path";
import { checkedMovieStorySample } from "../molsysviewer/js/tests/e2e/movie-story-scenario.mjs";

function observe({id, hydrogen, acceptor}) {
    const c = window.__movieStoryController;
    const model = c.model, canvas = c.plugin.canvas3d, gl = canvas.webgl.gl;
    const surface = c.plugin.canvas3dContext.canvas;
    const original = model.send;
    const requests = new Map();
    const rows = [];
    let lastDraw;
    const drawn = canvas.didDraw.subscribe(() => {
        lastDraw = { at: performance.now(), frame: c.trajectory.getTrajectoryState().currentFrame };
    });
    const receive = event => {
        const msg = event?.payload ?? event;
        if (msg.op !== "request_visual_state") return;
        requests.set(msg.request_id, { request: performance.now(), preview: !!msg.movie_preview });
    };
    model.on("msg:custom", receive);
    model.send = function(event, ...args) {
        const msg = event?.payload ?? event;
        if (msg.event === "visual_state_snapshot") {
            const row = requests.get(msg.request_id);
            if (!row || !msg.ok || msg.capture_version !== 2) throw Error("Unmatched Movie acknowledgement");
            requests.delete(msg.request_id);
            const plot = document.querySelector('[data-molsysviewer-plot-navigation="candidate-distance"] input');
            const ref = c.interactions.refs.get("contacts");
            const repr = ref && c.plugin.state.data.cells.get(ref)?.obj?.data?.repr;
            const shape = repr?.getAllLoci().find(l => l.shape)?.shape;
            const measure = c.measurements.specsByTag.get("candidate-distance");
            const interaction = c.interactions.summaries.find(r => r.tag === "contacts");
            const reply = performance.now();
            const structure = c.getStructureData();
            const positions = [hydrogen, acceptor].map(index => {
                for (const unit of structure.units) {
                    const source = unit.model.atomicHierarchy.atomSourceIndex;
                    const atom = unit.elements.find(i => source.value(i) === index);
                    if (atom !== undefined) return unit.conformation.position(atom, [0, 0, 0]);
                }
                throw Error("Missing measurement atom");
            });
            rows.push({ ...row, draw: lastDraw, reply, frame: msg.structure_index, positions,
                nextTime: msg.movie_next_sample?.time_ms, nextFrame: msg.movie_next_sample?.structure_index,
                plot: Number(plot.value), readout: plot.getAttribute("aria-valuetext"),
                distance: c.measurements.computeMeasurementValue(measure.options.picks_atom_indices, measure.options),
                status: interaction.status, count: interaction.n_observations,
                links: shape?.sourceData.links?.length ?? 0,
                active: !c.disposed && surface.isConnected && !gl.isContextLost() && model.get("runtime_viewer_id") === id,
                bytes: Object.values(canvas.webgl.resources.getByteCounts()).reduce((a,b) => a + b, 0) });
        }
        return original.call(this, event, ...args);
    };
    window.movieTrace = {
        take() {
            if (requests.size) throw Error("Pending capture");
            return rows.splice(0);
        },
        stop() {
            model.off("msg:custom", receive);
            model.send = original;
            drawn.unsubscribe();
            delete window.movieTrace;
        },
    };
    return { runtime: model.get("runtime_bundle_digest"), size: [surface.width, surface.height],
        renderer: gl.getParameter(gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL),
        viewport: [innerWidth, innerHeight, devicePixelRatio], samples: canvas.props.multiSample.mode };
}

export async function measure(page, operation, kernel, output, id) {
    await page.waitForSelector('[data-molsysviewer-plot-navigation="candidate-distance"] input');
    const metadata = await operation({action: "metadata"});
    const {hydrogen, acceptor} = metadata.context;
    const scene = await page.evaluate(observe, {id, hydrogen, acceptor});
    assert.equal(scene.runtime, metadata.origin.runtime);
    if (process.env.MOLSYSVIEWER_TIMING_VULKAN === "1") assert.match(scene.renderer, /Vulkan.*NVIDIA.*RTX 2080 Ti/);
    const runs = [];
    try {
        const times = [1000, 1500, 2000, 2500, 2000, 1500];
        for (let i = 0; i < 104; i++) {
            const action = i < 102 ? "seek" : i === 102 ? "play" : "pause";
            const time = action === "seek" ? times[i % times.length] : 0;
            const start = await page.evaluate(() => performance.now());
            const result = await operation({action, time_ms: time});
            const {end, rows} = await page.evaluate(() => ({end: performance.now(), rows: window.movieTrace.take()}));
            const sample = result.sample;
            assert.ok(result.scientific_unchanged && !result.scientific_calls_during_playback.length);
            assert.ok(rows.length && rows.every(r => r.active && r.frame === r.plot && r.draw.frame === r.frame));
            for (const row of rows) {
                assert.ok(row.request <= row.draw.at && row.draw.at <= row.reply);
                assert.ok(Math.abs(row.distance - metadata.context.distances_nm[row.frame] * 10) < 1e-4);
                assert.equal(row.status, row.frame === 2 ? "unevaluated" : "evaluated");
                assert.equal(row.count, row.frame === 0 ? 1 : 0);
                assert.equal(row.links, row.count);
            }
            assert.equal(rows.at(-1).frame, sample.structure_index);
            if (action === "seek") {
                assert.equal(rows.length, 1);
                assert.equal(sample.time_ms, time);
            } else if (action === "play") assert.equal(sample.time_ms, 3000);
            else assert.equal(result.pending, 0);
            const expected = metadata.expected[sample.time_ms] ??
                (await operation({action: "metadata", sample_times: [sample.time_ms]})).samples[0];
            const native = await checkedMovieStorySample(page, expected);
            runs.push({action, start, end, rows, sample, native, expected});
            if (i % 10 === 0 || action !== "seek") console.log(action, i, Math.round(end-start), rows.length);
        }
        await page.waitForTimeout(1000);
        assert.deepEqual(await page.evaluate(() => window.movieTrace.take()), []);
        const settled = await kernel("print('MSV_CAPTURE_JSON '+json.dumps([view.player.index, view.movie._playback is None, len(view._frontend_requests._pending)]))");
        assert.deepEqual(settled, [runs.at(-1).sample.structure_index, true, 0]);
        await writeFile(join(output, "movie-timing.json"), JSON.stringify({scene, metadata, runs, settled}));
    } finally {
        await page.evaluate(() => window.movieTrace.stop());
    }
}
