import type { ContactPair, ContactPersistenceReport } from "../../managers/handlers/interaction-handlers";
import { makeButton } from "./ui-helpers";

export function persistenceGroupLabel(report: ContactPersistenceReport, group: number): string {
    const { chain_id, group_name, group_id } = report.groups[group];
    const name = [chain_id, group_name, group_id].filter(value => value !== null && value !== "").join(" ");
    return name ? `${name} [${group}]` : `Group ${group}`;
}

function makeTable(label: string, headers: string[]) {
    const scroll = document.createElement("div");
    scroll.style.overflowX = "auto";
    const table = document.createElement("table");
    table.setAttribute("aria-label", label);
    Object.assign(table.style, { fontSize: "11px", borderSpacing: "4px", whiteSpace: "nowrap" });
    const header = table.createTHead().insertRow();
    for (const text of headers) {
        const cell = document.createElement("th");
        cell.scope = "col";
        cell.textContent = text;
        header.appendChild(cell);
    }
    scroll.appendChild(table);
    return { scroll, body: table.createTBody() };
}

function percentage(fraction: number | null): string {
    return fraction === null ? "Undefined" : `${Number((100 * fraction).toPrecision(4))}%`;
}

export function persistenceMatrix(report: ContactPersistenceReport, open: (pair: ContactPair) => void): HTMLElement {
    const firstGroups = [...new Set(report.pairs.map(pair => pair.group_indices[0]))].sort((a, b) => a - b);
    const secondGroups = [...new Set(report.pairs.map(pair => pair.group_indices[1]))].sort((a, b) => a - b);
    const pairs = new Map(report.pairs.map(pair => [pair.group_indices.join(","), pair]));
    const labels = secondGroups.map(group => persistenceGroupLabel(report, group));
    const { scroll, body } = makeTable("Residue-pair persistence map", ["Group", ...labels]);
    for (const first of firstGroups) {
        const row = body.insertRow();
        const header = document.createElement("th");
        header.scope = "row";
        header.textContent = persistenceGroupLabel(report, first);
        row.appendChild(header);
        for (const second of secondGroups) {
            const cell = row.insertCell();
            const pair = pairs.get(`${first},${second}`);
            if (!pair) {
                cell.textContent = "—";
                cell.title = "Pair not listed on this page";
                continue;
            }
            const percent = percentage(pair.fraction);
            const button = makeButton(percent, () => open(pair.group_indices));
            button.setAttribute("aria-label", `${header.textContent} × ${persistenceGroupLabel(report, second)}, ${percent}`);
            button.setAttribute("data-molsysviewer-persistence-pair", pair.group_indices.join(":"));
            button.title = `${pair.numerator} / ${report.denominator} weighted presence`;
            if (pair.fraction !== null) button.style.backgroundColor = `rgba(13,148,136,${0.15 + 0.45 * pair.fraction})`;
            cell.appendChild(button);
        }
    }
    return scroll;
}

export function persistenceStatistics(report: ContactPersistenceReport): HTMLElement {
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    summary.textContent = "Pair statistics";
    const { scroll, body } = makeTable("Residue-pair statistics", ["Pair", "Present structures", "Weighted numerator", "Persistence"]);
    for (const pair of report.pairs) {
        const row = body.insertRow();
        for (const value of [pair.group_indices.map(group => persistenceGroupLabel(report, group)).join(" × "),
            pair.n_present, pair.numerator, percentage(pair.fraction)]) row.insertCell().textContent = String(value);
    }
    details.append(summary, scroll);
    return details;
}

export function persistenceFrames(frames: NonNullable<ContactPersistenceReport["frames"]>, go: (frame: number) => void): HTMLElement {
    const labels = { observed: "Observed", "evaluated-absent": "Evaluated, absent", unevaluated: "Unevaluated", excluded: "Excluded" };
    const { scroll, body } = makeTable("Residue-pair structure timeline", ["Structure", "Source", "Status", "Count", "Weight"]);
    for (const frame of frames) {
        const row = body.insertRow();
        const button = makeButton(String(frame.frame), () => go(frame.frame));
        button.setAttribute("aria-label", `Go to structure ${frame.frame}`);
        button.setAttribute("data-molsysviewer-persistence-frame", String(frame.frame));
        row.insertCell().appendChild(button);
        for (const value of [frame.source_frame, labels[frame.status], frame.count, frame.weight]) {
            row.insertCell().textContent = value === null ? "—" : String(value);
        }
    }
    return scroll;
}
