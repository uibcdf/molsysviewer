"""Small actual-notebook lifecycle fixture; no scientific calculation substitutes."""


def notebook_cells():
    return [
        """import gc
import weakref
import molsysviewer as msv
from IPython.display import display
view = msv.demo['dialanine']
witness_ref = weakref.ref(view)
assert view.player.n_structures == 1
created = False
display(view)
print('LIFETIME_WITNESS')
""",
        """if not created:
    import molsysmt as msm
    source = msm.systems['pentalanine']['traj_pentalanine.h5msm']
    view_B = msv.new_view(source, structure_indices=[0])
    created_ref = weakref.ref(view_B)
    assert view_B.player.n_structures == 1
    created = True
    display(view_B)
    print('LIFETIME_VICTIM')
else:
    gc.collect()
    assert created_ref() is None, "Closed notebook view is still reachable"
    assert witness_ref() is view and not view.closed
    print('LIFETIME_CLEARED')
""",
        """# Retire the display before its last member so no welcome view replaces it.
view_B.viewer.close()
view_B.close()
assert view_B.closed and not view.closed
del view_B
gc.collect()
print('LIFETIME_CLOSED')
""",
        """view.viewer.close()
view.close()
assert view.closed
del view
print('LIFETIME_DONE')
""",
        """with msv.demo['pentalanine'] as seed, seed.extract(structure_indices=[0, 8, 3]) as source:
    source.set_structure(1)
    source.active_selection.set([0, 2])
    source.save_session('active-selection.msv')
restored = msv.load_session('active-selection.msv')
restored_ref = weakref.ref(restored)
assert restored.active_selection.atom_indices == [0, 2]
display(restored)
print('RESTORED_SELECTION_READY')
""",
        """assert restored.active_selection.atom_indices == [0, 2]
assert restored.player.index == 1
restored.viewer.close()
restored.close()
del restored
print('RESTORED_SELECTION_PRESERVED')
""",
        """gc.collect()
assert restored_ref() is None, "Closed MSV recovery is still reachable"
assert witness_ref() is None, "Closed notebook witness is still reachable"
clear_view = msv.demo['dialanine']
clear_view.annotations.add('before', atom_indices=[0], tag='clear-note')
clear_view.annotations.set_text('clear-note', 'after')
assert clear_view.history.undo()
assert clear_view.history.can_undo() and clear_view.history.can_redo()
original_system = clear_view.molsys
display(clear_view)
clear_view.set_panel_mode('navigate', expanded=True)
print('CLEAR_VIEW_READY')
""",
        """assert clear_view.molsys is original_system
assert clear_view.annotations.info('clear-note')['text'] == 'before'
assert clear_view.history.can_undo() and clear_view.history.can_redo()
print('CLEAR_VIEW_CANCELLED')
""",
        """assert clear_view.molsys is None and not clear_view.closed
assert clear_view.annotations.count() == 0 and not clear_view.load_blocks
assert not clear_view.history.can_undo() and not clear_view.history.can_redo()
print('CLEAR_VIEW_EMPTY')
""",
        """assert clear_view.molsys is not original_system and clear_view.molsys.get_n_atoms() == 62
assert clear_view.annotations.count() == 0 and not clear_view.history.can_undo()
clear_view.viewer.close()
clear_view.close()
print('CLEAR_VIEW_RELOADED')
""",
    ]
