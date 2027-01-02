"""Real pentalanine contacts and a single-frame edit in the same live kernel."""

import hashlib
from pathlib import Path


def notebook_cells(output, expected):
    hashes = {name: hashlib.sha256(Path(path).read_bytes()).hexdigest() for name, path in expected.items()}
    return [
        f"""
import hashlib, importlib, json, os
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns
import numpy as np
import molsysmt as msm
import molsysviewer as msv
from molsysviewer.interactions import InteractionAnalysisError, _analysis_signature
from molsysviewer.viewer.visual_capture import prepare_live_capture, send_live_capture, finish_live_capture
from packaging.version import Version

def origins():
    paths = {{k: str(Path(importlib.import_module(k).__file__).resolve()) for k in {expected!r}}}
    assert paths == {expected!r}
    hashes = {{k: hashlib.sha256(Path(v).read_bytes()).hexdigest() for k,v in paths.items()}}
    assert hashes == {hashes!r}
    assert Version(msv.pyunitwizard.__version__) == Version(version('pyunitwizard')) >= Version('0.29.8')
    return hashes

origins()
path = Path(msv.systems.pentalanine.path)
frames = [0, 8, 3]
system = msm.convert(str(path), to_form='molsysmt.MolSys', structure_indices=frames)
view = msv.new_view(system)
system = view.molsys
puw = msv.pyunitwizard
xyz = puw.get_value(view.get_coordinates(), to_unit='nm').copy()
axis = [int(x) for x in msm.get(system, element='atom', group_index=True)]
source = dict(pid=os.getpid(), hashes=origins(), runtime=view.widget.runtime_bundle_digest, view=view.id,
    sha256=hashlib.sha256(path.read_bytes()).hexdigest(), frames=frames, xyz=xyz.tolist(), groups=axis,
    units=puw.__version__, pyunitwizard_metadata=version('pyunitwizard'),
    time_ps=puw.get_value(system.structures.time, to_unit='ps').tolist())
contacts = view.interactions
def measure(fn):
    start = perf_counter_ns()
    result = fn()
    return result, (perf_counter_ns() - start) / 1e6

async def draw():
    state, request = prepare_live_capture(view, timeout=30)
    try:
        send_live_capture(view, request, protocol_version=state.protocol_version)
        reply = await view._frontend_requests.wait(request)
        finish_live_capture(view, state, reply)
        return reply['structure_index']
    finally:
        view._frontend_requests.cancel(request)

def calculate():
    return msm.interactions.hbonds.get_buch_hbonds(system, structure_indices='all', pbc=False,
        distance_threshold='0.4 nm', output_type='molsysmt.Interactions')

def evidence(result):
    rows = []
    data = result.to_dict()
    for i, occurrence in enumerate(data['occurrence_indices']):
        relation = result.relation(int(data['relation_indices'][i]))
        roles = {{v['role']: int(v['atom_indices'][0]) for v in relation['participants']}}
        rows.append(dict(id=int(occurrence), frame=int(data['structure_indices'][i]), roles=roles))
    return rows

async def step(op):
    global result, stale, revision, atom, selected, original
    timing = {{}}
    if op == 'calculate':
        result, timing['calculation'] = measure(calculate)
        original = _analysis_signature(result)
        rows = evidence(result)
        assert rows and result.evaluated_structure_indices.tolist() == [0, 1, 2]
        atom = rows[0]['roles']['hydrogen']
        selected = [i for i, g in enumerate(axis) if g == axis[atom]]
        stale = calculate()
        revision = contacts._system_revision
        assert _analysis_signature(stale) == original
        return dict(op=op, timing=timing, rows=rows, atom=atom)
    elif op == 'attach':
        _, timing['publish'] = measure(lambda: contacts.attach(result, name='buch', assume_aligned=True))
        assert contacts.get_analysis('buch') is result
    elif op == 'show':
        _, timing['project'] = measure(lambda: contacts.add('buch', tag='near'))
    elif op == 'select':
        _, timing['expand'] = measure(lambda: view.active_selection.set(f'group_index=={{axis[atom]}}'))
        assert view.active_selection.atom_indices == selected
    elif op == 'query':
        query, timing['query'] = measure(lambda: contacts.query('buch', selection=selected, structure_indices=[2,0]))
        return dict(op=op,timing=timing, ids=query.to_dict()['occurrence_indices'].tolist())
    elif op == 'undo':
        done, timing['undo'] = measure(view.history.undo)
        assert done and not view.active_selection.atom_indices
    elif op == 'redo':
        done, timing['redo'] = measure(view.history.redo)
        assert done and view.active_selection.atom_indices == selected
    elif op == 'edit':
        target = puw.quantity(xyz[0:1,atom:atom+1]+[1,0,0], 'nm')
        _, timing['invalidate'] = measure(lambda: view.partial_coordinates_update(target, selection=[atom], structure_indices=[0]))
        assert contacts._system_revision > revision and not view.history.can_undo()
        current = puw.get_value(view.get_coordinates(), to_unit='nm')
        expected_xyz = xyz.copy()
        expected_xyz[0, atom, 0] += 1
        np.testing.assert_allclose(current, expected_xyz)
        assert contacts.get_analysis('buch').evaluated_structure_indices.tolist() == [1,2]
        assert _analysis_signature(result) == original
        try:
            contacts._publish(stale,'late',system,revision)
        except InteractionAnalysisError as error:
            assert 'changed' in str(error)
        else:
            raise AssertionError('Accepted an obsolete calculation')
        assert list(view.molsys.interactions) == ['buch']
        assert view.molsys is system
    elif op == 'next':
        _, timing['seek'] = measure(lambda: view.player.go_to_structure(2))
    else:
        raise ValueError(op)
    frame = await draw()
    assert frame == view.player.index
    row = dict(op=op, timing=timing, frame=frame, selected=view.active_selection.atom_indices,
        revision=contacts._system_revision, undo=view.history.can_undo(), redo=view.history.can_redo())
    if 'near' in contacts.tags():
        data = contacts._frame(contacts['near'], frame)
        row.update(status=data['status'], links=data['links'], count=data['n_observations'])
    return row

view.show()
"""
    ]
