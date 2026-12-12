import { clipPlaneRotation } from "../plugin/clip-plane";
import { pocketColors } from "./pocket-colors";
import { atomIndicesToLoci, sourceAtomIndex } from "../plugin/atom-indices";
// src/shapes/pocket-surface.ts
import { PluginContext } from "molstar/lib/mol-plugin/context";
import { PluginCommands } from "molstar/lib/mol-plugin/commands";
import { PluginStateObject as SO } from "molstar/lib/mol-plugin-state/objects";
import { StateObjectRef, StateTransformer } from "molstar/lib/mol-state";
import { Task } from "molstar/lib/mol-task";
import { ParamDefinition as PD } from "molstar/lib/mol-util/param-definition";
import { Color } from "molstar/lib/mol-util/color";
import { ColorNames } from "molstar/lib/mol-util/color/names";
import { Vec3, Mat4 } from "molstar/lib/mol-math/linear-algebra";
import { Mesh } from "molstar/lib/mol-geo/geometry/mesh/mesh";
import { Shape } from "molstar/lib/mol-model/shape";
import { ShapeRepresentation } from "molstar/lib/mol-repr/shape/representation";
import { RuntimeContext } from "molstar/lib/mol-task";
import {
    Representation,
    RepresentationContext,
    RepresentationParamsGetter,
} from "molstar/lib/mol-repr/representation";
import { GaussianDensityProps, DefaultGaussianDensityProps, computeStructureGaussianDensity } from "molstar/lib/mol-repr/structure/visual/util/gaussian";
import { computeMarchingCubesMesh } from "molstar/lib/mol-geo/util/marching-cubes/algorithm";
import { PhysicalSizeTheme } from "molstar/lib/mol-theme/size/physical";
import { ThemeDataContext } from "molstar/lib/mol-theme/theme";
import { ValueCell } from "molstar/lib/mol-util/value-cell";
import { Structure, StructureElement } from "molstar/lib/mol-model/structure";
import { OrderedSet } from "molstar/lib/mol-data/int/ordered-set";
import { Clip } from "molstar/lib/mol-util/clip";

const MSVTransform = StateTransformer.builderFactory("molsysviewer");

export interface PocketSurfaceOptions {
    atom_indices: number[];
    scalars?: number[];
    grid?: {
        resolution?: number;
        radius_offset?: number;
        smoothness?: number;
    };
    alpha?: number;
    iso_levels?: number[];
    iso_colors?: number[];
    iso_alphas?: number[];
    color_map?: number[] | string;
    mouth_atom_indices?: number[][] | number[];
    clip_plane?: {
        point: [number, number, number];
        normal: [number, number, number];
    };
    tag?: string;
    layer_tag?: string;
}

type PocketSurfaceData = {
    mesh: Mesh;
    colors?: Color[];
    color: Color;
    atom_indices: number[];
    alpha: number;
    name: string;
};

const PocketSurfaceParams = {
    ...Mesh.Params,
};
type PocketSurfaceParams = typeof PocketSurfaceParams;
type PocketSurfaceProps = PD.Values<PocketSurfaceParams>;

function getPocketSurfaceName(atomCount: number) {
    return `Pocket Surface (${atomCount} atoms)`;
}

function createPocketSurfaceShape(_ctx: RuntimeContext, data: PocketSurfaceData, props: PocketSurfaceProps, shape?: Shape<Mesh>) {
    const name = data.name;
    return Shape.create(name, data, data.mesh, id => data.colors?.[id] ?? data.color, () => 1, () => name, shape?.transforms);
}

const PocketSurfaceVisuals = {
    mesh: (_ctx: RepresentationContext, _getParams: RepresentationParamsGetter<PocketSurfaceData, PocketSurfaceParams>) =>
        ShapeRepresentation(createPocketSurfaceShape, Mesh.Utils),
};

type PocketSurfaceRepresentation = Representation<PocketSurfaceData, PocketSurfaceParams>;

function getDefaultGaussianProps(options?: PocketSurfaceOptions): GaussianDensityProps {
    const defaults = { ...DefaultGaussianDensityProps };
    if (options?.grid?.resolution !== undefined) defaults.resolution = options.grid.resolution;
    if (options?.grid?.radius_offset !== undefined) defaults.radiusOffset = options.grid.radius_offset;
    if (options?.grid?.smoothness !== undefined) defaults.smoothness = options.grid.smoothness;
    return defaults;
}

function normalizeMouths(input?: number[] | number[][]): number[][] {
    if (!input) return [];
    if (Array.isArray(input) && input.length > 0 && Array.isArray(input[0])) {
        return (input as number[][])
            .map(list => list.map(i => Number(i)))
            .filter(list => list.length > 0);
    }
    const flat = Array.isArray(input) ? (input as number[]).map(i => Number(i)) : [];
    return flat.length ? [flat] : [];
}

function createSubsetFromAtomIndices(structure: Structure, atomIndices: number[]): Structure | undefined {
    const loci = atomIndicesToLoci(structure, atomIndices);
    return loci ? StructureElement.Loci.toStructure(loci) : undefined;
}

function buildClipPlanes(structure: Structure, subset: Structure, options: PocketSurfaceOptions) {
    const clipObjects: Clip.Props["objects"] = [];

    const mouthList = normalizeMouths(options.mouth_atom_indices);
    if (mouthList.length === 0 && options.clip_plane) {
        clipObjects.push({
            type: "plane",
            invert: false,
            position: Vec3.fromArray(Vec3(), options.clip_plane.point, 0),
            rotation: clipPlaneRotation(options.clip_plane.normal),
            scale: Vec3.create(1, 1, 1),
            transform: Mat4.identity(),
        });
        return clipObjects;
    }

    const pocketCenter = centroid(subset);
    for (const mouth of mouthList) {
        if (!mouth || mouth.length === 0) continue;
        const mouthStructure = createSubsetFromAtomIndices(structure, mouth);
        if (!mouthStructure) continue;
        const mouthCenter = centroid(mouthStructure);
        const normal = Vec3.sub(Vec3(), mouthCenter, pocketCenter);
        if (Vec3.isZero(normal)) continue;
        clipObjects.push({
            type: "plane",
            invert: false,
            position: mouthCenter,
            rotation: clipPlaneRotation(normal),
            scale: Vec3.create(1, 1, 1),
            transform: Mat4.identity(),
        });
    }

    return clipObjects;
}

function centroid(structure: Structure) {
    const center = Vec3.create(0, 0, 0);
    let count = 0;
    const p = Vec3();
    for (const unit of structure.units) {
        const { elements, conformation } = unit;
        const size = OrderedSet.size(elements);
        for (let i = 0; i < size; i++) {
            conformation.position(OrderedSet.getAt(elements, i), p);
            Vec3.add(center, center, p);
            count += 1;
        }
    }
    if (count > 0) Vec3.scale(center, center, 1 / count);
    return center;
}

function createGaussianSurfaceMeshes(structure: Structure, props: GaussianDensityProps, isoLevels: number[] | undefined, webgl?: any) {
    return Task.create("Pocket Surface Meshes", async ctx => {
        const sizeTheme = PhysicalSizeTheme({ structure } as ThemeDataContext, { scale: 1 });
        const { transform, field, idField, radiusFactor, resolution, maxRadius } =
            await computeStructureGaussianDensity(structure, sizeTheme, props).runInContext(ctx);

        const baseIso = Math.exp(-props.smoothness) / radiusFactor;
        const levels = isoLevels && isoLevels.length > 0 ? isoLevels : [baseIso];

        const surfaces: Mesh[] = [];
        for (const level of levels) {
            const params = {
                isoLevel: level,
                scalarField: field,
                idField,
            };
            const surface = await computeMarchingCubesMesh(params).runAsChild(ctx);
            Mesh.transform(surface, transform);

            if (webgl && !webgl.isWebGL2) {
                Mesh.uniformTriangleGroup(surface);
                ValueCell.updateIfChanged(surface.varyingGroup, false);
            } else {
                ValueCell.updateIfChanged(surface.varyingGroup, true);
            }

            surface.meta.resolution = resolution;
            Mesh.computeNormals(surface);
            surface.setBoundingSphere(structure.boundary.sphere);
            surfaces.push(surface);
        }

        return surfaces;
    });
}

function wallColors(subset: Structure, { atom_indices, scalars, color_map }: PocketSurfaceOptions) {
    if (!scalars || scalars.length !== atom_indices.length) return undefined;
    const colors = pocketColors(scalars, color_map);
    const bySource = new Map(atom_indices.map((index, i) => [index, colors[i]]));
    // Mol* carries subset serial indices from the Gaussian id field through
    // marching cubes. Neither Python indices nor input order identify a group.
    const { unitIndices, elementIndices } = subset.serialMapping;
    return Array.from({ length: subset.elementCount }, (_, group) => {
        const unit = subset.units[unitIndices[group]];
        return bySource.get(sourceAtomIndex(unit.model, elementIndices[group]))!;
    });
}

export async function addPocketSurfaceFromPython(plugin: PluginContext, options: PocketSurfaceOptions) {
    const structureRef = plugin.managers.structure.hierarchy.current.structures.slice(-1)[0];
    const structure = structureRef?.cell.obj?.data as Structure | undefined;
    if (!structure) {
        console.warn("[MolSysViewer] add_pocket_surface: no structure loaded");
        return undefined;
    }

    const subset = createSubsetFromAtomIndices(structure, options.atom_indices);
    if (!subset || subset.elementCount === 0) {
        console.warn("[MolSysViewer] add_pocket_surface: no selected atoms");
        return undefined;
    }

    const gaussianProps = getDefaultGaussianProps(options);
    const meshes = await plugin.runTask(createGaussianSurfaceMeshes(subset, gaussianProps, options.iso_levels, plugin.canvas3d?.webgl));

    const baseName = getPocketSurfaceName(options.atom_indices.length);

    const isoLevels = options.iso_levels && options.iso_levels.length ? options.iso_levels : [undefined];
    const isoAlphas = options.iso_alphas && options.iso_alphas.length === isoLevels.length ? options.iso_alphas : undefined;
    const isoColors = options.iso_colors && options.iso_colors.length === isoLevels.length ? options.iso_colors : undefined;

    const colors = isoColors ? undefined : wallColors(subset, options);
    const objects = buildClipPlanes(structure, subset, options);

    const props: PocketSurfaceProps = {
        ...PD.getDefaultValues(PocketSurfaceParams),
    };
    if (objects.length) props.clip = { variant: "pixel", objects };

    const refs: StateObjectRef[] = [];

    for (let i = 0; i < meshes.length; i++) {
        const mesh = meshes[i];
        const alpha = isoAlphas ? isoAlphas[i] : options.alpha ?? 0.4;
        const data: PocketSurfaceData = {
            mesh,
            colors,
            color: isoColors ? Color(isoColors[i]) : Color(ColorNames.lightgrey),
            atom_indices: options.atom_indices,
            alpha,
            name: isoLevels[i] !== undefined ? `${baseName} (iso=${isoLevels[i]})` : baseName,
        };

        const builder = plugin.state.data.build();
        const node = builder.toRoot().apply(
            PocketSurface3D,
            {
                data,
                props,
            } as any,
            { tags: options.iso_levels ? "molsysviewer:pocketsurface:multi" : "molsysviewer:pocketsurface" }
        );

        await PluginCommands.State.Update(plugin, {
            state: plugin.state.data,
            tree: builder,
            options: { doNotLogTiming: true },
        });
        refs.push(node.ref);
    }

    return refs.length === 1 ? refs[0] : refs;
}

const PocketSurfaceTransformParams = {
    data: PD.Value<PocketSurfaceData>(undefined as any),
    props: PD.Value<PocketSurfaceProps>(undefined as any),
};

type PocketSurfaceTransformParams = typeof PocketSurfaceTransformParams;

export const PocketSurface3D = MSVTransform({
    name: "molsysviewer-pocket-surface-3d",
    display: { name: "Pocket Surface" },
    from: SO.Root,
    to: SO.Shape.Representation3D,
    params: PocketSurfaceTransformParams,
})({
    canAutoUpdate() {
        return true;
    },
    apply({ params }, plugin: PluginContext) {
        return Task.create("Pocket Surface", async ctx => {
            const repr = PocketSurfaceRepresentation(
                { webgl: plugin.canvas3d?.webgl, ...plugin.representation.structure.themes },
                () => PocketSurfaceParams
            );

            await repr.createOrUpdate(params.props, params.data).runInContext(ctx);
            repr.setState({ alphaFactor: params.data.alpha });

            return new SO.Shape.Representation3D({ repr, sourceData: params.data }, { label: params.data.name });
        });
    },
    update({ b, newParams }, _plugin: PluginContext) {
        return Task.create("Pocket Surface", async ctx => {
            await b.data.repr.createOrUpdate(newParams.props, newParams.data).runInContext(ctx);
            b.data.repr.setState({ alphaFactor: newParams.data.alpha });
            b.data.sourceData = newParams.data;
            return StateTransformer.UpdateResult.Updated;
        });
    },
});

function PocketSurfaceRepresentation(
    ctx: RepresentationContext,
    getParams: RepresentationParamsGetter<PocketSurfaceData, PocketSurfaceParams>
): PocketSurfaceRepresentation {
    return Representation.createMulti(
        "PocketSurface",
        ctx,
        getParams,
        Representation.StateBuilder,
        PocketSurfaceVisuals as unknown as Representation.Def<PocketSurfaceData, PocketSurfaceParams>
    );
}
