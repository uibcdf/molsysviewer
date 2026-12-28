import type { ContactOrder, ContactPair, ContactPersistenceReport, ContactRow, ContactTable } from "../../managers/handlers/interaction-handlers";
import { makeButton } from "./ui-helpers";

export function persistenceGroupLabel(report: Pick<ContactPersistenceReport, "groups">, group: number): string {
    const { chain_id, group_name, group_id } = report.groups[group];
    const name = [chain_id, group_name, group_id].filter(value => value !== null && value !== "").join(" ");
    return name ? `${name} [${group}]` : `Group ${group}`;
}

export function makeTable(label: string, headers: string[]) {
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
    return { scroll, header, body: table.createTBody() };
}

export function percentage(fraction: number | null): string {
    return fraction === null ? "Undefined" : `${Number((100 * fraction).toPrecision(4))}%`;
}

export function contactTable(table: ContactTable, sortBy: (order: ContactOrder) => void,
    pick: (row: ContactRow) => void, page: (offset: number) => void): HTMLElement {
    const columns: [ContactOrder["sort"], string][] = [
        ["occurrence_index", "ID"], ["group_indices", "Groups"], ["interaction_type", "Family"],
        ["distance", table.distance_unit ? `Distance (${table.distance_unit})` : "Distance"], ["fraction", "Persistence"],
    ];
    const { scroll, header, body } = makeTable("Contact observations", columns.map(([, name]) => name));
    columns.forEach(([sort, label], i) => {
        const active = table.sort === sort;
        const button = makeButton(label + (active ? table.descending ? " ↓" : " ↑" : ""),
            () => sortBy({ sort, descending: active && !table.descending }));
        button.setAttribute("aria-label", `Sort by ${label}`);
        if (active) header.cells[i].setAttribute("aria-sort", table.descending ? "descending" : "ascending");
        header.cells[i].replaceChildren(button);
    });
    for (const item of table.rows) {
        const row = body.insertRow();
        const id = String(item.occurrence_index);
        row.setAttribute("data-molsysviewer-contact-id", id);
        const button = makeButton("#" + id, () => pick(item));
        button.setAttribute("aria-label", `Select participants and inspect contact ${id}`);
        button.title = `Select participants and inspect relation ${item.relation_index}`;
        if (item.occurrence_index === table.selected) {
            row.setAttribute("aria-current", "true");
            row.style.backgroundColor = "rgba(13,148,136,0.45)";
        }
        row.insertCell().appendChild(button);
        for (const text of [item.group_indices.join(" × "), item.interaction_type,
            item.distance === null ? "—" : String(item.distance), percentage(item.fraction)]) row.insertCell().textContent = text;
    }
    const controls = document.createElement("div");
    if (table.offset > 0) controls.appendChild(makeButton("Previous contacts", () => page(Math.max(0, table.offset - 12))));
    const next = table.next_offset;
    if (next !== null) controls.appendChild(makeButton("Next contacts", () => page(next)));
    scroll.appendChild(controls);
    return scroll;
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
            if (report.linked?.group_pair.join(":") === pair.group_indices.join(":")) {
                button.setAttribute("aria-current", "true");
                button.style.outline = "2px solid #67e8f9";
            }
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

type Frames = NonNullable<ContactPersistenceReport["frames"]>;
const labels = { observed: "Observed", "evaluated-absent": "Evaluated, absent", unevaluated: "Unevaluated", excluded: "Excluded" };

/** One bar per loaded structure on this page. Missing counts have no baseline. */
export function persistenceChart(frames: Frames, peakCount: number, current: number, go: (frame: number) => void): HTMLElement {
    const chart = document.createElement("div");
    chart.setAttribute("role", "group");
    chart.setAttribute("aria-label", "Contact observations by loaded structure");
    Object.assign(chart.style, { fontSize: "11px", minWidth: "0", fontVariantNumeric: "tabular-nums" });
    const heading = document.createElement("div");
    heading.textContent = `Observations per loaded structure · Peak ${peakCount}`;
    const plot = document.createElement("div");
    Object.assign(plot.style, { display: "flex", gap: "2px", overflowX: "auto", padding: "4px 2px" });
    const legend = document.createElement("div");
    legend.textContent = "0  Evaluated, absent · U  Unevaluated · X  Excluded";
    legend.style.color = "#cbd5e1";
    const readout = document.createElement("div");
    readout.style.marginTop = "4px";
    const describe = (item: Frames[number]) => [
        `Structure ${item.frame}`, `source ${item.source_frame ?? "unknown"}`, labels[item.status],
        item.count === null ? "no count" : `${item.count} observation${item.count === 1 ? "" : "s"}`,
        item.weight === null ? "no weight" : `weight ${item.weight}`,
    ].join(" · ");
    const active = frames.find(item => item.frame === current);
    const reset = () => { readout.textContent = active ? describe(active) : `Structure ${current} is outside this page.`; };
    reset();
    const peak = Math.max(1, peakCount);
    for (const item of frames) {
        const button = makeButton("", () => go(item.frame));
        button.setAttribute("data-molsysviewer-contact-bar", String(item.frame));
        button.setAttribute("aria-label", describe(item));
        if (current === item.frame) button.setAttribute("aria-current", "step");
        Object.assign(button.style, { flex: "1 0 26px", display: "flex", flexDirection: "column", gap: "3px",
            alignItems: "center", padding: "4px 1px", outlineOffset: "-2px",
            borderColor: current === item.frame ? "#67e8f9" : "transparent" });
        const value = document.createElement("span");
        value.textContent = item.count === null ? (item.status === "excluded" ? "X" : "U") : String(item.count);
        const track = document.createElement("span");
        track.setAttribute("aria-hidden", "true");
        Object.assign(track.style, { width: "65%", height: "44px", display: "flex", alignItems: "end" });
        if (item.count !== null) {
            const bar = document.createElement("span");
            Object.assign(bar.style, { width: "100%", height: `${100 * item.count / peak}%`, minHeight: "2px",
                borderRadius: "2px", background: item.count ? "#5eead4" : "#cbd5e1" });
            track.appendChild(bar);
        } else {
            track.style.borderLeft = "1px dashed #94a3b8";
        }
        button.append(value, track, String(item.frame));
        const inspect = () => { readout.textContent = describe(item); };
        button.addEventListener("mouseenter", inspect);
        button.addEventListener("focus", inspect);
        button.addEventListener("mouseleave", reset);
        button.addEventListener("blur", reset);
        button.addEventListener("keydown", event => {
            if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
            event.preventDefault();
            const next = event.key === "ArrowLeft" ? button.previousElementSibling : button.nextElementSibling;
            (next as HTMLButtonElement | null)?.focus();
        });
        plot.appendChild(button);
    }
    chart.append(heading, plot, legend, readout);
    return chart;
}

export function persistenceFrames(frames: Frames, go: (frame: number) => void): HTMLElement {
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
