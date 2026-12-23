from __future__ import annotations

import gc
import weakref

import pytest
from ipywidgets.widgets.widget import _instances
from molsysviewer.demo import demo
from molsysviewer.standalone_qt.view_channel import QtViewChannel

from molsysviewer import MolSysView
from tests import conftest


def test_181l_load_edit_extract_and_save_without_notebook_widgets(tmp_path):
    import molsysmt as msm

    import molsysviewer as msv

    baseline_ids = set(_instances)
    source = msm.systems["T4 lysozyme L99A"]["181l.bcif.gz"]
    with msv.new_view(source) as original:
        original.set_dimensions(width="75%", height="640px")
        original.scene.set_background("dark")
        with original.extract(selection="group_name == 'BNZ'") as ligand:
            assert original.molsys.get_n_atoms() == 1441
            assert ligand.molsys.get_n_atoms() == 6
            path = tmp_path / "benzene.msv"
            ligand.save_session(path)
            with msv.load_session(path) as restored:
                assert restored.molsys.get_n_atoms() == 6
                assert set(_instances) == baseline_ids
        assert set(_instances) == baseline_ids
        widget = original.widget
        assert widget.has_molecular_system
        assert widget.layout.width == "75%"
        assert widget.layout.height == "640px"
    original.close()
    assert set(_instances) == baseline_ids


def test_failed_notebook_attachment_releases_its_widgets_and_can_retry(monkeypatch):
    baseline_ids = set(_instances)
    with demo["dialanine"] as view:
        original = view._connect_frontend

        def fail(widget):
            original(widget)
            raise RuntimeError("notification registration failed")

        with monkeypatch.context() as patch:
            patch.setattr(view, "_connect_frontend", fail)
            with pytest.raises(RuntimeError, match="notification registration failed"):
                _ = view.widget
            assert set(_instances) == baseline_ids
        assert view.widget.has_molecular_system
        assert len(set(_instances) - baseline_ids) == 2
    assert set(_instances) == baseline_ids


def test_close_releases_a_loaded_view_and_its_registered_widgets():
    baseline_ids = set(_instances)
    view = demo["dialanine"]
    view_ref = weakref.ref(view)
    widget = view.widget
    layout = view.widget.layout
    widget_ref = weakref.ref(widget)
    layout_ref = weakref.ref(layout)

    assert view.closed is False
    assert len(set(_instances) - baseline_ids) == 2

    view.close()
    assert view.closed is True
    view.close()
    del view
    gc.collect()

    assert view_ref() is None
    assert set(_instances) == baseline_ids

    del widget
    del layout
    gc.collect()

    assert widget_ref() is None
    assert layout_ref() is None


def test_context_manager_closes_the_view_when_the_block_exits():
    baseline_ids = set(_instances)

    with MolSysView() as view:
        view_ref = weakref.ref(view)
        assert set(_instances) == baseline_ids
        assert view.widget is view.widget
        assert len(set(_instances) - baseline_ids) == 2

    del view
    gc.collect()

    assert view_ref() is None
    assert set(_instances) == baseline_ids


def test_close_releases_embedded_and_popup_structure_transfers():
    view = MolSysView()

    def start(manager, target_endpoint_id):
        return manager.start(
            begin_message={"op": "structure_data_begin", "chunk_count": 1},
            chunks=[
                (
                    {"op": "structure_data_chunk", "chunk_id": 0},
                    [memoryview(b"coordinates")],
                )
            ],
            fallback_factory=lambda _generation: {"op": "load_molsys_payload"},
            payload=object(),
            target_endpoint_id=target_endpoint_id,
        )

    embedded = start(view._structure_transfer_manager(None), None)  # noqa: SLF001
    popup_manager = view._structure_transfer_manager("canvas-popup", create=True)  # noqa: SLF001
    popup = start(popup_manager, "canvas-popup")
    view._endpoint_transfers.register("canvas-popup", "canvas")  # noqa: SLF001
    view._endpoint_transfers.defer(None, {"op": "host-scene"}, None)  # noqa: SLF001
    view._endpoint_transfers.defer(  # noqa: SLF001
        "canvas-popup", {"op": "popup-scene"}, None
    )

    view.close()

    assert embedded.release_count == 1
    assert popup.release_count == 1
    assert embedded.payload is None
    assert popup.payload is None
    assert view._endpoint_transfers.popup_count == 0  # noqa: SLF001
    assert not view._endpoint_transfers.modes  # noqa: SLF001
    assert not view._endpoint_transfers.has_deferred  # noqa: SLF001


def test_autouse_teardown_releases_a_view_left_open_by_a_test():
    baseline_ids = set(_instances)
    fixture = conftest._close_molsysviewer_widgets_after_each_test.__wrapped__
    teardown = fixture()
    next(teardown)

    view = MolSysView()
    view_ref = weakref.ref(view)
    assert view.widget.model_id in _instances
    del view

    with pytest.raises(StopIteration):
        next(teardown)

    gc.collect()
    assert view_ref() is None
    assert set(_instances) == baseline_ids


class _Bridge:
    def __init__(self):
        self.event_sink = None

    def send(self, message):
        pass


def test_close_detaches_a_qt_channel_from_its_bridge_and_view():
    bridge = _Bridge()
    channel = QtViewChannel(bridge)
    view = MolSysView(transport=channel)
    view_ref = weakref.ref(view)

    assert bridge.event_sink is not None
    assert channel._msg_callbacks  # noqa: SLF001

    view.close()
    del view
    gc.collect()

    assert bridge.event_sink is None
    assert channel._msg_callbacks == []  # noqa: SLF001
    assert view_ref() is None
