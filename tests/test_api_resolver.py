import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "api_resolver.py"


def _run_resolver(corpus: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(corpus)],
        check=False,
        capture_output=True,
        text=True,
    )


def test_api_resolver_accepts_live_view_api(tmp_path):
    (tmp_path / "valid.md").write_text(
        "```python\nview.regions.tags()\nviewer.View()\n```\n",
        encoding="utf-8",
    )

    result = _run_resolver(tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "0 unresolved" in result.stdout


def test_api_resolver_rejects_dead_view_api(tmp_path):
    (tmp_path / "invalid.py").write_text(
        "view.player.set_frame_range(0, 10)\n",
        encoding="utf-8",
    )

    result = _run_resolver(tmp_path)

    assert result.returncode == 1
    assert "view.player.set_frame_range" in result.stdout


def test_api_resolver_checks_notebook_cells_with_ipython_magics(tmp_path):
    notebook = {
        "cells": [
            {
                "cell_type": "code",
                "source": ["%matplotlib inline\n", "view.player.missing_method()\n"],
            }
        ]
    }
    (tmp_path / "invalid.ipynb").write_text(json.dumps(notebook), encoding="utf-8")

    result = _run_resolver(tmp_path)

    assert result.returncode == 1
    assert "view.player.missing_method" in result.stdout


def test_collection_and_view_are_distinct_in_notebooks_and_myst(tmp_path):
    (tmp_path / "guide.md").write_text(
        "```{code-block} python\n:caption: In Jupyter\n\n"
        "await viewer.activate_view_async(view_A)\nviewer.project_dirty\n"
        "view_A.whole.hide()\nview_A.activate_view(view_B)\nviewer.whole.hide()\n```\n",
        encoding="utf-8",
    )
    (tmp_path / "tutorial.ipynb").write_text(
        json.dumps({"cells": [{"cell_type": "markdown", "source": ["```python\nmsv.MolSysView()\n```"]}]}),
        encoding="utf-8",
    )
    result = _run_resolver(tmp_path)
    assert result.returncode == 1
    assert "view_A.activate_view" in result.stdout
    assert "viewer.whole" in result.stdout
    assert "msv.MolSysView" in result.stdout
    assert "viewer.activate_view_async" not in result.stdout
    assert "viewer.project_dirty" not in result.stdout
    assert "view_A.whole" not in result.stdout


def test_signature_check_never_executes_the_example(tmp_path):
    (tmp_path / "example.md").write_text(
        "```python\nview.shapes.add_pocket_surface(..., resolution=2.0)\n"
        "view.shapes.add_links(**options)\nview.shapes.add_links(..., tag='edges')\n"
        "view.regions.add(selection=unknown())\nraise RuntimeError()\n```\n",
        encoding="utf-8",
    )
    result = _run_resolver(tmp_path)
    assert result.returncode == 1
    assert "unexpected keyword argument 'resolution'" in result.stdout
    assert "add_links" not in result.stdout and "regions.add" not in result.stdout


def test_catalog_lookups_and_viewer_binding_follow_the_examples(tmp_path):
    (tmp_path / "guide.md").write_text(
        "```python\nimport molsysviewer as viewer\nviewer.demo['181L']\n```\n"
        "```python\nviewer = msv.Viewer(view_A, view_B)\nviewer.show()\n```\n"
        "```python\nviewer.demo['1TCD']\nmsv.demo['tctim']\nmsv.demo[key]\n"
        "msv.systems['dialanine']\nmsv.systems.dialanine.path\n```\n",
        encoding="utf-8",
    )
    result = _run_resolver(tmp_path)
    assert result.returncode == 1
    assert "3 unresolved" in result.stderr
    assert "viewer.demo" in result.stdout
    assert "unknown demo key" in result.stdout
    assert "attribute-only catalog" in result.stdout
