"""Stage independent molecular input without lending a View to a worker."""

from __future__ import annotations

import inspect
from concurrent.futures import Future, ThreadPoolExecutor
from functools import partial
from threading import Event
from weakref import ref

from .frontend_requests import FrontendRequestError
from .visual_capture import _analysis_keys

# One new request can pass a retiring native read. Never allocate one thread
# per click or queue work for every frame of a trajectory.
_READERS = ThreadPoolExecutor(max_workers=2, thread_name_prefix="molsysviewer-open")


class OpeningCancelled(FrontendRequestError):
    def __init__(self, message="Opening cancelled."):
        super().__init__(message, reason="opening_cancelled")


def _stamp(view):
    return (
        view._molecular_projection_revision,
        view.history._edit_revision,
        view.movie._studio_revision,
        view._trajectory_comparison_revision,
        view._box_definition_revision,
        view._camera_projection_revision,
        view.title,
        view.player.index,
        _analysis_keys(view),
    )


def _checkpoint(job_ref, stopped, stage):
    if stopped.is_set() or (job := job_ref()) is None:
        raise OpeningCancelled()
    if stage is not None:
        job.post(partial(job.report, stage))


def _deliver(job_ref, worker):
    job = job_ref()
    if job is not None and not job.stopped.is_set():
        job.post(partial(job.receive, worker))


class Opening:
    """Single current intention per View, shared by Python and Studio.

    The worker only receives detached input and a cooperative checkpoint.
    Progress, preflight and installation belong to the requesting host loop.
    A native read may finish late. Its result has no route to the View once
    the job retires, even when the same source and request ID are reused.
    """

    def __init__(self, view, prepare, *, post, progress, key=None, host=None):
        if view.closed or view._system_edits._blocked():
            raise FrontendRequestError(reason="view_closed" if view.closed else "system_edit_pending")
        self.view = view
        self.key = key
        self.post = post
        self.progress = progress
        self.stamp = _stamp(view)
        self.stopped = Event()
        self.ready = Future()
        self.worker = None
        self.host = host
        view._cancel_opening("A newer opening replaced this request.")
        view._opening = self
        try:
            # Closing a connector can discard the delivery callback before
            # it runs. Register the pending delivery from the start of I/O.
            if host is not None:
                with host._callbacks_lock:
                    if host._callbacks_closed:
                        raise FrontendRequestError(reason="endpoint_closed")
                    host._scheduled_callbacks.add(self)
            self.report("queued")
            if not self.stopped.is_set():
                self.worker = _READERS.submit(prepare, partial(_checkpoint, ref(self), self.stopped))
                self.worker.add_done_callback(partial(_deliver, ref(self)))
        except BaseException:
            self.retire()
            raise

    def report(self, stage):
        if self.stopped.is_set() or self.ready.done() or self.progress is None:
            return
        try:
            result = self.progress({"stage": stage})
            if inspect.isawaitable(result):
                if inspect.iscoroutine(result):
                    result.close()
                raise ValueError("Opening on_progress must be synchronous.")
        except BaseException as error:
            self.cancel(error)

    def receive(self, worker):
        if self.stopped.is_set() or self.ready.done():
            return
        try:
            prepared = worker.result()
        except BaseException as error:
            self.ready.set_exception(error)
        else:
            self.report("checking_scene")
            if not self.stopped.is_set():
                self.ready.set_result(prepared)

    def retire(self):
        self.stopped.set()
        if (host := self.host) is not None:
            with host._callbacks_lock:
                host._scheduled_callbacks.discard(self)
                self.host = None
        if self.view._opening is self:
            self.view._opening = None
        if self.worker is not None:
            self.worker.cancel()
            self.worker = None

    def cancel(self, error=None):
        self.retire()
        if not self.ready.done():
            self.ready.set_exception(OpeningCancelled() if error is None else error)

    def apply(self, install):
        """Recheck ownership under the molecular writer lock before mutation."""
        try:
            prepared = self.ready.result()
            with self.view._system_edits._locked():
                if self.view._opening is not self or self.view.closed:
                    raise OpeningCancelled()
                if self.view._system_edits._blocked() or self.stamp != _stamp(self.view):
                    raise OpeningCancelled("The view changed while opening. Your changes were kept.")
                self.retire()
                return install(self.view, prepared)
        finally:
            self.retire()


def _studio_key(view, content):
    host = f"widget-host:{view._binary_session_id}"
    owner = content.get("_studio_owner_endpoint_id", "primary")
    if owner in ("primary", host):
        owner = "primary"
    elif not isinstance(owner, str) or owner not in view._endpoint_transfers.modes:
        raise FrontendRequestError(reason="endpoint_closed")
    mount = content.get("canvas_mount_id")
    if mount is not None and (
        not isinstance(mount, str) or mount not in getattr(view._widget, "_canvas_mount_ids", ())
    ):
        raise FrontendRequestError(reason="endpoint_closed")
    return owner, content["request_id"], mount


def cancel_studio_opening(view, content):
    if not isinstance(content.get("request_id"), str) or not content["request_id"].strip():
        raise ValueError("Opening cancellation requires a request identifier.")
    key = _studio_key(view, content)
    job = view._opening
    if job is not None and job.key == key:
        job.cancel(OpeningCancelled())


def studio_opening(view, content, prepare, install):
    """Use the live connector loop. Plain offline dispatch stays synchronous."""
    connector = view._widget
    post = getattr(connector, "_post_to_owner", None)
    if not view._ready or post is None:
        return None
    callbacks = getattr(connector, "_owner_callbacks", None)
    host = callbacks if callbacks is not None else connector
    if host._callbacks_closed:
        raise FrontendRequestError(reason="endpoint_closed")
    if callbacks is not None and callbacks._running_owner() is None:
        return None
    key = _studio_key(view, content)
    if view._opening is not None and view._opening.key == key:
        raise ValueError("This opening request is already pending.")
    owner, request_id, mount = key
    target = content.get("_studio_owner_endpoint_id")
    if owner == "primary" and view._runtime_router is not None:
        target = view._runtime_router.widget_host_endpoint

    def report(record):
        view._transmit_widget_message(
            {
                "op": "opening_progress",
                "action": content["action"],
                "request_id": request_id,
                **({"target_endpoint_id": target} if target else {}),
                **({"canvas_mount_id": mount} if mount else {}),
                **record,
            }
        )

    job = Opening(view, prepare, post=post, progress=report, key=key, host=host)
    result = Future()

    def finish(preparation):
        nonlocal job
        # Future retains its callbacks after completion. Drop the callback's
        # reference to the job (and the full detached system) immediately.
        operation, job = job, None
        if (error := preparation.exception()) is not None:
            operation.retire()
            result.set_exception(error)
            return
        try:
            operation.apply(install)
        except BaseException as error:
            result.set_exception(error)
        else:
            result.set_result(None)

    job.ready.add_done_callback(finish)
    return result
