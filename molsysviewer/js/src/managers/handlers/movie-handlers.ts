import { Camera } from "molstar/lib/mol-canvas3d/camera";
import { MovieKeyframe } from "../../messages/viewer-messages";

export interface MovieContext {
    setTrajectoryFrame: (index: number) => Promise<void>;
    setCameraSnapshot: (snap: any, durationMs: number) => Promise<void>;
    getCameraSnapshot: () => Camera.Snapshot | undefined;
    waitForDraw: (signal?: AbortSignal) => Promise<void>;
    getImageDataUri: (options?: { width?: number; height?: number }) => Promise<string | undefined>;
    showLayer: (tag: string) => Promise<void>;
    hideLayer: (tag: string) => Promise<void>;
    notify: ((msg: any) => void) | undefined;
}

function applyEasing(t: number, easing: string | undefined): number {
    switch (easing) {
        case "ease-in": return t * t;
        case "ease-out": return 1 - (1 - t) * (1 - t);
        case "ease-in-out": return t < 0.5 ? 2 * t * t : 1 - 2 * (1 - t) * (1 - t);
        default: return t;
    }
}

function lerp3(a: number[], b: number[], t: number): [number, number, number] {
    return [
        a[0] + (b[0] - a[0]) * t,
        a[1] + (b[1] - a[1]) * t,
        a[2] + (b[2] - a[2]) * t,
    ];
}

function normalize3(v: number[]): [number, number, number] {
    const len = Math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
    if (len < 1e-9) return [0, 1, 0];
    return [v[0] / len, v[1] / len, v[2] / len];
}

function computeVisibilityAt(keyframes: MovieKeyframe[], time_ms: number): Record<string, boolean> {
    const vis: Record<string, boolean> = {};
    for (const kf of keyframes) {
        if (kf.time_ms > time_ms) break;
        if (kf.layer_visibility) {
            Object.assign(vis, kf.layer_visibility);
        }
    }
    return vis;
}

function findSegment(keyframes: MovieKeyframe[], time_ms: number): [number, number] {
    const n = keyframes.length;
    let segEnd = n - 1;
    for (let i = 1; i < n; i++) {
        if (keyframes[i].time_ms >= time_ms) { segEnd = i; break; }
    }
    return [Math.max(0, segEnd - 1), segEnd];
}

function computeT(kfA: MovieKeyframe, kfB: MovieKeyframe, time_ms: number): number {
    const segDuration = kfB.time_ms - kfA.time_ms;
    const rawT = segDuration > 0 ? (time_ms - kfA.time_ms) / segDuration : 1.0;
    return applyEasing(Math.max(0, Math.min(1, rawT)), kfA.easing);
}

export class MovieHandlers {
    private rafId?: number;
    private cameraWrites = new Set<Promise<void>>();
    private cameraNeedsDraw = false;
    private playbackGeneration = 0;
    private playbackStartup?: AbortController;
    private lastStructureIndex?: number;
    private lastMovieTime: number = 0;
    private lastVisibility: Record<string, boolean> = {};

    constructor(private context: MovieContext) {}

    /** Movie timeline/visibility capture needs the separate #320 contract. */
    get isCaptureSafe(): boolean {
        return this.rafId === undefined && !this.playbackStartup && this.cameraWrites.size === 0
            && !this.cameraNeedsDraw && Object.keys(this.lastVisibility).length === 0;
    }

    // ── Browser playback ──────────────────────────────────────────────────

    async play(keyframes: MovieKeyframe[], loop: boolean = false, startTimeMs: number = 0.0): Promise<void> {
        const generation = this.playbackGeneration + 1;
        await this.stop();
        if (generation !== this.playbackGeneration) return;
        if (keyframes.length < 2) {
            console.warn("[MolSysViewer] play_movie: need at least 2 keyframes");
            return;
        }
        const totalDuration = keyframes[keyframes.length - 1].time_ms;
        if (totalDuration <= 0) {
            console.warn("[MolSysViewer] play_movie: total duration must be > 0");
            return;
        }
        const actualStart = Math.max(0, Math.min(startTimeMs, totalDuration));

        const baseSnapshot = this.context.getCameraSnapshot();
        this.lastStructureIndex = undefined;
        this.lastMovieTime = actualStart;
        this.lastVisibility = {};
        const startup = new AbortController();
        this.playbackStartup = startup;
        let startRealTime: number | undefined;

        const tick = (now: number) => {
            const elapsed = now - (startRealTime ??= now - actualStart);
            if (!loop && elapsed >= totalDuration) {
                this.rafId = undefined;
                void (async () => {
                    // Older camera commands may still be queued inside Mol*. Submit
                    // the final keyframe only after they finish, then report done.
                    await this.waitForCameraWrites();
                    if (generation !== this.playbackGeneration) return;
                    this.applyState(keyframes, totalDuration, baseSnapshot);
                    await this.waitForCameraWrites();
                    // SetSnapshot only requests a camera reset. Mol* consumes it
                    // during scene commit/draw, after the command promise resolves.
                    await this.context.waitForDraw();
                    if (generation === this.playbackGeneration) {
                        this.cameraNeedsDraw = false;
                        this.context.notify?.({ event: "movie_playback_done" });
                    }
                })();
                return;
            }
            const movieTime = loop ? elapsed % totalDuration : Math.min(elapsed, totalDuration);
            if (loop && movieTime < this.lastMovieTime) {
                this.lastVisibility = {};
                this.lastStructureIndex = undefined;
            }
            this.lastMovieTime = movieTime;
            this.applyState(keyframes, movieTime, baseSnapshot);
            this.rafId = requestAnimationFrame(tick);
        };

        this.rafId = requestAnimationFrame(() => {
            this.rafId = undefined;
            void (async () => {
                // An early rAF or Mol* draw can be delayed by renderer startup.
                // Present the starting camera before spending time on the timeline.
                this.applyState(keyframes, actualStart, baseSnapshot);
                await this.waitForCameraWrites();
                if (startup.signal.aborted) return;
                await this.context.waitForDraw(startup.signal);
                if (startup.signal.aborted) return;
                this.cameraNeedsDraw = false;
                this.rafId = requestAnimationFrame(tick);
            })().catch(error => {
                if (!startup.signal.aborted) console.warn("[MolSysViewer] Movie could not draw its first frame", error);
            }).finally(() => {
                if (this.playbackStartup === startup) this.playbackStartup = undefined;
            });
        });
    }

    async stop(): Promise<void> {
        const generation = ++this.playbackGeneration;
        this.playbackStartup?.abort();
        this.playbackStartup = undefined;
        if (this.rafId !== undefined) {
            cancelAnimationFrame(this.rafId);
            this.rafId = undefined;
        }
        // SetSnapshot promises resolve before Mol* consumes the requested reset.
        // A submitted movie state can still be pending even with no cameraWrites.
        // Freeze the observed position and await its draw before returning.
        const atStop = this.context.getCameraSnapshot();
        if (this.cameraNeedsDraw) {
            await this.waitForCameraWrites();
            if (generation !== this.playbackGeneration) return;
            if (atStop) await this.context.setCameraSnapshot(atStop, 0);
            await this.context.waitForDraw();
            if (generation === this.playbackGeneration) this.cameraNeedsDraw = false;
        }
    }

    private async waitForCameraWrites(): Promise<void> {
        await Promise.allSettled(Array.from(this.cameraWrites));
    }

    // ── Frame export ──────────────────────────────────────────────────────

    async exportFrames(
        keyframes: MovieKeyframe[],
        fps: number,
        totalFrames: number,
        widthPx: number | undefined,
        heightPx: number | undefined,
    ): Promise<void> {
        if (keyframes.length < 2 || totalFrames < 1) {
            console.warn("[MolSysViewer] exportFrames: need ≥ 2 keyframes and ≥ 1 frame");
            return;
        }
        const baseSnapshot = this.context.getCameraSnapshot();
        const exportVis: Record<string, boolean> = {};
        let exportStructureIndex: number | undefined;

        for (let i = 0; i < totalFrames; i++) {
            const time_ms = Math.min((i / fps) * 1000, keyframes[keyframes.length - 1].time_ms);
            await this.applyStateForExport(keyframes, time_ms, baseSnapshot, exportVis, exportStructureIndex);
            // Mol* consumes its queued camera reset during draw, after the
            // command promise resolves. Capture the applied frame, as playback does.
            await this.context.waitForDraw();
            const dataUri = await this.context.getImageDataUri({ width: widthPx, height: heightPx });
            this.context.notify?.({
                event: "movie_frame",
                frame_index: i,
                total_frames: totalFrames,
                data_uri: dataUri ?? "",
            });
        }

        this.context.notify?.({ event: "movie_export_done", total_frames: totalFrames });
    }

    // ── Internal ──────────────────────────────────────────────────────────

    private applyState(keyframes: MovieKeyframe[], time_ms: number, baseSnapshot: Camera.Snapshot | undefined): void {
        const [segStart, segEnd] = findSegment(keyframes, time_ms);
        const kfA = keyframes[segStart];
        const kfB = keyframes[segEnd];
        const t = computeT(kfA, kfB, time_ms);

        const camA = kfA.camera, camB = kfB.camera;
        if (camA && camB) {
            const snap: any = baseSnapshot
                ? { ...baseSnapshot, position: lerp3(camA.position, camB.position, t), target: lerp3(camA.target, camB.target, t), up: normalize3(lerp3(camA.up, camB.up, t)) }
                : { position: lerp3(camA.position, camB.position, t), target: lerp3(camA.target, camB.target, t), up: normalize3(lerp3(camA.up, camB.up, t)) };
            this.submitCameraSnapshot(snap);
        } else if (camA) {
            const snap: any = baseSnapshot
                ? { ...baseSnapshot, position: camA.position, target: camA.target, up: camA.up }
                : { position: camA.position, target: camA.target, up: camA.up };
            this.submitCameraSnapshot(snap);
        }

        const idxA = kfA.structure_index, idxB = kfB.structure_index;
        if (idxA !== undefined && idxB !== undefined) {
            const idx = Math.round(idxA + (idxB - idxA) * t);
            if (idx !== this.lastStructureIndex) {
                this.lastStructureIndex = idx;
                void this.context.setTrajectoryFrame(idx);
            }
        }

        const targetVis = computeVisibilityAt(keyframes, time_ms);
        for (const [tag, visible] of Object.entries(targetVis)) {
            if (this.lastVisibility[tag] !== visible) {
                this.lastVisibility[tag] = visible;
                if (visible) void this.context.showLayer(tag);
                else void this.context.hideLayer(tag);
            }
        }
    }

    private submitCameraSnapshot(snapshot: Camera.Snapshot): void {
        this.cameraNeedsDraw = true;
        const write = this.context.setCameraSnapshot(snapshot, 0);
        this.cameraWrites.add(write);
        void write.then(
            () => { this.cameraWrites.delete(write); },
            () => { this.cameraWrites.delete(write); },
        );
    }

    private async applyStateForExport(
        keyframes: MovieKeyframe[],
        time_ms: number,
        baseSnapshot: Camera.Snapshot | undefined,
        exportVis: Record<string, boolean>,
        _lastStructureIndex: number | undefined,
    ): Promise<void> {
        const [segStart, segEnd] = findSegment(keyframes, time_ms);
        const kfA = keyframes[segStart];
        const kfB = keyframes[segEnd];
        const t = computeT(kfA, kfB, time_ms);

        const camA = kfA.camera, camB = kfB.camera;
        if (camA && camB) {
            const snap: any = baseSnapshot
                ? { ...baseSnapshot, position: lerp3(camA.position, camB.position, t), target: lerp3(camA.target, camB.target, t), up: normalize3(lerp3(camA.up, camB.up, t)) }
                : { position: lerp3(camA.position, camB.position, t), target: lerp3(camA.target, camB.target, t), up: normalize3(lerp3(camA.up, camB.up, t)) };
            await this.context.setCameraSnapshot(snap, 0);
        } else if (camA) {
            const snap: any = baseSnapshot
                ? { ...baseSnapshot, position: camA.position, target: camA.target, up: camA.up }
                : { position: camA.position, target: camA.target, up: camA.up };
            await this.context.setCameraSnapshot(snap, 0);
        }

        const idxA = kfA.structure_index, idxB = kfB.structure_index;
        if (idxA !== undefined && idxB !== undefined) {
            const idx = Math.round(idxA + (idxB - idxA) * t);
            await this.context.setTrajectoryFrame(idx);
        }

        const targetVis = computeVisibilityAt(keyframes, time_ms);
        for (const [tag, visible] of Object.entries(targetVis)) {
            if (exportVis[tag] !== visible) {
                exportVis[tag] = visible;
                if (visible) await this.context.showLayer(tag);
                else await this.context.hideLayer(tag);
            }
        }
    }
}
