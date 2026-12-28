"""Explicit interchain correspondence and portable scientific evidence."""

import csv
import json

import molsysmt as msm
import pytest
from devtools.benchmarks.tctim_interface_fixture import make_interface_view
from molsysviewer._pyunitwizard import puw

import molsysviewer as msv

PAIRS = [(0, 0), (249, 249)]
WEIGHTS = [2, 1, 50, 100]


def compare(primary, reference, **kwargs):
    return primary.interactions.compare_interfaces(
        "interface", reference.interactions["interface"], group_pairs=PAIRS, reference_weights=WEIGHTS, **kwargs
    )


def test_saved_tctim_compares_weightings_and_exports_without_detectors(tmp_path, monkeypatch):
    path = tmp_path / "contacts.msv"
    with make_interface_view(source_frames=[4, 9, 18, 25]) as original:
        expected = compare(original, original)
        original.save_session(path)

    monkeypatch.setattr(msm.interactions.hydrophobic, "get_hydrophobic_interactions", None)
    monkeypatch.setattr(msm.interactions, "__all__", ())
    target = tmp_path / "report"
    with msv.load_session(path) as primary, msv.load_session(path) as reference:
        assert not primary.interactions.calculation_families()
        with puw.context(standard_units=["angstrom", "ps"]):
            report = compare(primary, reference, output_directory=target)
        assert primary.player.index == reference.player.index == 0
        assert primary.active_selection.atom_indices == []
    assert report == expected == json.loads((target / "comparison.json").read_text())
    assert report["schema"] == "molsysviewer.interface-comparison@1"
    assert report["group_pairs"] == [[0, 0], [249, 249]]
    (pair,) = report["pairs"]
    assert pair["primary"]["group_indices"] == pair["reference"]["group_indices"] == [0, 249]
    assert pair["primary"]["fraction"] == 0.5
    assert pair["reference"]["fraction"] == 2 / 3
    assert pair["reference_minus_primary"] == pytest.approx(1 / 6)
    assert [report[side]["denominator"] for side in ("primary", "reference")] == [2, 3]
    assert report["reference"]["parameters"]["synthetic"] is True
    assert report["reference"]["measure_units"] == {"distance": "nm"}
    assert report["reference"]["filter"]["structure_indices"] == [0, 1, 2]
    frames = pair["reference"]["frames"]
    assert [row["status"] for row in frames] == ["observed", "evaluated-absent", "unevaluated", "excluded"]
    assert [row["count"] for row in frames] == [3, 0, None, None]
    with (target / "contacts.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 8
    ref = [row for row in rows if row["side"] == "reference"]
    assert [int(row["source_frame"]) for row in ref] == [4, 9, 18, 25]
    assert [float(row["input_weight"]) for row in ref] == WEIGHTS
    assert json.loads(ref[0]["other_group_indices"]) == [0, 249]
    assert json.loads(ref[0]["provenance"])["source_n_structures"] == 26
    assert [row["count"] for row in ref] == ["3", "0", "", ""]
    assert [row["status"] for row in ref] == [row["status"] for row in frames]
    assert [row["evaluated"] for row in ref] == ["True", "True", "False", "True"]
    assert json.loads(ref[0]["measure_units"]) == {"distance": "nm"}
    assert json.loads(ref[0]["filter"]) == report["reference"]["filter"]
    assert ref[0]["analysis_revision"] == report["reference"]["analysis_revision"]
    observed = json.loads(ref[0]["observations"])
    assert len({row["occurrence_index"] for row in observed}) == 3
    assert sorted(row["measurements"]["distance"] for row in observed) == pytest.approx([0.30, 0.31, 0.35])


def test_geometric_tctim_reopens_without_the_distance_calculator(tmp_path, monkeypatch):
    from pathlib import Path
    from runpy import run_path

    recipe = run_path(str(Path(__file__).parents[1] / "docs/content/user/cookbook/tctim_interface_figure.py"))
    path = tmp_path / "ca.msv"
    with msv.demo["1TCD"] as view:
        recipe["prepare_scene"](view)
        measurement = recipe["scientific_record"](view, "interface")
        assert measurement["n_contacts"] == 103
        assert recipe["recalculate"](view, measurement) < 2e-5
        indices = [item["group_index"] for item in measurement["residues"]]
        assert len(set(indices)) == 68
        pairs = [(index, index) for index in indices]
        original = view.interactions.compare_interfaces("interface", view.interactions["interface"], group_pairs=pairs)
        view.save_session(path)
    monkeypatch.delattr(msm.structure, "get_distances")
    with msv.load_session(path) as restored:
        report = restored.interactions.compare_interfaces(
            "interface", restored.interactions["interface"], group_pairs=pairs, output_directory=tmp_path / "ca"
        )
    assert report == original
    assert len(report["pairs"]) == 103
    assert report["primary"]["source_id"] == "PDB:1TCD"
    assert report["primary"]["measure_units"] == {"distance": "angstrom"}
    assert all(row["reference_minus_primary"] == 0 for row in report["pairs"])
    assert all(
        0 < row["primary"]["frames"][0]["observations"][0]["measurements"]["distance"] <= 8 for row in report["pairs"]
    )


def test_partial_map_and_disjoint_pairs_are_distinct_from_zero_weight(tmp_path):
    with make_interface_view() as left, make_interface_view(second_relation_frame=1) as right:
        reference = right.interactions["interface"]
        compare_sets = left.interactions.compare_interfaces
        partial = compare_sets("interface", reference, group_pairs=[[0, 0]], output_directory=tmp_path / "partial")
        with (tmp_path / "partial" / "contacts.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert {row["pair_index"] for row in rows if row["side"] == "primary"} == {"0"}
        assert {row["pair_index"] for row in rows if row["side"] == "reference"} == {"1"}
        assert all(json.loads(row["other_group_indices"]) == [0, None] for row in rows)
        a, b = partial["pairs"]
        assert a["reference"] is b["primary"] is None
        assert a["primary"]["fraction"] == 0.5 and b["reference"]["fraction"] == 1
        assert a["reference_minus_primary"] is b["reference_minus_primary"] is None
        assert partial["primary"]["n_intrachain_pairs"] == 1
        mapped = compare_sets("interface", reference, group_pairs=[[249, 249], [1, 0], [0, 1]])
        first, second = mapped["pairs"]
        assert first["primary"]["group_indices"] == [0, 249] and first["reference"]["group_indices"] == [1, 249]
        assert [pair["reference_minus_primary"] for pair in (first, second)] == [-0.5, 1.0]
        assert second["primary"]["frames"][0]["status"] == "evaluated-absent"
        zero = compare_sets("interface", reference, group_pairs=PAIRS, weights=[0, 0, 3, 3])
        (row,) = zero["pairs"]
        assert row["primary"]["n_present"] == 1 and row["primary"]["fraction"] is None
        assert row["reference_minus_primary"] is None
        with right.extract(structure_indices=[2, 1, 0]) as reordered:
            changed = compare_sets("interface", reordered.interactions["interface"], group_pairs=PAIRS)
            assert [frame["source_frame"] for frame in changed["reference"]["coverage"]] == [2, 1, 0]
            assert [frame["count"] for frame in changed["pairs"][0]["reference"]["frames"]] == [None, 1, 2]


def test_empty_interface_keeps_coverage_and_quoted_provenance(tmp_path):
    with make_interface_view() as view:
        tag = '=1+2,"empty"'
        saved = view.interactions.add("contacts", tag=tag, structure_indices=[1, 2])
        report = view.interactions.compare_interfaces(
            tag, saved, group_pairs=PAIRS, output_directory=tmp_path / "empty"
        )
    assert report["pairs"] == [] and report["primary"]["denominator"] == 1
    with (tmp_path / "empty" / "contacts.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 8 and all(row["status"] == "coverage" and row["count"] == "" for row in rows)
    assert all(json.loads(row["provenance"])["tag"] == tag for row in rows)
    assert all(not value.startswith("=") for row in rows for value in row.values())


def test_occurrence_ids_and_parallel_counts_across_page_boundary():
    with make_interface_view() as view:
        source = view.interactions.get_analysis("contacts")
        indices = msm.get(view.molsys, element="group", selection=[0, 249], atom_index=True)
        atoms = [{"role": "atom", "atom_indices": [int(group[0])]} for group in indices]
        records = [
            {
                "structure_index": 0,
                "interaction_type": "contact",
                "participants": atoms,
                "measurements": {"distance": d},
            }
            for d in range(203)
        ]
        analysis = msm.Interactions.from_records(
            records,
            n_atoms=source.n_atoms,
            n_structures=4,
            evaluated_structure_indices=[0, 1],
            method="synthetic",
            measure_units={"distance": "angstrom"},
        )
        view.interactions.attach(analysis, name="parallel", assume_aligned=True)
        saved = view.interactions.add("parallel", tag="page")
        report = view.interactions.compare_interfaces("page", saved, group_pairs=PAIRS)
    (row,) = report["pairs"]
    primary = row["primary"]
    assert primary["n_present"] == 1 and primary["fraction"] == 0.5
    assert primary["frames"][0]["count"] == 203
    observations = primary["frames"][0]["observations"]
    assert len({item["occurrence_index"] for item in observations}) == 203
    assert sorted(item["measurements"]["distance"] for item in observations) == list(range(203))


def test_weight_axes_and_comparison_limits_fail_before_writing(tmp_path, monkeypatch):
    from molsysviewer._private import interface_comparison as export

    with make_interface_view() as view:
        target = tmp_path / "limit"
        for weights in ([2, 1], [1, 1, -1, 1], [True, 1, 1, 1], [1, float("nan"), 1, 1]):
            with pytest.raises(ValueError, match="weights"):
                view.interactions.compare_interfaces(
                    "interface",
                    view.interactions["interface"],
                    group_pairs=PAIRS,
                    reference_weights=weights,
                    output_directory=target,
                )
        report = compare(view, view)
        with pytest.raises(ValueError, match="report exceeds"):
            export.comparison_files(report, limit=10)
        files = export.comparison_files(report)
        with pytest.raises(ValueError, match="table exceeds"):
            export.comparison_files(report, limit=len(files["comparison.json"].encode()) + 1)
        monkeypatch.setattr(export, "_MAX_CELLS", 7)
        with pytest.raises(ValueError, match="combinations"):
            compare(view, view, output_directory=target)
        monkeypatch.setattr(export, "_MAX_OCCURRENCES", 2)
        with pytest.raises(ValueError, match="interaction filter"):
            compare(view, view, output_directory=target)
        assert not target.exists()


def test_failed_second_write_leaves_no_partial_bundle(tmp_path, monkeypatch):
    from pathlib import Path

    target = tmp_path / "interrupted"
    original = Path.open

    def fail_table(path, *args, **kwargs):
        if path == target / "contacts.csv":
            assert (target / "comparison.json").exists()
            raise OSError("disk full")
        return original(path, *args, **kwargs)

    with make_interface_view() as view:
        monkeypatch.setattr(Path, "open", fail_table)
        with pytest.raises(OSError, match="disk full"):
            compare(view, view, output_directory=target)
    assert not target.exists()


@pytest.mark.parametrize(
    "mapping",
    [
        None,
        [],
        [[0, 0], [0, 1]],
        [[0, 0], [1, 0]],
        [[-1, 0]],
        [[0, True]],
        [[0.0, 1]],
        [["0", 1]],
        [[0, 999999]],
        [[0, 1, 2]],
        [[0, 1], [249, 0]],
    ],
)
def test_rejects_ambiguous_or_invalid_group_correspondence(mapping, tmp_path):
    with make_interface_view() as view:
        with pytest.raises(ValueError, match="group_pairs"):
            view.interactions.compare_interfaces(
                "interface", view.interactions["interface"], group_pairs=mapping, output_directory=tmp_path / "bad"
            )
        assert not (tmp_path / "bad").exists()


def test_detached_report_retired_set_and_existing_directory(tmp_path):
    with make_interface_view() as view:
        result = compare(view, view)
        result["primary"]["filter"]["structure_indices"].clear()
        result["reference"]["parameters"].clear()
        assert view.interactions["interface"].filter["structure_indices"] == [0, 1, 2]
        assert view.interactions.get_analysis("contacts").parameters["synthetic"] is True
        sentinel = tmp_path / "contacts.csv"
        sentinel.write_text("prior work")
        with pytest.raises(FileExistsError):
            compare(view, view, output_directory=tmp_path)
        assert sentinel.read_text() == "prior work" and not (tmp_path / "comparison.json").exists()
        old = view.interactions["interface"]
        old.delete()
        view.interactions.add("contacts", tag="interface")
        with pytest.raises(ValueError, match="retired"):
            view.interactions.compare_interfaces("interface", old, group_pairs=PAIRS)


def test_studio_only_compares_current_sources_on_the_requesting_mount(tmp_path):
    from molsysviewer.viewer.panel_actions import dispatch_panel_action

    from tests.test_tab_comparison import _mount

    with (
        make_interface_view() as view,
        make_interface_view(second_relation_frame=1) as peer,
        msv.Viewer(view, peer) as owner,
    ):
        mount = _mount(owner)
        replies = []
        view._ready = True
        view.widget.send = lambda message, buffers=None: replies.append(message)
        summary = view.interactions._summary_message()
        request = {
            "action": "list_interface_sets",
            "request_id": "menu",
            "_studio_owner_endpoint_id": "client-a",
            "system_revision": summary["system_revision"],
            **{
                k: summary["interactions"][0][k]
                for k in ("tag", "analysis_name", "analysis_revision", "query_revision")
            },
        }
        dispatch_panel_action(view, request)
        assert len(replies[-1]["interface_sets"]) == 1
        with pytest.raises(ValueError, match="changed"):
            dispatch_panel_action(view, {**request, "system_revision": bool(request["system_revision"])})
        with pytest.raises(ValueError, match="changed"):
            dispatch_panel_action(view, {**request, "tab": {**mount, "client_id": "other"}})
        dispatch_panel_action(view, {**request, "tab": mount})
        first, second = replies[-1]["interface_sets"]
        assert first["token"] != second["token"] and "Tab 2" in second["label"]
        action = {
            **request,
            "action": "compare_interfaces",
            "group_pairs": PAIRS,
            "token": second["token"],
            "reference_weights": WEIGHTS,
            "request_id": "comparison",
            "tab": mount,
            "output_directory": str(tmp_path / "ignored"),
        }
        dispatch_panel_action(view, action)
        receipt = replies[-1]
        assert receipt["ok"] and receipt["target_endpoint_id"] == "client-a"
        assert json.loads(receipt["interface_files"]["comparison.json"]) == compare(view, peer)
        assert not (tmp_path / "ignored").exists()
        assert peer._widget is None and owner.active_view is view
        with pytest.raises(ValueError, match="changed"):
            dispatch_panel_action(view, {**action, "tab": None})
        peer.interactions["interface"].set_filter(structure_indices=[0, 2])
        with pytest.raises(ValueError, match="changed"):
            dispatch_panel_action(view, action)
        assert not replies[-1]["ok"] and "interface_files" not in replies[-1]
        view.interactions["interface"].set_filter(structure_indices=[0, 1])
        with pytest.raises(ValueError, match="changed"):
            dispatch_panel_action(view, {**request, "tab": mount})
