import type { Canvas3D } from "molstar/lib/mol-canvas3d/canvas3d";
import { OrderedSet } from "molstar/lib/mol-data/int/ordered-set";
import { Loci } from "molstar/lib/mol-model/loci";
import { Structure, StructureElement, Unit } from "molstar/lib/mol-model/structure";
import { createStructureRepresentationParams } from "molstar/lib/mol-plugin-state/helpers/structure-representation-params";
import type { PluginContext } from "molstar/lib/mol-plugin/context";
import type { Representation } from "molstar/lib/mol-repr/representation";
import { BallAndStickRepresentationProvider } from "molstar/lib/mol-repr/structure/representation/ball-and-stick";
import { Theme } from "molstar/lib/mol-theme/theme";
import { ButtonsType, ModifiersKeys } from "molstar/lib/mol-util/input/input-observer";
import { resolveAtomPick, type PickingLevel } from "./active-selection";

type Residue = StructureElement.Loci;
const OpenDelayMs = 100;
const LeaveDelayMs = 220;

function cartoonResidue(current: Representation.Loci): Residue | undefined {
    const { loci, repr } = current;
    if (repr?.label !== "Cartoon" || !StructureElement.Loci.is(loci) || loci.elements.length !== 1) return;
    const { unit, indices } = loci.elements[0];
    if (!Unit.isAtomic(unit) || OrderedSet.size(indices) < 2) return;
    const residueIndices = unit.model.atomicHierarchy.residueAtomSegments.index;
    const residue = residueIndices[unit.elements[OrderedSet.start(indices)]];
    for (let i = 1; i < OrderedSet.size(indices); i++) {
        if (residueIndices[unit.elements[OrderedSet.getAt(indices, i)]] !== residue) return;
    }
    return loci;
}

/** Local hover feedback. The temporary representation belongs to the canvas, not the scene tree. */
export class CanvasHover {
    private target?: Residue;
    private preview?: { loci: Residue; repr: Representation.Any };
    private timer?: ReturnType<typeof setTimeout>;
    private preparing = false;
    private suspended = 0;
    private disposed = false;
    private readonly clipChanges;
    private readonly mark: Parameters<PluginContext["managers"]["interactivity"]["lociHighlights"]["addProvider"]>[0]
        = (loci, action) => this.plugin.canvas3d?.mark(loci, action);

    constructor(private readonly plugin: PluginContext, private readonly currentStructure: () => Structure | undefined) {
        plugin.managers.interactivity.lociHighlights.addProvider(this.mark);
        this.clipChanges = plugin.managers.structure.component.events.optionsUpdated.subscribe(() => this.clear());
    }

    update({ current, buttons, modifiers }: Canvas3D.HoverEvent, level: PickingLevel, allowPreview: boolean): void {
        if (this.disposed || this.suspended || this.plugin.isBusy) return;
        const highlights = this.plugin.managers.interactivity.lociHighlights;
        const idle = buttons === ButtonsType.Flag.None;
        if (level !== "atom") {
            // Keep Mol*'s normal hover and Shift range behavior outside atom mode.
            if (idle && ModifiersKeys.areNone(modifiers)) highlights.highlightOnly({ loci: current.loci });
            else if (idle && modifiers.shift && ModifiersKeys.size(modifiers) === 1) {
                highlights.highlightOnlyExtend({ loci: current.loci });
            } else highlights.clearHighlights();
            return;
        }

        const atom = idle && resolveAtomPick(current.loci);
        if (atom) highlights.highlightOnly({ loci: atom, repr: current.repr }, false);
        else if (idle && !StructureElement.Loci.is(current.loci) && !Loci.isEmpty(current.loci)) {
            // Preserve hover for managed shapes and labels. A molecular bond
            // is ambiguous at atom granularity and receives no atom highlight.
            if (Structure.isLoci(current.loci) || current.loci.kind === "bond-loci") highlights.clearHighlights();
            else highlights.highlightOnly({ loci: current.loci });
        } else highlights.clearHighlights();

        if (!allowPreview || !idle) { this.clear(); return; }
        if (this.preview && current.repr === this.preview.repr) {
            this.cancelTimer();
            this.target = this.preview.loci;
            return;
        }
        const target = cartoonResidue(current);
        if (!target) {
            if (this.target) {
                this.cancelTimer();
                this.target = undefined;
                if (this.preview) this.timer = setTimeout(() => this.clear(), LeaveDelayMs);
            }
            return;
        }
        if (this.target && StructureElement.Loci.areEqual(this.target, target)) return;
        this.cancelTimer();
        this.target = target;
        if (this.preview && StructureElement.Loci.areEqual(this.preview.loci, target)) return;
        this.timer = setTimeout(() => {
            this.timer = undefined;
            void this.show(target);
        }, OpenDelayMs);
    }

    private async show(target: Residue): Promise<void> {
        if (this.target !== target || this.preparing || this.preview?.loci === target) return;
        const canvas = this.plugin.canvas3d;
        if (!canvas || canvas.webgl.isContextLost || !this.isCurrent(target)) {
            this.target = undefined;
            return;
        }
        this.preparing = true;
        const provider = BallAndStickRepresentationProvider;
        const themes = this.plugin.representation.structure.themes;
        const repr = provider.factory({ webgl: canvas.webgl, ...themes }, provider.getParams);
        try {
            const structure = StructureElement.Loci.toStructure(target);
            const clip = this.plugin.managers.structure.component.state.options.clipObjects;
            const params = createStructureRepresentationParams(this.plugin, structure, {
                type: provider,
                typeParams: { sizeFactor: 0.28, sizeAspectRatio: 0.36, visuals: ["element-sphere", "intra-bond"], clip },
            });
            repr.setTheme(Theme.create(themes, { structure }, params));
            await repr.createOrUpdate(params.type.params, structure).run();
            if (this.target !== target) return;
            if (canvas.webgl.isContextLost || !this.isCurrent(target)) {
                this.target = undefined;
                return;
            }
            const previous = this.preview;
            this.commit(canvas, () => {
                if (previous) canvas.remove(previous.repr);
                canvas.add(repr);
            });
            previous?.repr.destroy();
            this.preview = { loci: target, repr };
        } catch (error) {
            console.warn("[MolSysViewer] Residue preview failed", error);
        } finally {
            if (this.preview?.repr !== repr) repr.destroy();
            this.preparing = false;
            if (this.target && this.target !== target && this.timer === undefined) void this.show(this.target);
        }
    }

    private isCurrent(target: Residue): boolean {
        return !this.disposed && !this.suspended && !this.plugin.isBusy
            && target.structure.root === this.currentStructure()?.root;
    }

    private commit(canvas: Canvas3D, change: () => void): void {
        if (canvas.webgl.isContextLost) {
            change();
            return;
        }
        // Adding detail around the cartoon must not reframe the notebook.
        const manualReset = canvas.props.camera.manualReset;
        try {
            if (!manualReset) canvas.setProps({ camera: { manualReset: true } });
            change();
            canvas.commit(true);
        } finally {
            if (!manualReset) canvas.setProps({ camera: { manualReset } });
        }
    }

    private cancelTimer(): void {
        clearTimeout(this.timer);
        this.timer = undefined;
    }

    clear(): void {
        this.cancelTimer();
        this.target = undefined;
        const preview = this.preview;
        this.preview = undefined;
        if (!preview) return;
        const canvas = this.plugin.canvas3d;
        if (canvas) this.commit(canvas, () => canvas.remove(preview.repr));
        preview.repr.destroy();
    }

    suspend(): () => void {
        this.suspended++;
        this.clear();
        this.plugin.managers.interactivity.lociHighlights.clearHighlights();
        return () => { this.suspended--; };
    }

    dispose(): void {
        this.disposed = true;
        this.clear();
        this.clipChanges.unsubscribe();
        this.plugin.managers.interactivity.lociHighlights.removeProvider(this.mark);
    }
}
