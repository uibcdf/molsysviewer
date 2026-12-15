"""Recover the frozen TopoMT and OpenCASTp scenes without executing either add-on."""

import json
import sys
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[4]
DIRECTORY = "qualification/pre-1.0/2026-12-15-channel-picks"


def receive(data, output):
    sys.path.insert(0, str(ROOT))
    import molsysviewer as msv

    assert Path(msv.__file__).resolve().parent == ROOT / "molsysviewer"
    hashes = {}
    for line in (ROOT / "devguide/development_data.sha256").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        hashes[name] = digest
    scenes = []
    for stem, counts in (("branched", [1, 3, 14, 25, 25]), ("181L", [8, 16])):
        name = f"{DIRECTORY}/{stem}.msv"
        path = data / name
        if sha256(path.read_bytes()).hexdigest() != hashes[name]:
            raise ValueError(f"Unexpected input bytes for {name}")
        # Use the saved records as the oracle, independently of the importer.
        with ZipFile(path) as archive:
            saved = json.loads(archive.read("state.json"))
        with msv.load_session(path) as view:
            assert view.export_state() == saved, stem
            shapes = [s["options"] for s in saved["shapes"] if "entity_refs" in s["options"]]
            assert sorted(len(s["entity_refs"]) for s in shapes) == counts
            scenes.append(dict(name=stem, shapes=shapes, messages=view._build_export_messages()))
    output.write_text(json.dumps(scenes, allow_nan=False))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("This probe requires Python assertions")
    receive(Path(sys.argv[1]), Path(sys.argv[2]))
