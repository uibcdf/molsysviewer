from molsysviewer import MolSysView


def test_repr_mimebundle_presents_the_implicit_collection_then_pins_the_owned_view():
    with MolSysView(debug_js=True) as view:
        service = view.addons.manager.presentations
        assert service._output is None
        first, metadata = view._repr_mimebundle_(include={"text/plain"}, exclude={"text/html"})
        owner = view.viewer
        surface = service._output
        assert surface.source_id == view.widget.model_id
        assert surface.runtime_entrypoint == "presentationSurface"
        assert first["application/vnd.jupyter.widget-view+json"]["model_id"] == owner._presentation.model_id
        assert metadata == {}
        again, _ = view._repr_mimebundle_()
        assert again["application/vnd.jupyter.widget-view+json"]["model_id"] == surface.model_id
        assert service.records() == []
    assert surface.comm is None and view.widget.comm is None
