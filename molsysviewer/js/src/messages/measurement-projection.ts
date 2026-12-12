import type { MeasurementSeriesMessage, SetMeasurementSummariesMessage } from "./viewer-messages";

export type MeasurementSummary = {
    kind: "distance" | "angle" | "dihedral" | "measurement";
    tag: string;
    owner?: string;
    layerTag?: string;
    picks: number;
    hidden: boolean;
    atomIndices: number[];
    value: number | null;
    valueStatus?: string;
    unit: string;
    endpointLabels: string[];
    endpointPolicy: string;
    broken: boolean;
    brokenReason?: string;
};

export type MeasurementSettings = {
    endpointPolicyDefault: "atom" | "centroid" | "representative_atom";
    representativeAtoms: Record<"protein" | "nucleic" | "lipid" | "other", string>;
    structureIndex: number;
    systemLoaded: boolean;
};

export type MeasurementSeries = {
    tag: string;
    requestId: number | null;
    unit: string;
    nFrames: number;
    nValid?: number;
    mean?: number | null;
    meanKind?: "arithmetic" | "circular";
    resultantLength?: number | null;
    rows?: Array<{ frame: number; value: number | null; status: string }>;
    sparkline: number[];
    sparklineIndices: number[];
    seriesIndex: number | null;
};

export const defaultMeasurementSettings = (): MeasurementSettings => ({
    endpointPolicyDefault: "centroid",
    representativeAtoms: { protein: "CA", nucleic: "P", lipid: "P", other: "" },
    structureIndex: 0,
    systemLoaded: false,
});

/** The same Python records drive the native and remote workbenches. */
export function measurementSummaries(msg: SetMeasurementSummariesMessage): MeasurementSummary[] {
    if (!Array.isArray(msg.measurements)) return [];
    return msg.measurements.filter(item => typeof item?.tag === "string").map(item => ({
        kind: item.kind === "distance" || item.kind === "angle" || item.kind === "dihedral" ? item.kind : "measurement",
        tag: item.tag,
        owner: typeof item.owner === "string" ? item.owner : undefined,
        layerTag: typeof item.layer_tag === "string" ? item.layer_tag : undefined,
        picks: typeof item.n_picks === "number" ? item.n_picks : 0,
        hidden: !!item.hidden,
        atomIndices: Array.isArray(item.atom_indices) ? item.atom_indices.filter(Number.isSafeInteger) : [],
        value: Number.isFinite(item.value) ? item.value! : null,
        valueStatus: typeof item.value_status === "string" ? item.value_status : undefined,
        unit: typeof item.unit === "string" ? item.unit : "",
        endpointLabels: Array.isArray(item.endpoint_labels) ? item.endpoint_labels.filter(value => typeof value === "string") : [],
        endpointPolicy: typeof item.endpoint_policy === "string" ? item.endpoint_policy : "centroid",
        broken: !!item.broken,
        brokenReason: typeof item.broken_reason === "string" ? item.broken_reason : undefined,
    }));
}

export function measurementSettings(
    msg: Omit<SetMeasurementSummariesMessage, "op">, defaults = defaultMeasurementSettings(),
): MeasurementSettings {
    const policy = msg.endpoint_policy_default;
    const atoms = msg.representative_atoms;
    const fallback = defaults.representativeAtoms;
    return {
        endpointPolicyDefault: policy === "atom" || policy === "centroid" || policy === "representative_atom"
            ? policy : defaults.endpointPolicyDefault,
        representativeAtoms: {
            protein: typeof atoms?.protein === "string" ? atoms.protein : fallback.protein,
            nucleic: typeof atoms?.nucleic === "string" ? atoms.nucleic : fallback.nucleic,
            lipid: typeof atoms?.lipid === "string" ? atoms.lipid : fallback.lipid,
            other: typeof atoms?.other === "string" ? atoms.other : fallback.other,
        },
        structureIndex: typeof msg.structure_index === "number" ? msg.structure_index : defaults.structureIndex,
        systemLoaded: typeof msg.system_loaded === "boolean" ? msg.system_loaded : defaults.systemLoaded,
    };
}

export function measurementSeries(msg: MeasurementSeriesMessage): MeasurementSeries {
    const sparkline: number[] = [], sparklineIndices: number[] = [];
    const indices = msg.sparkline_indices;
    if (Array.isArray(msg.sparkline)) {
        msg.sparkline.forEach((value, i) => {
            if (!Number.isFinite(value)) return;
            // Filtering the arrays independently would assign values to other frames.
            if (indices !== undefined) {
                if (!Array.isArray(indices) || !Number.isSafeInteger(indices[i]) || indices[i] < 0) return;
                sparklineIndices.push(indices[i]);
            }
            sparkline.push(value);
        });
    }
    return {
        tag: typeof msg.tag === "string" ? msg.tag : "",
        requestId: typeof msg.request_id === "number" ? msg.request_id : null,
        unit: typeof msg.unit === "string" ? msg.unit : "",
        nFrames: typeof msg.n_frames === "number" ? msg.n_frames : 0,
        nValid: msg.n_valid,
        mean: Number.isFinite(msg.mean) ? msg.mean : null,
        meanKind: msg.mean_kind,
        resultantLength: Number.isFinite(msg.resultant_length) ? msg.resultant_length : null,
        rows: Array.isArray(msg.rows) ? msg.rows.filter(row => Number.isSafeInteger(row?.frame) && row.frame >= 0
            && typeof row.status === "string" && (row.value === null || Number.isFinite(row.value)))
            .map(row => ({ ...row })) : undefined,
        sparkline, sparklineIndices,
        seriesIndex: typeof msg.series_index === "number" ? msg.series_index : null,
    };
}
