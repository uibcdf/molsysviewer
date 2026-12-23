"""Receive real cavity results after retiring the Studio panel that requested them."""

import asyncio
from threading import Event

import numpy as np
import pytest

import molsysviewer as msv


@pytest.mark.parametrize("edit_source", [False, True], ids=["current", "edited"])
def test_cavity_completion_belongs_to_source_view_after_panel_retirement(monkeypatch, edit_source):
    msm = pytest.importorskip("molsysmt")
    provider = pytest.importorskip("molsysviewer_opencastp._runtime")
    source = msm.systems["T4 lysozyme L99A"]["181l.bcif.gz"]
    registered = "opencastp" in msv.addons.available()
    if not registered:
        msv.addons.register_module("molsysviewer_opencastp")

    async def run():
        started = asyncio.Event()
        release = Event()
        loop = asyncio.get_running_loop()
        analyze = provider.analyze_molecular_system
        actual_results = []

        def analyze_after_navigation(*args, **kwargs):
            loop.call_soon_threadsafe(started.set)
            assert release.wait(timeout=10)
            result = analyze(*args, **kwargs)
            actual_results.append(result)
            return result

        monkeypatch.setattr(provider, "analyze_molecular_system", analyze_after_navigation)
        with msv.new_view(source) as view, msv.new_view(source) as other:
            for owner in (view, other):
                owner.addons.enable("opencastp")
            runtime = view.addons.opencastp
            attach = runtime.attach_result
            accepted = []

            def record_acceptance(*args, **kwargs):
                result = attach(*args, **kwargs)
                accepted.append(result)
                return result

            monkeypatch.setattr(runtime, "attach_result", record_acceptance)
            view._mount_addon_panel("opencastp", "regions")
            panel = view._active_panel_widget[2]
            presentations = view.addons.manager.presentations
            handle = presentations.prepare(
                lambda child: msv.new_view(view.molsys, selection=[0, 1], view=child),
                title="Independent result prepared by the source view",
            )
            child = presentations.get(handle)
            panel.handle_action(
                view,
                "calculate",
                {"profile": "native", "probe": 1.4, "selection": 'molecule_type in ["protein", "peptide"]'},
            )
            job = runtime._job
            try:
                await asyncio.wait_for(started.wait(), 10)
                view._unmount_addon_panel()
                assert panel._view is None
                other._mount_addon_panel("opencastp", "regions")
                other_panel = other._active_panel_widget[2]
                other_state = other_panel.state
                if edit_source:
                    coords = view.get_coordinates(selection=[0], structure_indices=0)
                    view.partial_coordinates_update(
                        coords + msm.pyunitwizard.quantity(np.array([1.0, 0.0, 0.0]), "angstrom"),
                        selection=[0],
                    )
            finally:
                release.set()

            result = await asyncio.wait_for(asyncio.shield(job), 30)
            assert len(actual_results) == 1 and actual_results[0] is result
            assert len(result.features) == 17
            assert runtime._job is None
            assert other.addons.opencastp.result is None
            assert other_panel.state == other_state
            assert presentations.get(handle) is child and not child.closed
            assert child.molsys.get_n_atoms() == 2
            view._mount_addon_panel("opencastp", "regions")
            resumed_state = view._active_panel_widget[2].state["regions"]
            if edit_source:
                assert runtime.result is None and accepted == []
                assert resumed_state["error"] == "The view changed before the calculation finished."
            else:
                assert runtime.result is result
                assert len(accepted) == 1 and accepted[0] is result
                assert resumed_state["count"] == 17 and resumed_state["error"] is None
            assert not resumed_state["busy"]
        assert child.closed

    try:
        asyncio.run(run())
    finally:
        if not registered:
            msv.addons.unregister("opencastp")
