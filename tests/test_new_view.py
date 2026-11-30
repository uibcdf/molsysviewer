"""Factory contracts on actual molecular systems and viewer owners."""

import pytest
from ipywidgets.widgets.widget import _instances
from molsysviewer._private.exceptions import ArgumentError

import molsysviewer as msv


@pytest.fixture
def source():
    with msv.demo["dialanine"] as view:
        yield view.molsys


@pytest.mark.parametrize("factory", [False, True], ids=["constructor", "factory"])
@pytest.mark.parametrize(
    "background,environment,message",
    [
        (" DARK ", {"mode": "dark"}, {"op": "toggle_background", "mode": "dark"}),
        ("#1a1a2e", {"color": 0x1A1A2E}, {"op": "set_background_color", "color": 0x1A1A2E}),
    ],
)
def test_initial_background_is_in_scene_and_canvas_bootstrap(source, factory, background, environment, message):
    view = msv.new_view(source, background=background) if factory else msv.MolSysView(background=background)
    with view:
        assert view.export_state()["environment"]["background"] == environment
        assert message in view.build_popup_scene_snapshot("canvas", include_molecular=False)


def test_new_view_background_can_be_applied_to_a_supplied_view(source):
    with msv.MolSysView(background="dark") as view:
        assert msv.new_view(source, view=view) is view
        assert view.export_state()["environment"]["background"] == {"mode": "dark"}
        assert msv.new_view(view=view, background="light") is view
        assert view.export_state()["environment"]["background"] == {"mode": "light"}


@pytest.mark.parametrize("factory", [msv.MolSysView, msv.new_view])
def test_invalid_initial_background_does_not_allocate_widgets(factory):
    baseline = set(_instances)
    with pytest.raises(ArgumentError, match="background"):
        factory(background="not-a-color")
    assert set(_instances) == baseline


def test_new_view_selection_mode_loads_selection(source):
    with msv.new_view(source, selection=[0, 1], load_mode="selection") as view:
        assert view.whole.get(n_atoms=True) == 2
        assert view.regions.tags() == []
        assert view.whole.visible


def test_new_view_all_mode_loads_all_and_creates_selection_region(source):
    with msv.new_view(source, selection=[0, 1], load_mode="all") as view:
        assert view.whole.get(n_atoms=True) == source.get_n_atoms()
        assert view.regions["selection"].atom_indices == (0, 1)
        assert not view.whole.visible
        assert view.regions["selection"].representation == "inherit"


def test_new_view_all_mode_warns_and_keeps_whole_visible_for_empty_selection(source):
    with msv.new_view() as view:
        with pytest.warns(UserWarning, match="resolved to zero atoms"):
            assert msv.new_view(source, selection="atom_index<0", load_mode="all", view=view) is view
        assert view.whole.visible
        assert view.regions.tags() == []
        assert view.whole.get(n_atoms=True) == source.get_n_atoms()


def test_new_view_all_mode_inherits_whole_preset(source):
    with msv.new_view(source, selection="group_index==0", load_mode="all") as view:
        region = view.regions["selection"]
        assert region.representation == "inherit"
        assert region.provenance["kind"] == "query"


def test_new_view_forwards_syntax_to_load_and_region(source):
    with msv.new_view(source, selection="resid 0", syntax="MDTraj", load_mode="all") as view:
        assert view.regions["selection"].atom_indices == tuple(view.whole.select("resid 0", syntax="MDTraj"))


def test_new_view_refuses_invalid_selection_before_hiding_whole(source):
    with msv.new_view() as view:
        with pytest.raises(Exception):
            msv.new_view(source, selection="this is not a valid query!", load_mode="all", view=view)
        assert view.whole.visible
        assert not view.regions


def test_new_view_rejects_invalid_load_mode(source):
    with pytest.raises(ArgumentError):
        msv.new_view(source, load_mode="invalid")


@pytest.mark.parametrize("load_mode", ["selection", "all"])
@pytest.mark.parametrize("failure_kind", ["selection", "missing_file", "structure"])
def test_failed_factory_releases_newly_owned_widgets(source, tmp_path, load_mode, failure_kind):
    system, options = source, {}
    if failure_kind == "selection":
        options["selection"] = "this is not a valid query!"
    elif failure_kind == "missing_file":
        system = tmp_path / "missing.pdb"
    else:
        options["structure_indices"] = [999999]

    # The caller-owned route supplies the native error as an independent
    # control. Factory cleanup must not replace that exception with its own.
    with msv.new_view() as caller:
        with pytest.raises(Exception) as control:
            msv.new_view(system, load_mode=load_mode, view=caller, **options)
        assert not caller.closed
        baseline = set(_instances)
        for _ in range(3):
            with pytest.raises(type(control.value)) as failure:
                msv.new_view(system, load_mode=load_mode, **options)
            assert str(failure.value) == str(control.value)
            assert set(_instances) == baseline
            assert not caller.closed


@pytest.mark.parametrize("load_mode", ["selection", "all"])
def test_failed_factory_preserves_the_caller_view_and_unrelated_widgets(source, tmp_path, load_mode):
    with msv.new_view(source) as caller, msv.new_view(source) as witness:
        caller.scene.set_background("light")
        region = caller.regions.add([0, 1], tag="keep")
        state = caller.export_state()
        system = caller.molsys
        baseline = set(_instances)

        with pytest.raises(Exception):
            msv.new_view(tmp_path / "missing.pdb", load_mode=load_mode, view=caller, background="dark")

        assert not caller.closed
        assert not witness.closed
        assert caller.molsys is system
        assert caller.regions["keep"] is region
        assert caller.export_state() == state
        assert set(_instances) == baseline


@pytest.mark.parametrize("load_mode,n_atoms,regions", [("selection", 2, []), ("all", 22, ["selection"])])
def test_host_replacement_uses_factory_loading_policy(source, load_mode, n_atoms, regions):
    from molsysviewer.new_view import _load_initial_system

    with msv.new_view(source) as view:
        view.regions.add([5], tag="old")
        _load_initial_system(view, source, selection=[0, 1], load_mode=load_mode, replace=True)
        assert view.whole.get(n_atoms=True) == n_atoms
        assert view.regions.tags() == regions
        assert view.whole.visible == (load_mode == "selection")


def test_host_replacement_rejects_invalid_visual_selection_before_replacing(source):
    from molsysviewer.new_view import _load_initial_system

    with msv.new_view(source, selection=[0, 1]) as view:
        before = view.molsys
        with pytest.raises(Exception):
            _load_initial_system(view, source, selection="invalid query!", load_mode="all", replace=True)
        assert view.molsys is before
        assert view.whole.get(n_atoms=True) == 2


def test_host_empty_visual_selection_keeps_full_system_visible(source):
    from molsysviewer.new_view import _load_initial_system

    with msv.new_view() as view:
        with pytest.warns(UserWarning, match="resolved to zero atoms"):
            _load_initial_system(view, source, selection="atom_index<0", load_mode="all", replace=True)
        assert view.whole.get(n_atoms=True) == 22
        assert view.whole.visible
        assert view.regions.tags() == []
