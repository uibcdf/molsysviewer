import type { MolSysViewerController } from "../managers/viewer-controller";
import { ViewerMessage } from "../messages/viewer-messages";
import { HelpOverlay } from "./help-overlay";
import { ControlsVisibility } from "./controls-visibility";
import { normalizeControlsMode } from "./local-ui-model";
import {
    makeViewportIconButton,
    VIEWPORT_ICON_EXIT_FULLSCREEN,
    VIEWPORT_ICON_FULLSCREEN,
    VIEWPORT_ICON_HELP,
    VIEWPORT_ICON_PANEL,
    VIEWPORT_ICON_POPUP,
} from "./viewport-icon-button";



// Helper to send sync messages to popout
type SyncCallback = (msg: ViewerMessage) => void;

const activeBuilds = new WeakMap<HTMLElement, () => void>();
const mountedControls = new WeakMap<MolSysViewerController, () => void>();

/** Release controls before a canvas/controller is destroyed. */
export function disposeControls(controller: MolSysViewerController): void {
    mountedControls.get(controller)?.();
    mountedControls.delete(controller);
}

/** Mount once; rebuild the controls surface when its mode changes. */
export function mountControls(...args: Parameters<typeof buildControls>): () => void {
    const [controller, model, , container] = args;
    disposeControls(controller);
    const rebuild = () => {
        const overlay = buildControls(...args);
        if (overlay) container.appendChild(overlay);
    };
    let queued = false, disposed = false;
    const scheduleRebuild = () => {
        if (queued) return;
        queued = true;
        queueMicrotask(() => { queued = false; if (!disposed) rebuild(); });
    };
    model.on("change:controls_mode", scheduleRebuild);
    model.on("change:panel_mode_style", scheduleRebuild);
    rebuild();
    const dispose = () => {
        disposed = true;
        model.off?.("change:controls_mode", scheduleRebuild);
        model.off?.("change:panel_mode_style", scheduleRebuild);
        activeBuilds.get(container)?.();
        activeBuilds.delete(container);
        mountedControls.delete(controller);
    };
    mountedControls.set(controller, dispose);
    return dispose;
}

const makeButton = (label: string, onClick: () => void) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = label;
    btn.style.padding = "2px 6px";
    btn.style.fontSize = "11px";
    btn.style.lineHeight = "16px";
    btn.style.height = "22px";
    btn.style.minHeight = "22px";
    btn.style.boxSizing = "border-box";
    btn.style.display = "inline-flex";
    btn.style.alignItems = "center";
    btn.style.justifyContent = "center";
    btn.style.border = "1px solid rgba(255,255,255,0.5)";
    btn.style.borderRadius = "4px";
    btn.style.background = "rgba(0,0,0,0.5)";
    btn.style.color = "#fff";
    btn.style.cursor = "default"; // Reverted from !important
    btn.style.userSelect = "none";
    btn.addEventListener("click", onClick);
    return btn;
};

const makeMinimalTrajButton = (svgInner: string, title: string, onClick: () => void) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.title = title;
    btn.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="pointer-events: none;">${svgInner}</svg>`;
    Object.assign(btn.style, {
        width: "28px",
        height: "28px",
        minWidth: "28px",
        display: "inline-flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "0",
        border: "1px solid rgba(255, 255, 255, 0.15)",
        borderRadius: "6px",
        background: "rgba(18, 18, 22, 0.75)",
        color: "rgba(255, 255, 255, 0.75)",
        cursor: "default",
        userSelect: "none",
        pointerEvents: "auto",
        boxSizing: "border-box",
        boxShadow: "0 2px 6px rgba(0,0,0,0.2)",
        transition: "all 120ms ease",
    });
    btn.addEventListener("mouseenter", () => {
        btn.style.background = "rgba(18, 18, 22, 0.95)";
        btn.style.borderColor = "rgba(255, 255, 255, 0.35)";
        btn.style.color = "rgba(255, 255, 255, 0.98)";
    });
    btn.addEventListener("mouseleave", () => {
        btn.style.background = "rgba(18, 18, 22, 0.75)";
        btn.style.borderColor = "rgba(255, 255, 255, 0.15)";
        btn.style.color = "rgba(255, 255, 255, 0.75)";
    });
    btn.addEventListener("click", onClick);
    return btn;
};

const injectStyles = () => {
    let el = document.getElementById("molsysviewer-traj-style") as HTMLStyleElement | null;
    if (!el) {
        el = document.createElement("style");
        el.id = "molsysviewer-traj-style";
        document.head.appendChild(el);
    }
    const css = `
        .molsysviewer-controls {
            font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "DejaVu Sans", Helvetica, Arial, sans-serif, "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol";
        }
        .molsysviewer-controls button,
        .molsysviewer-controls input,
        .molsysviewer-controls select,
        .molsysviewer-controls textarea,
        .molsysviewer-controls span {
            font-family: inherit;
        }
        .molsysviewer-controls,
        .molsysviewer-controls * {
            user-select: none;
            -webkit-user-select: none;
            -moz-user-select: none;
        }
        .molsysviewer-playback-settings {
            position: absolute;
            z-index: 2;
            box-sizing: border-box;
            padding: 10px;
            border: 1px solid rgba(255,255,255,0.2);
            border-radius: 8px;
            background: #222228;
            color: #f4f4f5;
            font: 12px/1.4 system-ui, sans-serif;
        }
        .molsysviewer-playback-settings:not([hidden]) {
            display: grid;
            gap: 8px;
        }
        .molsysviewer-playback-settings label {
            display: grid;
            gap: 2px;
        }
        .molsysviewer-playback-settings input,
        .molsysviewer-playback-settings button {
            font: inherit;
            color: inherit;
            background: #333338;
            border: 1px solid #74747b;
            border-radius: 4px;
            min-width: 0;
            padding: 4px;
        }
        .molsysviewer-playback-settings button {
            justify-self: end;
            padding-inline: 10px;
            cursor: pointer;
        }
        .molsysviewer-slider {
            background: transparent;
            height: 16px;
            border-radius: 999px;
            overflow: visible;
        }
        .molsysviewer-slider::-webkit-slider-runnable-track {
            background: rgba(200,200,200,0.35) !important;
            height: 16px;
            border-radius: 999px;
        }
        .molsysviewer-slider::-moz-range-track {
            background: rgba(200,200,200,0.35) !important;
            height: 16px;
            border-radius: 999px;
        }
        .molsysviewer-slider::-ms-track {
            background: rgba(200,200,200,0.35) !important;
            height: 16px;
            border-radius: 999px;
            border: none;
            color: transparent;
        }
        .molsysviewer-slider::-webkit-slider-thumb {
            -webkit-appearance: none !important;
            appearance: none !important;
            width: 16px;
            height: 16px;
            border-radius: 50% !important;
            background: rgb(80,80,80) !important;
            border: none !important;
            box-shadow: none !important;
            margin-top: 0px;
        }
        .molsysviewer-slider::-webkit-slider-thumb:hover,
        .molsysviewer-slider::-webkit-slider-thumb:active,
        .molsysviewer-slider::-webkit-slider-thumb:focus {
            background: rgb(80,80,80) !important;
            border: none !important;
            box-shadow: none !important;
        }
        .molsysviewer-slider::-moz-range-thumb {
            width: 16px;
            height: 16px;
            border-radius: 50% !important;
            background: rgb(80,80,80) !important;
            border: none !important;
        }
        .molsysviewer-slider::-moz-range-thumb:hover,
        .molsysviewer-slider::-moz-range-thumb:active,
        .molsysviewer-slider::-moz-range-thumb:focus {
            background: rgba(80,80,80,0.95) !important;
            border: none !important;
        }
        .molsysviewer-slider::-ms-thumb {
            width: 16px;
            height: 16px;
            border-radius: 50% !important;
            background: rgba(80,80,80,0.95) !important;
            border: none !important;
        }
        .molsysviewer-slider-minimal {
            background: transparent;
            height: 4px;
            border-radius: 999px;
            overflow: visible;
        }
        .molsysviewer-slider-minimal::-webkit-slider-runnable-track {
            background: rgba(255, 255, 255, 0.3) !important;
            height: 4px;
            border-radius: 999px;
        }
        .molsysviewer-slider-minimal::-moz-range-track {
            background: rgba(255, 255, 255, 0.3) !important;
            height: 4px;
            border-radius: 999px;
        }
        .molsysviewer-slider-minimal::-ms-track {
            background: rgba(255, 255, 255, 0.3) !important;
            height: 4px;
            border-radius: 999px;
            border: none;
            color: transparent;
        }
        .molsysviewer-slider-minimal::-webkit-slider-thumb {
            -webkit-appearance: none !important;
            appearance: none !important;
            width: 10px;
            height: 10px;
            border-radius: 50% !important;
            background: #ffffff !important;
            border: none !important;
            box-shadow: 0 1px 3px rgba(0,0,0,0.4) !important;
            margin-top: -3px;
            cursor: default;
        }
        .molsysviewer-slider-minimal::-webkit-slider-thumb:hover,
        .molsysviewer-slider-minimal::-webkit-slider-thumb:active {
            background: #ffffff !important;
            box-shadow: 0 1px 5px rgba(0,0,0,0.6) !important;
        }
        .molsysviewer-slider-minimal::-moz-range-thumb {
            width: 10px;
            height: 10px;
            border-radius: 50% !important;
            background: #ffffff !important;
            border: none !important;
            box-shadow: 0 1px 3px rgba(0,0,0,0.4) !important;
            cursor: default;
        }
        .molsysviewer-slider-minimal::-moz-range-thumb:hover,
        .molsysviewer-slider-minimal::-moz-range-thumb:active {
            background: #ffffff !important;
        }
        .molsysviewer-slider-minimal::-ms-thumb {
            width: 10px;
            height: 10px;
            border-radius: 50% !important;
            background: #ffffff !important;
            border: none !important;
            box-shadow: 0 1px 3px rgba(0,0,0,0.4) !important;
        }
        .molsysviewer-traj-capsule {
            height: 28px;
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 0 10px;
            background: rgba(18, 18, 22, 0.75);
            border: 1px solid rgba(255, 255, 255, 0.15);
            border-radius: 6px;
            box-sizing: border-box;
            min-width: 0;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25);
        }
    `;
    el.textContent = css;
};

export const buildControls = (
    c: MolSysViewerController, 
    model: any, 
    sendSync: SyncCallback,
    container: HTMLElement,
    onPopClick?: () => void,
    opts?: { initialHasTrajectory?: boolean; initialFrameCount?: number; popupButtonTitle?: string },
    onPanelPopClick?: () => void
) => {
    activeBuilds.get(container)?.();
    const release: Array<() => void> = [];
    const timers: Array<ReturnType<typeof setTimeout>> = [];
    const listen = (target: EventTarget, event: string, callback: EventListener, capture = false) => {
        target.addEventListener(event, callback, capture);
        release.push(() => target.removeEventListener(event, callback, capture));
    };
    const observe = (event: string, callback: () => void) => {
        model.on(event, callback);
        release.push(() => model.off?.(event, callback));
    };
    let refreshVisibility = () => {};
    const controlsMode = normalizeControlsMode(model.get("controls_mode"));
    const isCinema = controlsMode === "cinema";
    const isMinimal = controlsMode === "compact" || isCinema;

    const helpOverlay = new HelpOverlay(container);
    const refreshHostHelp = () => helpOverlay.setHostShortcuts(model.get("host_shortcuts"));
    refreshHostHelp();
    observe("change:host_shortcuts", refreshHostHelp);
    release.push(() => helpOverlay.dispose());
    c.setHelpOpener(() => helpOverlay.show());

    const onHelpKey = (ev: KeyboardEvent) => {
        if ((ev.composedPath()[0] as HTMLElement)?.closest?.("[data-molsysviewer-system-sync]")) return;
        if (ev.ctrlKey || ev.metaKey || ev.altKey || ev.isComposing || ev.repeat) return;
        if ((ev.target as HTMLElement)?.closest?.("input, textarea, [contenteditable]")) return;
        if (ev.key.toLowerCase() === "v") {
            ev.preventDefault();
            ev.stopPropagation();
            c.setCanvasVisibility(c.canvasHost.style.display === "none");
        } else if (ev.key.toLowerCase() === "h") {
            ev.preventDefault();
            ev.stopPropagation();
            helpOverlay.toggle();
        }
    };
    // Listen inside the canvas: notebook hosts can use a shadow root, which
    // retargets window events and hides the actual focused input/container.
    listen(container, "keydown", onHelpKey as EventListener, true);
    // A desktop WebEngine canvas can retain document-body focus. Only its
    // explicit native capabilities opt into this fallback; notebook views
    // continue to own keys solely within their own container/shadow root.
    listen(window, "keydown", ((ev: KeyboardEvent) => {
        if (ev.key.toLowerCase() !== "h") return;
        if (ev.target !== document.body && ev.target !== document.documentElement) return;
        const shortcuts = model.get("host_shortcuts");
        if (Array.isArray(shortcuts) && shortcuts.length) onHelpKey(ev);
    }) as EventListener, true);

    if (isCinema) {
        // Render a subtle, elegant, self-dismissing helper toast for accessibility
        const toast = document.createElement("div");
        toast.textContent = "Cinema Mode active. Press N/W for panels, H for help.";
        Object.assign(toast.style, {
            position: "absolute",
            bottom: "24px",
            left: "50%",
            transform: "translateX(-50%)",
            background: "rgba(18, 18, 22, 0.88)",
            color: "rgba(244, 244, 245, 0.95)",
            padding: "8px 16px",
            borderRadius: "999px",
            fontSize: "11px",
            fontWeight: "500",
            fontFamily: '"IBM Plex Sans", system-ui, sans-serif',
            border: "1px solid rgba(255, 255, 255, 0.12)",
            boxShadow: "0 8px 24px rgba(0, 0, 0, 0.35)",
            zIndex: "100",
            pointerEvents: "none",
            transition: "opacity 0.8s ease-in-out",
            opacity: "1",
        });
        container.appendChild(toast);
        release.push(() => toast.remove());

        timers.push(setTimeout(() => {
            toast.style.opacity = "0";
            timers.push(setTimeout(() => {
                toast.remove();
            }, 800));
        }, 3200));
    }

    injectStyles();

    let overlay: HTMLDivElement | undefined;
    if (!isCinema) {
        overlay = document.createElement("div");
        overlay.className = "molsysviewer-controls";
        overlay.style.position = "absolute";
        overlay.style.display = "flex";
        overlay.style.gap = "6px";
        overlay.style.zIndex = "10";
        overlay.style.pointerEvents = "none";
        overlay.style.flexWrap = "nowrap";
        overlay.style.maxWidth = "calc(100% - 12px)";
        overlay.style.opacity = "0"; // Reveal after initial trajectory state to avoid flash
        overlay.style.display = "none";
    }

    const panelModeStyle = (model.get("panel_mode_style") as string) || "drawer";


    const traj = document.createElement("div");
    traj.setAttribute("data-molsysviewer-trajectory-controls", "true");
    traj.style.display = "flex";
    traj.style.alignItems = "center";
    traj.style.gap = "6px";
    traj.style.pointerEvents = "auto";
    traj.style.marginLeft = isMinimal ? "0px" : "6px";
    traj.style.marginRight = isMinimal ? "10px" : "0px";
    traj.style.paddingLeft = "0px";
    traj.style.borderLeft = "0px";
    traj.style.display = "none";
    traj.style.position = "relative";
    traj.style.minWidth = "0";

    let currentStep = 1;
    let currentFps = 30;

    let btnPrev: HTMLButtonElement | undefined;
    let btnNext: HTMLButtonElement | undefined;

    const btnPlayPause = isMinimal
        ? makeMinimalTrajButton(`<polygon points="5,3 13,8 5,13" fill="currentColor"/>`, "Play Trajectory", async () => {
            const isPlaying = c.trajectory.getTrajectoryState().isPlaying;
            if (isPlaying) {
                await c.stopTrajectoryPlayback();
                sendSync({ op: "set_trajectory_playback", action: "stop" });
            } else {
                await c.playTrajectory({ fps: currentFps, step: currentStep });
                sendSync({
                    op: "set_trajectory_playback",
                    action: "play",
                    fps: currentFps,
                    step: currentStep,
                });
            }
          })
        : makeButton("▶ / ⏸", async () => {
            const isPlaying = c.trajectory.getTrajectoryState().isPlaying;
            if (isPlaying) {
                await c.stopTrajectoryPlayback();
                sendSync({ op: "set_trajectory_playback", action: "stop" });
            } else {
                await c.playTrajectory({ fps: currentFps, step: currentStep });
                sendSync({
                    op: "set_trajectory_playback",
                    action: "play",
                    fps: currentFps,
                    step: currentStep,
                });
            }
          });
    btnPlayPause.setAttribute("data-molsysviewer-trajectory-playback", "play");
    if (isMinimal) {
        btnPrev = makeMinimalTrajButton(`<rect x="3" y="3" width="2" height="10" fill="currentColor"/><polygon points="12,3 6,8 12,13" fill="currentColor"/>`, "Previous Step", () => {
            c.stepTrajectory(-currentStep);
            sendSync({ op: "step_trajectory", by: -currentStep });
        });
        btnNext = makeMinimalTrajButton(`<polygon points="4,3 10,8 4,13" fill="currentColor"/><rect x="11" y="3" width="2" height="10" fill="currentColor"/>`, "Next Step", () => {
            c.stepTrajectory(currentStep);
            sendSync({ op: "step_trajectory", by: currentStep });
        });
    } else {
        btnPlayPause.style.paddingTop = "0px";
        btnPlayPause.style.paddingBottom = "0px";
        btnPlayPause.style.lineHeight = "18px";
        btnPlayPause.style.minWidth = "28px";
        btnPlayPause.style.width = "28px";

        btnPrev = makeButton("−", () => {
            c.stepTrajectory(-currentStep);
            sendSync({ op: "step_trajectory", by: -currentStep });
        });
        btnNext = makeButton("+", () => {
            c.stepTrajectory(currentStep);
            sendSync({ op: "step_trajectory", by: currentStep });
        });
    }
    btnPrev?.setAttribute("data-molsysviewer-trajectory-step", "previous");
    btnNext?.setAttribute("data-molsysviewer-trajectory-step", "next");

    const slider = document.createElement("input");
    slider.setAttribute("data-molsysviewer-trajectory-frame", "true");
    slider.type = "range";
    slider.min = "0";
    slider.max = "0";
    slider.value = "0";
    slider.className = isMinimal ? "molsysviewer-slider-minimal" : "molsysviewer-slider";
    slider.style.width = isMinimal ? "100px" : "160px";
    slider.style.flex = isMinimal ? "0 1 100px" : "0 1 160px";
    slider.style.minWidth = "32px";
    slider.style.background = "transparent";
    slider.style.appearance = "none";
    (slider.style as any).WebkitAppearance = "none";
    (slider.style as any).MozAppearance = "none";
    slider.style.setProperty("accent-color", "transparent");
    slider.style.borderRadius = "999px";
    slider.style.overflow = "visible";
    
    const updateSliderBg = () => {
        if (isMinimal) {
            slider.style.background = "transparent";
        } else {
            const track = "rgba(200,200,200,0.35)";
            slider.style.background = track;
        }
    };
    slider.oninput = () => {
        const val = Number(slider.value);
        if (!Number.isFinite(val)) return;
        void c.setTrajectoryFrame(val);
        sendSync({ op: "set_trajectory_frame", index: val });
        updateSliderBg();
    };
    updateSliderBg();

    const label = document.createElement("span");
    label.setAttribute("data-molsysviewer-trajectory-label", "true");
    if (isMinimal) {
        label.style.color = "rgba(255, 255, 255, 0.85)";
        label.style.fontSize = "11px";
        label.style.fontFamily = '"IBM Plex Sans", system-ui, sans-serif';
        label.style.fontWeight = "600";
        label.style.minWidth = "42px";
        label.style.textAlign = "right";
    } else {
        label.style.color = "rgba(0,0,0,0.5)";
        label.style.fontSize = "11px";
        label.style.minWidth = "60px";
        label.style.textAlign = "center";
    }
    label.textContent = "0 / 0";

    if (isMinimal) {
        const trajCapsule = document.createElement("div");
        trajCapsule.className = "molsysviewer-traj-capsule";
        trajCapsule.appendChild(slider);
        trajCapsule.appendChild(label);

        traj.appendChild(trajCapsule);
        if (btnPrev) traj.appendChild(btnPrev);
        traj.appendChild(btnPlayPause);
        if (btnNext) traj.appendChild(btnNext);

    } else {
        if (btnPrev) traj.appendChild(btnPrev);
        traj.appendChild(btnPlayPause);
        if (btnNext) traj.appendChild(btnNext);
        traj.appendChild(slider);
        traj.appendChild(label);
    }

    const settings = document.createElement("form");
    settings.hidden = true;
    settings.setAttribute("aria-label", "Playback settings");
    settings.className = "molsysviewer-playback-settings";
    const timingInput = (labelText: string) => {
        const label = document.createElement("label");
        label.textContent = labelText;
        const input = document.createElement("input");
        input.type = "number";
        input.required = true;
        input.min = "1";
        input.max = String(Number.MAX_SAFE_INTEGER);
        input.step = "1";
        label.appendChild(input);
        settings.appendChild(label);
        return input;
    };
    const fpsInput = timingInput("Frames per second");
    const strideInput = timingInput("Structure stride");
    const applyTiming = document.createElement("button");
    applyTiming.type = "submit";
    applyTiming.textContent = "Apply";
    settings.appendChild(applyTiming);

    const placeSettings = () => {
        if (settings.hidden) return;
        const host = container.getBoundingClientRect();
        const trigger = settingsButton.getBoundingClientRect();
        const bar = traj.getBoundingClientRect();
        const width = Math.max(0, Math.min(198, container.clientWidth - 12));
        settings.style.width = `${width}px`;
        const left = Math.min(trigger.right - width, host.right - width - 6);
        settings.style.left = `${Math.max(host.left + 6, left) - bar.left}px`;
        const opensAbove = host.bottom - bar.bottom < settings.offsetHeight + 12 && bar.top > host.top;
        settings.style.top = opensAbove ? "" : "calc(100% + 6px)";
        settings.style.bottom = opensAbove ? "calc(100% + 6px)" : "";
    };
    const closeSettings = (restoreFocus = false) => {
        if (settings.hidden) return;
        if (restoreFocus) settingsButton.focus({ preventScroll: true });
        settings.hidden = true;
        settingsButton.setAttribute("aria-expanded", "false");
        refreshVisibility();
    };
    const settingsButton = makeMinimalTrajButton(
        '<path d="M2 4h12M2 8h12M2 12h12M6 2v4m4 0v4m-5 0v4"/>',
        "Playback settings",
        () => {
            if (!settings.hidden) {
                closeSettings();
                return;
            }
            fpsInput.value = String(currentFps);
            strideInput.value = String(currentStep);
            settings.hidden = false;
            settingsButton.setAttribute("aria-expanded", "true");
            refreshVisibility();
            fpsInput.focus({ preventScroll: true });
        },
    );
    settingsButton.setAttribute("aria-label", "Playback settings");
    settingsButton.setAttribute("aria-expanded", "false");
    traj.appendChild(settingsButton);
    traj.appendChild(settings);
    listen(settings, "keydown", (event => {
        if ((event as KeyboardEvent).key !== "Escape") return;
        event.preventDefault();
        event.stopPropagation();
        closeSettings(true);
    }));
    listen(document, "pointerdown", event => {
        const path = event.composedPath();
        if (!path.includes(settings) && !path.includes(settingsButton)) closeSettings();
    }, true);
    listen(settings, "submit", event => {
        event.preventDefault();
        const fps = fpsInput.valueAsNumber;
        const step = strideInput.valueAsNumber;
        if (!Number.isSafeInteger(fps) || fps < 1 || !Number.isSafeInteger(step) || step < 1) return;
        closeSettings(true);
        if (fps === currentFps && step === currentStep) return;
        const message = { op: "set_trajectory_playback", fps, step } as const;
        void c.handleMessage(message);
        sendSync(message);
    });

    let cinemaHotspot: HTMLDivElement | undefined;
    if (isCinema) {
        Object.assign(traj.style, {
            position: "absolute",
            bottom: "12px",
            left: "50%",
            maxWidth: "calc(100% - 12px)",
            transform: "translateX(-50%)",
            opacity: "0",
            display: "flex",
            alignItems: "center",
            gap: "6px",
            zIndex: "10",
            pointerEvents: "auto",
            transition: "transform 0.25s cubic-bezier(0.25, 0.8, 0.25, 1), opacity 0.2s ease",
        });

        const triggerArea = document.createElement("div");
        Object.assign(triggerArea.style, {
            position: "absolute",
            bottom: "0px",
            left: "0px",
            width: "100%",
            height: "56px",
            zIndex: "9",
            pointerEvents: "auto",
            background: "transparent",
        });

        cinemaHotspot = triggerArea;
        container.appendChild(triggerArea);
        container.appendChild(traj);
        release.push(() => triggerArea.remove(), () => traj.remove());
    } else if (overlay) {
        overlay.appendChild(traj);
    }

    let fullscreenBtn: HTMLButtonElement | null = null;

    if (controlsMode === "compact" && overlay) {
        const mkIcon = (svgInner: string, title: string, handler: () => void) => {
            const btn = makeViewportIconButton(svgInner, title, handler);
            overlay!.appendChild(btn);
            return btn;
        };

        mkIcon(VIEWPORT_ICON_PANEL, "Panel mode (N / W)", () => c.togglePanelMode());
        fullscreenBtn = mkIcon(VIEWPORT_ICON_FULLSCREEN, "Fullscreen", () => c.toggleFullscreen());
        if (onPopClick) mkIcon(VIEWPORT_ICON_POPUP, opts?.popupButtonTitle || "Open popup", onPopClick);
        mkIcon(VIEWPORT_ICON_HELP, "Help (H)", () => helpOverlay.toggle());
    } else if (overlay) {
        const mk = (label: string, handler: () => void) => {
            const b = makeButton(label, handler);
            b.style.pointerEvents = "auto";
            overlay!.appendChild(b);
            return b;
        };

        mk("Reset", async () => {
            await c.resetView();
            sendSync({ op: "reset_view" });
        });
        fullscreenBtn = mk("Full", () => c.toggleFullscreen());
        mk("Bg", async () => {
            await c.toggleBackground();
            sendSync({ op: "toggle_background", mode: c.isDarkMode ? "dark" : "light" });
        });
        mk("Spin", async () => {
            await c.toggleSpin();
            sendSync({ op: "toggle_spin", enable: c.isSpinActive });
        });
        mk("Swing", async () => {
            await c.toggleSwing();
            sendSync({ op: "toggle_swing", enable: c.isSwingActive });
        });
        
        if (onPopClick) mk(opts?.popupButtonTitle === "Close popup" ? "Close" : "Pop", onPopClick).title = opts?.popupButtonTitle || "Open popup";
        mk("Help", () => helpOverlay.toggle());
        if (panelModeStyle === "floating" || panelModeStyle === "floating-unified" || panelModeStyle === "integrated") {
            mk("Panel", () => c.togglePanelMode());
        }
    }

    let lastIsPlaying: boolean | null = null;
    let lastFps: number | undefined;
    let lastStep: number | undefined;
    const applyTrajectoryState = (state: ReturnType<typeof c.trajectory.getTrajectoryState>) => {
        if (state.fps !== undefined && state.fps !== lastFps) {
            lastFps = currentFps = state.fps;
        }
        if (state.step !== undefined && state.step !== lastStep) {
            lastStep = currentStep = state.step;
        }
        const frameCount = state.frameCount;
        const current = state.currentFrame;
        traj.style.display = frameCount > 1 ? "flex" : "none";
        slider.max = frameCount > 0 ? String(frameCount - 1) : "0";
        slider.value = String(Math.min(current, frameCount > 0 ? frameCount - 1 : 0));
        updateSliderBg();
        label.textContent = frameCount > 0 ? `${current + 1} / ${frameCount}` : "0 / 0";
        const disabled = !state.hasTrajectory || frameCount <= 1;
        if (disabled) closeSettings();
        const elsToDisable = [slider, btnPlayPause, settingsButton];
        if (btnPrev) elsToDisable.push(btnPrev);
        if (btnNext) elsToDisable.push(btnNext);
        elsToDisable.forEach(el => {
            (el as HTMLButtonElement | HTMLInputElement).disabled = disabled;
        });

        if (state.isPlaying !== lastIsPlaying) {
            lastIsPlaying = state.isPlaying;
            if (state.isPlaying) {
                if (isMinimal) {
                    btnPlayPause.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="pointer-events: none;"><rect x="4" y="3" width="2.5" height="10" fill="currentColor"/><rect x="9.5" y="3" width="2.5" height="10" fill="currentColor"/></svg>`;
                } else {
                    btnPlayPause.textContent = "⏸";
                }
                btnPlayPause.title = "Pause Trajectory";
            } else {
                btnPlayPause.setAttribute("data-molsysviewer-trajectory-playback", "play");
                if (isMinimal) {
                    btnPlayPause.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="pointer-events: none;"><polygon points="5,3 13,8 5,13" fill="currentColor"/></svg>`;
                } else {
                    btnPlayPause.textContent = "▶";
                }
                btnPlayPause.title = "Play Trajectory";
            }
        }
        if (overlay) {
            overlay.style.display = "flex";
        }
        refreshVisibility();
    };

    release.push(c.onTrajectoryState(applyTrajectoryState, { immediate: false }));
    // An empty view can open a popup before it receives a trajectory event.
    applyTrajectoryState(c.trajectory.getTrajectoryState());

    const hotspot = document.createElement("div");
    Object.assign(hotspot.style, {
        position: "absolute",
        width: "130px",
        height: "55px",
        zIndex: "9", // Below the overlay (10) so buttons receive clicks
        background: "transparent",
        pointerEvents: "auto",
        display: "none",
    });
    container.appendChild(hotspot);
    release.push(() => hotspot.remove(), () => overlay?.remove());

    const placeOverlay = () => {
        if (!overlay) return;
        const isFullscreen = !!document.fullscreenElement;
        const rawPos = isFullscreen
            ? model.get("controls_position_fullscreen")
            : model.get("controls_position");

        let use: string[] = ["top", "right"];
        if (Array.isArray(rawPos)) {
            use = rawPos;
        } else if (typeof rawPos === "string") {
            if (rawPos === "top-left") use = ["top", "left"];
            else if (rawPos === "top-right") use = ["top", "right"];
            else if (rawPos === "bottom-left") use = ["bottom", "left"];
            else if (rawPos === "bottom-center") use = ["bottom", "center"];
            else if (rawPos === "bottom-right") use = ["bottom", "right"];
        }

        const gap = isFullscreen ? "36px" : "12px";

        // Position overlay
        overlay.style.top = use.includes("top") ? gap : "";
        overlay.style.bottom = use.includes("bottom") ? gap : "";
        overlay.style.left = use.includes("left") ? gap : "";
        overlay.style.right = use.includes("right") ? gap : "";
        overlay.style.transform = "";

        if (use.includes("center")) {
            overlay.style.left = "50%";
            overlay.style.transform = "translateX(-50%)";
        }

        // Position hotspot to match the active corner
        hotspot.style.top = use.includes("top") ? "0" : "";
        hotspot.style.bottom = use.includes("bottom") ? "0" : "";
        hotspot.style.left = use.includes("left") ? "0" : "";
        hotspot.style.right = use.includes("right") ? "0" : "";
        hotspot.style.transform = "";

        if (use.includes("center")) {
            hotspot.style.left = "50%";
            hotspot.style.transform = "translateX(-50%)";
        }

        // Cover the actual controls (including trajectory), plus their margin.
        hotspot.style.width = `${Math.min(container.clientWidth, overlay.offsetWidth + 2 * parseFloat(gap))}px`;
        hotspot.style.height = `${overlay.offsetHeight + 2 * parseFloat(gap)}px`;
    };

    const updateFullscreenButtonState = () => {
        const isFullscreen = !!document.fullscreenElement;
        if (fullscreenBtn) {
            if (controlsMode === "compact") {
                const svg = fullscreenBtn.querySelector("svg");
                if (svg) {
                    const path = isFullscreen ? VIEWPORT_ICON_EXIT_FULLSCREEN : VIEWPORT_ICON_FULLSCREEN;
                    svg.innerHTML = path;
                }
                fullscreenBtn.title = isFullscreen ? "Exit Fullscreen" : "Fullscreen";
            } else {
                fullscreenBtn.textContent = isFullscreen ? "Exit" : "Full";
            }
        }
    };

    const revealArea = overlay ? hotspot : cinemaHotspot;
    if (revealArea) {
        const surface = overlay || traj;
        const visibility = new ControlsVisibility(container, surface, revealArea, () => ({
            visible: model.get("show_controls") !== false
                && (!!overlay || c.trajectory.getTrajectoryState().frameCount > 1),
            autohide: model.get("autohide_controls") !== false,
            scope: model.get("autohide_scope") || "controls",
            pinned: !settings.hidden,
            suppressed: helpOverlay.isVisible() || !!(c.sharedShell?.isVisible()
                && c.sharedShell.isExpanded && !c.sharedShell.isSplit && !c.sharedShell.isAmbient),
        }), isCinema ? {
            shown: "translateX(-50%) translateY(0)",
            hidden: "translateX(-50%) translateY(45px)",
        } : undefined);
        refreshVisibility = () => {
            // Keep the open editor above floating Studio when their bounds overlap.
            surface.style.zIndex = settings.hidden ? "10" : "19";
            placeOverlay();
            visibility.refresh();
            placeSettings();
        };
        release.push(() => visibility.dispose());
        const resizeObserver = new ResizeObserver(refreshVisibility);
        resizeObserver.observe(surface);
        resizeObserver.observe(container);
        release.push(() => resizeObserver.disconnect());
        listen(document, "fullscreenchange", () => {
            c.updateViewportBackground();
            updateFullscreenButtonState();
            refreshVisibility();
        });
        for (const trait of ["controls_position", "controls_position_fullscreen", "show_controls", "autohide_controls", "autohide_scope"]) {
            observe(`change:${trait}`, refreshVisibility);
        }
        helpOverlay.onVisibilityChange = refreshVisibility;
        release.push(c.registerLayoutChangeListener(refreshVisibility));
        updateFullscreenButtonState();
        refreshVisibility();
    }
    if (cinemaHotspot) {
        cinemaHotspot.setAttribute("aria-label", "Show trajectory controls");
        hotspot.style.display = "none";
    }
    activeBuilds.set(container, () => {
        for (const timer of timers) clearTimeout(timer);
        for (const cleanup of release) cleanup();
    });

    return overlay;
};
import type { PopupTarget } from "../messages/popup-channel";

/** Local controls shared by the canvas and detached Studio headers. */
export function mountPopupTarget(header: HTMLElement, read: () => PopupTarget | undefined) {
    const label = document.createElement("span");
    label.setAttribute("role", "status");
    label.style.cssText = "flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap";
    const select = document.createElement("select");
    select.setAttribute("aria-label", "Window target");
    for (const [key, text] of [["pin", "Pin to view"], ["follow", "Follow active view"]]) {
        const option = document.createElement("option");
        option.value = key;
        option.textContent = text;
        select.append(option);
    }
    const show = document.createElement("button");
    show.type = "button";
    show.textContent = "Show this view";
    show.onclick = () => read()?.show();
    select.onchange = () => read()?.select(select.value === "follow" ? "follow" : "pin");
    header.append(label, select, show);
    return () => {
        const target = read();
        if (!target) return;
        const { collection, title, active, policy, canFollow } = target;
        select.value = policy;
        select.options[1].disabled = !canFollow;
        show.hidden = title === active;
        label.textContent = [collection, title, ...(show.hidden ? [] : ["Active tab " + active])].join(" · ");
        header.setAttribute("aria-label", label.textContent + " · " + select.selectedOptions[0].text);
        document.title = header.getAttribute("aria-label")!;
    };
}
