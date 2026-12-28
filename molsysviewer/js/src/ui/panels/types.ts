// Contracts for the Studio subpanel architecture.
//
// Each subpanel is a self-contained module (a class) that owns its own view
// state and DOM, receives its slice of domain state through typed setters, and
// talks to the host only through the injected `PanelContext`. `GroupPanel` is
// the orchestrator: it builds the tabs, mounts the panels, routes domain state
// to them, and forwards their actions to the controller.

/**
 * The narrow, explicit contract a panel is allowed to use to reach the host.
 * Kept intentionally small so panels stay decoupled from `GroupPanel` internals.
 */
/**
 * The closed set of action names a subpanel may emit towards the controller.
 * Typing `onAction` against this makes a mistyped action a compile error while
 * keeping call sites as plain string literals. Keep in sync with the controller
 * dispatcher and the Python `core.py` handlers.
 */
export type PanelAction =
    | "movie_inspect" | "movie_start" | "movie_set_duration" | "movie_clear" | "movie_set_key" | "movie_capture_key"
    | "movie_remove_track" | "movie_remove_key" | "movie_seek" | "movie_play" | "movie_pause" | "movie_reset"
    | "movie_export" | "movie_cancel"
    | "cycles_still_start" | "cycles_still_cancel"
    | "sync_system_edits"
    | "focus_annotation"
    | "save_work_file"
    | "cancel_work_file"
    | "restore_work_file"
    | "addon_register_module"
    | "batch_scene_objects"
    | "load_systems"
    | "cancel_opening"
    | "clear_view"
    | "browse_load_files"
    // Selection
    | "apply_selection_query"
    | "apply_selection_focus_style"
    | "copy_focus_python"
    | "copy_active_selection_python"
    | "copy_saved_selection_python"
    | "remove_focus_overlay"
    | "selection_query_preview_request"
    | "set_active_selection_operation"
    | "set_picking_level"
    | "expand_selection"
    | "activate_selection"
    | "save_selection"
    | "rename_selection"
    | "delete_selection"
    | "compose_saved_selection"
    | "add_label_from_selection"
    | "create_label_from_saved_selection"
    | "undo_active_selection"
    | "redo_active_selection"
    | "begin_scene_history_coalescing"
    | "end_scene_history_coalescing"
    // Selection -> Region / Region creation
    | "create_region_from_selection"
    | "create_region_from_saved_selection"
    | "create_region_from_query"
    | "make_regions_by"
    // Region lifecycle & style
    | "delete_region"
    | "rename_region"
    | "toggle_region_visibility"
    | "toggle_region_enabled"
    | "show_only_region"
    | "raise_region_to_front"
    | "send_region_to_back"
    | "create_complementary_region"
    | "duplicate_region"
    | "compose_regions"
    | "reset_region_representation"
    | "set_region_representation"
    | "color_region_by_attribute"
    | "rescale_region_property"
    | "reset_region_colors"
    | "get_region_details"
    | "copy_region_python"
    | "show_all_regions"
    | "hide_all_regions"
    // Layer membership
    | "set_layer_visibility"
    | "create_layer"
    | "rename_layer"
    | "add_member_to_layer"
    | "remove_member_from_layer"
    | "ungroup_layer"
    | "delete_layer_and_contents"
    | "toggle_annotation_visibility"
    | "create_annotation"
    | "set_annotation_text"
    | "rename_annotation"
    | "set_annotation_layer"
    | "reanchor_annotation"
    | "set_annotation_style"
    | "copy_annotation_python"
    | "copy_figure_python"
    | "copy_camera_python"
    | "copy_comparison_python"
    | "copy_interaction_filter_python"
    | "copy_movie_python"
    | "copy_measurement_python"
    | "copy_whole_colors_python"
    | "show_all_annotations"
    | "hide_all_annotations"
    | "clear_annotations"
    | "create_shape"
    | "toggle_measurement_visibility"
    | "toggle_shape_visibility"
    | "rename_shape"
    | "set_shape_layer"
    | "focus_shape"
    | "set_shape_color"
    | "set_shape_alpha"
    | "set_shape_radius"
    | "set_shape_scale"
    | "set_shape_pocket_display"
    | "show_all_shapes"
    | "hide_all_shapes"
    | "clear_shapes"
    | "delete_annotation"
    | "delete_measurement"
    | "create_measurement"
    | "rename_measurement"
    | "set_measurement_layer"
    | "show_all_measurements"
    | "hide_all_measurements"
    | "clear_measurements"
    | "set_measurement_endpoint_policy"
    | "set_measurement_representative_atom"
    | "request_measurement_series"
    | "focus_measurement"
    | "delete_shape"
    | "create_interaction" | "edit_interaction" | "inspect_interaction" | "inspect_interaction_occurrence"
    | "inspect_interaction_interface" | "focus_interaction_residue"
    | "inspect_contact_persistence" | "select_contact_persistence_frame"
    | "list_interface_sets" | "compare_interfaces"
    | "inspect_interaction_trajectory"
    | "select_interaction_observation" | "focus_interaction_observation"
    | "toggle_interaction_visibility" | "delete_interaction" | "focus_interaction"
    | "show_all_interactions" | "hide_all_interactions" | "delete_interaction_analysis"
    // Whole lifecycle & style
    | "set_whole_representation"
    | "reset_whole_representation"
    | "set_whole_visibility"
    | "focus_whole"
    | "set_whole_color_scheme"
    | "color_whole_by_attribute"
    | "rescale_whole_property"
    | "reset_whole_colors"
    | "reset_all_colors"
    | "get_whole_details"
    // Viewport / Export
    | "set_trajectory_comparison"
    | "update_structure_comparison"
    | "list_comparison_tabs" | "compare_tab"
    | "set_trajectory_frame"
    | "toggle_background"
    | "toggle_spin"
    | "toggle_swing"
    | "set_camera_mode"
    | "set_fog"
    | "create_section_from_selection"
    | "create_section_from_pocket"
    | "set_section_visibility"
    | "set_section_point"
    | "set_section_normal"
    | "set_section_invert"
    | "remove_section"
    | "set_figure_spec"
    | "compose_publication"
    | "reset_view"
    | "download_image"
    | "cancel_image_download"
    | "export_html";

export interface PanelContext {
    /** Emit an action towards the controller (same channel as the legacy `onAction`). */
    onAction(action: PanelAction, details?: Record<string, unknown>): void;
    /** Set this panel's own tab badge text. */
    setBadge(text: string): void;
}

/**
 * Common lifecycle every subpanel module implements. Concrete panels add their
 * own typed `set*`/`update*` methods for their domain slice; `GroupPanel` holds
 * a concrete-typed reference to call those.
 */
export interface StudioPanel {
    /** Stable tab key, matching the sidebar registration. */
    readonly key: string;
    /** Attach the panel to its section host (called once). */
    mount(host: HTMLElement): void;
    /** Tell the panel whether it is the visible tab (drives render-on-show). */
    setVisible(visible: boolean): void;
}
