import { createSecureRuntimeId } from "../messages/popup-channel";
import { FloatingDataCard } from "./floating-data-card";

export type ResultPlotSpec = {
    id: string;
    addon: string;
    tag: string;
    title: string;
    y_label: string;
    points: Array<{ key: string; value: number; label: string }>;
};

export type ResultPlotFeedback = {
    op: "result_plot_feedback";
    card_id: string;
    request_id: string;
    message?: string;
    presentation_id?: string;
};

type Entry = {
    card: FloatingDataCard;
    status: HTMLElement;
    request?: string;
    replyTimer?: ReturnType<typeof setTimeout>;
};

const svgNamespace = "http://www.w3.org/2000/svg";

export class ResultPlotOverlay {
    private readonly entries = new Map<string, Entry>();
    private bottomInset = 0;

    constructor(
        private readonly host: HTMLElement,
        private readonly notify: (message: Record<string, unknown>) => void,
        private readonly canSelect: () => boolean,
        private readonly openResult: (id: string) => Promise<string | void>,
    ) {}

    set(specs: ResultPlotSpec[]): void {
        const keep = new Set(specs.map(spec => spec.id));
        for (const id of this.entries.keys()) {
            if (!keep.has(id)) this.remove(id);
        }
        for (const spec of specs) {
            if (!this.entries.has(spec.id)) this.makeCard(spec);
        }
    }

    private makeCard(spec: ResultPlotSpec): void {
        const shift = (this.entries.size % 4) * 24;
        const card = new FloatingDataCard(this.host, {
            tag: spec.id,
            title: spec.title,
            width: 450,
            height: 228,
            left: Math.max(10, (this.host.clientWidth || 800) / 2 - 225 + shift),
            top: Math.max(10, 18 + shift),
            onClose: () => {
                this.remove(spec.id);
                this.notify({ event: "result_plot_closed", card_id: spec.id });
            },
        });
        card.card.dataset.molsysviewerResultPlot = spec.id;
        card.setBottomInset(this.bottomInset);
        const doc = card.body.ownerDocument;
        const body = doc.createElement("div");
        body.style.cssText = "display:flex;flex-direction:column;box-sizing:border-box;height:100%;min-height:0;padding:10px;gap:6px";
        const axis = doc.createElement("div");
        axis.textContent = spec.y_label;
        const viewport = doc.createElement("div");
        viewport.style.cssText = "overflow:auto;min-height:72px;flex:1";
        const plot = doc.createElement("div");
        plot.style.cssText = `position:relative;height:100%;min-height:60px;min-width:${Math.max(220, spec.points.length * 28)}px`;
        const svg = doc.createElementNS(svgNamespace, "svg");
        svg.setAttribute("viewBox", "0 0 100 100");
        svg.setAttribute("preserveAspectRatio", "none");
        svg.setAttribute("aria-hidden", "true");
        svg.style.cssText = "position:absolute;inset:0;width:100%;height:100%;pointer-events:none";
        const grid = doc.createElementNS(svgNamespace, "path");
        grid.setAttribute("d", "M 4 14 H 96 M 4 52 H 96 M 4 90 H 96");
        grid.setAttribute("stroke", "rgba(212,224,241,0.32)");
        grid.setAttribute("vector-effect", "non-scaling-stroke");
        svg.append(grid);
        plot.append(svg);
        viewport.append(plot);
        const status = doc.createElement("div");
        status.setAttribute("role", "status");
        status.style.cssText = "min-height:1.4em;overflow:auto;max-height:3.8em;overflow-wrap:anywhere";
        body.append(axis, viewport, status);
        card.body.append(body);
        const entry: Entry = { card, status };
        this.entries.set(spec.id, entry);

        const scale = Math.max(...spec.points.map(point => Math.abs(point.value))) || 1;
        const scaled = spec.points.map(point => point.value / scale);
        const min = Math.min(...scaled), max = Math.max(...scaled);
        const buttons = spec.points.map((point, index) => {
            const button = doc.createElement("button");
            const height = max === min ? 52 : 90 - 76 * (scaled[index] - min) / (max - min);
            const left = 5 + 90 * (index + 0.5) / spec.points.length;
            const label = `${point.label} · ${spec.y_label} ${point.value}`;
            button.type = "button";
            button.title = label;
            button.setAttribute("aria-label", label);
            button.setAttribute("aria-pressed", "false");
            button.tabIndex = index === 0 ? 0 : -1;
            button.style.cssText = `position:absolute;left:${left}%;top:${height}%;transform:translate(-50%,-50%);width:24px;height:24px;display:grid;place-items:center;padding:0;border:0;border-radius:50%;background:transparent;cursor:pointer;color:#83d5f4`;
            const dot = doc.createElement("span");
            dot.style.cssText = "width:10px;height:10px;border-radius:50%;background:currentColor;pointer-events:none";
            button.append(dot);
            plot.append(button);
            return button;
        });
        buttons.forEach((button, index) => {
            const focusPoint = (active: number) => buttons.forEach((item, i) => { item.tabIndex = active === i ? 0 : -1; });
            button.addEventListener("focus", () => focusPoint(index));
            button.addEventListener("keydown", event => {
                const next = event.key === "ArrowRight" ? (index + 1) % buttons.length
                    : event.key === "ArrowLeft" ? (index + buttons.length - 1) % buttons.length
                    : event.key === "Home" ? 0 : event.key === "End" ? buttons.length - 1 : undefined;
                if (next === undefined) return;
                event.preventDefault();
                event.stopPropagation();
                buttons[next].focus();
            });
            button.addEventListener("click", () => {
                if (this.entries.get(spec.id) !== entry || entry.request) return;
                if (!this.canSelect()) { status.textContent = "Update the view before inspecting a result."; return; }
                const point = spec.points[index];
                for (const item of buttons) {
                    item.setAttribute("aria-pressed", String(item === button));
                    item.style.color = item === button ? "#fbbf72" : "#83d5f4";
                }
                status.textContent = `${point.label} · ${spec.y_label} ${point.value}`;
                const request = createSecureRuntimeId("result-plot-request");
                entry.request = request;
                entry.replyTimer = setTimeout(() => {
                    entry.request = undefined;
                    status.textContent = "The add-on did not respond. Select the result again to retry.";
                }, 30000);
                this.notify({ event: "result_plot_selected", card_id: spec.id, key: point.key, request_id: request });
            });
        });
    }

    async feedback(reply: ResultPlotFeedback): Promise<void> {
        const entry = this.entries.get(reply.card_id);
        if (!entry || entry.request !== reply.request_id) return;
        clearTimeout(entry.replyTimer);
        let message = reply.message;
        try {
            if (reply.presentation_id) message = (await this.openResult(reply.presentation_id)) || message;
        } catch (error) {
            message = error instanceof Error ? error.message : String(error);
        }
        if (this.entries.get(reply.card_id) === entry) {
            entry.request = undefined;
            if (message) entry.status.textContent = message;
        }
    }

    setBottomInset(pixels: number): void {
        this.bottomInset = pixels;
        for (const { card } of this.entries.values()) card.setBottomInset(pixels);
    }

    private remove(id: string): void {
        const entry = this.entries.get(id);
        if (!entry) return;
        this.entries.delete(id);
        clearTimeout(entry.replyTimer);
        entry.card.dispose();
    }

    dispose(): void {
        for (const id of this.entries.keys()) this.remove(id);
    }
}
