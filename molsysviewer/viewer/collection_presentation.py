"""Notebook collection bindings. Each member retains its own View transport."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import uuid4
from weakref import ref

import anywidget
import traitlets as T

from ..widget import _WIDGET_BOOTSTRAP_ESM, MolSysViewerWidget
from .collection import _MEMBERSHIP_LOCK
from .frontend_requests import FrontendRequest, FrontendRequestError, FrontendRequests

if TYPE_CHECKING:
    from .core import View
    from .project_review import ProjectReview


def _scene_stamp(view):
    return (
        view._molecular_projection_revision,
        view.history._edit_revision,
        view.player.index,
        view._camera_projection_revision,
    )


@dataclass
class _Activation:
    request: FrontendRequest
    view: View
    stamp: tuple[int, int, int, int]
    mount: str | None = None
    drawn: bool = False
    timer: object = None
    transfer: tuple | None = None
    source_generation: int | None = None
    created_at: int | None = None


@dataclass
class _Client:
    visible: tuple[int, str] | None = None
    candidate: tuple[int, str, str] | None = None
    pinned: dict[str, str] = field(default_factory=dict)
    review: ProjectReview | None = None

    def cancel_review(self):
        if self.review is not None:
            self.review.cancel()
            self.review = None


class CollectionPresentation(anywidget.AnyWidget):
    _esm = _WIDGET_BOOTSTRAP_ESM
    runtime_entrypoint = T.Unicode("collectionSurface").tag(sync=True)
    runtime_bundle_digest = T.Unicode(MolSysViewerWidget._viewer_js_digest).tag(sync=True)
    collection_id = T.Unicode().tag(sync=True)
    viewport_height = T.Unicode().tag(sync=True)
    state = T.Dict().tag(sync=True)
    project_status = T.Dict().tag(sync=True)

    def __init__(self, owner, active_output):
        super().__init__(collection_id=uuid4().hex)
        self._collection = ref(owner, lambda _: self.close())
        self._retained = None
        self._clients = {}
        self._cell_events = None
        self._pending = None
        self._active_id = None
        self._generation = 0
        self.requested = False
        self.requests = FrontendRequests(capacity=1, abandon=self._abandon)
        layout = owner.active_view._display_settings.layout
        self.layout.width = layout.width or "100%"
        self.viewport_height = layout.height or ""
        self._publish(active_output)
        self.on_msg(self._route)

    @property
    def _owner(self):
        collection = getattr(self, "_collection", None)
        return collection() if collection is not None else None

    @property
    def has_renderer(self):
        return any(client.visible is not None for client in self._clients.values())

    @property
    def has_clients(self):
        return bool(self._clients)

    def show(self, *, force):
        if self.requested and not force:
            return None
        self._publish()
        self._retained = self._owner
        self.requested = True
        return self

    def _record(self, view, output=None):
        if output is None:
            output = self._owner._display_for(view)
        return {"id": view.id, "model_id": output.model_id}

    def _publish(self, active_output=None):
        view = self._owner.active_view
        if self._active_id != view.id:
            self._generation += 1
            self._active_id = view.id
        self.state = {
            "title": self._owner.title,
            "revision": self._owner._membership_revision,
            "tabs": [{"id": member.id, "title": member.title} for member in self._owner.views],
            "active": self._record(view, active_output),
            "generation": self._generation,
        }
        self._owner._project_edited()

    def _after_cell(self, result):
        # A provider or an analysis can be edited by Python without a View
        # history event. Check saved collections once the cell has settled.
        owner = self._owner
        if owner is not None and owner._project_checkpoint is not None:
            owner._project_edited()

    def _detach_cell_events(self):
        if self._cell_events is not None:
            self._cell_events.unregister("post_run_cell", self._after_cell)
            self._cell_events = None

    def _invalidate_reviews(self):
        for client, binding in self._clients.items():
            if binding.review is not None:
                ticket = binding.review.ticket
                binding.cancel_review()
                self._send_to_client(
                    client,
                    "close_failed",
                    ticket=ticket,
                    message="The project changed. Review it again before closing.",
                )

    def publish_membership(self):
        self._invalidate_reviews()
        if self._pending and (
            (self._pending.transfer is None and self._pending.view not in self._owner.views)
            or self._owner.active_view.id != self._active_id
        ):
            self.requests.cancel(self._pending.request)
        if self.requested or self.has_clients:
            self._publish()

    def activate(self, view, *, timeout=30.0, client=None, transfer=None, created=False):
        if client is None:
            client = next((key for key, value in self._clients.items() if value.visible is not None), None)
        if client is None or client not in self._clients or self._clients[client].visible is None:
            raise FrontendRequestError(reason="no_live_renderer")
        self._invalidate_reviews()
        record = self._record(view)
        stamp = _scene_stamp(view)
        if self._pending is not None:
            self.requests.cancel(self._pending.request)
        request = self.requests.begin(
            endpoint_id=client, reply_event="collection_presented", revision=uuid4().hex, timeout=timeout
        )
        pending = self._pending = _Activation(request, view, stamp, transfer=transfer)
        if created:
            pending.created_at = self._owner._membership_revision
        if transfer is not None and transfer[0]._presentation is not None:
            pending.source_generation = transfer[0]._presentation._generation
        try:
            pending.timer = view.widget._schedule_callback(timeout, self.requests.expire)
            self._send_to_client(client, "prepare", ticket=request.request_id, **record)
        except BaseException:
            self.requests.cancel(request)
            raise
        return request

    def _abandon(self, request):
        with _MEMBERSHIP_LOCK:
            if self._pending is not None and self._pending.request is request:
                self._finish_pending()
                self._send_to_client(request.endpoint_id, "abort", ticket=request.request_id)

    def _finish_pending(self):
        pending, self._pending = self._pending, None
        if pending.timer is not None:
            pending.timer.cancel()
        if pending.created_at is not None and not pending.drawn and pending.view.viewer is None:
            pending.view.close()
        return pending

    def _reply(self, pending, *, ok):
        request = pending.request
        self.requests.receive(
            {
                "request_id": request.request_id,
                "capture_revision": request.revision,
                "event": request.reply_event,
                "ok": ok,
            },
            endpoint_id=request.endpoint_id,
        )

    def _send_to_client(self, client, kind, **fields):
        self.send({"type": kind, "collection_id": self.collection_id, "client_id": client, **fields})

    def _close_action(self, client, view, content):
        from .project_review import ProjectReview, notebook_destination

        binding = self._clients[client]
        owner = self._owner
        action = content["action"]
        scope = content.get("scope")
        ticket = content["ticket"]
        review = binding.review

        def failed(message):
            self._send_to_client(client, "close_failed", ticket=ticket, message=message)

        if action == "review_close" and scope in ("tab", "project"):
            binding.cancel_review()
            try:
                review = ProjectReview(owner, scope=scope, target=view.id, mount=binding.visible, ticket=ticket)
                review.directory = Path.cwd()
            except Exception:
                failed("Could not check the project. Finish pending edits and try again.")
                return
            binding.review = review
            self.project_status = review.changes
            self._send_to_client(
                client,
                "close_review",
                ticket=ticket,
                review=review.token,
                lines=review.lines,
                omissions=review.omissions,
                blocked=review.blocked,
            )
            return
        if review is None or review.ticket != ticket or review.mount != binding.visible or review.target != view.id:
            failed("This close request has expired. Review the project again.")
            return
        if action == "cancel_close":
            binding.cancel_review()
            return
        if scope != review.scope or content.get("review") != review.token or review.saving:
            return

        def complete(error):
            if binding.review is not review:
                return
            binding.cancel_review()
            if error is not None:
                if isinstance(error, FileExistsError):
                    failed("File already exists. Choose a new project name.")
                else:
                    failed("Could not save the project. Check the file name, current scene and renderer, then retry.")
                return
            if scope == "project":
                owner.close()
            else:
                owner.remove_view(view)

        try:
            review.validate(owner)
        except Exception:
            binding.cancel_review()
            failed("The project changed. Review it again before closing.")
            return
        if content.get("decision") == "discard":
            complete(None)
        elif content.get("decision") == "save":
            try:
                path = notebook_destination(content.get("filename"))
                if path.parent != review.directory:
                    raise ValueError("The kernel directory changed. Review the project again.")
            except ValueError as error:
                binding.cancel_review()
                failed(f"Could not save the project. {error}")
                return
            except OSError:
                binding.cancel_review()
                failed("Could not save the project. The kernel directory is unavailable.")
                return
            try:
                review.save(owner, path, complete)
            except Exception as error:
                complete(error)

    def _edit_tab(self, client, target, content):
        """Apply a notebook action only to the collection revision the user saw."""
        owner = self._owner
        revision = content.get("revision")
        if type(revision) is not int or revision != owner._membership_revision or self._pending is not None:
            self._send_to_client(client, "edit_failed")
            return
        view = next((member for member in owner.views if member.id == target), None)
        if view is None or view.closed:
            return
        action = content.get("action")
        if action == "rename":
            view.title = content.get("title")
        elif action in ("left", "right"):
            owner._shift_view(view, -1 if action == "left" else 1)
        elif action in ("review_close", "cancel_close", "close"):
            self._close_action(client, view, content)
        elif action in ("new", "duplicate") and view is owner.active_view:
            # Keep the new object private until its first successful draw. A
            # failed or superseded request must leave no tab or widget behind.
            if action == "duplicate" and view.molsys is None:
                self._send_to_client(client, "empty_view")
                return
            created = view.extract() if action == "duplicate" else owner._empty_view()
            try:
                if action == "duplicate":
                    created.title = f"{view.title} copy"
                self.activate(created, client=client, created=True)
            except BaseException:
                if not created.closed:
                    created.close()
                raise

    def _route(self, widget, content, buffers):
        if not isinstance(content, dict):
            return
        with _MEMBERSHIP_LOCK:
            if self._owner is None or self._owner.closed:
                return
            if content.get("event") == "request_widget_runtime_source":
                self.send({"op": "widget_runtime_source", "source": MolSysViewerWidget._viewer_js_source})
                return
            if content.get("collection_id") != self.collection_id:
                return
            client = content.get("client_id")
            if not isinstance(client, str) or not client or len(client) > 120:
                return
            kind = content.get("type")
            if kind == "mounting":
                if not self._clients:
                    from IPython import get_ipython

                    shell = get_ipython()
                    if getattr(shell, "kernel", None) is not None:
                        self._cell_events = shell.events
                        self._cell_events.register("post_run_cell", self._after_cell)
                self._clients.setdefault(client, _Client())
                self._retained = self._owner
                self.requested = True
                self._owner._project_edited()
                return
            if client not in self._clients:
                return
            if kind == "unmounted":
                self._clients.pop(client).cancel_review()
                self.requests.cancel_endpoint(client)
                self.requested = bool(self._clients)
                if not self.requested:
                    self._detach_cell_events()
                    self._retained = None
                return

            pending = self._pending
            binding = self._clients[client]
            if kind == "pinned":
                pins = content.get("windows")
                if isinstance(pins, dict) and all(
                    mode in ("canvas", "panel") and isinstance(target, str) for mode, target in pins.items()
                ):
                    binding.pinned = pins.copy()
                return
            ticket = content.get("ticket")
            if not isinstance(ticket, str) or not ticket or len(ticket) > 120:
                return
            target = content.get("view_id")
            mount = content.get("mount_id")
            if not isinstance(mount, str) or not mount or len(mount) > 120:
                return
            generation = content.get("generation")
            if type(generation) is not int or generation != self._generation:
                return
            explicit = (
                pending is not None
                and pending.request.endpoint_id == client
                and ticket == pending.request.request_id
                and target == pending.view.id
            )
            if kind == "edit_tab":
                if binding.visible != (self._generation, mount):
                    return
                try:
                    self._edit_tab(client, target, content)
                except (ValueError, RuntimeError, TypeError):
                    self._send_to_client(client, "edit_failed")
            elif kind == "select":
                if binding.visible != (self._generation, mount):
                    return
                view = next((member for member in self._owner.views if member.id == target), None)
                if view is not None and not view.closed:
                    try:
                        self.activate(view, client=client)
                    except RuntimeError:
                        self._send_to_client(client, "failed")
            elif kind == "bind":
                if explicit and pending.mount is None:
                    pending.mount = mount
                    self._request_draw(pending.view, client, ticket, mount, pending.stamp[2])
                elif target == self._active_id and not explicit:
                    binding.candidate = self._generation, mount, ticket
                    self._request_draw(
                        self._owner.active_view, client, ticket, mount, _scene_stamp(self._owner.active_view)[2]
                    )
            elif kind == "mounted":
                if target != self._active_id:
                    return
                if binding.visible != (self._generation, mount) and (
                    (explicit and pending.drawn and pending.mount == mount)
                    or binding.candidate == (self._generation, mount, ticket)
                ):
                    binding.cancel_review()
                if explicit and pending.drawn and pending.mount == mount:
                    binding.visible = self._generation, mount
                    binding.candidate = None
                    pending.view.widget._collection_mount_id = mount
                    self._reply(self._finish_pending(), ok=True)
                elif binding.candidate == (self._generation, mount, ticket):
                    binding.visible = self._generation, mount
                    binding.candidate = None
                    widget = self._owner.active_view.widget
                    if widget._collection_mount_id is None:
                        widget._collection_mount_id = mount
            elif explicit and (pending.mount == mount or (kind == "failed" and pending.mount is None)):
                if kind == "drawn" and not pending.drawn:
                    self._complete_draw(pending, content)
                elif kind == "failed":
                    self._reply(self._finish_pending(), ok=False)

    def _request_draw(self, view, client, ticket, mount, frame):
        # Rebuild a new mount from the last canonical camera. Re-acknowledging
        # a visible canvas must leave its interactive viewpoint untouched.
        camera = view._last_camera_snapshot if view.widget._collection_mount_id != mount else None
        view._send_widget_message(
            view._runtime_router.collection_draw(
                collection_id=self.collection_id,
                client_id=client,
                generation=self._generation,
                ticket=ticket,
                mount=mount,
                scene={
                    "structure_index": frame,
                    "n_atoms": view.molsys.get_n_atoms() if view.molsys is not None else 0,
                    "camera": camera,
                },
            )
        )

    def _complete_draw(self, pending, content):
        self.requests.expire()
        if self._pending is not pending:
            return
        if (
            pending.view.closed
            or (pending.transfer is None and pending.created_at is None and pending.view not in self._owner.views)
            or _scene_stamp(pending.view) != pending.stamp
            or content.get("structure_index") != pending.stamp[2]
        ):
            self.requests.cancel(pending.request)
            return
        if pending.created_at is not None:
            if pending.created_at != self._owner._membership_revision or pending.view.viewer is not None:
                self.requests.cancel(pending.request)
                return
            self._owner._append_view(pending.view)
        elif pending.transfer is not None:
            source, position = pending.transfer
            if pending.source_generation != getattr(source._presentation, "_generation", None):
                self.requests.cancel(pending.request)
                return
            try:
                source._transfer(pending.view, self._owner, position=position, select=True, prepared=self)
            except (ValueError, RuntimeError):
                self.requests.cancel(pending.request)
                return
        pending.drawn = True
        self._owner._active_view = pending.view
        if pending.transfer is None:
            self._owner._membership_revision += 1
            self._publish()
        self._send_to_client(
            pending.request.endpoint_id, "commit", ticket=pending.request.request_id, generation=self._generation
        )

    def close(self):
        if getattr(self, "_collection", None) is None:
            return
        try:
            self._detach_cell_events()
            for client, binding in tuple(self._clients.items()):
                binding.cancel_review()
                self._send_to_client(client, "collection_closed")
            self.requests.close()
            self._clients.clear()
            self.requested = False
            super().close()
            self.layout.close()
        finally:
            self._collection = None
            self._retained = None
