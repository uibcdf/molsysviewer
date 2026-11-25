import { PluginContext } from "molstar/lib/mol-plugin/context";
import { PluginCommands } from "molstar/lib/mol-plugin/commands";
import { StateObjectRef } from "molstar/lib/mol-state";
import { StateTransforms } from "molstar/lib/mol-plugin-state/transforms";
import { UpdateTrajectory } from "molstar/lib/mol-plugin-state/actions/structure";
import {
    SetTrajectoryFrameMessage,
    SetTrajectoryPlaybackMessage,
    StepTrajectoryMessage,
    PartialCoordinatesUpdateMessage,
} from "../../messages/viewer-messages";
import { LoadedStructure, replaceMolSysTrajectory } from "../../plugin/structure";
import { ArrayTrajectory, Model } from "molstar/lib/mol-model/structure";
import { Task } from "molstar/lib/mol-task";
import { UUID } from "molstar/lib/mol-util/uuid";
import { CustomProperties } from "molstar/lib/mol-model/custom-property";
import type { BoxDisplayProjection } from "../../messages/box-display";
import type { PlaybackSnapshot } from "../../messages/visual-state-snapshot";

export interface TrajectoryContext {
    getLoadedStructure: () => LoadedStructure | undefined;
    notifyTrajectoryState: () => void;
    afterFrameApplied?: () => Promise<void>;
    onFrameModelApplied?: (frame: number) => void;
    isFrameReady?: (frame: number) => boolean;
    /** Retain an already coherent frame only until its requested native draw. */
    isFramePresentationRetained?: () => boolean;
    /** Called when playback stops; receives the final frame index. */
    onPlaybackStopped?: (frame: number, navigationRevision?: number) => void;
    notify?: (msg: any) => void;
    getBoxProjection?: () => BoxDisplayProjection | undefined;
}

export interface TrajectoryState {
    frameCount: number;
    currentFrame: number;
    isPlaying: boolean;
    hasTrajectory: boolean;
    expectedFrameCount?: number;
    fps?: number;
    step?: number;
}

/** Playback modes. Python's public API says "ping-pong"; the frontend has always
 * called it "palindrome", and the mismatch meant the mode was silently dropped. */
export type PlaybackMode = "loop" | "palindrome" | "once";

export function normalizePlaybackMode(mode: string | undefined | null): PlaybackMode {
    if (mode === "once") return "once";
    if (mode === "palindrome" || mode === "ping-pong") return "palindrome";
    return "loop";
}

/**
 * Next frame and travel delta for one playback tick.
 *
 * - `loop` wraps around, which is what Mol*'s `advance` did on its own.
 * - `once` clamps to the end frame and reports that playback should stop.
 * - `palindrome` reverses direction when it reaches either end.
 */
export function nextPlaybackStep(
    current: number,
    delta: number,
    frameCount: number,
    mode: PlaybackMode,
): { index: number; delta: number; stop: boolean } {
    if (frameCount < 1) return { index: 0, delta, stop: true };
    const raw = current + delta;
    if (raw >= 0 && raw < frameCount) return { index: raw, delta, stop: false };

    if (mode === "once") {
        return { index: delta > 0 ? frameCount - 1 : 0, delta, stop: true };
    }
    if (mode === "palindrome") {
        const bounced = -delta;
        const index = Math.min(frameCount - 1, Math.max(0, current + bounced));
        return { index, delta: bounced, stop: false };
    }
    const wrapped = ((raw % frameCount) + frameCount) % frameCount;
    return { index: wrapped, delta, stop: false };
}

/** Ready scenes keep their requested cadence unless their native capture draw
 * still owns that coherent prefix. A pending scene receives at
 * most one ordinary frame period after its first draw (or application when
 * hidden); unavailable replies never become an indefinite playback barrier. */
export function canAdvancePlaybackFrame(pendingUpdates: number, frameReady: boolean,
    presentedOrAppliedAt: number, now: number, intervalMs: number, presentationRetained = false): boolean {
    return pendingUpdates === 0 && !(frameReady && presentationRetained)
        && (frameReady || now - presentedOrAppliedAt >= intervalMs);
}

export class TrajectoryHandlers {
    private readonly pendingFrames = new Set<Promise<void>>();
    private follower = false;
    private followerPlaying = false;
    private playbackOptions: { fps: number; step: number; mode: PlaybackMode; direction: "forward" | "backward" } = {
        fps: 30, step: 1, mode: "loop", direction: "forward",
    };
    private activePlaybackOptions?: typeof this.playbackOptions;
    private travelDirection?: "forward" | "backward";
    private resolvedPlayback?: PlaybackSnapshot;
    private resolvedPlaybackFrame?: number;
    private navigationRevision?: number;
    private disposed = false;
    private framePacingFrame?: number;
    private framePacingSince = 0;
    private firstDrawPending = false;
    private frameDrawRelease?: () => void;
    private lastPlaybackFeedback?: string;

    get feedbackRevision(): number | undefined { return this.navigationRevision; }

    private acceptNavigationRevision(value: number | undefined): boolean {
        if (value === undefined) return true; // Legacy/static projection.
        if (!Number.isSafeInteger(value) || value < 0) throw new Error("Invalid trajectory navigation revision.");
        if (this.navigationRevision !== undefined && value < this.navigationRevision) return false;
        this.navigationRevision = value;
        return true;
    }

    setFollower(enabled: boolean) { this.follower = enabled; }
    get isFollower(): boolean { return this.follower; }

    applySummary(message: any) {
        if (Number.isSafeInteger(message.fps) && message.fps > 0) this.playbackOptions.fps = message.fps;
        if (Number.isSafeInteger(message.step) && message.step > 0) this.playbackOptions.step = message.step;
        if (message.mode) this.playbackOptions.mode = normalizePlaybackMode(message.mode);
        if (message.direction === "forward" || message.direction === "backward") this.playbackOptions.direction = message.direction;
        // The summary describes Python state; it does not start a second clock
        // or move the renderer before an applied frame projection arrives.
        this.updateTrajectoryState();
    }
    private playbackTimer?: ReturnType<typeof setInterval>;
    private trajectoryPoll?: ReturnType<typeof setInterval>;
    private trajectoryListeners = new Set<(state: TrajectoryState) => void>();
    private expectedFrameCount?: number;

    constructor(private plugin: PluginContext, private context: TrajectoryContext) {}

    async partialCoordinatesUpdate(msg: PartialCoordinatesUpdateMessage) {
        const loaded = this.context.getLoadedStructure();
        const ref = loaded ? StateObjectRef.resolveRef(loaded.trajectory) : undefined;
        const trajectory = ref ? this.plugin.state.data.cells.get(ref)?.obj?.data : undefined;
        if (!loaded || !trajectory) throw new Error("No trajectory loaded for coordinate edit.");
        if (msg.coordinate_unit !== "angstrom") throw new Error("Coordinate edits require explicit angstrom units.");
        const count = trajectory.frameCount;
        if (!Array.isArray(msg.structure_indices) || new Set(msg.structure_indices).size !== msg.structure_indices.length
            || msg.structure_indices.some(i => !Number.isInteger(i) || i < 0 || i >= count)
            || msg.coordinates.length !== msg.structure_indices.length
            || msg.coordinates.some(frame => frame.length !== msg.atom_indices.length
                || frame.some(xyz => xyz.length !== 3 || xyz.some(value => !Number.isFinite(value))))) {
            throw new Error("Invalid coordinate edit structures or dimensions.");
        }
        const replacements = new Map(msg.structure_indices.map((frame, index) => [frame, msg.coordinates[index]]));
        const models = await this.plugin.runTask(Task.create("Revise trajectory coordinates", async ctx => {
            const frames: Model[] = [];
            for (let index = 0; index < count; index++) {
                const original = await Task.resolveInContext(trajectory.getFrameAtIndex(index), ctx) as Model;
                const coordinates = replacements.get(index);
                if (!coordinates) { frames.push(original); continue; }
                const inverse = Model.getInvertedAtomSourceIndex(original).invertedIndex;
                if (msg.atom_indices.some(atom => !Number.isInteger(atom) || atom < 0 || atom >= inverse.length)) {
                    throw new Error("Invalid coordinate edit atom indices.");
                }
                const atomic = original.atomicConformation;
                const x = Float32Array.from(atomic.x), y = Float32Array.from(atomic.y), z = Float32Array.from(atomic.z);
                msg.atom_indices.forEach((source, offset) => {
                    const atom = inverse[source], xyz = coordinates[offset];
                    x[atom] = xyz[0]; y[atom] = xyz[1]; z[atom] = xyz[2];
                });
                // Fresh model/conformation identities make Mol* rebuild dependent
                // units and their spatial caches. Other frames retain their arrays.
                const revised: Model = { ...original, id: UUID.create22(),
                    atomicConformation: { ...atomic, id: UUID.create22(), x, y, z },
                    customProperties: new CustomProperties(),
                    _staticPropertyData: { ...original._staticPropertyData },
                    _dynamicPropertyData: Object.create(null) };
                Model.TrajectoryInfo.set(revised, { index, size: count });
                frames.push(revised);
            }
            return frames;
        }));
        await replaceMolSysTrajectory(this.plugin, loaded, new ArrayTrajectory(models));
        this.updateTrajectoryState();
        if (msg.transaction_id !== undefined) this.context.notify?.({
            event: "trajectory_frame_rendered", transaction_id: msg.transaction_id,
        });
    }

    async stepTrajectory(msg: StepTrajectoryMessage | number) {
        const by = typeof msg === 'number' ? msg : (msg.by ?? 1);
        const trajRef = this.getTrajectoryRef();
        if (!trajRef) return;
        await PluginCommands.State.ApplyAction(this.plugin, {
            state: this.plugin.state.data,
            action: UpdateTrajectory.create({ action: "advance", by }),
        });
        this.updateTrajectoryState();
    }

    async setTrajectoryFrame(msg: SetTrajectoryFrameMessage | number, direction?: "forward" | "backward"): Promise<boolean> {
        if (this.disposed) return false;
        if (typeof msg !== "number" && !this.acceptNavigationRevision(msg.navigation_revision)) return false;
        const pending = this.applyTrajectoryFrame(msg, direction);
        this.pendingFrames.add(pending);
        try { await pending; } finally { this.pendingFrames.delete(pending); }
        return !this.disposed;
    }

    /** A settled mirror can receive playback metadata without replacing its model. */
    isNoOpFrameProjection(msg: SetTrajectoryFrameMessage | number): boolean {
        if (this.disposed || !this.follower || typeof msg === "number"
            || !msg.playback_projection || this.pendingFrames.size !== 0) return false;
        const count = this.getFrameCount(), ref = this.getTrajectoryRef();
        if (count < 1 || !ref) return false;
        const index = Math.max(0, Math.min(count - 1, Math.floor(msg.index ?? 0)));
        const models = this.getTrajectoryModels(ref);
        return models.length > 0
            && models.every(model => (model.transform.params as { modelIndex?: number })?.modelIndex === index);
    }

    private async applyTrajectoryFrame(msg: SetTrajectoryFrameMessage | number, direction?: "forward" | "backward") {
        // Use the same predicate as contextual-UI invalidation. A harmless
        // mirrored metadata projection must not dismiss the user's open menu.
        if (this.isNoOpFrameProjection(msg)) return;
        const index = typeof msg === 'number' ? msg : (msg.index ?? 0);
        const frameCount = this.getFrameCount();
        if (frameCount < 1) return;
        const clamped = Math.max(0, Math.min(frameCount - 1, Math.floor(index)));
        const trajRef = this.getTrajectoryRef();
        if (!trajRef) return;
        const models = this.getTrajectoryModels(trajRef);
        if (!models.length) return;
        const update = this.plugin.state.data.build();
        for (const m of models) {
            update.to(m).update({ modelIndex: clamped });
        }
        try { await this.plugin.runTask(this.plugin.state.data.updateTree(update)); }
        catch (error) { if (this.disposed) return; throw error; }
        if (this.disposed) return;
        this.context.onFrameModelApplied?.(this.getCurrentFrameIndex());
        await this.context.afterFrameApplied?.();
        if (direction && this.getCurrentFrameIndex() === clamped) this.travelDirection = direction;
        this.updateTrajectoryState();
    }

    async setTrajectoryPlayback(msg: SetTrajectoryPlaybackMessage) {
        if (this.disposed) return;
        if (!this.acceptNavigationRevision(msg.navigation_revision)) return;
        const action = msg.action ?? (this.getTrajectoryState().isPlaying ? "play" : undefined);
        const fps = msg.fps ?? this.playbackOptions.fps;
        const step = msg.step ?? this.playbackOptions.step;
        const mode = normalizePlaybackMode(msg.mode ?? this.playbackOptions.mode);
        const direction = msg.direction ?? this.playbackOptions.direction;
        const previous = this.playbackOptions;
        const active = this.activePlaybackOptions;
        if (msg.action === undefined && fps === previous.fps && step === previous.step
            && mode === previous.mode && direction === previous.direction
            && (action !== "play" || (fps === active?.fps && step === active?.step
                && mode === active?.mode && direction === active?.direction))) return;
        this.playbackOptions = { fps, step, mode, direction };
        if (action === "play") {
            await this.playTrajectory({ fps, mode, direction, step },
                msg.action === undefined && direction === previous.direction ? this.travelDirection : direction);
        } else if (action === "stop") {
            await this.stopTrajectoryPlayback();
        } else {
            this.updateTrajectoryState();
        }
    }

    async playTrajectory(
        options: { fps?: number; mode?: PlaybackMode; direction?: "forward" | "backward"; step?: number } = {},
        travelDirection?: "forward" | "backward",
    ) {
        if (this.disposed) return;
        const frameCount = this.getFrameCount();
        if (frameCount < 2) {
            console.warn("[MolSysViewer] playTrajectory ignored: trajectory has less than 2 frames");
            return;
        }

        const fps = options.fps ?? this.playbackOptions.fps;
        const step = Math.max(1, Math.floor(options.step ?? this.playbackOptions.step));
        const direction = options.direction ?? this.playbackOptions.direction;
        const mode = normalizePlaybackMode(options.mode ?? this.playbackOptions.mode);
        this.playbackOptions = { fps, step, direction, mode };

        // Stop any existing animation/timer first
        await this.stopTrajectoryPlayback(false);
        if (this.disposed) return;
        this.activePlaybackOptions = { fps, step, direction, mode };
        this.travelDirection = travelDirection ?? direction;

        if (this.follower) {
            this.followerPlaying = true;
            this.updateTrajectoryState();
            return;
        }

        const intervalMs = Math.max(1, Math.floor(1000 / Math.max(fps, 1)));
        let delta = this.travelDirection === "backward" ? -step : step;
        this.framePacingFrame = this.getCurrentFrameIndex();
        this.framePacingSince = performance.now();
        this.firstDrawPending = true;
        const canvas = this.plugin.canvas3d;
        if (canvas) {
            let observing = false;
            const subscription = canvas.didDraw.subscribe(() => {
                // didDraw is a BehaviorSubject: its immediate replay is not a
                // newly completed draw of the current playback frame.
                if (!observing || this.disposed || !this.firstDrawPending || this.pendingFrames.size
                    || this.framePacingFrame !== this.getCurrentFrameIndex()) return;
                this.firstDrawPending = false;
                this.framePacingSince = performance.now();
            });
            observing = true;
            this.frameDrawRelease = () => subscription.unsubscribe();
            canvas.requestDraw();
        }

        // `mode` used to be accepted and then ignored: playback always advanced
        // with Mol*'s wrap-around, so "loop" worked by accident while "once"
        // never stopped and "palindrome" never bounced.
        this.playbackTimer = setInterval(() => {
            const current = this.getCurrentFrameIndex();
            if (!canAdvancePlaybackFrame(this.pendingFrames.size, this.context.isFrameReady?.(current) ?? true,
                this.framePacingSince, performance.now(), intervalMs,
                this.context.isFramePresentationRetained?.() ?? false)) return;
            const next = nextPlaybackStep(current, delta, frameCount, mode);
            delta = next.delta;
            void this.setTrajectoryFrame(next.index, delta < 0 ? "backward" : "forward");
            if (next.stop) void this.stopTrajectoryPlayback();
        }, intervalMs);

        if (this.trajectoryPoll) clearInterval(this.trajectoryPoll);
        this.trajectoryPoll = setInterval(() => {
            this.context.notifyTrajectoryState();
            this.notifyPlaybackFrameChanged(true);
        }, 200);
        this.updateTrajectoryState();
    }

    async stopTrajectoryPlayback(notifyStopped = true) {
        const revision = this.navigationRevision;
        const wasPlaying = !!this.playbackTimer;
        this.followerPlaying = false;
        this.frameDrawRelease?.(); this.frameDrawRelease = undefined;
        this.firstDrawPending = false;
        this.lastPlaybackFeedback = undefined;
        this.framePacingFrame = undefined;
        this.plugin.managers.animation.stop();
        if (this.playbackTimer) {
            clearInterval(this.playbackTimer);
            this.playbackTimer = void 0;
        }
        if (this.trajectoryPoll) {
            clearInterval(this.trajectoryPoll);
            this.trajectoryPoll = void 0;
        }
        await Promise.all(Array.from(this.pendingFrames));
        await this.context.afterFrameApplied?.();
        this.updateTrajectoryState();
        if (!this.disposed && wasPlaying && notifyStopped) {
            this.context.onPlaybackStopped?.(this.getCurrentFrameIndex(), revision);
        }
    }

    getTrajectoryState(): TrajectoryState {
        const hasTrajectory = !!this.getTrajectoryRef();
        let frameCount = this.getFrameCount();
        if (!hasTrajectory && (!frameCount || frameCount < 1) && this.expectedFrameCount !== undefined) {
            frameCount = this.expectedFrameCount;
        }
        const currentFrame = this.getCurrentFrameIndex();
        // Check our custom timer or Mol*'s built-in manager as a fallback
        const isPlaying = !!this.playbackTimer || this.followerPlaying || this.plugin.managers.animation.isAnimating;
        return { frameCount, currentFrame, isPlaying, hasTrajectory, expectedFrameCount: this.expectedFrameCount,
            fps: this.playbackOptions.fps, step: this.playbackOptions.step };
    }

    getPlaybackSnapshot(): PlaybackSnapshot {
        if (this.follower && this.resolvedPlayback) return { ...this.resolvedPlayback };
        const playing = this.getTrajectoryState().isPlaying;
        const options = playing ? this.activePlaybackOptions ?? this.playbackOptions : this.playbackOptions;
        return { fps: options.fps, step_size: options.step,
            mode: options.mode === "palindrome" ? "ping-pong" : options.mode,
            direction: playing ? this.travelDirection ?? options.direction : options.direction, playing };
    }

    /** Apply metadata only; a follower must never start a playback timer. */
    applyPlaybackProjection(value: PlaybackSnapshot | undefined, frame: number): void {
        if (!this.follower || !value || !Number.isSafeInteger(value.fps) || value.fps < 1
            || !Number.isSafeInteger(value.step_size) || value.step_size < 1
            || !["loop", "once", "ping-pong"].includes(value.mode)
            || !["forward", "backward"].includes(value.direction) || typeof value.playing !== "boolean") return;
        const previous = this.resolvedPlayback;
        if (this.resolvedPlaybackFrame === frame && this.followerPlaying === value.playing && previous
            && previous.fps === value.fps && previous.step_size === value.step_size
            && previous.mode === value.mode && previous.direction === value.direction && previous.playing === value.playing) return;
        this.resolvedPlayback = { ...value };
        this.resolvedPlaybackFrame = frame;
        this.followerPlaying = value.playing;
        this.updateTrajectoryState();
    }

    isCaptureFrameReady(frame: number): boolean {
        return !this.follower || (this.resolvedPlaybackFrame === frame && !!this.resolvedPlayback);
    }

    onTrajectoryState(cb: (state: TrajectoryState) => void, opts?: { immediate?: boolean }): () => void {
        this.trajectoryListeners.add(cb);
        if (opts?.immediate ?? true) cb(this.getTrajectoryState());
        return () => this.trajectoryListeners.delete(cb);
    }

    setExpectedFrameCount(n: number | undefined) {
        this.expectedFrameCount = n;
        // Notify UI listeners immediately so the controls can update without waiting
        // for the trajectory to finish loading in Mol*.
        this.notifyListeners();
    }

    notifyListeners() {
        if (this.disposed) return;
        const state = this.getTrajectoryState();
        for (const cb of this.trajectoryListeners) cb(state);
    }

    private notifyPlaybackFrameChanged(isPlaying: boolean) {
        if (this.disposed) return;
        const box = this.context.getBoxProjection?.();
        const message = {
            event: "trajectory_frame_changed",
            frame: this.getCurrentFrameIndex(),
            is_playing: isPlaying,
            ...(this.navigationRevision === undefined ? {} : { navigation_revision: this.navigationRevision }),
            ...(box ? { box_display: box } : {}),
        };
        // The poll samples playback state, not a heartbeat. Repeating an
        // unchanged receipt makes Python recompute measurement summaries and
        // compete with frame-dependent queries and popup initialization.
        // Navigation and resolved-box changes still produce distinct receipts.
        const signature = JSON.stringify(message);
        if (signature === this.lastPlaybackFeedback) return;
        this.lastPlaybackFeedback = signature;
        this.context.notify?.(message);
    }

    private updateTrajectoryState() {
        if (this.disposed) return;
        const frame = this.getCurrentFrameIndex();
        if (this.playbackTimer && frame !== this.framePacingFrame) {
            this.framePacingFrame = frame;
            this.framePacingSince = performance.now();
            this.firstDrawPending = true;
        }
        this.context.notifyTrajectoryState();
        this.notifyListeners();
    }

    dispose(): void {
        this.disposed = true;
        if (this.playbackTimer) clearInterval(this.playbackTimer);
        if (this.trajectoryPoll) clearInterval(this.trajectoryPoll);
        this.playbackTimer = undefined; this.trajectoryPoll = undefined;
        this.frameDrawRelease?.(); this.frameDrawRelease = undefined;
        this.followerPlaying = false;
        this.trajectoryListeners.clear();
    }

    private getTrajectoryRef(): StateObjectRef | undefined {
        return this.context.getLoadedStructure()?.trajectory;
    }

    private getTrajectoryModels(trajRef: StateObjectRef) {
        const all = this.plugin.state.data.selectQ(q => q.ofTransformer(StateTransforms.Model.ModelFromTrajectory));
        return all.filter(cell => cell.transform.parent === trajRef);
    }

    private getFrameCount(): number {
        const trajRef = this.getTrajectoryRef();
        if (!trajRef) return 0;
        const resolvedTrajRef = StateObjectRef.resolveRef(trajRef);
        const cell = resolvedTrajRef ? this.plugin.state.data.cells.get(resolvedTrajRef) : undefined;
        const traj = cell?.obj?.data as any;
        return traj?.frameCount ?? 0;
    }

    getCurrentFrameIndex(): number {
        const trajRef = this.getTrajectoryRef();
        if (!trajRef) return 0;
        const models = this.getTrajectoryModels(trajRef);
        const first = models[0];
        const params = first?.transform.params as any;
        const idx = params?.modelIndex ?? 0;
        return typeof idx === "number" ? idx : 0;
    }
}
