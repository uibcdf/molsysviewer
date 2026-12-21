/** Bounded Movie appearance values; received against the Python catalogue/oracle. */
export const movieRepresentationTypes = [
    "backbone", "ball-and-stick", "carbohydrate", "cartoon", "ellipsoid", "gaussian-surface",
    "gaussian-volume", "line", "molecular-surface", "point", "putty", "spacefill",
] as const;

type SectionVector = [number, number, number];
export type AppearanceValue = number | string | { ambient: number; diffuse: number } | SectionVector;
export type Appearance = { domain: string; tag: string | null; property: string; value: AppearanceValue };
export const continuousAppearance = new Set(["color", "alpha", "background", "lighting", "point", "normal"]);
export const colorInterpolation = "linear-light-srgb-half-up@1";
const normalArcTolerance = 1e-12;
const properties: Record<string, readonly string[]> = {
    whole: ["representation", "color", "alpha"], region: ["representation", "color", "alpha"],
    shape: ["color", "alpha"], interaction: ["color", "alpha"], annotation: ["text"], scene: ["background", "lighting"],
    section: ["point", "normal"],
};

function unitNormal(values: SectionVector): SectionVector {
    const scale = Math.max(...values.map(Math.abs));
    if (scale === 0) throw new Error("Movie section normals must be nonzero.");
    const [x, y, z] = values.map(value => value / scale);
    const length = Math.hypot(x, y, z);
    return Math.abs(scale * length - 1) <= 2e-15 ? values : [x / length, y / length, z / length];
}

function normalDot([x, y, z]: SectionVector, [a, b, c]: SectionVector): number {
    return x * a + y * b + z * c;
}

export function checkNormalPath(initial: AppearanceValue | undefined, keys: readonly { time: number; value: AppearanceValue }[]) {
    const normals = keys.map(key => key.value as SectionVector);
    if (keys[0].time > 0) normals.unshift(initial as SectionVector);
    if (normals.slice(1).some((right, i) => normalDot(normals[i], right) <= -1 + normalArcTolerance)) {
        throw new Error("Movie section normals are opposite or nearly opposite. Add an intermediate key.");
    }
}

function record(value: any): Record<string, any> {
    if (!value || typeof value !== "object" || Array.isArray(value)) throw new Error("Invalid Movie appearance record.");
    return value;
}

export function validateMovieEnvironment(value: unknown): void {
    const environment = record(value);
    if (Object.keys(environment).some(key => key !== "background" && key !== "lighting")) throw new Error("Unsupported scene environment.");
    if ("background" in environment) {
        const background = record(environment.background);
        if (Object.keys(background).length !== 1) throw new Error("Invalid scene background.");
        if ("color" in background) appearanceValue(background.color, "background");
        else if (background.mode !== "light" && background.mode !== "dark") throw new Error("Invalid background mode.");
    }
    if ("lighting" in environment) {
        const lighting = record(environment.lighting);
        if (!Object.keys(lighting).length || Object.keys(lighting).some(key => key !== "ambient" && key !== "diffuse")) {
            throw new Error("Invalid scene lighting.");
        }
        for (const value of Object.values(lighting)) appearanceValue(value, "alpha");
    }
}

export function resolvedMovieEnvironment(value: unknown) {
    const environment = record(value);
    validateMovieEnvironment(environment);
    if (Object.keys(environment).length !== 2 || !environment.background || !environment.lighting
        || Object.keys(environment.background).length !== 1 || !("color" in environment.background)
        || Object.keys(environment.lighting).length !== 2
        || !("ambient" in environment.lighting) || !("diffuse" in environment.lighting)) {
        throw new Error("Movie environment capture requires RGB background and both lighting intensities.");
    }
    return { background: { color: environment.background.color as number },
        lighting: { ambient: environment.lighting.ambient as number, diffuse: environment.lighting.diffuse as number } };
}

export function validateMovieEnvironmentCapture(value: unknown, environment: unknown): void {
    const capture = record(value);
    if (Object.keys(capture).length !== 2 || capture.version !== 1 || !("intent" in capture)) {
        throw new Error("Invalid Movie environment capture record.");
    }
    resolvedMovieEnvironment(environment);
    validateMovieEnvironment(capture.intent);
}

export function appearanceValue(value: unknown, property: string): AppearanceValue {
    if (property === "color" || property === "background") {
        if (typeof value !== "number" || !Number.isInteger(value) || value < 0 || value > 0xFFFFFF) {
            throw new Error("Movie colours must be 24-bit RGB integers.");
        }
        return value;
    }
    if (property === "alpha") {
        if (typeof value !== "number" || !Number.isFinite(value) || value < 0 || value > 1) {
            throw new Error("Movie alpha must be finite and in [0, 1].");
        }
        return value;
    }
    if (property === "lighting") {
        const lighting = record(value);
        if (Object.keys(lighting).length !== 2 || !("ambient" in lighting) || !("diffuse" in lighting)) {
            throw new Error("Movie lighting requires ambient and diffuse.");
        }
        return { ambient: appearanceValue(lighting.ambient, "alpha") as number,
            diffuse: appearanceValue(lighting.diffuse, "alpha") as number };
    }
    if (property === "point" || property === "normal") {
        if (!Array.isArray(value) || value.length !== 3 || !Array.from(value).every(Number.isFinite)) {
            const label = property === "point" ? "points in nanometres" : "normals";
            throw new Error(`Movie section ${label} require three finite coordinates.`);
        }
        const vector: SectionVector = [value[0], value[1], value[2]];
        return property === "normal" ? unitNormal(vector) : vector;
    }
    if (property === "text" && typeof value === "string") return value;
    if (property === "representation" && movieRepresentationTypes.includes(value as any)) return value as string;
    throw new Error(`Unsupported Movie appearance value for ${property}.`);
}

export function appearanceBaseline(scene: Record<string, any>, domain: string, tag: string | null,
    property: string): AppearanceValue | undefined {
    if (!properties[domain]?.includes(property)) throw new Error(`Unsupported Movie property for ${domain}.`);
    if (domain === "scene") {
        const environment = scene.environment == null ? {} : record(scene.environment);
        let value = property === "background" ? environment.background?.color : environment.lighting;
        if (property === "lighting" && (!value || Object.keys(value).length !== 2
            || !("ambient" in value) || !("diffuse" in value))) value = undefined;
        return value == null ? undefined : appearanceValue(value, property);
    }
    const collection: Record<string, string> = { region: "regions", shape: "shapes", interaction: "interactions",
        annotation: "annotations", section: "sections" };
    const target = record(domain === "whole" ? scene.whole : scene[collection[domain]]?.find((row: any) => row.tag === tag));
    let value: any;
    if (domain === "whole" || domain === "region") {
        if (target.preset != null || !movieRepresentationTypes.includes(target.representation)) {
            throw new Error("Movie structural appearance requires an explicit simple baseline representation.");
        }
        if (property === "color" && target.color_layer && Object.keys(target.color_layer).length > 0) {
            throw new Error("Movie uniform colour requires no per-atom colour layer on its target.");
        }
        const params = record(target.params ?? {});
        value = property === "representation" ? target.representation : property === "alpha" ? params.alpha ?? 1
            : params.molstar_color_theme?.name === "uniform" ? params.molstar_color_theme.params?.value : undefined;
    } else if (domain === "shape") {
        if (target.op !== "add_sphere") throw new Error("Movie shape colour/alpha currently requires a sphere.");
        value = target.options?.[property];
    } else if (domain === "interaction") value = target.style?.[property];
    else if (domain === "section") return appearanceValue(target[property], property);
    else value = target.options?.text;
    return value == null ? undefined : appearanceValue(value, property);
}

export function interpolateAppearance(a: AppearanceValue, b: AppearanceValue, fraction: number, property: string): AppearanceValue {
    if (property === "color" || property === "background") {
        const linear = (byte: number) => { const value = byte / 255;
            return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4; };
        let result = 0;
        for (const shift of [16, 8, 0]) {
            const left = linear(((a as number) >> shift) & 255), right = linear(((b as number) >> shift) & 255);
            const value = (1 - fraction) * left + fraction * right;
            const encoded = value <= 0.0031308 ? 12.92 * value : 1.055 * value ** (1 / 2.4) - 0.055;
            result |= Math.min(255, Math.max(0, Math.floor(encoded * 255 + 0.5))) << shift;
        }
        return result;
    }
    if (property === "lighting") {
        const left = a as { ambient: number; diffuse: number }, right = b as typeof left;
        return { ambient: (1 - fraction) * left.ambient + fraction * right.ambient,
            diffuse: (1 - fraction) * left.diffuse + fraction * right.diffuse };
    }
    if (property === "point" || property === "normal") {
        const left = a as SectionVector, right = b as SectionVector;
        let fromWeight = 1 - fraction, toWeight = fraction;
        if (property === "normal") {
            const cosine = Math.max(-1, Math.min(1, normalDot(left, right)));
            if (cosine < 1 - normalArcTolerance) {
                const angle = Math.acos(cosine), sine = Math.sin(angle);
                fromWeight = Math.sin((1 - fraction) * angle) / sine;
                toWeight = Math.sin(fraction * angle) / sine;
            }
        }
        const vector = left.map((value, i) => fromWeight * value + toWeight * right[i]) as SectionVector;
        return property === "normal" ? unitNormal(vector) : vector;
    }
    return (1 - fraction) * (a as number) + fraction * (b as number);
}
