"""The README's quick start must run.

Every python block under ``## Quick start`` is executed here, in order, in one
shared namespace. The README is the first thing a newcomer copies, and until
this test existed it had drifted: it named regions that the code does not
create, passed a bare array where units are required, omitted a required
argument, and showed an addon registration pattern that had been replaced by a
one-liner. None of that is visible to a reader — they conclude the tool is
broken, or that they misunderstood it, and close the tab.

Warnings are escalated to errors: a snippet that "works" only by printing
"Region 'B' has no own representation to hide" is not a snippet we want in the
first page of the project.
"""

from __future__ import annotations

import re
import warnings
from pathlib import Path

import pytest

README = Path(__file__).parents[1] / "README.md"

QUICK_START = "## Quick start"
SECTION_END = "## Installation"
PYTHON_BLOCK = re.compile(r"^```python\n(.*?)^```", re.DOTALL | re.MULTILINE)


def _quick_start_blocks() -> list[str]:
    text = README.read_text(encoding="utf-8")
    start = text.index(QUICK_START)
    end = text.index(SECTION_END, start)
    return [match.group(1) for match in PYTHON_BLOCK.finditer(text[start:end])]


def test_the_quick_start_has_the_blocks_this_test_thinks_it_has():
    blocks = _quick_start_blocks()
    assert len(blocks) >= 6, f"only {len(blocks)} python blocks found in the quick start"
    assert 'msv.demo["181L"]' in blocks[0]
    assert any("msv.Viewer(" in block and block.rstrip().endswith("viewer.show()") for block in blocks)
    assert any("save_state(" in block and "load_state(" in block for block in blocks), (
        "the quick start no longer closes the reproducibility loop; that snippet is "
        "the one thing in this README that no other viewer can copy"
    )


def test_every_quick_start_snippet_runs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    namespace: dict[str, object] = {}

    for number, block in enumerate(_quick_start_blocks(), start=1):
        with warnings.catch_warnings():
            warnings.simplefilter("error", UserWarning)
            try:
                exec(compile(block, f"<README quick start block {number}>", "exec"), namespace)
            except Exception as error:  # noqa: BLE001 - the message is the point
                pytest.fail(f"README quick start block {number} failed with {type(error).__name__}: {error}\n\n{block}")


def test_the_quick_start_reproducibility_claim_holds(tmp_path, monkeypatch):
    """The README promises the restored view carries the same scene. Check it."""
    monkeypatch.chdir(tmp_path)
    namespace: dict[str, object] = {}
    for block in _quick_start_blocks():
        exec(compile(block, "<README quick start>", "exec"), namespace)

    viewer = namespace["viewer"]
    assert viewer.views == (namespace["view_A"], namespace["view_B"])
    assert viewer.views[1].player.n_structures == 5000
    view = namespace["view"]
    restored = namespace["restored"]

    assert list(restored.regions) == list(view.regions)
    assert restored.regions["B"].visible is view.regions["B"].visible is False
    assert restored.regions["A"].representation == view.regions["A"].representation == "cartoon"
    assert len(restored.export_state()["shapes"]) == len(view.export_state()["shapes"]) == 1
