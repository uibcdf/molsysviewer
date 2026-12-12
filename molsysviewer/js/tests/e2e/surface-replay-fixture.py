"""Receive the archived OpenCASTp and TIM scenes without rerunning a provider."""

import json
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]

CHANNEL = "Channel 1 (OpenCASTp) · MS area 337.698 Å² · MS volume 550.176 Å³ · 2 mouths"


def receive(data, output):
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
        for mode in ("solid", "wireframe", "levels", "wall", "comparison"):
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
                scenes[mode] = scene
    output.write_text(json.dumps(scenes, allow_nan=False))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("This probe requires Python assertions")
    receive(Path(sys.argv[1]), Path(sys.argv[2]))
