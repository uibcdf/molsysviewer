"""Keep the real notebook authority alive for canvas-popup browser checks."""

import argparse
import asyncio
import base64
import json
import os
import sys
import traceback
from pathlib import Path

if os.environ.get("MOLSYSVIEWER_TEST_INSTALLED") != "1":
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from molsysviewer.interactions import _to_plain
from molsysviewer.runtime_contract import wrap_outbound

import molsysviewer as msv


def serve(view=None, fixture_event_handler=None, *, async_processing=False):
    if view is None:
        view = msv.new_view(msv.demo["pentalanine"].molsys, structure_indices=[0, 8, 3], controls_mode="compact")
    view.set_controls_visible(True, autohide=False, position=["top", "left"])
    sent = []
    processing = False

    def capture(content, buffers=None):
        message = {
            "content": wrap_outbound(content, view.widget.runtime_viewer_id, view.widget.runtime_session_id),
            "buffers": [base64.b64encode(memoryview(buffer)).decode("ascii") for buffer in buffers or []],
        }
        if async_processing and not processing:
            # Notebook comms deliver scheduled sends without a subsequent
            # browser request. Keep synchronous replies and unsolicited sends
            # on the same ordered stdout wire, rather than adding polling.
            print(json.dumps({"event": "widget_messages", "messages": [message]}), flush=True)
        else:
            sent.append(message)

    view.widget.send = capture

    def process_request(line):
        nonlocal processing
        request = json.loads(line)
        processing = True
        try:
            if not async_processing:
                sent.clear()
            extra = {}
            for event in request.get("events", []):
                if fixture_event_handler is not None:
                    handled = fixture_event_handler(view, event)
                    if handled:
                        if isinstance(handled, dict):
                            extra.update(handled)
                        continue
                if "mirror_fixture" in event:
                    action = event["mirror_fixture"]
                    if action == "seed":
                        view.regions.add(selection=[0, 1, 2, 3, 4], tag="mirror-region")
                        view.shapes.add_sphere(center="[3, 3, 3] nm", radius="0.3 nm", alpha=1.0, tag="mirror-sphere")
                        view.annotations.add(
                            text="Mirror label",
                            position="[0, 3, 0] nm",
                            tag="mirror-label",
                            label_style={"size_em": 2.0, "background": True, "background_opacity": 1.0},
                        )
                        view.interactions.hbonds.get_buch_hbonds(
                            name="mirror-analysis", structure_indices="all", distance_threshold="0.4 nm"
                        )
                        view.interactions.add("mirror-analysis", tag="mirror-hbonds")
                    elif action == "strip-marks":
                        import molsysmt as msm

                        groups = msm.get(view.molsys, element="atom", group_index=True)
                        extra["groups"] = _to_plain(groups)
                        first = [i for i, group in enumerate(groups) if group == groups[0]]
                        view.regions.add(atom_indices=first[:2], tag="partial")
                        view.regions.add(atom_indices=[first[0]], tag="overlap")
                        view.measurements.add_distance(first[:2], [len(groups) - 1], tag="span")
                    elif action == "strip-hide":
                        view.regions["partial"].hide()
                        view.regions["overlap"].disable()
                        view.measurements.hide("span")
                    elif action == "strip-selection":
                        extra["atoms"] = view.active_selection.atom_indices
                    elif action == "camera":
                        view.camera.set_snapshot(event["snapshot"])
                    elif action == "selection":
                        view.active_selection.set(event["indices"])
                    elif action == "fps":
                        view.player.set_fps(event["fps"])
                    elif action == "frame":
                        view.player.go_to_structure(event["index"])
                    elif action == "reorder-frames":
                        frames = event["indices"]
                        view.apply_system_edit(
                            view.molsys.extract(structure_indices=frames),
                            structure_index_map=frames,
                        )
                    elif action == "update-label":
                        view.annotations["mirror-label"].set_text("Mirror revised")
                    elif action == "hide":
                        view.regions["mirror-region"].hide()
                        view.shapes["mirror-sphere"].hide()
                        view.annotations["mirror-label"].hide()
                    elif action == "show":
                        view.regions["mirror-region"].show()
                        view.shapes["mirror-sphere"].show()
                        view.annotations["mirror-label"].show()
                    else:
                        raise ValueError(f"Unknown mirror fixture action: {action}")
                elif "review_traits" in event:
                    # This is the notebook's normal trait synchronization,
                    # separate from its custom-message channel.
                    for trait, value in event["review_traits"].items():
                        setattr(view.widget, trait, value)
                else:
                    view._widget_message_callback(view.widget, event, [])
            # A real close disposes the widget comm and its child models. The
            # fixture authority stays alive to observe cancellation, without
            # trying to serialize disposed widget references afterward.
            state = {} if view.closed else _to_plain(view.widget.get_state(drop_defaults=False))
            result = {"messages": list(sent), "traits": state, **extra}
            sent.clear()
            print(json.dumps({"id": request["id"], "result": result}), flush=True)
        except Exception:
            print(json.dumps({"id": request["id"], "error": traceback.format_exc()}), flush=True)
        finally:
            processing = False

    async def process_async():
        # The same authority receives each event on its owning loop. Reading
        # stdin must not block capture deadlines or wait for a save Future.
        # The bridge closes stdin on cleanup; EOF joins this owned reader when
        # asyncio.run shuts down its executor, including on Proactor platforms.
        while line := await asyncio.to_thread(sys.stdin.readline):
            process_request(line)

    try:
        if async_processing:
            asyncio.run(process_async())
        else:
            for line in sys.stdin:
                process_request(line)
    finally:
        view.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--serve", action="store_true")
    parser.add_argument("--async-transport", action="store_true")
    parser.add_argument("--session", type=Path)
    args = parser.parse_args()
    serve(msv.load_session(args.session) if args.session else None, async_processing=args.async_transport)
