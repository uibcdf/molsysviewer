import assert from "node:assert/strict";
import test from "node:test";
import { ownFrameQuery } from "../../src/messages/frame-query";
import { defaultMeasurementSettings, measurementSeries } from "../../src/messages/measurement-projection";
import { PopupReplayLog } from "../../src/messages/popup-replay-log";
import type { MeasurementSeriesMessage } from "../../src/messages/viewer-messages";
import { RemoteWorkbench } from "../../src/remote/remote-workbench";
import { MeasurementSeriesRequests } from "../../src/ui/panels/measurement-series-requests";

const wire: MeasurementSeriesMessage = {
    op: "measurement_series", tag: "signed", request_id: 1, unit: "degree", n_frames: 3, n_valid: 2,
    mean_kind: "circular", mean: 180, resultant_length: 0.999847695,
    rows: [
        { frame: 0, value: 179, status: "valid" }, { frame: 1, value: null, status: "undefined-geometry" },
        { frame: 2, value: -179, status: "valid" },
    ],
    sparkline: [179, -179], sparkline_indices: [0, 2], series_index: 1,
};

test("series belong to a specific requesting window and never enter popup history", () => {
    const query = { event: "interaction_context_action", action: "request_measurement_series", request_id: 1,
        tag: "signed", _query_endpoint_id: "foreign" };
    const log = new PopupReplayLog();
    for (const owner of ["widget-host:session", "canvas-popup:session", "panel-popup:session"]) {
        assert.deepEqual(ownFrameQuery(query, owner), { ...query, _query_endpoint_id: owner });
        log.record({ ...wire, target_endpoint_id: owner });
    }
    log.record(wire);
    assert.equal(log.size, 0);
});

test("each series request accepts one reply and retires on refresh, collapse, deletion or disposal", () => {
    const requests: [string, number][] = [];
    const panel = new MeasurementSeriesRequests((tag, id) => requests.push([tag, id]));
    const reply = measurementSeries(wire);
    panel.toggle("signed");
    assert.equal(panel.receive({ ...reply, tag: "other" }), false);
    assert.equal(panel.receive(reply), true);
    assert.equal(panel.receive({ ...reply, mean: 0 }), false);
    assert.equal(panel.get("signed")?.mean, 180);
    panel.refresh(new Set(["signed"]));
    assert.equal(panel.get("signed"), undefined);
    assert.equal(panel.receive(reply), false);
    panel.toggle("signed");
    assert.equal(panel.receive({ ...reply, requestId: 2 }), false);
    panel.toggle("signed");
    assert.equal(panel.get("signed"), undefined);
    panel.refresh(new Set());
    assert.equal(panel.receive({ ...reply, requestId: 3 }), false);
    panel.toggle("signed");
    panel.clear();
    assert.equal(panel.receive({ ...reply, requestId: 4 }), false);
    assert.deepEqual(requests, [1, 2, 3, 4].map(id => ["signed", id]));
});

test("the remote workbench carries frame status, circular statistics and gaps through the shared projection", () => {
    const remote = Object.create(RemoteWorkbench.prototype);
    remote.measurementSettings = defaultMeasurementSettings();
    let series, refreshed;
    remote.panel = {
        refreshExpandedMeasurementSeries: (tags: Set<string>) => { refreshed = tags; },
        updateMeasurementSeries: (data: unknown) => { series = data; },
    };
    remote.refreshObjects = () => {};
    remote.apply({ op: "set_measurement_summaries", structure_index: 1, endpoint_policy_default: "atom",
        measurements: [{ tag: "signed", kind: "dihedral", value: null, value_status: "undefined-geometry" }] });
    assert.deepEqual(refreshed, new Set(["signed"]));
    assert.equal(remote.measurements[0].valueStatus, "undefined-geometry");
    assert.equal(remote.measurementSettings.endpointPolicyDefault, "atom");
    remote.apply(wire);
    assert.deepEqual(series, {
        tag: "signed", requestId: 1, unit: "degree", nFrames: 3, nValid: 2, meanKind: "circular",
        mean: 180, resultantLength: wire.resultant_length, rows: wire.rows, sparkline: [179, -179],
        sparklineIndices: [0, 2], seriesIndex: 1,
    });
});

test("invalid sparkline samples never shift frame indices", () => {
    const projected = measurementSeries({ ...wire, sparkline: [179, NaN, -179], sparkline_indices: [0, 1, 2] });
    assert.deepEqual(projected.sparkline, [179, -179]);
    assert.deepEqual(projected.sparklineIndices, [0, 2]);
});
