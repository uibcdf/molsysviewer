import { medianOrNull as median } from "./summary-statistics.js";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { createReadStream, readdirSync, readFileSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { chromium } from "playwright";
import { fixtureEnvironment, withFixtureWorkspace } from "../e2e/fixture-workspace.js";

type RepresentativeHarness = Pick<
    typeof import("../e2e/harness"),
    "createController" | "profileRepresentativeArrayNativeLoad" | "profileTrajectoryWindow"
>;

const __dirname = dirname(fileURLToPath(import.meta.url));
const CASE = process.env.MOLSYSVIEWER_SCALE_CASE ?? "small";
const STRUCTURES = Number(process.env.MOLSYSVIEWER_SCALE_STRUCTURES ?? "1");
const PYTHON = process.env.PYTHON ?? "python";
const FIXTURES = process.env.MOLSYSVIEWER_SCALE_FIXTURES;
const WINDOW_ONLY = process.env.MOLSYSVIEWER_SCALE_WINDOW === "1";
const EMITTER = resolve(__dirname, "../../../../devtools/benchmarks/representative_scale_gate.py");
const MATRIX = (process.env.MOLSYSVIEWER_SCALE_MATRIX ?? `${CASE}:${STRUCTURES}`)
    .split(",")
    .filter(Boolean)
    .map(item => {
        const [caseName, structuresText] = item.split(":");
        const structures = Number(structuresText);
        if (!caseName || !Number.isInteger(structures) || structures <= 0) {
            throw new Error(`invalid representative-scale matrix item ${JSON.stringify(item)}`);
        }
        return { caseName, structures };
    });

type ProcessMemory = { totalMb: number; gpuMb: number; rendererMb: number };
type RetentionProbe = { retired: Record<string, WeakRef<object>>; __controller: object };

function processTreeMemory(rootPid: number): ProcessMemory | null {
    try {
        const pending = [rootPid];
        const seen = new Set<number>();
        let total = 0;
        let gpu = 0;
        let renderer = 0;
        while (pending.length) {
            const pid = pending.pop()!;
            if (seen.has(pid)) continue;
            seen.add(pid);
            // Chrome can spawn subprocesses from threads other than the leader.
            const tasks = `/proc/${pid}/task`;
            for (const tid of readdirSync(tasks)) {
                try {
                    const children = readFileSync(`${tasks}/${tid}/children`, "utf8").trim();
                    if (children) pending.push(...children.split(/\s+/).map(Number));
                } catch (error) {
                    if ((error as NodeJS.ErrnoException).code !== "ENOENT") throw error;
                }
            }
            const residentPages = Number(readFileSync(`/proc/${pid}/statm`, "utf8").split(/\s+/)[1]);
            const rss = residentPages * 4096;
            const command = readFileSync(`/proc/${pid}/cmdline`, "utf8").replaceAll("\0", " ");
            total += rss;
            if (command.includes("--type=gpu-process")) gpu += rss;
            if (command.includes("--type=renderer")) renderer += rss;
        }
        const mib = 1024 * 1024;
        return { totalMb: total / mib, gpuMb: gpu / mib, rendererMb: renderer / mib };
    } catch {
        return null;
    }
}

async function runCase(
    browser: Awaited<ReturnType<typeof chromium.connect>>,
    browserPid: number,
    caseName: string,
    structures: number,
    fixtureDir: string,
) {
    if (FIXTURES) {
        if (!/^[a-z]+$/.test(caseName)) throw new Error("Invalid shared fixture name");
        fixtureDir = join(FIXTURES, caseName);
    } else {
        const emitted = spawnSync(PYTHON, [
            EMITTER,
            "--case", caseName,
            "--structures", String(structures),
            "--emit-directory", fixtureDir,
        ], { encoding: "utf8", env: fixtureEnvironment(fixtureDir) });
        if (emitted.status !== 0) {
            throw new Error(`representative fixture generation failed:\n${emitted.stderr || emitted.stdout}`);
        }
    }
    const checksums = FIXTURES
        ? readFileSync(join(fixtureDir, "SHA256SUMS"), "utf8").split("\n") : undefined;
    const checkedFile = (name: string) => {
        const bytes = readFileSync(join(fixtureDir, name));
        const sha256 = createHash("sha256").update(bytes).digest("hex");
        if (checksums && !checksums.includes(`${sha256}  ${name}`)) {
            throw new Error(`Shared fixture checksum mismatch for ${name}`);
        }
        return { name, bytes: bytes.length, sha256 };
    };
    const manifestFile = checkedFile("manifest.json");
    const manifest = JSON.parse(readFileSync(join(fixtureDir, manifestFile.name), "utf8"));
    if (manifest.schema_version !== 1 || manifest.case !== caseName || manifest.structures !== structures ||
        manifest.metadata !== "metadata.json" || !Array.isArray(manifest.arrays) ||
        !manifest.arrays.length || manifest.arrays.some((name: unknown, i: number) => name !== `array-${i}.bin`)) {
        throw new Error("Unexpected representative fixture manifest");
    }
    const pythonPreparation = { ...manifest, reused: Boolean(FIXTURES), manifestSha256: manifestFile.sha256 };
    const files: string[] = [manifest.metadata, ...manifest.arrays];
    const fixtureFiles = files.map(checkedFile);
    const server = createServer((request, response) => {
        if (WINDOW_ONLY && request.url === "/") {
            response.writeHead(200, { "Content-Type": "text/html" }).end("<!doctype html>");
            return;
        }
        const [filename, query] = (request.url ?? "").slice(1).split("?");
        if (!files.includes(filename)) {
            response.writeHead(404).end();
            return;
        }
        const path = join(fixtureDir, filename);
        if (WINDOW_ONLY && manifest.arrays.includes(filename)) {
            const extent = statSync(path).size;
            const range = /^bytes=(\d+)-(\d+)$/.exec(request.headers.range ?? "");
            const start = Number(range?.[1]), end = Number(range?.[2]);
            if (!range || start > end || end >= extent || end - start + 1 !== extent / structures) {
                response.writeHead(416).end();
                return;
            }
            response.writeHead(206, {
                "Content-Type": "application/octet-stream",
                "Content-Length": end - start + 1,
                "Content-Range": `bytes ${start}-${end}/${extent}`,
                "Cache-Control": "no-store",
            });
            if (query === "hold") {
                response.setTimeout(5000, () => response.destroy());
                response.flushHeaders();
            } else {
                createReadStream(path, { start, end }).pipe(response);
            }
            return;
        }
        response.writeHead(200, {
            "Content-Type": filename.endsWith(".json") ? "application/json" : "application/octet-stream",
            "Content-Length": statSync(path).size,
            "Cache-Control": "no-store",
            "Access-Control-Allow-Origin": "*",
        });
        createReadStream(path).pipe(response);
    });
    await new Promise<void>((resolveReady, reject) => {
        server.once("error", reject);
        server.listen(0, "127.0.0.1", resolveReady);
    });
    const address = server.address();
    if (!address || typeof address === "string") throw new Error("benchmark server has no port");
    const base = `http://127.0.0.1:${address.port}`;

    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    const processMemoryBefore = WINDOW_ONLY ? null : processTreeMemory(browserPid);
    let processMemoryPeak = processMemoryBefore;
    let samples = 0;
    let missed = 0;
    const memorySampler = WINDOW_ONLY ? undefined : setInterval(() => {
        const sample = processTreeMemory(browserPid);
        if (!sample) { missed++; return; }
        samples++;
        if (!processMemoryPeak || sample.totalMb > processMemoryPeak.totalMb) {
            processMemoryPeak = sample;
        }
    }, 100);
    let output: Record<string, unknown> | undefined;
    let afterDispose: ProcessMemory | null = null;
    try {
        if (WINDOW_ONLY) await page.goto(base);
        else await page.setContent('<div id="root" style="width:1280px;height:900px"></div>');
        await page.addScriptTag({ path: resolve(__dirname, "../e2e/harness.bundle.js") });
        await page.waitForFunction(() => Boolean(
            (window as Window & { Harness?: RepresentativeHarness }).Harness,
        ));
        const urls = {
            metadataUrl: `${base}/${manifest.metadata}`,
            arrayUrls: manifest.arrays.map((name: string) => `${base}/${name}`),
        };
        if (WINDOW_ONLY) {
            const result = await page.evaluate(({ metadataUrl, arrayUrls }) =>
                window.Harness!.profileTrajectoryWindow(metadataUrl, arrayUrls), urls);
            // Independent file slices check every returned plane, including hits.
            for (const [i, name] of manifest.arrays.entries()) {
                const source = readFileSync(join(fixtureDir, name));
                const size = source.byteLength / structures;
                for (const { index, hashes } of result.observations) {
                    const expected = source.subarray(index * size, (index + 1) * size);
                    if (hashes[i] !== createHash("sha256").update(expected).digest("hex")) {
                        throw new Error(`Window bytes differ from ${name} at source index ${index}`);
                    }
                }
            }
            console.log(JSON.stringify({
                schemaVersion: 1, case: caseName, structures, pythonPreparation, fixtureFiles,
                window: result, browserVersion: browser.version(),
            }));
            return;
        }
        const cdp = await page.context().newCDPSession(page);
        const collect = async () => {
            await cdp.send("HeapProfiler.collectGarbage");
            return cdp.send("Runtime.getHeapUsage");
        };
        const beforeController = await collect();
        const report = await page.evaluate(async ({ metadataUrl, arrayUrls }) => {
            const harness = (window as Window & { Harness?: RepresentativeHarness }).Harness!;
            const longTasksMs: number[] = [];
            const observer = new PerformanceObserver(list => {
                for (const entry of list.getEntries()) longTasksMs.push(entry.duration);
            });
            observer.observe({ type: "longtask" });
            const controller = await harness.createController("root");
            const measured = await harness.profileRepresentativeArrayNativeLoad(
                controller, metadataUrl, arrayUrls,
            );
            const gl = (controller as any).plugin.canvas3d?.webgl.gl as WebGLRenderingContext | undefined;
            if (!gl) throw new Error("Measured Mol* canvas has no WebGL context");
            const debug = gl.getExtension("WEBGL_debug_renderer_info");
            const rendering = {
                userAgent: navigator.userAgent,
                devicePixelRatio,
                renderer: gl.getParameter(debug ? debug.UNMASKED_RENDERER_WEBGL : gl.RENDERER),
                vendor: gl.getParameter(debug ? debug.UNMASKED_VENDOR_WEBGL : gl.VENDOR),
                webglVersion: gl.getParameter(gl.VERSION),
                shadingLanguageVersion: gl.getParameter(gl.SHADING_LANGUAGE_VERSION),
                identification: debug ? "unmasked" : "standard masked parameters; driver identity unavailable",
            };
            for (const entry of observer.takeRecords()) longTasksMs.push(entry.duration);
            observer.disconnect();
            const structure = controller.getStructureData();
            const model = structure?.models[0];
            const axis = model?.atomicConformation.x;
            if (!structure || !model || !ArrayBuffer.isView(axis)) throw new Error("Missing final coordinate axis");
            (window as Window & Partial<RetentionProbe>).retired = {
                controller: new WeakRef(controller), structure: new WeakRef(structure),
                model: new WeakRef(model), axis: new WeakRef(axis), buffer: new WeakRef(axis.buffer),
            };
            controller.dispose();
            return { ...measured, rendering, longTasksMs, trackedBufferBytes: axis.buffer.byteLength };
        }, urls);
        const times = report.timingsMs;
        if (times.firstVisible < times.molstarLoadCommit ||
            times.frameChanges.some((ms, i) => ms < times.frameChangeCommits[i]) ||
            times.representationReplacementVisible < times.representationReplacementCommit) {
            throw new Error("Draw attributed before its command completed");
        }
        // Collect outside the evaluation that held the controller and its inputs.
        await page.waitForTimeout(100);
        const retained = () => page.evaluate(() => {
            const probe = window as Window & Partial<RetentionProbe>;
            return Object.entries(probe.retired!).filter(([, ref]) => ref.deref()).map(([name]) => name);
        });
        // createController leaves an explicit reference for other E2E actions.
        // Measure that control separately from the retired, unowned instance.
        const pinnedHeap = await collect();
        const pinned = await retained();
        await page.evaluate(() => {
            const probe = window as Window & Partial<RetentionProbe>;
            if (probe.__controller !== probe.retired!.controller.deref()) throw new Error("Wrong harness owner");
            delete probe.__controller;
        });
        const afterController = await collect();
        afterDispose = processTreeMemory(browserPid);
        const survivors = await retained();
        const afterHeap = await page.evaluate(() => (performance as any).memory?.usedJSHeapSize);
        await page.evaluate(() => document.getElementById("root")!.remove());
        await page.waitForTimeout(100);
        const detachedHeap = await collect();
        const detached = await retained();
        const positions = times.frameFirstVisits.map((_, index) => index);
        const unvisitedPositions = positions.filter(
            index => times.frameFirstVisits[index],
        );
        const revisitedPositions = positions.filter(
            index => !times.frameFirstVisits[index],
        );
        const unvisitedFrames = unvisitedPositions.map(
            index => times.frameChanges[index],
        );
        const timingsMs = {
            ...times,
            unvisitedFrameMedian: median(unvisitedFrames),
            unvisitedFrameMax: unvisitedFrames.length ? Math.max(...unvisitedFrames) : null,
            revisitedFrameMedian: median(revisitedPositions.map(i => times.frameChanges[i])),
            unvisitedFrameCommitMedian: median(unvisitedPositions.map(i => times.frameChangeCommits[i])),
            revisitedFrameCommitMedian: median(revisitedPositions.map(i => times.frameChangeCommits[i])),
        };
        output = {
            schemaVersion: 2,
            drawCriterion: "fresh didDraw after command resolution with empty commit queue and matching source positions",
            case: caseName,
            structures,
            pythonPreparation,
            fixtureFiles,
            browser: {
                ...report, timingsMs, pinned, survivors, detached,
                jsHeapMb: { ...report.jsHeapMb, afterDispose: afterHeap == null ? null : afterHeap / 2 ** 20 },
                collectedHeapBytes: { beforeController, pinnedHeap, afterController, detachedHeap },
            },
            limitations: [
                "JS heap excludes Mol* native, WebGL and GPU allocations; process-tree RSS is reported separately.",
                "SwiftShader process RSS is not hardware-GPU VRAM evidence.",
                "Fixture generation is MolSysMT-owned and reported separately.",
            ],
        };
    } finally {
        clearInterval(memorySampler);
        try {
            await page.close();
        } finally {
            await new Promise<void>(resolveClosed => server.close(() => resolveClosed()));
        }
    }
    if (!output) throw new Error("representative scale case produced no report");
    output.browserProcessRssMb = {
        before: processMemoryBefore,
        peak: processMemoryPeak,
        sampleIntervalMs: 100, samples, missed,
        afterDispose,
        afterPageClose: processTreeMemory(browserPid),
    };
    console.log(JSON.stringify(output));
}

async function run() {
    const browserServer = await chromium.launchServer({
        headless: true,
        executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
        args: [
            "--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader", "--enable-precise-memory-info",
            "--js-flags=--expose-gc",
        ],
    });
    const browser = await chromium.connect(browserServer.wsEndpoint());
    try {
        const pid = browserServer.process().pid;
        if (!pid) throw new Error("Browser process unavailable");
        for (const { caseName, structures } of MATRIX) {
            await withFixtureWorkspace("representative-scale", directory =>
                runCase(browser, pid, caseName, structures, directory));
        }
    } finally {
        await browser.close();
        await browserServer.close();
    }
}

run().catch(error => {
    console.error(error);
    process.exit(1);
});
