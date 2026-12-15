"""Receive the archived OpenCASTp and TIM scenes without rerunning a provider."""

import json
import sys
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]

CHANNEL = "Channel 1 (OpenCASTp) · MS area 337.698 Å² · MS volume 550.176 Å³ · 2 mouths"


def edit_channel(view, mode, output):
    """Capture only live style edits and verify the same scene after recovery."""
    import molsysviewer as msv

    before = view.export_state()
    shape = view.shapes.get(CHANNEL)
    reference = shape.reference
    colors = [0x18A999, 0x8866CC] if mode == "levels" else [0x2266CC]
    alphas = [0.28, 0.6] if mode == "levels" else [0.72]
    labels = [item["label"] for item in before["legend"]["items"]]
    view.history.clear()
    sent = []
    view._ready = True
    view.widget.send = sent.append
    shape.set_colors(colors)
    shape.set_alpha(alphas if mode == "levels" else alphas[0])
    messages = list(sent)
    assert view.shapes.resolve(reference) is shape
    expected = deepcopy(before)
    options = next(item["options"] for item in expected["shapes"] if item["tag"] == CHANNEL)
    options.update(iso_colors=colors, alpha=alphas[0])
    if mode == "levels":
        options["iso_alphas"] = alphas
    assert view.export_state() == expected
    for _ in range(2):
        assert view.history.undo()
    assert view.export_state() == before
    for _ in range(2):
        assert view.history.redo()
    assert view.export_state() == expected
    sent.clear()
    view.scene.set_legend(list(zip(labels, colors, strict=True)), position="bottom-left")
    messages.extend(sent)
    for item, color in zip(expected["legend"]["items"], colors, strict=True):
        item["color"] = color
    edited = view.export_state()
    assert edited == expected
    view.save_session(output)
    with msv.load_session(output) as restored:
        assert restored.export_state() == edited

    # Rebuild only the pocket. Keep the original inputs, camera, annotation,
    # provider identity, explicit levels and clipping planes byte-for-byte.
    shape = view.shapes.resolve(reference)
    sent.clear()
    expected = deepcopy(edited)
    options = next(item["options"] for item in expected["shapes"] if item["tag"] == CHANNEL)
    if mode == "levels":
        shape.set_pocket_display(grid_spacing="0.75 angstrom", smoothing=0.7, wireframe=True, wireframe_size=1.5)
        options.update(resolution=0.75, smoothing=0.7, wireframe=True, wireframe_size=1.5)
    else:
        shape.set_pocket_display(grid_spacing="0.75 angstrom", smoothing=1.3, radius_offset="0.25 angstrom")
        options.update(grid={"resolution": 0.75, "smoothness": 1.3, "radius_offset": 0.25})
    redraw = list(sent)
    assert view.shapes.resolve(reference) is shape
    assert view.export_state() == expected
    assert view.history.undo() and view.export_state() == edited
    assert view.history.redo() and view.export_state() == expected
    # Expose the cavity without touching either mouth or the provider's shape.
    camera = expected["view"]["camera"]
    sent.clear()
    normal = [p - t for p, t in zip(camera["position"], camera["target"], strict=True)]
    view.scene.add_section(f"centroid:{CHANNEL}", normal, tag="open-channel")
    redraw.extend(sent)
    cut = view.export_state()
    assert cut == {**expected, "sections": cut["sections"]}
    assert view.history.undo() and view.export_state() == expected
    assert view.history.redo() and view.export_state() == cut
    path = output.with_name(f"display-{mode}.msv")
    view.save_session(path)
    with msv.load_session(path) as restored:
        assert restored.export_state() == cut
        reopened = restored._build_export_messages()
    return {
        "messages": messages,
        "legend": edited["legend"]["items"],
        "alphas": alphas,
        "redraw": redraw,
        "reopened": reopened,
    }


def receive(data, output, *, wall_session=None):
    sys.path.insert(0, str(ROOT))
    import molsysviewer as msv
    from molsysviewer import pyunitwizard as puw

    assert Path(msv.__file__).resolve().parent == ROOT / "molsysviewer"
    hashes = {}
    for line in (ROOT / "devguide/development_data.sha256").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        hashes[name] = digest

    scenes = {}
    with TemporaryDirectory() as work:
        modes = (
            ("solid", "wall") if wall_session is not None else ("solid", "wireframe", "levels", "wall", "comparison")
        )
        for mode in modes:
            stem = "tim-comparison" if mode == "comparison" else f"181L-{mode}"
            name = f"qualification/0.25/visual/{stem}.msv"
            path = data / name
            if sha256(path.read_bytes()).hexdigest() != hashes[name]:
                raise ValueError(f"Unexpected input bytes for {name}")
            with msv.load_session(path) as view:
                state = view.export_state()
                scene = {"sha256": hashes[name], "camera": state["view"]["camera"]}
                if mode == "comparison":
                    ref = state["view"]["trajectory_comparison"]["reference"]
                    assert ref["label"] == "Human TIM (1HTI)" and len(ref["atom_pairs"]) == 16
                    assert ref["observation"]["atom"] == "CA"
                    scene["pairs"] = ref["atom_pairs"]
                else:
                    (region,) = state["regions"]
                    (shape,) = [item for item in state["shapes"] if item["op"].startswith("add_pocket_")]
                    assert shape["tag"] == CHANNEL and region["owner"] == shape["owner"] == "opencastp"
                    assert shape["layer_tag"] == region["tag"] + "-fill"
                    atoms = region["atom_indices"]
                    assert len(set(atoms)) == len(atoms) == len(region["identity"]) == 53
                    assert state["sources"]["records"][0]["atom_map"]["runs"] == [[0, 0, 1441]]
                    shared = (
                        state["sources"],
                        region,
                        scene["camera"],
                        puw.get_value(view.get_coordinates(), to_unit="angstrom").tolist(),
                    )
                    options = shape["options"]
                    if mode == "solid":
                        baseline = shared
                        field = options["centers"], options["radii"], options["resolution"], options["smoothing"]
                    assert shared == baseline
                    if mode == "wall":
                        assert options["atom_indices"] == atoms
                        scene["mouths"] = options["mouth_atom_indices"]
                        assert len(scene["mouths"]) == 2
                        labels = ["Channel 1 wall"]
                    else:
                        assert field == (
                            options["centers"],
                            options["radii"],
                            options["resolution"],
                            options["smoothing"],
                        )
                        assert "atom_indices" not in options
                        assert bool(options.get("wireframe")) == (mode == "wireframe")
                        levels = options.get("iso_levels", [options.get("iso_level")])
                        assert levels == ([0.25, 0.5] if mode == "levels" else [0.25])
                        labels = [f"Channel 1 · iso {level}" for level in levels]
                    # The archived scenes predate these two overlays. Bind the
                    # annotation to the source atom, never to a mesh vertex.
                    view.annotations.add("Channel 1 · Asp10 O", atom_indices=[atoms[0]], tag="lining")
                    view.scene.set_legend(list(zip(labels, options["iso_colors"], strict=True)), position="bottom-left")
                    anchor = view.export_state()["annotations"][0]["anchor"]
                    assert anchor["identity"] == [region["identity"][0]] == [["A", "10", "ASP", "O"]]
                    scene.update(
                        tag=CHANNEL, atoms=atoms, region=region["tag"], legend=view.export_state()["legend"]["items"]
                    )
                before = view.export_state()
                restored = Path(work) / path.name
                view.save_session(restored)

            with msv.load_session(restored) as view:
                assert view.export_state() == before
                if mode == "comparison":
                    # The live endpoint owns its camera. Apply the saved pose
                    # explicitly after attaching the independent reference.
                    messages = view._build_embedded_runtime_snapshot()
                    messages.append({"op": "set_camera_snapshot", "snapshot": scene["camera"], "duration_ms": 0})
                else:
                    messages = view._build_export_messages()
                    assert messages[-1]["snapshot"] == scene["camera"]
                    payload = next(m["payload"] for m in messages if m["op"] == "load_molsys_payload")
                    assert [s["coordinates"] for s in payload["structures"]] == baseline[3]
                scene["messages"] = messages
                if mode in ("wall", "levels"):
                    scene["edit"] = edit_channel(view, mode, Path(work) / f"edited-{mode}.msv")
                scenes[mode] = scene
        if wall_session is not None:
            # The benchmark draws exactly the recovered cut, including the
            # region, mouth clipping, annotation and the revised wall grid.
            scene = scenes["wall"]
            edit = scene.pop("edit")
            scene.update(messages=edit["reopened"], legend=edit["legend"], alphas=edit["alphas"], redrawn=True)
            wall_session.write_bytes((Path(work) / "display-wall.msv").read_bytes())
            scenes = {"wall": scene}
    output.write_text(json.dumps(scenes, allow_nan=False))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("This probe requires Python assertions")
    receive(Path(sys.argv[1]), Path(sys.argv[2]))
