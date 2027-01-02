"""Real Studio tab choices, a stale reply and the lifetime of a copied structure."""


def notebook_cells(output, expected):
    return [
        f"""
import hashlib
import importlib
from pathlib import Path
import numpy as np
import molsysviewer as msv

def check_origins():
    for name, (origin, digest) in {expected!r}.items():
        observed = Path(importlib.import_module(name).__file__).resolve()
        assert observed == Path(origin).resolve()
        assert hashlib.sha256(observed.read_bytes()).hexdigest() == digest

check_origins()
view, empty = msv.demo['dialanine'], msv.View()
other, source = msv.demo['dialanine'], msv.demo['pentalanine']
view.title = "Primary"
other.title = source.title = "Trial"
source.player.go_to_structure(2)
owner = msv.Viewer(view, empty, other, source)
owner.show()
""",
        """
previous = view.export_state()['view']['trajectory_comparison']
assert previous['reference']['observation']['source_tab'] == 3
source.player.go_to_structure(5)
print("CHANGED")
""",
        """
assert previous == view.export_state()['view']['trajectory_comparison']
assert owner.active_view is view and source.player.index == 5
print("REJECTED")
""",
        """
frozen = view.export_state()['view']['trajectory_comparison']
assert frozen['structure_index'] == 8 and not frozen['sync_cameras']
assert source.player.index == 5 and source._widget is None
ref = frozen['reference']
assert ref['observation']['source_tab'] == 4 and ref['atom_pairs'] == []
record, = ref['observation']['source_maps']
assert record['structure_map']['runs'] == [[0, 0, source.player.n_structures]]
structure, = ref['payload']['structures']
np.testing.assert_allclose(structure['coordinates'],
    msv.pyunitwizard.get_value(source.get_coordinates(), to_unit='angstroms')[8])
source.close()
other.close()
assert owner.views == (view, empty)
assert view.export_state()['view']['trajectory_comparison'] == frozen
check_origins()
print("SOURCE_CLOSED")
""",
        """
assert 'trajectory_comparison' not in view.export_state()['view']
owner.close()
view.close()
empty.close()
print("RETIRED")
""",
        """
import molsysmt as msm
view = msv.demo["181L"]
view.title = "181L"
view.whole.set_representation("cartoon")
shift = msv.pyunitwizard.quantity([1, -2, 0.5], "nm")
translated = msm.structure.translate(view.molsys, translation=shift)
order = list(reversed(range(1441)))
permuted = msm.permute_atoms(translated, order, return_report=True)
assert permuted["report"]["output_to_source_atom_indices"].tolist() == order
source = msv.new_view(permuted["molecular_system"])
source.title = "Translated"
owner = msv.Viewer(view, source)
owner.show()
""",
        """
comparison = view.export_state()["view"]["trajectory_comparison"]
ref = comparison["reference"]
assert ref["representation"] == "spacefill"
assert ref["atom_pairs"] == [[i, 1440 - i] for i in range(1441)]
assert comparison["sync_cameras"] is True
original = msv.pyunitwizard.get_value(view.get_coordinates(), to_unit="angstroms")[0]
np.testing.assert_allclose(ref["payload"]["structures"][0]["coordinates"], original[order] + [10, -20, 5])
source.close()
view.whole.set_representation("line")
check_origins()
print("MAPPED")
""",
        f"""
project = Path({str(output)!r}) / "comparison.msvp"
await owner.save_project_async(project)
print("SAVED")
""",
        """
unlinked = view.export_state()["view"]["trajectory_comparison"]
assert unlinked["reference"] == {**ref, "atom_pairs": []}
assert not unlinked["sync_cameras"]
owner.close()
view.close()
print("UNLINKED")
""",
        """
restored = msv.load_project(project)
member, = restored.views
saved = member.export_state()["view"]
pair = saved["trajectory_comparison"]
assert pair["reference"] == ref and pair["sync_cameras"] is False
assert not np.allclose(saved["camera"]["position"], pair["reference_camera"]["position"])
check_origins()
restored.show()
""",
        """
selected, = member.active_selection.atom_indices
left, right = pair["reference"]["atom_pairs"][selected]
assert selected == left == order[right] and left != right
print(f"SELECTED {left} FROM {right}")
""",
        """
restored.close()
member.close()
check_origins()
print("CLOSED")
""",
    ]
