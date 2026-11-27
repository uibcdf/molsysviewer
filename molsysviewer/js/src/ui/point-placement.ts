import type { Canvas3D } from "molstar/lib/mol-canvas3d/canvas3d";
import { Vec3, Vec4 } from "molstar/lib/mol-math/linear-algebra";

type Triplet = [number, number, number];
type WorkPlane = { point: Triplet; normal: Triplet; unit: "angstrom" };

export type SetPointPlacement = {
    op: "set_point_placement";
    placement_id: string;
    plane: WorkPlane | null;
    structure_index: number | null;
};

export function intersectWorkPlane(near: Vec3, far: Vec3, plane: WorkPlane): Vec3 | undefined {
    const direction = Vec3.sub(Vec3(), far, near);
    const normal = Vec3.create(...plane.normal);
    const denominator = Vec3.dot(direction, normal);
    if (Math.abs(denominator) <= 1e-9 * Vec3.magnitude(direction)) return;
    const distance = Vec3.dot(Vec3.sub(Vec3(), Vec3.create(...plane.point), near), normal) / denominator;
    if (!Number.isFinite(distance) || distance < 0 || distance > 1) return;
    const point = Vec3.scaleAndAdd(Vec3(), near, direction, distance);
    return point.every(Number.isFinite) ? point : undefined;
}

export class PointPlacementOverlay {
    private draft: { id: string; remove(): void } | undefined;

    constructor(
        private readonly host: HTMLElement,
        private readonly notify: (event: object) => void,
        private readonly refresh: () => void,
    ) {}

    get active(): boolean {
        return this.draft !== undefined;
    }

    clear(id?: string): void {
        const current = this.draft;
        if (!current || (id !== undefined && id !== current.id)) return;
        this.draft = undefined;
        current.remove();
        this.refresh();
    }

    cancel(): void {
        const id = this.draft?.id;
        if (id === undefined) return;
        this.clear();
        this.notify({ event: "point_placement_cancelled", placement_id: id });
    }

    set(message: SetPointPlacement, canvas: HTMLCanvasElement, renderer: Canvas3D): void {
        const plane = message.plane;
        if (!plane) {
            this.clear(message.placement_id);
            return;
        }
        this.clear();
        const id = message.placement_id;
        const document = this.host.ownerDocument;
        const previousFocus = document.activeElement;
        const root = document.createElement("div");
        root.dataset.molsysviewerPointPlacement = "true";
        root.setAttribute("role", "region");
        root.setAttribute("aria-label", "Place a point on the work plane");
        root.tabIndex = -1;
        Object.assign(root.style, {
            position: "absolute", inset: "0", zIndex: "9", touchAction: "none", cursor: "crosshair",
        });
        const ghost = document.createElement("div");
        ghost.dataset.molsysviewerPlacementGhost = "true";
        ghost.setAttribute("aria-hidden", "true");
        Object.assign(ghost.style, {
            display: "none", position: "absolute", width: "15px", height: "15px",
            boxSizing: "border-box", borderRadius: "50%", border: "2px solid white",
            background: "rgba(50, 135, 220, .48)", boxShadow: "0 0 0 1px #15314b, 0 0 9px #4b91db",
            transform: "translate(-50%, -50%)", pointerEvents: "none",
        });
        const toolbar = document.createElement("div");
        Object.assign(toolbar.style, {
            position: "absolute", left: "50%", bottom: "16px", transform: "translateX(-50%)",
            display: "flex", alignItems: "center", gap: "8px", padding: "8px 10px",
            borderRadius: "10px", color: "white", background: "rgba(18,18,22,.94)",
            font: "13px system-ui, sans-serif", cursor: "default", maxWidth: "calc(100% - 18px)",
        });
        const status = document.createElement("span");
        status.dataset.molsysviewerPlacementPosition = "true";
        status.textContent = "Click or drag on the work plane";
        const confirm = document.createElement("button");
        confirm.type = "button";
        confirm.textContent = "Confirm point";
        confirm.disabled = true;
        const cancel = document.createElement("button");
        cancel.type = "button";
        cancel.textContent = "Cancel";
        toolbar.append(status, confirm, cancel);
        root.append(ghost, toolbar);
        const lifetime = new AbortController();
        const options = { signal: lifetime.signal };
        let pointer: number | undefined;
        let preview: Vec3 | undefined;
        let fixed = false;
        let inView = false;

        const paint = () => {
            const rect = canvas.getBoundingClientRect();
            const bounds = root.getBoundingClientRect();
            const projected = preview && renderer.camera.project(Vec4(), preview);
            inView = !!projected && rect.width > 0 && rect.height > 0 && projected[3] > 0
                && projected[2] >= 0 && projected[2] <= 1
                && projected[0] >= 0 && projected[0] <= canvas.width
                && projected[1] >= 0 && projected[1] <= canvas.height;
            ghost.style.display = inView ? "block" : "none";
            confirm.disabled = !inView || !fixed || pointer !== undefined;
            if (projected && inView) {
                ghost.style.left = `${rect.left - bounds.left + projected[0] * rect.width / canvas.width}px`;
                ghost.style.top = `${rect.top - bounds.top + (canvas.height - projected[1]) * rect.height / canvas.height}px`;
            }
        };
        const update = (event: PointerEvent) => {
            const rect = canvas.getBoundingClientRect();
            const u = (event.clientX - rect.left) / rect.width;
            const v = (rect.bottom - event.clientY) / rect.height;
            preview = undefined;
            if (u >= 0 && u <= 1 && v >= 0 && v <= 1) {
                const x = u * canvas.width, y = v * canvas.height;
                const { camera } = renderer;
                preview = intersectWorkPlane(
                    camera.unproject(Vec3(), Vec3.create(x, y, 0)),
                    camera.unproject(Vec3(), Vec3.create(x, y, 1)),
                    plane,
                );
            }
            status.textContent = preview ? `${preview.map(value => value.toFixed(2)).join(", ")} Å` : "Work plane is out of reach here";
            paint();
        };
        root.addEventListener("pointerdown", event => {
            if (event.target !== root || event.button !== 0 || pointer !== undefined) return;
            event.preventDefault();
            root.focus({ preventScroll: true });
            pointer = event.pointerId;
            fixed = false;
            root.setPointerCapture(pointer);
            update(event);
        }, options);
        root.addEventListener("pointermove", event => {
            if (event.pointerId === pointer || (pointer === undefined && !fixed && event.target === root)) update(event);
        }, options);
        root.addEventListener("pointerup", event => {
            if (event.pointerId !== pointer) return;
            pointer = undefined;
            fixed = true;
            update(event);
        }, options);
        root.addEventListener("pointercancel", event => {
            if (event.pointerId === pointer) this.cancel();
        }, options);
        root.addEventListener("lostpointercapture", event => {
            if (event.pointerId === pointer) this.cancel();
        }, options);
        root.addEventListener("contextmenu", event => {
            event.preventDefault();
            event.stopPropagation();
        }, options);
        confirm.addEventListener("click", () => {
            paint();
            if (!preview || confirm.disabled) return;
            const position = [...preview];
            this.clear(id);
            this.notify({ event: "point_placement_confirmed", placement_id: id,
                position, unit: "angstrom", structure_index: message.structure_index });
        }, options);
        cancel.addEventListener("click", () => this.cancel(), options);
        document.defaultView?.addEventListener("pagehide", () => this.cancel(), options);
        const draws = renderer.didDraw.subscribe(paint);
        this.draft = { id, remove: () => {
            lifetime.abort();
            draws.unsubscribe();
            const restoreFocus = root.contains(document.activeElement);
            root.remove();
            if (restoreFocus && previousFocus instanceof HTMLElement && previousFocus.isConnected) {
                previousFocus.focus({ preventScroll: true });
            }
        }};
        this.host.append(root);
        this.refresh();
        root.focus({ preventScroll: true });
    }
}
