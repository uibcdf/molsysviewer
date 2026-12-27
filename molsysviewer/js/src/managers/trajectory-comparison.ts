import { isObservable, Subject, takeUntil } from "rxjs";
import { Canvas3D } from "molstar/lib/mol-canvas3d/canvas3d";
import type { Camera } from "molstar/lib/mol-canvas3d/camera";
import { Vec3 } from "molstar/lib/mol-math/linear-algebra";
import { Model, Structure } from "molstar/lib/mol-model/structure";
import { createStructureRepresentationParams } from "molstar/lib/mol-plugin-state/helpers/structure-representation-params";
import { PluginStateObject } from "molstar/lib/mol-plugin-state/objects";
import { StructureRepresentation3D } from "molstar/lib/mol-plugin-state/transforms/representation";
import type { PluginContext } from "molstar/lib/mol-plugin/context";
import { StateObjectRef, type StateTransformer } from "molstar/lib/mol-state";
import { StateTreeSpine } from "molstar/lib/mol-state/tree/spine";
import { Task } from "molstar/lib/mol-task";
import { ButtonsType } from "molstar/lib/mol-util/input/input-observer";
import { MarkerAction } from "molstar/lib/mol-util/marker-action";
import type { SetTrajectoryComparisonMessage } from "../messages/viewer-messages";
import { createMolSysPayloadTrajectory, type LoadedStructure } from "../plugin/structure";
import { atomIndicesToLoci } from "../plugin/atom-indices";
import type { ComparisonCameraSnapshot } from "../messages/visual-state-snapshot";
import { waitForCanvasDraw } from "./canvas-draw";

type Settings = SetTrajectoryComparisonMessage["comparison"];
type Click = Canvas3D.ClickEvent;
type RepresentationParams = StateTransformer.Params<StructureRepresentation3D>;
export type ComparisonStyle = { structure: Structure; params: RepresentationParams };
type ReferenceRepresentation = { object: PluginStateObject.Molecule.Structure.Representation3D; params: RepresentationParams };

function half(x: number) {
    return { name: "relative-frame" as const, params: { x, y: 0, width: 0.5, height: 1 } };
}

function sameCamera(current: Camera.Snapshot, previous: Camera.Snapshot): boolean {
    return current.mode === previous.mode && current.fov === previous.fov && current.radius === previous.radius
        && current.radiusMax === previous.radiusMax && Vec3.equals(current.position, previous.position)
        && Vec3.equals(current.target, previous.target) && Vec3.equals(current.up, previous.up)
        && current.fog === previous.fog && current.clipFar === previous.clipFar && current.minNear === previous.minNear;
}

function copyCamera(source: Camera, destination: Camera): void {
    const current = source.getSnapshot();
    if (!sameCamera(current, destination.state)) destination.setState(current, 0);
}

function restoreCamera(pane: Canvas3D, snapshot: Camera.Snapshot): void {
    // manualReset leaves a fresh Mol* pane with a 0.01 Å clipping radius.
    // Python poses may omit the clip fields. Derive only missing fields
    // from the committed representations, preserving deliberate sections.
    const { center, radius: extent } = pane.boundingSphere;
    const radius = snapshot.radius ?? Math.max(2, extent + Vec3.distance(center, snapshot.target));
    const radiusMax = snapshot.radiusMax ?? Math.max(radius, extent * pane.props.sceneRadiusFactor);
    pane.camera.setState({ ...snapshot, radius, radiusMax }, 0);
}

/** Draw either reference on the primary viewer's WebGL context. */
export class TrajectoryComparison {
    private pane?: Canvas3D;
    private releaseInput?: Subject<void>;
    private releases: Array<{ unsubscribe(): void }> = [];
    private representations: ReferenceRepresentation[] = [];
    private structure?: Structure;
    private settings: Settings = null;
    private frame?: number;
    private revision?: number;
    private presentedCamera?: ComparisonCameraSnapshot;
    private reportedCamera?: ComparisonCameraSnapshot;
    private reportTimer?: ReturnType<typeof setTimeout>;
    private loadedSource?: LoadedStructure;
    private priorViewport?: Canvas3D["props"]["viewport"];
    private generation = 0;
    private selectedAtoms: number[] = [];
    private reference?: NonNullable<Settings>["reference"];

    constructor(
        private plugin: PluginContext,
        private getStyles: () => ComparisonStyle[],
        private onClick: (event: Click, frame: number, reference: NonNullable<Settings>["reference"]) => void,
        private onCamera: (reading: ComparisonCameraSnapshot) => void,
    ) {}

    getCamera(revision: number): ComparisonCameraSnapshot | undefined {
        return this.presentedCamera?.comparison_revision === revision ? this.presentedCamera : undefined;
    }

    requestDraw(): void { this.pane?.requestDraw(); }

    async waitForDraw(): Promise<void> {
        if (this.pane) await waitForCanvasDraw(this.pane);
    }

    private recordCamera(pane: Canvas3D): void {
        if (this.settings?.sync_cameras !== false || this.frame !== this.settings.structure_index || this.revision === undefined) return;
        const snapshot = pane.camera.getSnapshot();
        this.presentedCamera = { structure_index: this.frame, comparison_revision: this.revision, snapshot };
        if (this.reportTimer !== undefined) return;
        const previous = this.reportedCamera;
        if (previous?.comparison_revision === this.revision && sameCamera(snapshot, previous.snapshot)) return;
        this.reportTimer = setTimeout(() => {
            this.reportTimer = undefined;
            const reading = this.presentedCamera;
            if (reading) {
                this.reportedCamera = reading;
                this.onCamera(reading);
            }
        }, 300);
    }

    ownsReferencePoint(clientX: number): boolean {
        const rect = this.plugin.canvas3dContext?.canvas?.getBoundingClientRect();
        return !!this.pane && !!rect && clientX >= rect.left + rect.width / 2 && clientX <= rect.right;
    }

    async apply(settings: Settings, revision: number, loaded?: LoadedStructure,
        referenceCamera?: Camera.Snapshot, refreshStyles = false, reuseRevision?: number): Promise<void> {
        const previous = this.settings;
        this.settings = settings;
        if (!settings || !loaded) {
            this.close();
            return;
        }
        const main = this.plugin.canvas3d;
        const context = this.plugin.canvas3dContext;
        if (!main || !context || context.webgl.gl.getContextAttributes()?.preserveDrawingBuffer !== true) {
            throw new Error("Trajectory comparison requires a canvas with a preserved drawing buffer.");
        }
        const request = ++this.generation;
        const independent = settings.reference;
        const reuse = independent && reuseRevision !== undefined && reuseRevision === this.revision
            && independent.representation === this.reference?.representation;
        if (this.pane && this.frame === settings.structure_index && this.loadedSource === loaded
            && (independent === this.reference || reuse) && (!refreshStyles || independent)) {
            this.revision = revision;
            this.presentedCamera = undefined;
            if (reuse) {
                this.reference = independent;
                this.setSelection(this.selectedAtoms);
            }
            if (settings.sync_cameras && !previous?.sync_cameras) copyCamera(main.camera, this.pane.camera);
            if (referenceCamera && !settings.sync_cameras) restoreCamera(this.pane, referenceCamera);
            this.pane.requestDraw();
            return;
        }
        const ref = StateObjectRef.resolveRef(loaded.trajectory);
        const trajectory = independent
            ? await createMolSysPayloadTrajectory(this.plugin, independent.payload, independent.label)
            : ref ? this.plugin.state.data.cells.get(ref)?.obj?.data : undefined;
        const modelIndex = independent ? 0 : settings.structure_index;
        if (!trajectory || !Number.isSafeInteger(settings.structure_index)
            || settings.structure_index < 0 || modelIndex >= trajectory.frameCount) {
            throw new Error(`Reference structure ${settings.structure_index} is unavailable (${trajectory?.frameCount ?? 0} frames).`);
        }
        const frame = settings.structure_index;
        const styles = independent ? [] : this.getStyles();
        const { structure, representations } = await this.plugin.runTask(Task.create("Draw reference structure", async ctx => {
            const model = await Task.resolveInContext(trajectory.getFrameAtIndex(modelIndex), ctx);
            let structure: Structure;
            const primary = this.plugin.managers.structure.hierarchy.current.structures.at(-1)?.cell.obj?.data;
            if (independent) {
                structure = Structure.ofModel(model);
                styles.push({ structure, params: createStructureRepresentationParams(this.plugin, structure,
                    { type: independent.representation }) });
            } else {
                if (!primary || primary.models.length !== 1 || !Model.areHierarchiesEqual(primary.models[0], model)) {
                    throw new Error("The trajectory frame must share the primary model's topology.");
                }
                structure = primary.remapModel(model);
            }
            const spine = new StateTreeSpine.Impl(this.plugin.state.data.cells);
            const representations: ReferenceRepresentation[] = [];
            try {
                for (const style of styles) {
                    const data = independent || style.structure === primary ? structure : style.structure.remapModel(model);
                    const a = new PluginStateObject.Molecule.Structure(data);
                    const object = await Task.resolveInContext(
                        StructureRepresentation3D.definition.apply({ a, params: style.params, cache: {}, spine }, this.plugin), ctx,
                    );
                    representations.push({ object, params: style.params });
                }
                return { structure, representations };
            } catch (error) {
                for (const entry of representations) this.releaseRepresentation(entry);
                throw error;
            }
        }));
        if (request !== this.generation) {
            for (const entry of representations) this.releaseRepresentation(entry);
            return;
        }
        try {
            if (!this.pane) {
                // Mol* subscribes directly to the input streams. Give each pane
                // a lifetime without adding DOM listeners or disposing the shared input.
                const release = new Subject<void>();
                this.releaseInput = release;
                const streams = new Map<PropertyKey, unknown>();
                const input = new Proxy(context.input, {
                    get(target, key) {
                        const value = Reflect.get(target, key, target);
                        if (!isObservable(value)) return value;
                        if (!streams.has(key)) streams.set(key, value.pipe(takeUntil(release)));
                        return streams.get(key);
                    },
                });
                const pane = this.pane = Canvas3D.create({ ...context, input }, { viewport: half(0.5) });
                pane.setProps({
                    camera: { manualReset: true },
                    trackball: { autoAdjustMinMaxDistance: { name: "off", params: {} } },
                    renderer: { backgroundColor: main.props.renderer.backgroundColor },
                });
                this.priorViewport = main.props.viewport;
                main.setProps({ viewport: half(0) });
                if (!referenceCamera || settings.sync_cameras) copyCamera(main.camera, pane.camera);
                this.releases = [
                    main.resized.subscribe(() => pane.requestResize()),
                    main.didDraw.subscribe(() => {
                        const backgroundColor = main.props.renderer.backgroundColor;
                        if (pane.props.renderer.backgroundColor !== backgroundColor) pane.setProps({ renderer: { backgroundColor } });
                    }),
                    main.camera.changed.subscribe(() => {
                        if (this.settings?.sync_cameras) copyCamera(main.camera, pane.camera);
                    }),
                    pane.camera.changed.subscribe(() => {
                        if (this.settings?.sync_cameras) copyCamera(pane.camera, main.camera);
                    }),
                    pane.didDraw.subscribe(() => this.recordCamera(pane)),
                    pane.interaction.click.subscribe(event => {
                        if (this.frame !== undefined && this.frame === this.settings?.structure_index
                            && this.reference === this.settings.reference && event.button === ButtonsType.Flag.Primary) {
                            this.onClick(event, this.frame, this.reference);
                        }
                    }),
                ];
                pane.animate();
            }
            for (const entry of this.representations) {
                this.pane.remove(entry.object.data.repr);
                this.releaseRepresentation(entry);
            }
            this.representations = representations;
            this.structure = structure;
            this.reference = independent;
            this.frame = frame;
            this.revision = revision;
            this.loadedSource = loaded;
            this.presentedCamera = undefined;
            for (const entry of representations) this.pane.add(entry.object.data.repr);
            this.pane.commit(true);
            if (referenceCamera && !settings.sync_cameras) restoreCamera(this.pane, referenceCamera);
            else if (independent && !settings.sync_cameras && (!previous?.reference
                || (independent.observation?.kind === "tab_snapshot"
                    && independent.observation.payload_sha256 !== previous.reference.observation?.payload_sha256))) {
                const { center, radius } = structure.boundary.sphere;
                const focusRadius = Math.max(radius, 2);
                const focus = this.pane.camera.getFocus(center, focusRadius);
                focus.radiusMax = Math.max(focusRadius, this.pane.boundingSphere.radius * this.pane.props.sceneRadiusFactor);
                this.pane.camera.setState(focus, 0);
            }
            this.pane.requestDraw();
            this.setSelection(this.selectedAtoms);
            if (settings.sync_cameras && !previous?.sync_cameras) copyCamera(main.camera, this.pane.camera);
        } catch (error) {
            if (this.representations !== representations) {
                for (const entry of representations) this.releaseRepresentation(entry);
            }
            this.close();
            throw error;
        }
    }

    setSelection(atomIndices: number[]): number[] | undefined {
        this.selectedAtoms = atomIndices;
        const map = this.reference?.atom_pairs;
        if (map) {
            const selected = new Set(atomIndices);
            const mapped = map.filter(([left]) => selected.has(left)).map(([, right]) => right);
            this.markReference(mapped);
            return mapped;
        } else this.markReference(atomIndices);
    }

    markReference(atomIndices: number[]): void {
        if (!this.pane || !this.structure) return;
        const loci = atomIndicesToLoci(this.structure, atomIndices);
        for (const { object } of this.representations) {
            const repr = object.data.repr;
            for (const selection of repr.getAllLoci()) this.pane.mark({ loci: selection, repr }, MarkerAction.Deselect);
            if (loci) this.pane.mark({ loci, repr }, MarkerAction.Select);
        }
    }

    private releaseRepresentation({ object, params }: ReferenceRepresentation): void {
        StructureRepresentation3D.definition.dispose?.({ b: object, params, cache: {} }, this.plugin);
        object.data.repr.destroy();
    }

    close(): void {
        ++this.generation;
        for (const subscription of this.releases) subscription.unsubscribe();
        this.releases = [];
        this.releaseInput?.next();
        this.releaseInput?.complete();
        this.releaseInput = undefined;
        this.pane?.dispose();
        this.pane = undefined;
        for (const entry of this.representations) this.releaseRepresentation(entry);
        this.representations = [];
        this.structure = undefined;
        this.reference = undefined;
        this.frame = undefined;
        this.revision = undefined;
        this.presentedCamera = undefined;
        this.reportedCamera = undefined;
        clearTimeout(this.reportTimer);
        this.reportTimer = undefined;
        this.loadedSource = undefined;
        if (this.priorViewport) {
            this.plugin.canvas3d?.setProps({ viewport: this.priorViewport });
            this.priorViewport = undefined;
        }
    }
}
