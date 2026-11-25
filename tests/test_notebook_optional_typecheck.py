"""Receive the ArgDigest user notice through a fresh IPython kernel."""

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

NOTICE = "Type checks are disabled because the optional dependency 'beartype' is not available."
WIDGET_MIME = "application/vnd.jupyter.widget-view+json"


@pytest.mark.skipif(
    os.environ.get("MOLSYSVIEWER_OPTIONAL_TYPECHECK_TEST") != "1",
    reason="Select MOLSYSVIEWER_OPTIONAL_TYPECHECK_TEST=1 with the receiving providers and no beartype.",
)
def test_optional_typecheck_warns_once_in_a_fresh_notebook_kernel(tmp_path):
    import nbformat
    from ipykernel.kernelspec import get_kernel_dict
    from jupyter_client import AsyncKernelManager
    from jupyter_client.kernelspec import KernelSpecManager
    from nbclient import NotebookClient

    kernel_dir = tmp_path / "kernels" / "receiving"
    kernel_dir.mkdir(parents=True)
    (kernel_dir / "kernel.json").write_text(json.dumps(get_kernel_dict()), encoding="utf-8")
    kernels = KernelSpecManager(kernel_dirs=[str(kernel_dir.parent)], ensure_native_kernel=False)
    manager = AsyncKernelManager(
        kernel_name="receiving",
        kernel_spec_manager=kernels,
        connection_file=str(tmp_path / "connection.json"),
        transport_encryption="required",
    )
    packages = ("argdigest", "depdigest", "ipykernel", "molsysmt", "molsysviewer", "smonitor")
    origins = {name: str(Path(importlib.util.find_spec(name).origin).resolve()) for name in packages}
    notebook = nbformat.v4.new_notebook(
        cells=[
            nbformat.v4.new_code_cell(f"""
from importlib.util import find_spec
from pathlib import Path
import sys

assert Path(sys.executable).resolve() == Path({sys.executable!r}).resolve()
assert find_spec('beartype') is None, 'The selected kernel must run without beartype.'
import molsysviewer as msv

first = msv.demo['dialanine']
display(first)
for name, expected in {origins!r}.items():
    assert str(Path(sys.modules[name].__file__).resolve()) == expected, name
"""),
            nbformat.v4.new_code_cell("second = msv.demo['dialanine']\ndisplay(second)"),
        ]
    )
    env = {**os.environ, "IPYTHONDIR": str(tmp_path / "ipython")}
    NotebookClient(notebook, km=manager, timeout=60, startup_timeout=30).execute(
        cwd=str(tmp_path),
        env=env,
        cleanup_kc=True,
    )

    models = [
        [output.data[WIDGET_MIME]["model_id"] for output in cell.outputs if WIDGET_MIME in output.get("data", {})]
        for cell in notebook.cells
    ]
    assert all(len(ids) == 1 and ids[0] for ids in models), models
    assert models[0] != models[1], "Both dialanine displays must create a widget."
    streams = [
        "".join(output.text for output in cell.outputs if output.output_type == "stream") for cell in notebook.cells
    ]
    observed = [stream.count(NOTICE) for stream in streams]
    assert observed == [1, 0], f"Expected one user notice in the first cell and zero in the second, got {observed}."
    assert "Install 'beartype'" in streams[0], "The notice must retain its installation hint."
