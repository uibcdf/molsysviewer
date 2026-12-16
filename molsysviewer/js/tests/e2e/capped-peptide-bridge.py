"""One real solvated peptide through both wire formats and a saved explicit style."""

import json
import sys
from pathlib import Path

from molsysviewer.loaders.array_native_molsys import serialize_array_native_molsys
from molsysviewer.loaders.json_molsys import serialize_json_molsys

import molsysviewer as msv

with msv.demo["chicken_villin_HP35"] as view:
    payload = serialize_json_molsys(view.molsys)
    array = serialize_array_native_molsys(view.molsys)
    assert array.metadata["atoms"] == payload["atoms"]
    assert array.metadata["bonds"] == payload["bonds"]
    view.whole.set_representation("ball-and-stick")
    path = Path(sys.argv[1]) / "hp35.msv"
    view.save_session(path)
    with msv.load_session(path) as recovered:
        restored = recovered._build_embedded_runtime_snapshot()
    print(json.dumps(dict(payload=payload, axes=array.arrays[0].ravel().tolist(), restored=restored)))
