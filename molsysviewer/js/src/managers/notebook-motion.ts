import type { MolSysViewerController } from "./viewer-controller";
import { syncTrajectoryFrames } from "./trajectory-sync";
import type { ViewerMessage } from "../messages/viewer-messages";

type Mount = { controller: MolSysViewerController; enqueue: (message: ViewerMessage) => void };
const sessions = new Map<string, Set<Mount>>();

/** The first live canvas owns motion. Other outputs follow its applied frames. */
export function attachNotebookMotion(session: string, mount: Mount): () => void {
    if (!session) return () => {};
    const peers = sessions.get(session) ?? new Set<Mount>();
    sessions.set(session, peers);
    const leader = () => peers.values().next().value;
    const { controller } = mount;
    const follower = peers.size > 0;
    peers.add(mount);
    if (follower) {
        controller.setTrajectoryFollower(true);
        controller.setCameraMotionFollower(true);
    }
    const following = () => peers.size > 1 && leader() === mount;
    const relay = (message: ViewerMessage) => {
        for (const peer of peers) if (peer !== mount) peer.enqueue(message);
    };
    const release = syncTrajectoryFrames(controller, following, relay);
    const motion = controller.plugin.canvas3d?.camera.stateChanged.subscribe(() => {
        if (!following() || !(controller.isSpinActive || controller.isSwingActive)) return;
        const snapshot = controller.getCameraSnapshot();
        if (snapshot) relay({ op: "set_camera_snapshot", snapshot, duration_ms: 0 });
    });
    if (follower) {
        const source = leader()!.controller;
        relayToNewFollower(source, mount);
    }
    return () => {
        release();
        motion?.unsubscribe();
        const wasLeader = leader() === mount;
        peers.delete(mount);
        if (!peers.size) {
            sessions.delete(session);
            return;
        }
        if (!wasLeader) return;
        const next = leader()!;
        const playback = controller.trajectory.getPlaybackSnapshot();
        next.controller.setTrajectoryFollower(false);
        next.controller.setCameraMotionFollower(false);
        relayToNewFollower(controller, next);
        if (playback.playing) next.enqueue({
            op: "set_trajectory_playback", action: "play", fps: playback.fps,
            step: playback.step_size, mode: playback.mode === "ping-pong" ? "palindrome" : playback.mode,
            direction: playback.direction,
        });
    };
}

function relayToNewFollower(source: MolSysViewerController, target: Mount) {
    const state = source.trajectory.getTrajectoryState();
    if (!state.hasTrajectory) return;
    target.enqueue({
        op: "set_trajectory_frame", index: state.currentFrame,
        playback_projection: source.trajectory.getPlaybackSnapshot(),
        ...(source.boxDisplay.projection ? { box_display: source.boxDisplay.projection } : {}),
    });
}
