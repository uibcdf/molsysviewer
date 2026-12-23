"""Fresh-kernel Studio walkthrough with a relocated documentation figure."""

import runpy
from pathlib import Path

_RECIPE = Path(__file__).resolve().parents[1] / "docs/content/user/cookbook/tctim_interface_figure.py"


def prepare_figure(output):
    """Produce outside Jupyter and remove the original path before the kernel starts."""
    recipe = runpy.run_path(str(_RECIPE))
    original = output / "original"
    png = recipe["create"](original)
    received = original.rename(output / "received")
    assert not png.exists() and (received / png.name).is_file()


def notebook_cells(output, expected):
    return [
        "import molsysviewer as msv",
        f"""
import hashlib
import importlib.util
import json
from pathlib import Path
import molsysmt as msm
import numpy as np

for name, origin in {expected!r}.items():
    assert Path(importlib.util.find_spec(name).origin).resolve() == Path(origin).resolve()

out = Path({str(output)!r})
source = Path(msm.systems["T4 lysozyme L99A"]["181l.bcif.gz"])
assert source.is_file()
(out / "source.json").write_text(json.dumps(str(source.resolve())))
msv.addons.register(msv.AddonSpec(name="studio-review"))
view = msv.MolSysView()
view.scene.set_background("dark")
view
""",
        """
# The historical plot input is unknown. Exercise the result card with
# a reproducible series from the structure loaded by the user interface.
xyz = msm.pyunitwizard.get_value(msm.get(view.molsys, coordinates=True), to_unit="angstrom")[0]
distances = np.linalg.norm(xyz[1:257] - xyz[0], axis=1)
assert len(xyz) == 1441 and len(distances) == 256 and np.all(np.isfinite(distances))
points = [dict(key=f"atom-{i}", label=f"Atom {i}", value=float(d)) for i, d in enumerate(distances, 1)]
events = []
def inspect_point(event):
    events.append(event["key"])
    return {"message": "Received " + event["key"]}

view.addons.enable("studio-review")
plots = view.addons.manager.result_plots
card = plots.show("studio-review", points, inspect_point, title="181L distances", y_label="Distance (Å)")
print("STUDIO_PLOT")
""",
        """
assert events == ["atom-256"], events
view.whole.set_representation("spacefill")
print("STUDIO_PICK")
""",
        """
view.whole.set_representation("cartoon")
print("STUDIO_CARTOON")
""",
        """
selection = view.active_selection
assert selection.picking_level == "atom"
[picked] = selection.atom_indices
view.annotations.add(text="Picked atom", atom_indices=[picked], tag="picked")
print("STUDIO_LABEL")
""",
        f"""
import runpy
recipe = runpy.run_path({str(_RECIPE)!r})
[png] = (out / "received").glob("*.png")
assert not (out / "original").exists()
record = recipe["verify"](png)
assert record["n_contacts"] == 103 and len(record["residues"]) == 68
assert record["max_distance_error_angstrom"] < 2e-5
assert view.active_selection.atom_indices == [picked]
receipt = dict(atom=int(picked), point=events, atoms=len(xyz), contacts=record["n_contacts"],
               source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
               residues=len(record["residues"]), error_angstrom=record["max_distance_error_angstrom"],
               session_sha256=record["session_sha256"])
(out / "studio-kernel.json").write_text(json.dumps(receipt, allow_nan=False))
print("STUDIO_DONE")
""",
    ]
