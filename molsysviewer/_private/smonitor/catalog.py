from __future__ import annotations

from pathlib import Path

from .meta import API_URL, DOC_URL, ISSUES_URL

PACKAGE_ROOT = Path(__file__).resolve().parents[2]

META = {
    "doc_url": DOC_URL,
    "issues_url": ISSUES_URL,
    "api_url": API_URL,
}

CATALOG = {
    "movie_codec_unavailable": {
        "code": "MOLSYSVIEWER-MOVIE-CODEC-UNAVAILABLE",
        "source": "molsysviewer.movie",
        "category": "dependency",
        "level": "ERROR",
    },
    "movie_encoder_probe_failed": {
        "code": "MOLSYSVIEWER-MOVIE-ENCODER-PROBE-FAILED",
        "source": "molsysviewer.movie",
        "category": "dependency",
        "level": "ERROR",
    },
    "movie_overlay_unavailable": {
        "code": "MOLSYSVIEWER-MOVIE-OVERLAY-UNAVAILABLE",
        "source": "molsysviewer.movie",
        "category": "frontend",
        "level": "ERROR",
    },
    "movie_overlay_changed": {
        "code": "MOLSYSVIEWER-MOVIE-OVERLAY-CHANGED",
        "source": "molsysviewer.movie",
        "category": "frontend",
        "level": "ERROR",
    },
    "movie_overlay_limit": {
        "code": "MOLSYSVIEWER-MOVIE-OVERLAY-LIMIT",
        "source": "molsysviewer.movie",
        "category": "frontend",
        "level": "ERROR",
    },
    "work_file_save_cancelled": {
        "code": "MOLSYSVIEWER-WORK-FILE-SAVE-CANCELLED",
        "source": "molsysviewer.viewer.persistence",
        "category": "operation",
        "level": "INFO",
    },
    "frontend_request_failed": {
        "code": "MOLSYSVIEWER-FRONTEND-REQUEST-FAILED",
        "source": "molsysviewer.viewer.capture",
        "category": "frontend",
        "level": "ERROR",
    },
    "argument_error": {
        "code": "MOLSYSVIEWER-ARGUMENT-ERROR",
        "source": "molsysviewer.argument",
        "category": "argument",
        "level": "ERROR",
    },
    "file_already_handled": {
        "code": "MOLSYSVIEWER-FILE-ALREADY-HANDLED",
        "source": "molsysviewer.files",
        "category": "io",
        "level": "ERROR",
    },
    "iterator_error": {
        "code": "MOLSYSVIEWER-ITERATOR-ERROR",
        "source": "molsysviewer.iterator",
        "category": "iteration",
        "level": "ERROR",
    },
    "library_not_found": {
        "code": "MOLSYSVIEWER-LIBRARY-NOT-FOUND",
        "source": "molsysviewer.dependencies",
        "category": "dependency",
        "level": "ERROR",
    },
    "molecular_system_needed": {
        "code": "MOLSYSVIEWER-MOLECULAR-SYSTEM-NEEDED",
        "source": "molsysviewer.molecular_system",
        "category": "molecular_system",
        "level": "ERROR",
    },
    "molecular_systems_needed": {
        "code": "MOLSYSVIEWER-MOLECULAR-SYSTEMS-NEEDED",
        "source": "molsysviewer.molecular_system",
        "category": "molecular_system",
        "level": "ERROR",
    },
    "not_compatible_conversion": {
        "code": "MOLSYSVIEWER-NOT-COMPATIBLE-CONVERSION",
        "source": "molsysviewer.conversion",
        "category": "conversion",
        "level": "ERROR",
    },
    "not_implemented_conversion": {
        "code": "MOLSYSVIEWER-NOT-IMPLEMENTED-CONVERSION",
        "source": "molsysviewer.conversion",
        "category": "conversion",
        "level": "ERROR",
    },
    "not_implemented_iterator": {
        "code": "MOLSYSVIEWER-NOT-IMPLEMENTED-ITERATOR",
        "source": "molsysviewer.iterator",
        "category": "iteration",
        "level": "ERROR",
    },
    "not_implemented_method": {
        "code": "MOLSYSVIEWER-NOT-IMPLEMENTED-METHOD",
        "source": "molsysviewer.api",
        "category": "api",
        "level": "ERROR",
    },
    "not_supported_form": {
        "code": "MOLSYSVIEWER-NOT-SUPPORTED-FORM",
        "source": "molsysviewer.form",
        "category": "form",
        "level": "ERROR",
    },
    "not_supported_syntax": {
        "code": "MOLSYSVIEWER-NOT-SUPPORTED-SYNTAX",
        "source": "molsysviewer.syntax",
        "category": "syntax",
        "level": "ERROR",
    },
    "not_with_this_form": {
        "code": "MOLSYSVIEWER-NOT-WITH-THIS-FORM",
        "source": "molsysviewer.form",
        "category": "form",
        "level": "ERROR",
    },
    "not_digested_argument": {
        "code": "MOLSYSVIEWER-NOT-DIGESTED-ARGUMENT",
        "source": "molsysviewer.digestion",
        "category": "argument",
        "level": "WARNING",
    },
    "viewer_init_failed": {
        "code": "MOLSYSVIEWER-VIEWER-INIT-FAILED",
        "source": "molsysviewer.viewer",
        "category": "frontend",
        "level": "WARNING",
    },
    "runtime_contract_rejected": {
        "code": "MOLSYSVIEWER-RUNTIME-CONTRACT-REJECTED",
        "source": "molsysviewer.viewer.transport",
        "category": "transport",
        "level": "ERROR",
    },
    "frontend_action_failed": {
        "code": "MOLSYSVIEWER-FRONTEND-ACTION-FAILED",
        "source": "molsysviewer.viewer",
        "category": "frontend",
        "level": "ERROR",
    },
    "dynamic_region_evaluation_over_budget": {
        "code": "MOLSYSVIEWER-DYNAMIC-REGION-EVALUATION-OVER-BUDGET",
        "source": "molsysviewer.viewer.regions",
        "category": "performance",
        "level": "WARNING",
    },
    "structure_scale_over_budget": {
        "code": "MOLSYSVIEWER-STRUCTURE-SCALE-OVER-BUDGET",
        "source": "molsysviewer.loaders",
        "category": "performance",
        "level": "WARNING",
    },
    "session_legacy_movie": {
        "code": "MOLSYSVIEWER-SESSION-LEGACY-MOVIE",
        "source": "molsysviewer.session",
        "category": "state",
        "level": "WARNING",
    },
    "session_size_over_budget": {
        "code": "MOLSYSVIEWER-SESSION-SIZE-OVER-BUDGET",
        "source": "molsysviewer.session",
        "category": "performance",
        "level": "WARNING",
    },
    "state_structure_index_out_of_range": {
        "code": "MOLSYSVIEWER-STATE-STRUCTURE-INDEX-OUT-OF-RANGE",
        "source": "molsysviewer.state",
        "category": "state",
        "level": "WARNING",
    },
    "state_structure_differs": {
        "code": "MOLSYSVIEWER-STATE-STRUCTURE-DIFFERS",
        "source": "molsysviewer.state",
        "category": "state",
        "level": "WARNING",
    },
    "structure_data_stream_fallback": {
        "code": "MOLSYSVIEWER-STRUCTURE-DATA-STREAM-FALLBACK",
        "source": "molsysviewer.viewer.transport",
        "category": "transport",
        "level": "WARNING",
    },
    "camera_stranded_inside_scene": {
        "code": "MOLSYSVIEWER-CAMERA-STRANDED-INSIDE-SCENE",
        "source": "molsysviewer.viewer.camera",
        "category": "rendering",
        "level": "WARNING",
    },
    "binary_transport_unsupported": {
        "code": "MOLSYSVIEWER-BINARY-TRANSPORT-UNSUPPORTED",
        "source": "molsysviewer.standalone_qt",
        "category": "transport",
        "level": "ERROR",
    },
    "addon_load_failed": {
        "code": "MOLSYSVIEWER-ADDON-LOAD-FAILED",
        "source": "molsysviewer.addons",
        "category": "addon",
        "level": "WARNING",
    },
    "addon_lifecycle_failed": {
        "code": "MOLSYSVIEWER-ADDON-LIFECYCLE-FAILED",
        "source": "molsysviewer.addons",
        "category": "addon",
        "level": "WARNING",
    },
    "payload_invalid_coordinates": {
        "code": "MOLSYSVIEWER-PAYLOAD-INVALID-COORDINATES",
        "source": "molsysviewer.loaders.molsysmt",
        "category": "payload",
        "level": "DEBUG",
    },
    "payload_invalid_box_vectors": {
        "code": "MOLSYSVIEWER-PAYLOAD-INVALID-BOX-VECTORS",
        "source": "molsysviewer.loaders.molsysmt",
        "category": "payload",
        "level": "DEBUG",
    },
    "payload_invalid_bond_pairs": {
        "code": "MOLSYSVIEWER-PAYLOAD-INVALID-BOND-PAIRS",
        "source": "molsysviewer.loaders.molsysmt",
        "category": "payload",
        "level": "DEBUG",
    },
    "payload_invalid_bond_indices": {
        "code": "MOLSYSVIEWER-PAYLOAD-INVALID-BOND-INDICES",
        "source": "molsysviewer.loaders.molsysmt",
        "category": "payload",
        "level": "DEBUG",
    },
    "region_overlaps_visible_regions": {
        "code": "MOLSYSVIEWER-REGION-OVERLAPS-VISIBLE-REGIONS",
        "source": "molsysviewer.regions",
        "category": "scene",
        "level": "WARNING",
    },
    "selection_resolved_to_no_atoms": {
        "code": "MOLSYSVIEWER-SELECTION-RESOLVED-TO-NO-ATOMS",
        "source": "molsysviewer.new_view",
        "category": "selection",
        "level": "WARNING",
    },
    "scene_history_over_budget": {
        "code": "MOLSYSVIEWER-SCENE-HISTORY-OVER-BUDGET",
        "source": "molsysviewer.scene_history",
        "category": "state",
        "level": "WARNING",
    },
    "index_map_degraded": {
        "code": "MOLSYSVIEWER-INDEX-MAP-DEGRADED",
        "source": "molsysviewer.viewer.index_mapper",
        "category": "state",
        "level": "WARNING",
    },
    "index_map_dropped_indices": {
        "code": "MOLSYSVIEWER-INDEX-MAP-DROPPED-INDICES",
        "source": "molsysviewer.viewer.index_mapper",
        "category": "state",
        "level": "WARNING",
    },
    "suppressed_exception": {
        "code": "MOLSYSVIEWER-SUPPRESSED-EXCEPTION",
        "source": "molsysviewer.state",
        "category": "diagnostic",
        "level": "WARNING",
    },
    "webgl_context_lost": {
        "code": "MOLSYSVIEWER-WEBGL-CONTEXT-LOST",
        "source": "molsysviewer.viewer",
        "category": "rendering",
        "level": "WARNING",
    },
    "webgl_context_restored": {
        "code": "MOLSYSVIEWER-WEBGL-CONTEXT-RESTORED",
        "source": "molsysviewer.viewer",
        "category": "rendering",
        "level": "INFO",
    },
    **{
        f"interaction_{reason}": {
            "code": f"MOLSYSVIEWER-INTERACTION-{reason.upper().replace('_', '-')}",
            "source": "molsysviewer.interactions",
            "category": "interaction",
            "level": "ERROR",
        }
        for reason in (
            "backend_required",
            "system_required",
            "alignment_required",
            "name_conflict",
            "invalid_query",
            "pbc_box_required",
            "stale_calculation",
            "referenced_analysis",
            "session_mismatch",
        )
    },
}

#: One message per catalog entry, keyed the way this file is authored: by the catalog
#: key, not by the code. `CODES` below is derived from it.
#:
#: Until 2026-09-01 this dict *was* `CODES`, and none of its templates ever rendered.
#: SMonitor resolves a template with `self._codes.get(code)` and then reads a
#: per-profile field off it (`manager.py`), so it needs a mapping **from the code
#: string** to a **dict**. This one was keyed by catalog key and held plain strings, so
#: every lookup missed and `message_from_catalog` fell back to the `default_message` its
#: caller passed. Nothing looked broken because every caller passes one -- which is also
#: how it survived: the fallback hid the defect completely, while
#: `devguide/smonitor.md` rule 1 ("zero string hardcoding") was satisfied on paper and
#: defeated in practice.
MESSAGES = {
    "movie_codec_unavailable": "The selected FFmpeg cannot encode {format} with codec {codec}. This request requires {required_encoders}. Enable the required encoder in that FFmpeg build or choose Auto/another compatible output.",
    "movie_encoder_probe_failed": "FFmpeg capability inspection failed ({reason}). Verify the selected imageio-ffmpeg executable and its dependencies.",
    "movie_overlay_unavailable": "A visible Movie plot or legend is unavailable in the requested canvas. Expand minimized plots, return detached cards, or explicitly exclude overlays before exporting.",
    "movie_overlay_changed": "A Movie overlay changed during capture. Keep its canvas, plot cards and opacity fixed while exporting, then retry.",
    "movie_overlay_limit": "Movie composition exceeds its vector limits. Use at most 32 overlays and 8 MiB of SVG content; legends admit at most 256 entries and 16384 characters. Reduce the displayed content or explicitly exclude overlays.",
    "work_file_save_cancelled": "Save cancelled. The destination has not been changed.",
    "frontend_request_failed": (
        "The live renderer request could not complete ({reason}). "
        "Check that the view is open and connected, then retry."
    ),
    "interaction_backend_required": (
        "This interaction workflow requires the experimental public MolSysMT "
        "Interactions API and H5MSM 0.5 support. Install a compatible MolSysMT revision."
    ),
    "interaction_system_required": "Load a molecular system before using interaction analyses.",
    "interaction_alignment_required": (
        "Attaching independent interaction data requires assume_aligned=True. "
        "Declare matching atom and structure order, coordinates and boxes explicitly."
    ),
    "interaction_name_conflict": "Interaction analysis {name!r} already exists; choose a new name.",
    "interaction_invalid_query": (
        "Interaction mode {mode!r} requires involving_selection, within_selection or "
        "across_selection_boundary with one selection, or between_selections with two "
        "disjoint selections. exclusive=True applies only to between_selections."
    ),
    "interaction_pbc_box_required": (
        "Periodic interaction calculation requires finite, nonsingular boxes for every requested structure."
    ),
    "interaction_stale_calculation": (
        "The molecular system changed during interaction calculation/import. The result was not attached."
    ),
    "interaction_referenced_analysis": (
        "Interaction analysis {name!r} is still referenced by scene objects; "
        "delete their representations before deleting its data."
    ),
    "interaction_session_mismatch": (
        "The session's interaction analysis {name!r} is missing or differs from "
        "its saved scientific data. The session was not restored."
    ),
    "argument_error": "Error in {caller} due to the {argument} argument with value {value}.{detail}",
    "file_already_handled": "The file {filename} is already handled.",
    "iterator_error": "Error in iterator: {detail}.",
    "library_not_found": "The python library {library} was not found. (Caller: {caller}){detail}",
    "molecular_system_needed": "A molecular system is needed.",
    "molecular_systems_needed": "Molecular systems are needed.",
    "not_compatible_conversion": "Not compatible conversion.",
    "not_implemented_conversion": "Not implemented conversion.",
    "not_implemented_iterator": "Not implemented iterator.",
    "not_implemented_method": "Not implemented method: {method}.",
    "not_supported_form": "Not supported form: {form}.",
    "not_supported_syntax": "Not supported syntax: {syntax}.",
    "not_with_this_form": "Not with this form.",
    "not_digested_argument": "The argument '{argument}' in '{caller}' has no digester. (Standard: ArgDigest style='package')",
    "structure_scale_over_budget": (
        "This selection materializes {structures} structures of {atoms} atoms, about "
        "{size} of coordinates, over the {budget} budget. Every selected structure is "
        "held in memory, and a canvas popup doubles the renderer-side cost, so the "
        "browser tab may run out of memory. To stay under budget, load a subset, for "
        "example structure_indices=range(0, {structures}, {stride}) ({kept} structures). "
        "Raise the ceiling with molsysviewer.config.set_structure_scale_budget(bytes) if "
        "this machine can hold it."
    ),
    "session_legacy_movie": (
        "A standalone MSV omits version-1 Movie keyframes. Save them with "
        "view.movie.save(path) or save the collection as an MSVP project."
    ),
    "session_size_over_budget": (
        "This session saves {structures} structures of {atoms} atoms, about {size_mib} MiB "
        "of uncompressed coordinates at float64 precision. The compressed MSV size depends "
        "on compression and the remaining session data. Save a scene state JSON to keep "
        "the molecular data in its existing file."
    ),
    "state_structure_index_out_of_range": (
        "This state was saved at structure {saved_index}, but the loaded system has "
        "{n_structures}. The frame was left where it is rather than moved somewhere the "
        "document did not ask for."
    ),
    "region_overlaps_visible_regions": (
        "Region {tag} overlaps visible represented region(s) {overlaps}. Overlapping "
        "region representations can produce z-fighting; use difference(), "
        "intersection(), or union() to compose non-overlapping regions."
    ),
    "selection_resolved_to_no_atoms": (
        "The selection query {selection} resolved to zero atoms. Showing the whole "
        "molecular system instead to prevent an empty screen."
    ),
    "scene_history_over_budget": (
        "Scene history exceeded its {budget} MiB storage budget; oldest undo/redo "
        "checkpoints were discarded where possible while preserving the current scene "
        "and newest checkpoint."
    ),
    "index_map_dropped_indices": ("IndexMapper dropped {count} unmapped index/indices in {context}: {dropped}"),
    "state_structure_differs": (
        "This state was saved from a different system ({saved_atoms} atoms; this one has "
        "{current_atoms}), so its stored atom indices do not address the same atoms here. "
        "Objects that kept a recipe were re-resolved against the loaded system; those that "
        "could not be are marked broken. Check that they landed where you expect."
    ),
    "structure_data_stream_fallback": "The array-native structure stream failed and fell back to JSON: {reason}",
    "camera_stranded_inside_scene": (
        "The camera was left {distance} from its target, inside a scene of radius "
        "{scene_radius} — a viewpoint nobody chose, and the signature of Mol* having "
        "clamped it against bounds derived from a half-built scene "
        "(scene_contracts.md Contract S9). The view will look zoomed into the middle "
        "of the system and the wheel may refuse to zoom out; 'Reset view' recovers "
        "it. Camera authority is meant to prevent this, so seeing it means the "
        "protection is no longer effective — most likely a Mol* upgrade changed one "
        "of the hidden params it relies on."
    ),
    "binary_transport_unsupported": (
        "This control channel cannot deliver AnyWidget-style buffers for "
        "{operation}; use the connector's structural data-plane path."
    ),
    "viewer_init_failed": "Mol* viewer failed to initialize. Reason: {reason}. {message}",
    "runtime_contract_rejected": "Runtime contract rejected a message on {seam}: {reason} ({detail}).",
    "frontend_action_failed": "Frontend action {action} failed while processing {event}: {error_type}: {error_message}",
    "addon_load_failed": "Failed to load add-on module '{module}': {reason}.",
    "addon_lifecycle_failed": "Add-on {addon!r} failed during {hook}: {reason}.",
    "dynamic_region_evaluation_over_budget": (
        "Dynamic region {tag!r} took {elapsed_ms:.2f} ms to evaluate structure {frame}, "
        "exceeding its {budget_ms:.2f} ms budget. It was switched to static mode."
    ),
    "index_map_degraded": (
        "The atom index map could not be applied reliably. Check the loaded atom selection and its index mapping."
    ),
    "suppressed_exception": "Recovered from {exception_type} in {location}: {reason}.",
    "webgl_context_lost": "The WebGL context was lost. Wait for the browser to restore it.",
    "webgl_context_restored": "The WebGL context was restored.",
    "payload_invalid_coordinates": "Invalid coordinates in payload: {detail}",
    "payload_invalid_box_vectors": "Invalid box vectors in payload: {detail}",
    "payload_invalid_bond_pairs": "Invalid bond pairs in payload: {detail}",
    "payload_invalid_bond_indices": "Invalid bond indices in payload: {detail}",
}


#: The fields SMonitor reads, one per profile plus the `message` its `dev`/`debug`
#: branch falls back to.
PROFILES_FIELDS = ("user_message", "qa_message", "agent_message", "dev_message", "message")


def _code_entry(template: str) -> dict:
    """One template, every profile.

    Publishing every field also supports SMonitor versions without profile fallback.
    These diagnostics say the same thing to everyone, so the entry is built from one
    string rather than repeating it and letting the copies drift.
    """

    return {field: template for field in PROFILES_FIELDS}


#: What SMonitor actually consumes: keyed by the code string, valued by a per-profile
#: dict. Derived, never hand-written -- a second hand-maintained list of the same
#: messages is the drift this repository spends its guards on.
CODES = {CATALOG[key]["code"]: _code_entry(template) for key, template in MESSAGES.items() if key in CATALOG}

#: Templates whose catalog entry disappeared would be silently unreachable.
_ORPHAN_MESSAGES = sorted(set(MESSAGES) - set(CATALOG))
assert not _ORPHAN_MESSAGES, f"MESSAGES entries with no CATALOG entry: {_ORPHAN_MESSAGES}"

SIGNALS = {
    "molsysviewer.new_view.new_view": {
        "extra_required": ["load_mode", "syntax", "reused_view", "molecular_system_form"]
    },
    "molsysviewer.viewer.load": {"extra_required": ["molecular_system"]},
    "molsysviewer.viewer.zoom": {"extra_required": ["selection"]},
    "molsysviewer.viewer.set_controls_visible": {"extra_required": ["visible", "autohide"]},
    "molsysviewer.viewer.set_panel_mode": {"extra_required": ["panel", "expanded"]},
    "molsysviewer.viewer.set_workspace": {"extra_required": ["workspace"]},
    "molsysviewer.viewer.set_workspace_panel": {"extra_required": ["panel", "workspace"]},
    "molsysviewer.viewer.workspace_catalog": {"extra_required": ["current_workspace", "workspace_count"]},
    "molsysviewer.viewer.workspace_panels": {"extra_required": ["workspace"]},
    "molsysviewer.viewer.workspace_runtime": {"extra_required": ["current_workspace", "panel_count"]},
    "molsysviewer.viewer.get_panel_mode_state": {"extra_required": ["pretty"]},
    "molsysviewer.viewer.get_camera_snapshot": {"extra_required": ["pretty"]},
    "molsysviewer.viewer.set_camera_snapshot": {"extra_required": ["duration_ms", "snapshot_keys"]},
    "molsysviewer.viewer.write_html": {"extra_required": ["output_filename", "shared_runtime", "include_popout"]},
    "molsysviewer.exports.image": {"extra_required": ["output_filename", "transparent", "preset"]},
    "molsysviewer.exports.figure": {"extra_required": ["output_filename", "has_figure_spec", "preset"]},
    "molsysviewer.exports.figure_variants": {"extra_required": ["output_directory", "stem", "variant_count"]},
    "molsysviewer.exports.figure_publication_set": {
        "extra_required": ["output_directory", "stem", "include_current", "has_figure_spec"]
    },
    "molsysviewer.whole.set_representation": {"extra_required": ["representation", "preset"]},
    "molsysviewer.regions.set_representation": {"extra_required": ["representation", "preset"]},
    "molsysviewer.layers.set_tag": {"extra_required": ["new_tag"]},
}
