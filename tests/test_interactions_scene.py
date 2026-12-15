"""Native interaction objects on real molecular systems and provider results."""

import inspect
import json
import sys
import zipfile
from copy import deepcopy
from pathlib import Path
from runpy import run_path

import molsysmt as msm
import numpy as np
import pytest
from molsysviewer._pyunitwizard import puw
from molsysviewer.demo import demo
from molsysviewer.interactions import _to_plain
from molsysviewer.viewer.panel_actions import dispatch_panel_action

import molsysviewer as msv


@pytest.fixture
def view():
    view = msv.new_view(demo["pentalanine"].molsys, structure_indices=[0, 8, 3])
    participants = [
        {"role": role, "atom_indices": [index]} for index, role in enumerate(("donor", "hydrogen", "acceptor"))
    ]
    records = [
        {
            "structure_index": 0,
            "interaction_type": "hbond",
            "participants": participants,
            "measurements": {"distance": value},
        }
        for value in (0.2, 0.21)
    ]
    records.append(
        {
            "structure_index": 0,
            "interaction_type": "pi_stacking",
            "participants": [{"role": "ring", "atom_indices": [3, 4]}, {"role": "ring", "atom_indices": [5, 6]}],
            "measurements": {"distance": 0.4},
        }
    )
    result = msm.Interactions.from_records(
        records,
        n_atoms=view.molsys.get_n_atoms(),
        n_structures=3,
        evaluated_structure_indices=[0, 1],
        method="synthetic_scene_fixture",
        measure_units={"distance": "nm"},
    )
    view.interactions.attach(result, name="contacts", assume_aligned=True)
    return view


def make_interface_view(*, second_relation_frame=0, source_frames=None):
    """Parallel cross-chain observations on real TcTIM axes, with known coverage."""
    with demo["1TCD"] as source:
        view = msv.new_view(source.molsys, structure_indices=[0, 0, 0, 0])
    chain_a, next_a, chain_b = msm.get(
        view.molsys, element="group", selection=[0, 1, 249], atom_index=True, skip_digestion=True
    )
    records = [
        {
            "structure_index": frame,
            "interaction_type": "hydrophobic_contact",
            "participants": [
                {"role": "atom", "atom_indices": [a]},
                {"role": "atom", "atom_indices": [b]},
            ],
            "measurements": {"distance": distance},
        }
        for (a, b), distance, frame in zip(
            [(chain_a[0], chain_b[0]), (chain_a[0], chain_b[0]), (chain_a[1], chain_b[0]), (chain_a[0], next_a[0])],
            [0.3, 0.31, 0.35, 0.4],
            [0, 0, second_relation_frame, 0],
            strict=True,
        )
    ]
    result = msm.Interactions.from_records(
        records,
        n_atoms=view.molsys.get_n_atoms(),
        n_structures=4,
        evaluated_structure_indices=[0, 1, 3],
        source_n_structures=max(source_frames) + 1 if source_frames else None,
        structure_source_indices=source_frames,
        method="interface_fixture",
        measure_units={"distance": "nm"},
    )
    view.interactions.attach(result, name="contacts", assume_aligned=True)
    view.interactions.add("contacts", tag="interface", structure_indices=[0, 1, 2])
    return view


@pytest.mark.skipif(
    not hasattr(msm.Interactions, "temporal_presence"), reason="MolSysMT temporal presence API unavailable"
)
def test_persistence_report_edits_leave_filter_and_saved_coverage_intact(tmp_path):
    path = tmp_path / "unchanged.msv"
    options = {"group_pair": (249, 0), "weights": [2, 1, 50, 100]}
    with make_interface_view(source_frames=[4, 9, 18, 25]) as view:
        query = view.interactions.contact_persistence
        initial = deepcopy(query("interface", **options))
        assert initial["pairs"][0]["fraction"] == 2 / 3
        for report in (query("interface", **options), query("interface")):
            report["filter"]["structure_indices"].remove(1)
            report["pairs"][0]["group_indices"].clear()
            report["measure_units"].clear()
            assert view.interactions["interface"].filter == initial["filter"]
            assert query("interface", **options) == initial
        view.save_session(path)
    with msv.load_session(path) as restored:
        report = restored.interactions.contact_persistence("interface", **options)
        for key in ("filter", "query_revision", "analysis_revision", "frames", "pairs", "denominator"):
            assert report[key] == initial[key]
        restored.interactions["interface"].set_filter(structure_indices=[0, 2])
        edited = restored.interactions.contact_persistence("interface", **options)
        assert edited["query_revision"] != initial["query_revision"]
        assert edited["pairs"][0]["fraction"] == 1


@pytest.mark.skipif(
    not hasattr(msm.Interactions, "temporal_presence"), reason="MolSysMT temporal presence API unavailable"
)
def test_persistence_minimum_precedes_paging_and_keeps_coverage():
    with make_interface_view(second_relation_frame=1) as view:
        query = view.interactions.contact_persistence
        weights = [2, 1, 50, 100]
        original = query("interface", weights=weights)
        assert [pair["fraction"] for pair in original["pairs"]] == [2 / 3, 1]
        first = query("interface", weights=weights, min_persistence=2 / 3, limit=1)
        assert (first["total"], first["next_offset"]) == (2, 1)
        second = query("interface", weights=weights, min_persistence=2 / 3, limit=1, offset=first["next_offset"])
        assert first["pairs"] + second["pairs"] == original["pairs"]
        assert second["next_offset"] is None
        for cutoff in (0.6667, 1):
            filtered = query("interface", weights=weights, min_persistence=cutoff, limit=1)
            assert (filtered["total"], filtered["unfiltered_total"], filtered["next_offset"]) == (1, 2, None)
            assert filtered["pairs"] == original["pairs"][1:]
            assert set(filtered["groups"]) == {0, 249}
            for key in ("denominator", "n_sampled", "n_evaluated", "filter", "analysis_revision", "query_revision"):
                assert filtered[key] == original[key]
        assert query("interface", weights=weights) == original
        absent_page = query("interface", group_pair=(0, 1), offset=1, limit=1)
        assert absent_page["frames"][0]["count"] == 0
        assert absent_page["peak_count"] == 1
        assert query("interface", group_pair=(1, 249))["peak_count"] == 0
        zero = [0, 0, 1, 1]
        undefined = query("interface", weights=zero)
        assert [pair["fraction"] for pair in undefined["pairs"]] == [None, None]
        empty = query("interface", weights=zero, min_persistence=0)
        assert (empty["pairs"], empty["groups"], empty["total"], empty["unfiltered_total"]) == ([], {}, 0, 2)
        defined_zero = query("interface", weights=[0, 1, 1, 1], min_persistence=0)
        assert [pair["fraction"] for pair in defined_zero["pairs"]] == [0, 1]
        with pytest.raises(ValueError, match="min_persistence"):
            query("interface", min_persistence=0.5, group_pair=(0, 249))
        for invalid in (-0.1, 1.1, np.nan, np.inf, True, np.bool_(False), "0.5", [0]):
            with pytest.raises(ValueError, match="min_persistence"):
                query("interface", min_persistence=invalid)


@pytest.mark.skipif(
    not hasattr(msm.Interactions, "temporal_presence"), reason="MolSysMT temporal presence API unavailable"
)
def test_contact_persistence_weighting_navigation_and_reload(tmp_path):
    path = tmp_path / "persistence.msv"
    with make_interface_view(source_frames=[4, 9, 18, 25]) as view:
        uniform = view.interactions.contact_persistence("interface", limit=1)
        assert (uniform["denominator"], uniform["pairs"][0]["fraction"], uniform["next_offset"]) == (2, 0.5, 1)
        view.save_session(path)
    with msv.load_session(path) as view:
        report = view.interactions.contact_persistence("interface", weights=[2, 1, 50, 100], group_pair=(249, 0))
        assert report["query_revision"] == uniform["query_revision"]
        assert (report["n_evaluated"], report["n_sampled"], report["denominator"]) == (2, 3, 3)
        (row,) = report["pairs"]
        assert row["group_indices"] == [0, 249]
        assert (row["n_present"], row["numerator"], row["fraction"]) == (1, 2, 2 / 3)
        assert report["peak_count"] == 3
        assert [(row["source_frame"], row["status"], row["count"]) for row in report["frames"]] == [
            (4, "observed", 3),
            (9, "evaluated-absent", 0),
            (18, "unevaluated", None),
            (25, "excluded", None),
        ]
        with view.extract(structure_indices=[2, 0, 3, 1]) as extracted:
            reordered = extracted.interactions.contact_persistence(
                "interface", weights=[50, 2, 100, 1], group_pair=np.array([0, 249])
            )
            assert [row["source_frame"] for row in reordered["frames"]] == [18, 4, 25, 9]
            assert reordered["pairs"][0]["fraction"] == 2 / 3
        action = {
            **{key: report[key] for key in ("tag", "analysis_revision", "query_revision", "system_revision")},
            "group_pair": [0, 249],
            "action": "select_contact_persistence_frame",
            "weights": [2, 1, 50, 100],
        }
        view.player.go_to_structure(3)
        dispatch_panel_action(view, {**action, "frame": 0})
        assert view.player.index == 0
        group_a, group_b = msm.get(view.molsys, element="group", selection=[0, 249], atom_index=True)
        assert view.active_selection.atom_indices == [int(group_a[0]), int(group_a[1]), int(group_b[0])]
        dispatch_panel_action(view, {**action, "frame": 1})
        assert view.player.index == 1 and view.active_selection.atom_indices == []
        view.interactions["interface"].set_filter(selection=[15], mode="within_selection")
        with pytest.raises(ValueError, match="stale"):
            dispatch_panel_action(view, {**action, "frame": 0})
        assert view.player.index == 1


def test_interface_report_groups_canonical_residues_and_preserves_coverage(tmp_path, monkeypatch):
    with make_interface_view() as view:
        report = view.interactions.interface_report("interface")
        assert report["analysis_name"] == "contacts"
        assert report["frame"] == 0
        assert report["status"] == "evaluated"
        a, b = report["residues"]
        assert (a["chain_index"], a["group_index"], a["chain_id"], a["atom_indices"]) == (0, 0, "A", [0, 1])
        assert (b["chain_index"], b["group_index"], b["chain_id"]) == (1, 249, "B")
        assert (a["group_name"], a["group_id"]) == (b["group_name"], b["group_id"]) == ("LYS", "4")
        assert len(b["atom_indices"]) == 1
        for frame, status in enumerate(["evaluated", "unevaluated", "excluded"], start=1):
            other = view.interactions.interface_report("interface", structure_index=frame)
            assert (other["status"], other["residues"]) == (status, [])

        with monkeypatch.context() as context:
            from molsysviewer import interactions

            context.setattr(interactions, "_INTERFACE_RESIDUE_LIMIT", 1)
            limited = view.interactions.interface_report("interface")
            assert (limited["status"], limited["residues"]) == ("report-limit", [])

        path = tmp_path / "interface.msv"
        view.save_session(path)
        sent = []
        view._ready = True
        view.widget.send = sent.append
        focus = {
            **{key: report[key] for key in ("tag", "frame", "analysis_revision", "query_revision", "system_revision")},
            "action": "focus_interaction_residue",
            "chain_index": 0,
            "group_index": 0,
        }
        dispatch_panel_action(view, focus)
        zoom = next(message for message in sent if message["op"] == "zoom")
        assert zoom["atom_indices"] == list(msm.get(view.molsys, element="group", selection=[0], atom_index=True)[0])
        assert view.active_selection.atom_indices == []
        with pytest.raises(ValueError, match="absent"):
            dispatch_panel_action(view, {**focus, "group_index": 1})
        view.interactions["interface"].set_filter(selection=[15], mode="within_selection")
        with pytest.raises(ValueError, match="stale"):
            dispatch_panel_action(view, focus)
        assert len([message for message in sent if message["op"] == "zoom"]) == 1

    with msv.load_session(path) as restored:
        actual = restored.interactions.interface_report("interface")
        assert actual["residues"] == report["residues"]
        assert actual["analysis_revision"] == report["analysis_revision"]


def test_observation_frames_preserve_coverage_parallel_occurrences_and_source_identity(tmp_path):
    with make_interface_view() as original:
        path = tmp_path / "interactions.msv"
        original.save_session(path)
        with msv.load_session(path) as restored, restored.extract(structure_indices=[2, 0, 3, 1]) as extracted:
            extracted.player.go_to_structure(1)
            page = extracted.interactions.inspect("interface")
            row = next(item for item in page["observations"] if np.isclose(item["measurements"]["distance"], 0.30))
            identity = dict(
                structure_index=1, analysis_revision=page["analysis_revision"], query_revision=page["query_revision"]
            )
            follow = extracted.interactions.observation_frames
            first = follow("interface", row["occurrence_index"], limit=2, **identity)
            second = follow("interface", row["occurrence_index"], offset=first["next_offset"], limit=2, **identity)
            assert second["next_offset"] is None
            rows = first["rows"] + second["rows"]
            assert [(r["source_frame"], r["status"], r["count"]) for r in rows] == [
                (2, "unevaluated", None),
                (0, "observed", 2),
                (3, "excluded", None),
                (1, "evaluated-absent", 0),
            ]
            atoms = sorted(atom for part in row["participants"] for atom in part["atom_indices"])
            assert first["atom_indices"] == atoms
            assert extracted.interactions.select_observation("interface", row["occurrence_index"], **identity) == atoms
            assert first["measure_units"] == {"distance": "nm"}
            extracted.player.go_to_structure(0)
            with pytest.raises(Exception, match="stale"):
                follow("interface", row["occurrence_index"], **identity)


def test_distinct_relations_in_one_residue_pair_keep_their_own_source_frames(tmp_path):
    """A receiving reference for the provider's conditional persistence contract."""
    path = tmp_path / "pair.msv"
    with make_interface_view(second_relation_frame=1) as view:
        view.save_session(path)
    with msv.load_session(path) as view:
        observations = []
        for anchor, distance in [(0, 0.30), (1, 0.35)]:
            view.player.go_to_structure(anchor)
            page = view.interactions.inspect("interface")
            row = next(r for r in page["observations"] if np.isclose(r["measurements"]["distance"], distance))
            trace = view.interactions.observation_frames(
                "interface",
                row["occurrence_index"],
                structure_index=anchor,
                analysis_revision=page["analysis_revision"],
                query_revision=page["query_revision"],
            )
            residues = view.interactions.interface_report("interface")["residues"]
            assert [(r["chain_id"], r["group_index"]) for r in residues] == [("A", 0), ("B", 249)]
            observations.append(trace)

        first, second = observations
        assert first["atom_indices"] != second["atom_indices"]
        assert [[r["count"] for r in trace["rows"]] for trace in observations] == [
            [2, 0, None, None],
            [0, 1, None, None],
        ]
        # The independent denominator omits the unevaluated and filtered frames.
        weights = [2.0, 1.0, 100.0, 200.0]
        evaluated = {r["source_frame"] for r in first["rows"] if r["count"] is not None}
        present = [{r["source_frame"] for r in trace["rows"] if r["status"] == "observed"} for trace in observations]
        assert evaluated == {0, 1} and present == [{0}, {1}]
        assert len(present[0]) / len(evaluated) == 1 / 2
        assert sum(weights[i] for i in present[0]) / sum(weights[i] for i in evaluated) == 2 / 3
        assert set.union(*present) == evaluated


@pytest.mark.skipif(
    not hasattr(msm.Interactions, "temporal_presence"), reason="MolSysMT temporal presence API unavailable"
)
def test_linked_contact_timeline_preserves_local_samples_and_comparison(tmp_path):
    recipe = run_path(str(Path(__file__).parents[1] / "docs/content/user/cookbook/contact_timeline.py"))
    path = tmp_path / "contact.msv"
    with recipe["make_view"]() as view:
        view.save_session(path)

    with msv.load_session(path) as view, demo["pentalanine"] as source:
        assert view.player.index == 3
        assert view.active_selection.atom_indices == [0, 18]
        expected = [0, 8, 3, 0, 8]
        xyz = puw.get_value(source.get_coordinates(selection=[0, 18]), to_unit="angstrom")[expected]
        distances = np.linalg.norm(xyz[:, 0] - xyz[:, 1], axis=1)
        np.testing.assert_allclose(view.measurements.frame_series("distance")["values"], distances)
        report = view.interactions.contact_persistence("contact", group_pair=(0, 2))
        counts = [int(value <= 7.2) if i in (0, 1, 3) else None for i, value in enumerate(distances)]
        assert counts == [1, 0, None, 1, None]
        assert report["pairs"][0]["fraction"] == 2 / 3
        plot = view.trajectory_plot.records()[0]["series"][0]
        assert plot["values"] == counts
        assert plot["observation"]["source_frames"] == expected
        assert plot["observation"]["coverage"] == [
            "observed",
            "evaluated-absent",
            "unevaluated",
            "observed",
            "excluded",
        ]
        action = {
            **{key: report[key] for key in ("tag", "analysis_revision", "query_revision", "system_revision")},
            "group_pair": [0, 2],
            "action": "select_contact_persistence_frame",
        }
        for i in range(len(expected)):
            row = report["frames"][i]
            assert (row["frame"], row["source_frame"], row["count"]) == (i, expected[i], counts[i])
            assert row["status"] == plot["observation"]["coverage"][i]
            dispatch_panel_action(view, {**action, "frame": i})
            assert view.player.index == i
            assert view.active_selection.atom_indices == ([0, 18] if counts[i] else [])
            state = view.export_state()
            assert state["view"]["trajectory_comparison"] == {"structure_index": 1, "sync_cameras": True}
            assert view.measurements.records()[0]["options"]["value"] == pytest.approx(distances[i])

        view.interactions["contact"].set_filter(structure_indices=[0, 1])
        updated = view.interactions.contact_persistence("contact", group_pair=(0, 2))
        assert updated["pairs"][0]["fraction"] == 1 / 2
        assert updated["frames"][3]["status"] == "excluded"
        with pytest.raises(ValueError, match="stale"):
            dispatch_panel_action(view, {**action, "frame": 3})
        assert view.player.index == 4 and view.active_selection.atom_indices == []
        assert view.trajectory_plot.records()[0]["series"][0] == plot


def test_contact_trajectory_from_molsysmt_distances(view):
    a, b = 0, 18
    values = puw.get_value(
        msm.structure.get_distances(view.molsys, selection=[a], selection_2=[b], pbc=False), to_unit="angstrom"
    ).ravel()
    cutoff = float(np.median(values))
    result = msm.Interactions.from_records(
        [
            {
                "structure_index": i,
                "interaction_type": "contact",
                "participants": [{"role": "atom", "atom_indices": [atom]} for atom in [a, b]],
                "measurements": {"distance": float(v)},
            }
            for i, v in enumerate(values)
            if v <= cutoff
        ],
        n_atoms=view.molsys.get_n_atoms(),
        n_structures=3,
        evaluated_structure_indices=[0, 1, 2],
        structure_source_indices=[0, 8, 3],
        source_n_structures=9,
        source_id="pentalanine",
        measure_units={"distance": "angstrom"},
        method="molsysmt.structure.get_distances",
        parameters={"pbc": False, "cutoff_angstrom": cutoff},
    )
    view.interactions.attach(result, name="ca-control", assume_aligned=True)
    view.interactions.add("ca-control", tag="observed-distance")
    anchor = int(np.argmin(values))
    view.player.go_to_structure(anchor)
    page = view.interactions.inspect("observed-distance")
    trace = view.interactions.observation_frames(
        "observed-distance",
        page["observations"][0]["occurrence_index"],
        structure_index=anchor,
        analysis_revision=page["analysis_revision"],
        query_revision=page["query_revision"],
    )
    assert [row["source_frame"] for row in trace["rows"]] == [0, 8, 3]
    assert [row["count"] for row in trace["rows"]] == (values <= cutoff).astype(int).tolist()
    if hasattr(msm.Interactions, "temporal_presence"):
        group_pair = msm.get(view.molsys, element="atom", selection=[a, b], group_index=True)
        aggregate = view.interactions.contact_persistence("observed-distance", group_pair=group_pair)
        assert aggregate["pairs"][0]["fraction"] == np.count_nonzero(values <= cutoff) / len(values)
        assert [row["source_frame"] for row in aggregate["frames"]] == [0, 8, 3]


def test_sparse_visual_projection_and_inspection_keep_parallel_identity(view):
    obj = view.interactions.add("contacts", tag="hb")
    payload = view.interactions._messages()[0]
    assert payload["coordinate_unit"] == "nm"
    assert payload["n_observations"] == 3 and payload["n_supported"] == 2 and payload["n_skipped"] == 1
    assert payload["status"] == "partial"
    assert [link["occurrence_index"] for link in payload["links"]] == [0, 1]
    xyz = puw.get_value(msm.get(view.molsys, coordinates=True, structure_indices=[0]), to_unit="nm")[0]
    assert payload["links"][0]["start"] == pytest.approx(xyz[1])
    assert payload["links"][0]["end"] == pytest.approx(xyz[2])
    inspection = view.interactions.inspect("hb", offset=2, limit=1)
    assert inspection["total"] == 3
    assert inspection["observations"][0]["participants"][0]["atom_indices"] == [3, 4]
    assert inspection["observations"][0]["occurrence_index"] == 2
    json.dumps(_to_plain(inspection), allow_nan=False)
    assert "occurrence_indices" not in view.interactions.records()[0]
    assert view.layers[obj.layer_tag].members[("interaction", "hb")] is obj


def test_frame_coverage_is_distinct_from_visual_filter(view):
    obj = view.interactions.add("contacts")
    assert view.interactions._frame(obj, 1)["status"] == "evaluated"
    assert view.interactions._frame(obj, 1)["n_observations"] == 0
    assert view.interactions._frame(obj, 2)["status"] == "unevaluated"
    obj.set_filter(structure_indices=[0, 2])
    assert view.interactions._frame(obj, 1)["status"] == "excluded"
    obj.set_filter(selection=[0], mode="within_selection")
    assert view.interactions._frame(obj, 0)["n_observations"] == 0
    obj.set_filter(selection=[0], selection_2=[2], mode="between_selections")
    assert view.interactions._frame(obj, 0)["n_supported"] == 2


@pytest.mark.parametrize("owner", ["primary", "host", "canvas-a", "canvas-b"])
def test_frame_query_replies_belong_only_to_the_requesting_canvas(view, owner):
    """Independent renderers may legitimately reuse the same local query ID."""
    view.interactions.add("contacts", tag="hb")
    view._ready = True
    host = f"widget-host:{view._binary_session_id}"
    view._endpoint_transfers.register("canvas-a", "canvas")
    view._endpoint_transfers.register("canvas-b", "canvas")
    view._endpoint_transfers.register("studio", "panel")
    owner = host if owner == "host" else owner
    sent = []
    view.widget.send = lambda message, buffers=None: sent.append(dict(message))
    for frame in (0, 1):
        sent.clear()
        view._handle_frontend_event(
            {"event": "request_interaction_frame", "frame": frame, "request_id": 9, "_query_endpoint_id": owner}
        )
        assert [message["op"] for message in sent] == ["set_interaction_frame", "interaction_frame_complete"]
        assert all(message["target_endpoint_id"] == (host if owner == "primary" else owner) for message in sent)
        assert all(message["request_id"] == 9 for message in sent)
        assert sent[0]["frame"] == frame
        assert len(sent[0]["links"]) == (2 if frame == 0 else 0)
    assert view.player.index == 0


def test_legacy_primary_frame_query_is_not_broadcast_to_popups(view):
    view.interactions.add("contacts", tag="hb")
    view._ready = True
    view._endpoint_transfers.register("canvas-a", "canvas")
    sent = []
    view.widget.send = lambda message, buffers=None: sent.append(dict(message))
    view._handle_frontend_event({"event": "request_interaction_frame", "frame": 0, "request_id": 1})
    assert len(sent) == 2
    assert all(message["target_endpoint_id"] == f"widget-host:{view._binary_session_id}" for message in sent)


@pytest.mark.parametrize("owner", ["closed", "foreign", "studio", None, 7, {}])
def test_frame_query_does_not_reply_to_non_canvas_endpoints(view, owner):
    view.interactions.add("contacts", tag="hb")
    view._ready = True
    view._endpoint_transfers.register("closed", "canvas")
    view._endpoint_transfers.close("closed")
    view._endpoint_transfers.register("studio", "panel")
    sent = []
    view.widget.send = lambda message, buffers=None: sent.append(dict(message))
    view._handle_frontend_event(
        {"event": "request_interaction_frame", "frame": 0, "request_id": 9, "_query_endpoint_id": owner}
    )
    assert not sent


def test_invalid_frame_query_reports_failure_only_to_its_canvas(view):
    view.interactions.add("contacts", tag="hb")
    view._ready = True
    view._endpoint_transfers.register("canvas-a", "canvas")
    view._endpoint_transfers.register("canvas-b", "canvas")
    sent = []
    view.widget.send = lambda message, buffers=None: sent.append(dict(message))
    view._handle_frontend_event(
        {"event": "request_interaction_frame", "frame": 99, "request_id": 9, "_query_endpoint_id": "canvas-a"}
    )
    assert len(sent) == 1
    assert sent[0]["op"] == "backend_error_occurred"
    assert sent[0]["target_endpoint_id"] == "canvas-a"
    assert sent[0]["request_id"] == 9


def test_live_host_open_and_close_own_the_query_endpoint_lifetime(view):
    view.interactions.add("contacts", tag="hb")
    view._ready = True
    view._handle_frontend_event({"event": "popup_endpoint_opened", "mode": "canvas", "popup_endpoint_id": "qt"})
    sent = []
    view.widget.send = lambda message, buffers=None: sent.append(dict(message))
    query = {"event": "request_interaction_frame", "frame": 0, "request_id": 9, "_query_endpoint_id": "qt"}
    view._handle_frontend_event(query)
    assert len(sent) == 2
    assert all(message["target_endpoint_id"] == "qt" for message in sent)
    view._handle_frontend_event({"event": "popup_endpoint_closed", "popup_endpoint_id": "qt"})
    sent.clear()
    view._handle_frontend_event(query)
    assert not sent


@pytest.mark.parametrize("mode", [None, {}, [], "foreign"])
def test_invalid_host_popup_mode_cannot_register_a_query_owner(view, mode):
    view._handle_frontend_event({"event": "popup_endpoint_opened", "mode": mode, "popup_endpoint_id": "invalid"})
    assert view._endpoint_transfers.state("invalid") is None


def test_inspector_tracks_query_revision_and_respects_excluded_frames(view):
    obj = view.interactions.add("contacts", tag="hb")
    original = view.interactions.inspect("hb")
    obj.set_filter(selection=[0, 1, 2], mode="within_selection", structure_indices=[1])
    excluded = view.interactions.inspect("hb", structure_index=0)
    assert excluded["status"] == "excluded" and excluded["total"] == 0
    assert excluded["observations"] == []
    assert excluded["query_revision"] != original["query_revision"]
    assert excluded["analysis_revision"] == original["analysis_revision"]
    assert "atom_indices" not in excluded["evaluation_scope"]
    obj.set_filter(selection=[0], mode="involving_selection")
    assert view.interactions.inspect("hb")["total"] == 2


def test_inspector_metadata_budget_preserves_complete_scientific_data(view):
    parameters = {"note": "x" * (512 * 1024)}
    result = msm.Interactions.from_records(
        [],
        n_atoms=view.molsys.get_n_atoms(),
        n_structures=3,
        evaluated_structure_indices=[0],
        method="synthetic_metadata_budget",
        parameters=parameters,
    )
    view.interactions.attach(result, name="large-metadata", assume_aligned=True)
    view.interactions.add("large-metadata", tag="metadata")
    reply = view.interactions.inspect("metadata")
    assert reply["status"] == "inspection-limit" and reply["total"] == 0
    assert reply["observations"] == [] and "metadata" in reply["limit_reason"]
    assert len(json.dumps(_to_plain(reply)).encode()) < 512 * 1024
    assert view.interactions.get_analysis("large-metadata").parameters == parameters


def test_oversized_frame_is_refused_before_occurrence_materialization(view):
    source = view.interactions.get_analysis("contacts")
    count = 50001
    result = msm.Interactions(
        n_atoms=source.n_atoms,
        n_structures=source.n_structures,
        evaluated_structure_indices=[0],
        relation_types=["hbond"],
        relation_participant_offsets=[0, 3],
        participant_roles=["donor", "hydrogen", "acceptor"],
        participant_atom_offsets=[0, 1, 2, 3],
        participant_atoms=[0, 1, 2],
        occurrence_structures=np.zeros(count, dtype=np.int64),
        occurrence_relations=np.zeros(count, dtype=np.int64),
        occurrence_evidence=np.zeros(count, dtype=np.int32),
        evidence_labels=["synthetic"],
        measurements={"distance": np.full(count, 0.2)},
        measure_units={"distance": "nm"},
        method="dense_frame_fixture",
    )
    view.interactions.attach(result, name="large", assume_aligned=True)
    materialized = []
    previous = sys.getprofile()
    serializer_code = inspect.unwrap(msm.Interactions.to_dict).__code__

    def record_call(frame, event, arg):
        if previous is not None:
            previous(frame, event, arg)
        if event == "call" and frame.f_code is serializer_code:
            materialized.append(frame.f_code.co_name)

    sys.setprofile(record_call)
    try:
        # The real serializer must be observed, even behind shared decorators.
        source.query(structure_indices=[0]).to_dict()
        assert materialized == ["to_dict"], "The guard must detect actual occurrence materialization."
        materialized.clear()
        obj = view.interactions.add("large", tag="large")
        payload = view.interactions._frame(obj, 0)
        inspection = view.interactions.inspect("large")
    finally:
        sys.setprofile(previous)
    assert materialized == [], "Rejected frames must not copy occurrence columns first."
    assert payload["status"] == "render-limit" and payload["n_observations"] == count
    assert inspection["status"] == "evaluated" and inspection["total"] == count
    assert len(inspection["observations"]) == 50 and inspection["next_offset"] == 50
    assert inspection["limit_reason"] is None


def test_context_deletion_keeps_same_tag_shapes_and_measurements(view):
    view.interactions.add("contacts", tag="same")
    view.shapes.add_sphere(center="[0, 0, 0] nm", radius="0.1 nm", tag="same")
    view.measurements.add_distance(selection_a=[0], selection_b=[1], tag="same")
    view._handle_frontend_event({"event": "interaction_context_action", "action": "delete_interaction", "tag": "same"})
    assert not view.interactions.contains("same")
    assert view.shapes.contains("same") and view.measurements.contains("same")


def test_scene_lifecycle_history_layers_and_scientific_delete_guard(view):
    result = view.interactions.get_analysis("contacts")
    obj = view.interactions.add("contacts", tag="same")
    view.annotations.add(text="label", atom_indices=[0], tag="same")
    obj.set_tag("renamed")
    obj.set_color("#336699")
    obj.set_radius("0.3 angstroms")
    obj.set_alpha(0.5)
    view.layers.add("shared")
    obj.set_layer_tag("shared")
    assert view.layers["shared"].members[("interaction", "renamed")] is obj
    obj.hide()
    view.history.undo()
    assert not view.interactions["renamed"]._hidden
    state = view.export_state()
    view.interactions.delete("renamed")
    assert view.interactions.get_analysis("contacts") is result
    view.history.undo()
    obj = view.interactions["renamed"]
    assert obj.style == {"color": 0x336699, "alpha": 0.5, "radius_nm": pytest.approx(0.03), "radius_unit": "nm"}
    with pytest.raises(ValueError, match="referenc"):
        view.interactions.delete_analysis("contacts")
    view.import_state(state)
    assert view.interactions["renamed"].layer_tag == "shared"
    view.interactions.clear()
    view.interactions.delete_analysis("contacts")
    assert view.interactions.analyses() == [] and not view.history.can_undo()


def test_state_reference_mismatch_is_rejected_before_scene_mutation(view):
    obj = view.interactions.add("contacts")
    state = view.export_state()
    invalid = deepcopy(state)
    invalid["interactions"][0]["analysis_revision"] = "sha256:wrong"
    with pytest.raises(ValueError, match="different scientific analysis"):
        view.import_state(invalid)
    assert view.interactions[obj.tag] is obj
    invalid = deepcopy(state)
    invalid["interaction_state_version"] = 900
    with pytest.raises(ValueError, match="Unsupported interaction state"):
        view.import_state(invalid)
    assert view.interactions[obj.tag] is obj


def test_periodic_participants_are_shifted_relative_to_donor(view):
    box = np.array([[2.0, 0.0, 0.0], [0.5, 2.0, 0.0], [0.0, 0.0, 2.0]])
    msm.set(view.molsys, box=puw.quantity(np.repeat(box[None], 3, axis=0), "nm"))
    participants = [
        {"role": role, "atom_indices": [index]} for index, role in enumerate(("donor", "hydrogen", "acceptor"))
    ]
    result = msm.Interactions.from_records(
        [
            {
                "structure_index": 0,
                "interaction_type": "hbond",
                "participants": participants,
                "images": [[1, 0, 0], [1, 1, 0], [2, 1, 0]],
            }
        ],
        n_atoms=view.molsys.get_n_atoms(),
        n_structures=3,
        evaluated_structure_indices=[0],
        method="periodic_fixture",
    )
    view.interactions.attach(result, name="periodic", assume_aligned=True)
    obj = view.interactions.add("periodic")
    link = view.interactions._frame(obj, 0)["links"][0]
    xyz = puw.get_value(msm.get(view.molsys, coordinates=True, structure_indices=[0]), to_unit="nm")[0]
    assert link["start"] == pytest.approx(xyz[1] + box[1])
    assert link["end"] == pytest.approx(xyz[2] + box[0] + box[1])


def test_static_export_and_live_snapshots_have_different_frame_contracts(view):
    view.interactions.add("contacts", tag="hb")
    live = view._build_embedded_runtime_snapshot()
    assert any(msg["op"] == "set_interaction_frame" for msg in live)
    assert any(msg["op"] == "set_interaction_summaries" for msg in live)
    static = view._build_static_export_snapshot()
    assert not any(msg["op"] == "set_interaction_frame" for msg in static)
    frames = next(msg["frames"] for msg in static if msg["op"] == "set_interaction_series")
    assert [item["status"] for item in frames] == ["partial", "evaluated", "unevaluated"]
    assert view.interactions._frame(view.interactions["hb"], 0)["frame"] == 0


def test_native_panel_actions_and_frame_request_are_json_safe(view):
    dispatch_panel_action(
        view, {"action": "create_interaction", "source": "stored", "analysis_name": "contacts", "tag": "hb"}
    )
    dispatch_panel_action(
        view,
        {
            "action": "edit_interaction",
            "tag": "hb",
            "color": "#336699",
            "radius_nm": 0.03,
            "radius_unit": "nm",
            "alpha": 0.5,
        },
    )
    view.history.undo()
    assert view.interactions["hb"].style["color"] == 0x34D399
    view._ready = True
    view._handle_frontend_event({"event": "request_interaction_frame", "frame": 1, "request_id": 9})
    assert view.player.index == 0
    dispatch_panel_action(view, {"action": "inspect_interaction", "tag": "hb", "frame": 0, "request_id": 10})
    dispatch_panel_action(view, {"action": "toggle_interaction_visibility", "tag": "hb"})
    assert view.interactions["hb"]._hidden


def test_session_roundtrip_keeps_visual_references_and_occurrences(view, tmp_path):
    view.interactions.add("contacts", tag="hb").hide()
    path = tmp_path / "interactions.msvz"
    view.save_session(path)
    restored = msv.load_session(path)
    assert restored.interactions.tags() == ["hb"]
    assert restored.interactions["hb"]._hidden
    assert [link["occurrence_index"] for link in restored.interactions._messages()[0]["links"]] == [0, 1]


@pytest.mark.parametrize("damage", ["signature", "style", "filter", "version"])
def test_session_rejects_invalid_scientific_scene_before_replacing_destination(view, tmp_path, damage):
    from ipywidgets.widgets.widget import _instances

    view.interactions.add("contacts", tag="hb")
    path = tmp_path / "invalid-scientific-scene.msv"
    view.save_session(path)
    with zipfile.ZipFile(path) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    state = json.loads(members["state.json"])
    record = state["interactions"][0]
    if damage == "signature":
        record["analysis_revision"] = "sha256:wrong"
    elif damage == "style":
        record["style"]["radius_unit"] = "angstrom"
    elif damage == "filter":
        record["filter"]["structure_indices"] = [999]
    else:
        state["interaction_state_version"] = 999
    members["state.json"] = json.dumps(state).encode()
    with zipfile.ZipFile(path, "w") as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)
    with demo["dialanine"] as destination:
        destination.annotations.add("keep", atom_indices=[0], tag="keep")
        handle = destination.annotations.get("keep")
        system = destination.molsys
        original = deepcopy(destination.export_state())
        widgets = set(_instances)
        with pytest.raises(ValueError):
            msv.load_session(path, view=destination)
        assert destination.molsys is system
        assert destination.export_state() == original
        assert destination.annotations.get("keep") is handle
        assert set(_instances) == widgets


def test_filter_owns_the_submitted_interaction_types(view):
    obj = view.interactions.add("contacts")
    types = ["hbond"]
    obj.set_filter(interaction_types=types, skip_digestion=True)
    types.append("pi_stacking")
    assert obj.filter["interaction_types"] == ["hbond"]


def test_invalid_visual_edits_leave_valid_configuration(view):
    obj = view.interactions.add("contacts")
    before = deepcopy(obj.filter)
    with pytest.raises(ValueError):
        obj.set_filter(selection=[0], selection_2=[0], mode="between_selections")
    assert obj.filter == before
    with pytest.raises(ValueError):
        obj.set_radius("0 nm")
    with pytest.raises(ValueError):
        obj.set_alpha(float("nan"))
    with pytest.raises(KeyError):
        view.interactions.info("missing")


def test_damaged_filter_survives_state_roundtrip_and_can_be_repaired(view):
    view.interactions.add("contacts", selection=[0], tag="hb")
    state = view.export_state()
    state["interactions"][0]["broken"] = True
    state["interactions"][0]["filter"]["selection"] = [view.molsys.get_n_atoms() + 10]
    view.import_state(state)
    restored = view.interactions["hb"]
    assert restored.broken and view.interactions.info("hb")["status"] == "broken"
    restored.set_filter(selection=[0])
    assert not restored.broken and view.interactions.info("hb")["n_supported"] == 2


def test_structural_removal_preserves_a_broken_set_and_invalidates_coverage(view):
    size = view.molsys.get_n_atoms()
    obj = view.interactions.add("contacts", tag="hb", selection=[size - 1])
    extracted = msm.extract(view.molsys, selection=list(range(size - 1)))
    view.apply_system_edit(extracted, atom_index_map={i: i for i in range(size - 1)})
    assert view.interactions["hb"] is obj and obj.broken
    assert view.interactions.info("hb")["status"] == "broken"
    assert view.interactions.get_analysis("contacts").evaluated_structure_indices.size == 0
    view.import_state(view.export_state())
    assert view.interactions["hb"].broken
    view.interactions["hb"].set_filter(selection=[0])
    assert view.interactions.info("hb")["status"] == "unevaluated"


def test_panel_form_validation_precedes_all_visual_mutations(view):
    obj = view.interactions.add("contacts", tag="hb")
    with pytest.raises(ValueError, match="Invalid interaction radius_nm"):
        dispatch_panel_action(
            view, {"action": "edit_interaction", "tag": "hb", "new_tag": "changed", "color": "#336699", "radius_nm": -1}
        )
    assert view.interactions["hb"] is obj and obj.style["color"] == 0x34D399
    with pytest.raises(ValueError):
        view.interactions.inspect("hb", limit=201, skip_digestion=True)


def test_panel_calculation_and_file_routes_publish_then_create_sets(view, tmp_path):
    dispatch_panel_action(
        view,
        {
            "action": "create_interaction",
            "source": "calculate",
            "analysis_name": "buch",
            "tag": "calculated",
            "calculation": {"kind": "hbond", "structure_indices": [0], "distance_threshold": "0.23 nm"},
        },
    )
    assert view.interactions["calculated"].analysis_name == "buch"
    assert view.interactions.get_analysis("buch").evaluated_structure_indices.tolist() == [0]
    path = tmp_path / "analysis.h5msm"
    msm.h5msm.write_layers(str(path), interactions={"stored": view.interactions.get_analysis("contacts")})
    content = {
        "action": "create_interaction",
        "source": "file",
        "analysis_name": "loaded",
        "tag": "loaded-set",
        "filename": str(path),
        "file_analysis_name": "stored",
    }
    with pytest.raises(ValueError, match="assume_aligned=True"):
        dispatch_panel_action(view, content)
    assert view.interactions.get("loaded-set") is None
    content["assume_aligned"] = True
    dispatch_panel_action(view, content)
    assert view.interactions.info("loaded-set")["n_observations"] == 3
    content = {
        "action": "create_interaction",
        "source": "calculate",
        "analysis_name": "retained",
        "tag": "calculated",
        "calculation": {"kind": "disulfide_candidate", "structure_indices": [0]},
    }
    with pytest.raises(ValueError, match="was stored"):
        dispatch_panel_action(view, content)
    assert view.interactions.get_analysis("retained").evaluated_structure_indices.tolist() == [0]


def test_radius_unit_is_declared_and_checked_before_restore(view):
    obj = view.interactions.add("contacts", tag="hb")
    obj.set_radius("0.3 angstroms")
    assert obj.style["radius_unit"] == "nm"
    assert obj.style["radius_nm"] == pytest.approx(0.03)
    state = view.export_state()
    state["interactions"][0]["style"]["radius_unit"] = "angstrom"
    with pytest.raises(ValueError, match="Invalid interaction display style"):
        view.import_state(state)
    assert view.interactions["hb"] is obj


@pytest.mark.parametrize(
    "legacy,canonical,expected",
    [
        ("incident", "involving_selection", [0, 1]),
        ("internal", "within_selection", []),
        ("cross", "across_selection_boundary", [0, 1]),
        ("between", "between_selections", [0, 1]),
    ],
)
def test_legacy_query_filters_migrate_through_state_and_sessions(view, tmp_path, legacy, canonical, expected):
    view.interactions.add(
        "contacts",
        tag="hb",
        selection=[0],
        selection_2=[2] if canonical == "between_selections" else None,
        mode=canonical,
        structure_indices=[2, 0, 1],
    )
    original_analysis = view.interactions.get_analysis("contacts")
    signature = view.interactions.records()[0]["analysis_revision"]
    state = view.export_state()
    assert state["interaction_state_version"] == 2
    state["interaction_state_version"] = 1
    state["interactions"][0]["filter"]["mode"] = legacy
    snapshot = deepcopy(state)
    view.import_state(state)
    assert state == snapshot, "import must not mutate the supplied state"
    assert view.interactions.get_analysis("contacts") is original_analysis
    assert view.interactions["hb"].filter["mode"] == canonical
    assert view.interactions.records()[0]["analysis_revision"] == signature
    queried = view.interactions.query("contacts", **view.interactions["hb"].filter).to_dict()
    np.testing.assert_array_equal(queried["occurrence_indices"], expected)
    np.testing.assert_array_equal(queried["evaluated_structure_indices"], [0, 1])
    assert view.interactions._frame(view.interactions["hb"], 2)["status"] == "unevaluated"
    assert view.interactions._frame(view.interactions["hb"], 1)["status"] == "evaluated"

    path = tmp_path / "legacy-query-filter.msv"
    view.save_session(path)
    with zipfile.ZipFile(path) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    saved_state = json.loads(members["state.json"])
    saved_state["interaction_state_version"] = 1
    saved_state["interactions"][0]["filter"]["mode"] = legacy
    members["state.json"] = json.dumps(saved_state).encode()
    with zipfile.ZipFile(path, "w") as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)
    restored = msv.load_session(path)
    try:
        assert restored.interactions["hb"].filter["mode"] == canonical
        assert restored.interactions.records()[0]["analysis_revision"] == signature
        assert restored.export_state()["interaction_state_version"] == 2
        np.testing.assert_array_equal(
            restored.interactions.query("contacts", **restored.interactions["hb"].filter).to_dict()[
                "occurrence_indices"
            ],
            expected,
        )
    finally:
        restored.close()


@pytest.mark.parametrize("broken", [False, True])
@pytest.mark.parametrize(
    "version,mode",
    [(2, "incident"), (1, "bogus"), (1, []), (True, "involving_selection"), (1.0, "involving_selection")],
)
def test_invalid_saved_query_vocabulary_is_refused_before_mutation(view, broken, version, mode):
    obj = view.interactions.add("contacts", tag="keep")
    before = view.export_state()
    invalid = deepcopy(before)
    invalid["interaction_state_version"] = version
    invalid["interactions"][0]["filter"]["mode"] = mode
    invalid["interactions"][0]["broken"] = broken
    with pytest.raises(ValueError):
        view.import_state(invalid)
    assert view.export_state() == before
    assert view.interactions["keep"] is obj


def test_broken_legacy_filter_migrates_without_repairing_its_selection(view):
    view.interactions.add("contacts", tag="hb", selection=[0])
    state = view.export_state()
    invalid_selection = [view.molsys.get_n_atoms() + 10]
    state["interactions"][0]["broken"] = True
    state["interactions"][0]["filter"]["selection"] = invalid_selection
    state["interaction_state_version"] = 1
    state["interactions"][0]["filter"]["mode"] = "incident"
    view.import_state(state)
    restored = view.interactions["hb"]
    assert restored.broken
    assert restored.filter["mode"] == "involving_selection"
    assert restored.filter["selection"] == invalid_selection
    restored.set_filter(selection=[0])
    assert not restored.broken
