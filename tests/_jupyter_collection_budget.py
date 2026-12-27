"""Cold switches of two distinct 181L sessions on the real notebook tab strip."""

from hashlib import sha256
from pathlib import Path


def notebook_cells(output, expected):
    reference = Path("/fast_data_2/MolI/molsysviewer/local_data/qualification/pre-1.0/2026-12-24-collection-181l")
    member = reference / "reference" / "181L.msv"
    assert sha256((reference / "SHA256SUMS").read_bytes()).hexdigest() == (
        "bf4bbbcaf45f034422b3ed3a0c4f275c29512d36d1e3ea808189c47d9eb60ca8"
    )
    digest = "fc8cf78b4c70044d25267dda5111a76ccd20a655b800366979b2f19e2fd81d25"
    return [
        f"""
import hashlib, importlib.util, json, resource, sys
from pathlib import Path
import molsysviewer as msv
spec = json.loads(Path({str(output / "baseline-inputs.json")!r}).read_text())
def verify_inputs():
    for name, (origin, digest) in {expected!r}.items():
        path = Path(importlib.util.find_spec(name).origin).resolve()
        assert path == Path(origin).resolve() and hashlib.sha256(path.read_bytes()).hexdigest() == digest
        if name in sys.modules:
            assert Path(object.__getattribute__(sys.modules[name], "__dict__")["__file__"]).resolve() == path
verify_inputs()
session = Path({str(member)!r})
assert hashlib.sha256(session.read_bytes()).hexdigest() == {digest!r}
A, B = msv.load_session(session), msv.load_session(session)
assert A.molsys is not B.molsys
A.title, B.title = 'A', 'B'
owner = msv.Viewer(A, B)
owner.show()
""",
        f"""
verify_inputs()
assert A.widget.runtime_bundle_digest == B.widget.runtime_bundle_digest == spec["runtime"]
owner.close()
A.close()
B.close()
assert owner.closed and A.closed and B.closed
Path({str(output / "tab-kernel.json")!r}).write_text(json.dumps(dict(
    peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024, runtime=spec["runtime"])))
print("TABS_RELEASED")
""",
    ]
