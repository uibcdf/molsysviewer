/** Exercise a detached Studio download during a real Movie frame on its source. */
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';

async function openExport(target) {
    await target.evaluate(() => {
        const c = window.__captureControllers[0];
        c.setPanelMode('navigate', true);
        c.groupPanel.setExpanded(true);
        c.groupPanel.openSection('export');
    });
}

export async function shareMovieCanvas(page, kernel, report) {
    await openExport(page);
    const opened = page.waitForEvent('popup');
    await page.getByTitle('Popout panel to external window', {exact: true}).first().click();
    const panel = await opened;
    try {
        await panel.waitForFunction(() => !!window.__captureControllers?.[0]);
        await openExport(panel);
        const download = panel.getByRole('button', {name: 'Download PNG Image', exact: true});
        await panel.getByLabel('Resolution Scale', {exact: true}).selectOption('1');
        const saved = [];
        panel.on('download', d => saved.push(d));
        // Preserve the actual pixels and the renderer's exclusive ownership.
        // Delay only settlement of the first native pass, inside its task.
        const pose = await page.evaluate(() => {
            const c = window.__captureControllers[0], pass = c.plugin.helpers.viewportScreenshot.imagePass;
            const original = pass.getImageData;
            const probe = window.__sharedPass = {calls: [], restore: () => {
                pass.getImageData = original;
                probe.release?.();
            }};
            pass.getImageData = async function(...args) {
                const image = await original.apply(this, args);
                probe.calls.push({width: image.width, height: image.height,
                    frame: c.trajectory.getTrajectoryState().currentFrame, camera: c.getCameraSnapshot(),
                    endpoint: c.model.get('runtime_viewer_id')});
                if (probe.calls.length === 1) await new Promise(resolve => { probe.release = resolve; });
                return image;
            };
            return c.getCameraSnapshot();
        });
        await kernel(`_progress = []
view.movie.set_baseline(500, camera=json.loads('${JSON.stringify(pose)}'))
_movie_path = _output / 'held.zip'
_movie = asyncio.create_task(view.movie.export_async(_movie_path, fps=4, width_px=160, height_px=120,
    sample_level=0, timeout=30, on_progress=_progress.append))
print("MSV_CAPTURE_JSON true")`);
        await page.waitForFunction(() => !!window.__sharedPass.release, null, {timeout: 20000});
        await download.click();
        await panel.waitForFunction(() => /already running/i.test(
            document.querySelector('[data-molsysviewer-export-image-status]')?.textContent ?? ''), null, {timeout: 10000});
        assert.equal(saved.length, 0);
        assert.equal(await page.evaluate(() => window.__sharedPass.calls.length), 1);
        await kernel(`assert not _movie.done() and not _movie_path.exists() and not _progress
print("MSV_CAPTURE_JSON true")`);
        await page.evaluate(() => window.__sharedPass.release());
        const progress = report.movie_progress = await kernel(`await _movie
assert not view._frontend_requests._pending and not view._image_requests._pending
with zipfile.ZipFile(_movie_path) as archive:
    members = [name for name in archive.namelist() if name.endswith('.png')]
    assert len(members) == len(_progress) >= 2
    for name in members:
        with archive.open(name) as stream, Image.open(stream) as frame:
            frame.load()
            assert frame.size == (160, 120)
print("MSV_CAPTURE_JSON " + json.dumps(_progress))`);
        assert.ok(progress.every((p, i) => p.frame_index === i && p.frames_written === i + 1 &&
            p.total_frames === progress.length && p.job_id === progress[0].job_id));
        // Observe the original UI after the Movie status update. Opening the
        // export section is a user action if the panel switched sections.
        const status = () => panel.evaluate(() => ({
            message: document.querySelector('[data-molsysviewer-export-image-status]')?.textContent,
            disabled: document.querySelector('[data-molsysviewer-export-image]')?.disabled,
        }));
        report.panel_after_movie = { visible: await download.isVisible(), ...await status() };
        if (!report.panel_after_movie.visible) await openExport(panel);
        assert.ok(await download.isEnabled());
        const started = performance.now();
        // Register both promises immediately. A stalled click must not lose
        // its own error to an unobserved download timeout.
        const [result] = await Promise.all([
            panel.waitForEvent('download', {timeout: 120000}),
            download.click().then(() => { report.retry_clicked = true; }),
        ]);
        report.download_ms = performance.now() - started;
        assert.equal(await result.failure(), null);
        assert.equal(saved.length, 1);
        const png = await readFile(await result.path());
        const dimensions = await panel.evaluate(async uri => {
            const image = new Image();
            image.src = uri;
            await image.decode();
            return [image.width, image.height];
        }, 'data:image/png;base64,' + png.toString('base64'));
        const calls = report.shared_passes = await page.evaluate(() => window.__sharedPass.calls);
        assert.equal(calls.length, progress.length + 1);
        assert.deepEqual(dimensions, [calls.at(-1).width, calls.at(-1).height]);
        for (const [i, call] of calls.entries()) {
            assert.equal(call.endpoint, report.png_replies[0].endpoint);
            assert.equal(call.frame, 2);
            if (i < progress.length) assert.deepEqual([call.width, call.height], [160, 120]);
            for (const key of ['position', 'target', 'up']) {
                assert.ok(call.camera[key].every((v, j) => Math.abs(v - pose[key][j]) < 1e-4));
            }
        }
        report.panel_busy_then_recovered = true;
    } finally {
        await page.evaluate(() => window.__sharedPass?.restore());
        await panel.close();
    }
}
