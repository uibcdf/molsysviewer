import { createSecureRuntimeId } from "../messages/popup-channel";
import { FloatingDataCard } from "./floating-data-card";
import type { Destination, TabTarget } from "./presentation-surface";

export type ResultPlotSpec = {
    id: string;
    addon: string;
    tag: string;
    title: string;
    y_label: string;
    x_label?: string;
    points: Array<{ key: string; value: number; label: string; x_tick?: string }>;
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
    destination?: Destination;
    retry: HTMLButtonElement;
};

const svgNamespace = "http://www.w3.org/2000/svg";

export class ResultPlotOverlay {
    private readonly entries = new Map<string, Entry>();
    private bottomInset = 0;

    constructor(
        private readonly host: HTMLElement,
        private readonly notify: (message: Record<string, unknown>) => void,
        private readonly canSelect: () => boolean,
        private readonly openResult: (id: string, destination: Destination) => Promise<string | void>,
        private readonly destinations: () => Destination[],
        private readonly tab: () => TabTarget | undefined,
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
        const tickPoints = spec.points.flatMap((point, index) => point.x_tick ? [{ index, label: point.x_tick }] : []);
        let redrawTicks: (width: number) => void = () => {};
        const card = new FloatingDataCard(this.host, {
            tag: spec.id,
            title: spec.title,
            width: 450,
            height: spec.x_label || tickPoints.length ? 258 : 228,
            onResize: (width) => redrawTicks(width),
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
        viewport.style.cssText = "overflow:hidden;min-height:60px;min-width:0;flex:1";
        const plot = doc.createElement("div");
        plot.dataset.molsysviewerResultPlotArea = "true";
        plot.style.cssText = "position:relative;width:100%;height:100%";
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
        const pointX = (index: number) => 5 + 90 * (index + 0.5) / spec.points.length;
        const choices = this.destinations();
        const chooser = doc.createElement("select");
        chooser.setAttribute("aria-label", "Result destination");
        chooser.style.cssText = "float:right;max-width:55%;font:inherit";
        for (const destination of choices) {
            const option = doc.createElement("option");
            option.value = destination;
            option.textContent = { tab: "New tab", notebook: "Notebook", window: "New window" }[destination];
            chooser.append(option);
        }
        if (choices.length > 1) axis.append(chooser);
        const retry = doc.createElement("button");
        retry.type = "button";
        retry.hidden = true;
        body.append(axis, viewport);
        if (tickPoints.length) {
            const ticks = doc.createElement("div");
            ticks.dataset.molsysviewerResultPlotTicks = "true";
            ticks.style.cssText = "position:relative;flex:none;height:1.2em;font-size:11px";
            redrawTicks = (width) => {
                const count = Math.min(tickPoints.length, Math.max(2, Math.min(6, Math.floor(width / 75))));
                const labels = Array.from({ length: count }, (_, i) => {
                    const { index, label } = tickPoints[count === 1 ? 0 : Math.round(i * (tickPoints.length - 1) / (count - 1))];
                    const tick = doc.createElement("span");
                    tick.textContent = label;
                    tick.title = label;
                    const offset = count === 1 ? -50 : i === 0 ? 0 : i === count - 1 ? -100 : -50;
                    tick.style.cssText = `position:absolute;left:${pointX(index)}%;transform:translateX(${offset}%);white-space:nowrap;max-width:27%;overflow:hidden;text-overflow:ellipsis`;
                    return tick;
                });
                ticks.replaceChildren(...labels);
            };
            redrawTicks(card.body.clientWidth || 450);
            body.append(ticks);
        }
        if (spec.x_label) {
            const xAxis = doc.createElement("div");
            xAxis.style.cssText = "text-align:center;flex:none";
            xAxis.textContent = spec.x_label;
            body.append(xAxis);
        }
        body.append(status, retry);
        card.body.append(body);
        const entry: Entry = { card, status, retry };
        this.entries.set(spec.id, entry);

        const scale = Math.max(...spec.points.map(point => Math.abs(point.value))) || 1;
        const scaled = spec.points.map(point => point.value / scale);
        const min = Math.min(...scaled), max = Math.max(...scaled);
        const heights = scaled.map(value => max === min ? 52 : 90 - 76 * (value - min) / (max - min));
        const labels = spec.points.map(point => `${point.label} · ${spec.y_label} ${point.value}`);
        const buttons = spec.points.map((point, index) => {
            const button = doc.createElement("button");
            const left = pointX(index), height = heights[index];
            const label = labels[index];
            button.type = "button";
            button.title = label;
            button.setAttribute("aria-label", label);
            button.setAttribute("aria-pressed", "false");
            button.tabIndex = index === 0 ? 0 : -1;
            button.style.cssText = `position:absolute;left:${left}%;top:${height}%;transform:translate(-50%,-50%);width:min(24px, ${90 / spec.points.length}%);height:24px;display:grid;place-items:center;padding:0;border:0;border-radius:50%;background:transparent;cursor:pointer;color:#83d5f4`;
            const dot = doc.createElement("span");
            const size = spec.points.length > 40 ? 4 : 10;
            dot.style.cssText = `width:${size}px;height:${size}px;border-radius:50%;background:currentColor;pointer-events:none`;
            button.append(dot);
            plot.append(button);
            return button;
        });
        const nearestPoint = (event: MouseEvent) => {
            const bounds = plot.getBoundingClientRect();
            let closest = -1, best = 12 ** 2;
            for (let i = 0; i < buttons.length; i++) {
                const x = bounds.left + bounds.width * pointX(i) / 100;
                const y = bounds.top + bounds.height * heights[i] / 100;
                const distance = (event.clientX - x) ** 2 + (event.clientY - y) ** 2;
                if (distance < best) {
                    best = distance;
                    closest = i;
                }
            }
            return closest;
        };
        plot.addEventListener("pointermove", event => {
            if (spec.points.length <= 40 || entry.request) return;
            const index = nearestPoint(event);
            if (index >= 0 && status.textContent !== labels[index]) status.textContent = labels[index];
        });
        plot.addEventListener("click", event => {
            if (event.target !== plot) return;
            const index = nearestPoint(event);
            if (index >= 0) buttons[index].click();
        });
        buttons.forEach((button, index) => {
            const focusPoint = (active: number) => buttons.forEach((item, i) => { item.tabIndex = active === i ? 0 : -1; });
            button.addEventListener("focus", () => {
                focusPoint(index);
                if (!entry.request) status.textContent = labels[index];
            });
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
                status.textContent = labels[index];
                const request = createSecureRuntimeId("result-plot-request");
                entry.retry.hidden = true;
                entry.destination = chooser.value as Destination;
                const tab = entry.destination === "tab" ? this.tab() : undefined;
                if (entry.destination === "tab" && !tab) {
                    status.textContent = "The collection is not ready. Select the result again.";
                    return;
                }
                entry.request = request;
                entry.replyTimer = setTimeout(() => {
                    entry.request = undefined;
                    status.textContent = "The add-on did not respond. Select the result again to retry.";
                }, 30000);
                this.notify({ event: "result_plot_selected", card_id: spec.id, key: point.key, request_id: request,
                    ...(tab ? { tab } : {}) });
            });
        });
    }

    async feedback(reply: ResultPlotFeedback): Promise<void> {
        const entry = this.entries.get(reply.card_id);
        if (!entry || entry.request !== reply.request_id) return;
        clearTimeout(entry.replyTimer);
        const handle = reply.presentation_id;
        const destination = entry.destination;
        if (!handle || !destination) {
            entry.request = undefined;
            if (reply.message) entry.status.textContent = reply.message;
            return;
        }
        await this.present(entry, handle, destination, reply.message);
    }

    private async present(entry: Entry, handle: string, destination: Destination, message?: string) {
        entry.retry.hidden = true;
        try {
            message = (await this.openResult(handle, destination)) || message;
        } catch (error) {
            message = error instanceof Error ? error.message : String(error);
            entry.retry.textContent = destination === "window" ? "Retry window" : "Retry presentation";
            entry.retry.onclick = () => {
                entry.request = handle;
                void this.present(entry, handle, destination);
            };
            entry.retry.hidden = false;
        }
        entry.request = undefined;
        if (message) entry.status.textContent = message;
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
