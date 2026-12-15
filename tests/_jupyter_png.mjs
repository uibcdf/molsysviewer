/** Hold an actual widget reply, cancel the Python owner and deliver it during retry. */
import assert from 'node:assert/strict';

export async function receivePng({page, kernel, report}) {
    const id = await kernel(`import asyncio, hashlib, importlib
from PIL import Image
for name, (path, digest) in _png_origins.items():
    src = Path(importlib.import_module(name).__file__).resolve()
    assert str(src) == path and hashlib.sha256(src.read_bytes()).hexdigest() == digest
assert view._ready and view.player.index == 2
_png = _output / "test.png"
async def _render(preset):
    await view.export.image_async(_png, width_px=160, height_px=120, preset=preset, timeout=15)
    with Image.open(_png) as image:
        assert image.size == (160, 120)
        return hashlib.sha256(image.convert("RGBA").tobytes()).hexdigest()
_reference = await _render("publication-light")
print("MSV_CAPTURE_JSON " + json.dumps(view.widget.runtime_viewer_id))`);
    await page.evaluate(id => {
        const c = window.__captureControllers[0], model = c.model, send = model.send;
        if (!c.canvasHost.isConnected || model.get('runtime_viewer_id') !== id
            || c.trajectory.getTrajectoryState().currentFrame !== 2) throw Error('Wrong widget or frame');
        const probe = window.__pngDelivery = {ids: [], restore: () => { model.send = send; }};
        let held;
        model.send = function(event, ...args) {
            const data = event?.payload ?? event;
            if (data?.event === 'image_export') {
                probe.ids.push(data.request_id);
                if (!held) {
                    held = () => send.call(this, event, ...args);
                    return;
                }
                held();
            }
            return send.call(this, event, ...args);
        };
    }, id);
    try {
        await kernel(`_png.write_bytes(b"existing")
_pending = asyncio.create_task(_render("publication-dark"))
print("MSV_CAPTURE_JSON true")`);
        await page.waitForFunction(() => window.__pngDelivery.ids.length === 1);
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
        const ids = await page.evaluate(() => window.__pngDelivery.ids);
        assert.equal(ids.length, 2);
        assert.ok(ids[0] && ids[1] && ids[0] !== ids[1]);
        report.png_recovered = true;
    } finally {
        await page.evaluate(() => window.__pngDelivery.restore());
        await kernel('view.close();print("MSV_CAPTURE_JSON true")');
    }
}
