import type { MeasurementSeries } from "../../messages/measurement-projection";

/** An expanded tag owns either a single outstanding request or its completed reply. */
export class MeasurementSeriesRequests {
    private readonly expanded = new Map<string, number | MeasurementSeries>();
    private nextId = 1;

    constructor(private readonly send: (tag: string, requestId: number) => void) {}

    has(tag: string): boolean { return this.expanded.has(tag); }

    get(tag: string): MeasurementSeries | undefined {
        const entry = this.expanded.get(tag);
        return typeof entry === "number" ? undefined : entry;
    }

    toggle(tag: string): void {
        if (!this.expanded.delete(tag)) this.request(tag);
    }

    refresh(tags: ReadonlySet<string>): void {
        for (const tag of this.expanded.keys()) {
            if (tags.has(tag)) this.request(tag);
            else this.expanded.delete(tag);
        }
    }

    receive(reply: MeasurementSeries): boolean {
        const expected = this.expanded.get(reply.tag);
        if (typeof expected !== "number" || expected !== reply.requestId) return false;
        this.expanded.set(reply.tag, reply);
        return true;
    }

    clear(): void { this.expanded.clear(); }

    private request(tag: string): void {
        const id = this.nextId++;
        this.expanded.set(tag, id);
        this.send(tag, id);
    }
}
