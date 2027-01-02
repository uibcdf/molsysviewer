"""Check the active editable installation against this checkout before recording evidence."""

from importlib.metadata import Distribution, distribution
from pathlib import Path

import versioningit


def check_editable_version():
    import molsysviewer as msv

    root = Path(__file__).resolve().parents[1]
    expected = versioningit.get_version(project_dir=root, fallback=False)
    module = Path(msv.__file__).resolve()
    installed = distribution("molsysviewer")
    versions = {"module": msv.__version__, "distribution": installed.version}
    local = root / "molsysviewer.egg-info"
    if local.exists():
        versions[str(local)] = Distribution.at(local).version
    print(f"Checkout {root} ({expected})")
    print(f"Module {module}")
    for name, value in versions.items():
        print(f"{name} {value}")
    if module != root / "molsysviewer" / "__init__.py":
        raise SystemExit("MolSysViewer was imported from a different checkout.")
    if any(value != expected for value in versions.values()):
        raise SystemExit("Refresh the editable installation and start a fresh kernel before recording results.")
    return expected


if __name__ == "__main__":
    check_editable_version()
