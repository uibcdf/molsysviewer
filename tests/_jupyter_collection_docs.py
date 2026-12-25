"""Receive the published examples directly from their Markdown sources."""

import re
from pathlib import Path


def notebook_cells(output, expected):
    root = Path(__file__).resolve().parents[1] / "docs/content/user"
    page = (root / "viewer/collections.md").read_text()
    opening, selection, transfer = re.findall(r"^```python\n(.*?)^```", page, re.MULTILINE | re.DOTALL)
    session = (root / "export/session.md").read_text()
    capture = re.search(r"^await viewer\.save_project_async\(.*\)$", session, re.MULTILINE).group()
    return [
        opening,
        selection + "\nprint('SELECTED')",
        transfer + "\nprint('REJOINED')",
        capture
        + """
from pathlib import Path
with msv.load_project(Path("peptides-live.msvp")) as recovered:
    assert recovered.active_view.title == "Pentalanine"
    assert recovered.active_view.export_state()["view"]["camera"]
    assert recovered.views[0].title == "Dialanine"
    for member in recovered.views:
        member.close()
print("RECOVERED")
""",
    ]
