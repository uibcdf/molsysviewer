"""Run self-contained user guides as written, with one namespace per page.

Each guide with Python blocks must have a test route. Host-specific examples
get static checks here and their own runtime checks where indicated.
"""

from __future__ import annotations

import ast
import asyncio
import json
import re
import runpy
import subprocess
import sys
import warnings
from contextlib import ExitStack
from inspect import CO_COROUTINE
from pathlib import Path, PurePosixPath, PureWindowsPath

import pytest

ROOT = Path(__file__).resolve().parents[1]

# Each page runs in order, including its assertions and its prerequisites.
EXECUTABLE_PAGES = (
    "docs/content/user/cookbook/addon_workspace_workbench.md",
    "docs/content/user/cookbook/anisotropy_ellipsoids.md",
    "docs/content/user/cookbook/channel_tube.md",
    "docs/content/user/cookbook/movie_recipes.md",
    "docs/content/user/cookbook/panel_mode_notebook.md",
    "docs/content/user/cookbook/pharmacophore_overlay.md",
    "docs/content/user/cookbook/pocket_blob.md",
    "docs/content/user/cookbook/pocket_surface.md",
    "docs/content/user/cookbook/workbench_scientific_workflow.md",
    "docs/content/user/demo_systems/catalog.md",
    "docs/content/user/demo_systems/index.md",
    "docs/content/user/export/session.md",
    "docs/content/user/export/state.md",
    "docs/content/user/introduction/configuration.md",
    "docs/content/user/introduction/migrating_to_0_22.md",
    "docs/content/user/introduction/molsysmt.md",
    "docs/content/user/introduction/units.md",
    "docs/content/user/introduction/what.md",
    "docs/content/user/movie/playback.md",
    "docs/content/user/overlays/labels.md",
    "docs/content/user/overlays/measurements.md",
    "docs/content/user/overlays/shapes/anisotropy.md",
    "docs/content/user/overlays/shapes/channels.md",
    "docs/content/user/overlays/shapes/index.md",
    "docs/content/user/overlays/shapes/links.md",
    "docs/content/user/overlays/shapes/meshes.md",
    "docs/content/user/overlays/shapes/pharmacophore.md",
    "docs/content/user/overlays/shapes/pockets.md",
    "docs/content/user/overlays/shapes/spheres.md",
    "docs/content/user/overlays/shapes/vectors.md",
    "docs/content/user/overlays/trajectory_plot.md",
    "docs/content/user/representations/styles.md",
    "docs/content/user/representations/types.md",
    "docs/content/user/scene_management/atom_masking.md",
    "docs/content/user/scene_management/layers.md",
    "docs/content/user/scene_management/regions.md",
    "docs/content/user/scene_management/reset_and_cleanup.md",
    "docs/content/user/scene_management/selections.md",
    "docs/content/user/scene_management/tags.md",
    "docs/content/user/scene_management/visibility.md",
    "docs/content/user/scene_management/whole.md",
    "docs/content/user/tools/basic/concatenate_structures.md",
    "docs/content/user/tools/basic/copy.md",
    "docs/content/user/tools/basic/extract.md",
    "docs/content/user/tools/basic/merge.md",
    "docs/content/user/troubleshooting/docs_embeds.md",
    "docs/content/user/troubleshooting/performance.md",
    "docs/content/user/troubleshooting/selection_issues.md",
    "docs/content/user/troubleshooting/viewer_not_loading.md",
    "docs/content/user/viewer/panel_mode.md",
    "docs/content/user/viewer/studio.md",
)
# Use the files printed in each guide in a fresh interpreter. Registrations
# and configuration must not leak into other tests.
FILE_BACKED_PAGES = (
    "cookbook/addon_development.md",
    "introduction/addons.md",
    "introduction/project_configuration.md",
    "overlays/interactions.md",
    "representations/user_presets.md",
)

# These pages need their own host or external inputs. Their code
# still participates in the syntax, API and deprecation checks.
SPECIAL_PAGES = {
    "cookbook/figure_export_workbench.md": "Live camera, image capture and supplied illustration files",
    "movie/export.md": "Offline HTML below, live renderer and encoders for media",
    "movie/timeline.md": "Authoring below, connected renderer for preview and live rebase",
    "viewer/collections.md": "Real displays and draw acknowledgements in test_collection_documentation_in_jupyterlab",
}


def test_every_python_guide_has_a_receiving_route():
    guide = ROOT / "docs/content/user"
    pages = {p.relative_to(guide).as_posix() for p in guide.rglob("*.md") if _blocks(p)}
    executable = {(ROOT / p).relative_to(guide).as_posix() for p in EXECUTABLE_PAGES}
    assert not executable.intersection(FILE_BACKED_PAGES)
    assert not executable.union(FILE_BACKED_PAGES).intersection(SPECIAL_PAGES)
    assert pages == executable.union(FILE_BACKED_PAGES, SPECIAL_PAGES)


BLOCK = re.compile(r"^```python\n(.*?)^```", re.MULTILINE | re.DOTALL)
DIRECTIVE_BLOCK = re.compile(r"^```\{code-block\} python\n(?::[^\n]+\n)*\n(.*?)^```", re.MULTILINE | re.DOTALL)


def test_live_state_example_has_an_explicit_host_and_actual_kernel_owner():
    """A connected-renderer cell cannot be received by a headless exec."""
    owner = ROOT / "tests/_jupyter_live_capture.py"
    source = runpy.run_path(str(owner))["_documented_live_state"](ROOT)
    code = compile(source, "state.md#live-state-capture", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    assert code.co_flags & CO_COROUTINE
    assert source.strip() == "await view.save_state_async(path)"
    receiving = owner.read_text(encoding="utf-8")
    assert "_documented_live_state(root)!r" in receiving
    assert "await eval(code, {'view': view, 'path': path})" in receiving
    assert any(
        relative == "docs/content/user/export/state.md" and block == source
        for relative, _, block in _documentation_blocks()
    ), "Live-cell examples must still participate in the global deprecated-API guard."
    # Keep every ordinary page block in the headless gate; only the explicitly
    # named live cell travels to the real Jupyter/kernel/browser owner.
    assert source not in _blocks(ROOT / "docs/content/user/export/state.md")


def _blocks(page: Path) -> list[str]:
    return [match.group(1) for match in BLOCK.finditer(page.read_text(encoding="utf-8"))]


@pytest.fixture
def run_cell(tmp_path, monkeypatch):
    """Keep one namespace per page and retire each view, including reassigned ones."""
    import molsysviewer as msv

    monkeypatch.chdir(tmp_path)
    for name in ("viewer_mode", "panel_mode_style"):
        monkeypatch.setattr(msv.config, name, getattr(msv.config, name))
    namespace = {}
    tracked = set()
    with msv.pyunitwizard.context(), ExitStack() as views, ExitStack() as collections, warnings.catch_warnings():
        if "dummy" not in msv.addons.available():
            views.callback(msv.addons.unregister, "dummy")
        warnings.simplefilter("error", UserWarning)
        warnings.simplefilter("error", DeprecationWarning)

        def execute(block, location):
            try:
                code = compile(block, location, "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
                if code.co_flags & CO_COROUTINE:
                    asyncio.run(eval(code, namespace))
                else:
                    exec(code, namespace)
            except Exception as error:
                pytest.fail(f"{location} failed:\n{block}\n{type(error).__name__}: {error}")
            finally:
                for obj in namespace.values():
                    if isinstance(obj, (msv.View, msv.Viewer)) and id(obj) not in tracked:
                        tracked.add(id(obj))
                        stack = collections if isinstance(obj, msv.Viewer) else views
                        stack.callback(obj.close)
            return namespace

        yield execute


def test_documented_movie_authoring_and_offline_export(tmp_path, run_cell):
    """Follow the timeline until the first live capture. Export its independent tracks."""
    guide = ROOT / "docs/content/user/movie"
    timeline = (guide / "timeline.md").read_text(encoding="utf-8")
    authoring, live = timeline.split("### Capturing and restoring the baseline", 1)
    assert "await view.movie.capture_baseline_async" in live
    for number, match in enumerate(BLOCK.finditer(authoring), start=1):
        source = match.group(1)
        namespace = run_cell(source, f"timeline.md#{number}")
        if 'view.save_session("work.msv")' in source:
            exported = run_cell(_blocks(guide / "export.md")[0], "export.md#offline")
            assert Path(exported["result"]["path"]).is_file()
    assert (tmp_path / "movie.html").is_file()
    assert not namespace["view"].closed
    assert namespace["view"].movie.duration_ms == 2000


@pytest.mark.parametrize("relative", EXECUTABLE_PAGES)
def test_the_page_runs_as_written(relative, run_cell):
    """Run the page in order, promoting user and deprecation warnings to errors."""
    blocks = _blocks(ROOT / relative)
    assert blocks, f"{relative} has no python blocks; remove it from the list"
    for number, block in enumerate(blocks, start=1):
        run_cell(block, f"{relative}#{number}")


@pytest.mark.parametrize("relative", FILE_BACKED_PAGES)
def test_guide_with_companion_files(relative, tmp_path):
    guide = ROOT / "docs/content/user"
    page = guide / relative
    blocks = _blocks(page)
    if relative == "cookbook/addon_development.md":
        (tmp_path / "molsysviewer_myaddon.py").write_text(blocks.pop(0), encoding="utf-8")
        config = next(i for i, block in enumerate(blocks) if block.startswith("ADDONS_ENABLED ="))
        (tmp_path / "_molsysviewer.py").write_text(blocks.pop(config), encoding="utf-8")
        # The recipe starts a new kernel before switching registration methods.
        split = next(i for i, block in enumerate(blocks) if "addons.register_module(" in block)
        sessions = [blocks[:split], blocks[split:]]
    else:
        sessions = [blocks]
        if relative.startswith("introduction/"):
            project = _blocks(guide / "introduction/project_configuration.md")[0]
            (tmp_path / "_molsysviewer.py").write_text(project, encoding="utf-8")
            if relative.endswith("/project_configuration.md"):
                assert blocks.pop(0) == project
        elif relative == "representations/user_presets.md":
            for extension in ("yaml", "json"):
                sample = page.read_text(encoding="utf-8").split(f"```{extension}\n", 1)[1].split("```", 1)[0]
                (tmp_path / f"presets.{extension}").write_text(sample, encoding="utf-8")
        else:
            for filename in ("contact_timeline.py", "tctim_interface_figure.py"):
                recipe = guide / "cookbook" / filename
                (tmp_path / recipe.name).write_bytes(recipe.read_bytes())

    for number, session in enumerate(sessions):
        script = tmp_path / f"{page.stem}_{number}.py"
        script.write_text("\n".join(session), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-B", "-Werror::UserWarning", "-Werror::DeprecationWarning", str(script)],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=90,
        )
        assert result.returncode == 0, result.stdout + result.stderr


def test_troubleshooting_shows_the_markup_for_the_documented_page():
    import molsysviewer as msv

    page = ROOT / "docs/content/user/troubleshooting/docs_embeds.md"
    scene = ROOT / "docs/_static/views/demo_1TCD.html"
    markup = msv.tools.embed_iframe(str(scene), path=str(page), height="640px")
    assert f"```html\n{markup}\n```" in page.read_text(encoding="utf-8")


def test_every_documented_page_is_reachable_from_a_toctree():
    """A page nobody links is a page nobody reads, whatever it says.

    The check reads the `toctree` block rather than the whole file. Searching the file for
    the stem passes on prose: `export/index.md` opens with "the current state of a
    viewer", which made `state` look listed while it was not — caught by mutating the
    toctree and watching this pass.
    """
    missing = []
    targets = [*EXECUTABLE_PAGES, *(f"docs/content/user/{p}" for p in (*FILE_BACKED_PAGES, *SPECIAL_PAGES))]
    for relative in targets:
        page = Path(relative)
        if page.stem == "index":
            index, target = ROOT / page.parent.parent / "index.md", f"{page.parent.name}/index"
        else:
            index, target = ROOT / page.parent / "index.md", page.stem
        assert index.exists(), f"{page.parent} has no index"

        text = index.read_text(encoding="utf-8")
        assert "```{toctree}" in text, f"{index} has no toctree"
        block = text.split("```{toctree}", 1)[1].split("```", 1)[0]
        entries = {line.strip() for line in block.splitlines() if line.strip()}
        if not {target, target + ".md"}.intersection(entries):
            missing.append(relative)

    assert missing == [], f"pages not listed in their section's toctree: {missing}"


# --- no documented example teaches a deprecated call -------------------------------
#
# Live-host examples also participate without launching a browser here.

SUBJECT = re.compile(r'^(?:The |the )?[\'"`]?([A-Za-z_][\w.]*)[\'"`]?(\(\.\.\.\)|\(\))?(?: parameter)? is deprecated')


def _deprecations() -> tuple[set[str], dict[str, set[str]]]:
    """Read what is deprecated out of the source, rather than restating it here.

    A hand-written list is a second place to forget: it would still be describing today's
    deprecations after the next one is added. Every `DeprecationWarning` in the package
    names its subject in the first words of its message, so the message is the declaration.

    A warning raised straight from the function body deprecates the **function**; one
    raised under a condition deprecates an **argument** of the function it sits in — the
    distinction matters because `add_set_alpha_spheres(centers=...)` is correct while
    `add_sphere(centers=...)` is not, and a check on the bare name `centers` flags 59
    correct examples.
    """
    callables: set[str] = set()
    keywords: dict[str, set[str]] = {}

    for path in sorted((ROOT / "molsysviewer").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for function in ast.walk(tree):
            if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            unconditional = {
                id(call)
                for statement in function.body
                if isinstance(statement, ast.Expr)
                for call in ast.walk(statement)
            }
            for node in ast.walk(function):
                if not isinstance(node, ast.Call):
                    continue
                if not ast.unparse(node.func).endswith("warn"):
                    continue
                if "DeprecationWarning" not in ast.unparse(node):
                    continue
                if not node.args or not isinstance(node.args[0], ast.Constant):
                    continue
                match = SUBJECT.match(str(node.args[0].value).strip())
                assert match, (
                    f"{path.relative_to(ROOT)}: a deprecation message must open with what it "
                    f"deprecates, or nothing can tell the documentation about it: "
                    f"{node.args[0].value!r}"
                )
                name = match.group(1).split(".")[-1]
                if id(node) in unconditional and name == function.name:
                    callables.add(name)
                elif not function.name.startswith("_"):
                    # A private helper's deprecated argument is only reachable through a
                    # public method that also declares it, and those are already whole
                    # deprecated functions (`add_label`, `set_group_index`). Attributing it
                    # to the helper would name something no example can call.
                    keywords.setdefault(function.name, set()).add(name)

    return callables, keywords


def _relative_document_path(page, root=ROOT):
    """Use one document identity on every native host."""
    return page.relative_to(root).as_posix()


@pytest.mark.parametrize("path_class,prefix", [(PurePosixPath, "/checkout"), (PureWindowsPath, "D:/checkout")])
def test_documentation_identity_is_independent_of_native_path_separators(path_class, prefix):
    root = path_class(prefix)
    for name in ["docs/content/user/export/state.md", "docs/content/showcase/quickstart.ipynb"]:
        assert _relative_document_path(root / name, root) == name


def _documentation_blocks() -> list[tuple[str, int, str]]:
    """Python examples from the README, landing page and guides, with source locations."""
    blocks = []
    for page in [ROOT / "README.md", *sorted((ROOT / "docs" / "content").rglob("*.md"))]:
        relative = _relative_document_path(page)
        text = page.read_text(encoding="utf-8")
        matches = sorted([*BLOCK.finditer(text), *DIRECTIVE_BLOCK.finditer(text)], key=lambda match: match.start())
        for number, match in enumerate(matches, 1):
            blocks.append((relative, number, match.group(1)))
    for notebook in [ROOT / "docs/index.ipynb", *sorted((ROOT / "docs" / "content").rglob("*.ipynb"))]:
        relative = _relative_document_path(notebook)
        document = json.loads(notebook.read_text(encoding="utf-8"))
        for number, cell in enumerate(document.get("cells", []), 1):
            if cell.get("cell_type") == "markdown":
                text = "".join(cell.get("source", []))
                for pattern in (BLOCK, DIRECTIVE_BLOCK):
                    blocks.extend((relative, number, match.group(1)) for match in pattern.finditer(text))
                continue
            if cell.get("cell_type") != "code":
                continue
            # `!rm …` and `%timeit …` are IPython, not python, and never a library call.
            # Dropped line by line rather than by cell, because a cell that opens with a
            # comment and then shells out is still mostly python worth checking.
            source = "\n".join(
                line
                for line in "".join(cell.get("source", [])).splitlines()
                if not line.lstrip().startswith(("!", "%"))
            )
            if not source.strip():
                continue
            blocks.append((relative, number, source))
    return blocks


def test_notebook_show_is_the_last_expression():
    """Jupyter renders the returned widget only as the last expression in a cell."""
    misplaced = []
    for relative, number, source in _documentation_blocks():
        for node in ast.parse(source).body[:-1]:
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                name = ast.unparse(node.value.func)
                if re.fullmatch(r"(?:view(?:_[A-Z])?|viewer)\.show", name):
                    misplaced.append(f"{relative}, block {number}: {name}")
    assert not misplaced, "\n".join(misplaced)


def test_documented_panel_mode_literals_are_accepted():
    from molsysviewer._private.exceptions import ArgumentError

    from molsysviewer import View

    rejected = []
    with View() as view:
        for relative, number, source in _documentation_blocks():
            for node in ast.walk(ast.parse(source)):
                if not isinstance(node, ast.Call) or ast.unparse(node.func) != "view.set_panel_mode":
                    continue
                panel = next((keyword.value for keyword in node.keywords if keyword.arg == "panel"), None)
                if panel is None and node.args:
                    panel = node.args[0]
                if not isinstance(panel, ast.Constant) or panel.value is Ellipsis:
                    continue
                try:
                    view.set_panel_mode(panel.value, expanded=True)
                except ArgumentError:
                    rejected.append(f"{relative}, block {number}: {ast.unparse(panel)}")
    assert not rejected, "documented panel modes rejected by the public API:\n" + "\n".join(rejected)


def test_no_documented_example_calls_a_deprecated_api():
    """What the documentation shows is what a reader will write.

    `scene_management/selections.md` taught `view.selections[tag].add_label(text=...)`,
    which delegates to the deprecated `annotations.add_label` — so the page was telling
    readers to write a call the library itself asks them to stop writing. The receiver is
    deliberately ignored: that example's deprecation was one delegation away from the name
    that carries it.

    Killed by restoring the `add_label(...)` line in that page, and by re-spelling
    `add_sphere(center=…)` as `centers=`.
    """
    callables, keywords = _deprecations()
    assert callables, "no deprecated callable was found; the derivation has stopped working"

    found = []
    for relative, number, source in _documentation_blocks():
        try:
            tree = ast.parse(source)
        except SyntaxError as error:
            pytest.fail(
                f"{relative}, block {number} is not valid python, so nothing can check what "
                f"it teaches:\n{source}\n{error}"
            )
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            called = ast.unparse(node.func).split(".")[-1]
            if called in callables:
                found.append(f"{relative}, block {number}: {called}() is deprecated")
            for keyword in node.keywords:
                if keyword.arg in keywords.get(called, ()):
                    found.append(f"{relative}, block {number}: {called}({keyword.arg}=…) is deprecated")

    assert found == [], "documented examples use deprecated APIs:\n" + "\n".join(found)
