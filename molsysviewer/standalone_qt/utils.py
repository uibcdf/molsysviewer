from __future__ import annotations

import importlib
import json
import logging
import math
import os
import sys
import time
from pathlib import Path
from typing import Any, Sequence
from urllib.parse import parse_qs, urlparse

from .._private.smonitor_emit import emit_suppressed_exception
from ..demo import demo
from ..runtime_contract import (
    ACTION_CATEGORIES,
    DATA_PLANE_ACTIONS,
    QT_TEST_ACTIONS,
    QT_TRANSPORT_ACTIONS,
    RAW_ACTIONS,
)
from ..standalone import _resolve_view
from .geometry import _capture_geometry
from .status import _StatusMessage

logger = logging.getLogger(__name__)

QT_IMPORT_ERROR = (
    "PySide6 with Qt WebEngine is required for the standalone Qt host. "
    "Install the matching Qt stack, for example:\n"
    "  conda install -c conda-forge pyside6=6.11.2 qt6-webengine=6.11.2 "
    "qt6-positioning=6.11.2\n"
    "For the retained UIBCDF fallback, set MOLSYSVIEWER_QT_BINDING=uibcdf "
    "and install pyside6-addons-uibcdf."
)

QT_STATE_FILENAME = "standalone_qt0_state.json"

# Custom URL schemes for the Qt live-message transport. Both must be registered
# with QWebEngineUrlScheme.registerScheme(...) BEFORE the QApplication is
# created, or Chromium treats them as invalid.
#   - QT_EVENT_SCHEME: JS -> Python events, intercepted in acceptNavigationRequest.
#   - QT_PAYLOAD_SCHEME: Python -> JS large payloads, served by a scheme handler
#     (so the page fetches them without needing file:// access).
QT_EVENT_SCHEME = "molsysviewer"
QT_PAYLOAD_SCHEME = "molsysviewer-payload"


def _is_known_frontend_action(name: Any) -> bool:
    """True when the shared manifest knows this browser-originated action.

    Both connectors classify from the same file, so a product event is a product
    event on Qt and on AnyWidget alike, and neither can quietly invent one.
    """
    if not isinstance(name, str) or not name:
        return False
    return (
        name in ACTION_CATEGORIES
        or name in QT_TRANSPORT_ACTIONS
        or name in RAW_ACTIONS
        or name in DATA_PLANE_ACTIONS
        or name in QT_TEST_ACTIONS
    )


def _get_helper(name: str) -> Any:
    m = sys.modules.get("molsysviewer.standalone_qt")
    if m is not None and hasattr(m, name):
        return getattr(m, name)
    return globals()[name]


def _configure_qt_webengine_environment(prefix: str | os.PathLike[str] | None = None) -> None:
    base = Path(prefix or os.environ.get("CONDA_PREFIX") or sys.prefix)
    candidates = {
        "QTWEBENGINEPROCESS_PATH": base / "libexec" / "QtWebEngineProcess",
        "QTWEBENGINE_RESOURCES_PATH": base / "resources",
        "QTWEBENGINE_LOCALES_PATH": base / "translations" / "qtwebengine_locales",
    }
    for env_name, path in candidates.items():
        if env_name not in os.environ and path.exists():
            os.environ[env_name] = str(path)


def _import_qt():
    _get_helper("_configure_qt_webengine_environment")()
    try:
        binding = os.environ.get("MOLSYSVIEWER_QT_BINDING", "auto").lower()
        if binding == "uibcdf":
            package = "PySide6_uibcdf"
        elif binding == "canonical":
            package = "PySide6"
        elif binding == "auto":
            try:
                importlib.import_module("PySide6")
                package = "PySide6"
            except ModuleNotFoundError as exc:
                if exc.name != "PySide6":
                    raise
                package = "PySide6_uibcdf"
        else:
            raise ValueError("MOLSYSVIEWER_QT_BINDING must be auto, canonical, or uibcdf")

        core = importlib.import_module(f"{package}.QtCore")
        gui = importlib.import_module(f"{package}.QtGui")
        web_core = importlib.import_module(f"{package}.QtWebEngineCore")
        web_widgets = importlib.import_module(f"{package}.QtWebEngineWidgets")
        widgets = importlib.import_module(f"{package}.QtWidgets")
    except Exception as exc:  # pragma: no cover
        raise ImportError(QT_IMPORT_ERROR) from exc

    return {
        "QtCore": core,
        "QtGui": gui,
        "QtWidgets": widgets,
        "QAction": gui.QAction,
        "QApplication": widgets.QApplication,
        "QBuffer": core.QBuffer,
        "QByteArray": core.QByteArray,
        "QFileDialog": widgets.QFileDialog,
        "QInputDialog": widgets.QInputDialog,
        "QMainWindow": widgets.QMainWindow,
        "QMessageBox": widgets.QMessageBox,
        "QCursor": gui.QCursor,
        "QMenu": widgets.QMenu,
        "QTimer": core.QTimer,
        "QUrl": core.QUrl,
        "QWebEnginePage": web_core.QWebEnginePage,
        "QWebEngineProfile": web_core.QWebEngineProfile,
        "QWebEngineUrlScheme": web_core.QWebEngineUrlScheme,
        "QWebEngineUrlSchemeHandler": web_core.QWebEngineUrlSchemeHandler,
        "QWebEngineView": web_widgets.QWebEngineView,
    }


def _get_or_create_application(QApplication, argv: Sequence[str] | None = None):
    app = QApplication.instance()
    if app is not None:
        return app
    return QApplication(list(argv or []))


def _qt_shell_state_path() -> Path:
    return Path.home() / ".molsysviewer" / QT_STATE_FILENAME


def _load_qt_shell_state() -> dict[str, Any]:
    path = _get_helper("_qt_shell_state_path")()
    if not path.exists():
        return {"recent_sources": [], "last_source": None, "window_size": None}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        logger.warning(
            "Could not load Qt shell state from %s; starting with a clean shell",
            path,
            exc_info=True,
        )
        return {"recent_sources": [], "last_source": None, "window_size": None}
    if not isinstance(data, dict):
        return {"recent_sources": [], "last_source": None, "window_size": None}
    recent_sources = data.get("recent_sources", [])
    if not isinstance(recent_sources, list):
        recent_sources = []
    last_source = data.get("last_source")
    if not isinstance(last_source, dict):
        last_source = None
    window_size = data.get("window_size")
    if (
        not isinstance(window_size, dict)
        or not isinstance(window_size.get("width"), int)
        or not isinstance(window_size.get("height"), int)
    ):
        window_size = None
    result = {"recent_sources": recent_sources[:5], "last_source": last_source, "window_size": window_size}
    if isinstance(data.get("window_geometry"), dict):
        result["window_geometry"] = data["window_geometry"]
    if data.get("window_maximized") is True:
        result["window_maximized"] = True
    return result


def _save_qt_shell_state(current_state: dict[str, Any]) -> None:
    path = _get_helper("_qt_shell_state_path")()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "recent_sources": current_state.get("recent_sources", [])[:5],
        "last_source": current_state.get("last_source"),
        "window_size": current_state.get("window_size"),
        "window_geometry": current_state.get("window_geometry"),
        "window_maximized": current_state.get("window_maximized", False),
    }
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def _capture_window_size(window) -> dict[str, int] | None:
    if hasattr(window, "normalGeometry"):
        rect = _capture_geometry(window)
        return {"width": rect["width"], "height": rect["height"]}
    width = None
    height = None
    if hasattr(window, "width") and callable(window.width):
        try:
            width = int(window.width())
        except Exception:
            # Some Qt/fake windows expose a failing getter; the tuple fallback below remains available.
            width = None
    if hasattr(window, "height") and callable(window.height):
        try:
            height = int(window.height())
        except Exception:
            # Some Qt/fake windows expose a failing getter; the tuple fallback below remains available.
            height = None
    size = getattr(window, "size", None)
    if (width is None or height is None) and isinstance(size, tuple) and len(size) == 2:
        if width is None and isinstance(size[0], int):
            width = size[0]
        if height is None and isinstance(size[1], int):
            height = size[1]
    if not isinstance(width, int) or not isinstance(height, int):
        return None
    return {"width": width, "height": height}


def _show_status(window, message: str, *, kind: str | None = None) -> None:
    status = _StatusMessage(message, kind or getattr(message, "kind", "info"))
    chrome = getattr(window, "_molsysviewer_chrome", None)
    if hasattr(window, "statusBar"):
        status_bar = window.statusBar()
        if status_bar is not None and hasattr(status_bar, "showMessage"):
            # QStatusBar converts to plain text. Avoid briefly interpreting the
            # managed record as an unrelated info message through its signal.
            blocked = status_bar.blockSignals(True) if chrome is not None else None
            try:
                status_bar.showMessage(str(status))
            finally:
                if blocked is not None:
                    status_bar.blockSignals(blocked)
    if chrome is not None:
        chrome.show_status(status)


def _show_host_error(window, QMessageBox, title: str, message: str) -> None:
    _get_helper("_show_status")(window, message, kind="error")
    if hasattr(QMessageBox, "critical"):
        QMessageBox.critical(window, title, message)
    elif hasattr(QMessageBox, "warning"):
        QMessageBox.warning(window, title, message)


def _set_action_shortcut(action, shortcut: str) -> None:
    if hasattr(action, "setShortcut"):
        action.setShortcut(shortcut)
    else:
        setattr(action, "shortcut", shortcut)


def _reload_html_in_view(webview, QUrl, html_path: str) -> None:
    bridge = getattr(webview, "_molsysviewer_qt_bridge", None)
    if bridge is not None and hasattr(bridge, "on_load_started"):
        bridge.on_load_started()
    webview.setUrl(QUrl.fromLocalFile(html_path))


def _window_title(base_title: str, loaded_label: str | None = None) -> str:
    if not loaded_label:
        return base_title
    return f"{base_title} · {loaded_label}"


def _set_loaded_state(window, current_state: dict[str, Any], molecular_system: Any, loaded_label: str) -> None:
    current_state["molecular_system"] = molecular_system
    current_state["loaded_label"] = loaded_label
    if hasattr(window, "setWindowTitle"):
        window.setWindowTitle(_get_helper("_window_title")(current_state["base_title"], loaded_label))


def _set_empty_state(window, current_state: dict[str, Any]) -> None:
    current_state["molecular_system"] = None
    current_state["loaded_label"] = None
    if hasattr(window, "setWindowTitle"):
        window.setWindowTitle(current_state["base_title"])


def _show_startup_status(window, current_state: dict[str, Any]) -> None:
    loaded_label = current_state.get("loaded_label")
    if isinstance(loaded_label, str) and loaded_label:
        _get_helper("_show_status")(window, f"Ready: {loaded_label}", kind="ready")
        return
    if current_state.get("molecular_system") is not None:
        _get_helper("_show_status")(window, "Ready. Molecular system loaded.", kind="ready")
        return
    _get_helper("_show_status")(
        window,
        "Ready. Open Studio > System > Load systems to begin.",
        kind="ready",
    )


def _current_source_summary(current_state: dict[str, Any]) -> str:
    loaded_label = current_state.get("loaded_label")
    if isinstance(loaded_label, str) and loaded_label:
        return loaded_label
    if current_state.get("molecular_system") is not None:
        return "Molecular system loaded"
    return "Empty host"


def _host_info_message(current_state: dict[str, Any], html_path: str) -> str:
    recent_sources = current_state.get("recent_sources", [])
    return (
        "MolSysViewer Qt Prototype\n\n"
        f"Current source: {_current_source_summary(current_state)}\n"
        f"Recent sources: {len(recent_sources)}\n"
        f"HTML path: {html_path}\n\n"
        "Primary shell shortcuts:\n"
        "  Ctrl+N  New Empty Host\n"
        "  Ctrl+O  Open File\n"
        "  Ctrl+Shift+R  Restore Last Source\n"
        "  Ctrl+1  Studio\n"
        "  Ctrl+2  Add-ons\n"
        "  Escape  Dismiss canvas tools/panels or leave fullscreen\n"
        "  Ctrl+Shift+S  Export HTML\n"
        "  Ctrl+Shift+E  Export Figure\n"
        "  Ctrl+Shift+D  Read or copy the last status message"
    )


def _record_recent_source(
    current_state: dict[str, Any],
    *,
    kind: str,
    value: Any,
    loaded_label: str,
) -> None:
    recent = current_state.setdefault("recent_sources", [])
    entry = {"kind": kind, "value": value, "loaded_label": loaded_label}
    recent[:] = [item for item in recent if not (item["kind"] == kind and item["loaded_label"] == loaded_label)]
    recent.insert(0, entry)
    del recent[5:]
    current_state["last_source"] = entry


def _recent_section_title(kind: str) -> str:
    return {
        "demo": "Demos",
        "file": "Files",
        "pdb_id": "PDB IDs",
        "source": "Sources",
    }.get(kind, "Other")


def _clear_recent_sources(current_state: dict[str, Any]) -> None:
    current_state["recent_sources"] = []
    current_state["last_source"] = None


def _persist_shell_state(current_state: dict[str, Any], window=None) -> None:
    if window is not None:
        window_size = _get_helper("_capture_window_size")(window)
        if window_size is not None:
            current_state["window_size"] = window_size
        if hasattr(window, "normalGeometry"):
            current_state["window_geometry"] = _capture_geometry(window)
            current_state["window_maximized"] = window.isMaximized() or (
                window.isFullScreen() and bool(getattr(window, "_molsysviewer_fullscreen_maximized", False))
            )
    try:
        _get_helper("_save_qt_shell_state")(current_state)
    except Exception:
        logger.warning(
            "Could not save Qt shell state; session metadata was not persisted",
            exc_info=True,
        )
        return


def _frontend_event_validation_error(event: Any) -> str | None:
    if not isinstance(event, dict):
        return "expected an object"
    if not isinstance(event.get("event"), str) or not event["event"]:
        return "expected a non-empty string 'event' field"
    return None


class QtMessageBridge:
    """Ordered scene delivery with a separate, bounded lifecycle-control lane."""

    MAX_DELIVERY_ATTEMPTS = 5
    RETRY_BASE_DELAY_MS = 50
    RETRY_MAX_DELAY_MS = 1000
    MAX_LIFECYCLE_CONTROLS = 128

    def __init__(self, webview, QTimer, *, status_callback=None, event_sink=None) -> None:
        self.webview = webview
        self.QTimer = QTimer
        self.status_callback = status_callback
        # Optional callback(event: dict) that receives the frontend "product"
        # events (interaction, movie, scene acks, ready, ...) so a persistent
        # MolSysView can consume them. The pure-transport events (ack/error/
        # structure_ready/render_ready) are handled by the bridge and not forwarded.
        self.event_sink = event_sink
        self._closed = False
        self._synchronize_draws = False
        self.ready = False
        self.queue: list[dict[str, Any]] = []
        self.inflight: dict[str, Any] | None = None
        self._controls: dict[str, dict[str, Any]] = {}
        self.next_id = 0
        self.generation = 0
        self.failed_deliveries: list[dict[str, Any]] = []
        self.payload_ref_threshold_bytes = int(os.environ.get("MOLSYSVIEWER_QT_PAYLOAD_REF_THRESHOLD", "1000000"))
        # Large payloads are served in-memory over a custom URL scheme (see
        # MolSysViewerPayloadSchemeHandler) instead of a temp file + fetch(file://),
        # which Chromium blocks from a file:// page. Keyed by message id.
        self.payloads: dict[str, bytes] = {}
        # Ids served as raw structural arrays instead of JSON text.
        self.binary_payload_ids: set[str] = set()

    def on_load_started(self) -> None:
        self.ready = False
        self._clear_controls()
        if self.inflight is not None:
            self._cleanup_entry(self.inflight)
        self._cleanup_queue()
        self.inflight = None
        self.generation += 1

    def begin_generation(self, *, clear_queue: bool = True) -> int:
        self.generation += 1
        self._clear_controls()
        if self.inflight is not None:
            self._cleanup_entry(self.inflight)
        self.inflight = None
        if clear_queue:
            self._cleanup_queue()
            self.queue.clear()
        return self.generation

    def send(self, message: dict[str, Any]) -> None:
        if self._closed:
            raise RuntimeError("The Qt host is closed.")
        entry = self._make_entry(message)
        if self._is_lifecycle_control(message):
            if len(self._controls) >= self.MAX_LIFECYCLE_CONTROLS or entry["id"] in self._controls:
                raise RuntimeError("The Qt lifecycle-control delivery capacity is exhausted.")
            if message["op"] == "cancel_visual_state":
                self._retire_visual_capture(message)
            self._controls[entry["id"]] = entry
            self._flush_controls()
            # A retired capture no longer blocks later scene delivery. The
            # abort is dispatched first; its own ack cannot release that scene.
            self._flush()
            return
        self._enqueue_entry(entry)

    @staticmethod
    def _is_lifecycle_control(message: dict[str, Any]) -> bool:
        op = message.get("op")
        if op == "cancel_visual_state":
            if not all(
                isinstance(message.get(key), str) and message[key].strip() for key in ("request_id", "capture_revision")
            ):
                raise ValueError("Qt visual cancellation requires its exact request id and capture revision.")
            return True
        return (
            op == "studio_action_result"
            and message.get("action") in {"save_work_file", "cancel_work_file"}
            and isinstance(message.get("request_id"), str)
            and bool(message["request_id"].strip())
        )

    def _retire_visual_capture(self, control: dict[str, Any]) -> None:
        def matches(entry):
            message = entry["message"]
            return (
                message.get("op") == "request_visual_state"
                and message.get("request_id") == control["request_id"]
                and message.get("capture_revision") == control["capture_revision"]
                and message.get("target_endpoint_id") == control.get("target_endpoint_id")
            )

        retained = []
        for entry in self.queue:
            if matches(entry):
                self._cleanup_entry(entry)
            else:
                retained.append(entry)
        self.queue = retained
        if self.inflight is not None and matches(self.inflight):
            self._cleanup_entry(self.inflight)
            self.inflight = None

    def _clear_controls(self) -> None:
        for entry in self._controls.values():
            self._cleanup_entry(entry)
        self._controls.clear()

    def _flush_controls(self) -> None:
        if not self.ready or self._closed:
            return
        for entry in tuple(self._controls.values()):
            if self._controls.get(entry["id"]) is entry and "deadline" not in entry:
                entry["deadline"] = time.monotonic() + float(entry["timeout_s"])
                self._arm_timeout(entry)
                self._run_javascript(entry)

    def _entry_is_active(self, entry: dict[str, Any]) -> bool:
        return self.inflight is entry or self._controls.get(entry["id"]) is entry

    def _enqueue_entry(self, entry: dict[str, Any]) -> None:
        coalesce_key = entry.get("coalesce_key")
        if coalesce_key:
            self.queue = [item for item in self.queue if item.get("coalesce_key") != coalesce_key]
        self.queue.append(entry)
        self._flush()

    def _send_array_native_load(self, molsys, *, label=None, multiple_structures=False, chemical_state=None) -> bool:
        """Own a canonical numeric reference without constructing numeric JSON.

        The threshold measures raw structural bytes here. Legacy raw JSON
        messages retain their encoded-JSON threshold and are never substituted
        with data from another molecular system.
        """
        if self._closed:
            raise RuntimeError("The Qt host is closed.")
        if molsys.get_n_atoms() == 0 or molsys.structures.coordinates is None or not molsys.structures.n_structures:
            return False
        from ..loaders.array_native_molsys import serialize_array_native_molsys

        payload = serialize_array_native_molsys(molsys, chemical_state=chemical_state)
        if sum(array.nbytes for array in payload.arrays) < self.payload_ref_threshold_bytes:
            return False
        entry = self._make_entry(
            {
                "op": "load_molsys_array_payload_ref",
                "metadata": payload.metadata,
                "n_structures": payload.metadata["n_structures"],
                "label": label,
                "multiple_structures": multiple_structures,
            }
        )
        payload_id = entry["id"]
        self.payloads[payload_id] = b"".join(bytes(buffer) for buffer in payload.buffers)
        self.binary_payload_ids.add(payload_id)
        entry["payload_id"] = payload_id
        entry["message"]["ref"] = {
            "kind": "scheme",
            "url": f"{QT_PAYLOAD_SCHEME}://payload/{payload_id}",
            "content_type": "application/octet-stream",
        }
        self._enqueue_entry(entry)
        return True

    def handle_frontend_event(self, event: Any) -> bool:
        if self._closed:
            return False
        validation_error = _frontend_event_validation_error(event)
        if validation_error is not None:
            return self.reject_frontend_event(
                event,
                source="Qt bridge",
                reason=validation_error,
            )
        name = event.get("event")
        if name == "ready":
            self.ready = True
            self._flush_controls()
            self._flush()
            self._forward_to_view(event)  # the view also needs "ready"
            return True
        if name == "qt_ui_state":
            self._forward_to_view(event)
            return True
        if name in QT_TRANSPORT_ACTIONS and name != "frontend_error":
            # Pure-transport events: handled here, not forwarded to the view.
            # Progress feedback for the current generation, so the user is never
            # left in front of a blank window during a long load.
            if event.get("generation") == self.generation:
                if name == "structure_ready":
                    self._show_status("Structure ready, rendering…", kind="progress")
                elif name == "render_ready" and not self._synchronize_draws:
                    self._show_status("Ready.", kind="ready")
            self._handle_message_event(event)
            return True
        if name == "frontend_error":
            self._show_status(f"Frontend error: {event.get('error', 'unknown error')}", kind="error")
            return True
        # Any other frontend event (interaction_*, movie_*, region_ack, ...) is a
        # product event for the persistent MolSysView. It must be one the shared
        # manifest knows: the AnyWidget seam rejects an unknown action
        # observably, and Qt used to forward it and let the handler ignore it in
        # silence. Same event, two behaviours, is exactly the semantic fork R3
        # exists to prevent.
        if not _is_known_frontend_action(name):
            emit_suppressed_exception(
                "molsysviewer.standalone_qt.unknown_frontend_action",
                ValueError(f"unknown frontend action {name!r} (not in runtime_actions.json)"),
                context={"event": name},
            )
            return False
        self._forward_to_view(event)
        return True

    def _close(self) -> None:
        self._closed = True
        self.ready = False
        self.event_sink = None
        self._clear_controls()
        self._cleanup_queue()
        self.queue.clear()
        if self.inflight is not None:
            self._cleanup_entry(self.inflight)
        self.inflight = None
        self.payloads.clear()
        self.binary_payload_ids.clear()

    def reject_frontend_event(
        self,
        event: Any,
        *,
        source: str,
        reason: str,
    ) -> bool:
        message = f"Rejected malformed frontend event from {source}: {reason}"
        logger.warning("%s; payload=%r", message, event)
        self._show_status(message, kind="error")
        return False

    def _forward_to_view(self, event: dict[str, Any]) -> None:
        if callable(self.event_sink):
            try:
                self.event_sink(event)
            except Exception:
                logger.exception("Qt view event failed: %r", event)

    def _make_entry(self, message: dict[str, Any]) -> dict[str, Any]:
        self.next_id += 1
        msg = dict(message)
        msg.setdefault("id", f"qt-{self.next_id}")
        msg.setdefault("generation", self.generation)
        payload_id = self._materialize_payload_ref(msg)
        op = str(msg.get("op", ""))
        wait_event = (
            "structure_ready"
            if op in {"load_molsys_payload", "load_molsys_payload_ref", "load_molsys_array_payload_ref"}
            else "message_ack"
        )
        timeout_s = 30.0 if wait_event == "structure_ready" or op == "commit_scene" else 5.0
        if op == "request_visual_state":
            capture_ms = msg.get("capture_timeout_ms")
            if (
                isinstance(capture_ms, (int, float))
                and not isinstance(capture_ms, bool)
                and math.isfinite(capture_ms)
                and capture_ms > 0
            ):
                # The broker owns capture expiry. Its legitimate draw wait must
                # not be cut short by the bridge's ordinary five-second ack.
                timeout_s = min(30.0, float(capture_ms) / 1000) + 1.0
        return {
            "id": msg["id"],
            "generation": msg["generation"],
            "message": msg,
            "payload_id": payload_id,
            "wait_event": wait_event,
            "timeout_s": timeout_s,
            "coalesce_key": self._coalesce_key(msg),
            "delivery_attempts": 0,
        }

    def _materialize_payload_ref(self, message: dict[str, Any]) -> str | None:
        if message.get("op") != "load_molsys_payload":
            return None
        payload = message.get("payload")
        if not isinstance(payload, dict):
            return None
        payload_text = json.dumps(payload, separators=(",", ":"))
        if len(payload_text.encode("utf-8")) < self.payload_ref_threshold_bytes:
            return None
        payload_id = str(message["id"])

        self.payloads[payload_id] = payload_text.encode("utf-8")
        n_structures = len(payload.get("structures") or []) if isinstance(payload.get("structures"), list) else None
        message.pop("payload", None)
        message["op"] = "load_molsys_payload_ref"
        # Served by MolSysViewerPayloadSchemeHandler; the page fetches this URL.
        message["ref"] = {"kind": "scheme", "url": f"{QT_PAYLOAD_SCHEME}://payload/{payload_id}"}
        if n_structures is not None:
            message["n_structures"] = n_structures
        return payload_id

    def _coalesce_key(self, message: dict[str, Any]) -> str | None:
        op = message.get("op")
        if op == "set_panel_mode":
            return "set_panel_mode"
        if op == "set_trajectory_frame":
            return "set_trajectory_frame"
        if op == "set_host_ui":
            return "set_host_ui"
        return None

    def _flush(self) -> None:
        if not self.ready or self.inflight is not None or not self.queue:
            return
        entry = self.queue.pop(0)
        self.inflight = entry
        entry["deadline"] = time.monotonic() + float(entry["timeout_s"])
        if str(entry["message"].get("op", "")) in {"load_molsys_payload", "load_molsys_payload_ref"}:
            self._show_status("Loading molecular system…", kind="progress")
        self._arm_timeout(entry)
        self._run_javascript(entry)

    def _run_javascript(self, entry: dict[str, Any]) -> None:
        entry["delivery_attempts"] = int(entry.get("delivery_attempts", 0)) + 1
        page = self.webview.page() if hasattr(self.webview, "page") else None
        if page is None or not hasattr(page, "runJavaScript"):
            self._retry_or_fail(entry, "web view page is unavailable")
            return
        payload = json.dumps(entry["message"], separators=(",", ":"))
        script = (
            "(() => { "
            "const handler = window.__molsysviewerDocsHandleMessage; "
            "if (typeof handler !== 'function') return 'molsysviewer-handler-missing'; "
            f"const message = {payload}; "
            "Promise.resolve(handler(message)).catch((error) => { "
            "console.error('[MolSysViewer Qt bridge] message failed', error); "
            "}); "
            "return 'molsysviewer-message-accepted'; "
            "})()"
        )

        def _callback(result=None):
            # Scalar values cross the PySide/QWebEngine QVariant boundary
            # consistently. Keep accepting the legacy object result for compatible
            # hosts, but do not require object conversion from real Qt.
            accepted = result == "molsysviewer-message-accepted" or (
                isinstance(result, dict) and result.get("accepted") is True
            )
            if accepted:
                return
            if self._entry_is_active(entry):
                self._retry_or_fail(entry, "frontend message handler is not ready")

        try:
            try:
                page.runJavaScript(script, _callback)
            except TypeError:
                page.runJavaScript(script)
        except Exception as exc:
            self._retry_or_fail(entry, f"runJavaScript failed: {exc}")

    def _retry_or_fail(self, entry: dict[str, Any], reason: str) -> None:
        if not self._entry_is_active(entry):
            return
        control = self._controls.get(entry["id"]) is entry
        if self.inflight is entry:
            self.inflight = None
        attempts = int(entry.get("delivery_attempts", 0))
        op = str(entry["message"].get("op", "unknown"))
        if attempts >= self.MAX_DELIVERY_ATTEMPTS:
            if control:
                self._controls.pop(entry["id"], None)
            self._cleanup_entry(entry)
            failure = {
                "id": entry.get("id"),
                "generation": entry.get("generation"),
                "op": op,
                "attempts": attempts,
                "reason": reason,
            }
            self.failed_deliveries.append(failure)
            self._show_status(
                f"Viewer message delivery failed after {attempts} attempts: {op} ({reason})", kind="error"
            )
            if not control:
                self._flush()
            return
        if not control:
            self.queue.insert(0, entry)
        self._show_status(
            f"Viewer message delivery delayed (attempt {attempts}/{self.MAX_DELIVERY_ATTEMPTS}): {op} ({reason})",
            kind="progress",
        )
        delay_ms = min(
            self.RETRY_MAX_DELAY_MS,
            self.RETRY_BASE_DELAY_MS * (2 ** max(0, attempts - 1)),
        )
        if control:

            def retry_control():
                if self.ready and not self._closed and self._controls.get(entry["id"]) is entry:
                    self._run_javascript(entry)

            self.QTimer.singleShot(delay_ms, retry_control)
        else:
            self._retry_later(delay_ms)

    def _handle_message_event(self, event: dict[str, Any]) -> None:
        control = self._controls.get(event.get("id"))
        if control is not None:
            if event.get("generation") != control["generation"]:
                return
            if event.get("event") == "message_error":
                self._controls.pop(control["id"])
                self._cleanup_entry(control)
                self._show_status(f"Viewer message failed: {event.get('error', 'unknown error')}", kind="error")
            elif event.get("event") == control["wait_event"]:
                self._controls.pop(control["id"])
                self._cleanup_entry(control)
            return
        entry = self.inflight
        if entry is None:
            return
        if event.get("id") != entry.get("id"):
            return
        if event.get("generation") != entry.get("generation"):
            return
        if event.get("event") == "message_error":
            self.inflight = None
            self._cleanup_entry(entry)
            self._show_status(f"Viewer message failed: {event.get('error', 'unknown error')}", kind="error")
            self._flush()
            return
        if event.get("event") != entry.get("wait_event"):
            return
        self.inflight = None
        self._cleanup_entry(entry)
        if self._synchronize_draws and not self.queue:
            if entry["message"].get("op") == "commit_scene":
                self._show_status("Ready.", kind="ready")
            else:
                self.queue.append(self._make_entry({"op": "commit_scene"}))
        self._flush()

    def _arm_timeout(self, entry: dict[str, Any]) -> None:
        timeout_ms = max(1, math.ceil(float(entry["timeout_s"]) * 1000))

        def _check_timeout():
            if not self._entry_is_active(entry):
                return
            remaining = float(entry.get("deadline", 0.0)) - time.monotonic()
            if remaining > 0:
                self.QTimer.singleShot(max(1, math.ceil(remaining * 1000)), _check_timeout)
                return
            if self._controls.get(entry["id"]) is entry:
                self._controls.pop(entry["id"])
            else:
                self.inflight = None
            self._cleanup_entry(entry)
            self._show_status(f"Viewer message timed out: {entry['message'].get('op', 'unknown')}", kind="error")
            self._flush()

        self.QTimer.singleShot(timeout_ms, _check_timeout)

    def _retry_later(self, delay_ms: int = RETRY_BASE_DELAY_MS) -> None:
        self.QTimer.singleShot(delay_ms, self._flush)

    def _show_status(self, message: str, *, kind: str = "info") -> None:
        if callable(self.status_callback):
            self.status_callback(_StatusMessage(message, kind))

    def _cleanup_entry(self, entry: dict[str, Any]) -> None:
        payload_id = entry.get("payload_id")
        if isinstance(payload_id, str):
            self.payloads.pop(payload_id, None)
            self.binary_payload_ids.discard(payload_id)

    def _cleanup_queue(self) -> None:
        for entry in self.queue:
            self._cleanup_entry(entry)


def _register_qt_url_schemes(QWebEngineUrlScheme) -> None:
    """Register the custom transport schemes. Idempotent; must run before QApplication."""
    flag = QWebEngineUrlScheme.Flag
    specs = {
        # Event scheme: JS posts tiny events with fetch(...). Navigation
        # interception is kept as a fallback, but Chromium blocks it in real Qt.
        QT_EVENT_SCHEME: flag.SecureScheme | flag.CorsEnabled | flag.FetchApiAllowed | flag.LocalScheme,
        # Payload scheme: served by a QWebEngineUrlSchemeHandler and fetched by the
        # page, so it must allow CORS-enabled fetches.
        QT_PAYLOAD_SCHEME: (flag.SecureScheme | flag.CorsEnabled | flag.FetchApiAllowed | flag.LocalScheme),
    }
    for name, flags in specs.items():
        name_bytes = name.encode("ascii")
        if QWebEngineUrlScheme.schemeByName(name_bytes).name():
            continue  # already registered
        scheme = QWebEngineUrlScheme(name_bytes)
        scheme.setFlags(flags)
        QWebEngineUrlScheme.registerScheme(scheme)


def _make_payload_scheme_handler(
    QWebEngineUrlSchemeHandler,
    QBuffer,
    QByteArray,
    payloads: dict[str, bytes],
    binary_payload_ids: set[str] | None = None,
):
    """Build a scheme handler that serves in-memory payloads over QT_PAYLOAD_SCHEME.

    The returned handler exposes a `served` list (payload ids actually served) so
    the round-trip can be asserted, e.g. by the real-Qt smoke test.
    """
    served: list[str] = []
    binary_payload_ids = binary_payload_ids if binary_payload_ids is not None else set()

    class MolSysViewerPayloadSchemeHandler(QWebEngineUrlSchemeHandler):
        def requestStarted(self, job):  # noqa: N802
            url = job.requestUrl()
            payload_id = (url.path() if hasattr(url, "path") else "").lstrip("/")
            data = payloads.get(payload_id)
            if data is None:
                if hasattr(job, "fail"):
                    job.fail(getattr(job, "UrlNotFound", 0))
                return
            buffer = QBuffer(job)
            buffer.setData(QByteArray(data))
            buffer.open(QBuffer.OpenModeFlag.ReadOnly if hasattr(QBuffer, "OpenModeFlag") else QBuffer.ReadOnly)
            # The same handler serves both wire formats: JSON text for the
            # compatibility payload, and raw structural arrays for the
            # array-native one. `fetch(...).arrayBuffer()` needs the binary
            # content type; nothing else about the channel changes.
            content_type = b"application/octet-stream" if payload_id in binary_payload_ids else b"application/json"
            job.reply(QByteArray(content_type), buffer)
            served.append(payload_id)

    handler = MolSysViewerPayloadSchemeHandler()
    handler.served = served
    return handler


def _make_event_scheme_handler(QWebEngineUrlSchemeHandler, QBuffer, QByteArray, webview):
    """Build a scheme handler that delivers JS -> Python events over QT_EVENT_SCHEME."""

    class MolSysViewerEventSchemeHandler(QWebEngineUrlSchemeHandler):
        def requestStarted(self, job):  # noqa: N802
            url = job.requestUrl()
            event = _decode_qt_bridge_event(url.toString() if hasattr(url, "toString") else str(url))
            bridge = getattr(webview, "_molsysviewer_qt_bridge", None)
            accepted = False
            error = "invalid_event"
            if event is None:
                if bridge is not None and hasattr(bridge, "reject_frontend_event"):
                    bridge.reject_frontend_event(
                        None,
                        source="Qt event scheme",
                        reason="URL payload is not a valid frontend event",
                    )
                else:
                    logger.warning("Rejected malformed Qt event scheme payload")
            elif bridge is None:
                error = "bridge_unavailable"
                logger.warning("Rejected Qt frontend event because the bridge is unavailable")
            else:
                accepted = bridge.handle_frontend_event(event) is not False
            buffer = QBuffer(job)
            response = {"ok": accepted}
            if not accepted:
                response["error"] = error
            buffer.setData(QByteArray(json.dumps(response, separators=(",", ":")).encode("utf-8")))
            buffer.open(QBuffer.OpenModeFlag.ReadOnly if hasattr(QBuffer, "OpenModeFlag") else QBuffer.ReadOnly)
            job.reply(QByteArray(b"application/json"), buffer)

    return MolSysViewerEventSchemeHandler()


def _decode_qt_bridge_event(url: str) -> dict[str, Any] | None:
    parsed = urlparse(url)
    if parsed.scheme != QT_EVENT_SCHEME or parsed.netloc != "event":
        return None
    payload_values = parse_qs(parsed.query).get("payload")
    if not payload_values:
        return None
    try:
        event = json.loads(payload_values[0])
    except Exception:
        # Invalid custom-scheme input is rejected at this untrusted transport boundary.
        return None
    if _frontend_event_validation_error(event) is not None:
        return None
    return event


def _install_qt_message_bridge(
    webview,
    QWebEnginePage,
    QTimer,
    *,
    status_callback=None,
    QWebEngineUrlSchemeHandler=None,
    QBuffer=None,
    QByteArray=None,
    profile=None,
    synchronize_draws=False,
):
    class MolSysViewerQtPage(QWebEnginePage):
        def acceptNavigationRequest(self, url, nav_type, is_main_frame):  # noqa: N802
            event = _decode_qt_bridge_event(url.toString() if hasattr(url, "toString") else str(url))
            if event is not None:
                bridge = getattr(webview, "_molsysviewer_qt_bridge", None)
                if bridge is not None:
                    bridge.handle_frontend_event(event)
                return False
            return super().acceptNavigationRequest(url, nav_type, is_main_frame)

    page = MolSysViewerQtPage(profile, webview) if profile is not None else MolSysViewerQtPage(webview)
    webview.setPage(page)
    bridge = QtMessageBridge(webview, QTimer, status_callback=status_callback)
    bridge._synchronize_draws = synchronize_draws
    setattr(webview, "_molsysviewer_qt_bridge", bridge)

    if QWebEngineUrlSchemeHandler is not None and QBuffer is not None and QByteArray is not None:
        event_handler = _get_helper("_make_event_scheme_handler")(
            QWebEngineUrlSchemeHandler, QBuffer, QByteArray, webview
        )
        profile = page.profile() if hasattr(page, "profile") else None
        if profile is not None and hasattr(profile, "installUrlSchemeHandler"):
            profile.installUrlSchemeHandler(QT_EVENT_SCHEME.encode("ascii"), event_handler)
        setattr(webview, "_molsysviewer_qt_event_handler", event_handler)

        # Serve large payloads over the custom scheme, so the page fetches them
        # without needing (insecure) file:// access.
        payload_handler = _get_helper("_make_payload_scheme_handler")(
            QWebEngineUrlSchemeHandler, QBuffer, QByteArray, bridge.payloads, bridge.binary_payload_ids
        )
        if profile is not None and hasattr(profile, "installUrlSchemeHandler"):
            profile.installUrlSchemeHandler(QT_PAYLOAD_SCHEME.encode("ascii"), payload_handler)
        setattr(webview, "_molsysviewer_qt_payload_handler", payload_handler)

    return bridge


def _send_viewer_message(webview, message: dict[str, Any]) -> None:
    bridge = getattr(webview, "_molsysviewer_qt_bridge", None)
    if bridge is not None:
        bridge.send(message)
        return
    page = webview.page() if hasattr(webview, "page") else None
    if page is None or not hasattr(page, "runJavaScript"):
        return
    payload = json.dumps(message, separators=(",", ":"))
    script = f"if (window.__molsysviewerDocsHandleMessage) {{ window.__molsysviewerDocsHandleMessage({payload}); }}"
    page.runJavaScript(script)


def _send_viewer_messages(webview, messages: Sequence[dict[str, Any]], *, new_generation: bool = False) -> None:
    bridge = getattr(webview, "_molsysviewer_qt_bridge", None)
    if bridge is not None and new_generation:
        bridge.begin_generation()
    for message in messages:
        _get_helper("_send_viewer_message")(webview, message)


def _qt_runtime_urls() -> list[str]:
    local_runtime = Path(__file__).parent.with_name("viewer.js").resolve().as_uri()
    return [
        local_runtime,
        "https://cdn.jsdelivr.net/npm/@uibcdf/molsysviewer/dist/viewer.js",
    ]


def _rebuild_qt_html(
    molecular_system: Any,
    *,
    html_path: str,
    title: str,
) -> str:
    # This is an exported artifact, not the live Qt shell. Reuse the canonical
    # self-contained writer and never embed a connector to the native process.
    view = _resolve_view(molecular_system)
    try:
        view.export.html(html_path, title=title, skip_digestion=True)
        return str(Path(html_path).expanduser().resolve())
    finally:
        if view is not molecular_system:
            view.close()


def _build_qt_live_messages(
    molecular_system: Any,
    *,
    selection: str | Sequence[int] = "all",
    structure_indices: str | Sequence[int] = "all",
    syntax: str = "MolSysMT",
    load_mode: str = "selection",
    debug_js: bool | None = None,
) -> list[dict[str, Any]]:
    if molecular_system is None:
        return [{"op": "clear_all"}]
    view = _resolve_view(
        molecular_system,
        selection=selection,
        structure_indices=structure_indices,
        syntax=syntax,
        load_mode=load_mode,
        debug_js=debug_js,
    )
    messages = view._build_export_messages()  # noqa: SLF001
    return [{"op": "clear_all"}, *messages]


def _load_molecular_system_into_qt_host(
    molecular_system: Any,
    *,
    window,
    webview,
    current_state: dict[str, Any],
    loaded_label: str | None,
    status_message: str,
    selection: str | Sequence[int] = "all",
    structure_indices: str | Sequence[int] = "all",
    syntax: str = "MolSysMT",
    load_mode: str = "selection",
    debug_js: bool | None = None,
) -> None:
    view = getattr(webview, "_molsysviewer_view", None)
    bridge = getattr(webview, "_molsysviewer_qt_bridge", None)
    if view is not None:
        # Persistent-view path: drive the live backend directly. A new load starts
        # a fresh generation and replaces the scene (reset_viewer + load), all
        # emitted through the Qt channel/bridge.
        if bridge is not None:
            bridge.begin_generation()
            view.widget._send_ui_state()
        if molecular_system is None:
            view.reset_viewer(skip_digestion=True)
        else:
            from ..viewer.core import MolSysView

            # Demos and some sources arrive as a MolSysView; load its underlying
            # molecular system. Paths / PDB ids / molsysmt systems pass through.
            target = molecular_system._molsys if isinstance(molecular_system, MolSysView) else molecular_system  # noqa: SLF001
            from ..new_view import _load_initial_system

            _load_initial_system(
                view,
                target,
                selection=selection,
                structure_indices=structure_indices,
                syntax=syntax,
                load_mode=load_mode,
                replace=True,
            )
    else:
        # Fallback (no persistent view): the legacy snapshot path.
        messages = _get_helper("_build_qt_live_messages")(
            molecular_system,
            selection=selection,
            structure_indices=structure_indices,
            syntax=syntax,
            load_mode=load_mode,
            debug_js=debug_js,
        )
        _get_helper("_send_viewer_messages")(webview, messages, new_generation=True)

    if molecular_system is None:
        _get_helper("_set_empty_state")(window, current_state)
    else:
        if loaded_label is None:
            current_state["molecular_system"] = molecular_system
            current_state["loaded_label"] = None
            if hasattr(window, "setWindowTitle"):
                window.setWindowTitle(current_state["base_title"])
        else:
            _get_helper("_set_loaded_state")(window, current_state, molecular_system, loaded_label)
    _get_helper("_persist_shell_state")(current_state, window=window)
    _get_helper("_show_status")(window, status_message, kind="ready" if molecular_system is None else "progress")


def _export_qt_figure(
    molecular_system: Any,
    *,
    output_filename: str,
    title: str,
) -> str:
    view = _resolve_view(molecular_system)
    view.export.figure(
        output_filename,
        skip_digestion=True,
    )
    return output_filename


def _load_demo_into_qt_host(
    demo_name: str,
    *,
    window,
    webview,
    QUrl,
    html_path: str,
    current_title: str,
    current_state: dict[str, Any],
) -> None:
    _get_helper("_load_molecular_system_into_qt_host")(
        demo[demo_name],
        window=window,
        webview=webview,
        current_state=current_state,
        loaded_label=demo_name,
        status_message=f"Loaded demo: {demo_name}",
    )
    _get_helper("_record_recent_source")(
        current_state,
        kind="demo",
        value=demo_name,
        loaded_label=demo_name,
    )


def _load_recent_source(
    recent_entry: dict[str, Any],
    *,
    window,
    webview,
    QUrl,
    html_path: str,
    current_title: str,
    current_state: dict[str, Any],
) -> None:
    kind = recent_entry["kind"]
    value = recent_entry["value"]
    loaded_label = recent_entry["loaded_label"]
    if kind == "demo":
        _get_helper("_load_demo_into_qt_host")(
            str(value),
            window=window,
            webview=webview,
            QUrl=QUrl,
            html_path=html_path,
            current_title=current_title,
            current_state=current_state,
        )
        return
    _get_helper("_load_molecular_system_into_qt_host")(
        value,
        window=window,
        webview=webview,
        current_state=current_state,
        loaded_label=loaded_label,
        status_message=(
            f"Loaded PDB ID: {loaded_label}"
            if kind == "pdb_id"
            else f"Loaded source: {loaded_label}"
            if kind == "source"
            else f"Loaded file: {loaded_label}"
        ),
    )
    _get_helper("_record_recent_source")(
        current_state,
        kind=kind,
        value=value,
        loaded_label=loaded_label,
    )


def _restore_last_source(
    *,
    window,
    webview,
    QUrl,
    html_path: str,
    current_title: str,
    current_state: dict[str, Any],
) -> None:
    recent_entry = current_state.get("last_source")
    if not isinstance(recent_entry, dict):
        recent_sources = current_state.get("recent_sources", [])
        recent_entry = recent_sources[0] if recent_sources else None
    if not isinstance(recent_entry, dict):
        _get_helper("_show_status")(window, "No last source is available.")
        return
    _get_helper("_load_recent_source")(
        recent_entry,
        window=window,
        webview=webview,
        QUrl=QUrl,
        html_path=html_path,
        current_title=current_title,
        current_state=current_state,
    )
