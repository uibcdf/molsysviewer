import { readCanvasDraw } from "../../src/managers/canvas-draw";
import { observeTree } from "../perf/trajectory-tree";
import { profileTrajectoryWindow } from "../perf/trajectory-window-probe";
import { MolSysViewerController, normalizeContextInteractionEvent, normalizeInteractionEvent } from "../../src/managers/viewer-controller";
import { ShapeGroup } from "molstar/lib/mol-model/shape";
import { Structure, StructureElement, Unit } from "molstar/lib/mol-model/structure";
import { StructureSelection } from "molstar/lib/mol-model/structure/query";
import { OrderedSet } from "molstar/lib/mol-data/int/ordered-set";
import { SortedArray } from "molstar/lib/mol-data/int/sorted-array";
import { Vec2 } from "molstar/lib/mol-math/linear-algebra";
import { Camera } from "molstar/lib/mol-canvas3d/camera";
import { SyncRuntimeContext } from "molstar/lib/mol-task/execution/synchronous";
import { Vec3 } from "molstar/lib/mol-math/linear-algebra/3d/vec3";
import { Vec4 } from "molstar/lib/mol-math/linear-algebra/3d/vec4";
import { cameraProject } from "molstar/lib/mol-canvas3d/camera/util";
import { StateTransforms } from "molstar/lib/mol-plugin-state/transforms";
import { PluginCommands } from "molstar/lib/mol-plugin/commands";
import { StateSelection } from "molstar/lib/mol-state";
import {
    clearStructureTransparency,
    setStructureTransparency,
} from "molstar/lib/mol-plugin-state/helpers/structure-transparency";
import { setSubtreeVisibility } from "molstar/lib/mol-plugin/behavior/static/state";
import { perAtomColors } from "../../src/themes/per-atom-color";
import { ArrayNativeStreamReceiver } from "../../src/messages/array-native-stream";
import {
    decodeStructuralArraySet,
    type ArrayNativeMolSysMetadata,
} from "../../src/messages/array-native-transport";
import { PopupHostManager } from "../../src/managers/popup-host";
import { RemoteInputAdapter } from "../../src/messages/remote-input-adapter";
import { Loci } from "molstar/lib/mol-model/loci";
import { HelpOverlay } from "../../src/ui/help-overlay";
import { ModelSymmetry } from "molstar/lib/mol-model-formats/structure/property/symmetry";
import { createHoverSurface, probeNativeAnimationVariants, probeNativeClipCommit, probeNativeProgramOwnership, probeNativePickingReadiness } from "./native-picking-readiness-scenarios";

export { ArrayNativeStreamReceiver };
export { captureWallPublication } from "../perf/wall-publication";
export { OrderedSet, RemoteInputAdapter, createHoverSurface, probeNativeAnimationVariants, probeNativeClipCommit, probeNativeProgramOwnership, probeNativePickingReadiness, profileTrajectoryWindow, readCanvasDraw };

/** Read the native contract independently of its property-storage strategy. */
export function inspectNativeModelCell(model: any) {
    const cell = ModelSymmetry.Provider.get(model)?.spacegroup.cell;
    return cell ? { size: Array.from(cell.size), angles: Array.from(cell.anglesInRadians) } : null;
}

/** Read production source/model correspondence without replacing a scientific result. */
export function inspectSourceAtomCorrespondence(controller: MolSysViewerController, indices: number[]) {
    const c = controller as any, structure = c.getStructureData();
    const loci = c.atomIndicesToLoci(indices);
    const source = (unit: any, atom: number) => unit.model.atomicHierarchy.atomSourceIndex.value(atom);
    const selected = loci?.elements.flatMap((e: any) => Array.from(e.indices, (i: any) => source(e.unit, e.unit.elements[i]))) ?? [];
    const context = normalizeContextInteractionEvent({ current: { loci } });
    const region = c.state.regionIndex.get("mapped"), regionData = region?.component
        ? c.plugin.state.data.cells.get(region.component)?.obj?.data : undefined;
    const regionAtoms = regionData?.units.flatMap((u: any) => Array.from(u.elements, (a: any) => source(u,a))) ?? [];
    const positions: number[][] = [], colors: number[] = [], permutation: number[] = [];
    const refs = Array.from(c.state.globalReprs as Set<string>);
    const repr = refs.map((ref: any) => c.plugin.state.data.cells.get(ref)?.obj?.data?.repr).find((r: any) => r?.theme?.color?.color);
    for (const unit of structure.units) for (const atom of unit.elements) {
        const index=source(unit,atom);permutation[atom]=index;
        positions[index]=Array.from(unit.conformation.position(atom,[0,0,0]));
        colors[index]=Number(repr.theme.color.color({kind:"element-location",structure,unit,element:atom},false));
    }
    const spheresFor=(tag: string)=>[...(c.state.tagIndex.get("shape\u0000"+tag)??new Set())].flatMap((ref: any)=>c.plugin.state.data.cells.get(ref)?.obj?.data?.repr?.getAllLoci?.().flatMap((l: any)=>l.shape?.sourceData?.spheres??[])??[]);
    const spheres=spheresFor("mapped-sphere"),staticSpheres=spheresFor("mapped-static-sphere");
    const labelRefs=c.state.tagIndex.get("annotation\u0000mapped-label") ?? new Set();
    const labels=[...labelRefs].flatMap((ref: any)=>c.plugin.state.data.cells.get(ref)?.obj?.data?.repr?.getAllLoci?.().filter((l: any)=>l.shape).map((l: any)=>l.shape)??[]);
    const labelAtoms=labels.flatMap((s: any)=>s.sourceData.infos.flatMap((i: any)=>i.loci.elements.flatMap((e: any)=>Array.from({length:OrderedSet.size(e.indices)},(_,j)=>source(e.unit,e.unit.elements[OrderedSet.getAt(e.indices,j)])))));
    return {selected,context,regionAtoms,positions,colors,permutation,sphereCenters:spheres.map((s: any)=>s.center),staticSphereCenters:staticSpheres.map((s: any)=>s.center),labelAtoms,
        labelCenters:labels.map((s: any)=>Array.from(s.geometry.centerBuffer.ref.value.slice(0,3))),
        labelTrace:[...labelRefs].map((ref: any)=>{const cell=c.plugin.state.data.cells.get(ref),repr=cell?.obj?.data?.repr;return {ref,exists:!!cell,label:cell?.obj?.label,loci:repr?.getAllLoci?.().map((l: any)=>({kind:l.kind,shape:!!l.shape,keys:l.shape?Object.keys(l.shape.sourceData):[]}))};}),
        labelBounds:labels.flatMap((s: any)=>s.sourceData.infos.map((i: any)=>Array.from(Loci.getBoundingSphere(i.loci)!.center))),
        measurement:inspectMeasurementGeometry(controller,"mapped-distance"),
        annotations:inspectAnnotationPresentation(controller,"mapped-callout")};
}

export { checkFontAtlasResourceLifecycle } from "./font-atlas-browser";

/** Screen coordinates for real pointer tests (Mol* projection is bottom-up). */
export function projectScenePosition(controller: MolSysViewerController, position: [number, number, number]) {
    const canvas3d = controller.plugin.canvas3d!;
    const projected = cameraProject(Vec4(), Vec3.create(...position), canvas3d.camera.viewport, canvas3d.camera.projectionView);
    const canvas = controller.plugin.canvas3dContext!.canvas;
    const rect = canvas.getBoundingClientRect();
    return { x: rect.left + projected[0] * rect.width / canvas.width,
        y: rect.top + (canvas.height - projected[1]) * rect.height / canvas.height };
}

/** Waitable GPU pick, without creating loci or opening a menu artificially. */
export function pickScenePosition(controller: MolSysViewerController, position: [number, number, number], pixelOffset: [number, number] = [0, 0]) {
    const point = projectScenePosition(controller, position);
    point.x += pixelOffset[0]; point.y += pixelOffset[1];
    const rect = controller.plugin.canvas3dContext!.canvas.getBoundingClientRect();
    const canvas = controller.plugin.canvas3d!;
    const hit = canvas.getLoci(canvas.identify(Vec2.create(point.x - rect.left, point.y - rect.top))?.id);
    const target = (controller as any).normalizeManagedContextPayload(normalizeContextInteractionEvent({ current: hit }), hit.loci);
    const shape = (hit.loci as any)?.shape;
    const bounds = Loci.getBoundingSphere(hit.loci);
    return { point, target, owner: shape ? controller.state.findShapeOwner(shape.sourceData) : undefined,
        shapeKind: shape?.geometry.kind, lociKind: hit.loci.kind, cpuCenter: bounds ? [...bounds.center] : undefined };
}

/** Inspect real CPU loci, shape instances and GPU buffers, without deriving a
 * second representation from the public annotation recipe. */
export function inspectAnnotationPresentation(controller: MolSysViewerController, tag: string) {
    const refs = controller.state.tagIndex.get(`annotation\u0000${tag}`) ?? new Set();
    return [...refs].flatMap(ref => {
        const repr = controller.plugin.state.data.cells.get(ref)?.obj?.data?.repr;
        return (repr?.getAllLoci() ?? []).flatMap((loci: any) => {
            const shape = loci.shape;
            if (!shape) return [];
            const geometry = shape.geometry, data = shape.sourceData;
            const object = repr.renderObjects.find((item: any) => item.type === geometry.kind);
            const world = (buffer: Float32Array) => Array.from(Vec3.transformMat4(Vec3(),
                Vec3.fromArray(Vec3(), buffer, 0), shape.transforms[0]));
            // getAllLoci returns Shape.Loci, whose Mol* contract is the raw
            // geometry sphere. Resolve the native group/instance through the
            // representation's own pick mapping for transformed CPU bounds.
            const group = repr.getLoci({ objectId: object.id, instanceId: 0, groupId: 0 });
            const bounds = Loci.getBoundingSphere(group);
            return [{ kind: geometry.kind, anchor: [...data.anchor], position: [...data.position],
                textCenter: geometry.kind === "text" ? world(geometry.centerBuffer.ref.value) : undefined,
                lineStart: geometry.kind === "lines" ? world(geometry.startBuffer.ref.value) : undefined,
                lineEnd: geometry.kind === "lines" ? world(geometry.endBuffer.ref.value) : undefined,
                cpuCenter: bounds ? [...bounds.center] : undefined, lociKind: group.kind,
                shapeTransform: [...shape.transforms[0]],
                gpuTransform: Array.from(object.values.aTransform.ref.value.slice(0, 16)),
                markers: Array.from(object.values.tMarker?.ref.value.array ?? []) }];
        });
    });
}

/** Inspect one coherent completed draw using actual native geometry and loci. */
export function inspectMovingCaptureDraw(controller: MolSysViewerController) {
    const c = controller as any, ready = c.readMovingVisualState();
    if (!ready) return;
    const shapes = (kind: string, tag: string) => {
        const refs = c.state.tagIndex.get(`${kind}\u0000${tag}`) ?? new Set();
        return [...refs].flatMap((ref: any) => c.plugin.state.data.cells.get(ref)?.obj?.data?.repr?.getAllLoci?.()
            .filter((loci: any) => loci.shape).map((loci: any) => loci.shape) ?? []);
    };
    const sphere = shapes("shape", "moving-marker").find((shape: any) => shape.geometry.kind === "mesh");
    let center;
    if (sphere) {
        const geometry = sphere.geometry, low = [Infinity, Infinity, Infinity], high = [-Infinity, -Infinity, -Infinity];
        for (let vertex = 0; vertex < geometry.vertexCount; vertex++) for (let axis = 0; axis < 3; axis++) {
            const value = geometry.vertexBuffer.ref.value[3 * vertex + axis];
            low[axis] = Math.min(low[axis], value); high[axis] = Math.max(high[axis], value);
        }
        center = low.map((value, axis) => (value + high[axis]) / 2);
    }
    const box = shapes("shape", "__msv_box").find((shape: any) => shape.geometry.kind === "mesh");
    const annotation = shapes("annotation", "moving-note")[0];
    const interactions = shapes("interaction", "moving-hbonds").map((shape: any) => shape.sourceData.interaction?.frame);
    const region = c.state.regionIndex.get("moving-near");
    const componentRef = typeof region?.component === "string" ? region.component : region?.component?.ref;
    const regionAtoms = componentRef ? c.plugin.state.data.cells.get(componentRef)?.obj?.data?.elementCount ?? 0 : 0;
    return { ...ready, center, boxEnd: box?.sourceData.links[0].end,
        annotation: annotation ? { anchor: [...annotation.sourceData.anchor], position: [...annotation.sourceData.position] } : null,
        annotationPresentation: inspectAnnotationPresentation(c, "moving-note"),
        measurement: inspectMeasurementGeometry(c, "moving-distance"), regionAtoms, interactions };
}

/** Use the actual Mol* image pass with another camera, then observe restoration
 * to the live canvas. The wrapper observes, rather than supplies, presentation. */
export async function inspectAnnotationImage(controller: MolSysViewerController, tag: string) {
    const pass: any = controller.plugin.helpers.viewportScreenshot!.imagePass;
    const liveCamera = pass.camera, update = pass.renderer.update;
    const imageCamera = new Camera({ ...controller.getCameraSnapshot(),
        position: [80, 25, 60], target: [0, 0, 0], up: [0, 1, 0], radius: 30, radiusMax: 100 });
    const observations: any[] = [];
    pass.camera = imageCamera;
    pass.setProps({ multiSample: { mode: "off" }, illumination: { enabled: false } });
    pass.renderer.update = (camera: any, scene: any) => {
        update.call(pass.renderer, camera, scene);
        if (camera === pass._camera && observations.length < 4) observations.push({
            camera: structuredClone(camera.state), geometry: inspectAnnotationPresentation(controller, tag) });
    };
    try {
        const image = await pass.getImageData(SyncRuntimeContext, 320, 240);
        const canvas = document.createElement("canvas");
        canvas.width = image.width; canvas.height = image.height;
        canvas.getContext("2d")!.putImageData(image, 0, 0);
        return { width: image.width, height: image.height,
            png: canvas.toDataURL("image/png").split(",")[1], observations,
            restored: inspectAnnotationPresentation(controller, tag), liveCamera: controller.getCameraSnapshot() };
    } finally {
        pass.camera = liveCamera;
        pass.renderer.update = update;
    }
}

/** Read generated link groups for the single-unit peptide guard. */
export function inspectRegionBoundaryGeometry(controller: MolSysViewerController, tag: string) {
    if (controller.getStructureData()!.units.length !== 1) throw new Error("Boundary geometry guard requires one molecular unit");
    const entry = (controller.state as any).regionIndex.get(tag);
    const selected = new Set<number>(entry.atomIndices);
    const result: Array<{ type: string; boundaryHalves: number; drawnBoundaryHalves: number; foreignSpheres: number }> = [];
    for (const ref of entry.representations) {
        const cell = controller.plugin.state.data.cells.get(ref)!;
        const repr = cell.obj!.data.repr;
        const child = repr.getAllLoci()[0].structure as Structure;
        const structure = repr.props.includeParent ? child.asParent() : child;
        const expected = new Set<string>();
        for (const unit of controller.getStructureData()!.units) {
            if (!Unit.isAtomic(unit)) continue;
            for (let edge = 0; edge < unit.bonds.a.length; edge++) {
                const a = unit.elements[unit.bonds.a[edge]], b = unit.elements[unit.bonds.b[edge]];
                if (selected.has(a) && !selected.has(b)) expected.add(`${a}:${b}`);
            }
        }
        const boundaryHalves = expected.size;
        let drawnBoundaryHalves = 0, foreignSpheres = 0;
        for (const unit of structure.units) {
            if (!Unit.isAtomic(unit)) continue;
            const groups = new Set<number>();
            for (const ro of repr.renderObjects) {
                if (!ro.values.aStart) continue; // cylinder/line link geometry
                const drawn = ro.values.aGroup.ref.value.subarray(0, ro.values.uVertexCount.ref.value);
                for (const group of drawn as Float32Array) groups.add(group);
            }
            for (let edge = 0; edge < unit.bonds.a.length; edge++) {
                const a = unit.elements[unit.bonds.a[edge]], b = unit.elements[unit.bonds.b[edge]];
                if (!selected.has(a) || selected.has(b)) continue;
                if (expected.has(`${a}:${b}`) && groups.has(edge)) drawnBoundaryHalves++;
            }
            for (const ro of repr.renderObjects) {
                if (ro.type !== "spheres") continue;
                const sphereGroups = new Set<number>(ro.values.groupBuffer.ref.value.subarray(0, ro.values.uVertexCount.ref.value / 6));
                for (const group of sphereGroups) if (!selected.has(unit.elements[group])) foreignSpheres++;
            }
        }
        result.push({ type: (cell.transform.params as any).type.name, boundaryHalves, drawnBoundaryHalves, foreignSpheres });
    }
    return result;
}

function renderedGroupLoci(controller: MolSysViewerController, kind: string, tag: string, groupIndex: number) {
    const ref = inspectTaggedRefs(controller, kind, tag)[0].ref;
    const shape = controller.plugin.state.data.cells.get(ref)!.obj!.data.repr.getAllLoci()[0].shape;
    if (groupIndex >= shape.groupCount) throw new Error(`No mesh group ${groupIndex} for ${tag}`);
    return ShapeGroup.Loci(shape, [{ ids: OrderedSet.ofSingleton(groupIndex), instance: 0 }]);
}

export function pickShapeGroup(controller: MolSysViewerController, tag: string, groupIndex: number) {
    const loci = renderedGroupLoci(controller, "shape", tag, groupIndex);
    const event = { current: { loci } };
    const host = controller as any;
    const context = host.normalizeManagedContextPayload(normalizeContextInteractionEvent(event), loci);
    const click = host.normalizeManagedInteractionPayload(normalizeInteractionEvent("click", event), loci);
    const hover = host.normalizeManagedInteractionPayload(normalizeInteractionEvent("hover", event), loci);
    host.activeSelection.handlePrimaryClick(event, click);
    const [selected] = host.activeSelection.getCurrentItems();
    return { context, click, hover, selected };
}

/** Resolve a real rendered mesh group through the production picking path. */
export function openInteractionContext(controller: MolSysViewerController, tag: string, groupIndex = 0) {
    const loci = renderedGroupLoci(controller, "interaction", tag, groupIndex);
    const context = (controller as any).normalizeManagedContextPayload(normalizeContextInteractionEvent({ current: { loci } }), loci);
    const click = (controller as any).normalizeManagedInteractionPayload(normalizeInteractionEvent("click", { current: { loci } }));
    (controller as any).contextMenu.open(context, 80, 80);
    return { context, click };
}

export function openSceneObjectContext(controller: MolSysViewerController, kind: string, tag: string) {
    if (kind === "annotation") {
        // Default labels are HTML overlays, not necessarily Mol* meshes.
        // Exercise the production annotation opening path with its real spec.
        const spec = (controller as any).annotations.getSpec(tag);
        const target = { event: "interaction_context_menu", kind, tag, text: spec.text, atom_indices: spec.atom_indices ?? [] };
        (controller as any).openContextMenuForAnnotation(target, 80, 80, (controller as any).notify);
        return target;
    }
    const loci = controller.state.resolveObjectLoci(kind, tag);
    if (!loci) throw new Error(`No rendered geometry for ${kind} ${tag}`);
    const context: any = (controller as any).normalizeManagedContextPayload(normalizeContextInteractionEvent({ current: { loci } }), loci);
    const bounds = Loci.getBoundingSphere(loci);
    context.focusable = !!bounds && Number.isFinite(bounds.radius) && bounds.center.every(Number.isFinite);
    (controller as any).lastContextLoci = loci;
    (controller as any).contextMenu.open(context, 80, 80);
    return context;
}

export function attachContextHelp(controller: MolSysViewerController, host: HTMLElement) {
    const help = new HelpOverlay(host);
    controller.setHelpOpener(() => help.show());
}

declare global {
    // eslint-disable-next-line no-var
    var Harness: {
        createController: typeof createController;
        inspectNativeModelCell: typeof inspectNativeModelCell;
        probeNativePickingReadiness: typeof probeNativePickingReadiness;
        createHoverSurface: typeof createHoverSurface;
        probeNativeAnimationVariants: typeof probeNativeAnimationVariants;
        probeNativeClipCommit: typeof probeNativeClipCommit;
        probeNativeProgramOwnership: typeof probeNativeProgramOwnership;
        inspectSourceAtomCorrespondence: typeof inspectSourceAtomCorrespondence;
        profileExclusiveOwnership: typeof profileExclusiveOwnership;
        profileExclusiveOwnershipMask: typeof profileExclusiveOwnershipMask;
        profileRegionVisibilityControl: typeof profileRegionVisibilityControl;
        probeExclusiveOwnershipPicking: typeof probeExclusiveOwnershipPicking;
        probeGlobalRepresentationOwnershipMask: typeof probeGlobalRepresentationOwnershipMask;
        probePerAtomColorDecorator: typeof probePerAtomColorDecorator;
        probeRegionOrderOwnership: typeof probeRegionOrderOwnership;
        inspectScene: typeof inspectScene;
        inspectSceneTransparency: typeof inspectSceneTransparency;
        inspectMolstarRepresentationCells: typeof inspectMolstarRepresentationCells;
        inspectWholeRepresentationCells: typeof inspectWholeRepresentationCells;
        probeAtomColors: typeof probeAtomColors;
        inspectTaggedRefs: typeof inspectTaggedRefs;
        inspectMeasurementGeometry: typeof inspectMeasurementGeometry;
        loadArrayNativeFixture: typeof loadArrayNativeFixture;
        ArrayNativeStreamReceiver: typeof ArrayNativeStreamReceiver;
        probePopupChannel: typeof probePopupChannel;
        probePopupReconstruction: typeof probePopupReconstruction;
        probeStructureDataRelay: typeof probeStructureDataRelay;
        probeWidgetSeam: typeof probeWidgetSeam;
        probePanelHierarchyRefreshAtWidgetSeam: typeof probePanelHierarchyRefreshAtWidgetSeam;
        profileRepresentativeArrayNativeLoad: typeof profileRepresentativeArrayNativeLoad;
        profileTrajectoryWindow: typeof profileTrajectoryWindow;
        RemoteInputAdapter: typeof RemoteInputAdapter;
    } | undefined;
}

export async function probePopupChannel(): Promise<{
    type: string;
    viewerId: string;
    sessionId: string;
    mode: string;
    action: string;
    hierarchyItemCount: number;
}> {
    const popupModule = `
        export function bootPopup() {
            const channel = window.molsysviewer_popup_channel;
            const targetOrigin = window.location.origin && window.location.origin !== "null"
                ? window.location.origin : "*";
            let messageCounter = 0;
            const send = (action, payload) => window.opener.postMessage({
                channel,
                envelope: {
                    protocolVersion: 1,
                    viewerId: channel.viewerId,
                    sessionId: channel.sessionId,
                    endpointId: channel.popupEndpointId,
                    targetEndpointId: channel.hostEndpointId,
                    messageId: channel.popupEndpointId + ":" + (++messageCounter),
                    direction: "event",
                    action,
                    payload,
                },
            }, targetOrigin);
            window.addEventListener("message", event => {
                const message = event.data;
                if (
                    event.source !== window.opener ||
                    !message ||
                    message.channel?.token !== channel.token ||
                    message.channel?.viewerId !== channel.viewerId ||
                    message.channel?.sessionId !== channel.sessionId ||
                    message.envelope?.endpointId !== channel.authorityEndpointId
                ) return;
                send("molsysviewer-log-from-popout", {
                    action: message.envelope.action,
                    hierarchyItemCount: Array.isArray(message.envelope.payload?.items)
                        ? message.envelope.payload.items.length : -1,
                });
            });
            send("molsysviewer-pop-ready", null);
        }
    `;
    const moduleUrl = `data:text/javascript;charset=utf-8,${encodeURIComponent(popupModule)}`;
    const manager = new PopupHostManager({
        moduleUrl,
        viewerId: "e2e-popup-view",
        sessionId: "e2e-popup-session",
    });

    return new Promise((resolve, reject) => {
        const timeout = window.setTimeout(() => {
            cleanup();
            reject(new Error("Timed out waiting for authenticated popup relay"));
        }, 5000);
        const cleanup = () => {
            window.clearTimeout(timeout);
            window.removeEventListener("message", onMessage);
            manager.close();
        };
        const onMessage = (event: MessageEvent) => {
            const message = manager.receive(event);
            if (!message) return;
            if (message.type === "molsysviewer-pop-ready") {
                manager.isReady = true;
                // Real declared actions, so the probe exercises the channel as production
                // uses it and the manifest guard applies to it too.
                manager.send("molsysviewer-sync-hierarchy", { items: [{ tag: "MET" }, { tag: "ALA" }] });
                return;
            }
            if (message.type === "molsysviewer-log-from-popout") {
                const channel = message.channel;
                cleanup();
                resolve({
                    type: message.type,
                    viewerId: channel.viewerId,
                    sessionId: channel.sessionId,
                    mode: channel.mode,
                    action: (message.data as any)?.action,
                    hierarchyItemCount: (message.data as any)?.hierarchyItemCount,
                });
            }
        };
        window.addEventListener("message", onMessage);
        void manager.open().catch(error => {
            cleanup();
            reject(error);
        });
    });
}

export async function probePopupReconstruction(): Promise<{
    oldEndpointClosed: boolean;
    endpointChanged: boolean;
    replacementSessionId: string;
    closeNotificationMatched: boolean;
    staleSessionCommandAccepted: boolean;
    currentSessionCommandAccepted: boolean;
}> {
    const popupModule = `
        export function bootPopup() {
            const channel = window.molsysviewer_popup_channel;
            const targetOrigin = window.location.origin && window.location.origin !== "null"
                ? window.location.origin : "*";
            window.opener.postMessage({
                channel,
                envelope: {
                    protocolVersion: 1,
                    viewerId: channel.viewerId,
                    sessionId: channel.sessionId,
                    endpointId: channel.popupEndpointId,
                    targetEndpointId: channel.hostEndpointId,
                    messageId: channel.popupEndpointId + ":ready",
                    direction: "event",
                    action: "molsysviewer-pop-ready",
                    payload: null,
                },
            }, targetOrigin);
        }
    `;
    const moduleUrl = `data:text/javascript;charset=utf-8,${encodeURIComponent(popupModule)}`;
    let closedEndpoint: string | null = null;
    const first = new PopupHostManager({
        moduleUrl,
        viewerId: "e2e-reconstructed-view",
        sessionId: "e2e-old-session",
        onEndpointClosed: (_mode, endpointId) => { closedEndpoint = endpointId; },
    });
    const second = new PopupHostManager({
        moduleUrl,
        viewerId: "e2e-reconstructed-view",
        sessionId: "e2e-new-session",
    });

    return new Promise((resolve, reject) => {
        let oldEndpoint = "";
        let oldEndpointClosed = false;
        const timeout = window.setTimeout(() => {
            cleanup();
            reject(new Error("Timed out reconstructing popup endpoint"));
        }, 8000);
        const cleanup = () => {
            window.clearTimeout(timeout);
            window.removeEventListener("message", onMessage);
            first.dispose();
            second.dispose();
        };
        const onMessage = (event: MessageEvent) => {
            const firstMessage = first.receive(event);
            if (firstMessage?.type === "molsysviewer-pop-ready") {
                oldEndpoint = firstMessage.channel.popupEndpointId;
                first.dispose();
                oldEndpointClosed = !first.isCanvasOpen;
                void second.open("canvas").catch(error => {
                    cleanup();
                    reject(error);
                });
                return;
            }
            const secondMessage = second.receive(event);
            if (secondMessage?.type !== "molsysviewer-pop-ready") return;
            const newEndpoint = secondMessage.channel.popupEndpointId;
            const replacementSessionId = secondMessage.channel.sessionId;
            const closeNotificationMatched = closedEndpoint === oldEndpoint;

            // Step 3 of the audit item: the replaced popup must not be able to
            // command the host any more. Synthesised rather than driven from the
            // old window, which is gone by now — what is under test is the
            // *acceptance*, and that is decided here.
            //
            // The second call is a positive control, and it is the half that
            // makes the first one mean anything: without it, "not accepted" also
            // passes when the message is simply malformed.
            const commandFrom = (channel: any) => ({
                source: (event as MessageEvent).source,
                data: {
                    channel,
                    envelope: {
                        protocolVersion: 1,
                        viewerId: channel.viewerId,
                        sessionId: channel.sessionId,
                        endpointId: channel.popupEndpointId,
                        targetEndpointId: channel.hostEndpointId,
                        messageId: `${channel.popupEndpointId}:probe-command`,
                        direction: "command",
                        action: "molsysviewer-sync-op",
                        payload: { op: "reset_view", options: {} },
                    },
                },
            }) as unknown as MessageEvent;

            const staleChannel = { ...secondMessage.channel, sessionId: "e2e-old-session" };
            const staleSessionCommandAccepted = second.receive(commandFrom(staleChannel)) !== null;
            const currentSessionCommandAccepted =
                second.receive(commandFrom(secondMessage.channel)) !== null;

            cleanup();
            resolve({
                oldEndpointClosed,
                endpointChanged: oldEndpoint !== newEndpoint,
                replacementSessionId,
                closeNotificationMatched,
                staleSessionCommandAccepted,
                currentSessionCommandAccepted,
            });
        };
        window.addEventListener("message", onMessage);
        void first.open("canvas").catch(error => {
            cleanup();
            reject(error);
        });
    });
}

export async function loadArrayNativeFixture(controller: MolSysViewerController) {
    // Planar per structure: all x, then all y, then all z. Same three atoms as
    // the interleaved fixture it replaces — structure 0 at (0,0,0) (1,0,0)
    // (0,1,0) and structure 1 translated by +5 in x.
    const coordinates = new Float32Array([
        0, 1, 0,   // structure 0, x
        0, 0, 1,   // structure 0, y
        0, 0, 0,   // structure 0, z
        5, 6, 5,   // structure 1, x
        0, 0, 1,   // structure 1, y
        0, 0, 0,   // structure 1, z
    ]);
    const time = new Float64Array([0, 2]);
    const metadata = {
        protocol_version: 1,
        n_atoms: 3,
        n_structures: 2,
        atoms: {
            atom_id: [1, 2, 3],
            atom_name: ["N", "CA", "C"],
            element_symbol: ["N", "C", "C"],
            residue_id: [1, 1, 1],
            residue_name: ["GLY", "GLY", "GLY"],
            chain_id: ["A", "A", "A"],
            entity_id: ["1", "1", "1"],
            group_type: ["amino acid", "amino acid", "amino acid"],
        },
        structural_arrays: [
            {
                kind: "coordinates" as const,
                dtype: "float32" as const,
                shape: [2, 3, 3],
                layout: "structure-planar-c" as const,
                units: "angstrom" as const,
                endianness: "little" as const,
                buffer_index: 0,
                byte_length: coordinates.byteLength,
            },
            {
                kind: "time" as const,
                dtype: "float64" as const,
                shape: [2],
                layout: "structure-major-c" as const,
                units: "ps" as const,
                endianness: "little" as const,
                buffer_index: 1,
                byte_length: time.byteLength,
            },
        ],
    };
    const begin = {
        op: "structure_data_begin" as const,
        protocol_version: 1,
        viewer_id: "e2e-view",
        session_id: "e2e-session",
        stream_id: "structures:main",
        generation: 1,
        chunk_count: 2,
        metadata,
        label: "array-native-e2e",
        multiple_structures: true,
    };
    const events: string[] = [];
    const receiver = new ArrayNativeStreamReceiver(
        event => events.push(String(event.event)),
        async (message, payload) => controller.loadArrayNativeMolSysPayload(payload, message.label),
    );
    await receiver.handle(begin);
    for (let chunkId = 0; chunkId < 2; chunkId++) {
        const coordinateChunk = coordinates.subarray(chunkId * 9, (chunkId + 1) * 9);
        const timeChunk = time.subarray(chunkId, chunkId + 1);
        await receiver.handle({
            op: "structure_data_chunk",
            protocol_version: 1,
            viewer_id: "e2e-view",
            session_id: "e2e-session",
            stream_id: "structures:main",
            generation: 1,
            chunk_id: chunkId,
            structure_start: chunkId,
            structure_count: 1,
            structural_arrays: [
                {
                    ...metadata.structural_arrays[0],
                    shape: [1, 3, 3],
                    byte_length: coordinateChunk.byteLength,
                },
                {
                    ...metadata.structural_arrays[1],
                    shape: [1],
                    byte_length: timeChunk.byteLength,
                },
            ],
        }, [
            new DataView(
                coordinateChunk.buffer,
                coordinateChunk.byteOffset,
                coordinateChunk.byteLength,
            ),
            new DataView(timeChunk.buffer, timeChunk.byteOffset, timeChunk.byteLength),
        ]);
    }

    const profiled = controller as ProfileController;
    const structure = profiled.getStructureData();
    const loaded = (profiled as any).loadedStructure;
    const trajectoryCell = loaded?.trajectory
        ? profiled.plugin.state.data.cells.get(loaded.trajectory)
        : undefined;
    return {
        atomCount: structure?.elementCount ?? 0,
        frameCount: trajectoryCell?.obj?.data?.frameCount ?? 0,
        firstAtomX: structure?.models?.[0]?.atomicConformation?.x?.[0] ?? null,
        events,
    };
}

export async function profileRepresentativeArrayNativeLoad(
    controller: MolSysViewerController,
    metadataUrl: string,
    arrayUrls: string[],
    profileRevisits = false,
    profileStages = false,
    cpuProfile?: (start: boolean) => Promise<void>,
) {
    const memory = () => (performance as Performance & {
        memory?: { usedJSHeapSize: number };
    }).memory?.usedJSHeapSize ?? 0;
    const beforeHeap = memory();
    const fetchStarted = performance.now();
    const [metadataResponse, ...arrayResponses] = await Promise.all([
        fetch(metadataUrl, { cache: "no-store" }),
        ...arrayUrls.map(url => fetch(url, { cache: "no-store" })),
    ]);
    if (!metadataResponse.ok || arrayResponses.some(response => !response.ok)) {
        throw new Error("representative array-native fixture fetch failed");
    }
    const metadata = await metadataResponse.json() as ArrayNativeMolSysMetadata;
    const arrayBuffers = await Promise.all(arrayResponses.map(response => response.arrayBuffer()));
    const fetchMs = performance.now() - fetchStarted;
    const afterFetchHeap = memory();

    const decodeStarted = performance.now();
    const decoded = decodeStructuralArraySet(
        metadata.structural_arrays,
        arrayBuffers.map(buffer => new DataView(buffer)),
        metadata.n_atoms,
        metadata.n_structures,
    );
    const decodeMs = performance.now() - decodeStarted;

    const canvas3d = controller.plugin.canvas3d;
    if (!canvas3d) throw new Error("Missing canvas for representative draw");
    type RepresentationCell = {
        transform?: { params?: { type?: { name?: string } } };
        obj?: { data?: { repr?: { renderObjects?: readonly unknown[] } } };
    };
    const sceneHasContent = () => canvas3d.boundingSphere.radius > 0;
    const representationHasRenderObjects = (name: string) => {
        let found = false;
        controller.plugin.state.data.cells.forEach(cell => {
            const candidate = cell as unknown as RepresentationCell;
            if (candidate.transform?.params?.type?.name !== name) return;
            if ((candidate.obj?.data?.repr?.renderObjects?.length ?? 0) > 0) found = true;
        });
        return found;
    };
    const probes = [...new Set([0, Math.floor(metadata.n_atoms / 2), metadata.n_atoms - 1])];
    const drawWitnesses: Array<{
        phase: string; structureIndex: number; atoms: number;
        probes: Array<{ atomIndex: number; expected: number[]; observed: number[] }>;
    }> = [];
    const locations = new WeakMap<Structure, Array<{ atomIndex: number; unit: Unit.Atomic; element: StructureElement.Location["element"] }>>();
    const frameWitness = (index: number) => {
        const structure = controller.getStructureData();
        if (!structure || structure.elementCount !== metadata.n_atoms
            || controller.trajectory.getTrajectoryState()?.currentFrame !== index) return undefined;
        let sample = locations.get(structure);
        if (!sample) {
            sample = [];
            for (const unit of structure.units) {
                if (!Unit.isAtomic(unit)) continue;
                for (let i = 0; i < unit.elements.length; i++) {
                    const element = unit.elements[i];
                    const atomIndex = unit.model.atomicHierarchy.atomSourceIndex.value(element);
                    if (probes.includes(atomIndex)) sample.push({ atomIndex, unit, element });
                }
            }
            locations.set(structure, sample);
        }
        if (sample.length !== probes.length || new Set(sample.map(item => item.atomIndex)).size !== probes.length) {
            throw new Error("Representative fixture lost unique source-atom correspondence");
        }
        const positions = sample.map(({ atomIndex, unit, element }) => ({
            atomIndex,
            expected: [0, 1, 2].map(axis => decoded.coordinates[(index * 3 + axis) * metadata.n_atoms + atomIndex]),
            observed: Array.from(unit.conformation.position(element, Vec3())),
        }));
        // This fixture has identity Mol* operators and source float32 planes.
        // Require exact readback; no scientific cutoff/tolerance is widened.
        if (positions.some(item => item.observed.some((value, axis) => value !== item.expected[axis]))) return undefined;
        return { structureIndex: index, atoms: structure.elementCount, probes: positions };
    };
    // The requested model can already have matching coordinates while the old
    // geometry is still drawing. Start a fresh observation after the command.
    const nextDraw = (phase: string, index: number, ready = sceneHasContent) => {
        let at: number;
        return readCanvasDraw(canvas3d, () => at, 60000, undefined, () => {
            if (controller.plugin.state.data.behaviors.isUpdating.value ||
                canvas3d.commitQueueSize.value !== 0 || !ready()) return false;
            at = performance.now();
            const witness = frameWitness(index);
            if (!witness) return false;
            drawWitnesses.push({ phase, ...witness });
            return true;
        });
    };

    const loadStarted = performance.now();
    let loadPeakHeap = memory();
    const heapSampler = window.setInterval(() => {
        loadPeakHeap = Math.max(loadPeakHeap, memory());
    }, 5);
    let loadCommitMs: number;
    let firstVisibleMs: number;
    try {
        await controller.loadArrayNativeMolSysPayload({
            atoms: metadata.atoms,
            bonds: metadata.bonds,
            meta: metadata.meta,
            nAtoms: metadata.n_atoms,
            nStructures: metadata.n_structures,
            ...decoded,
        }, "representative-scale");
        loadCommitMs = performance.now() - loadStarted;
        firstVisibleMs = await nextDraw("load", 0) - loadStarted;
    } finally {
        window.clearInterval(heapSampler);
    }
    const afterLoadHeap = memory();

    const frameCommitSamples: number[] = [];
    const frameVisibleSamples: number[] = [];
    const frameIndices: number[] = [];
    const frameFirstVisits: boolean[] = [];
    if (metadata.n_structures > 1) {
        const visited = new Set([0]);
        const indices = [
            metadata.n_structures - 1,
            Math.floor(metadata.n_structures / 2),
            0,
            Math.min(1, metadata.n_structures - 1),
            metadata.n_structures - 1,
        ];
        // Keep the original jumps, then sample two previously unseen targets
        // without replacement. The same seed gives both supercells the same work.
        const remaining = Array.from({ length: metadata.n_structures }, (_, i) => i)
            .filter(i => !indices.includes(i));
        let seed = 0x0260;
        for (let i = 0; i < 2 && remaining.length; i++) {
            seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
            indices.push(...remaining.splice(Math.floor(seed / 2 ** 32 * remaining.length), 1));
        }
        for (const index of indices) {
            if (index === frameIndices.at(-1)) continue;
            frameIndices.push(index);
            frameFirstVisits.push(!visited.has(index));
            visited.add(index);
            const started = performance.now();
            await controller.handleMessage({ op: "set_trajectory_frame", index });
            frameCommitSamples.push(performance.now() - started);
            frameVisibleSamples.push(await nextDraw("navigation", index) - started);
        }
    }

    // Separate opt-in run on the original representation. All ten jumps
    // point to already visited frames and return to frame 6. Observe the
    // real Mol* task without holding on to earlier models or structures.
    const revisits = [];
    if (profileRevisits) {
        const route = [9, 5, 0, 1, 9, 4, 6, 0, 5, 6];
        if (frameIndices.at(-1) !== 6 || !route.every(i => frameIndices.includes(i)))
            throw Error("Expected the ten-frame representative fixture");
        const models = new Map<number, WeakRef<object>>();
        const plugin = controller.plugin;
        const runTask = plugin.runTask;
        const tree = profileStages ? observeTree(plugin.state.data) : undefined;
        const tasks: { start: number; end: number }[] = [];
        plugin.runTask = (task, options) => {
            if (task.name !== "Update Tree") return runTask(task, options);
            const event = { start: performance.now(), end: 0 };
            tasks.push(event);
            tree?.start(event.start);
            return runTask(task, options).finally(() => { event.end = performance.now(); });
        };
        try {
            // First pass warms each route. Ten more give 100 timed draws.
            for (let pass = 0; pass <= 10; pass++) {
                if (pass === 1 && cpuProfile) await cpuProfile(true);
                for (const index of route) {
                    tasks.length = 0;
                    const start = performance.now();
                    await controller.handleMessage({ op: "set_trajectory_frame", index }, { throwOnError: true });
                    const committed = performance.now();
                    const at = await nextDraw("revisit", index);
                    const witness = drawWitnesses.pop()!;
                    const model = controller.getStructureData()?.models[0];
                    if (!model || witness.phase !== "revisit" || tasks.length !== 1 ||
                        !(tasks[0].start >= start && tasks[0].end > tasks[0].start && tasks[0].end <= committed))
                        throw Error("Ambiguous model update on frame " + index + ": " + JSON.stringify(tasks));
                    const sameModel = models.get(index)?.deref() === model;
                    models.set(index, new WeakRef(model));
                    revisits.push({ pass, witness, sameModel, ...(tree && { tree: tree.finish() }),
                        beforeTaskMs: tasks[0].start - start,
                        taskMs: tasks[0].end - tasks[0].start, commandMs: committed - start, drawMs: at - start });
                }
            }
            if (cpuProfile) await cpuProfile(false);
        } finally {
            plugin.runTask = runTask;
            tree?.dispose();
        }
    }

    let representationPeakHeap = memory();
    const representationSampler = window.setInterval(() => {
        representationPeakHeap = Math.max(representationPeakHeap, memory());
    }, 5);
    const representationStarted = performance.now();
    let representationCommitMs: number;
    let representationVisibleMs: number;
    try {
        await controller.handleMessage({
            op: "set_whole_representation",
            representation: "spacefill",
            params: { quality: "medium" },
        });
        representationCommitMs = performance.now() - representationStarted;
        representationVisibleMs = await nextDraw("representation", frameIndices.at(-1) ?? 0,
            () => sceneHasContent() && representationHasRenderObjects("spacefill")) - representationStarted;
    } finally {
        window.clearInterval(representationSampler);
    }

    return {
        atoms: metadata.n_atoms,
        structures: metadata.n_structures,
        drawWitnesses,
        ...(profileRevisits && { revisits }),
        timingsMs: {
            fetch: fetchMs,
            decode: decodeMs,
            firstVisible: firstVisibleMs,
            molstarLoadCommit: loadCommitMs,
            molstarLoadVisible: firstVisibleMs,
            frameChangeCommits: frameCommitSamples,
            frameChanges: frameVisibleSamples,
            frameIndices,
            frameFirstVisits,
            representationReplacementCommit: representationCommitMs,
            representationReplacementVisible: representationVisibleMs,
        },
        jsHeapMb: {
            before: beforeHeap / 1024 / 1024,
            afterFetch: afterFetchHeap / 1024 / 1024,
            sampledLoadPeak: loadPeakHeap / 1024 / 1024,
            afterLoad: afterLoadHeap / 1024 / 1024,
            sampledRepresentationPeak: representationPeakHeap / 1024 / 1024,
        },
    };
}

/**
 * What Mol* is actually rendering, read from the plugin state tree.
 *
 * Phase 14 exists because every claim about `alpha`, `quality`, inheritance and
 * colour fall-through had until now only been asserted against the *message* we
 * emitted, never against the representation Mol* built from it. So this reads
 * `transform.params.type` off the real cells and nothing else.
 */
export type RenderedRepresentation = {
    name: string;
    typeParams: Record<string, unknown>;
    hidden: boolean;
};

export type SceneSnapshot = {
    wholeVisible: boolean;
    wholeReprs: RenderedRepresentation[];
    regions: Record<string, {
        state: string;
        hidden: boolean;
        atomCount: number;
        reprs: RenderedRepresentation[];
    }>;
};

/**
 * Every structure representation Mol\* is actually holding, read from its own
 * cells.
 *
 * Deliberately not `state.globalReprs`: that is our bookkeeping, and it is
 * cleared on every whole-representation change whether or not the predecessors
 * were removed. A test reading it would pass with the removal step deleted,
 * which is the failure `engineering_rules.md` §5 calls reading the wrong channel.
 */
export function inspectMolstarRepresentationCells(
    controller: MolSysViewerController,
): Array<{ ref: string; name: string; tags: string[] }> {
    const profiled = controller as ProfileController;
    const cells = profiled.plugin.state.data.cells;
    const out: Array<{ ref: string; name: string; tags: string[] }> = [];
    cells.forEach((cell: any, ref: string) => {
        const transformer = cell?.transform?.transformer?.id ?? "";
        if (!String(transformer).includes("structure-representation-3d")) return;
        const name = (cell.transform?.params as any)?.type?.name;
        if (typeof name !== "string") return;
        const rawTags = cell.transform?.tags;
        const tags = Array.isArray(rawTags) ? rawTags.map(String) : rawTags ? [String(rawTags)] : [];
        out.push({ ref: String(ref), name, tags });
    });
    return out;
}

/**
 * The whole's representations, as Mol\* is holding them.
 *
 * "The whole's" is defined here the way `collectBaselineGlobalRepresentationRefs`
 * defines it — every structure representation that is not a region's — so the
 * test and the implementation cannot disagree about what is being counted.
 * The region index is used only to subtract; the count itself comes from Mol\*'s
 * cells, which is what makes the removal step observable.
 */
export function inspectWholeRepresentationCells(controller: MolSysViewerController): string[] {
    const profiled = controller as ProfileController;
    const regionRefs = new Set<string>();
    ((profiled.state as any).regionIndex as Map<string, any> | undefined)?.forEach(entry => {
        (entry.representations ?? []).forEach((ref: string) => regionRefs.add(String(ref)));
    });
    return inspectMolstarRepresentationCells(controller)
        .filter(cell => !regionRefs.has(cell.ref))
        .map(cell => cell.name);
}

export function inspectTaggedRefs(
    controller: MolSysViewerController,
    kind: string,
    tag: string,
): Array<{ ref: string; exists: boolean; hidden: boolean }> {
    const profiled = controller as ProfileController;
    const key = `${kind}\u0000${tag}`;
    const refs = ((profiled.state as any).tagIndex as Map<string, Set<string>> | undefined)?.get(key) ?? new Set();
    return Array.from(refs).map(ref => {
        const cell = profiled.plugin.state.data.cells.get(ref);
        return {
            ref,
            exists: cell !== undefined,
            hidden: cell?.state?.isHidden === true,
        };
    });
}

/** Inspect actual Mol* measurement geometry, not its Python message/summary. */
export function inspectMeasurementGeometry(controller: MolSysViewerController, tag: string) {
    const geometry: any[] = [];
    for (const { ref, exists } of inspectTaggedRefs(controller, "measurement", tag)) {
        if (!exists) continue;
        const repr = controller.plugin.state.data.cells.get(ref)?.obj?.data?.repr;
        if (!repr) continue;
        for (const { shape } of repr.getAllLoci()) {
            if (!shape) continue;
            const data = shape.sourceData;
            const bundle = (data.pairs ?? data.triples ?? data.quads)?.[0];
            geometry.push({
                ref, kind: shape.geometry.kind, label: shape.getLabel(0) || shape.name,
                points: bundle?.loci.map((loci: Loci) => Array.from(Loci.getBoundingSphere(loci)!.center)),
                labelAnchor: shape.geometry.kind === "text" ? Array.from(shape.geometry.centerBuffer.ref.value.slice(0, 3)) : null,
                props: { textColor: repr.props.textColor, textSize: repr.props.textSize,
                    background: repr.props.background, backgroundOpacity: repr.props.backgroundOpacity },
            });
        }
    }
    return { geometry, participants: controller.measurements.getSpec(tag)?.atom_indices ?? [] };
}

function readRepresentation(plugin: any, ref: string): RenderedRepresentation | null {
    const cell = plugin.state.data.cells.get(ref);
    if (!cell) return null;
    const type = (cell.transform?.params as any)?.type;
    if (typeof type?.name !== "string") return null;
    return {
        name: type.name,
        typeParams: { ...(type.params ?? {}) },
        // Mol* stores "not rendered" as `state.isHidden` on the cell.
        hidden: cell.state?.isHidden === true,
    };
}

export function inspectScene(controller: MolSysViewerController): SceneSnapshot {
    const profiled = controller as ProfileController;
    const plugin = profiled.plugin;
    const state = profiled.state as any;

    const wholeReprs: RenderedRepresentation[] = [];
    for (const ref of (state.globalReprs ?? []) as Iterable<string>) {
        const repr = readRepresentation(plugin, ref);
        if (repr) wholeReprs.push(repr);
    }

    const regions: SceneSnapshot["regions"] = {};
    (state.regionIndex as Map<string, any> | undefined)?.forEach((entry, tag) => {
        const reprs: RenderedRepresentation[] = [];
        for (const ref of (entry.representations ?? []) as string[]) {
            const repr = readRepresentation(plugin, ref);
            if (repr) reprs.push(repr);
        }
        regions[tag] = {
            state: entry.representationState,
            hidden: entry.hidden === true,
            atomCount: Array.isArray(entry.atomIndices) ? entry.atomIndices.length : 0,
            reprs,
        };
    });

    return {
        wholeVisible: state.requestedGlobalHidden !== true,
        wholeReprs,
        regions,
    };
}

/** Read effective per-atom transparency from Mol*'s applied transforms. */
export function inspectSceneTransparency(controller: MolSysViewerController, atomIndices: number[]) {
    const profiled = controller as ProfileController;
    const state = profiled.state as any;
    const cells = profiled.plugin.state.data;
    const read = (refs: Iterable<string>) => Array.from(refs).map(ref => {
        const cell = cells.cells.get(ref);
        const structure = cell?.obj?.data?.sourceData;
        const values = atomIndices.map(() => 0);
        if (!structure) throw new Error(`Missing representation structure for ${ref}`);
        const transforms = cells.select(StateSelection.Generators.ofTransformer(
            StateTransforms.Representation.TransparencyStructureRepresentation3DFromBundle, ref,
        ).withTag("transparency-controls"));
        for (const transform of transforms) {
            for (const layer of transform.params?.values.layers ?? []) {
                const members = new Set(bundleAtomIndices(layer.bundle, structure.root));
                atomIndices.forEach((index, ordinal) => {
                    if (members.has(index)) values[ordinal] = Number(layer.value);
                });
            }
        }
        return { hidden: cell.state.isHidden === true, values };
    });
    const regions: Record<string, ReturnType<typeof read>> = {};
    (state.regionIndex as Map<string, any>).forEach((entry, tag) => {
        regions[tag] = read(entry.representations);
    });
    return { whole: read(state.globalReprs), regions };
}

/**
 * The colour Mol* would paint at each requested atom, evaluated through the real
 * per-atom decorator theme rather than read back from the message we sent.
 *
 * `0xaaaaaa` is the grey the old `reset_colors()` painted over the whole system;
 * Contract B says an uncoloured atom must fall through to the structural theme
 * instead, so the e2e asserts against that exact value.
 */
export function probeAtomColors(
    controller: MolSysViewerController,
    atomIndices: number[],
): { colors: number[]; baseThemeName: string | null; themeName: string | null } {
    const profiled = controller as ProfileController;
    const structure = profiled.getStructureData();
    if (!structure) throw new Error("probeAtomColors requires a loaded structure.");

    const refs = Array.from(((profiled.state as any).globalReprs ?? []) as Iterable<string>)
        .filter((ref): ref is string => typeof ref === "string");
    const cell = refs[0] ? profiled.plugin.state.data.cells.get(refs[0]) : undefined;
    const colorTheme = cell?.transform?.params?.colorTheme;
    const base = colorTheme?.params?.base ?? { name: "element-symbol", params: {} };

    const theme = perAtomColors(profiled.plugin).provider.factory({ structure } as any, { base } as any);
    const colors = atomIndices.map(index => {
        const location = atomLocation(structure, index);
        if (!location) throw new Error(`probeAtomColors could not build a location for atom ${index}.`);
        return Number(theme.color(location, false));
    });

    return {
        colors,
        themeName: colorTheme?.name ?? null,
        baseThemeName: base?.name ?? null,
    };
}

type ProfileController = MolSysViewerController & {
    plugin: any;
    loadedStructure?: { structure?: any };
    state: {
        buildSelectionFromAtomIndices(structure: unknown, atomIndices: number[]): unknown;
    };
};

type RegionOrderOwnershipCase = {
    case: string;
    lowerTag: string;
    upperTag: string;
    lowerMaskedAtoms: number;
    upperMaskedAtoms: number;
    lowerRecords: TransparencyRecord[];
    upperRecords: TransparencyRecord[];
};

type ExclusiveOwnershipProfileOptions = {
    atoms: number;
    ownedAtoms: number;
    toggles: number;
    paused: boolean;
    representation?: string;
};

type ExclusiveOwnershipToggleProfile = {
    index: number;
    regionVisible: boolean;
    wholeAtoms: number;
    regionToggleMs: number;
    removeMs: number;
    buildSelectionMs: number;
    bundleMs: number;
    componentCommitMs: number;
    addRepresentationMs: number;
    totalMs: number;
};

type ExclusiveOwnershipMaskToggleProfile = {
    index: number;
    regionVisible: boolean;
    maskedAtoms: number;
    regionToggleMs: number;
    clearTransparencyMs: number;
    buildSelectionMs: number;
    lociMs: number;
    applyTransparencyMs: number;
    totalMs: number;
};

type ExclusiveOwnershipComponentProbe = {
    wholeComponentRefsBeforeRegion: string[];
    wholeComponentRefsAfterRegion: string[];
    targetWholeComponentRefs: string[];
    regionComponentRef: string | null;
    regionIncludedInGetComponents: boolean;
};

type TransparencyRecord = {
    componentRef: string;
    representationRef: string;
    layerCount: number;
    layerValues: number[];
    atomCount: number;
    atomSetMatchesExpected: boolean;
};

type ExclusiveOwnershipInvariantProbe = {
    targetWholeComponentRefs: string[];
    regionComponentRef: string | null;
    wholeTransparencyRecords: TransparencyRecord[];
    regionTransparencyRecords: TransparencyRecord[];
    wholeMaskedAtoms: number;
    regionMaskedAtoms: number;
    expectedMaskedAtoms: number;
    wholeOwnedAtomsTransparent: boolean;
    regionOwnedAtomsOpaque: boolean;
    wholeUnownedAtomsOpaque: boolean;
};

type GlobalRepresentationOwnershipMaskProbe = {
    globalRepresentationRefs: string[];
    wholeComponentRepresentationCount: number;
    wholeTransparencyRecords: TransparencyRecord[];
    regionTransparencyRecords: TransparencyRecord[];
    expectedMaskedAtoms: number;
    wholeOwnedAtomsTransparent: boolean;
    regionOwnedAtomsOpaque: boolean;
};

type PerAtomColorDecoratorProbe = {
    representationRef: string;
    themeName: string | null;
    baseThemeName: string | null;
    coloredAtomColor: number;
    uncoloredAtomColor: number;
    coloredAtomUsesLayer: boolean;
    uncoloredAtomFallsThrough: boolean;
};

type PickingProbeCaseName = "owned-region-visible" | "unowned-region-visible" | "owned-region-hidden";

type PickingProbeCase = {
    case: PickingProbeCaseName;
    atomIndex: number;
    regionVisible: boolean;
    picked: boolean;
    source: "whole" | "region" | "other" | "none";
    representationRef: string | null;
    componentRef: string | null;
    atomIndices: number[];
    pickPoint: [number, number];
    invariantProbe: ExclusiveOwnershipInvariantProbe;
};

function atomRange(start: number, stop: number): number[] {
    return Array.from({ length: Math.max(0, stop - start) }, (_value, index) => start + index);
}

async function removeStateObject(plugin: any, ref: unknown): Promise<number> {
    if (ref === undefined || ref === null) return 0;
    const resolved = String(ref);
    const cells = plugin && plugin.state && plugin.state.data ? plugin.state.data.cells : undefined;
    if (cells && typeof cells.has === "function" && !cells.has(resolved)) return 0;
    const started = performance.now();
    await PluginCommands.State.RemoveObject(plugin, {
        state: plugin.state.data,
        ref: resolved,
        removeParentGhosts: true,
    });
    return performance.now() - started;
}

async function buildExclusiveWhole(
    controller: ProfileController,
    atomIndices: number[],
    representation: string,
): Promise<{ componentRef: unknown; profile: Omit<ExclusiveOwnershipToggleProfile, "index" | "regionVisible" | "wholeAtoms" | "regionToggleMs" | "removeMs" | "totalMs"> }> {
    const structure = controller.getStructureData();
    const structureRef = controller.loadedStructure ? controller.loadedStructure.structure : undefined;
    if (!structure || !structureRef) {
        throw new Error("Exclusive ownership profile requires a loaded structure.");
    }

    const selectionStarted = performance.now();
    const selection = controller.state.buildSelectionFromAtomIndices(structure, atomIndices);
    const buildSelectionMs = performance.now() - selectionStarted;
    if (!selection) throw new Error("Exclusive ownership profile produced an empty whole selection.");

    const bundleStarted = performance.now();
    const bundle = StructureElement.Bundle.fromSelection(selection as any);
    const bundleMs = performance.now() - bundleStarted;

    const commitStarted = performance.now();
    const component = controller.plugin.state.data
        .build()
        .to(structureRef)
        .apply(StateTransforms.Model.StructureComponent, {
            type: { name: "bundle", params: bundle },
            nullIfEmpty: true,
            label: "__exclusive_whole_profile__",
    });
    await component.commit({ revertOnError: false });
    const componentCommitMs = performance.now() - commitStarted;
    const componentRef = component.selector ? component.selector.ref : undefined;
    if (!component.selector || !component.selector.isOk || !componentRef) {
        throw new Error("Exclusive ownership profile failed to build whole component.");
    }

    const reprStarted = performance.now();
    await controller.plugin.builders.structure.representation.addRepresentation(
        componentRef,
        { type: representation },
        { tag: "__exclusive_whole_profile__" },
    );
    const addRepresentationMs = performance.now() - reprStarted;

    return {
        componentRef,
        profile: {
            buildSelectionMs,
            bundleMs,
            componentCommitMs,
            addRepresentationMs,
        },
    };
}

function getWholeComponents(controller: ProfileController): any[] {
    const structures = controller.plugin.managers.structure.hierarchy.current.structures;
    const last = structures.length ? structures[structures.length - 1] : undefined;
    return last && Array.isArray(last.components) ? last.components : [];
}

function componentRefs(components: any[]): string[] {
    return components
        .map((component) => {
            const ref = component && component.cell && component.cell.transform
                ? component.cell.transform.ref
                : component && component.transform
                    ? component.transform.ref
                    : component && component.ref
                        ? component.ref
                        : undefined;
            return typeof ref === "string" ? ref : "";
        })
        .filter((ref) => ref.length > 0);
}

function findComponentByRef(controller: ProfileController, componentRef: unknown): any | null {
    const ref = typeof componentRef === "string" ? componentRef : null;
    if (!ref) return null;
    const structures = controller.plugin.managers.structure.hierarchy.current.structures;
    for (const structureRef of structures) {
        for (const component of structureRef.components ?? []) {
            const [candidate] = componentRefs([component]);
            if (candidate === ref) return component;
        }
    }
    return null;
}

function getRegionComponentRef(controller: ProfileController, tag: string): string | null {
    const regionIndex = (controller.state as any).regionIndex;
    const entry = regionIndex && typeof regionIndex.get === "function" ? regionIndex.get(tag) : undefined;
    const component = entry ? entry.component : undefined;
    const ref = typeof component === "string"
        ? component
        : component && typeof component.ref === "string"
            ? component.ref
            : null;
    return ref;
}

function atomIndicesToLoci(structure: Structure, atomIndices: number[]): StructureElement.Loci | null {
    const target = new Set(atomIndices);
    const lociElements: { unit: Unit.Atomic; indices: any }[] = [];
    for (const unit of structure.units) {
        if (!Unit.isAtomic(unit)) continue;
        const matched: number[] = [];
        const elements = unit.elements;
        const count = OrderedSet.size(elements);
        for (let ordinal = 0; ordinal < count; ordinal++) {
            if (target.has(OrderedSet.getAt(elements, ordinal))) matched.push(ordinal);
        }
        if (matched.length > 0) lociElements.push({ unit, indices: SortedArray.ofSortedArray(matched) });
    }
    return lociElements.length > 0 ? StructureElement.Loci(structure, lociElements as any) : null;
}

function atomPosition(structure: Structure, atomIndex: number): Vec3 | null {
    const position = Vec3();
    for (const unit of structure.units) {
        if (!Unit.isAtomic(unit)) continue;
        const elements = unit.elements;
        const count = OrderedSet.size(elements);
        for (let ordinal = 0; ordinal < count; ordinal++) {
            const elementIndex = OrderedSet.getAt(elements, ordinal);
            if (elementIndex !== atomIndex) continue;
            unit.conformation.position(elementIndex, position);
            return position;
        }
    }
    return null;
}

function atomLocation(structure: Structure, atomIndex: number): StructureElement.Location | null {
    for (const unit of structure.units) {
        if (!Unit.isAtomic(unit)) continue;
        const elements = unit.elements;
        const count = OrderedSet.size(elements);
        for (let ordinal = 0; ordinal < count; ordinal++) {
            const elementIndex = OrderedSet.getAt(elements, ordinal);
            if (elementIndex === atomIndex) return StructureElement.Location.create(structure, unit, elementIndex);
        }
    }
    return null;
}

function lociAtomIndices(loci: any): number[] {
    if (!StructureElement.Loci.is(loci)) return [];
    const seen = new Set<number>();
    const atomIndices: number[] = [];
    for (const element of loci.elements) {
        const { unit, indices } = element;
        const count = OrderedSet.size(indices);
        for (let ordinal = 0; ordinal < count; ordinal++) {
            const unitIndex = OrderedSet.getAt(indices, ordinal);
            const atomIndex = OrderedSet.getAt(unit.elements, unitIndex);
            if (!seen.has(atomIndex)) {
                seen.add(atomIndex);
                atomIndices.push(atomIndex);
            }
        }
    }
    atomIndices.sort((left, right) => left - right);
    return atomIndices;
}

function bundleAtomIndices(bundle: StructureElement.Bundle, structure: Structure): number[] {
    const loci = StructureElement.Bundle.toLoci(bundle, structure);
    const atomIndices: number[] = [];
    for (const element of loci.elements) {
        const { unit, indices } = element;
        const size = OrderedSet.size(indices);
        for (let ordinal = 0; ordinal < size; ordinal++) {
            const unitIndex = OrderedSet.getAt(indices, ordinal);
            atomIndices.push(OrderedSet.getAt(unit.elements, unitIndex));
        }
    }
    atomIndices.sort((left, right) => left - right);
    return atomIndices;
}

function findPickedRepresentation(
    controller: ProfileController,
    repr: any,
    wholeComponentRefs: string[],
    regionComponentRef: string | null,
): { source: "whole" | "region" | "other" | "none"; representationRef: string | null; componentRef: string | null } {
    if (!repr) return { source: "none", representationRef: null, componentRef: null };
    const wholeRefs = new Set(wholeComponentRefs);
    const structures = controller.plugin.managers.structure.hierarchy.current.structures;
    for (const structureRef of structures) {
        for (const component of structureRef.components ?? []) {
            const [componentRef] = componentRefs([component]);
            for (const representation of component.representations ?? []) {
                const cell = representation.cell;
                if (cell && cell.obj && cell.obj.data && cell.obj.data.repr === repr) {
                    const representationRef = cell.transform.ref;
                    const source = componentRef === regionComponentRef
                        ? "region"
                        : wholeRefs.has(componentRef)
                            ? "whole"
                            : "other";
                    return { source, representationRef, componentRef };
                }
            }
        }
    }
    return { source: "other", representationRef: null, componentRef: null };
}

function identifyAtBestPoint(
    controller: ProfileController,
    atomIndex: number,
    wholeComponentRefs: string[],
    regionComponentRef: string | null,
): { picked: boolean; source: "whole" | "region" | "other" | "none"; representationRef: string | null; componentRef: string | null; atomIndices: number[]; pickPoint: [number, number] } {
    const structure = controller.getStructureData();
    const canvas3d = controller.plugin.canvas3d;
    if (!structure || !canvas3d) {
        return { picked: false, source: "none", representationRef: null, componentRef: null, atomIndices: [], pickPoint: [0, 0] };
    }
    const position = atomPosition(structure, atomIndex);
    if (!position) throw new Error(`Could not locate atom ${atomIndex}.`);
    const projected = cameraProject(Vec4(), position, canvas3d.camera.viewport, canvas3d.camera.projectionView);
    const viewport = canvas3d.camera.viewport;
    const candidates: Array<[number, number]> = [
        [projected[0], projected[1]],
        [projected[0], viewport.height - projected[1]],
        [viewport.width / 2, viewport.height / 2],
    ];
    for (const [x, y] of candidates) {
        const pick = canvas3d.identify(Vec2.create(x, y));
        const lociInfo = canvas3d.getLoci(pick ? pick.id : undefined);
        const picked = findPickedRepresentation(controller, lociInfo.repr, wholeComponentRefs, regionComponentRef);
        if (pick) {
            return {
                picked: true,
                ...picked,
                atomIndices: lociAtomIndices(lociInfo.loci),
                pickPoint: [x, y],
            };
        }
    }
    return { picked: false, source: "none", representationRef: null, componentRef: null, atomIndices: [], pickPoint: [projected[0], projected[1]] };
}

function sameAtomIndices(left: number[], right: number[]): boolean {
    if (left.length !== right.length) return false;
    for (let index = 0; index < left.length; index++) {
        if (left[index] !== right[index]) return false;
    }
    return true;
}

function transparencyRecords(plugin: any, components: any[], expectedAtomIndices: number[]): TransparencyRecord[] {
    const records: TransparencyRecord[] = [];
    const state = plugin.state.data;
    for (const component of components) {
        const [componentRef] = componentRefs([component]);
        const representations = Array.isArray(component.representations) ? component.representations : [];
        for (const representation of representations) {
            const cell = representation.cell;
            const representationRef = cell && cell.transform ? cell.transform.ref : undefined;
            const sourceData = cell && cell.obj && cell.obj.data ? cell.obj.data.sourceData : undefined;
            if (typeof representationRef !== "string" || !sourceData) continue;
            const transparencyCells = state.select(
                StateSelection.Generators.ofTransformer(
                    StateTransforms.Representation.TransparencyStructureRepresentation3DFromBundle,
                    representationRef,
                ).withTag("transparency-controls"),
            );
            for (const transparencyCell of transparencyCells) {
                const layers = transparencyCell.params && transparencyCell.params.values
                    ? transparencyCell.params.values.layers
                    : [];
                if (!Array.isArray(layers) || layers.length === 0) continue;
                let atomCount = 0;
                const layerValues: number[] = [];
                const transparentAtomIndices: number[] = [];
                for (const layer of layers) {
                    if (!layer || !layer.bundle) continue;
                    layerValues.push(Number(layer.value));
                    const atomIndices = bundleAtomIndices(layer.bundle, sourceData.root);
                    atomCount += atomIndices.length;
                    transparentAtomIndices.push(...atomIndices);
                }
                transparentAtomIndices.sort((left, right) => left - right);
                records.push({
                    componentRef,
                    representationRef,
                    layerCount: layers.length,
                    layerValues,
                    atomCount,
                    atomSetMatchesExpected: sameAtomIndices(transparentAtomIndices, expectedAtomIndices),
                });
            }
        }
    }
    return records;
}

function transparencyRecordsForRepresentationRefs(plugin: any, refs: string[], expectedAtomIndices: number[]): TransparencyRecord[] {
    const records: TransparencyRecord[] = [];
    const state = plugin.state.data;
    for (const representationRef of refs) {
        const cell = state.cells.get(representationRef);
        const sourceData = cell && cell.obj && cell.obj.data ? cell.obj.data.sourceData : undefined;
        if (!sourceData) continue;
        const transparencyCells = state.select(
            StateSelection.Generators.ofTransformer(
                StateTransforms.Representation.TransparencyStructureRepresentation3DFromBundle,
                representationRef,
            ).withTag("transparency-controls"),
        );
        for (const transparencyCell of transparencyCells) {
            const layers = transparencyCell.params && transparencyCell.params.values
                ? transparencyCell.params.values.layers
                : [];
            if (!Array.isArray(layers) || layers.length === 0) continue;
            let atomCount = 0;
            const layerValues: number[] = [];
            const transparentAtomIndices: number[] = [];
            for (const layer of layers) {
                if (!layer || !layer.bundle) continue;
                layerValues.push(Number(layer.value));
                const atomIndices = bundleAtomIndices(layer.bundle, sourceData.root);
                atomCount += atomIndices.length;
                transparentAtomIndices.push(...atomIndices);
            }
            transparentAtomIndices.sort((left, right) => left - right);
            records.push({
                componentRef: "__global_repr__",
                representationRef,
                layerCount: layers.length,
                layerValues,
                atomCount,
                atomSetMatchesExpected: sameAtomIndices(transparentAtomIndices, expectedAtomIndices),
            });
        }
    }
    return records;
}

function sumRecordAtoms(records: TransparencyRecord[]): number {
    return records.reduce((total, record) => total + record.atomCount, 0);
}

function recordsAreFullyTransparent(records: TransparencyRecord[]): boolean {
    return records.length > 0 && records.every((record) => (
        record.layerValues.length > 0 && record.layerValues.every((value) => value === 1)
    ));
}

function probeExclusiveOwnershipInvariant(
    controller: ProfileController,
    wholeComponents: any[],
    regionComponents: any[],
    regionComponentRef: string | null,
    expectedMaskedAtoms: number,
): ExclusiveOwnershipInvariantProbe {
    const expectedAtomIndices = atomRange(0, expectedMaskedAtoms);
    const wholeRecords = transparencyRecords(controller.plugin, wholeComponents, expectedAtomIndices);
    const regionRecords = transparencyRecords(controller.plugin, regionComponents, expectedAtomIndices);
    const wholeMaskedAtoms = sumRecordAtoms(wholeRecords);
    const regionMaskedAtoms = sumRecordAtoms(regionRecords);
    const targetWholeComponentRefs = componentRefs(wholeComponents);
    return {
        targetWholeComponentRefs,
        regionComponentRef,
        wholeTransparencyRecords: wholeRecords,
        regionTransparencyRecords: regionRecords,
        wholeMaskedAtoms,
        regionMaskedAtoms,
        expectedMaskedAtoms,
        wholeOwnedAtomsTransparent: wholeMaskedAtoms === expectedMaskedAtoms && recordsAreFullyTransparent(wholeRecords),
        regionOwnedAtomsOpaque: regionMaskedAtoms === 0 && regionRecords.length === 0,
        wholeUnownedAtomsOpaque: wholeRecords.length > 0 && wholeRecords.every((record) => record.atomSetMatchesExpected),
    };
}

function buildHiddenSelection(structure: Structure, hiddenAtomIndices: number[]): { selection: any; buildSelectionMs: number } {
    const started = performance.now();
    const selectionBuilder = StructureSelection.LinearBuilder(structure);
    const hiddenSet = new Set(hiddenAtomIndices);
    let hasHidden = false;

    for (const unit of structure.units) {
        if (!Unit.isAtomic(unit)) continue;
        const elementCount = OrderedSet.size(unit.elements);
        if (elementCount === 0) continue;

        const hiddenElements: number[] = [];
        for (let ordinal = 0; ordinal < elementCount; ordinal++) {
            const elementIndex = OrderedSet.getAt(unit.elements, ordinal);
            if (hiddenSet.has(elementIndex)) hiddenElements.push(elementIndex);
        }
        if (hiddenElements.length === 0) continue;
        hasHidden = true;

        const subset =
            hiddenElements.length === elementCount
                ? unit.elements
                : (SortedArray.ofSortedArray(hiddenElements) as StructureElement.Set);
        const childUnit = unit.getChild(subset);
        const hiddenStructure = Structure.create([childUnit], { parent: structure });
        selectionBuilder.add(hiddenStructure);
    }

    if (!hasHidden) return { selection: undefined, buildSelectionMs: performance.now() - started };
    return { selection: selectionBuilder.getSelection(), buildSelectionMs: performance.now() - started };
}

async function setRegionVisibility(controller: ProfileController, tag: string, visible: boolean): Promise<number> {
    const regionIndex = (controller.state as any).regionIndex;
    const entry = regionIndex && typeof regionIndex.get === "function" ? regionIndex.get(tag) : undefined;
    const refs = entry && Array.isArray(entry.representations) ? entry.representations : [];
    const started = performance.now();
    for (const ref of refs) {
        setSubtreeVisibility(controller.plugin.state.data, ref, !visible);
    }
    return performance.now() - started;
}

export async function createController(
    targetId = "root",
    options?: { isPanelOnly?: boolean; panelModeStyle?: string; hasAuthority?: boolean },
    onNotify?: (message: any) => void,
) {
    const target = document.getElementById(targetId) ?? document.body;
    (window as any).__messages = [];
    const controller = await MolSysViewerController.create(
        target,
        msg => {
            onNotify?.(msg);
            (window as any).__lastMessage = msg;
            (window as any).__messages.push(msg);
        },
        undefined,
        options,
    );
    (window as any).__controller = controller;
    return controller;
}

export async function profileExclusiveOwnership(
    controller: MolSysViewerController,
    options: ExclusiveOwnershipProfileOptions,
): Promise<ExclusiveOwnershipToggleProfile[]> {
    const profiled = controller as ProfileController;
    const atoms = Math.trunc(options.atoms);
    const ownedAtoms = Math.trunc(options.ownedAtoms);
    const toggles = Math.trunc(options.toggles);
    const representation = options.representation ?? "cartoon";
    if (atoms <= 0 || ownedAtoms <= 0 || ownedAtoms >= atoms || toggles <= 0) {
        throw new Error("Invalid exclusive ownership profile options.");
    }

    const canvas3d = profiled.plugin.canvas3d as { pause(value: boolean): void } | undefined;
    if (canvas3d) canvas3d.pause(options.paused);

    const owned = atomRange(0, ownedAtoms);
    const fullWhole = atomRange(0, atoms);
    const complementWhole = atomRange(ownedAtoms, atoms);

    await profiled.handleMessage({ op: "hide_whole", target: "whole" });
    await profiled.handleMessage({ op: "create_region", tag: "__exclusive_owned_region__", atom_indices: owned });
    await profiled.handleMessage({
        op: "set_region_representation",
        tag: "__exclusive_owned_region__",
        representation: "ball-and-stick",
    });

    let currentWhole = await buildExclusiveWhole(profiled, fullWhole, representation);
    const profiles: ExclusiveOwnershipToggleProfile[] = [];

    for (let index = 0; index < toggles; index++) {
        const regionVisible = index % 2 === 0;
        const wholeAtoms = regionVisible ? complementWhole : fullWhole;
        const totalStarted = performance.now();

        const regionToggleStarted = performance.now();
        await profiled.handleMessage({
            op: regionVisible ? "show_region" : "hide_region",
            tag: "__exclusive_owned_region__",
        });
        const regionToggleMs = performance.now() - regionToggleStarted;

        const removeMs = await removeStateObject(profiled.plugin, currentWhole.componentRef);
        currentWhole = await buildExclusiveWhole(profiled, wholeAtoms, representation);
        profiles.push({
            index,
            regionVisible,
            wholeAtoms: wholeAtoms.length,
            regionToggleMs,
            removeMs,
            ...currentWhole.profile,
            totalMs: performance.now() - totalStarted,
        });
    }

    await removeStateObject(profiled.plugin, currentWhole.componentRef);
    return profiles;
}

export async function profileExclusiveOwnershipMask(
    controller: MolSysViewerController,
    options: ExclusiveOwnershipProfileOptions,
): Promise<{ componentProbe: ExclusiveOwnershipComponentProbe; invariantProbe: ExclusiveOwnershipInvariantProbe | null; toggles: ExclusiveOwnershipMaskToggleProfile[] }> {
    const profiled = controller as ProfileController;
    const atoms = Math.trunc(options.atoms);
    const ownedAtoms = Math.trunc(options.ownedAtoms);
    const toggles = Math.trunc(options.toggles);
    if (atoms <= 0 || ownedAtoms <= 0 || ownedAtoms >= atoms || toggles <= 0) {
        throw new Error("Invalid exclusive ownership mask profile options.");
    }

    const structure = profiled.getStructureData();
    if (!structure) throw new Error("Exclusive ownership mask profile requires a loaded structure.");
    const canvas3d = profiled.plugin.canvas3d as { pause(value: boolean): void } | undefined;
    if (canvas3d) canvas3d.pause(options.paused);

    const wholeComponentsBeforeRegion = getWholeComponents(profiled);
    const refsBeforeRegion = componentRefs(wholeComponentsBeforeRegion);
    const owned = atomRange(0, ownedAtoms);

    await profiled.handleMessage({ op: "create_region", tag: "__exclusive_mask_region__", atom_indices: owned });
    await profiled.handleMessage({
        op: "set_region_representation",
        tag: "__exclusive_mask_region__",
        representation: "ball-and-stick",
    });

    const wholeComponentsAfterRegion = getWholeComponents(profiled);
    const refsAfterRegion = componentRefs(wholeComponentsAfterRegion);
    const regionComponentRef = getRegionComponentRef(profiled, "__exclusive_mask_region__");
    const componentProbe = {
        wholeComponentRefsBeforeRegion: refsBeforeRegion,
        wholeComponentRefsAfterRegion: refsAfterRegion,
        targetWholeComponentRefs: refsBeforeRegion,
        regionComponentRef,
        regionIncludedInGetComponents: regionComponentRef !== null && refsAfterRegion.includes(regionComponentRef),
    };

    const profiles: ExclusiveOwnershipMaskToggleProfile[] = [];
    const wholeComponents = wholeComponentsBeforeRegion;
    if (wholeComponents.length === 0) throw new Error("Exclusive ownership mask profile found no whole components.");
    const regionComponents = wholeComponentsAfterRegion.filter((component) => {
        const [ref] = componentRefs([component]);
        return regionComponentRef !== null && ref === regionComponentRef;
    });
    let invariantProbe: ExclusiveOwnershipInvariantProbe | null = null;

    for (let index = 0; index < toggles; index++) {
        const regionVisible = index % 2 === 0;
        const totalStarted = performance.now();

        const regionToggleMs = await setRegionVisibility(profiled, "__exclusive_mask_region__", regionVisible);

        const clearStarted = performance.now();
        await clearStructureTransparency(profiled.plugin, wholeComponents);
        const clearTransparencyMs = performance.now() - clearStarted;

        let buildSelectionMs = 0;
        let lociMs = 0;
        let applyTransparencyMs = 0;
        if (regionVisible) {
            const selectionResult = buildHiddenSelection(structure, owned);
            buildSelectionMs = selectionResult.buildSelectionMs;
            const selection = selectionResult.selection;
            if (!selection || StructureSelection.isEmpty(selection)) {
                throw new Error("Exclusive ownership mask profile produced an empty hidden selection.");
            }
            const lociStarted = performance.now();
            const loci = StructureSelection.toLociWithSourceUnits(selection);
            lociMs = performance.now() - lociStarted;

            const applyStarted = performance.now();
            await setStructureTransparency(profiled.plugin, wholeComponents, 1, async () => loci);
            applyTransparencyMs = performance.now() - applyStarted;

            const probe = probeExclusiveOwnershipInvariant(
                profiled,
                wholeComponents,
                regionComponents,
                regionComponentRef,
                ownedAtoms,
            );
            if (!probe.wholeOwnedAtomsTransparent || !probe.regionOwnedAtomsOpaque || !probe.wholeUnownedAtomsOpaque) {
                throw new Error(`Exclusive ownership mask invariant failed: ${JSON.stringify(probe)}`);
            }
            if (invariantProbe === null) invariantProbe = probe;
        }

        profiles.push({
            index,
            regionVisible,
            maskedAtoms: regionVisible ? owned.length : 0,
            regionToggleMs,
            clearTransparencyMs,
            buildSelectionMs,
            lociMs,
            applyTransparencyMs,
            totalMs: performance.now() - totalStarted,
        });
    }

    await clearStructureTransparency(profiled.plugin, wholeComponents);
    await setRegionVisibility(profiled, "__exclusive_mask_region__", false);
    return { componentProbe, invariantProbe, toggles: profiles };
}

export async function profileRegionVisibilityControl(
    controller: MolSysViewerController,
    options: ExclusiveOwnershipProfileOptions,
): Promise<ExclusiveOwnershipMaskToggleProfile[]> {
    const profiled = controller as ProfileController;
    const atoms = Math.trunc(options.atoms);
    const ownedAtoms = Math.trunc(options.ownedAtoms);
    const toggles = Math.trunc(options.toggles);
    if (atoms <= 0 || ownedAtoms <= 0 || ownedAtoms >= atoms || toggles <= 0) {
        throw new Error("Invalid region visibility control profile options.");
    }
    const canvas3d = profiled.plugin.canvas3d as { pause(value: boolean): void } | undefined;
    if (canvas3d) canvas3d.pause(options.paused);
    const owned = atomRange(0, ownedAtoms);
    await profiled.handleMessage({ op: "create_region", tag: "__visibility_control_region__", atom_indices: owned });
    await profiled.handleMessage({
        op: "set_region_representation",
        tag: "__visibility_control_region__",
        representation: "ball-and-stick",
    });
    const profiles: ExclusiveOwnershipMaskToggleProfile[] = [];
    for (let index = 0; index < toggles; index++) {
        const regionVisible = index % 2 === 0;
        const totalStarted = performance.now();
        const regionToggleMs = await setRegionVisibility(profiled, "__visibility_control_region__", regionVisible);
        profiles.push({
            index,
            regionVisible,
            maskedAtoms: 0,
            regionToggleMs,
            clearTransparencyMs: 0,
            buildSelectionMs: 0,
            lociMs: 0,
            applyTransparencyMs: 0,
            totalMs: performance.now() - totalStarted,
        });
    }
    await setRegionVisibility(profiled, "__visibility_control_region__", false);
    return profiles;
}

export async function probeExclusiveOwnershipPicking(
    controller: MolSysViewerController,
    options: { atoms: number; ownedAtoms: number; cases?: PickingProbeCaseName[]; cleanup?: boolean },
): Promise<{ cases: PickingProbeCase[]; pickabilityNotes: string[] }> {
    const profiled = controller as ProfileController;
    const atoms = Math.trunc(options.atoms);
    const ownedAtoms = Math.trunc(options.ownedAtoms);
    if (atoms <= 2 || ownedAtoms <= 0 || ownedAtoms >= atoms) {
        throw new Error("Invalid exclusive ownership picking probe options.");
    }
    const structure = profiled.getStructureData();
    if (!structure) throw new Error("Exclusive ownership picking probe requires a loaded structure.");

    const owned = atomRange(0, ownedAtoms);
    await profiled.handleMessage({ op: "hide_whole", target: "whole" });
    const explicitWhole = await buildExclusiveWhole(profiled, atomRange(0, atoms), "cartoon");
    const explicitWholeComponent = findComponentByRef(profiled, explicitWhole.componentRef);
    if (!explicitWholeComponent) throw new Error("Exclusive ownership picking probe failed to create explicit whole component.");
    const wholeComponentsBeforeRegion = [explicitWholeComponent];
    const refsBeforeRegion = componentRefs(wholeComponentsBeforeRegion);
    await profiled.handleMessage({ op: "create_region", tag: "__exclusive_pick_region__", atom_indices: owned });
    await profiled.handleMessage({
        op: "set_region_representation",
        tag: "__exclusive_pick_region__",
        representation: "ball-and-stick",
    });
    const regionComponentRef = getRegionComponentRef(profiled, "__exclusive_pick_region__");
    const wholeComponentsAfterRegion = getWholeComponents(profiled);
    const regionComponents = wholeComponentsAfterRegion.filter((component) => {
        const [ref] = componentRefs([component]);
        return regionComponentRef !== null && ref === regionComponentRef;
    });
    if (regionComponents.length === 0) throw new Error("Exclusive ownership picking probe could not find the region component.");
    const canvas3d = profiled.plugin.canvas3d;
    if (!canvas3d) throw new Error("Exclusive ownership picking probe requires Canvas3D.");

    async function runCase(name: PickingProbeCaseName, atomIndex: number, regionVisible: boolean): Promise<PickingProbeCase> {
        await setRegionVisibility(profiled, "__exclusive_pick_region__", regionVisible);
        await clearStructureTransparency(profiled.plugin, wholeComponentsBeforeRegion);
        const selectionResult = buildHiddenSelection(structure, owned);
        if (!selectionResult.selection || StructureSelection.isEmpty(selectionResult.selection)) {
            throw new Error("Exclusive ownership picking probe produced an empty hidden selection.");
        }
        const loci = StructureSelection.toLociWithSourceUnits(selectionResult.selection);
        await setStructureTransparency(profiled.plugin, wholeComponentsBeforeRegion, 1, async () => loci);
        const invariantProbe = probeExclusiveOwnershipInvariant(
            profiled,
            wholeComponentsBeforeRegion,
            regionComponents,
            regionComponentRef,
            ownedAtoms,
        );
        if (!invariantProbe.wholeOwnedAtomsTransparent || !invariantProbe.regionOwnedAtomsOpaque || !invariantProbe.wholeUnownedAtomsOpaque) {
            throw new Error(`Exclusive ownership picking invariant failed: ${JSON.stringify(invariantProbe)}`);
        }
        const focusLoci = atomIndicesToLoci(structure, [atomIndex]);
        if (!focusLoci) throw new Error(`Could not focus atom ${atomIndex}.`);
        profiled.plugin.managers.camera.focusLoci(focusLoci, { durationMs: 0, extraRadius: 1, minRadius: 1 });
        canvas3d.commit(true);
        canvas3d.requestDraw();
        await new Promise((resolve) => setTimeout(resolve, 120));
        const picked = identifyAtBestPoint(profiled, atomIndex, refsBeforeRegion, regionComponentRef);
        return {
            case: name,
            atomIndex,
            regionVisible,
            picked: picked.picked,
            source: picked.source,
            representationRef: picked.representationRef,
            componentRef: picked.componentRef,
            atomIndices: picked.atomIndices,
            pickPoint: picked.pickPoint,
            invariantProbe,
        };
    }

    const requestedCases = options.cases ?? [
        "owned-region-visible",
        "unowned-region-visible",
        "owned-region-hidden",
    ];
    const cases: PickingProbeCase[] = [];
    for (const caseName of requestedCases) {
        if (caseName === "owned-region-visible") {
            cases.push(await runCase("owned-region-visible", Math.min(1, ownedAtoms - 1), true));
        } else if (caseName === "unowned-region-visible") {
            cases.push(await runCase("unowned-region-visible", ownedAtoms, true));
        } else if (caseName === "owned-region-hidden") {
            cases.push(await runCase("owned-region-hidden", Math.min(1, ownedAtoms - 1), false));
        }
    }
    if (options.cleanup !== false) {
        await clearStructureTransparency(profiled.plugin, wholeComponentsBeforeRegion);
        await setRegionVisibility(profiled, "__exclusive_pick_region__", false);
        await removeStateObject(profiled.plugin, explicitWhole.componentRef);
    }
    return {
        cases,
        pickabilityNotes: [
            "Mol* exposes representation-level pickable state, not a per-loci pick mask equivalent to Transparency/Overpaint/Clipping.",
            "The pick shader discards fragments whose effective alpha is below the picking threshold, so full transparency can remove fragments from the pick pass.",
        ],
    };
}

export async function probeGlobalRepresentationOwnershipMask(
    controller: MolSysViewerController,
    options: { atoms: number; ownedAtoms: number; globalMessage: Record<string, unknown> },
): Promise<GlobalRepresentationOwnershipMaskProbe> {
    const profiled = controller as ProfileController;
    const atoms = Math.trunc(options.atoms);
    const ownedAtoms = Math.trunc(options.ownedAtoms);
    if (atoms <= 2 || ownedAtoms <= 0 || ownedAtoms >= atoms) {
        throw new Error("Invalid global representation ownership mask probe options.");
    }
    const owned = atomRange(0, ownedAtoms);
    await profiled.handleMessage({ op: "create_region", tag: "__global_mask_region__", atom_indices: owned });
    await profiled.handleMessage({
        op: "set_region_representation",
        tag: "__global_mask_region__",
        representation: "ball-and-stick",
    });
    await profiled.handleMessage({
        op: "set_whole_representation",
        ...options.globalMessage,
    } as any);

    const globalRepresentationRefs = Array.from(((profiled.state as any).globalReprs ?? []) as Iterable<string>)
        .filter((ref): ref is string => typeof ref === "string");
    const expectedAtomIndices = atomRange(0, ownedAtoms);
    const wholeTransparencyRecords = transparencyRecordsForRepresentationRefs(
        profiled.plugin,
        globalRepresentationRefs,
        expectedAtomIndices,
    );
    const regionComponentRef = getRegionComponentRef(profiled, "__global_mask_region__");
    const wholeComponents = getWholeComponents(profiled);
    const wholeComponentRepresentationCount = wholeComponents.reduce(
        (total, component) => total + (Array.isArray(component.representations) ? component.representations.length : 0),
        0,
    );
    const regionComponents = wholeComponents.filter((component) => {
        const [ref] = componentRefs([component]);
        return regionComponentRef !== null && ref === regionComponentRef;
    });
    const regionTransparencyRecords = transparencyRecords(profiled.plugin, regionComponents, expectedAtomIndices);
    return {
        globalRepresentationRefs,
        wholeComponentRepresentationCount,
        wholeTransparencyRecords,
        regionTransparencyRecords,
        expectedMaskedAtoms: ownedAtoms,
        wholeOwnedAtomsTransparent: sumRecordAtoms(wholeTransparencyRecords) === ownedAtoms
            && recordsAreFullyTransparent(wholeTransparencyRecords)
            && wholeTransparencyRecords.every((record) => record.atomSetMatchesExpected),
        regionOwnedAtomsOpaque: sumRecordAtoms(regionTransparencyRecords) === 0 && regionTransparencyRecords.length === 0,
    };
}

export async function probePerAtomColorDecorator(
    controller: MolSysViewerController,
    options: { coloredAtom: number; uncoloredAtom: number; color: number },
): Promise<PerAtomColorDecoratorProbe> {
    const profiled = controller as ProfileController;
    const structure = profiled.getStructureData();
    if (!structure) throw new Error("Per-atom color decorator probe requires a loaded structure.");

    await profiled.handleMessage({
        op: "set_whole_representation",
        representation: "ball-and-stick",
        params: { color_scheme: "element_cpk" },
    } as any);
    await profiled.handleMessage({
        op: "set_atom_colors",
        atom_indices: [options.coloredAtom],
        colors: [options.color],
        replace: true,
    });

    const globalRepresentationRefs = Array.from(((profiled.state as any).globalReprs ?? []) as Iterable<string>)
        .filter((ref): ref is string => typeof ref === "string");
    const representationRef = globalRepresentationRefs[0];
    if (!representationRef) throw new Error("Per-atom color decorator probe found no global representation ref.");
    const cell = profiled.plugin.state.data.cells.get(representationRef);
    const colorTheme = cell?.transform?.params?.colorTheme;
    const base = colorTheme?.params?.base;
    const coloredLocation = atomLocation(structure, options.coloredAtom);
    const uncoloredLocation = atomLocation(structure, options.uncoloredAtom);
    if (!coloredLocation || !uncoloredLocation) throw new Error("Per-atom color decorator probe could not build atom locations.");
    const theme = perAtomColors(profiled.plugin).provider.factory(
        { structure } as any,
        { base: base ?? { name: "element-symbol", params: {} } } as any,
    );
    const coloredAtomColor = Number(theme.color(coloredLocation, false));
    const uncoloredAtomColor = Number(theme.color(uncoloredLocation, false));
    return {
        representationRef,
        themeName: colorTheme?.name ?? null,
        baseThemeName: base?.name ?? null,
        coloredAtomColor,
        uncoloredAtomColor,
        coloredAtomUsesLayer: coloredAtomColor === options.color,
        uncoloredAtomFallsThrough: uncoloredAtomColor !== 0xaaaaaa && uncoloredAtomColor !== options.color,
    };
}

export async function probeRegionOrderOwnership(
    controller: MolSysViewerController,
): Promise<{ cases: RegionOrderOwnershipCase[] }> {
    const profiled = controller as ProfileController;
    const structure = profiled.getStructureData();
    if (!structure) throw new Error("Region order ownership probe requires a loaded structure.");

    async function createRegion(tag: string, atomIndices: number[], order: number, alpha = 1) {
        await profiled.handleMessage({ op: "create_region", tag, atom_indices: atomIndices, order });
        await profiled.handleMessage({
            op: "set_region_representation",
            tag,
            order,
            representation: "ball-and-stick",
            params: { alpha },
        });
    }

    function regionComponents(tag: string) {
        const ref = getRegionComponentRef(profiled, tag);
        if (!ref) throw new Error(`Region order ownership probe could not find region component ${tag}.`);
        return getWholeComponents(profiled).filter((component) => {
            const [componentRef] = componentRefs([component]);
            return componentRef === ref;
        });
    }

    function recordCase(name: string, lowerTag: string, upperTag: string, expectedAtoms: number[]): RegionOrderOwnershipCase {
        const lowerRecords = transparencyRecords(profiled.plugin, regionComponents(lowerTag), expectedAtoms);
        const upperRecords = transparencyRecords(profiled.plugin, regionComponents(upperTag), expectedAtoms);
        return {
            case: name,
            lowerTag,
            upperTag,
            lowerMaskedAtoms: sumRecordAtoms(lowerRecords),
            upperMaskedAtoms: sumRecordAtoms(upperRecords),
            lowerRecords,
            upperRecords,
        };
    }

    await createRegion("__order_a__", [0, 1], 1);
    await createRegion("__order_b__", [1, 2], 2);
    const initial = recordCase("higher-order-region-masks-lower-overlap", "__order_a__", "__order_b__", [1]);

    await profiled.handleMessage({ op: "set_region_order", tag: "__order_a__", order: 3 });
    const raised = recordCase("raise-to-front-inverts-region-owner", "__order_b__", "__order_a__", [1]);

    await profiled.handleMessage({
        op: "set_region_representation",
        tag: "__order_b__",
        order: 4,
        representation: "ball-and-stick",
        params: { alpha: 0.95 },
    });
    const translucent = recordCase("translucent-higher-region-does-not-mask-lower", "__order_a__", "__order_b__", [1]);

    await profiled.handleMessage({
        op: "set_region_representation",
        tag: "__order_b__",
        order: 5,
        representation: "ball-and-stick",
        params: { alpha: 1 },
    });
    const composed = recordCase("region-ownership-composes", "__order_a__", "__order_b__", [0, 1]);

    return { cases: [initial, raised, translucent, composed] };
}

if (typeof window !== "undefined") {
    (window as any).Harness = {
        createController,
        inspectNativeModelCell,
        probeNativePickingReadiness,
        createHoverSurface,
        probeNativeAnimationVariants,
        probeNativeClipCommit,
        probeNativeProgramOwnership,
        inspectSourceAtomCorrespondence,
        profileExclusiveOwnership,
        profileExclusiveOwnershipMask,
        profileRegionVisibilityControl,
        probeExclusiveOwnershipPicking,
        probeGlobalRepresentationOwnershipMask,
        probePerAtomColorDecorator,
        probeRegionOrderOwnership,
        inspectScene,
        inspectSceneTransparency,
        inspectMolstarRepresentationCells,
        inspectWholeRepresentationCells,
        probeAtomColors,
        inspectTaggedRefs,
        inspectMeasurementGeometry,
        inspectAnnotationPresentation,
        inspectAnnotationImage,
        inspectMovingCaptureDraw,
        loadArrayNativeFixture,
        ArrayNativeStreamReceiver,
        probePopupChannel,
        probePopupReconstruction,
        probeStructureDataRelay,
        probeWidgetSeam,
        probePanelHierarchyRefreshAtWidgetSeam,
        profileRepresentativeArrayNativeLoad,
        profileTrajectoryWindow,
        RemoteInputAdapter,
    };
}

/**
 * D4: the host relays an endpoint-addressed structure-data message to exactly
 * one popup, with its binary buffers intact across the real postMessage seam.
 *
 * The receiver itself is covered by the array-native E2E; what is unverified
 * here is the relay: that buffers survive structured clone byte for byte, that
 * only the addressed endpoint receives them, and that the popup's
 * acknowledgement travels back through the host.
 */
export async function probeStructureDataRelay(): Promise<{
    canvasReceived: number;
    panelReceived: number;
    bytesMatch: boolean;
    chunkId: number;
    ackAction: string;
    cancelReceived: number;
    cancelGeneration: number;
    cancelReason: string;
}> {
    const popupModule = `
        export function bootPopup() {
            const channel = window.molsysviewer_popup_channel;
            const targetOrigin = window.location.origin && window.location.origin !== "null"
                ? window.location.origin : "*";
            let messageCounter = 0;
            const send = (action, payload) => window.opener.postMessage({
                channel,
                envelope: {
                    protocolVersion: 1,
                    viewerId: channel.viewerId,
                    sessionId: channel.sessionId,
                    endpointId: channel.popupEndpointId,
                    targetEndpointId: channel.hostEndpointId,
                    messageId: channel.popupEndpointId + ":" + (++messageCounter),
                    direction: "event",
                    action,
                    payload,
                },
            }, targetOrigin);
            window.addEventListener("message", event => {
                const message = event.data;
                if (
                    event.source !== window.opener ||
                    !message ||
                    message.channel?.token !== channel.token ||
                    message.envelope?.endpointId !== channel.authorityEndpointId
                ) return;
                if (message.envelope.action !== "molsysviewer-structure-data") return;
                const payload = message.envelope.payload;
                if (payload.message.op === "structure_data_cancel") {
                    send("molsysviewer-structure-data-ack", {
                        event: "relay_probe_cancel",
                        mode: channel.mode,
                        generation: payload.message.generation,
                        reason: payload.message.reason,
                    });
                    return;
                }
                // Report what actually crossed the seam: the chunk identity and
                // the bytes, so a corrupted or empty relay cannot pass.
                const view = payload.buffers[0];
                const bytes = new Uint8Array(
                    view.buffer ?? view, view.byteOffset ?? 0, view.byteLength,
                );
                send("molsysviewer-structure-data-ack", {
                    event: "relay_probe",
                    mode: channel.mode,
                    chunk_id: payload.message.chunk_id,
                    bytes: Array.from(bytes),
                });
            });
            send("molsysviewer-pop-ready", null);
        }
    `;
    const moduleUrl = `data:text/javascript;charset=utf-8,${encodeURIComponent(popupModule)}`;
    const manager = new PopupHostManager({
        moduleUrl,
        viewerId: "e2e-relay-view",
        sessionId: "e2e-relay-session",
    });

    // A distinctive payload: if the relay drops or corrupts bytes, this fails.
    const source = new Uint8Array([1, 2, 3, 250, 251, 252]);

    return new Promise((resolve, reject) => {
        const counts = { canvas: 0, panel: 0, cancel: 0 };
        let chunkReport: any = null;
        const timeout = window.setTimeout(() => {
            cleanup();
            reject(new Error("Timed out waiting for the relayed structure-data ack"));
        }, 8000);
        const cleanup = () => {
            window.clearTimeout(timeout);
            window.removeEventListener("message", onMessage);
            manager.close("canvas");
            manager.close("panel");
        };
        const onMessage = (event: MessageEvent) => {
            const message = manager.receive(event);
            if (!message) return;
            if (message.type === "molsysviewer-pop-ready") {
                manager.isReady = true;
                const canvasEndpoint = manager.popupEndpointId("canvas");
                // Exactly what Python emits for a popup-addressed chunk.
                const relayed = {
                    op: "structure_data_chunk",
                    protocol_version: 1,
                    viewer_id: "e2e-relay-view",
                    session_id: "e2e-relay-session",
                    stream_id: "structures:main",
                    generation: 1,
                    chunk_id: 4,
                    structure_start: 0,
                    structure_count: 1,
                    target_endpoint_id: canvasEndpoint,
                    structural_arrays: [],
                };
                const view = new DataView(source.buffer, source.byteOffset, source.byteLength);
                counts.canvas += manager.sendTo("canvas", "molsysviewer-structure-data", {
                    message: relayed,
                    buffers: [view],
                }) ? 1 : 0;
                // No panel popup is open, so a panel-addressed relay must not land.
                counts.panel += manager.sendTo("panel", "molsysviewer-structure-data", {
                    message: relayed,
                    buffers: [view],
                }) ? 1 : 0;
                return;
            }
            if (message.type === "molsysviewer-structure-data-ack") {
                const data: any = message.data;
                if (data.event === "relay_probe") {
                    chunkReport = data;
                    const canvasEndpoint = manager.popupEndpointId("canvas");
                    counts.cancel += manager.sendTo("canvas", "molsysviewer-structure-data", {
                        message: {
                            op: "structure_data_cancel",
                            viewer_id: "e2e-relay-view",
                            session_id: "e2e-relay-session",
                            stream_id: "structures:main",
                            generation: 1,
                            reason: "fallback-to-json",
                            target_endpoint_id: canvasEndpoint,
                        },
                        buffers: [],
                    }) ? 1 : 0;
                    return;
                }
                cleanup();
                resolve({
                    canvasReceived: counts.canvas,
                    panelReceived: counts.panel,
                    bytesMatch: Array.isArray(chunkReport?.bytes)
                        && chunkReport.bytes.length === source.length
                        && chunkReport.bytes.every((b: number, i: number) => b === source[i]),
                    chunkId: chunkReport?.chunk_id,
                    ackAction: message.type,
                    cancelReceived: counts.cancel,
                    cancelGeneration: data.generation,
                    cancelReason: data.reason,
                });
            }
        };
        window.addEventListener("message", onMessage);
        void manager.open("canvas").catch(error => {
            cleanup();
            reject(error);
        });
    });
}

/**
 * The AnyWidget seam, exercised in a real browser.
 *
 * R1's unit tests mirror the seam's decision logic; this drives the actual
 * `render({model, el})` entry point with a fake AnyWidget model and checks the
 * live `msg:custom` path: that `ready` leaves raw with its capabilities, that an
 * enveloped projection is unwrapped and applied, that a projection for another
 * session never lands, and that an outbound event is enveloped.
 */
export async function probeWidgetSeam(): Promise<{
    readyRaw: boolean;
    readyAdvertisesBinary: boolean;
    outboundEnveloped: boolean;
    projectionApplied: boolean;
    foreignSessionApplied: boolean;
    foreignSessionRejectedObservably: boolean;
    cameraDiagnosticEnveloped: boolean;
    cameraDiagnosticPayload: Record<string, unknown> | null;
    hoverSuppressedByDefault: boolean;
    hoverForwardedAfterEnable: boolean;
}> {
    const viewerId = "e2e-seam-view";
    const sessionId = "e2e-seam-session";
    const traits: Record<string, unknown> = {
        runtime_viewer_id: viewerId,
        runtime_session_id: sessionId,
        initial_messages: [],
        enable_popout: false,
        debug_js: false,
        show_controls: false,
        autohide_controls: true,
        controls_mode: "compact",
        panel_mode_style: "drawer",
        viewer_mode: "standard",
        controls_position: ["top", "right"],
        addon_states: {},
    };
    const sent: any[] = [];
    let customHandler: ((msg: any, buffers?: DataView[]) => void) | null = null;
    const model = {
        get: (key: string) => traits[key],
        set: () => {},
        save_changes: () => {},
        send: (msg: any) => sent.push(msg),
        on: (event: string, cb: any) => {
            if (event === "msg:custom") customHandler = cb;
        },
        off: () => {},
    };

    const el = document.createElement("div");
    Object.assign(el.style, { width: "640px", height: "480px" });
    document.body.appendChild(el);

    // Record what actually reaches the controller. Detecting the effect through
    // the DOM was tried first and made the test pass vacuously: nothing was
    // applied either way, so "a foreign session is not applied" held for the
    // wrong reason.
    const delivered: string[] = [];
    let liveController: any = null;
    const controllerProto = MolSysViewerController.prototype as any;
    const originalHandle = controllerProto.handleMessage;
    controllerProto.handleMessage = function (msg: any, ...rest: any[]) {
        liveController = this;
        if (msg?.op) delivered.push(String(msg.op));
        return originalHandle.call(this, msg, ...rest);
    };

    const widget = (await import("../../src/index")).default;
    widget.render({ model, el });

    // `ready` is emitted once the runtime finished booting.
    const deadline = Date.now() + 20000;
    while (Date.now() < deadline && !sent.some(m => m?.event === "ready" || m?.payload?.event === "ready")) {
        await new Promise(resolve => setTimeout(resolve, 100));
    }
    const readyMessage = sent.find(m => m?.event === "ready" || m?.payload?.event === "ready");
    const readyRaw = !!readyMessage && readyMessage.event === "ready" && !("protocolVersion" in readyMessage);
    const readyAdvertisesBinary =
        Array.isArray(readyMessage?.capabilities?.binary_structure_data)
        && readyMessage.capabilities.binary_structure_data.includes(1);

    // Drag the widget's bottom edge. A browser-window resize alone does not
    // change the widget height or produce a widget_resize event.
    sent.length = 0;
    const rect = el.getBoundingClientRect();
    const edge = { bubbles: true, clientX: rect.left + rect.width / 2, clientY: rect.bottom - 4 };
    const handle = document.elementFromPoint(edge.clientX, edge.clientY);
    if (!handle || !el.contains(handle)) throw new Error("Widget resize handle is outside the host");
    const expectedHeight = el.clientHeight + 24;
    handle.dispatchEvent(new PointerEvent("pointerdown", edge));
    window.dispatchEvent(new PointerEvent("pointermove", { ...edge, clientY: edge.clientY + 24 }));
    window.dispatchEvent(new PointerEvent("pointerup", edge));
    const resizeMessages = sent.filter(m => m?.action === "widget_resize" || m?.event === "widget_resize");
    const [resize] = resizeMessages;
    const outboundEnveloped = resizeMessages.length === 1 && el.clientHeight === expectedHeight
        && resize.protocolVersion === 1 && resize.direction === "event"
        && resize.viewerId === viewerId && resize.sessionId === sessionId
        && resize.payload?.event === "widget_resize"
        && resize.payload.height === expectedHeight && resize.payload.width === el.clientWidth;

    const projection = (overrides: Record<string, unknown> = {}) => ({
        protocolVersion: 1,
        viewerId,
        sessionId,
        endpointId: `python:${viewerId}`,
        targetEndpointId: `widget-host:${sessionId}`,
        messageId: "py-seam-1",
        direction: "projection",
        action: "set_legend",
        payload: { op: "set_legend", visible: true, title: "seam-probe" },
        ...overrides,
    });

    delivered.length = 0;
    customHandler?.(projection());
    await new Promise(resolve => setTimeout(resolve, 600));
    const projectionApplied = delivered.includes("set_legend");

    // Same projection, wrong session: must never reach the controller.
    delivered.length = 0;
    customHandler?.(projection({ sessionId: "someone-elses-session" }));
    await new Promise(resolve => setTimeout(resolve, 600));
    const foreignSessionApplied = delivered.includes("set_legend");
    const foreignSessionRejectedObservably = sent.some(
        m => m?.action === "runtime_contract_rejected"
            && m?.direction === "error"
            && m?.payload?.reason === "session-mismatch",
    );

    sent.length = 0;
    liveController?.notify?.({
        event: "camera_stranded_inside_scene",
        distance: 2,
        scene_radius: 10,
        after: "representation-change",
    });
    const cameraEnvelope = sent.find(
        m => m?.action === "camera_stranded_inside_scene" && m?.direction === "error",
    );
    const cameraDiagnosticEnveloped = !!cameraEnvelope;
    const cameraDiagnosticPayload = cameraEnvelope?.payload ?? null;

    sent.length = 0;
    liveController?.emitDebouncedHover?.({
        event: "interaction_hover",
        kind: "structure",
        atom_indices: [1],
    });
    await new Promise(resolve => setTimeout(resolve, 100));
    const hoverSuppressedByDefault = !sent.some(m => m?.action === "interaction_hover");

    customHandler?.(projection({
        messageId: "py-seam-hover-enable",
        action: "set_hover_telemetry",
        payload: { op: "set_hover_telemetry", enabled: true },
    }));
    await new Promise(resolve => setTimeout(resolve, 100));
    sent.length = 0;
    liveController?.emitDebouncedHover?.({
        event: "interaction_hover",
        kind: "structure",
        atom_indices: [1],
    });
    await new Promise(resolve => setTimeout(resolve, 100));
    const hoverForwardedAfterEnable = sent.filter(
        m => m?.action === "interaction_hover" && m?.direction === "event",
    ).length === 1;

    controllerProto.handleMessage = originalHandle;

    return {
        readyRaw,
        readyAdvertisesBinary,
        outboundEnveloped,
        projectionApplied,
        foreignSessionApplied,
        foreignSessionRejectedObservably,
        cameraDiagnosticEnveloped,
        cameraDiagnosticPayload,
        hoverSuppressedByDefault,
        hoverForwardedAfterEnable,
    };
}

/** Drive the live AnyWidget enqueue path and capture its panel hierarchy relay. */
export async function probePanelHierarchyRefreshAtWidgetSeam(): Promise<string[]> {
    const viewerId = "e2e-panel-hierarchy-view";
    const sessionId = "e2e-panel-hierarchy-session";
    const traits: Record<string, unknown> = {
        runtime_viewer_id: viewerId,
        runtime_session_id: sessionId,
        initial_messages: [],
        enable_popout: false,
        debug_js: false,
        show_controls: false,
        autohide_controls: true,
        controls_mode: "compact",
        panel_mode_style: "drawer",
        viewer_mode: "standard",
        controls_position: ["top", "right"],
        addon_states: {},
    };
    let customHandler: ((msg: any, buffers?: DataView[]) => void) | null = null;
    const model = {
        get: (key: string) => traits[key],
        set: () => {},
        save_changes: () => {},
        send: () => {},
        on: (event: string, cb: any) => {
            if (event === "msg:custom") customHandler = cb;
        },
        off: () => {},
    };
    const relays: string[] = [];
    const popupProto = PopupHostManager.prototype as any;
    const panelOpen = Object.getOwnPropertyDescriptor(popupProto, "isPanelOpen");
    const sendTo = popupProto.sendTo;
    Object.defineProperty(popupProto, "isPanelOpen", { configurable: true, get: () => true });
    popupProto.sendTo = function (mode: string, type: string, data: any) {
        if (mode === "panel" && type === "molsysviewer-sync-hierarchy") {
            relays.push(JSON.stringify(data?.items ?? []));
        }
        return true;
    };

    const el = document.createElement("div");
    Object.assign(el.style, { width: "640px", height: "480px" });
    document.body.appendChild(el);

    try {
        const widget = (await import("../../src/index")).default;
        widget.render({ model, el });
        const handlerDeadline = Date.now() + 20000;
        while (Date.now() < handlerDeadline && customHandler === null) {
            await new Promise(resolve => setTimeout(resolve, 50));
        }
        if (!customHandler) throw new Error("the widget did not install its custom-message handler");

        const payload = (names: [string, string]) => ({
            atoms: {
                atom_id: [1, 2, 3, 4], atom_name: ["N", "CA", "N", "CA"],
                element_symbol: ["N", "C", "N", "C"], residue_id: [1, 1, 2, 2],
                residue_name: [names[0], names[0], names[1], names[1]],
                chain_id: ["A", "A", "A", "A"], entity_id: ["1", "1", "1", "1"],
                molecule_id: [0, 0, 1, 1], molecule_name: names.flatMap(name => [name, name]),
                component_id: [0, 0, 1, 1], component_name: names.flatMap(name => [name, name]),
            },
            structures: [{ coordinates: [[0, 0, 0], [1, 1, 1], [4, 4, 4], [5, 5, 5]] }],
        });
        const sendLoad = (messageId: string, names: [string, string]) => customHandler!({
            protocolVersion: 1,
            viewerId,
            sessionId,
            endpointId: `python:${viewerId}`,
            targetEndpointId: `widget-host:${sessionId}`,
            messageId,
            direction: "projection",
            action: "load_molsys_payload",
            payload: { op: "load_molsys_payload", payload: payload(names), label: messageId },
        });

        sendLoad("hierarchy-first", ["MET", "ALA"]);
        const firstDeadline = Date.now() + 20000;
        while (Date.now() < firstDeadline && relays.length < 1) {
            await new Promise(resolve => setTimeout(resolve, 100));
        }
        sendLoad("hierarchy-second", ["GLY", "SER"]);
        const secondDeadline = Date.now() + 20000;
        while (Date.now() < secondDeadline && relays.length < 2) {
            await new Promise(resolve => setTimeout(resolve, 100));
        }
        return relays;
    } finally {
        popupProto.sendTo = sendTo;
        if (panelOpen) Object.defineProperty(popupProto, "isPanelOpen", panelOpen);
        el.remove();
    }
}

/**
 * Open a popup through `PopupHostManager.open`, with `window.open` intercepted.
 *
 * The panel pop-out's size is computed by `MolSysViewerController
 * .getPanelPopupSize` and consumed by one line of `popup-host.ts`, and until
 * 2026-08-06 only the computation was covered: a mutation of the consuming line
 * left every suite green while the window reverted to a fixed size. Asserting
 * the number the controller returns proves nothing about the window that opens;
 * the `features` string is the only place where the two meet.
 */
export async function probePopupOpenFeatures(
    controller: MolSysViewerController,
    mode: "canvas" | "panel",
): Promise<{ features: string | undefined; computed: { width: number; height: number } | null }> {
    const originalOpen = window.open;
    let features: string | undefined;

    // A real window would boot a runtime and outlive the probe. This one only has
    // to be enough for `open()` to keep going as far as writing into it.
    const fakeWindow = {
        document: {
            open() {}, write(_html: string) {}, close() {},
            title: "", head: { appendChild() {} }, body: { appendChild() {} },
        },
        closed: false,
        close() {}, focus() {}, addEventListener() {}, removeEventListener() {},
        postMessage() {},
    };

    (window as any).open = (_url?: string, _target?: string, featuresArg?: string) => {
        features = featuresArg;
        return fakeWindow as any;
    };

    const manager = new PopupHostManager({
        source: "export function boot() {}",
        viewerId: "e2e-popup-features",
        sessionId: "e2e-popup-features-session",
    });
    manager.setController(controller);

    try {
        await manager.open(mode);
    } finally {
        (window as any).open = originalOpen;
        try { manager.close(); } catch { /* the fake window has nothing to close */ }
    }

    return {
        features,
        computed: (controller as any).getPanelPopupSize?.() ?? null,
    };
}
export { Task } from "molstar/lib/mol-task";
