import type { ViewerMessage } from "./viewer-messages";
import { BOX_TAG, isAutomaticBoxClear } from "./box-display";

const STRUCTURE_LOAD_OPS = new Set([
    "load_molsys_payload",
    "load_molsys_payload_ref",
    "load_molsys_array_payload_ref",
    "load_structure_from_string",
    "load_pdb_string",
    "load_structure_from_url",
    "load_pdb_id",
]);

const PANEL_PROJECTION_OPS = new Set([
    "set_system_sync_state",
    "set_region_summaries",
    "set_layer_summaries",
    "set_annotation_summaries",
    "set_measurement_summaries",
    "set_shape_summaries",
    "set_section_summaries",
    "set_whole_summary",
    "set_history_state",
    "set_active_selection",
    "set_picking_level",
    "clear_active_selection",
    "region_details",
    "whole_details",
    "dynamic_region_evaluation_warning",
    "selection_query_preview",
    "set_addon_runtime_summary",
    "set_addon_context_items",
    "backend_error_occurred",
    "set_panel_mode",
    "set_workspace",
    "set_workspace_panel",
]);

const LAST_WRITE_WINS_OPS = new Set([
    "set_system_sync_state",
    "set_trajectory_frame",
    "set_trajectory_playback",
    "set_trajectory_comparison",
    "set_region_summaries",
    "set_layer_summaries",
    "set_annotation_summaries",
    "set_measurement_summaries",
    "set_shape_summaries",
    "set_section_summaries",
    "set_whole_summary",
    "set_history_state",
    "set_active_selection",
    "set_panel_mode",
    "set_canvas_visibility",
    "set_legend",
    "set_trajectory_plot",
    "set_result_plots",
]);

function operation(message: ViewerMessage): string {
    return typeof (message as { op?: unknown }).op === "string"
        ? String((message as { op: string }).op)
        : "";
}

export class PopupReplayLog {
    private entries: ViewerMessage[] = [];

    constructor(initialMessages: readonly ViewerMessage[] = []) {
        for (const message of initialMessages) this.record(message);
    }

    record(message: ViewerMessage): void {
        if (!message || typeof message !== "object") return;
        const op = operation(message);
        if (!op) return;
        // Download replies contain an entire runtime and are endpoint-local effects,
        // never scene history. A late popup must not retain or replay those bytes.
        if (op === "html_export_ready" || op === "studio_action_result" || op === "measurement_series"
            || op === "show_studio_cycles_still" || op === "set_studio_cycles_state"
            || op === "set_movie_state" || op === "result_plot_feedback" || op === "set_point_placement"
            || op === "system_file_browse_result" || op === "opening_progress" || op === "system_load_result") return;
        // Addon widget instances belong to one window; navigation mounts its
        // own instance. Replaying another window's ESM/state violates ownership.
        if (op === "mount_addon_panel" || op === "addon_panel_message") return;

        if (isAutomaticBoxClear(message)) return;
        const boxAdd = (value: any) => value?.op === "add_network_links" && value.options?.tag === BOX_TAG;
        const boxClear = (value: any) => value?.op === "clear_shapes_by_tag" && value.tag === BOX_TAG;
        if (boxAdd(message) || boxClear(message)) {
            const previous: any = this.entries.find(boxAdd);
            const revision = (message as any).options?.box_display?.definition_revision;
            if (boxAdd(message) && previous?.options?.box_display?.definition_revision > revision) return;
            this.entries = this.entries.filter(entry => !boxAdd(entry) && !boxClear(entry));
            this.entries.push(message);
            return;
        }

        if (op === "clear_all") {
            this.entries = [];
            return;
        }
        if (STRUCTURE_LOAD_OPS.has(op)) {
            this.entries = [message];
            return;
        }
        if (LAST_WRITE_WINS_OPS.has(op)) {
            const index = this.entries.findIndex(entry => operation(entry) === op);
            if (index >= 0) {
                // Timing edits and play/pause commands update different parts
                // of the same playback state for a newly opened canvas.
                this.entries[index] = message.op === "set_trajectory_playback"
                    ? { ...this.entries[index], ...message }
                    : message;
                return;
            }
        }
        this.entries.push(message);
    }

    snapshot(mode: "canvas" | "panel"): ViewerMessage[] {
        const source =
            mode === "panel"
                ? this.entries.filter(message => PANEL_PROJECTION_OPS.has(operation(message)))
                : this.entries;
        return [...source];
    }

    get size(): number {
        return this.entries.length;
    }
}
