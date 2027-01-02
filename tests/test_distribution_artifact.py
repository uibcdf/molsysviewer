from __future__ import annotations

import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path

import yaml
from devtools.audit_dependency_contract import _requirements as _conda_dependencies_by_name
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

import molsysviewer as molsysviewer_package

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_RUNTIME_DEPENDENCIES = {
    "aiohttp",
    "anywidget",
    "argdigest",
    "depdigest",
    "molsysmt",
    "numpy",
    "packaging",
    "pyunitwizard",
    "smonitor",
    "traitlets",
}
REQUIRED_RUNTIME_RESOURCES = {
    "molsysviewer/VARELA_ROUND_OFL.txt",
    "molsysviewer/remote_protocol.json",
    "molsysviewer/runtime_actions.json",
    "molsysviewer/viewer.js",
}
REQUIRED_RUNTIME_VERSION_FLOORS = {
    "aiohttp": "3.10",
    "argdigest": "0.13.0",
    "molsysmt": "0.23.0",
    "pyunitwizard": "0.29.8",
}


def _dependency_names(requirements: list[str]) -> set[str]:
    return {canonicalize_name(Requirement(item).name) for item in requirements}


def _dependencies_by_name(requirements: list[str]) -> dict[str, Requirement]:
    parsed = (Requirement(item) for item in requirements)
    return {canonicalize_name(item.name): item for item in parsed}


def _conda_run_dependencies(recipe: str) -> set[str]:
    match = re.search(r"(?ms)^requirements:\n.*?^  run:\n(?P<body>(?:    .*\n)+)", recipe)
    assert match is not None, "The conda recipe has no requirements.run block"
    names = set()
    for line in match.group("body").splitlines():
        item = line.strip()
        if not item.startswith("- "):
            continue
        name = re.split(r"[ <>=!]", item[2:].split("#", 1)[0].strip(), maxsplit=1)[0]
        names.add(canonicalize_name(name))
    return names


def _copy_wheel_source(destination: Path) -> None:
    shutil.copy2(ROOT / "pyproject.toml", destination / "pyproject.toml")
    shutil.copy2(ROOT / "README.md", destination / "README.md")
    shutil.copy2(ROOT / "LICENSE", destination / "LICENSE")
    shutil.copytree(
        ROOT / "molsysviewer",
        destination / "molsysviewer",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "node_modules", "viewer.js.map"),
    )


def test_distribution_manifests_name_runtime_dependencies_and_resources():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    wheel_dependencies = _dependency_names(pyproject["project"]["dependencies"])
    assert REQUIRED_RUNTIME_DEPENDENCIES <= wheel_dependencies

    package_data = set(pyproject["tool"]["setuptools"]["package-data"]["molsysviewer"])
    assert {
        "remote_protocol.json",
        "runtime_actions.json",
        "viewer.js",
        "VARELA_ROUND_OFL.txt",
    } <= package_data

    recipe = (ROOT / "devtools" / "conda-build" / "meta.yaml").read_text(encoding="utf-8")
    assert REQUIRED_RUNTIME_DEPENDENCIES <= _conda_run_dependencies(recipe)


def test_runtime_and_optional_feature_requirements_have_inclusive_floors():
    """Unbounded providers must not silently reenter maintained runtime metadata."""
    import tomllib

    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    groups = {"runtime": project["dependencies"]}
    groups.update({name: values for name, values in project["optional-dependencies"].items() if name != "dev"})
    for group, values in groups.items():
        for raw in values:
            requirement = Requirement(raw)
            assert any(spec.operator == ">=" for spec in requirement.specifier), (group, raw)
            assert all(spec.operator == ">=" for spec in requirement.specifier), (
                "A runtime restriction needs an explicit incompatibility review and guard update",
                group,
                raw,
            )


def test_nglview_is_not_a_hard_viewer_dependency():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    recipe = (ROOT / "devtools" / "conda-build" / "meta.yaml").read_text(encoding="utf-8")

    assert "nglview" not in _dependency_names(pyproject["project"]["dependencies"])
    assert "nglview" not in _conda_run_dependencies(recipe)


def test_the_conda_recipe_stays_noarch_and_agrees_with_requires_python():
    """Two invariants that failed silently once each.

    `noarch: python` is what makes one artefact serve every interpreter. Before it, the
    workflow built a 3.11/3.12/3.13 matrix and the channel still ended up with no 3.13
    build at all -- twelve places for one to go missing, and nothing that noticed. Adopted
    2026-09-02 in coordination with the MolSysMT maintainers, who depend on this package
    and were blocked by exactly that gap (uibcdf/molsysmt#195).

    The complete supported interval is checked against `requires-python` because a noarch
    package must not silently widen either bound.
    """
    recipe = (ROOT / "devtools" / "conda-build" / "meta.yaml").read_text(encoding="utf-8")
    assert re.search(r"(?m)^\s*noarch:\s*python\s*$", recipe), (
        "the conda recipe is no longer noarch; one artefact per interpreter and platform "
        "is how the channel came to have no 3.13 build"
    )

    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    requires_python = pyproject["project"]["requires-python"]
    requirements = recipe.split("requirements:\n", 1)[1]
    host, run_and_beyond = requirements.split("  run:\n", 1)
    run = run_and_beyond.split("test:\n", 1)[0]
    expected_python = rf"(?m)^\s*-\s+python\s+{re.escape(requires_python)}\s*$"
    assert re.search(expected_python, host), (
        f"pyproject requires-python is {requires_python!r}; the recipe host must constrain "
        f"python {requires_python} so conda-build cannot select an interpreter the package refuses"
    )
    assert re.search(expected_python, run), (
        f"pyproject requires-python is {requires_python!r}; the recipe runtime must constrain "
        f"python {requires_python} so the published package cannot claim an interpreter the wheel refuses"
    )


def test_every_floor_the_wheel_declares_survives_into_the_conda_recipe():
    """Derived, not enumerated: the pair above pins two floors by name, and four others
    had quietly gone missing from the recipe while `pyproject.toml` still declared them.

    A conda user could therefore resolve `smonitor` below 0.13.0 and import a build whose
    catalog classes take their arguments in the other order -- the wheel refused that
    combination and the conda package accepted it. Enumerating floors is what let the
    drift happen, so this asks the manifests about each other instead.

    Reported against a sibling package as uibcdf/molsysmt#193 before it was noticed here.
    """
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    wheel_requirements = _dependencies_by_name(pyproject["project"]["dependencies"])
    recipe = (ROOT / "devtools" / "conda-build" / "meta.yaml").read_text(encoding="utf-8")

    missing = []
    for name, requirement in wheel_requirements.items():
        floor = next((spec.version for spec in requirement.specifier if spec.operator == ">="), None)
        if floor is None:
            continue
        if not re.search(rf"(?m)^\s*-\s+{re.escape(name)}\s+>={re.escape(floor)}\b", recipe):
            missing.append(f"{name}>={floor}")

    assert missing == [], (
        "the conda recipe does not carry these floors that pyproject.toml declares, so "
        f"conda would resolve combinations the wheel refuses: {missing}"
    )


def _environments_installed_without_deps() -> dict[str, set[str]]:
    """Environment file -> the workflows that install this package into it with `--no-deps`."""
    environments: dict[str, set[str]] = {}
    for workflow in sorted((ROOT / ".github" / "workflows").glob("*.y*ml")):
        text = workflow.read_text(encoding="utf-8")
        if "pip install . --no-deps" not in text:
            continue
        for path in re.findall(r"(?m)^\s*environment-file:\s*(\S+)\s*$", text):
            environments.setdefault(path, set()).add(workflow.name)
    return environments


def test_every_environment_installed_without_deps_carries_the_runtime_dependencies():
    """`pip install . --no-deps` means the environment file is the only thing that brings the
    runtime dependencies in, so it must carry every one `pyproject.toml` declares, floors
    included.

    Both halves failed on hosted CI (uibcdf/molsysviewer#88). `test_env.yaml` lacked
    `aiohttp`, so four remote test modules died at import. It also listed `molsysmt` with
    no floor, so the solver quietly picked 0.12.0 on 3.11 and 3.12 -- nine months older
    than the `>=0.23.0` this package declares -- and the jobs ran against it. Carrying the
    floor turns that into a solve failure that names the missing release.

    Derived from the workflows rather than enumerated, so an environment that starts being
    installed this way is checked without anyone remembering to add it here.
    """
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    wheel_requirements = _dependencies_by_name(pyproject["project"]["dependencies"])
    environments = _environments_installed_without_deps()
    assert "devtools/conda-envs/test_env.yaml" in environments, (
        "the workflow scan no longer finds the test environment; the check below would pass on nothing"
    )

    missing = {}
    for path, workflows in environments.items():
        text = (ROOT / path).read_text(encoding="utf-8")
        for name, requirement in wheel_requirements.items():
            floor = next((spec.version for spec in requirement.specifier if spec.operator == ">="), None)
            spec = rf">={re.escape(floor)}\b" if floor else r"(?=[\s<>=!]|$)"
            if not re.search(rf"(?m)^\s*-\s+{re.escape(name)}\s*{spec}", text):
                missing.setdefault(f"{path} (used by {', '.join(sorted(workflows))})", []).append(
                    f"{name}>={floor}" if floor else name
                )

    assert missing == {}, (
        "these environments receive the package with --no-deps and do not carry what "
        f"pyproject.toml declares: {missing}"
    )


def test_distribution_manifests_bound_the_shared_alias_contract():
    """A resolver-valid dependency set must also be import-compatible.

    ArgDigest 0.12.0 rejects self-aliases. MolSysMT 0.12.0 still exposed the identity
    entry ``constraints -> constraints``, and MolSysViewer imports that alias catalogue
    while constructing its own caller-scoped tables. With no floors in either manifest,
    the resolver admitted a combination that failed during ``import molsysviewer``.
    """
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    wheel_requirements = _dependencies_by_name(pyproject["project"]["dependencies"])

    recipe = (ROOT / "devtools" / "conda-build" / "meta.yaml").read_text(encoding="utf-8")
    for dependency, floor in REQUIRED_RUNTIME_VERSION_FLOORS.items():
        assert str(wheel_requirements[dependency].specifier) == f">={floor}"
        assert re.search(
            rf"(?m)^\s*-\s+{re.escape(dependency)}\s+>={re.escape(floor)}\s*$",
            recipe,
        ), f"the Conda recipe does not require {dependency}>={floor}"


def test_built_wheel_imports_from_packaged_runtime_manifest(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    _copy_wheel_source(source)

    dist = tmp_path / "dist"
    build_result = subprocess.run(
        [sys.executable, "-m", "build", "--wheel", "--no-isolation", "--outdir", str(dist)],
        cwd=source,
        capture_output=True,
        text=True,
    )
    assert build_result.returncode == 0, (
        f"wheel build failed (exit {build_result.returncode}):\n"
        f"stdout:\n{build_result.stdout}\nstderr:\n{build_result.stderr}"
    )
    wheels = list(dist.glob("*.whl"))
    assert len(wheels) == 1
    wheel = wheels[0]

    with zipfile.ZipFile(wheel) as archive:
        members = set(archive.namelist())
        assert REQUIRED_RUNTIME_RESOURCES <= members
        assert not any(name.startswith("molsysviewer/js/") for name in members)
        metadata_paths = [name for name in members if name.endswith(".dist-info/METADATA")]
        assert len(metadata_paths) == 1
        metadata = BytesParser().parsebytes(archive.read(metadata_paths[0]))
        wheel_dependencies = _dependency_names(metadata.get_all("Requires-Dist", []))
        assert REQUIRED_RUNTIME_DEPENDENCIES <= wheel_dependencies
        assert metadata["License-Expression"] == "MIT"
        assert "LICENSE" in metadata.get_all("License-File", [])
        license_members = [name for name in members if name.endswith(".dist-info/licenses/LICENSE")]
        assert len(license_members) == 1
        assert archive.read(license_members[0]) == (ROOT / "LICENSE").read_bytes()
        font_notice = "molsysviewer/VARELA_ROUND_OFL.txt"
        assert archive.read(font_notice) == (ROOT / font_notice).read_bytes()

    site = tmp_path / "site"
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--no-deps", "--target", str(site), str(wheel)],
        check=True,
        capture_output=True,
        text=True,
    )
    check_script = """
import json
from importlib.resources import files
from pathlib import Path

import molsysviewer
from molsysviewer.runtime_contract import ACTION_CATEGORIES

site = Path(__import__('os').environ['MSV_TEST_SITE']).resolve()
package = Path(molsysviewer.__file__).resolve()
assert package.is_relative_to(site), (package, site)
manifest = files('molsysviewer').joinpath('runtime_actions.json')
data = json.loads(manifest.read_text(encoding='utf-8'))
assert data['actions']
assert ACTION_CATEGORIES == data['actions']
"""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(site)
    env["MSV_TEST_SITE"] = str(site)
    subprocess.run(
        [sys.executable, "-c", check_script],
        cwd=tmp_path,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )


def test_declared_build_tools_support_spdx_on_every_no_isolation_route():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert project["project"]["license"] == "MIT"
    assert project["project"]["license-files"] == ["LICENSE"]
    declarations = [_dependencies_by_name(project["build-system"]["requires"])["setuptools"]]
    for filename in ("test_env.yaml", "test_source_pair_py314.yaml", "build_env.yaml"):
        dependencies = yaml.safe_load((ROOT / "devtools/conda-envs" / filename).read_text())["dependencies"]
        declarations.append(_conda_dependencies_by_name(dependencies)["setuptools"])
    recipe = (ROOT / "devtools/conda-build/meta.yaml").read_text()
    host = recipe.split("  host:\n", 1)[1].split("  run:\n", 1)[0]
    declarations.append(_dependencies_by_name(re.findall(r"^\s*-\s*(setuptools[^\n]*)", host, re.M))["setuptools"])
    for requirement in declarations:
        assert Version("77.0.3") in requirement.specifier
        assert Version("76.1.0") not in requirement.specifier
    assert "license_file: LICENSE" in recipe


def test_source_archive_and_rebuilt_wheel_preserve_license_metadata_and_notices(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    _copy_wheel_source(source)
    dist = tmp_path / "sdist"
    build = subprocess.run(
        [sys.executable, "-m", "build", "--sdist", "--no-isolation", "--outdir", str(dist)],
        cwd=source,
        capture_output=True,
        text=True,
    )
    assert build.returncode == 0, build.stdout + build.stderr
    archives = list(dist.glob("*.tar.gz"))
    assert len(archives) == 1
    unpacked = tmp_path / "unpacked"
    with tarfile.open(archives[0]) as archive:
        archive.extractall(unpacked, filter="data")
    directories = list(unpacked.iterdir())
    assert len(directories) == 1
    restored = directories[0]
    assert (restored / "LICENSE").read_bytes() == (ROOT / "LICENSE").read_bytes()
    metadata = BytesParser().parsebytes((restored / "PKG-INFO").read_bytes())
    assert metadata["License-Expression"] == "MIT"
    assert "LICENSE" in metadata.get_all("License-File", [])
    rebuilt = tmp_path / "rebuilt"
    build = subprocess.run(
        [sys.executable, "-m", "build", "--wheel", "--no-isolation", "--outdir", str(rebuilt)],
        cwd=restored,
        capture_output=True,
        text=True,
    )
    assert build.returncode == 0, build.stdout + build.stderr
    wheels = list(rebuilt.glob("*.whl"))
    assert len(wheels) == 1
    with zipfile.ZipFile(wheels[0]) as archive:
        names = archive.namelist()
        metadata_name = next(name for name in names if name.endswith(".dist-info/METADATA"))
        metadata = BytesParser().parsebytes(archive.read(metadata_name))
        assert metadata["License-Expression"] == "MIT"
        assert "LICENSE" in metadata.get_all("License-File", [])
        notice = next(name for name in names if name.endswith(".dist-info/licenses/LICENSE"))
        assert archive.read(notice) == (ROOT / "LICENSE").read_bytes()
        font = "molsysviewer/VARELA_ROUND_OFL.txt"
        assert archive.read(font) == (ROOT / font).read_bytes()
        assert REQUIRED_RUNTIME_RESOURCES <= set(names)


def test_every_declared_console_script_resolves():
    """A declared entry point that imports nothing is only discovered by a user.

    `pip install` writes the launcher from `pyproject.toml` without ever importing the
    target, so a module that moves or is renamed leaves a command on the user's PATH that
    fails at the first invocation, with no test and no build step objecting.

    This was reported as a defect against `molsysviewer-qt`, whose target reads
    `molsysviewer.standalone_qt:main`, on the evidence that `molsysviewer/standalone_qt.py`
    is not in the tree. It is not: the module became the package `standalone_qt/`, and the
    entry point resolves. Nothing had checked either way, which is the real finding.
    """
    scripts = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["scripts"]

    assert scripts, "no console scripts are declared"

    for command, target in sorted(scripts.items()):
        module_name, separator, attribute = target.partition(":")
        assert separator, f"{command} declares {target!r} without an attribute"

        module = importlib.import_module(module_name)
        entry = getattr(module, attribute, None)

        assert callable(entry), (
            f"the {command!r} console script points at {target!r}, which does not resolve to a callable"
        )


def test_every_publicly_exported_name_resolves():
    """`__all__` is a promise, and the lazy re-exports here can break it silently.

    `create_standalone_qt0_window` and `launch_standalone_qt0` import their real
    implementation inside the function body, so a missing target raises only when someone
    calls them. Listing a name that cannot be produced is the packaging defect; calling
    each one is not this test's business.
    """
    missing = [name for name in molsysviewer_package.__all__ if not hasattr(molsysviewer_package, name)]

    assert missing == [], f"names in __all__ that do not resolve: {missing}"


SUPPORTED_PYTHON_VERSIONS = ("3.11", "3.12", "3.13", "3.14")
#: Public core admission and its generated badge are frozen by policy-v1.5.10.
PUBLIC_PYTHON_VERSIONS = SUPPORTED_PYTHON_VERSIONS
#: Routine development and single-version jobs follow the suite target.
RECOMMENDED_PYTHON_VERSION = "3.14"


def _matrix_versions(workflow: str, pattern: str) -> set[str]:
    text = (ROOT / ".github" / "workflows" / workflow).read_text(encoding="utf-8")
    return set(re.findall(pattern, text))


def _source_pair_cells() -> set[tuple[str, str]]:
    """Inspect the actual default of the explicitly bounded JSON matrix."""
    workflow = yaml.load(
        (ROOT / ".github/workflows/ci-python-314-source-pair.yaml").read_text(encoding="utf-8"),
        Loader=yaml.BaseLoader,
    )
    expression = workflow["jobs"]["source-pair"]["strategy"]["matrix"]["cfg"]
    prefix, suffix = "${{ fromJSON('", "')[inputs.platform || 'all'] }}"
    assert expression.startswith(prefix) and expression.endswith(suffix)
    matrices = json.loads(expression[len(prefix) : -len(suffix)])
    default = workflow["on"]["workflow_dispatch"]["inputs"]["platform"]["default"]
    assert default == "all"
    return {(cfg["os"], cfg["python-version"]) for cfg in matrices[default]}


def test_the_published_python_matrix_is_the_one_we_actually_test():
    """Candidate metadata must match the required source-test coverage.

    They had drifted in both directions at once: `requires-python` and the classifiers
    advertised 3.10 while CI tested only 3.11 and 3.12 — and the conda workflow *built and
    published* a 3.10 artifact that no test job ever ran. Meanwhile 3.13, the version
    development happens on, appeared in none of them, so `>=3.10` let users install it
    untested.

    A wheel classifier is a promise about what was verified. This is what makes it one.
    """
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = pyproject["project"]

    classifiers = {
        classifier.rsplit(" ", 1)[1]
        for classifier in project["classifiers"]
        if classifier.startswith("Programming Language :: Python :: 3.")
    }
    assert classifiers == set(SUPPORTED_PYTHON_VERSIONS)

    # The interval must be exactly the tested minors: neither an older floor nor an
    # untested future interpreter may enter the published claim.
    ceiling = f"3.{int(max(SUPPORTED_PYTHON_VERSIONS).split('.')[1]) + 1}"
    assert project["requires-python"] == f">={min(SUPPORTED_PYTHON_VERSIONS)},<{ceiling}"

    tested = _matrix_versions("CI.yaml", r'python-version:\s*"(3\.\d+)"')
    # Routine installed-dependency CI covers every minor itself. A separate
    # source-pair feasibility lane cannot stand in for its 3.14 cells.
    assert {version for _platform, version in _source_pair_cells()} == {"3.14"}
    assert tested == set(SUPPORTED_PYTHON_VERSIONS), (
        f"the test matrices run {sorted(tested)} against candidate {sorted(SUPPORTED_PYTHON_VERSIONS)}"
    )

    # Since 2026-09-02 conda publishes one noarch artefact instead of one per
    # interpreter, so the workflow no longer carries a matrix to compare against. What
    # bounds the published claim now is the recipe's own constraint, and it must bound it:
    # an open `>=3.11` would offer the package to 3.14 the day it exists, which is the
    # drift described above with a different mechanism.
    recipe = (ROOT / "devtools" / "conda-build" / "meta.yaml").read_text(encoding="utf-8")
    lowest = min(SUPPORTED_PYTHON_VERSIONS)
    ceiling = f"3.{int(max(SUPPORTED_PYTHON_VERSIONS).split('.')[1]) + 1}"
    assert re.search(rf"(?m)^\s*-\s+python\s+>={re.escape(lowest)},<{re.escape(ceiling)}\s*$", recipe), (
        f"the conda recipe must constrain python >={lowest},<{ceiling} so the noarch "
        f"artefact claims exactly the tested set {sorted(SUPPORTED_PYTHON_VERSIONS)}"
    )


def test_every_supported_version_is_tested_on_linux_and_macos_with_windows_314():
    """A matrix that publishes a version is not the same as one that exercises it.

    Pinned separately because the counts can agree while a cell is missing: dropping one
    macOS row leaves the set of versions unchanged.
    """

    def cells(workflow):
        text = (ROOT / ".github" / "workflows" / workflow).read_text(encoding="utf-8")
        return set(re.findall(r'os:\s*(\S+?),\s*python-version:\s*"(3\.\d+)"', text))

    expected_main = {
        (operating_system, version)
        for operating_system in ("ubuntu-latest", "macos-15")
        for version in SUPPORTED_PYTHON_VERSIONS
    }
    expected_pair = {(operating_system, "3.14") for operating_system in ("ubuntu-latest", "macos-15", "windows-2025")}
    # Assert each owner separately: the source pair must not conceal a missing
    # regular Linux/macOS 3.14 cell.
    assert cells("CI.yaml") == expected_main
    assert _source_pair_cells() == expected_pair


def test_python_314_source_pair_uses_exact_provider_commit_without_metadata_bypass():
    """The source gate is reproducible but remains distinct from package admission."""
    workflow = (ROOT / ".github" / "workflows" / "ci-python-314-source-pair.yaml").read_text(encoding="utf-8")
    assert "repository: uibcdf/molsysmt" in workflow
    assert "inputs.molsysmt_sha" in workflow
    # Exact scientific source baseline; public package qualification remains separate.
    assert workflow.count("${{ inputs.molsysmt_sha || 'bde4e73bb815dc70d7a1ef562ee9b2fd79409fbe' }}") == 4
    assert "^[0-9a-f]{40}$" in workflow
    assert "git -C molsysmt-source rev-parse HEAD" in workflow
    assert "--ignore-requires-python" not in workflow
    assert "python -m pip check" in workflow
    assert '--receptor=ci -m "not qt_runtime" tests/' in workflow

    environment = yaml.safe_load((ROOT / "devtools/conda-envs/test_source_pair_py314.yaml").read_text(encoding="utf-8"))
    dependencies = _conda_dependencies_by_name(environment["dependencies"])
    for name, floor, previous in (
        ("smonitor", "0.16.0", "0.15.99"),
        ("pyunitwizard", "0.29.8", "0.29.7"),
        ("argdigest", "0.14.0", "0.13.99"),
        ("depdigest", "0.15.1", "0.15.0"),
    ):
        assert Version(floor) in dependencies[name].specifier
        assert Version(previous) not in dependencies[name].specifier
    assert Version("22.0") in dependencies["nodejs"].specifier
    assert Version("26.0") not in dependencies["nodejs"].specifier


def test_scientific_test_environments_include_rdkit():
    """Real chemical fixtures must collect in both hosted routes and local development."""
    for filename in ("test_env.yaml", "test_source_pair_py314.yaml", "development_env.yaml"):
        environment = yaml.safe_load((ROOT / "devtools/conda-envs" / filename).read_text(encoding="utf-8"))
        dependencies = _conda_dependencies_by_name(environment["dependencies"])
        assert "rdkit" in dependencies, f"{filename} cannot import the real interaction-family fixtures"


def test_amber_test_environments_include_openmm():
    """Complementary prmtop/inpcrd tests use the provider's OpenMM-backed forms."""
    for filename in ("test_env.yaml", "test_source_pair_py314.yaml", "development_env.yaml"):
        environment = yaml.safe_load((ROOT / "devtools/conda-envs" / filename).read_text(encoding="utf-8"))
        dependencies = _conda_dependencies_by_name(environment["dependencies"])
        assert "openmm" in dependencies, f"{filename} cannot load the real complementary AMBER fixture"


def test_hosted_gates_can_select_the_exact_coordinated_staging_candidate():
    """The dependency cycle must be testable before either package reaches `main`.

    MolSysMT is a hard dependency of MolSysViewer and its Conda package depends back on
    MolSysViewer. A normal push must keep using the public channel, while a deliberate
    dispatch must be able to put staging first and pin the agreed MolSysMT candidate.
    Otherwise the only way to make hosted CI green would be an unvalidated publication.
    """
    for workflow_name in ("CI.yaml", "CI_qt_experimental.yaml", "CI_e2e.yaml", "docs-notebooks.yaml"):
        path = ROOT / ".github" / "workflows" / workflow_name
        text = path.read_text(encoding="utf-8")
        workflow = yaml.safe_load(text)
        setup_steps = [
            step
            for job in workflow["jobs"].values()
            for step in job["steps"]
            if step.get("uses") == "mamba-org/setup-micromamba@v3.2.1"
        ]

        assert re.search(r"(?ms)^\s{2}workflow_dispatch:\n\s{4}inputs:\n\s{6}use_staging:", text)
        triggers = workflow.get("on", workflow.get(True))
        assert triggers["workflow_dispatch"]["inputs"]["molsysmt_version"]["required"] is True
        assert setup_steps, f"{workflow_name} no longer creates a Conda environment"
        for step in setup_steps:
            condarc = step["with"]["condarc"]
            create_args = step["with"]["create-args"]
            assert "uibcdf/label/staging" not in condarc
            assert "\n  - uibcdf\n" in condarc
            assert "inputs.use_staging && '--override-channels" in create_args
            assert "--channel uibcdf/label/staging --channel uibcdf --channel conda-forge" in create_args
            if workflow_name == "CI_e2e.yaml":
                assert "inputs.use_staging && (steps.staged-provider.outputs.spec" in create_args
            else:
                assert "inputs.use_staging && format('molsysmt={0}', inputs.molsysmt_version)" in create_args


def test_e2e_uses_the_hosted_browser_it_checks():
    """The E2E harness must not download a browser it never launches."""
    path = ROOT / ".github" / "workflows" / "CI_e2e.yaml"
    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
    steps = workflow["jobs"]["e2e"]["steps"]
    verify_steps = [step for step in steps if step.get("name") == "Verify hosted Chrome"]
    run_steps = [step for step in steps if step.get("run") == "npm run test:e2e:core"]

    assert len(verify_steps) == len(run_steps) == 1
    assert steps.index(verify_steps[0]) < steps.index(run_steps[0])
    assert "/usr/bin/google-chrome --version" in verify_steps[0]["run"]
    assert run_steps[0]["env"]["PW_CHROMIUM_BIN"] == "/usr/bin/google-chrome"
    assert run_steps[0]["name"] == "Run core E2E tests"
    assert "inputs.e2e_lane == 'core'" in run_steps[0]["if"]
    remote_steps = [step for step in steps if step.get("run") == "npm run test:e2e:remote-portable"]
    assert len(remote_steps) == 1
    assert "workflow_dispatch" in remote_steps[0]["if"]
    assert not any("playwright install" in step.get("run", "") for step in steps)


def test_staged_core_selects_and_records_the_exact_molsysmt_archive():
    workflow = yaml.safe_load((ROOT / ".github/workflows/CI_e2e.yaml").read_text(encoding="utf-8"))
    inputs = workflow.get("on", workflow.get(True))["workflow_dispatch"]["inputs"]
    assert {"molsysmt_filename", "molsysmt_sha256"} <= inputs.keys()
    steps = {step["name"]: index for index, step in enumerate(workflow["jobs"]["e2e"]["steps"]) if "name" in step}
    assert (
        steps["Select exact staged MolSysMT archive"]
        < steps["Setup conda env"]
        < steps["Verify exact staged MolSysMT archive"]
        < steps["Run core E2E tests"]
        < steps["Preserve hosted core provider receipt"]
    )
    ordered = workflow["jobs"]["e2e"]["steps"]
    verify = ordered[steps["Verify exact staged MolSysMT archive"]]
    assert "inputs.use_staging && inputs.e2e_lane == 'core'" in verify["if"]
    receipt = ordered[steps["Preserve hosted core provider receipt"]]
    assert f"steps.{verify['id']}.outcome == 'success'" in receipt["if"]
    assert receipt["with"]["name"] == "hosted-core-provider-attempt-${{ github.run_attempt }}"
    assert receipt["with"]["if-no-files-found"] == "error"


def test_hosted_python_suite_installs_its_build_and_example_requirements():
    """The hosted suite must provision what its wheel, JS, README, and Styler tests use."""
    env_path = ROOT / "devtools" / "conda-envs" / "test_env.yaml"
    env = yaml.safe_load(env_path.read_text(encoding="utf-8"))
    dependencies = _dependency_names(env["dependencies"])
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    build_requirements = _dependency_names(pyproject["build-system"]["requires"])

    assert build_requirements <= dependencies
    assert {"python-build", "mdtraj", "jinja2"} <= dependencies
    node_specifier = _dependencies_by_name(env["dependencies"])["nodejs"].specifier
    assert Version("22.0") in node_specifier
    assert Version("26.0") not in node_specifier
    # The public 0.23.0 provider lacks native #431; keep its strict examples
    # on the received pandas baseline until a repaired public file is qualified.
    pandas_specifier = _dependencies_by_name(env["dependencies"])["pandas"].specifier
    assert Version("2.3.3") in pandas_specifier
    assert Version("3.1.0") not in pandas_specifier

    workflow_path = ROOT / ".github" / "workflows" / "CI.yaml"
    workflow = yaml.safe_load(workflow_path.read_text(encoding="utf-8"))
    steps = workflow["jobs"]["test"]["steps"]
    test_index = next(index for index, step in enumerate(steps) if step.get("name") == "Run tests")
    npm_steps = [
        index
        for index, step in enumerate(steps)
        if step.get("working-directory") == "molsysviewer/js" and "npm ci" in step.get("run", "")
    ]
    assert npm_steps and min(npm_steps) < test_index


def test_source_receiving_can_select_a_distinct_validated_pandas_version():
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci-python-314-source-pair.yaml").read_text())
    # YAML 1.1 may interpret the unquoted workflow key 'on' as True.
    events = workflow.get("on", workflow.get(True))
    option = events["workflow_dispatch"]["inputs"]["pandas_version"]
    assert option["type"] == "string" and option["default"] == "2.3.3"
    steps = workflow["jobs"]["source-pair"]["steps"]
    create_index = next(i for i, step in enumerate(steps) if "environment-file" in step.get("with", {}))
    assert "inputs.pandas_version" in steps[create_index]["with"]["create-args"]
    validations = [
        step
        for step in steps[:create_index]
        if "PANDAS_VERSION" in step.get("env", {}) and "PANDAS_VERSION" in step.get("run", "")
    ]
    assert len(validations) == 1
    assert "inputs.pandas_version" in validations[0]["env"]["PANDAS_VERSION"]


def test_the_recommended_version_is_the_one_the_single_version_jobs_use():
    """One cell of the matrix does the work nobody repeats, and the docs are built once.

    Which version those land on is a statement about what we recommend, so it should not
    be left wherever it happened to be when the matrix last changed. The API resolver, the
    JS suite and the coverage upload run on one cell; the documentation is rendered by one
    environment.
    """
    assert RECOMMENDED_PYTHON_VERSION in SUPPORTED_PYTHON_VERSIONS

    ci = (ROOT / ".github" / "workflows" / "CI.yaml").read_text(encoding="utf-8")
    gated = set(re.findall(r"matrix\.cfg\.python-version == '(3\.\d+)'", ci))
    assert gated == {RECOMMENDED_PYTHON_VERSION}, (
        f"single-cell CI steps run on {sorted(gated)}, not the recommended version"
    )

    for path in (
        "devtools/conda-envs/development_env.yaml",
        "devtools/conda-envs/docs_env.yaml",
        ".github/workflows/sphinx_docs_to_gh_pages.yaml",
        ".github/workflows/CI_e2e.yaml",
    ):
        text = (ROOT / path).read_text(encoding="utf-8")
        found = set(re.findall(r"python=(3\.\d+)", text))
        assert found == {RECOMMENDED_PYTHON_VERSION}, f"{path} pins {sorted(found)}"


def test_the_readme_badge_says_what_we_support():
    """The badge is the first compatibility claim anyone reads, and nothing checked it.

    It said 3.10 | 3.11 | 3.12 — a version we never tested, and missing the one we
    recommend.
    """
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    match = re.search(r"badge/Python-(3\.\d+(?:%20%7C%20\d+\.\d+)*)-", readme)

    assert match is not None, "the README has no Python badge"
    advertised = tuple(match.group(1).replace("%20%7C%20", " ").split())

    assert set(PUBLIC_PYTHON_VERSIONS) <= set(SUPPORTED_PYTHON_VERSIONS)
    assert advertised == PUBLIC_PYTHON_VERSIONS


def test_ruff_targets_the_floor_rather_than_the_recommendation():
    """`target-version` tells ruff which syntax it may assume, so it is the minimum.

    It was `py312` against a floor of 3.11 — which lets ruff rewrite code into something
    the oldest supported interpreter cannot parse. This is the one setting in the repo
    that must *not* follow the recommended version.
    """
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    target = pyproject["tool"]["ruff"]["target-version"]

    assert target == "py" + min(SUPPORTED_PYTHON_VERSIONS).replace(".", "")
