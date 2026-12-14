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
}
