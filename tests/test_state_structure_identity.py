"""What a state document promises when it is loaded onto a different system.

Issue #38 asks what `save_state` promises. This file covers the first of its answers:
a document records the system it was written from, and when that is not the system you
load it onto, the objects are **re-resolved** rather than replayed at indices that mean
something else here.

The design in one line: an atom index is where an atom sat, not what it is. A document
carries both -- indices for the fast path back onto the same system, and identity
(`chain_id`, `group_id`, `group_name`, `atom_name`) across topologies. Regions retain
their recipes. Fixed and positional memberships also carry the atoms' identities.

An earlier draft of this work refused the import outright when the atom counts differed.
That was both too strict, since loading onto a related structure is a capability
Contract S7 tests, and too weak, since it never fired on the case that actually hurts --
a system of the same size whose indices address different atoms.
"""

from __future__ import annotations

import hashlib
import json
import warnings
from copy import deepcopy
from itertools import product

import molsysmt as msm
import pytest
from molsysviewer._private.smonitor.warnings import StateStructureDiffersWarning
from molsysviewer.demo import demo

import molsysviewer as msv
from tests._edit_helpers import apply_remove


@pytest.mark.parametrize("nullable", [False, True])
@pytest.mark.parametrize("count", [0, 1, 1023, 1024, 1025, 2048, 2049])
def test_streamed_identity_matches_the_original_json_bytes(nullable, count):
    from molsysviewer.viewer.state import _fingerprint_atom_rows

    rows = [("A", "0001", "β", 'C"α\\\n', str(i), None if nullable and i % 2 else "None") for i in range(count)]
    full = json.dumps([3, rows] if nullable else rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    assert _fingerprint_atom_rows(iter(rows), nullable=nullable) == (count, hashlib.sha256(full).hexdigest())


def test_closing_releases_the_atom_index_even_when_the_view_is_still_referenced():
    with demo["dialanine"] as view:
        assert view._identities_for([0])
        assert view._atom_lookup_memo is not None
        system = view.molsys
    assert view.closed and view.molsys is system
    assert view._atom_lookup_memo is None
    assert view._atom_identities_memo is None


def test_atom_lookup_excludes_all_empty_spellings_and_never_resolves_duplicates():
    empty = list(product((None, "", "None"), repeat=4))
    duplicate = ("A", "001", None, "CA")
    assigned = [(None, "", "None", "nan"), ("A", "", None, None), ("A", "1", None, "CA")]
    rows = [duplicate, *empty, duplicate, *assigned, duplicate]
    with demo["dialanine"] as view:
        lookup = view._unique_atom_lookup(rows)
        assert lookup is view._unique_atom_lookup(rows)
        assert all(key not in lookup for key in empty)
        assert lookup[duplicate] is None
        for entry in assigned:
            assert lookup[entry] == rows.index(entry)
        assert view._unique_atom_lookup([duplicate]) == {duplicate: 0}


@pytest.mark.parametrize("attribute", ["atom_name", "atom_type"])
@pytest.mark.parametrize("reverse", [False, True])
def test_missing_atom_label_and_declared_nan_are_distinct_identities(tmp_path, attribute, reverse):
    with demo["dialanine"] as seed:
        missing = msm.extract(seed.molsys, structure_indices=0)
    named = msm.copy(missing)
    missing.topology.atoms.loc[1, attribute] = None
    named.topology.atoms.loc[1, attribute] = "nan"
    start, end = (named, missing) if reverse else (missing, named)
    with msv.new_view(start) as source, msv.new_view(end) as target:
        source.annotations.add("site", atom_indices=[1], tag="mark")
        state = source.export_state()
        other = target.export_state()
        assert state["structure"]["fingerprint"] != other["structure"]["fingerprint"]
        assert state["sources"]["binding"] != other["sources"]["binding"]
        if attribute == "atom_name":
            assert state["annotations"][0]["anchor"]["identity"][0][-1] == ("nan" if reverse else None)
        with pytest.warns(StateStructureDiffersWarning):
            target.import_state(state)
        # Cross-system anchors depend on the name. Element alone does not
        # change the established chain/group/name matching contract.
        assert target.annotations.info("mark")["broken"] == (attribute == "atom_name")
        path = tmp_path / "nullable.msv"
        source.save_session(path)
        with msv.load_session(path) as restored:
            assert restored.export_state()["structure"] == state["structure"]
            assert not restored.annotations.info("mark")["broken"]
            assert restored.export_state()["annotations"][0]["anchor"] == state["annotations"][0]["anchor"]


@pytest.mark.parametrize("route", ["state", "session"])
def test_unresolved_anchors_survive_another_save_and_reopen(tmp_path, route):
    with demo["181L"] as source, demo["dialanine"] as target:
        source.annotations.add("MET 1", atom_indices=[0, 1], tag="site")
        source.measurements.add_distance([0], [1], tag="pair")
        original = source.export_state()
        with pytest.warns(StateStructureDiffersWarning):
            target.import_state(original)
        saved = target.export_state()
        assert saved["annotations"][0]["anchor"] == original["annotations"][0]["anchor"]
        assert (
            saved["measurements"][0]["options"]["endpoint_identity"]
            == original["measurements"][0]["options"]["endpoint_identity"]
        )
        assert target.measurements.series("pair") is None
        if route == "state":
            restored = msv.new_view(target.molsys)
            restored.import_state(saved)
        else:
            file = tmp_path / "lost-anchors.msv"
            target.save_session(file)
            restored = msv.load_session(file)
        with restored:
            assert restored.annotations.info("site")["broken"]
            assert restored.measurements.info("pair")["broken"]
            assert restored.measurements.info("pair")["value"] is None
            assert restored.measurements.series("pair") is None
            assert not {"value", "value_series"} & restored.measurements.records()[0]["options"].keys()
            creations = restored.build_popup_scene_snapshot("canvas")
            assert not any(item["op"] in {"add_label", "add_distance_measurement"} for item in creations)
            # Only an explicit new anchor gives this label a location again.
            restored.annotations.set_anchor("site", atom_indices=[1])
            anchor = restored.export_state()["annotations"][0]["anchor"]
            assert anchor["indices"] == [1] and anchor["identity"] != original["annotations"][0]["anchor"]["identity"]
            assert not restored.annotations.info("site")["broken"]


def test_fixed_region_active_selection_and_measurement_follow_reordered_atoms(shifted_181l):
    with demo["181L"] as source, msv.new_view(shifted_181l) as target:
        query = "chain_id=='A' and group_id==2 and atom_name=='C'"
        old = int(msm.select(source.molsys, selection=query)[0])
        new = int(msm.select(target.molsys, selection=query)[0])
        assert (old, new) == (10, 2)
        source.active_selection.set([old])
        source.selections.add("named", atom_indices=[old])
        source.selections.add_selection(selection=f"atom_index=={old}", tag="named-index")
        source.selections.add_selection("residue", query, element="group")
        source.selections.add_selection("masked", "atom_name=='CA'", element="group", mask=[1])
        for tag in ("residue", "masked"):
            assert source.selections[tag].atom_indices == list(range(8, 16))
        region = source.regions.add(atom_indices=[old], tag="fixed")
        region.set_color(0x123456)
        source.regions.add(selection=[old], tag="index-query")
        source.measurements.add_distance([old, old + 1], [old + 2], tag="centroid")
        measure = source.measurements.series("centroid")
        with pytest.warns(StateStructureDiffersWarning):
            target.import_state(source.export_state())
        assert target.active_selection.atom_indices == target.selections["named"].atom_indices == [new]
        named = next(s for s in target.export_state()["selections"] if s["tag"] == "named-index")
        assert named["atom_indices"] == [new] and named["element_level"] == "atom"
        assert not named["items"] and not named.get("recipe")
        for tag in ("residue", "masked"):
            assert target.selections[tag].atom_indices == list(range(8))
        for name in ["fixed", "index-query"]:
            assert target.regions[name].atom_indices == (new,)
        assert target.regions["fixed"].provenance["atom_indices"] == [new]
        assert target.export_state()["regions"][0]["color_layer"] == {str(new): 0x123456}
        assert target.measurements.info("centroid")["picks_atom_indices"] == [[new, new + 1], [new + 2]]
        assert target.measurements.series("centroid").tolist() == measure.tolist()
        target.import_state(target.export_state())
        assert target.regions["fixed"].atom_indices == (new,)
        assert target.active_selection.atom_indices == [new]
        apply_remove(source, selection="group_index==0")
        for tag in ("residue", "masked"):
            assert source.selections[tag].atom_indices == list(range(8))


def test_missing_or_legacy_region_membership_stays_empty_in_dependent_recipes():
    with demo["181L"] as source, demo["dialanine"] as target:
        source.active_selection.set([0])
        fixed = source.regions.add(atom_indices=[0], tag="fixed")
        source.regions.add(complement_of_regions=[fixed.tag], tag="complement")
        original = source.export_state()
        for legacy in (False, True):
            state = deepcopy(original)
            if legacy:
                state["regions"][0].pop("identity")
                state["active_selection"].pop("identity")
            with pytest.warns(StateStructureDiffersWarning):
                target.import_state(state)
            for _ in range(2):
                assert target.active_selection.atom_indices == []
                for tag in ("fixed", "complement"):
                    assert target.regions[tag].atom_indices == ()
                    assert target.regions[tag].provenance["broken"]
                target.import_state(target.export_state())


def test_saved_representative_survives_new_preferences_and_legacy_incomplete_picks_break(shifted_181l):
    with demo["181L"] as source, msv.new_view(shifted_181l) as target:
        asn = [int(i) for i in msm.select(source.molsys, selection="chain_id=='A' and group_id==2")]
        carbon = int(msm.select(source.molsys, selection="chain_id=='A' and group_id==2 and atom_name=='C'")[0])
        source.measurements.set_representative_atom("protein", "C")
        source.measurements.add_distance(asn, [asn[-1] + 1], endpoint_policy="representative_atom", tag="distance")
        source.measurements.set_representative_atom("protein", "N")
        original = source.export_state()
        assert original["measurements"][0]["options"]["endpoint_atom_indices"][0] == [carbon]
        with pytest.warns(StateStructureDiffersWarning):
            target.import_state(original)
        restored = target.measurements.info("distance")
        assert restored["endpoint_atom_indices"][0] == [2]
        assert restored["endpoint_labels"][0] == "C"
        assert target.measurements.series("distance").tolist() == source.measurements.series("distance").tolist()
        original["measurements"][0]["options"].pop("pick_identity")
        with pytest.warns(StateStructureDiffersWarning):
            target.import_state(original)
        assert target.measurements.info("distance")["broken"]
        assert target.measurements.series("distance") is None
        apply_remove(source, selection="group_index==0")
        assert source.measurements.info("distance")["endpoint_atom_indices"][0] == [2]
        apply_remove(source, selection=[2])
        assert source.measurements.info("distance")["broken"]
        assert source.measurements.series("distance") is None


def test_ambiguous_source_anchor_stays_broken_after_conflict_rename():
    with demo["dialanine"] as target:
        with msv.new_view(msm.merge([target.molsys, target.molsys])) as source:
            source.annotations.add("which copy?", atom_indices=[0], tag="site")
            source.measurements.add_distance([0], [1], tag="pair")
            original = source.export_state()
        assert "identity" not in original["annotations"][0]["anchor"]
        target.annotations.add("known", atom_indices=[0], tag="site")
        target.measurements.add_distance([0], [1], tag="pair")
        with pytest.warns(StateStructureDiffersWarning):
            target.import_state(original, clear_first=False, on_conflict="rename")
        target.import_state(target.export_state())
        assert not target.annotations.info("site")["broken"]
        assert target.annotations.info("site_2")["broken"]
        assert target.measurements.series("pair") is not None
        assert target.measurements.info("pair_2")["broken"]
        assert target.measurements.series("pair_2") is None


def _mute(view):
    view.widget.send = lambda _msg: None  # type: ignore[attr-defined]
    return view


@pytest.fixture(scope="module")
def shifted_181l():
    """181L with its first group removed, so every remaining atom keeps its identity
    and loses its index. This is the fixture the whole design is for."""
    source = _mute(demo["181L"])
    return msm.extract(
        source._molsys,
        selection="group_index>0",  # noqa: SLF001
        to_form="molsysmt.MolSys",
    )


def test_export_state_records_the_system_it_was_written_from():
    view = _mute(demo["dialanine"])

    recorded = view.export_state()["structure"]

    assert recorded["n_atoms"] == view._molsys.get_n_atoms()  # noqa: SLF001
    assert recorded["fingerprint"].startswith("sha256:")


def test_the_fingerprint_is_topological_so_a_state_saved_at_one_frame_loads_at_another():
    """A fingerprint over coordinates would make every document valid at exactly one
    frame, which is not a portability guarantee anybody wants."""
    view = _mute(demo["pentalanine"])

    view.structure_index = 0
    at_first_frame = view.export_state()["structure"]["fingerprint"]
    view.structure_index = 500
    at_later_frame = view.export_state()["structure"]["fingerprint"]

    assert at_first_frame == at_later_frame


def test_a_document_written_before_this_key_existed_still_imports_in_silence():
    """Contract S5's additive-key rule, which is the reason this is v2 and not v3."""
    view = _mute(demo["dialanine"])
    view.annotations.add("site", atom_indices=[0, 1], tag="note1")
    document = view.export_state()
    older = {key: value for key, value in document.items() if key != "structure"}

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        view.import_state(older)

    assert view.annotations.tags() == ["note1"]


def test_returning_to_the_same_system_says_nothing_and_re_resolves_nothing():
    """The fast path. Re-resolution is for documents that travelled; most do not."""
    view = _mute(demo["181L"])
    view.annotations.add("site", atom_indices=[0, 1], tag="note1")
    document = view.export_state()

    with warnings.catch_warnings():
        warnings.simplefilter("error", StateStructureDiffersWarning)
        view.import_state(document)

    assert view.annotations.info("note1")["broken"] is False


def test_an_annotation_follows_its_atoms_to_their_new_indices(shifted_181l):
    """The point of the whole mechanism: the same atom, at a different index.

    Removing 181L's first group shifts every later atom down by eight. An annotation
    written at index 10 must come back at index 2 -- because both are
    ``(A, 2, ASN, C)`` -- and not at index 10, which is now a different atom entirely.
    """
    source = _mute(demo["181L"])
    query = "chain_id=='A' and group_id==2 and atom_name=='C'"
    index_here = int(msm.select(source._molsys, selection=query, syntax="MolSysMT")[0])  # noqa: SLF001
    source.annotations.add("same atom", atom_indices=[index_here], tag="follow")
    document = source.export_state()

    target = _mute(msv.new_view(shifted_181l))
    index_there = int(msm.select(shifted_181l, selection=query, syntax="MolSysMT")[0])
    assert index_there != index_here, "the fixture must actually move the atom"

    with pytest.warns(StateStructureDiffersWarning):
        target.import_state(document)

    restored = target.annotations.info("follow")
    assert restored["broken"] is False
    assert restored["atom_indices"] == [index_there]


def test_a_region_is_re_evaluated_from_its_recipe_not_replayed_from_its_atoms():
    """Contract R, which the document has always carried and import used to ignore.

    Before this, a region built on 181L arrived on dialanine still holding 162 atom
    indices reaching past 1200 -- on a system of 22 atoms.
    """
    source = _mute(demo["181L"])
    source.regions.add(selection="atom_name=='CA'", tag="cas")
    document = source.export_state()

    target = _mute(demo["dialanine"])
    expected = len(msm.select(target._molsys, selection="atom_name=='CA'", syntax="MolSysMT"))  # noqa: SLF001

    with pytest.warns(StateStructureDiffersWarning):
        target.import_state(document)

    restored = target.regions.info("cas")
    assert restored["n_atoms"] == expected
    assert max(restored["atom_indices"]) < target._molsys.get_n_atoms()  # noqa: SLF001


def test_objects_whose_atoms_are_absent_break_rather_than_land_somewhere_plausible():
    """Contract S7: a believable wrong value is the worst outcome in this codebase."""
    source = _mute(demo["181L"])
    source.annotations.add("site", atom_indices=[0, 1], tag="a1")
    source.measurements.add_distance([0], [1], tag="m1")
    source.selections.add("s1", atom_indices=[0, 1])
    document = source.export_state()

    target = _mute(demo["dialanine"])
    with pytest.warns(StateStructureDiffersWarning):
        target.import_state(document)

    assert target.annotations.info("a1")["broken"] is True
    assert target.measurements.info("m1")["broken"] is True
    assert target.measurements.info("m1")["value"] is None, "a stale number survived"
    # A saved selection has no broken state to fall into, so it is not restored at all
    # rather than restored holding indices that address other atoms.
    assert "s1" not in target.selections.tags()


def test_the_warning_carries_its_catalog_code_and_both_atom_counts():
    source = _mute(demo["181L"])
    document = source.export_state()
    target = _mute(demo["dialanine"])

    with pytest.warns(StateStructureDiffersWarning) as caught:
        target.import_state(document)

    warning = caught[0].message
    assert warning.code == "MOLSYSVIEWER-STATE-STRUCTURE-DIFFERS"
    assert "1441" in str(warning) and "22" in str(warning)
    assert issubclass(caught[0].category, UserWarning)


def test_an_identity_that_matches_two_atoms_breaks_rather_than_picking_one():
    """Identity is only usable while it identifies.

    Merging dialanine with itself gives a system where every atom's
    ``(chain_id, group_id, group_name, atom_name)`` names two atoms. Resolving to the
    first one would be a guess wearing the clothes of a resolution, and the caller could
    not tell the difference -- so the anchor is refused and the object is marked broken.
    """
    source = _mute(demo["dialanine"])
    source.annotations.add("site", atom_indices=[0], tag="ambiguous")
    document = source.export_state()

    doubled = msm.merge([source._molsys, source._molsys])  # noqa: SLF001
    target = _mute(msv.new_view(doubled))

    with pytest.warns(StateStructureDiffersWarning):
        target.import_state(document)

    assert target.annotations.info("ambiguous")["broken"] is True
