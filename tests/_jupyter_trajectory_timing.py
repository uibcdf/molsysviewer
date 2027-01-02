"""A non-monotonic sample of real pentalanine for the linked plot and region probe."""

import hashlib
from pathlib import Path


def notebook_cells(output, expected):
    hashes = {k: hashlib.sha256(Path(v).read_bytes()).hexdigest() for k, v in expected.items()}
    return [
        f"""
import hashlib, importlib, json, os
from importlib.metadata import version
from pathlib import Path
import molsysviewer as msv
import molsysmt as msm
import numpy as np
from packaging.version import Version

def origins():
    paths = {{k: str(Path(importlib.import_module(k).__file__).resolve()) for k in {expected!r}}}
    assert paths == {expected!r}
    hashes = {{k: hashlib.sha256(Path(v).read_bytes()).hexdigest() for k,v in paths.items()}}
    assert hashes == {hashes!r}
    assert Version(msv.pyunitwizard.__version__) == Version(version('pyunitwizard')) >= Version('0.29.8')
    return hashes

origins()
path = Path(msv.systems.pentalanine.path)
indices = [0, 8, 3, 25, 100, 500, 1000, 1500, 2500, 3500]
system = msm.convert(str(path), to_form='molsysmt.MolSys', structure_indices=indices)
view = msv.new_view(system)
puw = msv.pyunitwizard
xyz = puw.get_value(view.get_coordinates(), to_unit='angstroms')
times = puw.get_value(system.structures.time, to_unit='ps').tolist()
values = np.linalg.norm(xyz[:, 0] - xyz[:, 5], axis=1).tolist()
view.trajectory_plot.show(values, x=times, tag='distance', x_label='Time (ps)', y_label='Distance (Å)')
region = view.regions.add(selection='atom_index > 0 within 0.45 nm without pbc of atom_index==0', tag='near')
# Measure the full sequence even if the first scientific lookup is cold.
view._dynamic_region_evaluation_budget_ms = 1000.0
region.mode = 'dynamic'
view.set_trajectory_comparison(2)
def evidence():
    return dict(pid=os.getpid(), hashes=origins(), runtime=view.widget.runtime_bundle_digest,
                source=hashlib.sha256(path.read_bytes()).hexdigest(), frames=indices, times=times,
                xyz=xyz.tolist(), values=values, atoms=view.molsys.get_n_atoms(), id=view.id,
                names=list(system.topology.atoms.atom_name), units=puw.__version__,
                pyunitwizard_metadata=version('pyunitwizard'), budget_ms=view._dynamic_region_evaluation_budget_ms)
def witness():
    return dict(index=view.player.index, atoms=list(region.atom_indices), mode=region.mode,
                cache=[i for uid,i in view._dynamic_region_cache if uid==region.uid])
view.show()
"""
    ]
