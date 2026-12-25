Public API
==========

This section documents the supported, user-facing Python API.

Core entrypoints
----------------

.. autosummary::
   :toctree: autosummary
   :nosignatures:

   molsysviewer.View
   molsysviewer.Viewer
   molsysviewer.new_view
   molsysviewer.load_session
   molsysviewer.load_project
   molsysviewer.demo

Managing collections and projects
---------------------------------

.. autosummary::
   :toctree: autosummary
   :nosignatures:

   molsysviewer.Viewer.title
   molsysviewer.Viewer.views
   molsysviewer.Viewer.active_view
   molsysviewer.Viewer.closed
   molsysviewer.Viewer.show
   molsysviewer.Viewer.add_view
   molsysviewer.Viewer.activate_view
   molsysviewer.Viewer.activate_view_async
   molsysviewer.Viewer.remove_view
   molsysviewer.Viewer.move_view
   molsysviewer.Viewer.move_view_async
   molsysviewer.Viewer.rejoin_view
   molsysviewer.Viewer.save_project
   molsysviewer.Viewer.save_project_async
   molsysviewer.Viewer.project_dirty
   molsysviewer.Viewer.project_warnings
   molsysviewer.Viewer.close

View: core operations & loading
-------------------------------------

.. autosummary::
   :toctree: autosummary
   :nosignatures:

   molsysviewer.View.load
   molsysviewer.View.title
   molsysviewer.View.id
   molsysviewer.View.viewer
   molsysviewer.View.show
   molsysviewer.View.close
   molsysviewer.View.save_session
   molsysviewer.View.save_session_async
   molsysviewer.View.chemical_state_index
   molsysviewer.View.apply_system_edit
   molsysviewer.View.reset_viewer
   molsysviewer.View.zoom
   molsysviewer.View.focus_selection
   molsysviewer.View.focus_region
   molsysviewer.View.reset_camera
   molsysviewer.View.get_camera_snapshot
   molsysviewer.View.set_camera_snapshot
   molsysviewer.View.clear_decorations

View: trajectory navigation & playback
--------------------------------------------

.. autosummary::
   :toctree: autosummary
   :nosignatures:

   molsysviewer.View.play
   molsysviewer.View.pause
   molsysviewer.View.set_play_speed
   molsysviewer.View.current_structure_index
   molsysviewer.View.get_coordinates
   molsysviewer.View.set_coordinates

View: query operations
----------------------------

.. autosummary::
   :toctree: autosummary
   :nosignatures:

   molsysviewer.View.info

View: state management & callbacks
----------------------------------------

.. autosummary::
   :toctree: autosummary
   :nosignatures:

   molsysviewer.View.export_state
   molsysviewer.View.import_state
   molsysviewer.View.on_hover
   molsysviewer.View.off_hover
   molsysviewer.View.on_click
   molsysviewer.View.off_click
   molsysviewer.View.on_context
   molsysviewer.View.off_context

Version
-------

The installed package version is available as ``molsysviewer.__version__``.

Configuration
-------------

.. autosummary::
   :toctree: autosummary
   :nosignatures:

   molsysviewer.config
   molsysviewer.config.show_controls
   molsysviewer.config.autohide_controls
   molsysviewer.config.controls_position
   molsysviewer.config.controls_position_fullscreen
   molsysviewer.config.load_user_presets

User presets registry
---------------------

.. data:: molsysviewer.config.user_presets

   Registry of user-defined representation presets.

   The registry is a mapping from preset name to configuration dict.
   Each configuration typically contains 'base', optional 'options', and a list
   of 'rules' (by selection or atom indices).

   See :func:`load_user_presets` for the expected file structure.

Scene management & objects
--------------------------

.. autosummary::
   :toctree: autosummary
   :nosignatures:

   molsysviewer.whole.Whole
   molsysviewer.regions.RegionsManager
   molsysviewer.regions.Region
   molsysviewer.layers.Layer
   molsysviewer.styles.StylesManager
   molsysviewer.styles.Style
   molsysviewer.selections.SelectionsManager
   molsysviewer.selections.Selection
   molsysviewer.annotations.AnnotationsManager
   molsysviewer.measurements.MeasurementsManager
   molsysviewer.interactions.InteractionsManager
   molsysviewer.interactions.InteractionSet

Loaders
-------

.. autosummary::
   :toctree: autosummary
   :nosignatures:

   molsysviewer.loaders
   molsysviewer.loaders.load_from_molsysmt

Shapes, timeline & export namespaces
------------------------------------

.. autosummary::
   :toctree: autosummary
   :nosignatures:

   molsysviewer.shapes
   molsysviewer.shapes.ShapesManager
   molsysviewer.viewer.movie.MovieManager
   molsysviewer.exports.ExportManager
   molsysviewer.shapes.SphereShapes
   molsysviewer.shapes.PocketSurfaces
   molsysviewer.shapes.PocketBlobs
   molsysviewer.shapes.ChannelTubes
   molsysviewer.shapes.AnisotropyEllipsoids
   molsysviewer.shapes.PharmacophoreShapes
   molsysviewer.shapes.LinkShapes
   molsysviewer.shapes.DisplacementVectors
   molsysviewer.shapes.TriangleFaces
   molsysviewer.shapes.Tetrahedra

Documentation helpers
---------------------

.. autosummary::
   :toctree: autosummary
   :nosignatures:

   molsysviewer.thirds.jupyter.load_html_in_notebook
