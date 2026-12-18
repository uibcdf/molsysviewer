/** Hold genuine widget replies and deliver each cancelled result during its retry. */
import assert from 'node:assert/strict';
import {shareMovieCanvas} from './_jupyter_png_movie.mjs';

const cycles = 30;

async function mountWitness(page, kernel) {
    await page.evaluate(async () => {
        const app = window.jupyterapp;
        app.shell.currentWidget.content.activeCellIndex = 1;
        await app.commands.execute('notebook:run-cell');
    });
    await page.waitForFunction(() => window.__captureControllers.some((c, i) =>
        i > 0 && c.canvasHost.isConnected && c.getStructureData()?.elementCount > 0));
    const ids = await kernel(`import asyncio, hashlib, importlib
from PIL import Image
def _check_sources():
    for name, (path, digest) in _png_origins.items():
        src = Path(importlib.import_module(name).__file__).resolve()
        assert str(src) == path and hashlib.sha256(src.read_bytes()).hexdigest() == digest
_check_sources()
assert view._ready and view.player.index == 2 and witness._ready
_png = _output / "test.png"
async def _render(preset, owner=view, path=_png):
    await owner.export.image_async(path, width_px=160, height_px=120, preset=preset, timeout=15)
    with Image.open(path) as image:
        assert image.size == (160, 120)
        return hashlib.sha256(image.convert("RGBA").tobytes()).hexdigest()
async def _other():
    return await _render("publication-light", witness, _output / "witness.png")
_reference, _independent = await asyncio.gather(_render("publication-light"), _other())
assert _reference != _independent
print("MSV_CAPTURE_JSON " + json.dumps([v.widget.runtime_viewer_id for v in (view, witness)]))`);
    assert.ok(ids[0] && ids[1] && ids[0] !== ids[1]);
    return ids;
}

async function exerciseReplies(page, kernel, report, ids) {
    await page.evaluate(ids => {
        const [c, witness] = ids.map(id => window.__captureControllers.find(
            controller => controller.model.get('runtime_viewer_id') === id));
        if (!c?.canvasHost.isConnected || !witness?.canvasHost.isConnected ||
            c.trajectory.getTrajectoryState().currentFrame !== 2) throw Error('Wrong widget or frame');
        const model = c.model, send = model.send;
        const probe = window.__pngDelivery = { replies: [], restore: () => { model.send = send; } };
        let held;
        model.send = function(event, ...args) {
            const data = event?.payload ?? event;
            if (data?.event === 'image_export') {
                if (!data.data_uri?.startsWith('data:image/png;base64,')) throw Error('Expected a real PNG');
                probe.replies.push({id: data.request_id, revision: data.capture_revision,
                    endpoint: model.get('runtime_viewer_id'), frame: c.trajectory.getTrajectoryState().currentFrame,
                    camera: c.getCameraSnapshot(), action: held ? 'retry' : 'hold'});
                if (!held) {
                    held = () => send.call(this, event, ...args);
                    return;
                }
                held();
                held = undefined;
            }
            return send.call(this, event, ...args);
        };
    }, ids);
    try {
        for (let i = 0; i < cycles; i++) {
            await kernel(`_png.write_bytes(b"existing")
_pending = asyncio.create_task(_render("publication-dark"))
print("MSV_CAPTURE_JSON true")`);
            await page.waitForFunction(n => window.__pngDelivery.replies.length === n, 2 * i + 1);
            // A separate kernel execution and a second canvas can progress while A waits.
            if (!i) await kernel(`assert not _pending.done() and await _other() == _independent
assert not _pending.done() and not witness._image_requests._pending
print("MSV_CAPTURE_JSON true")`);
            await kernel(`_pending.cancel()
try:
    await _pending
except asyncio.CancelledError:
    pass
else:
    raise AssertionError("A cancelled PNG completed")
assert _png.read_bytes() == b"existing"
assert await _render("publication-light") == _reference
assert view.player.index == 2 and not view._image_requests._pending
print("MSV_CAPTURE_JSON true")`);
        }
        const replies = report.png_replies = await page.evaluate(() => window.__pngDelivery.replies);
        assert.equal(replies.length, cycles * 2);
        for (const field of ['id', 'revision']) {
            assert.ok(replies.every(row => row[field]));
            assert.equal(new Set(replies.map(row => row[field])).size, replies.length);
        }
        for (const [i, row] of replies.entries()) {
            assert.equal(row.action, i % 2 ? 'retry' : 'hold');
            assert.equal(row.endpoint, ids[0]);
            assert.equal(row.frame, 2);
            assert.deepEqual(row.camera, replies[0].camera);
        }
        report.png_cycles = cycles;
    } finally {
        await page.evaluate(() => window.__pngDelivery.restore());
    }
}

async function exerciseIllumination(kernel) {
    return kernel(`_lit_path = _output / "ssgi.png"
_lighting = {"mode": "ssgi", "iterations": 4, "denoise": False}
await view.export.image_async(_lit_path, width_px=160, height_px=120, preset="publication-light",
                              illumination=_lighting, timeout=30)
with Image.open(_lit_path) as image:
    assert image.size == (160, 120)
    assert hashlib.sha256(image.convert("RGBA").tobytes()).hexdigest() != _reference
    _receipt = json.loads(image.info["MolSysViewer illumination"])
assert _receipt["requested"] == _lighting
assert all(_receipt["actual"][k] == v for k, v in _lighting.items())
assert _receipt["actual"]["schedule"] == "ssgi-ramp-v1"
assert await _render("publication-light") == _reference
with Image.open(_png) as image:
    assert "MolSysViewer illumination" not in image.info
assert view.player.index == 2 and not view._image_requests._pending
print("MSV_CAPTURE_JSON " + json.dumps(_receipt))`);
}

export async function receivePng({page, kernel, report}) {
    const ids = await mountWitness(page, kernel);
    try {
        report.illumination = await exerciseIllumination(kernel);
        await exerciseReplies(page, kernel, report, ids);
        await shareMovieCanvas(page, kernel, report);
        await kernel(`_check_sources()
assert await _other() == _independent
assert not view._image_requests._pending and not witness._image_requests._pending
print("MSV_CAPTURE_JSON true")`);
        report.png_recovered = true;
    } finally {
        await kernel('witness.close();view.close();print("MSV_CAPTURE_JSON true")');
    }
}
