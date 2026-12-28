/** Forgejo #36. Distinguish a popup's local step from Python accepting that step. */
import assert from 'node:assert/strict';

const nativeFrame = (target, frame) => target.waitForFunction(
    index => window.__captureControllers[0].trajectory.getTrajectoryState().currentFrame === index, frame);

async function observeStep(page, start, hold) {
    await page.evaluate(({start, hold}) => {
        const c = window.__captureControllers[0];
        const model = c.model;
        if (!c.canvasHost.isConnected || model.get('runtime_viewer_id') !== start.id)
            throw Error('Unexpected notebook controller');
        const send = model.send;
        const primary = 'widget-host:' + model.get('runtime_session_id');
        const popup = window.__capturePopups.at(-1).molsysviewer_popup_channel.popupEndpointId;
        const trace = {steps: [], projections: [], applied: []};
        let pending;
        const incoming = event => {
            const msg = event?.payload ?? event;
            if (msg.op !== 'set_trajectory_frame') return;
            const destination = msg.target_endpoint_id === primary ? 'notebook'
                : msg.target_endpoint_id === popup ? 'popup' : 'unknown';
            trace.projections.push([destination, msg.index, msg.navigation_revision]);
        };
        model.on('msg:custom', incoming);
        const unsubscribe = c.onTrajectoryState(state => {
            trace.applied.push([state.currentFrame, c.trajectory.feedbackRevision]);
        }, {immediate: false});
        model.send = function(event, ...rest) {
            const msg = event?.payload ?? event;
            if (msg.event === 'interaction_context_action' && msg.action === 'step_trajectory') {
                trace.steps.push(msg.by);
                if (hold && trace.steps.length === 1) {
                    pending = () => send.call(this, event, ...rest);
                    return;
                }
            }
            return send.call(this, event, ...rest);
        };
        window.__stepProbe = {
            trace,
            release() {
                const deliver = pending;
                pending = undefined;
                deliver();
            },
            dispose() {
                model.send = send;
                model.off('msg:custom', incoming);
                unsubscribe();
                delete window.__stepProbe;
            },
        };
    }, {start, hold});
}

export async function receiveFrameAuthority({page, kernel, report, openCanvas, setStage}) {
    report.frame_authority_cases = 0;
    report.frame_steps = [];
    for (const hold of [false, true]) {
        setStage('canvas popup');
        const start = await kernel(`view.player.go_to_structure(0)
_changes = []
def _record(event):
    _changes.append(event['frame'])
def _authority():
    return dict(index=view.player.index, revision=view.player._intent_revision, changes=_changes)
view.on_frame_change(_record)
print('MSV_CAPTURE_JSON '+json.dumps(dict(id=view.widget.runtime_viewer_id, revision=view.player._intent_revision)))`);
        await page.waitForFunction(revision => {
            const t = window.__captureControllers[0].trajectory;
            return t.getTrajectoryState().currentFrame === 0 && t.feedbackRevision === revision;
        }, start.revision);
        const popup = await openCanvas();
        const row = {hold, start};
        report.frame_steps.push(row);
        try {
            await nativeFrame(popup, 0);
            await observeStep(page, start, hold);
            await popup.getByRole('button', {name: 'Show canvas controls', exact: true}).focus();
            await popup.keyboard.press('Enter');
            await popup.locator('.molsysviewer-controls button:focus').waitFor({state: 'visible'});
            const next = popup.locator('[data-molsysviewer-trajectory-step="next"]');
            await next.focus();
            assert.ok(await next.evaluate(button => document.activeElement === button));
            await popup.keyboard.press('Enter');
            await nativeFrame(popup, 1);
            if (hold) {
                setStage('popup step pending');
                await page.waitForFunction(() => window.__stepProbe.trace.steps.length === 1);
                const readFrame = target => target.evaluate(() =>
                    window.__captureControllers[0].trajectory.getTrajectoryState().currentFrame);
                row.pending = {
                    popup: await readFrame(popup),
                    notebook: await readFrame(page),
                    python: await kernel("print('MSV_CAPTURE_JSON '+json.dumps(_authority()))"),
                };
                assert.deepEqual(row.pending, {
                    popup: 1, notebook: 0, python: {index: 0, revision: start.revision, changes: []},
                });
                assert.deepEqual(await page.evaluate(() => window.__stepProbe.trace.projections), []);
                await page.evaluate(() => window.__stepProbe.release());
            }
            setStage('popup step pre-save');
            await nativeFrame(page, 1);
            // No wait for a Python event, corrective seek or retry before this assertion.
            row.before = await kernel(`assert view.player.index == 1, _authority()
print('MSV_CAPTURE_JSON '+json.dumps(_authority()))`);
            assert.deepEqual(row.before, {index: 1, revision: start.revision + 1, changes: [1]});
            await page.waitForFunction(revision =>
                window.__stepProbe.trace.applied.some(([i, r]) => i === 1 && r === revision), row.before.revision);
            await popup.waitForFunction(revision =>
                window.__captureControllers[0].trajectory.feedbackRevision === revision, row.before.revision);
        } finally {
            row.trace = await page.evaluate(() => {
                const probe = window.__stepProbe;
                probe?.dispose();
                return probe?.trace;
            });
            await popup.close();
        }
        assert.deepEqual(row.trace.steps, [1]);
        // Both targeted projections travel through the same widget comm.
        assert.deepEqual(row.trace.projections, [
            ['notebook', 1, row.before.revision], ['popup', 1, row.before.revision],
        ]);
        setStage('popup step recovery');
        await page.bringToFront();
        row.recovered = await kernel(`view.off_frame_change(_record)
assert view.player.index == 1, view.player.index
_session = _output / 'step-${hold}.msv'
await view.save_session_async(_session)
with msv.load_session(_session) as reopened:
    assert reopened.widget.runtime_viewer_id != view.widget.runtime_viewer_id
    np.testing.assert_array_equal(msv.pyunitwizard.get_value(reopened.get_coordinates(), to_unit='angstrom'), _coordinates)
    print('MSV_CAPTURE_JSON '+json.dumps(reopened.player.index))`);
        assert.equal(row.recovered, 1);
        report.frame_authority_cases++;
    }
    setStage('delayed camera feedback');
    await receiveDelayedCamera(page, kernel);
    report.camera_authority_cases = 1;
}

/** Hold actual anywidget observations across two commands without changing either packet. */
async function receiveDelayedCamera(page, kernel) {
    const base = await page.evaluate(() => {
        const controller = window.__captureControllers[0];
        const {model} = controller;
        const send = model.send;
        const pending = new Map();
        model.send = function(event, ...args) {
            const msg = event?.payload ?? event;
            if (msg.event === 'camera_snapshot' && msg.snapshot) {
                pending.set(msg.camera_revision, () => send.call(this, event, ...args));
                return;
            }
            return send.call(this, event, ...args);
        };
        window.__heldCamera = {
            pending, dispose() { model.send = send; delete window.__heldCamera; },
        };
        return controller.getCameraSnapshot();
    });
    const waitForDraw = revision => page.waitForFunction(
        r => window.__heldCamera.pending.has(r), revision, {timeout: 15000});
    const release = revision => page.evaluate(r => { window.__heldCamera.pending.get(r)(); }, revision);
    try {
        const radius = Math.min(base.radiusMax * 0.75, 14);
        assert.ok(radius > 0);
        const first = await kernel(`_draws = []
def _observe(widget, content, buffers):
    payload = content.get("payload", content)
    if payload.get("event") == "camera_snapshot" and "snapshot" in payload:
        _draws.append((payload["camera_revision"], payload["snapshot"]["mode"]))
view.widget.on_msg(_observe)
_pose = json.loads(${JSON.stringify(JSON.stringify(base))})
view.camera.set_snapshot(dict(_pose, mode="perspective", radius=${radius}))
print('MSV_CAPTURE_JSON '+json.dumps(view._camera_projection_revision))`);
        await waitForDraw(first);
        const second = await kernel(`_requested = dict(_pose, mode="orthographic", radius=${radius / 2})
view.camera.set_snapshot(_requested)
assert view.camera.get_snapshot() == _requested
print('MSV_CAPTURE_JSON '+json.dumps(view._camera_projection_revision))`);
        assert.ok(second > first);
        await waitForDraw(second);
        await release(first);
        const saved = await kernel(`assert (${first}, 'perspective') in _draws, _draws
assert view.camera.get_snapshot() == _requested, view.camera.get_snapshot()
await view.save_state_async(_output / 'camera.json')
_saved = json.loads((_output / 'camera.json').read_text())['view']['camera']
print('MSV_CAPTURE_JSON '+json.dumps(_saved))`);
        assert.equal(saved.mode, 'orthographic');
        assert.ok(Math.abs(saved.radius - radius / 2) < 1e-5);
        await release(second);
        await kernel(`assert (${second}, 'orthographic') in _draws, _draws
assert view.camera.get_snapshot() == _saved
view.widget.on_msg(_observe, remove=True)
print('MSV_CAPTURE_JSON true')`);
    } finally {
        await page.evaluate(() => window.__heldCamera.dispose());
    }
}
