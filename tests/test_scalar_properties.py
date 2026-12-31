"""Scientific values behind a whole or region RGB layer."""

import json

import molsysmt as msm
import numpy as np
import pytest
from molsysviewer._private.smonitor.warnings import StateStructureDiffersWarning
from molsysviewer._pyunitwizard import puw
from molsysviewer.viewer.panel_actions import dispatch_panel_action

import molsysviewer as msv
from tests._edit_helpers import apply_remove
from tests.test_studio_python_copy import replay

PALETTE = [0x06263F, 0x239F95, 0xFFDD56]
MISSING = 0x9888AA


def mobility(owner):
    owner.set_color_by_property(
        puw.quantity([0.2, 0, np.nan], "nm"),
        name="RMSF",
        source="Supplied example · run 3",
        element="residue",
        indices=[2, 0, 1],
        palette=PALETTE,
        value_range=puw.quantity([0, 4], "angstrom"),
        missing_color="#9888aa",
    )


def test_residue_axis_units_missing_and_recovery(tmp_path):
    with msv.demo["dialanine"] as view:
        mobility(view.whole)
        data = view.whole.color_property
        assert data["element"] == "group"
        assert data["name"] == "RMSF" and data["source"] == "Supplied example · run 3"
        assert data["indices"] == data["source_indices"] == [2, 0, 1]
        assert data["mask"] == [False, False, True]
        assert data["values"] == [0.2, 0, None] and data["unit"] == "nanometer"
        assert data["value_range"] == pytest.approx([0, 0.4])
        assert data["palette"] == PALETTE and data["missing_color"] == MISSING
        expected = {
            i: (PALETTE[0], MISSING, PALETTE[1])[group]
            for i, group in enumerate(msm.get(view.molsys, element="atom", group_index=True))
        }
        assert view._atom_color_map == expected
        state = json.loads(json.dumps(view.export_state(), allow_nan=False))
        view.save_session(tmp_path / "rmsf.msv")
    with puw.context(standard_units=["angstrom", "ps"]):
        with msv.load_session(tmp_path / "rmsf.msv") as reopened:
            assert reopened.whole.color_property == data
            assert reopened._atom_color_map == expected
            assert reopened.export_state()["whole"] == state["whole"]


def paint(owner, **overrides):
    options = dict(
        values=[40, 0, 90],
        name="pLDDT",
        source="Supplied model A",
        element="atom",
        indices=[2, 0, 1],
        palette=PALETTE,
        value_range=[0, 100],
        missing_color=MISSING,
    )
    owner.set_color_by_property(**{**options, **overrides})


def scale(view, tag=None):
    if tag is None:
        record = view._whole_summary_record()
    else:
        record = next(item for item in view._region_summary_records() if item["tag"] == tag)
    return record.get("scalar_scale")


def rescale(view, legend, bounds, tag=None):
    dispatch_panel_action(
        view,
        {
            "action": "rescale_whole_property" if tag is None else "rescale_region_property",
            "tag": tag,
            "scale_id": legend["scale_id"],
            "value_range": bounds,
        },
    )


def test_studio_scale_preserves_owner_data_and_rejects_late_actions(tmp_path):
    with msv.demo["dialanine"] as view:
        assert scale(view) is None
        mobility(view.whole)
        region = view.regions.add(atom_indices=[0, 1, 2], tag="whole")
        paint(region, values=[None, 0, 90])
        whole, site = scale(view), scale(view, "whole")
        assert whole["scale_id"] != site["scale_id"]
        assert (whole["unit"], whole["element"]) == ("nanometer", "group")
        assert set(site) == {
            "scale_id",
            "name",
            "source",
            "element",
            "unit",
            "value_range",
            "palette",
            "palette_size",
            "palette_name",
            "missing_color",
            "total",
            "missing",
        }
        assert site["missing"] == 1 and site["total"] == 3
        assert site["value_range"] == [0, 100] and site["palette"] == PALETTE
        site["palette"].clear()
        assert scale(view, "whole")["palette"] == PALETTE
        before = region.color_property
        view.active_selection.set([1, 5])
        assert scale(view) == whole
        with pytest.raises(ValueError, match="scale"):
            rescale(view, whole, [0, 1], "whole")
        rescale(view, site, [0, 200], "whole")
        assert region.color_property == {**before, "value_range": [0, 200]}
        assert view._atom_color_map[1] == PALETTE[1] and view._atom_color_map[2] == MISSING
        assert view.active_selection.atom_indices == [1, 5]
        assert scale(view) == whole
        with pytest.raises(ValueError, match="scale"):
            rescale(view, site, [0, 1], "whole")
        assert view.history.undo()
        assert view.regions["whole"].color_property == before
        assert view.history.redo()
        assert scale(view, "whole")["value_range"] == [0, 200]
        rescale(view, scale(view), [0, 0.2])
        assert view._atom_color_map[16] == PALETTE[2]
        assert view._atom_color_map[6] == MISSING
        assert view._atom_color_map[1] == PALETTE[1]
        legends = [scale(view), scale(view, "whole")]
        expected = view._atom_color_map.copy()
        view.save_session(tmp_path / "scales.msv")
        with msv.Viewer(view) as owner:
            owner.save_project(tmp_path / "scales.msvp")
    with msv.load_session(tmp_path / "scales.msv") as session, msv.load_project(tmp_path / "scales.msvp") as project:
        for restored in [session, project.views[0]]:
            assert restored._atom_color_map == expected
            for tag, old in zip([None, "whole"], legends, strict=True):
                current = scale(restored, tag)
                assert current == {**old, "scale_id": current["scale_id"]}
                with pytest.raises(ValueError, match="scale"):
                    rescale(restored, old, [1, 2], tag)
            restored.reset_all_colors()
            assert scale(restored) is scale(restored, "whole") is None


def test_studio_scale_is_bound_to_the_current_mapping_and_original_rows():
    with msv.demo["dialanine"] as view:
        mobility(view.whole)
        old = scale(view)
        apply_remove(view, selection=list(range(6)))
        with pytest.raises(ValueError, match="scale"):
            rescale(view, old, [1, 2])
        current = scale(view)
        assert current["total"] == 2 and current["missing"] == 1
        before = view.whole.color_property
        rescale(view, current, [0.1, 0.1])
        assert view.whole.color_property == {**before, "value_range": [0.1, 0.1]}
        assert before["source_indices"] == [2, 1]
        assert set(view._atom_color_map.values()) == {PALETTE[0], MISSING}


def test_studio_scale_respects_overlapping_layers_and_reused_tags():
    with msv.demo["dialanine"] as view:
        below = view.regions.add(atom_indices=[0, 1, 2], tag="back")
        paint(below)
        above = view.regions.add(atom_indices=[1], tag="front")
        above.set_color("#cc1122")
        rescale(view, scale(view, "back"), [0, 200], "back")
        assert below.order < above.order
        assert view._atom_color_map[1] == 0xCC1122
        above.disable()
        assert view._atom_color_map[1] == PALETTE[1]
        retired = scale(view, "back")
        below.delete()
        paint(view.regions.add(atom_indices=[0, 1, 2], tag="back"))
        with pytest.raises(ValueError, match="scale"):
            rescale(view, retired, [0, 50], "back")
        assert scale(view, "back")["value_range"] == [0, 100]


def test_studio_scale_invalid_ranges_and_replacement():
    with msv.demo["dialanine"] as view:
        paint(view.whole, values=[None] * 3, palette=list(range(4096)))
        old = scale(view)
        assert old["total"] == old["missing"] == 3
        assert old["palette_size"] == 4096 and len(old["palette"]) == 256
        assert old["palette"][0] == 0 and old["palette"][-1] == 4095
        # Studio receives a disposable projection of the cached legend.
        disposable = scale(view)
        disposable["palette"].clear()
        disposable["value_range"][0] = -1
        assert scale(view) == old
        for invalid in [
            [],
            [0],
            [1, 0],
            [False, 0],
            [0, np.inf],
            [np.nan, 1],
            [0, "1"],
            [-1e308, 1e308],
            [0, 10**400],
            None,
        ]:
            with pytest.raises(ValueError):
                rescale(view, old, invalid)
        assert scale(view) == old
        rescale(view, old, [0, 1])
        assert set(view._atom_color_map.values()) == {MISSING}
        stale = scale(view)
        paint(view.whole, value_range=[0, 1])
        with pytest.raises(ValueError, match="scale"):
            rescale(view, stale, [0, 10])
        view.whole.reset_colors()
        assert scale(view) is None


def test_supplied_confidence_is_detached_and_never_inferred_from_b_factor():
    with msv.demo["dialanine"] as view:
        values = np.array([40, 0, 90])
        paint(view.whole, values=values, mask=[True, False, False])
        values[:] = 5
        data = view.whole.color_property
        assert data["values"] == [None, 0, 90] and data["unit"] == "dimensionless"
        assert data["atom_indices"] == [[2], [0], [1]]
        assert view._atom_color_map == {2: MISSING, 0: PALETTE[0], 1: PALETTE[2]}
        data["atom_indices"][0].clear()
        view.export_state()["whole"]["color_property"]["indices"].clear()
        assert view.whole.color_property["atom_indices"] == [[2], [0], [1]]
        assert view.whole.color_property["indices"] == [2, 0, 1]
        view.molsys.structures.b_factor = puw.quantity(np.ones((1, 22)), "nm**2")
        view.whole.set_color_by_attribute("b_factor")
        assert view.whole.color_property is None and "color_property" not in view.export_state()["whole"]


def test_constant_and_missing_scales_preserve_zero_and_do_not_invent_a_value():
    with msv.demo["dialanine"] as view:
        paint(view.whole, values=np.ma.array([8, 0, 0], mask=[True, False, False]), value_range=None)
        assert view.whole.color_property["value_range"] == [0, 0]
        assert view._atom_color_map == {2: MISSING, 0: PALETTE[0], 1: PALETTE[0]}
        paint(view.whole, values=[None, np.nan, 57], mask=[False, False, True])
        view.import_state(json.loads(json.dumps(view.export_state(), allow_nan=False)))
        assert view.whole.color_property["values"] == [None] * 3
        assert view._atom_color_map == dict.fromkeys([0, 1, 2], MISSING)


def test_provider_rmsf_has_the_same_colours_in_two_length_units():
    with msv.demo["pentalanine"] as view:
        atoms = [0, 4, 9, 10]
        rmsf = msm.structure.get_rmsf(view.molsys, selection=atoms, structure_indices=[0, 8, 3])
        extent = puw.get_value(rmsf, to_unit="nm")
        bounds = puw.quantity([min(extent), max(extent)], "nm")
        observed = []
        for unit in ("nm", "angstrom"):
            vector = puw.get_value(rmsf, to_unit=unit)
            view.whole.set_color_by_property(
                puw.quantity(vector, unit),
                indices=atoms,
                element="atom",
                name="RMSF",
                source="MolSysMT get_rmsf, structures 0, 8, 3",
                value_range=bounds,
            )
            data = view.whole.color_property
            assert data["values"] == pytest.approx(vector)
            observed.append(view._atom_color_map.copy())
        assert observed[0] == observed[1] and len(set(observed[0].values())) > 1


def test_percentages_and_energies_use_their_own_scales_across_replacement():
    with msv.demo["dialanine"] as view:
        paint(view.whole, name="Occupancy", values=puw.quantity([100, 0, 50], "percent"), value_range=[0, 1])
        assert view.whole.color_property["values"] == [1, 0, 0.5]
        expected = {2: PALETTE[2], 0: PALETTE[0], 1: PALETTE[1]}
        assert view._atom_color_map == expected
        paint(
            view.whole,
            name="Energy",
            values=puw.quantity([4.184, -4.184, 0], "kJ/mol"),
            value_range=puw.quantity([-1, 1], "kcal/mol"),
        )
        view.import_state(view.export_state())
        assert view._atom_color_map == expected
        assert view.whole.color_property["value_range"] == pytest.approx([-4.184, 4.184])
        assert view.whole.color_property["name"] == "Energy"


@pytest.mark.parametrize(
    "invalid",
    [
        dict(indices=[0, 1, 0]),
        dict(indices=[0, True, 2]),
        dict(indices=[-1, 0, 1]),
        dict(indices=[0, 1, 22]),
        dict(indices=[0, 1]),
        dict(indices="all"),
        dict(element="chain"),
        dict(mask=[0, 1, 0]),
        dict(mask=[True]),
        dict(values=[1, 2, np.inf]),
        dict(values=[True, 2, 3]),
        dict(values=[None] * 3, value_range=None),
        dict(name=" "),
        dict(source=" "),
        dict(missing_color="not a colour"),
        dict(values=puw.quantity([1, 2, 3], "nm")),
        dict(values=puw.quantity([1, 2, 3], "nm"), value_range=puw.quantity([0, 3], "ps")),
    ],
)
def test_invalid_rows_never_change_scene_or_history(invalid):
    with msv.demo["dialanine"] as view:
        before = view.export_state()
        with pytest.raises(ValueError):
            paint(view.whole, **invalid)
        assert view.export_state() == before and not view.history.can_undo()


def test_overlapping_region_named_whole_has_its_own_property_and_lifetime():
    with msv.demo["dialanine"] as view:
        paint(view.whole)
        baseline = view.whole.color_property
        region = view.regions.add(atom_indices=[0, 6, 16], tag="whole")
        mobility(region)
        assert region.color_property["atom_indices"] == [[16], [0], [6]]
        assert view.whole.color_property == baseline
        assert view._atom_color_map[6] == MISSING
        region.disable()
        assert 6 not in view._atom_color_map
        region.enable()
        duplicate = region.duplicate(tag="other")
        region.rename("site")
        assert region.color_property == duplicate.color_property
        duplicate.set_color_by_values([1, 2, 3], replace=False)
        assert duplicate.color_property is None
        assert view.history.undo()
        assert view.regions["other"].color_property == view.regions["site"].color_property
        assert view.history.redo()
        view.regions["site"].delete()
        assert view.whole.color_property == baseline
        assert view.regions.add(atom_indices=[0], tag="site").color_property is None
        view.reset_all_colors()
        assert view.whole.color_property is None


def test_mapping_requires_known_static_region_membership():
    with msv.demo["dialanine"] as view:
        region = view.regions.add(selection="group_index==0", tag="first")
        with pytest.raises(ValueError, match="scope"):
            mobility(region)
        paint(region)
        with pytest.raises(ValueError, match="dynamic"):
            region.set_mode("dynamic")
        region.reset_colors()
        assert region.color_property is None
        region.set_mode("dynamic")
        with pytest.raises(ValueError, match="static"):
            paint(region)


def test_whole_and_region_python_copy_and_project_restore(tmp_path):
    with msv.demo["dialanine"] as view, msv.demo["dialanine"] as fresh:
        mobility(view.whole)
        region = view.regions.add(atom_indices=[0, 1, 2], tag="whole")
        paint(region)
        expected = view.whole.color_property, region.color_property
        replay(view, fresh, "copy_whole_colors_python", "whole")
        exec(view._region_creation_python(region), {"view": fresh, "__builtins__": {}})  # noqa: S102
        assert (fresh.whole.color_property, fresh.regions["whole"].color_property) == expected
        with msv.Viewer(view, fresh) as owner:
            owner.save_project(tmp_path / "pair.msvp")
    with msv.load_project(tmp_path / "pair.msvp") as restored:
        assert len(restored.views) == 2
        for tab in restored.views:
            assert (tab.whole.color_property, tab.regions["whole"].color_property) == expected


def test_edit_and_extraction_reindex_surviving_rows_and_keep_original_scale():
    with msv.demo["dialanine"] as view:
        mobility(view.whole)
        paint(view.regions.add(atom_indices=[0, 1, 2], tag="first"))
        scale = view.whole.color_property["value_range"]
        with view.extract(selection="group_index>0") as target:
            data = target.whole.color_property
            assert data["indices"] == [1, 0] and data["source_indices"] == [2, 1]
            assert data["values"] == [0.2, None] and data["value_range"] == scale
            assert "first" not in target.regions or target.regions["first"].color_property is None
            apply_remove(view, selection=list(range(6)))
            assert view.whole.color_property == data
            assert view._atom_color_map == target._atom_color_map
            assert "first" not in view.regions or view.regions["first"].color_property is None


def test_reindexed_state_follows_molecular_identity():
    with msv.demo["181L"] as view:
        paint(view.whole, indices=[12, 10, 11])
        smaller = msm.extract(view.molsys, selection="group_index>0", to_form="molsysmt.MolSys")
        offset = view.molsys.get_n_atoms() - smaller.get_n_atoms()
        with msv.new_view(smaller) as target, pytest.warns(StateStructureDiffersWarning):
            target.import_state(view.export_state())
            data = target.whole.color_property
            assert data["source_indices"] == [12, 10, 11]
            assert data["indices"] == [i - offset for i in data["source_indices"]]
            assert target._atom_color_map == {i - offset: color for i, color in view._atom_color_map.items()}


def test_permutation_keeps_source_order_and_restricts_a_repeated_query():
    with msv.demo["dialanine"] as view:
        mobility(view.whole)
        expected = view._atom_color_map.copy()
        region = view.regions.add(selection="atom_index<3", tag="prefix")
        paint(region)
        order = list(range(1, 22, 2)) + list(range(0, 22, 2))
        permuted = msm.permute_atoms(view.molsys, order)
        mapping = {old: new for new, old in enumerate(order)}
        view.apply_system_edit(permuted, atom_index_map=mapping)
        assert view.whole.color_property["source_indices"] == [2, 0, 1]
        assert region.color_property["source_indices"] == [1]
        assert region.color_property["indices"] == [0]
        assert region.color_property["values"] == [90]
        region.disable()
        assert view._atom_color_map == {mapping[i]: color for i, color in expected.items()}
        view.import_state(view.export_state())
        assert view.regions["prefix"].color_property["indices"] == [0]


def test_ambiguous_edit_rejected_before_mutation_and_unknown_axis_retires_the_layer():
    with msv.demo["dialanine"] as view:
        mobility(view.whole)
        before = view.export_state()
        original = view.molsys
        other = msm.copy(view.molsys)
        # This bijection claims one scalar residue now spans two output groups.
        bad = {i: i for i in range(22)}
        bad[0], bad[6] = bad[6], bad[0]
        with pytest.raises(ValueError, match="one group"):
            view.apply_system_edit(other, atom_index_map=bad)
        assert view.molsys is original and view.export_state() == before and view.history.can_undo()
        view.apply_system_edit(msm.extract(original, selection="group_index>0", to_form="molsysmt.MolSys"))
        assert view.whole.color_property is None and not view._atom_color_map


def test_repeated_chain_and_residue_ids_only_accept_unambiguous_indices():
    with msv.demo["dialanine"] as view:
        paint(view.whole)
        with msv.new_view(msm.merge([view.molsys, view.molsys])) as target:
            paint(target.whole, element="group", indices=[0, 3, 4])
            assert target._atom_color_map[0] != target._atom_color_map[22]
            before = target.export_state()
            with pytest.warns(StateStructureDiffersWarning), pytest.raises(ValueError, match="uniquely"):
                target.import_state(view.export_state())
            assert target.export_state() == before


def test_merge_offsets_mapped_layers_and_rejects_a_second_whole_colour_source():
    with msv.demo["dialanine"] as a, msv.demo["dialanine"] as b:
        mobility(b.whole)
        with msv.tools.basic.merge([a, b]) as merged:
            data = merged.whole.color_property
            assert data["indices"] == [5, 3, 4] and data["source_indices"] == [2, 0, 1]
            assert merged._atom_color_map == {i + 22: rgb for i, rgb in b._atom_color_map.items()}
        a.whole.set_color("white")
        with pytest.raises(ValueError, match="separate regions"):
            msv.tools.basic.merge([a, b])


def test_merge_after_a_region_only_rebuild_keeps_both_scales_and_offsets():
    with msv.demo["dialanine"] as a, msv.demo["dialanine"] as b:
        for view in (a, b):
            paint(view.regions.add(atom_indices=[0, 1, 2], tag="site"))
        a.apply_system_edit(msm.copy(a.molsys))
        mobility(b.whole)
        with msv.tools.basic.merge([a, b]) as merged:
            assert merged.regions["site"].color_property["indices"] == [2, 0, 1]
            assert merged.regions["site__2"].color_property["indices"] == [24, 22, 23]
            assert merged.whole.color_property["indices"] == [5, 3, 4]


@pytest.mark.parametrize("key", ["mask", "indices", "source_indices", "unit", "values", "atom_indices", "rgb", "alias"])
def test_invalid_scalar_state_cannot_replace_a_live_scene(key):
    with msv.demo["dialanine"] as source, msv.demo["dialanine"] as target:
        mobility(source.whole)
        paint(target.whole)
        before = target.export_state()
        state = source.export_state()
        data = state["whole"]["color_property"]
        layer = state["whole"]["color_layer"]
        if key == "rgb":
            layer["0"] = 0
        elif key == "alias":
            layer["00"] = layer["0"]
        elif key == "values":
            data[key] = data["value_range"]
        elif key == "unit":
            data[key] = "angstrom"
        elif key == "mask":
            data[key] = [False] * 3
        elif key == "atom_indices":
            data[key][0].append(data[key][0][0])
        elif key == "source_indices":
            data[key] = [2, 0, 2]
        else:
            data[key] = [1, 0, 2]
        with pytest.raises(ValueError, match="scalar"):
            target.import_state(state)
        assert target.export_state() == before
