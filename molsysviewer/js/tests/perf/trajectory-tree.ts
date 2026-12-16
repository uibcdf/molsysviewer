/** Observe Mol*'s serial updateSubtree on one data state in the HP35 probe. */
import type { State, StateObjectCell } from "molstar/lib/mol-state";

type Representation = {
    geometryVersion: number; props: { visuals?: string[] };
    renderObjects: readonly { id: number; type: string }[];
};
type Stage = {
    transformer: string; startMs: number; endMs: number;
    representation?: string; sameRepresentation?: boolean;
    component?: string; atoms?: number; visuals?: string[]; objectTypes?: string[];
    geometryBefore?: number; geometryAfter?: number;
    objectsBefore?: number; objectsAfter?: number; retainedObjects?: number;
};

function representation(cell: StateObjectCell) {
    const params = cell.transform.params as { type?: { name?: string } } | undefined;
    const repr = (cell.obj?.data as { repr?: Representation } | undefined)?.repr;
    return { name: params?.type?.name, repr };
}

/** The state emits processing/ok around each updateNode, before visiting children.
 * Inspect queue depth without changing enqueue or the returned task. In 5.13.1
 * the first queued item is accepted synchronously. The time through isUpdating
 * includes task dispatch and is an upper bound on any queue wait.
 */
export function observeTree(state: State) {
    let origin = 0, enteredMs = -1, leftMs = -1, queueDepth = -1;
    let stages: Stage[] = [];
    let open: { ref: string; stage: Stage; repr?: Representation; ids?: Set<number> } | undefined;
    let failure: string | undefined;
    const updating = state.behaviors.isUpdating.subscribe(value => {
        if (!origin) return;
        const now = performance.now() - origin;
        if (value && enteredMs < 0) enteredMs = now;
        else if (!value && enteredMs >= 0 && leftMs < 0) leftMs = now;
        else failure = "Unexpected state update during a single seek";
    });
    const cells = state.events.cell.stateUpdated.subscribe(({ ref, cell }) => {
        if (!origin) return;
        if (cell.status === "error") failure = "Failed transform " + cell.transform.transformer.id;
        if (cell.status === "processing") {
            if (open || enteredMs < 0 || leftMs >= 0) {
                failure = "Overlapping or unowned cell update";
                return;
            }
            const stage: Stage = { transformer: cell.transform.transformer.id, startMs: performance.now() - origin, endMs: -1 };
            open = { ref, stage };
            if (stage.transformer.endsWith(".structure-representation-3d")) {
                const { name, repr } = representation(cell);
                open.repr = repr;
                open.ids = new Set(repr?.renderObjects.map(o => o.id));
                stage.representation = name;
                stage.geometryBefore = repr?.geometryVersion;
                stage.objectsBefore = open.ids.size;
            }
        } else if (cell.status === "ok" && open?.ref === ref) {
            const { stage, ids } = open;
            stage.endMs = performance.now() - origin;
            if (ids) {
                const { repr } = representation(cell);
                if (!repr || !open.repr || !stage.representation) {
                    failure = "Missing native representation";
                    return;
                }
                const objects = repr.renderObjects;
                const parent = state.cells.get(cell.transform.parent)?.obj;
                stage.component = parent?.label;
                stage.atoms = (parent?.data as { elementCount?: number })?.elementCount;
                stage.visuals = repr.props.visuals?.slice();
                stage.objectTypes = [...new Set(objects.map(o => o.type))].sort();
                stage.sameRepresentation = open.repr === repr;
                stage.geometryAfter = repr.geometryVersion;
                stage.objectsAfter = objects.length;
                stage.retainedObjects = objects.filter(o => ids.has(o.id)).length;
            }
            stages.push(stage);
            open = undefined;
        }
    });
    return {
        start(at: number) {
            if (origin || state.behaviors.isUpdating.value) throw Error("Seek began during another state update");
            // Private to the inspected Mol* version. Refuse unsupported probes
            // instead of treating an absent queue counter as zero.
            const queue = Reflect.get(state, "updateQueue");
            if (!Number.isInteger(queue?.length)) throw Error("Cannot inspect Mol* state queue");
            queueDepth = queue.length;
            stages = [];
            enteredMs = leftMs = -1;
            origin = at;
        },
        finish() {
            if (failure || open || enteredMs < 0 || leftMs < enteredMs || !stages.length)
                throw Error(failure ?? "Incomplete Mol* update");
            origin = 0;
            return { queueDepth, enteredMs, leftMs, stages };
        },
        dispose() {
            updating.unsubscribe();
            cells.unsubscribe();
        },
    };
}
