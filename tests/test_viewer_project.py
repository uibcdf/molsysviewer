"""Offline project recovery exercises real sessions, scenes and optional data."""

import asyncio
import json
import zipfile
from contextlib import ExitStack
from hashlib import sha256

import pytest
from molsysviewer.session import SessionFormatError
from molsysviewer.viewer.frontend_requests import FrontendRequestError

import molsysviewer as msv
from molsysviewer import pyunitwizard as puw


def _open(stack, path):
    viewer = stack.enter_context(msv.load_project(path))
    for view in viewer.views:
        stack.callback(view.close)
    return viewer


def test_project_changes_distinguish_unshown_members_with_the_same_title(tmp_path):
    with msv.demo["pentalanine"] as first, msv.View() as second, msv.Viewer(first, second) as owner:
        first.title = second.title = "Reference"
        assert owner.project_changes["collection"] == ("unsaved",)
        owner.save_project(tmp_path / "original.msvp")
        assert owner.project_changes == {"collection": (), "views": ()}
        first.player.go_to_structure(2)
        second.movie.add_keyframe(0)
        second.camera.set_snapshot({"position": [0, 0, 40], "target": [0, 0, 0], "up": [0, 1, 0]})
        changes = owner.project_changes
        assert changes["collection"] == ()
        assert changes["views"] == (
            {"id": first.id, "title": "Reference", "changes": ("frame",)},
            {"id": second.id, "title": "Reference", "changes": ("camera", "movie")},
        )
        changes["views"][0]["changes"] = ()
        assert owner.project_changes["views"][0]["changes"] == ("frame",)
        owner.save_project(tmp_path / "edited.msvp")
        owner.title = "New title"
        owner.activate_view(second)
        first.title = "Other"
        second.shapes.add_sphere(tag="test")
        assert owner.project_changes["collection"] == ("title", "active_view")
        assert [v["changes"] for v in owner.project_changes["views"]] == [("title",), ("scene",)]
        owner.remove_view(first)
        assert "membership" in owner.project_changes["collection"]
        assert owner.project_changes["views"][-1] == {"id": first.id, "title": "Reference", "changes": ("removed",)}
        owner.add_view(first)
        assert owner.project_changes["collection"] == ("title", "active_view", "order")


def test_project_roundtrip_mixed_members_and_fresh_identities(tmp_path):
    path = tmp_path / "study.msvp"
    with ExitStack() as stack:
        empty = stack.enter_context(msv.View())
        shape = stack.enter_context(msv.View())
        shape.shapes.add_sphere(tag="site")
        molecule = stack.enter_context(msv.demo["pentalanine"])
        molecule.player.go_to_structure(2)
        empty.title = shape.title = "Trial"
        molecule.title = "Original"
        viewer = stack.enter_context(msv.Viewer(empty, molecule, shape, title="Study"))
        viewer.activate_view(molecule)
        viewer.save_project(path)
        assert not viewer.project_dirty
        with zipfile.ZipFile(path) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            assert manifest["format"] == "molsysviewer.project" and manifest["version"] == 1
            for name, digest in manifest["members"].items():
                assert sha256(archive.read(name)).hexdigest() == digest
            members = json.loads(archive.read("viewer.json"))["views"]
            assert [item["kind"] for item in members] == ["empty", "molecular", "shape-only"]
            assert all(item["snapshot"] == "python" for item in members)
        first, second = _open(stack, path), _open(stack, path)
        assert len({view.id for owner in (viewer, first, second) for view in owner.views}) == 9
        for reopened in (first, second):
            assert reopened.title == "Study"
            assert [view.title for view in reopened.views] == ["Trial", "Original", "Trial"]
            assert reopened.active_view is reopened.views[1] and reopened.active_view.player.index == 2
            assert reopened.views[0].molsys is None and reopened.views[2].molsys is None
            assert reopened.views[2].shapes.get("site") is not None
            assert reopened.active_view.export_state().get("sources") == molecule.export_state().get("sources")
            assert reopened.active_view.molsys is not molecule.molsys
            assert reopened._presentation is None
        first.active_view.player.go_to_structure(1)
        assert first.project_dirty and not second.project_dirty
        first.active_view.save_session(tmp_path / "single.msv")
        assert first.project_dirty
        assert second.active_view.player.index == molecule.player.index == 2


def test_project_tracks_unrepresented_analyses_in_an_inactive_view(tmp_path):
    path = tmp_path / "analyses.msvp"

    def calculate(view, cutoff):
        return view.interactions.hbonds.get_buch_hbonds(
            name="hb", structure_indices="all", distance_threshold=cutoff, pbc=False
        )

    with ExitStack() as stack:
        seed = stack.enter_context(msv.demo["pentalanine"])
        member = stack.enter_context(seed.extract(structure_indices=[0, 8, 3]))
        active = stack.enter_context(msv.View())
        owner = stack.enter_context(msv.Viewer(active, member))
        owner.save_project(path)
        assert not owner.project_dirty
        original = calculate(member, "4 angstroms")
        assert owner.project_dirty
        owner.save_project(path)
        assert not owner.project_dirty

        reopened = _open(stack, path)
        hidden = reopened.views[1]
        assert not reopened.project_dirty
        hidden.interactions.delete_analysis("hb")
        assert reopened.project_dirty
        assert "analyses" in reopened.project_changes["views"][0]["changes"]
        replacement = calculate(hidden, "2.3 angstroms")
        assert replacement.n_interactions != original.n_interactions
        assert reopened.project_dirty
        assert not owner.project_dirty
        reopened.save_project(path)
        assert not reopened.project_dirty
        saved = _open(stack, path)
        assert saved.views[1].interactions.get_analysis("hb").n_interactions == replacement.n_interactions
        assert not saved.project_dirty


def test_project_dirty_survives_stale_movie_and_refused_save(tmp_path):
    path = tmp_path / "movie.msvp"
    camera = {"position": [0, 0, 45], "target": [0, 0, 0], "up": [0, 1, 0]}
    with msv.demo["pentalanine"] as seed, seed.extract(structure_indices=[0, 8, 3]) as view, msv.Viewer(view) as owner:
        view.movie.set_baseline(4000, camera=camera)
        owner.save_project(path)
        before = path.read_bytes()
        assert not owner.project_dirty
        coordinates = view.get_coordinates(selection=[0], structure_indices=0)
        view.partial_coordinates_update(
            coordinates + puw.quantity([1.0, 0.0, 0.0], "angstrom"), selection=[0], structure_indices=0
        )
        assert owner.project_dirty
        with pytest.raises(ValueError, match="Movie molecular binding differs"):
            owner.save_project(path)
        assert "system" in owner.project_changes["views"][0]["changes"]
        assert path.read_bytes() == before
        assert owner.project_dirty
        view.movie.set_baseline(4000, camera=camera)
        owner.save_project(path)
        assert not owner.project_dirty
        view.movie.set_duration(2000)
        assert owner.project_dirty
        view.movie.set_duration(4000)
        assert not owner.project_dirty
        view.movie.clear()
        assert owner.project_dirty


@pytest.mark.parametrize("damage", ["duplicate", "digest", "missing", "path", "active", "version"])
def test_project_rejects_broken_references_before_publication(tmp_path, damage):
    path = tmp_path / "bad.msvp"
    with msv.View() as view, msv.Viewer(view) as owner:
        owner.save_project(path)
        with zipfile.ZipFile(path) as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
        manifest = json.loads(files["manifest.json"])
        member = next(name for name in files if name.startswith("views/"))
        if damage == "digest":
            files[member] += b" "
        elif damage == "missing":
            del files[member]
        elif damage == "path":
            files["../member"] = files.pop(member)
            manifest["members"]["../member"] = manifest["members"].pop(member)
        elif damage == "active":
            layout = json.loads(files["viewer.json"])
            layout["active"] = "absent"
            files["viewer.json"] = json.dumps(layout).encode()
            manifest["members"]["viewer.json"] = sha256(files["viewer.json"]).hexdigest()
        elif damage == "version":
            manifest["version"] = 2
        files["manifest.json"] = json.dumps(manifest).encode()
        with zipfile.ZipFile(path, "w") as archive:
            for name, payload in files.items():
                archive.writestr(name, payload)
            if damage == "duplicate":
                with pytest.warns(UserWarning, match="Duplicate name"):
                    archive.writestr(member, files[member])
        with pytest.raises(SessionFormatError):
            msv.load_project(path)
        assert owner.views == (view,) and view.viewer is owner


@pytest.mark.parametrize(
    "damage", ["provider", "missing_input", "input_type", "title", "boolean_version", "state_version", "movie_version"]
)
def test_project_validates_all_members_before_calling_providers(tmp_path, damage):
    restored = []

    class Codec:
        version = 1

        def dump(self, view):
            return {"label": view.title}

        def restore(self, view, data):
            restored.append(data["label"])

    path = tmp_path / "preflight.msvp"
    msv.addons.register(msv.AddonSpec("project_probe", project_codec=Codec()))
    try:
        with msv.View() as first, msv.View() as last, msv.Viewer(first, last) as owner:
            first.title, last.title = "first", "last"
            if damage == "movie_version":
                last.movie.add_keyframe(0)
            owner.save_project(path)
            with ExitStack() as stack:
                _open(stack, path)
            assert restored == ["first", "last"]
            restored.clear()
            with zipfile.ZipFile(path) as archive:
                files = {name: archive.read(name) for name in archive.namelist()}
            manifest = json.loads(files["manifest.json"])
            key = json.loads(files["viewer.json"])["views"][-1]["id"]
            name = f"addons/{key}/project_probe.json"
            if damage == "title":
                name = "viewer.json"
            elif damage in {"boolean_version", "state_version"}:
                name = f"views/{key}.json"
            elif damage == "movie_version":
                name = f"movies/{key}.json"
            record = json.loads(files[name])
            if damage == "title":
                record["title"] = " "
            elif damage == "boolean_version":
                record["version"] = True
            elif damage == "state_version":
                record["state"]["version"] = float(record["state"]["version"])
            elif damage == "movie_version":
                record["molsysmovie_version"] = True
            elif damage == "input_type":
                record["input"] = []
            elif damage == "missing_input":
                del record["input"]
                msv.addons.unregister("project_probe")
            else:
                record["data"] = []
            files[name] = json.dumps(record).encode()
            manifest["members"][name] = sha256(files[name]).hexdigest()
            files["manifest.json"] = json.dumps(manifest).encode()
            with zipfile.ZipFile(path, "w") as archive:
                for name, payload in files.items():
                    archive.writestr(name, payload)
            with pytest.raises(SessionFormatError), ExitStack() as stack:
                _open(stack, path)
            assert restored == []
            assert owner.views == (first, last)
    finally:
        if msv.addons.contains("project_probe"):
            msv.addons.unregister("project_probe")


def test_project_unavailable_provider_preserves_exact_payload(tmp_path):
    class Codec:
        version = 1

        def dump(self, view):
            return {"label": getattr(self, "label", "Study")}

        def restore(self, view, data):
            view.addons.project_probe.label = data["label"]

    path, resaved = tmp_path / "study.msvp", tmp_path / "resaved.msvp"
    codec = Codec()
    msv.addons.register(msv.AddonSpec("project_probe", project_codec=codec))
    try:
        with ExitStack() as stack:
            original = stack.enter_context(msv.demo["dialanine"])
            original.camera.set_snapshot({"position": [0, 0, 50], "target": [0, 0, 0], "up": [0, 1, 0]})
            with msv.demo["pentalanine"] as source:
                original.set_structure_comparison(
                    source.molsys,
                    structure_index=8,
                    reference_atom_pairs=[(4, 18), (2, 3)],
                    reference_camera={"position": [55, 0, 0], "target": [0, 0, 0], "up": [0, 1, 0]},
                    observation={"provider": "project_probe"},
                )
            expected = original.export_state()["view"]
            owner = stack.enter_context(msv.Viewer(original))
            owner.save_project(path)
            codec.label = "Changed"
            assert owner.project_changes["views"][0]["changes"] == ("providers",)
            codec.label = "Study"
            assert not owner.project_dirty
            assert _open(stack, path).active_view.addons.project_probe.label == "Study"
            codec.version = 2
            with pytest.warns(UserWarning, match="project_probe"):
                incompatible = _open(stack, path)
            assert incompatible.project_warnings
            msv.addons.unregister("project_probe")
            with pytest.warns(UserWarning, match="project_probe"):
                missing = _open(stack, path)
            assert missing.active_view.export_state()["view"] == expected
            missing.save_project(resaved)
            with pytest.warns(UserWarning, match="project_probe"):
                assert _open(stack, resaved).active_view.export_state()["view"] == expected
            with zipfile.ZipFile(path) as before, zipfile.ZipFile(resaved) as after:

                def payload(archive):
                    return archive.read(next(name for name in archive.namelist() if name.startswith("addons/")))

                assert payload(before) == payload(after)
    finally:
        if msv.addons.contains("project_probe"):
            msv.addons.unregister("project_probe")


@pytest.mark.parametrize("failure", ["edit", "membership", "reorder", "write"])
def test_interrupted_project_write_keeps_previous_bytes_and_can_retry(tmp_path, monkeypatch, failure):
    from molsysviewer import project

    path = tmp_path / "study.msvp"
    with msv.View() as A, msv.demo["dialanine"] as B, msv.Viewer(A, B) as owner:
        owner.save_project(path)
        before = path.read_bytes()
        B.title = "Edited"
        write = project._write_session

        def interrupted(view, target, *, state, project_member):
            write(view, target, state=state, project_member=project_member)
            if failure == "edit":
                A.shapes.add_sphere(tag="late")
            elif failure == "membership":
                owner.activate_view(B)
            elif failure == "reorder":
                owner.remove_view(A)
                owner.add_view(A)
            else:
                raise OSError("Failed project write")

        with monkeypatch.context() as patch:
            patch.setattr(project, "_write_session", interrupted)
            with pytest.raises(OSError if failure == "write" else FrontendRequestError):
                owner.save_project(path)
        assert path.read_bytes() == before and owner.project_dirty
        assert list(tmp_path.iterdir()) == [path]
        owner.save_project(path)
        assert not owner.project_dirty and path.read_bytes() != before


@pytest.mark.parametrize(
    "failure, version",
    [
        ("cancel", 2),
        ("timeout", 2),
        ("lost", 2),
        ("hidden-edit", 2),
        ("movie", 2),
        ("analysis", 1),
        ("analysis", 2),
        ("telemetry", 1),
        ("telemetry", 2),
    ],
)
def test_interrupted_live_project_does_not_publish_late_captures(tmp_path, failure, version):
    async def exercise():
        path = tmp_path / "live.msvp"
        with msv.demo["dialanine"] as A, msv.View() as B, msv.Viewer(A, B) as owner:
            if failure in ("analysis", "telemetry"):
                A.interactions.hbonds.get_buch_hbonds(name="hb", distance_threshold="4 angstroms", pbc=False)
            if failure == "movie":
                B.movie.add_visibility_transition("site", False, at_time_ms=0)
            owner.save_project(path)
            before = path.read_bytes()
            if failure != "movie":
                B.title = "Hidden"
            widget = A.widget
            widget._receive_canvas_lifecycle(
                A, {"event": "widget_canvas_lifecycle", "mount_id": "main", "mounted": True}
            )
            widget._collection_mount_id = "main"
            A._ready = True
            A._frontend_capabilities = {"visual_state_capture": [version]}
            task = asyncio.create_task(owner.save_project_async(path, timeout=0.1 if failure == "timeout" else 5.0))
            await asyncio.sleep(0)
            request = next(iter(A._frontend_requests._pending.values()))
            reply = {
                "event": "visual_state_snapshot",
                "request_id": request.request_id,
                "capture_revision": request.revision,
                "canvas_mount_id": "main",
                "ok": True,
                "structure_index": 0,
                "snapshot": {"position": [0, 0, 50], "target": [0, 0, 0], "up": [0, 1, 0]},
            }
            if version == 2:
                reply["capture_version"] = 2
                reply["playback"] = {"fps": 6, "step_size": 1, "mode": "loop", "direction": "forward", "playing": False}
            if failure == "cancel":
                task.cancel()
            elif failure == "lost":
                widget._receive_canvas_lifecycle(
                    A, {"event": "widget_canvas_lifecycle", "mount_id": "main", "mounted": False}
                )
            elif failure == "hidden-edit":
                B.shapes.add_sphere(tag="late")
                A._handle_frontend_event(reply)
            elif failure == "movie":
                B.movie.add_visibility_transition("site", True, at_time_ms=0)
                A._handle_frontend_event(reply)
            elif failure == "analysis":
                A.interactions.delete_analysis("hb")
                A._handle_frontend_event(reply)
            elif failure == "telemetry":
                A._handle_frontend_event(
                    {
                        "event": "camera_snapshot",
                        "canvas_mount_id": "main",
                        "snapshot": {"position": [0, 0, 99], "target": [0, 0, 0], "up": [0, 1, 0]},
                    }
                )
                A._handle_frontend_event(reply)
                await task
                with msv.load_project(path) as reopened:
                    try:
                        assert reopened.active_view.export_state()["view"]["camera"] == reply["snapshot"]
                        assert "hb" in reopened.active_view.molsys.interactions
                    finally:
                        for view in reopened.views:
                            view.close()
                assert not owner.project_dirty
                return
            with pytest.raises((FrontendRequestError, asyncio.CancelledError)):
                await task
            A._handle_frontend_event(reply)
            assert path.read_bytes() == before and owner.project_dirty
            assert not A._frontend_requests._pending
            assert list(tmp_path.iterdir()) == [path]
            owner.save_project(path)
            assert not owner.project_dirty

    asyncio.run(exercise())
