"""Opening a session prepares detached science before replacing an owner."""

import asyncio
import gc
import json
import threading
import weakref
import zipfile

import molsysmt as msm
import numpy as np
import pytest
from molsysviewer._private.exceptions import ArgumentError

import molsysviewer as msv


@pytest.fixture
def session(tmp_path):
    path = tmp_path / "review.msv"
    with msv.demo["pentalanine"] as original:
        system = msm.extract(original.molsys, structure_indices=[0, 8, 3], to_form="molsysmt.MolSys")
        msm.set(system, box=None, time=None)
        with msv.new_view(system, selection=[6, 2, 4, 1]) as source:
            source.annotations.add("source", atom_indices=[2], tag="site")
            source.title = "Ordered subset"
            source.player.go_to_structure(2)
            source.save_session(path)
    return path


def coordinates(view):
    return msv.pyunitwizard.get_value(view.get_coordinates(), to_unit="nm").copy()


@pytest.mark.parametrize("reuse", [False, True])
def test_async_session_uses_owner_and_matches_sync_without_inventing_axes(session, reuse):
    async def run():
        owner = threading.get_ident()
        reports = []

        def record(report):
            assert threading.get_ident() == owner
            reports.append(report.pop("stage"))

        with msv.demo["dialanine"] as previous, msv.load_session(session) as reference:
            view = await msv.load_session_async(session, view=previous if reuse else None, on_progress=record)
            with view:
                assert (view is previous) == reuse
                assert view.title == "Ordered subset" and view.annotations.tags() == ["site"]
                assert view.molsys.structures.box is None and view.molsys.structures.time is None
                assert view.player.index == 2
                assert view.load_blocks == reference.load_blocks
                np.testing.assert_array_equal(coordinates(view), coordinates(reference))
                assert view._opening is None
                assert reports == [
                    "queued",
                    "reading_manifest",
                    "extracting_system",
                    "reading_system",
                    "checking_session",
                    "reading_sources",
                    "checking_identity",
                    "checking_scene",
                ]

    asyncio.run(run())


@pytest.mark.parametrize("stage", ["queued", "reading_system", "checking_scene"])
def test_async_cancel_even_after_worker_completion_preserves_live_handles(session, stage):
    async def run():
        with msv.demo["dialanine"] as view:
            annotation = view.annotations.add("keep", atom_indices=[1], tag="keep")
            before = view.export_state()
            owner = view.molsys

            def report(progress):
                if progress["stage"] == stage:
                    task.cancel()

            task = asyncio.create_task(msv.load_session_async(session, view=view, on_progress=report))
            with pytest.raises(asyncio.CancelledError):
                await task
            assert view.molsys is owner and view.export_state() == before
            assert view._opening is None and view.history.can_undo()
            annotation.hide()
            assert await msv.load_session_async(session, view=view) is view

    asyncio.run(run())


def test_session_failure_or_live_change_keeps_prior_view(session, tmp_path):
    invalid = tmp_path / "invalid.msv"
    with zipfile.ZipFile(session) as source, zipfile.ZipFile(invalid, "w") as broken:
        for name in source.namelist():
            data = source.read(name)
            if name == "state.json":
                state = json.loads(data)
                state["sources"]["binding"]["fingerprint"] = "sha256:" + "0" * 64
                data = json.dumps(state)
            broken.writestr(name, data)

    async def run():
        with msv.demo["dialanine"] as view:
            previous = view.molsys
            with pytest.raises(ValueError, match="source maps"):
                await msv.load_session_async(invalid, view=view)
            assert view.molsys is previous and view._opening is None

            def edit(progress):
                if progress["stage"] == "checking_identity":
                    view.annotations.add("new", atom_indices=[0], tag="new")

            with pytest.raises(asyncio.CancelledError, match="changed"):
                await msv.load_session_async(session, view=view, on_progress=edit)
            assert view.molsys is previous and view.annotations.tags() == ["new"]

    asyncio.run(run())


def test_progress_digestion_and_observer_failure_precede_commit(session):
    async def run():
        with msv.demo["dialanine"] as view:
            before = view.export_state()
            with pytest.raises(ArgumentError):
                await msv.load_session_async(session, view=view, on_progress=42)
            with pytest.raises(ArgumentError):
                await msv.load_session_async(session, view="wrong")

            def reject(report):
                if report["stage"] == "reading_system":
                    raise LookupError("observer")

            with pytest.raises(LookupError, match="observer"):
                await msv.load_session_async(session, view=view, on_progress=reject)
            assert view.export_state() == before and view._opening is None

    asyncio.run(run())


def test_foreign_event_loop_cannot_replace_an_attached_view(session):
    async def run():
        with msv.demo["dialanine"] as view:
            previous = view.molsys
            assert view.widget is not None
            with pytest.raises(RuntimeError, match="owner thread"):
                await asyncio.to_thread(asyncio.run, msv.load_session_async(session, view=view))
            assert view.molsys is previous and view._opening is None

    asyncio.run(run())


def test_studio_restoration_releases_preparation_and_only_replies_to_the_owner_mount(session):
    async def run():
        with msv.View() as view:
            messages = []
            for mount in ("first", "second"):
                view.widget._receive_canvas_lifecycle(
                    view, {"event": "widget_canvas_lifecycle", "mount_id": mount, "mounted": True}
                )
            pending = studio(
                view,
                messages,
                action="restore_work_file",
                path=str(session),
                file_kind="session",
                confirmed=True,
                request_id="reopen",
                canvas_mount_id="first",
            )
            job = weakref.ref(view._opening)
            view.widget._receive_canvas_lifecycle(
                view, {"event": "widget_canvas_lifecycle", "mount_id": "second", "mounted": False}
            )
            await asyncio.wait_for(asyncio.wrap_future(pending), 15)
            assert view.title == "Ordered subset" and view._opening is None
            assert job() is None
            replies = [m for m, _ in messages if m["op"] in ("studio_action_result", "opening_progress")]
            assert replies[-1]["ok"] and all(m["canvas_mount_id"] == "first" for m in replies)

    asyncio.run(run())


def test_retired_opening_is_released_without_cyclic_collection(session):
    from molsysviewer.viewer._opening import OpeningCancelled

    async def run():
        with msv.View() as view:
            operations = []

            def close_while_queued(record):
                if record["stage"] == "queued":
                    operations.append(weakref.ref(view._opening))
                    view.close()

            with pytest.raises(asyncio.CancelledError) as cancelled:
                await msv.load_session_async(session, view=view, on_progress=close_while_queued)
            await asyncio.sleep(0)
            assert isinstance(cancelled.value.__cause__, OpeningCancelled)
            assert view.closed and view._opening is None
            [operation] = operations
            assert operation() is None

    enabled = gc.isenabled()
    gc.disable()
    try:
        asyncio.run(run())
    finally:
        if enabled:
            gc.enable()


@pytest.mark.parametrize("replacement", ["session", "load", "close"])
def test_late_finished_reader_never_replaces_new_owner(session, tmp_path, replacement):
    second = tmp_path / "other.msv"
    with msv.demo["dialanine"] as other:
        other.title = "Latest"
        other.save_session(second)

    async def run():
        with msv.View() as view:
            started = asyncio.Event()
            reports = []

            def record(report):
                reports.append(report["stage"])
                if report["stage"] == "reading_system":
                    started.set()

            first = asyncio.create_task(msv.load_session_async(session, view=view, on_progress=record))
            await asyncio.wait_for(started.wait(), 15)
            worker = view._opening.worker
            if replacement == "session":
                assert await msv.load_session_async(second, view=view) is view
            elif replacement == "load":
                view.load(msv.demo._source("dialanine"), mode="replace")
            else:
                view.close()
            with pytest.raises(asyncio.CancelledError):
                await first
            await asyncio.wait_for(asyncio.gather(asyncio.wrap_future(worker), return_exceptions=True), 15)
            assert view._opening is None
            if replacement == "close":
                assert view.closed
            else:
                assert view.molsys.get_n_atoms() == 22
                assert view.annotations.tags() == []
                if replacement == "session":
                    assert view.title == "Latest"

    asyncio.run(run())


def studio(view, messages, **details):
    from molsysviewer.viewer.panel_actions import dispatch_panel_action

    main = threading.get_ident()

    def observe(message, buffers=None):
        assert threading.get_ident() == main
        messages.append((message, buffers))

    view.widget.send = observe
    view._ready = True
    return dispatch_panel_action(view, {"event": "interaction_context_action", **details})


@pytest.mark.parametrize("typed", [False, True])
def test_studio_supersedes_session_with_independent_sources_before_transport(session, monkeypatch, typed):
    from molsysviewer.viewer._opening import OpeningCancelled

    monkeypatch.setenv("MOLSYSVIEWER_EXPERIMENTAL_TYPED_TOPOLOGY", str(int(typed)))

    async def run():
        with msv.demo["dialanine"] as view:
            messages = []
            view._frontend_capabilities = {
                "binary_structure_data": [1],
                "binary_topology": [2],
                "max_buffer_bytes": 2**20,
            }
            opening = studio(
                view,
                messages,
                action="restore_work_file",
                path=str(session),
                file_kind="session",
                confirmed=True,
                request_id="first",
            )
            worker = view._opening.worker
            assert not opening.done()
            next_open = studio(
                view,
                messages,
                action="load_systems",
                mode="replace",
                request_id="next",
                molecular_system=[{"demo": "dialanine"}, {"demo": "pentalanine"}],
                multiple=True,
                labels=["D", "P"],
                selection=[[1, 3], [2, 5, 9]],
                structure_indices=[0],
            )
            with pytest.raises(OpeningCancelled):
                opening.result()
            await asyncio.wait_for(asyncio.wrap_future(next_open), 15)
            await asyncio.wait_for(asyncio.gather(asyncio.wrap_future(worker), return_exceptions=True), 15)
            assert view.molsys.get_n_atoms() == 5
            assert [r["label"] for r in view.load_blocks] == ["D", "P"]
            assert view.load_blocks[1]["atom_map"]["runs"] == [[2, 2, 1], [5, 3, 1], [9, 4, 1]]
            [(begin, buffers)] = [(m, b) for m, b in messages if m["op"] == "structure_data_begin"]
            assert bool(buffers) == typed
            assert begin["metadata"]["n_atoms"] == 5
            if typed:
                assert begin["metadata"]["topology"]["version"] == 2
            [retired] = [m for m, _ in messages if m["op"] == "studio_action_result"]
            assert retired["request_id"] == "first" and retired["cancelled"] and not retired["ok"]
            assert not any(m["op"] == "backend_error_occurred" for m, _ in messages)
            assert view._opening is None

    asyncio.run(run())


@pytest.mark.parametrize("retire", ["cancel", "popup", "unmount", "connector"])
def test_studio_cancellation_is_owned_and_cannot_commit_after_retirement(retire):
    from molsysviewer.viewer._opening import OpeningCancelled

    async def run():
        with msv.demo["dialanine"] as view:
            previous = view.molsys
            messages = []
            view._endpoint_transfers.register("panel", "panel")
            view._endpoint_transfers.register("other", "panel")
            owner = {"_studio_owner_endpoint_id": "panel"}
            if retire == "unmount":
                view.widget._receive_canvas_lifecycle(
                    view, {"event": "widget_canvas_lifecycle", "mount_id": "a", "mounted": True}
                )
                owner = {"canvas_mount_id": "a"}
            future = studio(
                view,
                messages,
                action="load_systems",
                mode="replace",
                request_id="one",
                molecular_system={"demo": "pentalanine"},
                **owner,
            )
            worker = view._opening.worker
            studio(view, messages, action="cancel_opening", request_id="one", _studio_owner_endpoint_id="other")
            studio(view, messages, action="cancel_opening", request_id="old", **owner)
            assert not future.done()
            if retire == "cancel":
                studio(view, messages, action="cancel_opening", request_id="one", **owner)
            elif retire == "unmount":
                view.widget._receive_canvas_lifecycle(
                    view, {"event": "widget_canvas_lifecycle", "mount_id": "a", "mounted": False}
                )
            elif retire == "connector":
                view.widget.close()
            else:
                view._handle_frontend_event({"event": "popup_endpoint_closed", "popup_endpoint_id": "panel"})
            with pytest.raises(OpeningCancelled):
                future.result(timeout=1)
            await asyncio.wait_for(asyncio.gather(asyncio.wrap_future(worker), return_exceptions=True), 15)
            assert view.molsys is previous and view._opening is None
            assert not any(m["op"] in {"structure_data_begin", "load_molsys_payload", "clear_all"} for m, _ in messages)
            if retire not in ("unmount", "connector"):
                [reply] = [m for m, _ in messages if m["op"] == "system_load_result"]
                assert reply["target_endpoint_id"] == "panel" and reply["cancelled"] and not reply["ok"]

    asyncio.run(run())


def test_studio_failed_read_can_retry_on_the_same_empty_view(tmp_path):
    async def run():
        with msv.View() as view:
            messages = []
            first = studio(
                view,
                messages,
                action="load_systems",
                request_id="bad",
                mode="add",
                molecular_system=str(tmp_path / "absent.h5msm"),
            )
            with pytest.raises(Exception):
                await asyncio.wait_for(asyncio.wrap_future(first), 15)
            assert view.molsys is None and view._opening is None
            assert [m["ok"] for m, _ in messages if m["op"] == "system_load_result"] == [False]
            next_open = studio(
                view,
                messages,
                action="load_systems",
                request_id="good",
                mode="add",
                molecular_system={"demo": "dialanine"},
            )
            await asyncio.wait_for(asyncio.wrap_future(next_open), 15)
            assert view.molsys.get_n_atoms() == 22
            assert [m["ok"] for m, _ in messages if m["op"] == "system_load_result"] == [False, True]

    asyncio.run(run())
