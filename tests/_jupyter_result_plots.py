"""Real notebook cells for the independent result card contract."""


def notebook_cells(output, expected):
    return [
        f"""
import importlib.util
import json
from pathlib import Path

import molsysviewer as msv
import molsysmt as msm

for name, origin in {expected!r}.items():
    assert Path(importlib.util.find_spec(name).origin).resolve() == Path(origin).resolve()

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
    with msv.demo[destinations[key]] as seed:
        handle = presentations.prepare(lambda child: msv.new_view(seed.molsys, view=child), title=key)
    return {{'presentation_id': handle}}

first = plots.show('result-plot-receiving', points, inspect, title='Saved result scores')
view
""",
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
