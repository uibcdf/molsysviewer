import type { ScalarScale } from "../../messages/scalar-scale";
import type { PanelContext } from "./types";
import { makeButton } from "./ui-helpers";

const hex = (rgb: number) => "#" + rgb.toString(16).padStart(6, "0");

/** Python rounds the normalized value to the nearest palette index. */
function ramp(palette: number[]) {
    if (palette.length === 1) return hex(palette[0]);
    const stops = palette.map((color, i) => {
        const pct = (offset: number) => Math.min(100, Math.max(0, 100 * (i + offset) / (palette.length - 1)));
        return `${hex(color)} ${pct(-0.5)}% ${pct(0.5)}%`;
    });
    return `linear-gradient(to right, ${stops.join(", ")})`;
}

function bound(label: string, unit: string, value: number) {
    const field = document.createElement("label");
    field.textContent = label;
    const input = document.createElement("input");
    input.type = "number";
    input.step = "any";
    input.required = true;
    input.value = String(value);
    input.setAttribute("aria-label", `${label} (${unit})`);
    Object.assign(input.style, {
        display: "block", width: "100%", minWidth: "0", boxSizing: "border-box", marginTop: "3px",
        padding: "4px", borderRadius: "4px", color: "#f8fafc", background: "#0e151e", border: "1px solid #8494a8",
    });
    field.appendChild(input);
    return { field, input };
}

export function scalarLegend(scale: ScalarScale, ctx?: PanelContext, tag?: string): HTMLElement {
    const [low, high] = scale.value_range;
    const card = document.createElement("figure");
    card.setAttribute("data-molsysviewer-scalar-legend", tag === undefined ? "whole" : "region");
    card.setAttribute("aria-label", `${scale.name} scale for ${tag === undefined ? "Whole" : "region " + tag}`);
    Object.assign(card.style, {
        display: "grid", gridTemplateColumns: "minmax(0, 1fr)", gap: "6px", margin: "0", padding: "10px",
        minWidth: "0", fontSize: "12px", lineHeight: "1.4", overflowWrap: "anywhere", borderRadius: "7px",
        background: "#1b2532", color: "#f1f5f9", border: "1px solid #465669",
    });
    const caption = document.createElement("figcaption");
    caption.textContent = `${scale.name} · ${scale.unit}`;
    caption.style.fontWeight = "650";
    const source = document.createElement("div");
    source.textContent = `Source · ${scale.source}`;
    source.style.color = "#c5d2e1";
    const sampled = scale.palette_size > scale.palette.length;
    const colors = low === high ? [scale.palette[0]] : scale.palette;
    const axis = document.createElement("div");
    axis.textContent = low === high ? `Fixed at ${low} · first colour` : `${low} to ${high} · ${scale.palette_name || "Custom palette"}${sampled ? " (preview)" : ""}`;
    const bar = document.createElement("div");
    bar.setAttribute("role", "img");
    bar.setAttribute("aria-label", colors.length === 1
        ? `Single colour ${hex(colors[0])}` : `${low} maps to ${hex(colors[0])}, ${high} maps to ${hex(colors[colors.length - 1])}`);
    Object.assign(bar.style, {
        height: "12px", border: "1px solid #a9b8cb", borderRadius: "3px", background: ramp(colors),
    });
    const key = document.createElement("div");
    const swatch = document.createElement("span");
    swatch.setAttribute("aria-hidden", "true");
    Object.assign(swatch.style, {
        display: "inline-block", width: "10px", height: "10px", background: hex(scale.missing_color),
        marginRight: "6px", borderRadius: "2px", border: "1px solid #a9b8cb", verticalAlign: "middle",
    });
    const noun = scale.element + (scale.total === 1 ? "" : "s");
    key.append(swatch, `Missing · ${scale.missing} of ${scale.total} mapped ${noun} (${hex(scale.missing_color)})`);
    const note = document.createElement("div");
    note.style.color = "#c5d2e1";
    note.textContent = scale.total === scale.missing ? "No measured values. The range is explicit."
        : "Zero is a value. Unmapped items keep their other colours.";
    card.append(caption, source, bar, axis, key, note);
    if (!ctx) return card;

    const inputs = document.createElement("div");
    Object.assign(inputs.style, { display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: "8px" });
    const min = bound("Minimum", scale.unit, low);
    const max = bound("Maximum", scale.unit, high);
    inputs.append(min.field, max.field);
    const status = document.createElement("div");
    status.setAttribute("role", "status");
    status.style.color = "#ffdfa2";
    const apply = makeButton("Apply range", () => {
        const a = min.input.valueAsNumber, b = max.input.valueAsNumber;
        const invalid = a > b || !Number.isFinite(b - a);
        for (const control of [min, max]) control.input.setAttribute("aria-invalid", String(invalid));
        if (invalid) {
            status.textContent = "Enter two finite limits with minimum ≤ maximum.";
            return;
        }
        status.textContent = "";
        const details = { scale_id: scale.scale_id, value_range: [a, b] };
        if (tag === undefined) ctx.onAction("rescale_whole_property", details);
        else ctx.onAction("rescale_region_property", { ...details, tag });
    });
    card.append(inputs, apply, status);
    return card;
}
