"""Compare two reopened TcTIM sets with no contact detector in the kernel."""


def notebook_cells(output, expected):
    from devtools.benchmarks.tctim_interface_fixture import make_interface_view

    for name, frames in [("primary", [4, 9, 18, 25]), ("reference", [14, 19, 28, 35])]:
        with make_interface_view(source_frames=frames) as original:
            original.save_session(output / f"{name}.msv")
    return [
        f"""
import hashlib, importlib, json
from pathlib import Path
import molsysmt as msm
import molsysviewer as msv

def check_origins():
    for name, (origin, digest) in {expected!r}.items():
        observed = Path(importlib.import_module(name).__file__).resolve()
        assert observed == Path(origin).resolve()
        assert hashlib.sha256(observed.read_bytes()).hexdigest() == digest

check_origins()
root = Path({str(output.resolve())!r})
msm.interactions.hydrophobic.get_hydrophobic_interactions = None
msm.interactions.__all__ = ()
view, peer = [msv.load_session(root / name) for name in ('primary.msv', 'reference.msv')]
assert not view.interactions.calculation_families()
view.title, peer.title = 'Primary', 'Reference'
owner = msv.Viewer(view, peer)
print("SETS_READY")
owner.show()
""",
        """
assert owner.active_view is view and peer._widget is None
peer.interactions["interface"].set_filter(structure_indices=[1, 2])
print("FILTER_CHANGED")
""",
        """
assert owner.active_view is view and peer._widget is None
assert view.player.index == peer.player.index == 0
rows = json.loads((root / "comparison.json").read_text())
assert rows == view.interactions.compare_interfaces(
    "interface", peer.interactions["interface"], group_pairs=[(0, 0), (249, 249)],
    reference_weights=[2, 1, 50, 100],
)
assert [frame["source_frame"] for frame in rows["reference"]["coverage"]] == [14, 19, 28, 35]
assert rows["pairs"][0]["reference_minus_primary"] == -0.5
assert rows["reference"]["filter"]["structure_indices"] == [1, 2]
check_origins()
owner.close()
print("VERIFIED")
""",
    ]
