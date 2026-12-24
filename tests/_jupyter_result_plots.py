"""Real notebook cells for the independent result card contract."""


def notebook_cells(output, expected, *, two_outputs=False):
    source = f"""
import hashlib
import importlib.util
import json
from pathlib import Path

import molsysviewer as msv
import molsysmt as msm

for name, (origin, digest) in {expected!r}.items():
    observed = Path(importlib.util.find_spec(name).origin).resolve()
    assert observed == Path(origin).resolve()
    assert hashlib.sha256(observed.read_bytes()).hexdigest() == digest

view = msv.demo['pentalanine']
view.player.go_to_structure(2)
view.shapes.add_sphere(center='[0,0,0] nm', radius='0.2 nm', tag='caller-sphere')
source_coordinates = msm.get(view.molsys, coordinates=True).copy()
msv.addons.register(msv.AddonSpec(name='result-plot-receiving'))
view.addons.enable('result-plot-receiving')
plots = view.addons.manager.result_plots
presentations = view.addons.manager.presentations
destinations = {{'saved-q/a': 'dialanine', 'saved-q/b': 'pentalanine'}}
points = [
    {{'key': 'saved-q/a', 'value': 0.75, 'label': 'Saved pose A'}},
    {{'key': 'saved-q/b', 'value': 0.75, 'label': 'Saved pose B'}},
    {{'key': 'saved-q/no-geometry', 'value': 0.0, 'label': 'Unavailable pose'}},
]
receipt = []
def inspect(event):
    key = event['key']
    receipt.append((event['card_id'], key))
    if key not in destinations:
        return {{'message': 'Score 0.0 is verified. No evaluated coordinates are available.'}}
    if not {two_outputs!r} or key not in handles:
        with msv.demo[destinations[key]] as seed:
            handles[key] = presentations.prepare(lambda child: msv.new_view(seed.molsys, view=child), title=key)
    return {{'presentation_id': handles[key], 'message': f'Opened {{key}}'}}

handles = {{}}
first = plots.show('result-plot-receiving', points, inspect, title='Saved result scores')
{"view.show()" if two_outputs else "view"}
"""
    if two_outputs:
        return [
            source,
            "from IPython.display import display\ndisplay(view)",
            "display(view)",
            """
assert receipt == [(first, 'saved-q/' + key) for key in ['a', 'b', 'a', 'a', 'b', 'a']], receipt
assert presentations.get(handles['saved-q/a']).molsys.get_n_atoms() == 22
assert [row['state'] for row in presentations.records()] == ['shown', 'shown']
print('MOVED_RESULT_STILL_OPEN')
""",
            """
presented = presentations.records()
assert [row['id'] for row in presented] == [handles['saved-q/b']]
assert presented[0]['state'] == 'shown'
assert presentations.get(handles['saved-q/b']).molsys.get_n_atoms() == 62
print('RESULT_PLOT_DONE')
""",
            """
import asyncio
import time
deadline = time.monotonic() + 10
while (view._already_shown or view.viewer._presentation.requested) and time.monotonic() < deadline:
    await asyncio.sleep(0.05)
assert not view._already_shown and not view.viewer._presentation.requested
view.viewer.show()
""",
        ]
    return [
        source,
        """
second = plots.show('result-plot-receiving', points[::-1], inspect, title='Refreshed result scores')
assert second != first
print('RESULT_PLOT_REPLACED')
""",
        f"""
import numpy as np

assert receipt == [(first, row['key']) for row in points], receipt
assert not plots._message()['cards']
assert view.player.index == 2 and view.shapes.contains('caller-sphere')
np.testing.assert_array_equal(msm.get(view.molsys, coordinates=True), source_coordinates)
presented = presentations.records()
assert len(presented) == 2
assert [row['title'] for row in presented] == ['saved-q/a', 'saved-q/b']
assert [row['state'] for row in presented] == ['shown', 'shown']
assert [msm.get(presentations.get(row['id']).molsys, n_atoms=True) for row in presented] == [22, 62]
Path({str(output / "result-plot-kernel.json")!r}).write_text(json.dumps({{
    'keys': [key for _, key in receipt], 'source_structure': view.player.index,
    'presented_atom_counts': [22, 62],
}}))
print('RESULT_PLOT_DONE')
""",
    ]
