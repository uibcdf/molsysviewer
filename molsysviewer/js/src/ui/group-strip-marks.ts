import type { GroupSelectionItem } from "../managers/active-selection";
import type { MeasurementSummary } from "../messages/measurement-projection";
import type { RegionSummary } from "./group-panel";

export type GroupMarks = { regions: string[]; measurements: string[] };

// The hierarchy array is replaced on rebuild. Do not index atoms on every frame.
const indexes = new WeakMap<GroupSelectionItem[], Map<number, GroupSelectionItem>>();

/** Join by source atoms, even when residue numbers or chain names repeat. */
export function projectGroupMarks(
    items: GroupSelectionItem[], regions: RegionSummary[], measurements: MeasurementSummary[],
): Map<GroupSelectionItem, GroupMarks> {
    const marks = new Map<GroupSelectionItem, GroupMarks>();
    if (!items.length || (!regions.length && !measurements.length)) return marks;
    let byAtom = indexes.get(items);
    if (!byAtom) {
        byAtom = new Map();
        for (const item of items) {
            for (const atom of item.atom_indices) byAtom.set(atom, item);
        }
        indexes.set(items, byAtom);
    }
    const mark = (kind: keyof GroupMarks, tag: string, atoms: number[]) => {
        for (const atom of atoms) {
            const item = byAtom.get(atom);
            if (!item) continue;
            let record = marks.get(item);
            if (!record) {
                record = { regions: [], measurements: [] };
                marks.set(item, record);
            }
            const tags = record[kind];
            if (tags.at(-1) !== tag) tags.push(tag);
        }
    };
    for (const region of regions) {
        if (!region.hidden && region.enabled !== false) mark("regions", region.tag, region.atom_indices ?? []);
    }
    for (const measurement of measurements) {
        if (!measurement.hidden && !measurement.broken) mark("measurements", measurement.tag, measurement.atomIndices);
    }
    return marks;
}

/** Update badges in place so a frame change cannot move focus or interrupt a drag. */
export function showGroupMarks(button: HTMLButtonElement, marks: GroupMarks | undefined, labels: string[]): void {
    const notes = [...labels];
    for (const kind of ["regions", "measurements"] as const) {
        const tags = marks?.[kind] ?? [];
        const selector = "data-molsysviewer-group-" + kind;
        let badge = button.querySelector<HTMLSpanElement>("[" + selector + "]");
        if (!tags.length) {
            badge?.remove();
            continue;
        }
        const region = kind === "regions";
        if (!badge) {
            badge = document.createElement("span");
            badge.setAttribute(selector, "true");
            badge.setAttribute("aria-hidden", "true");
            Object.assign(badge.style, {
                fontSize: "10px", fontWeight: "700", borderRadius: "4px", padding: "1px 3px",
                background: region ? "#134e4a" : "#3b346e", color: region ? "#99f6e4" : "#e0e7ff",
                pointerEvents: "none", order: region ? "1" : "2",
            });
            button.appendChild(badge);
        }
        const text = (tags.length > 1 ? tags.length.toString() : "") + (region ? "R" : "M");
        if (text !== badge.textContent) badge.textContent = text;
        notes.push((region ? "Regions: " : "Measurements: ") + tags.join(", "));
    }
    button.title = notes.join("\n");
}
