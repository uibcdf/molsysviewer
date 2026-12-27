"""Real pentalanine Studio state and Python action replies for browser review."""

import contextlib
import json
import os
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
if os.environ.get("MOLSYSVIEWER_TEST_INSTALLED") != "1":
    sys.path.insert(0, str(ROOT))


def replay(events, family=None):
    from molsysviewer.interactions import _to_plain
    from molsysviewer.viewer.panel_actions import dispatch_panel_action

    import molsysviewer as msv
    from molsysviewer import FigureSpec

    if family == "publication-proof":
        with msv.new_view() as view:
            sent = []
            view.widget.send = sent.append
            view._ready = True
            for event in events:
                view._handle_frontend_event(event)
            return {"messages": sent}

    if family == "hierarchy-labels":
        with msv.demo["181L"] as view:
            return _to_plain({"messages": view._build_embedded_runtime_snapshot()})
    if family == "chain-comparison":
        import molsysmt as msm

        with msv.demo["1TCD"] as view:
            view.whole.set_representation("spacefill")
            view.active_selection.set_picking_level("atom")
            chain = sorted(int(i) for i in msm.select(view.molsys, selection="chain_index == 1"))
            order = list(range(1, len(chain), 2)) + list(range(0, len(chain), 2))
            result = msm.permute_atoms(view.molsys.extract(atom_indices=chain), order, return_report=True)
            positions = result["report"]["output_to_source_atom_indices"]
            view.set_structure_comparison(
                result["molecular_system"], label="Reordered chain B", representation="spacefill"
            )
            view.update_structure_comparison(reference_atom_pairs=[(chain[i], j) for j, i in enumerate(positions)])
            return _to_plain({"messages": view._build_embedded_runtime_snapshot(), "chain": chain})
    if family == "hierarchy-picking":
        import tempfile

        import molsysmt as msm

        with msv.demo["1TCD"] as view:
            view.whole.set_representation("spacefill")
            if not events:
                axes = msm.get(
                    view.molsys, element="atom", chain_index=True, entity_index=True, output_type="dictionary"
                )
                return _to_plain({"messages": view._build_embedded_runtime_snapshot(), **axes})
            sent = []
            view.widget.send = sent.append
            view._ready = True
            for event in events:
                sent.clear()
                view._handle_frontend_event(event)
            if events[-1]["event"] == "interaction_context_action":
                return _to_plain({"messages": sent})
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "hierarchy.msv"
                view.save_session(path)
                with msv.load_session(path) as restored:
                    return _to_plain(
                        {
                            "messages": sent,
                            "selection": restored.active_selection.info(),
                            "level": restored.active_selection.picking_level,
                        }
                    )

    source = msv.demo["pentalanine"]
    try:
        comparison = family in {"trajectory-comparison", "structure-comparison"}
        indices = list(range(9)) if comparison else [0, 8, 3]
        view = msv.new_view(source.molsys, structure_indices=indices)
    finally:
        source.close()
    try:
        if family == "trajectory-shapes":
            import numpy as np

            coordinates = msv.pyunitwizard.get_value(view.get_coordinates(), to_unit="angstroms")
            centers = coordinates[:, 0, :]
            for tag in ["refresh-point", "refresh-late"]:
                view.shapes.add_sphere(
                    structure_centers=msv.pyunitwizard.quantity(centers, "angstroms"),
                    radius="0.125 nm",
                    color="blue",
                    alpha=0.8,
                    tag=tag,
                )
            view.shapes.add_sphere(
                structures_atom_indices=[[0, 1]] * 3,
                radius="0.05 nm",
                color="red",
                tag="refresh-atoms",
            )
            return _to_plain(
                {
                    "initial_messages": view._build_embedded_runtime_snapshot(),
                    "oracle": {"point": centers, "atoms": np.mean(coordinates[:, :2, :], axis=1)},
                }
            )
        if family == "copy-styles":
            view.styles.apply(tag="ball-and-stick-element-cpk")
        else:
            view.whole.set_representation("ball-and-stick")
        if comparison:
            oracle = {}
            if family == "structure-comparison":
                view.active_selection.set_picking_level("atom")
                view.set_trajectory_comparison(8)
            initial = view._build_embedded_runtime_snapshot()
            sent = []
            view.widget.send = sent.append
            view._ready = True
            if family == "structure-comparison":
                with msv.demo["dialanine"] as reference:
                    view.set_structure_comparison(
                        reference.molsys,
                        label="Dialanine",
                        reference_atom_pairs=[(61 - i, i) for i in range(0, 22, 2)],
                    )
                    oracle["reference_coordinates"] = msv.pyunitwizard.get_value(
                        reference.get_coordinates(), to_unit="angstroms"
                    )[0]
                oracle["replacement_messages"] = sent[:]
                sent.clear()
            batches = []
            for event in events:
                if "reopen_comparison" in event:
                    view.save_session(event["reopen_comparison"])
                    with msv.load_session(event["reopen_comparison"]) as restored:
                        return _to_plain(
                            {
                                "initial_messages": restored._build_embedded_runtime_snapshot(),
                                "state": restored.export_state(),
                            }
                        )
                dispatch_panel_action(view, event)
                batches.append(sent[:])
                sent.clear()
            return _to_plain(
                {
                    "initial_messages": initial,
                    "message_batches": batches,
                    "state": view.export_state(),
                    "coordinates": msv.pyunitwizard.get_value(view.get_coordinates(), to_unit="angstroms"),
                    **oracle,
                }
            )
        view.set_figure_spec(FigureSpec(scale=1.5, background="white"))
        view.interactions.hbonds.get_buch_hbonds(name="review", structure_indices="all", distance_threshold="0.4 nm")
        view.interactions.add("review", tag="hbonds")
        if family == "copy-objects":
            view.whole.set_color("#336699")
            view.selections.add("saved", atom_indices=[4, 0])
            view.measurements.add_distance([1], [5], tag="gap")
        if family == "refinement":
            view.active_selection.set([0, 1])
            for index, tag in enumerate(["alpha-one", "alpha-two", "beta"]):
                view.regions.add(atom_indices=[index], tag=tag)
                view.selections.add(tag, atom_indices=[index])
                view.annotations.add(text=tag, atom_indices=[index], tag=tag)
                view.measurements.add_distance([index], [index + 5], tag=tag)
                view.shapes.add_sphere(atom_indices=[index], tag=tag)
            layer = view.layers.add("presentation")
            layer.attach(view.shapes.get("beta"))
        if family != "refinement":
            view.annotations.add("Coordinate focus", position="[1, 2, 3] nm", tag="absolute-note")
        initial = view._build_embedded_runtime_snapshot()  # noqa: SLF001
        transmitted = []
        original_send = view.widget.send

        def observe_send(message, buffers=None):
            transmitted.append(message)
            return original_send(message, buffers=buffers)

        view.widget.send = observe_send
        view._ready = True  # noqa: SLF001
        selection_messages = []
        if family in {"refinement", "copy-objects"}:
            # Embedded snapshots omit transient active selection. Use the real
            # runtime projection, as a live Python selection would do.
            view.active_selection.set([0, 1])
            view._sync_region_summaries_runtime()  # noqa: SLF001
            view._sync_annotation_summaries_runtime()  # noqa: SLF001
            view._sync_measurement_summaries_runtime()  # noqa: SLF001
            selection_messages.extend(transmitted)
            transmitted.clear()
        batches = []
        for event in events:
            before = len(transmitted)
            if event.get("event") == "scene_history_undo":
                view.history.undo()
            elif event.get("event") == "scene_history_redo":
                view.history.redo()
            else:
                try:
                    dispatch_panel_action(view, event)
                except Exception:
                    if family not in ("refinement", "workfiles") or not any(
                        message.get("op") == "studio_action_result" and not message["ok"]
                        for message in transmitted[before:]
                    ):
                        raise
            if family == "refinement" and event.get("action") == "set_trajectory_frame":
                # Exercise background repaint explicitly with real live summaries.
                view._sync_region_summaries_runtime()  # noqa: SLF001
                view._sync_annotation_summaries_runtime()  # noqa: SLF001
                view._sync_measurement_summaries_runtime()  # noqa: SLF001
            batches.append(transmitted[before:])
        return _to_plain(
            {"initial_messages": initial, "selection_messages": selection_messages, "message_batches": batches}
        )
    finally:
        view.close()


def main():
    for line in sys.stdin:
        request_id = None
        try:
            request = json.loads(line)
            request_id = request["id"]
            with contextlib.redirect_stdout(sys.stderr):
                result = replay(request.get("events", []), request.get("family"))
            response = {"id": request_id, "result": result}
        except Exception:
            response = {"id": request_id, "error": traceback.format_exc()}
        print(json.dumps(response, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
