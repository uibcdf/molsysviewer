"""Notebook cells for receiving real pointer hits from two canvas surfaces."""


def notebook_cells(output, expected):
    return [
        f"""
import importlib.util
import json
from pathlib import Path

import molsysviewer as msv

for name, origin in {expected!r}.items():
    assert Path(importlib.util.find_spec(name).origin).resolve() == Path(origin).resolve()

view = msv.MolSysView()
shape = view.shapes.add_interaction_sites(
    centers="[[-2,0,0],[2,0,0]] nm", radii="0.48 nm",
    kinds=["donor", "donor"], alphas=[1, 1], tag="sites",
    site_keys=["saved:a", "saved:b"],
)
shape.focus(duration="0 ms", extra_radius="1.2 nm")
events = []
view.on_click(events.append)
view
""",
        f"""
picked = [event for event in events if event["kind"] == "shape"]
keys = [event.get("entity_ref") for event in picked]
assert keys == ["saved:a", "saved:b", "saved:b", "saved:a"], picked
assert all(event["pick_status"] == "current" for event in picked)
assert all(event["shape_reference"] == shape.reference for event in picked)
assert all(event["tag"] == "sites" and "site_pick" not in event for event in picked)
Path({str(output / "site-picks-kernel.json")!r}).write_text(json.dumps({{"keys": keys}}))
print("SITE_PICKS_DONE")
""",
    ]
