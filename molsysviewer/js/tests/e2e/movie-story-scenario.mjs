import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";

const times = [0, 500, 1000, 1500, 2000, 2500];

async function native(page) {
    return page.evaluate(() => {
        const c = window.__movieStoryController ?? window.__mirrorController ?? window.__molsysviewerDocsController;
        const representations = (kind, tag) => [...(c.state.tagIndex.get(c.state.taggedKey(kind, tag)) ?? [])]
            .map((ref) => c.plugin.state.data.cells.get(ref)).filter((cell) => cell?.obj?.data?.repr);
        const visible = (kind, tag) => representations(kind, tag)
            .some((cell) => cell.obj.data.repr.renderObjects.some((object) => object.state.visible));
        const region = (tag) => { const entry = c.state.regionIndex.get(tag);
            const cells = entry.representations.map((ref) => c.plugin.state.data.cells.get(ref));
            return { visible: cells.some((cell) => cell.obj.data.repr.renderObjects.some((obj) => obj.state.visible)),
                representation: cells[0].params.values.type.name, alpha: cells[0].obj.data.repr.props.alpha }; };
        const phase = representations("annotation", "phase").flatMap((cell) => [cell.obj.data.repr.props.customText,
            ...cell.obj.data.repr.getAllLoci().map((loci) => loci.shape?.sourceData?.text)]).find((v) => typeof v === "string");
        const interaction = c.interactions.summaries.find((row) => row.tag === "contacts");
        const ref = c.interactions.refs.get("contacts");
        const repr = ref ? c.plugin.state.data.cells.get(ref)?.obj?.data?.repr : undefined;
        const shape = repr?.getAllLoci().find((loci) => loci.shape)?.shape;
        const light = c.plugin.canvas3d.props.renderer;
        const measure = c.measurements.specsByTag.get("candidate-distance");
        return { frame: c.trajectory.getTrajectoryState().currentFrame, camera: c.getCameraSnapshot(),
            ligand: region("ligand"), pocket: region("pocket"), phase,
            labelVisible: visible("annotation", "ligand-label"), measurementVisible: visible("measurement", "candidate-distance"),
            measurementAngstrom: c.measurements.computeMeasurementValue(measure.options.picks_atom_indices, measure.options),
            interaction: { status: interaction.status, count: interaction.n_observations,
                sourceHidden: interaction.hidden, visible: !!repr?.renderObjects.some((object) => object.state.visible),
                links: shape?.sourceData.links ?? [], observations: shape?.sourceData.interaction?.observations ?? [] },
            lighting: { ambient: light.ambientIntensity, diffuse: light.light[0].intensity },
            plotIndex: document.querySelector('[data-molsysviewer-plot-navigation="candidate-distance"] input').value };
    });
}

function check(actual, expected) {
    const sample = expected.sample;
    const visible = (domain, tag) => sample.visibility.find((row) => row.domain === domain && row.tag === tag).visible;
    const appearance = (domain, tag, property) => sample.appearance.find((row) => row.domain === domain && row.tag === tag && row.property === property).value;
    assert.equal(actual.frame, sample.structure_index);
    for (const axis of ["position", "target", "up"]) sample.camera[axis].forEach((value, index) => {
        assert.ok(Math.abs(actual.camera[axis][index] - value) < 1e-5, `${axis}[${index}]`);
    });
    assert.equal(actual.ligand.visible, visible("region", "ligand"));
    assert.equal(actual.pocket.visible, visible("region", "pocket"));
    assert.equal(actual.labelVisible, visible("annotation", "ligand-label"));
    assert.equal(actual.measurementVisible, visible("measurement", "candidate-distance"));
    assert.ok(Math.abs(actual.measurementAngstrom - expected.measurement_nm * 10) < 1e-4, "native measurement uses current coordinates and angstroms");
    assert.equal(actual.ligand.representation, appearance("region", "ligand", "representation"));
    const alpha = sample.appearance.find(row => row.domain === "region" && row.tag === "ligand" && row.property === "alpha");
    if (alpha) assert.ok(Math.abs(actual.ligand.alpha - alpha.value) < 1e-7, "native ligand opacity");
    assert.equal(actual.phase, appearance("annotation", "phase", "text"));
    assert.equal(actual.plotIndex, String(sample.structure_index));
    const light = appearance("scene", null, "lighting");
    assert.ok(Math.abs(actual.lighting.ambient - light.ambient) < 1e-7);
    assert.ok(Math.abs(actual.lighting.diffuse - light.diffuse) < 1e-7);
    assert.equal(actual.interaction.status, expected.interaction.status);
    assert.equal(actual.interaction.count, expected.interaction.n_observations);
    // Offline series retain source/baseline intent. Movie visibility is an
    // override applied to native cells; assert the physical rendering itself.
    assert.equal(actual.interaction.visible, visible("interaction", "contacts") && expected.interaction.links.length > 0,
        `physical interaction visibility at ${sample.time_ms} ms`);
    assert.equal(actual.interaction.links.length, expected.interaction.links.length);
    expected.interaction.links.forEach((link, index) => {
        assert.equal(actual.interaction.observations[index].occurrence_index, link.occurrence_index);
        for (const [axis, field] of [["start", "start"], ["end", "end"]]) link[axis].forEach((value, i) => {
            assert.ok(Math.abs(actual.interaction.links[index][field][i] - value * 10) < 1e-5, "native link endpoints use angstroms");
        });
    });
}

export async function checkedMovieStorySample(page, expected) {
    const received = await native(page);
    check(received, expected);
    return received;
}

async function capture(page) {
    return page.evaluate(async () => {
        const c = window.__movieStoryController ?? window.__mirrorController;
        return c.getImageDataUri({ width: 1280, height: 720, transparent: false, preset: "current", sampleLevel: 0, signal: new AbortController().signal,
            movieOverlays: c.snapshotMovieOverlays(1280, 720, [
                { kind: "trajectory_plot", tag: "candidate-distance" }, { kind: "colour_legend", tag: "colour-legend" },
            ]) });
    });
}

export async function receiveMovieStory(page, operation, setStage = () => {}) {
    setStage("Movie story authoring");
    await page.waitForSelector('[data-molsysviewer-plot-navigation="candidate-distance"]');
    await page.locator('[data-molsysviewer-datacard="candidate-distance"]').evaluate((el) => {
        el.style.left = "14px"; el.style.top = `${el.parentElement.clientHeight - el.getBoundingClientRect().height - 14}px`;
    });
    // Use actual Studio forms to refine the Python-authored story, then
    // consume the newly accepted recipe through all other public paths.
    await page.evaluate(() => { const c = (window.__movieStoryController ?? window.__mirrorController);
        c.setPanelMode("navigate", true); c.groupPanel.setExpanded(true); c.groupPanel.openSection("movie"); });
    await page.getByRole("tab", { name: "Timeline", exact: true }).waitFor();
    await page.locator('[data-molsysviewer-movie-track="phase"]').click();
    await page.locator('[data-molsysviewer-movie-key="1000"]')
        .getByRole("button", { name: "Edit phase key at 1 seconds (1000 ms)", exact: true }).click();
    assert.equal(await page.getByLabel("Key time (seconds)", { exact: true }).inputValue(), "1");
    await page.getByLabel("Text", { exact: true }).fill("Relaxed Buch candidates: H-A <= 0.40 nm");
    await page.getByRole("button", { name: "Save key", exact: true }).click();
    await page.waitForFunction(() => { const p = (window.__movieStoryController ?? window.__mirrorController).groupPanel.moviePanel;
        return p?.state && !p.state.busy && p.pending === null; });
    const metadata = await operation({ action: "metadata" });
    assert.equal(metadata.recipe.tracks.find((track) => track.tag === "phase").keys[0].value,
        "Relaxed Buch candidates: H-A <= 0.40 nm");
    await page.getByRole("tab", { name: "Preview", exact: true }).click();
    await page.getByLabel("Movie time (seconds)", { exact: true }).fill("1");
    await page.getByRole("button", { name: "Go to time", exact: true }).click();
    await page.waitForFunction(() => { const p = (window.__movieStoryController ?? window.__mirrorController).groupPanel.moviePanel;
        return p?.state && !p.state.busy && p.pending === null; });
    check(await native(page), metadata.expected[1000]);
    await page.evaluate(() => (window.__movieStoryController ?? window.__mirrorController).setPanelMode("navigate", false));
    setStage("Movie story preview");
    const references = [], snapshots = [];
    for (const time of [...times, 2000, 1000, 0]) {
        await operation({ action: "seek", time_ms: time });
        const observed = await native(page); check(observed, metadata.expected[time]);
        snapshots.push({ time, observed });
        if (references.length < 6) references.push(await capture(page));
    }
    await operation({ action: "references", images: references });
    const played = await operation({ action: "play" }); assert.equal(played.sample.time_ms, 3000);
    check(await native(page), metadata.expected[3000]);
    setStage("Movie story media");
    const exports = [];
    for (const suffix of [".zip", ".mp4", ".webm"]) exports.push(await operation({ action: "export", suffix }));
    setStage("Movie story save");
    await operation({ action: "seek", time_ms: 2000 });
    const saved = await operation({ action: "save" }); assert.equal(saved.frame, 2);
    await operation({ action: "export", suffix: ".html" });
    return { metadata, snapshots, exports };
}

export async function receiveRestoredMovieStory(page, operation, metadata) {
    const restored = await operation({ action: "metadata" });
    assert.equal(restored.frame, 2); assert.deepEqual(restored.recipe, metadata.recipe);
    assert.equal(restored.origin.analysis_signature, metadata.origin.analysis_signature);
    assert.deepEqual(restored.origin.analysis_signatures, metadata.origin.analysis_signatures);
    for (const time of [2000, 1500, 1000, 2500, 0]) {
        await operation({ action: "seek", time_ms: time }); check(await native(page), metadata.expected[time]);
    }
    return restored;
}

export async function receiveOfflineMovieStory(page, path, metadata) {
    await page.context().setOffline(true);
    const requests = []; page.on("request", request => { if (/^https?:/.test(request.url())) requests.push(request.url()); });
    await page.goto(pathToFileURL(path).href);
    await page.waitForFunction(() => document.querySelector('[data-molsysviewer-movie-ready="true"]'), undefined, { timeout: 45000 });
    for (const time of [...times, 2000, 1000, 0]) {
        await page.evaluate(async value => window.__molsysviewerDocsMovie.seek(value), time);
        check(await native(page), metadata.expected[time]);
    }
    await page.getByRole("button", { name: "Play", exact: true }).click();
    await page.waitForFunction(() => { const state = window.__molsysviewerDocsMovie.state;
        return state.time_ms === 3000 && !state.playing; }, undefined, { timeout: 30000 });
    check(await native(page), metadata.expected[3000]);
    assert.deepEqual(requests, []);
}
