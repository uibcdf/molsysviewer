"""Exercise the public source mapping and session paths before Mol* picking."""

import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

if os.environ.get("MOLSYSVIEWER_TEST_INSTALLED") != "1":
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from molsysviewer.shape_adapters import add_indexed_edges
from molsysviewer.tools.basic import extract

import molsysviewer as msv


def snapshots():
    with msv.demo["dialanine"] as seed, msv.MolSysView() as view:
        view.load(seed.molsys, selection=[2, 5, 10, 12])
        geometry = msv.IndexedEdgeGeometry(
            coordinates=(),
            atom_pairs=((2, 5), (12, 10)),
            atom_index_space="source",
            unit="nm",
            refs=({"model": "A", "residue": 7}, {"model": "B", "residue": 7}),
        )
        add_indexed_edges(view, geometry, radius="0.02 nm", tag="edges")
        initial = view._build_embedded_runtime_snapshot()
        with TemporaryDirectory() as directory, extract(view, selection=[0, 2, 3]) as subset:
            path = Path(directory) / "edges.msv"
            subset.save_session(path)
            with msv.load_session(path) as restored:
                return {"initial": initial, "reopened": restored._build_embedded_runtime_snapshot()}


if __name__ == "__main__":
    print(json.dumps(snapshots()))
