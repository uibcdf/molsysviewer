import { Mesh } from "molstar/lib/mol-geo/geometry/mesh/mesh";
import { MeshBuilder } from "molstar/lib/mol-geo/geometry/mesh/mesh-builder";
import { addTube } from "molstar/lib/mol-geo/geometry/mesh/builder/tube";
import { Torus } from "molstar/lib/mol-geo/primitive/torus";
import { Mat4, Vec3 } from "molstar/lib/mol-math/linear-algebra";
import { Color } from "molstar/lib/mol-util/color";
import { ColorNames } from "molstar/lib/mol-util/color/names";
import { pocketColors } from "./pocket-colors";

type Triple = [number, number, number];

interface ProfileOptions {
    centers?: Triple[];
    radii?: number[];
    colors?: number[];
    palette?: number[] | string;
    color_map?: number[] | string;
    color_by?: string;
    color_mode?: string;
    entity_refs?: unknown[];
    alpha?: number;
    tag?: string;
    layer_tag?: string;
    name?: string;
}

export interface ChannelTubeOptions extends ProfileOptions {
    solvent_distances?: number[];
    radial_segments?: number;
    smoothing_subdivisions?: number;
    tube_style?: "smooth" | "segments" | "surface" | "rings";
    tube_aspect_ratio?: number;
    surface_resolution?: number;
    surface_smoothing?: number;
    surface_iso_level?: number;
    surface_radius_scale?: number;
    structures_coords?: Array<Triple[] | null>;
}

export interface RingsOptions extends ProfileOptions {
    normals?: Triple[];
    thickness?: number[] | number;
    values?: number[];
    segments?: number;
}

export interface ChannelProfile {
    centers: Vec3[];
    radii: number[];
    colors: Color[];
    style: "smooth" | "segments" | "rings";
    normals?: Vec3[];
    thickness?: number[] | number;
    subdivisions: number;
    aspectRatio: number;
    name: string;
    alpha: number;
    tag?: string;
    entity_refs?: unknown[];
}

const palette = [ColorNames.blue, ColorNames.orange, ColorNames.green, ColorNames.red,
    ColorNames.purple, ColorNames.gray, ColorNames.pink, ColorNames.brown];

export function stationColors(options: ChannelTubeOptions & RingsOptions): Color[] {
    const centers = options.centers ?? [];
    const { colors } = options;
    if (colors?.length) return centers.map((_, i) => Color(colors[i % colors.length]));
    const mode = options.color_by ?? options.color_mode;
    let values = mode ? options.values : undefined;
    if (!values && mode === "radius") values = options.radii;
    if (!values && mode === "solvent") values = options.solvent_distances;
    if (!values && mode === "distance") {
        let length = 0;
        values = centers.map(([x, y, z], i) => {
            if (i) {
                const p = centers[i - 1];
                length += Math.hypot(x - p[0], y - p[1], z - p[2]);
            }
            return length;
        });
    }
    if (values && values.length === centers.length) return pocketColors(values, options.palette ?? options.color_map, "turbo");
    if (options.tube_style === "surface") return centers.map(() => ColorNames.skyblue);
    return centers.map((_, i) => palette[i % palette.length]);
}

export function channelProfile(options: ChannelTubeOptions & RingsOptions): ChannelProfile {
    const style = options.tube_style ?? "smooth";
    if (style === "surface") throw new Error("Gaussian channels use the pocket field renderer.");
    const centers = (options.centers ?? []).map(p => Vec3.create(...p));
    const radii = options.radii ?? [];
    if (centers.length < (style === "rings" && options.normals ? 1 : 2) || centers.length !== radii.length ||
        (options.normals && options.normals.length !== centers.length) ||
        (options.entity_refs && options.entity_refs.length !== centers.length)) {
        throw new Error("Expected one channel radius, optional normal and reference per center.");
    }
    return {
        centers, radii, style, colors: stationColors(options),
        normals: style === "rings" ? options.normals?.map(p => Vec3.create(...p)) : undefined,
        thickness: options.thickness,
        subdivisions: Math.max(0, Math.floor(options.smoothing_subdivisions ?? 0)),
        aspectRatio: options.tube_aspect_ratio ?? 1,
        name: options.name ?? (style === "rings" ? "Rings" : "Channel Tube"),
        alpha: options.alpha ?? 1, tag: options.tag, entity_refs: options.entity_refs,
    };
}

function tangent(points: Vec3[], i: number): Vec3 {
    const a = points[Math.max(0, i - 1)], b = points[Math.min(points.length - 1, i + 1)];
    const t = Vec3.sub(Vec3(), b, a);
    if (Vec3.isZero(t)) Vec3.sub(t, b, points[i]);
    if (Vec3.isZero(t)) throw new Error("Channel stations need a nonzero direction.");
    return Vec3.normalize(t, t);
}

// Several source entities can share one section. Keep all station data
// for picking, but exclude zero-length spans from tangents and splines.
function profileSections(profile: ChannelProfile) {
    const centers: Vec3[] = [], first: number[] = [];
    profile.centers.forEach((center, i) => {
        if (!profile.normals && i && Vec3.exactEquals(center, profile.centers[i - 1])) {
            if (profile.radii[i] !== profile.radii[i - 1]) {
                throw new Error("Coincident consecutive stations must have the same radius.");
            }
            return;
        }
        centers.push(center);
        first.push(i);
    });
    if (!profile.normals && centers.length < 2) throw new Error("A channel path needs at least two distinct centers.");
    return { centers, first };
}

function addProfileRings(state: MeshBuilder.State, profile: ChannelProfile, chords: number) {
    const { radii, normals, thickness } = profile;
    const { centers, first } = profileSections(profile);
    centers.forEach((center, section) => {
        const i = first[section];
        // A closed station has no ring. Preserve the remaining source indices.
        if (radii[i] === 0) return;
        const axis = normals ? Vec3.normalize(Vec3(), normals[i]) : tangent(centers, section);
        const u = Vec3.orthogonalDirection(Vec3(), axis);
        const v = Vec3.cross(Vec3(), axis, u);
        const transform = Mat4.fromBasis(Mat4.identity(), u, v, axis);
        Mat4.setTranslation(transform, center);
        const tube = (Array.isArray(thickness) ? thickness[i] : thickness) ?? radii[i] * 0.08;
        state.currentGroup = i;
        MeshBuilder.addPrimitive(state, transform, Torus({
            radius: radii[i], tube, radialSegments: 8, tubularSegments: Math.max(6, chords),
        }));
    });
}

function addProfileTube(state: MeshBuilder.State, profile: ChannelProfile, radial: number) {
    const { radii, aspectRatio, style, subdivisions } = profile;
    const { centers, first } = profileSections(profile);
    // Include an exact midpoint for the pick and color boundary. The two
    // halves share their frame and radius and never need an interior cap.
    const half = style === "segments" ? 1 : Math.ceil((subdivisions + 1) / 2);
    const steps = 2 * half;
    const points = new Float32Array((steps + 1) * 3);
    const normals = new Float32Array(points.length);
    const binormals = new Float32Array(points.length);
    const widths = new Float32Array(steps + 1), heights = new Float32Array(steps + 1);
    const center = Vec3(), normal = Vec3(), binormal = Vec3();
    for (let i = 0; i < centers.length - 1; i++) {
        const a = centers[i], b = centers[i + 1];
        // Each nonzero span still joins adjacent original stations.
        const right = first[i + 1], left = right - 1;
        const p = centers[Math.max(0, i - 1)], q = centers[Math.min(i + 2, centers.length - 1)];
        const straight = style === "segments" || !subdivisions;
        for (let j = 0; j <= steps; j++) {
            const t = j / steps;
            if (straight) Vec3.lerp(center, a, b, t);
            else Vec3.spline(center, p, a, b, q, t, 0.5);
            Vec3.toArray(center, points, 3 * j);
            // Only the path is smoothed. Interpolation must not erase or
            // invent extrema in the provider's clearance profile.
            widths[j] = (1 - t) * radii[left] + t * radii[right];
            heights[j] = widths[j] * aspectRatio;
        }
        const axis = Vec3();
        for (let j = 0; j <= steps; j++) {
            if (style === "segments") Vec3.sub(axis, b, a);
            else if (j === 0 || j === steps) Vec3.copy(axis, tangent(centers, i + (j === 0 ? 0 : 1)));
            else {
                Vec3.fromArray(axis, points, 3 * (j + 1));
                Vec3.sub(axis, axis, Vec3.fromArray(center, points, 3 * (j - 1)));
                if (Vec3.isZero(axis)) Vec3.sub(axis, b, a);
            }
            Vec3.normalize(axis, axis);
            // Transport the transverse frame instead of switching reference
            // axes at a threshold, which twists ribbons on gentle curves.
            if (!i && !j) Vec3.orthogonalDirection(normal, axis);
            else Vec3.orthogonalize(normal, axis, normal);
            Vec3.cross(binormal, axis, normal);
            Vec3.toArray(normal, normals, 3 * j);
            Vec3.toArray(binormal, binormals, 3 * j);
        }
        for (const start of [0, half]) {
            state.currentGroup = start === 0 ? left : right;
            addTube(state, points.subarray(3 * start), normals.subarray(3 * start), binormals.subarray(3 * start),
                half, radial, widths.subarray(start), heights.subarray(start),
                i === 0 && start === 0, i === centers.length - 2 && start === half, "elliptical", false);
        }
    }
}

export function channelMesh(profile: ChannelProfile, radialSegments: number, prev?: Mesh): Mesh {
    const state = MeshBuilder.createState(512, 512, prev);
    if (profile.style === "rings") addProfileRings(state, profile, radialSegments);
    else addProfileTube(state, profile, Math.max(3, radialSegments));
    return MeshBuilder.getMesh(state);
}
