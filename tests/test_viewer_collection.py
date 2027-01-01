"""The Python collection owns views without starting a display."""

import asyncio
import gc
import json
import os
import runpy
import weakref
from pathlib import Path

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
        assert msm.get_form(view) == "molsysviewer.View"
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
    with msv.View() as A, msv.View() as B, msv.View() as closed:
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
    with msv.View() as A, msv.View() as B:
        with msv.Viewer(A) as source, msv.Viewer(B) as destination:

            def unavailable():
                raise RuntimeError("Could not create the replacement view.")

            monkeypatch.setattr(source, "_empty_view", unavailable)
            with pytest.raises(RuntimeError, match="replacement"):
                source.move_view(A, destination)
            assert source.views == (A,) and source.active_view is A
            assert destination.views == (B,) and destination.active_view is B
            assert A.viewer is source and B.viewer is destination


def test_transfer_and_rejoin_preserve_identity_and_former_position():
    async def exercise():
        with msv.View() as A, msv.View() as B, msv.View() as C, msv.View() as D:
            with msv.Viewer(A, B, C) as source, msv.Viewer(D) as destination:
                source.activate_view(B)
                await source.move_view_async(B, destination)
                assert source.views == (A, C) and source.active_view is C
                assert destination.views == (D, B) and destination.active_view is B
                await destination.rejoin_view(B)
                assert source.views == (A, B, C) and source.active_view is B
                await source.move_view_async(B, destination)
                source.close()
                with pytest.raises(RuntimeError, match="former collection"):
                    await destination.rejoin_view(B)
                assert destination.views == (D, B) and destination.active_view is B

    asyncio.run(exercise())


def test_failed_transfer_draw_keeps_original_owners_and_rejects_late_reply():
    async def exercise():
        with msv.View() as A, msv.View() as B, msv.Viewer(A) as source, msv.Viewer(B) as destination:
            output = destination.show()

            def send(kind, view, ticket, **extra):
                output._route(
                    output,
                    {
                        "type": kind,
                        "collection_id": output.collection_id,
                        "client_id": "notebook",
                        "generation": output.state["generation"],
                        "view_id": view.id,
                        "ticket": ticket,
                        "mount_id": ticket,
                        **extra,
                    },
                    [],
                )

            for kind in ("mounting", "bind", "mounted"):
                send(kind, B, "initial")
            task = asyncio.create_task(source.move_view_async(A, destination))
            await asyncio.sleep(0)
            ticket = output._pending.request.request_id
            assert source.views == (A,) and destination.views == (B,)
            send("bind", A, ticket)
            send("failed", A, ticket)
            with pytest.raises(RuntimeError):
                await task
            send("drawn", A, ticket, structure_index=0)
            assert source.active_view is A and destination.active_view is B
            assert A.viewer is source and B.viewer is destination

    asyncio.run(exercise())


def test_closing_active_member_selects_right_then_left():
    with msv.View() as A, msv.View() as B, msv.View() as C:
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
    view = msv.View()
    sibling = msv.View()
    viewer = msv.Viewer(view, sibling)
    refs = tuple(map(weakref.ref, (view, sibling, viewer)))
    del viewer, sibling
    gc.collect()
    assert view.viewer is refs[2]()
    assert view.viewer.views[1] is refs[1]()
    del view
    gc.collect()
    assert all(ref() is None for ref in refs)


def test_display_membership_and_async_rejection_without_a_collection_renderer():
    from molsysviewer.viewer.frontend_requests import FrontendRequestError

    with msv.demo["dialanine"] as A, msv.demo["pentalanine"] as B:
        with msv.Viewer(A, B) as viewer:
            pin = B.show()
            output = viewer.show()
            assert viewer.show() is None
            assert viewer.show(force=True) is output
            assert pin is B.addons.manager.presentations._output
            assert output.state["active"]["id"] == A.id
            assert viewer.active_view is A
            with pytest.raises(FrontendRequestError):
                asyncio.run(viewer.activate_view_async(B))
            assert viewer.active_view is A
            assert viewer.views == (A, B)
            B.title = "Second"
            assert output.state["tabs"][1] == {"id": B.id, "title": "Second"}


def test_retired_collection_output_releases_its_python_owner():
    first = msv.View()
    owner = msv.Viewer(first)
    output = owner.show()
    refs = weakref.ref(first), weakref.ref(owner)
    del owner, first
    gc.collect()
    assert all(reference() is not None for reference in refs)
    for event in ("mounting", "unmounted"):
        output._route(output, {"type": event, "collection_id": output.collection_id, "client_id": "notebook"}, [])
    gc.collect()
    assert all(reference() is None for reference in refs)
    assert output.comm is None


def test_tab_actions_reject_stale_identity_and_preserve_detached_members(tmp_path):
    with msv.demo["dialanine"] as A, msv.demo["pentalanine"] as B, msv.Viewer(A, B) as owner:
        A.title = B.title = "Trial"
        owner.save_project(tmp_path / "before.msvp")
        output = owner.show()
        binding = {
            "collection_id": output.collection_id,
            "client_id": "first",
            "view_id": A.id,
            "mount_id": "first-mount",
            "ticket": "initial",
            "generation": output.state["generation"],
        }

        def notify(kind, **fields):
            output._route(output, {**binding, "type": kind, "revision": output.state["revision"], **fields}, [])

        for kind in ("mounting", "bind", "mounted"):
            notify(kind)
        before = output.state["revision"]
        for fields in (
            {"collection_id": "other"},
            {"client_id": "other"},
            {"mount_id": "retired"},
            {"generation": 0},
            {"revision": False},
            {"view_id": "unknown"},
            {"confirmed": 1},
        ):
            notify("edit_tab", action="close", **{"confirmed": True, **fields})
        notify("edit_tab", action="rename", title="  ")
        notify("edit_tab", action="left")
        assert owner.views == (A, B) and A.title == B.title == "Trial"
        assert output.state["revision"] == before and not owner.project_dirty
        notify("edit_tab", action="right")
        assert owner.views == (B, A) and owner.active_view is A and owner.project_dirty
        notify("edit_tab", action="left", revision=before)
        assert owner.views == (B, A)
        notify("edit_tab", action="rename", view_id=B.id, title="  Renamed  ")
        assert B.title == "Renamed" and owner.active_view is A
        notify("edit_tab", action="review_close", view_id=B.id, scope="tab")
        token = output._clients["first"].review.token
        notify("edit_tab", action="close", view_id=B.id, scope="tab", decision="discard", review=token)
        assert owner.views == (A,) and B.viewer is None and not B.closed
        assert B.molsys.get_n_atoms() == 62
        owner.add_view(B)
        notify("edit_tab", action="close", view_id=B.id, confirmed=True, revision=before)
        assert owner.views == (A, B)


def test_new_and_duplicate_tabs_commit_only_after_draw_and_clean_up_on_failure():
    import numpy as np

    async def exercise():
        with msv.demo["pentalanine"] as seed, seed.extract(structure_indices=[0, 8, 3]) as A, msv.Viewer(A) as owner:
            A.title = "Original"
            A.player.go_to_structure(2)
            A.shapes.add_sphere(tag="center")
            output = owner.show()

            def notify(kind, *, view=A, mount="original", ticket="initial", **fields):
                output._route(
                    output,
                    {
                        "type": kind,
                        "collection_id": output.collection_id,
                        "client_id": "notebook",
                        "view_id": view.id,
                        "mount_id": mount,
                        "ticket": ticket,
                        "generation": output.state["generation"],
                        "revision": output.state["revision"],
                        **fields,
                    },
                    [],
                )

            for kind in ("mounting", "bind", "mounted"):
                notify(kind)
            notify("edit_tab", action="new")
            pending = output._pending
            assert owner.views == (A,) and pending.view.viewer is None
            notify("failed", view=pending.view, ticket=pending.request.request_id, mount="unbound")
            assert pending.view.closed and output._pending is None and owner.views == (A,)
            notify("edit_tab", action="duplicate")
            abandoned = output._pending
            A.title = "Changed"
            assert abandoned.view.closed and output._pending is None and owner.views == (A,)
            notify("edit_tab", action="duplicate")
            with output._pending.view as duplicate:
                draw = dict(view=duplicate, mount="copy", ticket=output._pending.request.request_id)
                notify("bind", **draw)
                assert owner.views == (A,) and duplicate.viewer is None
                notify("drawn", structure_index=2, **draw)
                notify("mounted", **draw)
                assert output._pending is None and owner.views == (A, duplicate) and owner.active_view is duplicate
                assert duplicate.title == "Changed copy" and duplicate.player.index == 2
                assert duplicate.id != A.id and duplicate.molsys is not A.molsys
                assert duplicate.export_state()["shapes"] == A.export_state()["shapes"]
                original = np.asarray(A.molsys.structures.coordinates.magnitude)
                copied = np.asarray(duplicate.molsys.structures.coordinates.magnitude)
                np.testing.assert_array_equal(original, copied)
                assert not np.shares_memory(original, copied)

    asyncio.run(exercise())


def test_late_draw_and_other_output_cannot_commit_the_selected_view():
    async def exercise():
        with msv.demo["dialanine"] as A, msv.demo["pentalanine"] as B, msv.Viewer(A, B) as viewer:
            output = viewer.show()
            generation = output.state["generation"]

            def notify(kind, client, ticket="initial", view=A, mount="initial", **fields):
                output._route(
                    output,
                    {
                        "type": kind,
                        "collection_id": output.collection_id,
                        "client_id": client,
                        "view_id": view.id,
                        "mount_id": mount,
                        "ticket": ticket,
                        "generation": generation,
                        **fields,
                    },
                    [],
                )

            for client in ("first", "follower"):
                notify("mounting", client)
                notify("bind", client)
                notify("mounted", client)
            notify("select", "first", view=B, collection_id="another-collection")
            notify("select", "first", view=B, generation=generation - 1)
            notify("select", "first", view=B, generation=True)
            assert output._pending is None
            task = asyncio.create_task(viewer.activate_view_async(B))
            await asyncio.sleep(0)
            obsolete = output._pending.request.request_id
            notify("bind", "first", obsolete, B, "old-mount")
            viewer.activate_view(A)
            with pytest.raises(asyncio.CancelledError):
                await task
            latest = output._pending.request.request_id
            notify("drawn", "first", obsolete, B, "old-mount", structure_index=0)
            assert viewer.active_view is A
            notify("bind", "first", latest, A, "initial")
            notify("drawn", "follower", latest, A, "initial", structure_index=0)
            assert not output._pending.drawn
            notify("drawn", "first", latest, A, "initial", structure_index=0)
            assert output._pending.drawn
            notify("mounted", "first", latest, A, "initial")
            assert output._pending is None
            task = asyncio.create_task(viewer.activate_view_async(B))
            await asyncio.sleep(0)
            notify("unmounted", "first")
            with pytest.raises(RuntimeError):
                await task
            assert viewer.active_view is A

    asyncio.run(exercise())


def test_capture_rejects_a_second_mount_and_retires_on_canvas_loss():
    from molsysviewer.viewer.frontend_requests import FrontendRequestError

    with msv.demo["dialanine"] as view:
        widget = view.widget
        for mount in ("selected", "pin"):
            widget._receive_canvas_lifecycle(
                view, {"event": "widget_canvas_lifecycle", "mount_id": mount, "mounted": True}
            )
        widget._collection_mount_id = "selected"
        request = view._begin_image_export(timeout_s=5)
        reply = {
            "event": "image_export",
            "request_id": request.request_id,
            "capture_revision": request.revision,
            "canvas_mount_id": "pin",
        }
        view._handle_frontend_event(reply)
        assert not request.future.done()
        widget._receive_canvas_lifecycle(
            view, {"event": "widget_canvas_lifecycle", "mount_id": "selected", "mounted": False}
        )
        with pytest.raises(FrontendRequestError):
            request.future.result()
        assert widget._collection_mount_id is None
        assert widget._canvas_mount_ids == {"pin"}
        assert not view._image_requests._pending


@pytest.mark.jupyter_runtime
def test_collection_popup_targets_in_jupyterlab(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live collection receiving.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "collection-popups"
    assert runner(output, profile="collection-popups") == 0, f"Private collection diagnostics: {output}"
    assert json.loads((output / "observations.json").read_text()) == {
        "outcome": "passed",
        "modes": ["pin/pin", "follow/pin", "follow/follow", "pin/follow"],
        "fresh_endpoints": True,
        "disabled_provider": True,
        "retried": True,
        "cameras": 2,
        "closed": True,
        "detached_pins": 2,
    }


@pytest.mark.jupyter_runtime
def test_collection_documentation_in_jupyterlab(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live collection receiving.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "collection-docs"
    assert runner(output, profile="collection-docs") == 0, f"Private collection diagnostics: {output}"
    assert json.loads((output / "observations.json").read_text()) == {"outcome": "passed", "cells": 4}


@pytest.mark.jupyter_runtime
def test_collection_mixed_in_jupyterlab(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live collection receiving.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "collection-mixed"
    assert runner(output, profile="collection-mixed") == 0, f"Private collection diagnostics: {output}"
    result = json.loads((output / "observations.json").read_text())
    assert result["outcome"] == "passed" and result["members"] == 5 and result["features"] == 17
    assert result["stale_rejected"]
    recovery = runpy.run_path(str(Path(__file__).with_name("_jupyter_collection_recovery.py")))
    recovery["check_recovery"](output)


@pytest.mark.jupyter_runtime
def test_independent_collection_tabs_in_jupyterlab(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live collection receiving.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "collection-tabs"
    assert runner(output, profile="collection-tabs") == 0, f"Private collection diagnostics: {output}"
    result = json.loads((output / "observations.json").read_text())
    assert result == {
        "outcome": "passed",
        "collections": 2,
        "keyboard": True,
        "follower": True,
        "redisplayed": True,
        "frames": [5, 0],
        "duplicate_titles": True,
        "tab_actions": True,
        "reviewed_close": True,
        "interrupted_captures": 5,
        "restored_provider": True,
    }


@pytest.mark.jupyter_runtime
def test_collection_lifetime_in_jupyterlab(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live collection receiving.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "collection-lifetime"
    assert runner(output, profile="collection-lifetime") == 0, f"Private collection diagnostics: {output}"
    result = json.loads((output / "observations.json").read_text())
    assert result["outcome"] == "passed" and result["cycles"] == 30 and result["retained"][-1] == 0


@pytest.mark.jupyter_runtime
def test_collection_switch_and_redisplay_in_jupyterlab(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live collection receiving.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "jupyter-viewer-collection"
    assert runner(output, profile="viewer-collection") == 0, f"Private collection diagnostics: {output}"
    assert json.loads((output / "observations.json").read_text()) == {
        "outcome": "passed",
        "frames": [0, 2, 0],
        "pinned": True,
        "follower": True,
        "redisplayed": True,
        "transferred": True,
        "cancelled": True,
        "capture_cells": [6],
        "failed_restore": True,
        "losses": ["before", "drawn", "waiting"],
        "remaining": [[], [], []],
        "retried_frame": 5,
        "playback_clocks": 1,
    }
