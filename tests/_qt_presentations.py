"""Native window/transport ownership probe; deliberately not a GPU visual gate."""


def main():
    import json
    import sys
    from pathlib import Path

    import molsysviewer.standalone_qt as qt
    from molsysviewer.standalone_qt.view_channel import QtViewChannel
    from PySide6.QtCore import QCoreApplication, QEvent

    import molsysviewer as msv

    output = Path(sys.argv[1])
    qt._qt_shell_state_path = lambda: output / "shell-state.json"
    runtime = qt.create_standalone_qt0_window(None, apply_project_config=False)
    app, window, web = runtime["app"], runtime["window"], runtime["webview"]
    source = web._molsysviewer_view
    owner = runtime["viewer"]
    assert owner.active_view is source and source.viewer is owner
    assert owner.show() is window
    window.show()
    with msv.demo["dialanine"] as seed:
        msv.new_view(seed.molsys, view=source)
    service = source.addons.manager.presentations
    handle = service.prepare(
        lambda child: msv.new_view(source.molsys, selection=[0, 1, 2], view=child), title="Independent subset"
    )
    child = service.get(handle)
    child_runtime = service._records[handle]["runtime"]
    child_window = child_runtime["window"]
    result_owner = child_runtime["viewer"]
    assert result_owner is not owner and result_owner.views == (child,)
    assert child.viewer is result_owner and child.title == "Independent subset"
    assert service.destinations == ("window",)
    assert not child.widget.enable_popout
    try:
        result_owner.move_view(child, owner)
    except RuntimeError as error:
        assert "Qt" in str(error)
    else:
        raise AssertionError("A native transport cannot be moved into another window.")
    assert result_owner.active_view is child and owner.active_view is source
    assert child_runtime["app"] is app
    assert isinstance(child.widget, QtViewChannel)
    assert child.widget is not source.widget
    assert child.molsys.get_n_atoms() == 3
    assert not child_window.isVisible()
    service._show(handle, "window")
    assert child_window.isVisible()
    child_window.move(50, 60)
    app.processEvents()
    assert child_window.x() == 50 and child_window.y() == 60
    window.close()
    assert source.closed and not child.closed
    assert owner.closed and source.viewer is None and not result_owner.closed
    assert child_window.isVisible()
    result_owner.close()
    assert child.closed
    assert result_owner.closed and child.viewer is None
    assert not service.records()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()
    assert not Path(child_runtime["html_path"]).exists()
    assert not Path(runtime["html_path"]).exists()
    (output / "result.json").write_text(
        json.dumps(
            {
                "same_application": True,
                "independent_qt_transport": True,
                "source_close_preserves_result": True,
                "native_close_releases_result": True,
                "temporary_shells_released": True,
                "platform": app.platformName(),
                "scope": "Native Qt windows and transports; no molecular GPU or human visual qualification.",
            }
        )
    )


if __name__ == "__main__":
    main()
