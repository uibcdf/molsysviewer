"""The Python collection owns views without starting a display."""

import gc
import weakref

import pytest
from ipywidgets.widgets.widget import _instances

import molsysviewer as msv


def test_viewer_exports_the_same_class_from_both_entrypoints():
    from molsysviewer.viewer import Viewer

    assert msv.Viewer is Viewer
    assert Viewer.__module__ == "molsysviewer.viewer"
    with Viewer(title="Study") as viewer:
        (view,) = viewer.views
        assert viewer.active_view is view
        assert view.viewer is viewer
        assert view.molsys is None
        assert view._widget is None
    assert view.viewer is None and not view.closed
    view.close()


def test_molsysmt_recognizes_members_independently_of_their_collection():
    import molsysmt as msm
    from molsysmt._private.smonitor import NotSupportedFormError

    with msv.demo["dialanine"] as view, msv.Viewer(view) as viewer:
        assert msm.get_form(view) == "molsysviewer.MolSysView"
        with pytest.raises(NotSupportedFormError):
            msm.get_form(viewer)


def test_collection_keeps_exact_members_and_order_with_duplicate_titles():
    baseline = set(_instances)
    with msv.demo["dialanine"] as A, msv.demo["pentalanine"] as B:
        A.title = B.title = "Trial"
        with msv.Viewer(A, B) as viewer:
            snapshot = viewer.views
            assert snapshot == (A, B)
            assert viewer.active_view is A
            assert A.id != B.id
            viewer.activate_view(B)
            assert viewer.active_view is B
            assert viewer.remove_view(A) is A
            assert viewer.views == (B,) and snapshot == (A, B)
            assert A.viewer is None and B.viewer is viewer
            viewer.add_view(A)
            assert viewer.views == (B, A)
            assert viewer.active_view is B
            assert (A.molsys.get_n_atoms(), B.molsys.get_n_atoms()) == (22, 62)
            assert set(_instances) == baseline


def test_rejected_construction_and_transfers_leave_ownership_unchanged():
    with msv.MolSysView() as A, msv.MolSysView() as B, msv.MolSysView() as closed:
        closed.close()
        with pytest.raises(ValueError, match="already"):
            msv.Viewer(A, A)
        with pytest.raises(ValueError, match="closed"):
            msv.Viewer(A, closed)
        assert A.viewer is None
        with msv.Viewer(B) as owner, msv.Viewer(A) as destination:
            with pytest.raises(ValueError, match="already"):
                destination.add_view(B)
            with pytest.raises(ValueError, match="member"):
                owner.move_view(A, destination)
            with pytest.raises(ValueError, match="different"):
                owner.move_view(B, owner)
            retired = msv.Viewer()
            welcome = retired.active_view
            retired.close()
            welcome.close()
            with pytest.raises(RuntimeError, match="closed"):
                owner.move_view(B, retired)
            assert owner.views == (B,) and destination.views == (A,)
            assert owner.active_view is B and destination.active_view is A


def test_transfer_of_last_member_replaces_source_and_keeps_destination_active():
    with msv.demo["dialanine"] as A, msv.demo["pentalanine"] as B:
        with msv.Viewer(A) as source, msv.Viewer(B) as destination:
            snapshot = A.id
            source.move_view(A, destination)
            (welcome,) = source.views
            assert welcome is source.active_view and welcome is not A
            assert welcome.molsys is None
            assert destination.views == (B, A)
            assert destination.active_view is B
            assert A.viewer is destination and A.id == snapshot
            assert not A.closed
        assert welcome.viewer is None
        welcome.close()


def test_transfer_rolls_back_when_the_last_member_cannot_be_replaced(monkeypatch):
    with msv.MolSysView() as A, msv.MolSysView() as B:
        with msv.Viewer(A) as source, msv.Viewer(B) as destination:

            def unavailable():
                raise RuntimeError("Could not create the replacement view.")

            monkeypatch.setattr(source, "_empty_view", unavailable)
            with pytest.raises(RuntimeError, match="replacement"):
                source.move_view(A, destination)
            assert source.views == (A,) and source.active_view is A
            assert destination.views == (B,) and destination.active_view is B
            assert A.viewer is source and B.viewer is destination


def test_closing_active_member_selects_right_then_left():
    with msv.MolSysView() as A, msv.MolSysView() as B, msv.MolSysView() as C:
        with msv.Viewer(A, B, C) as viewer:
            viewer.activate_view(B)
            B.close()
            assert B.viewer is None
            assert viewer.views == (A, C)
            assert viewer.active_view is C
            C.close()
            assert viewer.active_view is A
            A.close()
            (replacement,) = viewer.views
            assert replacement.molsys is None
        replacement.close()


def test_collection_and_members_are_collectible_after_last_python_reference():
    view = msv.MolSysView()
    sibling = msv.MolSysView()
    viewer = msv.Viewer(view, sibling)
    refs = tuple(map(weakref.ref, (view, sibling, viewer)))
    del viewer, sibling
    gc.collect()
    assert view.viewer is refs[2]()
    assert view.viewer.views[1] is refs[1]()
    del view
    gc.collect()
    assert all(ref() is None for ref in refs)
