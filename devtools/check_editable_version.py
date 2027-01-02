"""Check the active editable installation against this checkout before recording evidence."""

import json
from importlib.metadata import Distribution, distribution
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import versioningit
from packaging.version import Version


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
    units = msv.pyunitwizard
    metadata = distribution("pyunitwizard")
    print(f"PyUnitWizard {units.__file__} ({units.__version__}), distribution {metadata.version}")
    if not Version(units.__version__) == Version(metadata.version) >= Version("0.29.8"):
        raise SystemExit("Check the PyUnitWizard installation and import paths before recording results.")
    return expected


def check_session_version():
    import molsysviewer as msv

    expected = check_editable_version()
    with TemporaryDirectory(prefix="msv-version-") as folder, msv.demo["181L"] as view:
        # An optional reader can change the metadata search path on first load.
        check_editable_version()
        path = Path(folder) / "181L.msv"
        view.save_session(path)
        with ZipFile(path) as archive:
            recorded = json.loads(archive.read("manifest.json"))["molsysviewer"]
        if recorded != expected:
            raise SystemExit(f"Session records {recorded} instead of {expected}.")
        with msv.load_session(path) as restored:
            if restored.export_state()["sources"]["binding"] != view.export_state()["sources"]["binding"]:
                raise SystemExit("The recovered session has a different molecular binding.")
            check_editable_version()
        print(f"181L session verified ({recorded})")


if __name__ == "__main__":
    check_session_version()
