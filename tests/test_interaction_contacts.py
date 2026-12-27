"""Studio must keep the provider's occurrence identity through every contact projection."""

import molsysmt as msm
import pytest
from devtools.benchmarks.tctim_interface_fixture import make_interface_view
from molsysviewer.viewer.panel_actions import dispatch_panel_action

import molsysviewer as msv

pytestmark = pytest.mark.skipif(
    not hasattr(msm.Interactions, "temporal_presence"), reason="MolSysMT temporal presence API unavailable"
)


def inspect_contacts(view, **options):
    messages = []
    view._ready = True
    view.widget.send = messages.append
    summary = view.interactions._summary_message()
    item = summary["interactions"][0]
    table = {
        "frame": summary["frame"],
        "system_revision": summary["system_revision"],
        **{key: item[key] for key in ("analysis_name", "analysis_revision", "query_revision")},
        **options.pop("table", {}),
    }
    dispatch_panel_action(
        view, {"action": "inspect_contact_persistence", "tag": item["tag"], "table": table, **options}
    )
    reply = next(message for message in messages if message["op"] == "interaction_contact_persistence")
    assert "error" not in reply, reply
    return reply["result"]


def test_parallel_rows_follow_the_provider_through_sorting_and_coverage():
    with make_interface_view(source_frames=[4, 9, 18, 25]) as view:
        inspected = view.interactions.inspect("interface")
        report = inspect_contacts(view, table={"sort": "distance", "descending": True})
        rows = report["table"]["rows"]
        assert [row["distance"] for row in rows] == pytest.approx([0.4, 0.35, 0.31, 0.30])
        assert report["table"]["source_frame"] == 4
        assert report["table"]["distance_unit"] == "nm"
        assert [row["group_indices"] for row in rows] == [[0, 1], [0, 249], [0, 249], [0, 249]]
        assert rows[-1]["occurrence_index"] != rows[-2]["occurrence_index"]
        for row in rows:
            original = inspected["observations"][row["query_offset"]]
            assert row["occurrence_index"] == original["occurrence_index"]
            assert row["relation_index"] == original["relation_index"]
            assert row["distance"] == original["measurements"]["distance"]
        anchor = rows[-2]["occurrence_index"]
        linked = inspect_contacts(view, table={"anchor": anchor}, min_persistence=0.5)
        assert linked["table"]["selected"] == anchor
        assert [sample["count"] for sample in linked["linked"]["frames"]] == [3, 0, None, None]
        assert linked["linked"]["group_pair"] == [0, 249]
        hidden = inspect_contacts(view, table={"anchor": anchor}, min_persistence=0.51)
        assert hidden["table"]["selected"] is None
        assert hidden["table"]["rows"] == [] and "linked" not in hidden
        for frame, status in enumerate(["observed", "evaluated-absent", "unevaluated", "excluded"]):
            view.player.go_to_structure(frame)
            detail = inspect_contacts(view, group_pair=[249, 0])["table"]
            assert detail["status"] == status
            assert detail["source_frame"] == [4, 9, 18, 25][frame]
            assert detail["total"] == (3 if frame == 0 else 0)


def make_contact_view():
    """Two matrix pages, two families and a parallel pair on TcTIM."""
    with msv.demo["1TCD"] as original:
        view = msv.new_view(original.molsys, structure_indices=[0, 0])
    groups = msm.get(view.molsys, element="group", selection=[*range(14), 249], atom_index=True)
    records = []

    def contact(frame, group, distance, ionic=False):
        roles = ("positive", "negative") if ionic else ("hydrophobic_1", "hydrophobic_2")
        records.append(
            {
                "structure_index": frame,
                "interaction_type": "ionic_contact" if ionic else "hydrophobic_contact",
                "participants": [
                    {"role": roles[0], "atom_indices": [int(groups[0][int(ionic)])]},
                    {"role": roles[1], "atom_indices": [int(groups[group][0])]},
                ],
                "measurements": {} if distance is None else {"distance": distance},
            }
        )

    for group in range(1, 14):
        contact(0, group, group / 100)
    contact(0, -1, 0.31)
    contact(0, -1, 0.30)
    contact(0, -1, None, ionic=True)
    contact(1, -1, 0.45, ionic=True)
    analysis = msm.Interactions.from_records(
        records,
        n_atoms=view.molsys.get_n_atoms(),
        n_structures=2,
        evaluated_structure_indices=[0, 1],
        measure_units={"distance": "nm"},
        method="synthetic_contact_table",
        source_n_structures=10,
        structure_source_indices=[9, 4],
    )
    view.interactions.attach(analysis, name="mixed", assume_aligned=True)
    view.interactions.add("mixed", tag="contacts")
    return view


def test_contact_order_precedes_both_pages_and_family_filter_retains_ids(tmp_path):
    path = tmp_path / "contacts.msv"
    with make_contact_view() as view:
        view.save_session(path)
    with msv.load_session(path) as view:
        order = {"sort": "distance", "descending": True}
        report = inspect_contacts(view, table=order)
        table = report["table"]
        assert report["total"] == 14 and table["total"] == 16 and table["next_offset"] == 12
        assert [row["distance"] for row in table["rows"][:3]] == pytest.approx([0.31, 0.30, 0.13])
        tail = inspect_contacts(view, table={**order, "offset": 12})["table"]
        assert tail["next_offset"] is None
        ionic = tail["rows"][-1]
        assert ionic["distance"] is None and ionic["interaction_type"] == "ionic_contact"
        anchor = ionic["occurrence_index"]
        selected = inspect_contacts(view, table={**order, "anchor": anchor})
        assert selected["offset"] == 12 and selected["table"]["offset"] == 12
        assert selected["table"]["selected"] == anchor
        assert selected["pairs"][-1]["group_indices"] == [0, 249]
        assert [row["count"] for row in selected["linked"]["frames"]] == [3, 1]
        filtered = inspect_contacts(view, min_persistence=1, table={**order, "anchor": anchor})
        assert filtered["table"]["selected"] == anchor and filtered["table"]["total"] == 3
        assert filtered["offset"] == filtered["table"]["offset"] == 0
        item = view.interactions["contacts"]
        old = {
            "analysis_name": "mixed",
            "analysis_revision": selected["analysis_revision"],
            "query_revision": selected["query_revision"],
            "frame": 0,
            "occurrence_index": anchor,
            "query_offset": ionic["query_offset"],
            "system_revision": view.interactions._summary_message()["system_revision"],
        }
        item.set_filter(interaction_types=["ionic_contact"])
        scoped = inspect_contacts(view, table={"anchor": anchor})
        assert scoped["table"]["selected"] == anchor
        assert scoped["table"]["rows"] == [{**ionic, "query_offset": 0}]
        assert (
            scoped["analysis_revision"] == old["analysis_revision"]
            and scoped["query_revision"] != old["query_revision"]
        )
        action = {"action": "inspect_interaction_occurrence", "tag": "contacts", "select_participants": True}
        with pytest.raises(ValueError, match="stale"):
            dispatch_panel_action(view, {**action, "identity": old})
        current = {**old, "query_offset": 0, "query_revision": scoped["query_revision"]}
        dispatch_panel_action(view, {**action, "identity": current})
        selected_atoms = view.active_selection.atom_indices
        groups = msm.get(view.molsys, element="group", selection=[0, 249], atom_index=True)
        assert selected_atoms == [groups[0][1], groups[1][0]]
        view.player.go_to_structure(1)
        other = inspect_contacts(view, table={"anchor": anchor})["table"]
        assert other["source_frame"] == 4 and other["total"] == 1 and other["selected"] is None
        assert other["rows"][0]["occurrence_index"] != anchor
        with pytest.raises(ValueError, match="stale"):
            dispatch_panel_action(view, {**action, "identity": current})


@pytest.mark.parametrize("field", ["analysis_name", "analysis_revision", "query_revision", "system_revision", "frame"])
def test_navigation_rejects_a_mismatched_table_before_moving_or_selecting(field):
    with make_contact_view() as view:
        report = inspect_contacts(view)
        table = {key: report[key] for key in ("analysis_name", "analysis_revision", "query_revision")}
        table.update(frame=1, system_revision=view.interactions._summary_message()["system_revision"])
        view.active_selection.set([7])
        action = {
            "action": "select_contact_persistence_frame",
            "frame": 1,
            "group_pair": [0, 249],
            **{key: report[key] for key in ("tag", "analysis_revision", "query_revision", "system_revision")},
        }
        invalid = {**table, field: 0 if field == "frame" else "old"}
        with pytest.raises(ValueError, match="stale"):
            dispatch_panel_action(view, {**action, "table": invalid})
        assert view.player.index == 0 and view.active_selection.atom_indices == [7]


def test_stale_table_pick_cannot_replace_the_selection_with_identical_results():
    with make_contact_view() as view:
        snapshot = inspect_contacts(view)
        row = snapshot["table"]["rows"][0]
        identity = {
            **{key: snapshot[key] for key in ("analysis_name", "analysis_revision", "query_revision")},
            "system_revision": view.interactions._summary_message()["system_revision"] + 1,
            "query_offset": row["query_offset"],
            "occurrence_index": row["occurrence_index"],
            "frame": 0,
        }
        view.active_selection.set([9])
        with pytest.raises(ValueError, match="stale"):
            dispatch_panel_action(
                view,
                {
                    "action": "inspect_interaction_occurrence",
                    "tag": "contacts",
                    "select_participants": True,
                    "identity": identity,
                },
            )
        assert view.active_selection.atom_indices == [9]


def test_repeated_source_models_keep_separate_occurrences_and_the_declared_distance_unit():
    from pathlib import Path
    from runpy import run_path

    recipe = run_path(str(Path(__file__).parents[1] / "docs/content/user/cookbook/contact_timeline.py"))
    with recipe["make_view"]() as view:
        frames = []
        for frame in range(5):
            view.player.go_to_structure(frame)
            frames.append(inspect_contacts(view, group_pair=[0, 2])["table"])
        assert [table["source_frame"] for table in frames] == [0, 8, 3, 0, 8]
        assert [table["status"] for table in frames] == [
            "observed",
            "evaluated-absent",
            "unevaluated",
            "observed",
            "excluded",
        ]
        first, repeated = (frames[index]["rows"][0] for index in (0, 3))
        assert first["occurrence_index"] != repeated["occurrence_index"]
        assert first["distance"] == repeated["distance"] and frames[0]["distance_unit"] == "angstrom"
        assert frames[4]["total"] == 0


@pytest.mark.parametrize("budget", ["_FRAME_OCCURRENCE_LIMIT", "_INSPECTION_BYTE_LIMIT"])
def test_table_budget_keeps_the_map_and_refuses_partial_sorting(monkeypatch, budget):
    with make_contact_view() as view:
        reference = inspect_contacts(view)
        monkeypatch.setattr("molsysviewer.interactions." + budget, 1)
        limited = inspect_contacts(view)
        assert limited["pairs"] == reference["pairs"]
        assert limited["next_offset"] == 12
        assert "limit_reason" in limited["table"] and "rows" not in limited["table"]
