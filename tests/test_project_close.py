"""Close decisions belong to one mounted display and one observed project."""

import asyncio

import pytest

import molsysviewer as msv
from molsysviewer import pyunitwizard as puw


def _mount(owner, client="left"):
    output = owner.show(force=True)
    view = owner.active_view
    widget = view.widget
    widget._receive_canvas_lifecycle(view, {"event": "widget_canvas_lifecycle", "mount_id": client, "mounted": True})
    view._ready = True
    view._frontend_capabilities = {"visual_state_capture": [1]}

    def notify(kind="edit_tab", target=view, **fields):
        output._route(
            output,
            {
                "collection_id": output.collection_id,
                "client_id": client,
                "mount_id": client,
                "generation": output.state["generation"],
                "ticket": "request",
                "revision": output.state["revision"],
                "view_id": target.id,
                "type": kind,
                **fields,
            },
            [],
        )

    for kind in ("mounting", "bind", "mounted"):
        notify(kind)
    return notify


def _review(owner, notify, target, client="left", scope="tab"):
    notify(target=target, action="review_close", scope=scope)
    return owner._presentation._clients[client].review.token


def test_no_blind_close_or_replay_from_other_outputs(tmp_path):
    with msv.demo["dialanine"] as a, msv.demo["pentalanine"] as b, msv.Viewer(a, b) as owner:
        a.title = b.title = "Trial"
        owner.save_project(tmp_path / "first.msvp")
        left = _mount(owner)
        right = _mount(owner, "right")
        left(target=b, action="close", confirmed=True)
        assert owner.views == (a, b)
        b.movie.add_keyframe(0, structure_index=0)
        token = _review(owner, left, b)
        decision = dict(action="close", decision="discard", review=token, scope="tab")
        right(target=b, **decision)
        left(target=a, **decision)
        left(target=b, **{**decision, "scope": "project"})
        assert owner.views == (a, b)
        token = _review(owner, left, b)
        b.movie.add_keyframe(100, structure_index=1)
        left(target=b, **{**decision, "review": token})
        assert owner.views == (a, b)
        token = _review(owner, left, b)
        left(target=b, action="cancel_close", review=token)
        left(target=b, **{**decision, "review": token})
        assert owner.views == (a, b)
        left(target=b, **{**decision, "review": _review(owner, left, b)})
        assert owner.views == (a,) and not b.closed and b.viewer is None


def test_hidden_stale_movie_blocks_saving_even_if_a_client_submits_anyway(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    camera = {"position": [0, 0, 45], "target": [0, 0, 0], "up": [0, 1, 0]}
    with msv.View() as a, msv.demo["dialanine"] as b, msv.Viewer(a, b) as owner:
        b.title = "Analysis"
        b.movie.set_baseline(4000, camera=camera)
        coordinates = b.get_coordinates(selection=[0], structure_indices=0)
        b.partial_coordinates_update(
            coordinates + puw.quantity([1.0, 0.0, 0.0], "angstrom"), selection=[0], structure_indices=0
        )
        notify = _mount(owner)
        token = _review(owner, notify, a, scope="project")
        blocked = owner._presentation._clients["left"].review.blocked
        assert "Tab 2 · Analysis" in blocked and "Movie" in blocked
        notify(action="close", scope="project", decision="save", review=token, filename="test.msvp")
        assert owner.views == (a, b) and not a._frontend_requests._pending
        assert not (tmp_path / "test.msvp").exists()


def test_indicators_survive_retiring_the_widget_that_owned_the_timer(tmp_path):
    async def exercise():
        with msv.View() as a, msv.View() as b, msv.Viewer(a, b) as owner:
            owner.save_project(tmp_path / "original.msvp")
            _mount(owner)
            assert owner._indicator_timer is not None
            a.close()
            b.movie.add_keyframe(0)
            async with asyncio.timeout(2):
                while owner._presentation.project_status != owner.project_changes:
                    await asyncio.sleep(0.02)
            assert owner._presentation.project_status["views"][0]["changes"] == ("movie",)

    asyncio.run(exercise())


def test_project_discard_detaches_every_view_without_closing_python_references():
    with msv.View() as a, msv.View() as b, msv.Viewer(a, b) as owner:
        notify = _mount(owner)
        token = _review(owner, notify, a, scope="project")
        notify(action="close", scope="project", decision="discard", review=token)
        assert owner.closed and a.viewer is b.viewer is None and not a.closed and not b.closed


@pytest.mark.parametrize("change", ["cancel", "unmount", "movie", "replaced", "success"])
def test_save_before_removing_one_tab(tmp_path, monkeypatch, change):
    monkeypatch.chdir(tmp_path)

    async def exercise():
        with msv.demo["dialanine"] as a, msv.View() as b, msv.Viewer(a, b) as owner:
            _mount(owner, "other")
            notify = _mount(owner)
            b.movie.add_keyframe(0)
            token = _review(owner, notify, b)
            path = tmp_path / "before.msvp"
            notify(target=b, action="close", scope="tab", decision="save", review=token, filename=path.name)
            await asyncio.sleep(0)
            (request,) = a._frontend_requests._pending.values()
            assert request.canvas_mount_id == "left" and a.widget._collection_mount_id == "other"
            if change == "cancel":
                notify(target=b, action="cancel_close", review=token)
            elif change == "unmount":
                notify("unmounted")
            elif change == "movie":
                b.movie.add_keyframe(100)
            elif change == "replaced":
                path.write_bytes(b"existing project")
            a._handle_frontend_event(
                {
                    "event": "visual_state_snapshot",
                    "request_id": request.request_id,
                    "capture_revision": request.revision,
                    "canvas_mount_id": request.canvas_mount_id,
                    "ok": True,
                    "structure_index": 0,
                    "snapshot": {"position": [0, 0, 30], "target": [0, 0, 0], "up": [0, 1, 0]},
                }
            )
            async with asyncio.timeout(5):
                while any(c.review is not None for c in owner._presentation._clients.values()):
                    await asyncio.sleep(0.01)
            assert not a._frontend_requests._pending and not b.closed
            if change == "success":
                assert b.viewer is None and owner.views == (a,)
                with msv.load_project(path) as restored:
                    assert len(restored.views) == 2
                    assert restored.views[1].movie.to_dict() == b.movie.to_dict()
                    members = restored.views
                for view in members:
                    view.close()
            else:
                assert owner.views == (a, b) and owner.project_dirty
                if change == "replaced":
                    assert path.read_bytes() == b"existing project"
                else:
                    assert not path.exists()

    asyncio.run(exercise())


def test_project_names_never_select_an_arbitrary_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with msv.View() as a, msv.Viewer(a) as owner:
        notify = _mount(owner)
        for name in ("../other.msvp", "file.json", "dir/window.msvp", ".msvp", str(tmp_path / "test.msvp")):
            token = _review(owner, notify, a)
            notify(action="close", scope="tab", decision="save", review=token, filename=name)
            assert owner.views == (a,) and not a._frontend_requests._pending
        assert list(tmp_path.iterdir()) == []
