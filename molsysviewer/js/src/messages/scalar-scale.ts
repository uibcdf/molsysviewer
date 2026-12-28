/** A Studio legend is a projection of one layer. The measurements stay in Python. */
export interface ScalarScale {
    scale_id: string;
    name: string;
    source: string;
    unit: string;
    element: "atom" | "group";
    value_range: [number, number];
    palette: number[];
    palette_size: number;
    palette_name: string | null;
    missing_color: number;
    missing: number;
    total: number;
}

const rgb = (n: number) => Number.isInteger(n) && n >= 0 && n <= 0xffffff;

export function scalarScale(value?: ScalarScale): ScalarScale | undefined {
    if (!value || ![value.scale_id, value.name, value.source, value.unit].every(s => typeof s === "string" && s.trim())
        || (value.element !== "atom" && value.element !== "group")
        || (value.palette_name !== null && typeof value.palette_name !== "string")
        || !Number.isSafeInteger(value.total) || !Number.isSafeInteger(value.missing)
        || value.total < 1 || value.missing < 0 || value.missing > value.total
        || !Number.isSafeInteger(value.palette_size) || value.palette_size < 1 || !rgb(value.missing_color)
        || !Array.isArray(value.palette) || value.palette.length !== Math.min(256, value.palette_size)
        || !value.palette.every(rgb)
        || !Array.isArray(value.value_range) || value.value_range.length !== 2
        || !value.value_range.every(Number.isFinite)) return undefined;
    const [low, high] = value.value_range;
    if (low > high || !Number.isFinite(high - low)) return undefined;
    return { ...value, value_range: [low, high], palette: [...value.palette] };
}

export function scaleFields(value?: ScalarScale) {
    const scale = scalarScale(value);
    return scale ? { scalar_scale: scale } : {};
}
