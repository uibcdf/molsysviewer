import { withFixtureWorkspace, fixtureEnvironment } from "./fixture-workspace";
import { execFileSync, spawn } from "node:child_process";
import process from "node:process";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium as playwrightChromium, type BrowserServer } from "playwright";
import { e2eLaunchOptions, failOrExplicitlySkip } from "./e2e-browser";

const __dirname = dirname(fileURLToPath(import.meta.url));
const SUITES = [
    "context-menu",
    "native-picking-readiness",
    "controls-visibility",
    "canvas-popup-mirror",
    "studio-usability",
    "studio-live-capture",
    "studio-image-export",
    "studio-illumination",
    "box-trajectory",
    "trajectory-comparison",
    "moving-state-capture",
    "moving-capture-lifecycle",
    "popup-scene-bootstrap",
    "studio-list-workflows",
    "annotations-interaction",
    "annotations-subpanel",
    "array-native-load",
    "source-atom-indices",
    "coordinate-edits",
    "composite-load",
    "popup-channel",
    "endpoint-lifecycle",
    "panel-popup-welcome",
    "structure-data-relay",
    "widget-seam",
    "initial-welcome",
    "broken-anchors",
    "export-replay",
    "exported-page-colour",
    "exported-page-framing",
    "global-reprs-across-loads",
    "group-panel-interaction",
    "hierarchy-interaction",
    "history-coalescing",
    "measurements-interaction",
    "font-atlas-uploads",
    "datacard-lifecycle",
    "measures-subpanel",
    "interactions-subpanel",
    "interactions-geometry",
    "interactions-calculation",
    "range-selection",
    "qt-live-reload",
    "region-hide",
    "region-subpanel",
    "remote-client-rendering",
    "remote-input",
    "remote-session",
    "selection-subpanel",
    "layers-subpanel",
    "shape-trajectory",
    "channel-profile",
    "shapes-subpanel",
    "workflow-integration",
    "scientific-workflow",
    "scene-contracts",
    "scene-object-identity",
    "scene-object-panel-roundtrip",
    "bioassembly-chain-identity",
    "trajectory-plot",
    "movie-playback",
    "movie-seek",
    "movie-legacy",
    "movie-export",
    "movie-appearance",
    "movie-studio",
    "movie-web",
    "movie-composition",
    "movie-story",
] as const;
const SERVER_GPU_SUITES = new Set<string>(["remote-session"]);
const REMOTE_SUITES = new Set<string>(["remote-client-rendering", "remote-input", "remote-session"]);

function suitesForLane(argument: string | undefined): readonly string[] {
    const lane = argument ?? "--lane=all";
    if (lane === "--lane=all") return SUITES;
    if (lane === "--lane=core") return SUITES.filter(suite => !REMOTE_SUITES.has(suite));
    if (lane === "--lane=portable") return SUITES.filter(suite => !SERVER_GPU_SUITES.has(suite));
    if (lane === "--lane=remote-portable") {
        return SUITES.filter(suite => REMOTE_SUITES.has(suite) && !SERVER_GPU_SUITES.has(suite));
    }
    if (lane === "--lane=server-gpu") return SUITES.filter(suite => SERVER_GPU_SUITES.has(suite));
    throw new Error(`unknown E2E lane ${lane}; choose --lane=all, --lane=core, --lane=portable, --lane=remote-portable or --lane=server-gpu`);
}

function runSuite(name: string, endpoint: string, workspace: string): Promise<void> {
    const defaultTimeoutMs = Number(process.env.E2E_SUITE_TIMEOUT_MS ?? 180_000);
    // These integrated entries receive several independent real Python/Mol*
    // workflows. Keep each operation's own deadlines, all other suite budgets
    // and any explicit caller override unchanged.
    const integratedBudgets: Readonly<Record<string, number>> = {
        "controls-visibility": 300_000,
        // The unchanged mirror completes locally in 210s. Hosted receiving
        // reaches its native-picking milestone only at 284s, before its Dock
        // and stopped-trajectory checks, so the former 300s aggregate cap
        // retires a progressing workflow. Keep all operation deadlines and
        // bound this complete scientific workflow independently (#244).
        "canvas-popup-mirror": 480_000,
        "studio-usability": 360_000,
        // The unchanged persistent owner completes its primary, popup and
        // detached state/session roundtrips in 321s with Mol* 5.13.1 at 8 CPU/
        // 4 GiB, before its final camera/cancellation controls. Bound that whole
        // workflow separately from PNG/layout; retain every operation deadline.
        "studio-live-capture": 600_000,
        // Eight native high-quality image passes plus two live Python Views
        // take 172s at 8 CPU/4 GiB. Bound the complete workflow separately;
        // each individual PNG still has its original operation deadline.
        "studio-image-export": 240_000,
        // The complete saved-list workflow takes 291s at 4 CPU/4 GiB.
        // Its 180s budget retired a progressing run after annotation creation.
        "studio-list-workflows": 360_000,
        // The complete 5.13.1 entry takes 198s at 4 CPU/4 GiB: six moving
        // captures, the stopped empty frame and two native camera/image/pick
        // projections. The old 180s cap retires a progressing fifth/sixth
        // capture (#399, controls 979/982). Keep every operation deadline.
        "moving-state-capture": 300_000,
        // Two independently initialized molecular fixtures receive owner
        // retirement/transport loss, then dynamic freeze/pending View close.
        // The unchanged workflow completes in 169s; a colder 180s attempt
        // reaches the second fixture but is cut before completion (#397).
        // Keep all readiness and product-operation deadlines unchanged.
        "moving-capture-lifecycle": 240_000,
        // Ten calculated families, original/recovered scenes and periodic
        // controls create 22 real controllers. Mol* 5.13.1/SwiftShader takes
        // 236s at 8 CPU/4 GiB; the prior 5.4.1 control already took 179s.
        // This bounds the integrated suite, without changing any operation TTL.
        "interactions-geometry": 360_000,
        // The scope controls and first 16 variants took the full 180s in CI
        // before the final water-bridge variant reached its controls.
        "interactions-calculation": 240_000,
        // Composition makes 16 native 720p captures across ZIP, MP4 and
        // layout-refusal controls. The 15s allowance for each capture alone
        // totals 240s. Leave room for startup, encoding and decoded pixels.
        "movie-composition": 300_000,
        // Three real encoders, independent recovery and complete offline seeks.
        "movie-story": 360_000,
    };
    const timeoutMs = process.env.E2E_SUITE_TIMEOUT_MS === undefined
        ? integratedBudgets[name] ?? defaultTimeoutMs : defaultTimeoutMs;
    return new Promise((resolveSuite, rejectSuite) => {
        const scopedArguments = name === "studio-usability" ? ["--layout-only"] : [];
        const child = spawn(process.execPath, [resolve(__dirname, `${name}.e2e.js`), ...scopedArguments], {
            env: { ...fixtureEnvironment(workspace), E2E_WS_ENDPOINT: endpoint },
            stdio: "inherit",
        });
        let timedOut = false;
        const timeout = setTimeout(() => {
            timedOut = true;
            child.kill("SIGKILL");
        }, timeoutMs);
        child.once("error", error => {
            clearTimeout(timeout);
            rejectSuite(error);
        });
        child.once("exit", (code, signal) => {
            clearTimeout(timeout);
            if (timedOut) {
                rejectSuite(new Error(`${name} exceeded ${timeoutMs} ms`));
                return;
            }
            if (code === 0) {
                resolveSuite();
                return;
            }
            rejectSuite(new Error(`${name} failed with code ${code ?? "null"}${signal ? ` (${signal})` : ""}`));
        });
    });
}

function checkoutIdentity() {
    // A copied test tree may be inside a different repository.
    const root = resolve(__dirname, "../../../..");
    const git = (...args: string[]) => execFileSync("git", args, {
        cwd: root, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"],
    }).trim();
    try {
        if (git("rev-parse", "--show-toplevel") === root) {
            return { head: git("rev-parse", "HEAD"), trackedChanges: !!git("status", "--porcelain", "-uno") };
        }
    } catch { /* Installed or exported sources may have no Git metadata. */ }
    return { head: null, trackedChanges: null };
}

async function run(workspace: string): Promise<void> {
    const laneSuites = suitesForLane(process.argv[2]);
    const selection = process.argv.find(argument => argument.startsWith("--suites="))?.slice("--suites=".length).split(",");
    if (selection && (selection.some(name => !laneSuites.includes(name)) || new Set(selection).size !== selection.length)) {
        throw new Error("--suites must name distinct suites included in the selected lane");
    }
    const suites = selection ? laneSuites.filter(name => selection.includes(name)) : laneSuites;
    console.log("[E2E checkout]", JSON.stringify(checkoutIdentity()));
    let server: BrowserServer;
    try {
        server = await playwrightChromium.launchServer(e2eLaunchOptions());
    } catch (error) {
        failOrExplicitlySkip("shared Chromium launch failed", error);
    }

    try {
        for (const [index, suite] of suites.entries()) {
            console.log(`[E2E runner:${process.argv[2] ?? "--lane=all"}] ${index + 1}/${suites.length} ${suite}`);
            await runSuite(suite, server.wsEndpoint(), workspace);
        }
        console.log(`[E2E runner:${process.argv[2] ?? "--lane=all"}] ${suites.length}/${suites.length} suites passed`);
    } finally {
        await server.close();
    }
}

withFixtureWorkspace("run", run).catch(error => {
    console.error(error);
    process.exit(1);
});
