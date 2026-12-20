import path from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";
import { molstarCompatibilityPlugin } from "./molstar-compatibility.mjs";

const root = fileURLToPath(new URL("..", import.meta.url));
if (process.argv.length !== 3) throw new Error("Pass a disposable output directory under molsysviewer/js.");
const output = path.resolve(process.argv[2]);
const relative = path.relative(root, output);
if (!relative || relative.startsWith("..") || path.isAbsolute(relative)) {
    throw new Error("The Node probe must resolve the dependencies of the JavaScript checkout.");
}
for (const [name, entry, globalName] of [
    ["harness.bundle.js", "tests/e2e/harness.ts", "Harness"],
    ["wall-transfer-native.js", "tests/perf/wall-transfer-native.ts", "WallTransfer"],
]) {
    await build({
        absWorkingDir: root, entryPoints: [entry], format: "iife", globalName,
        outfile: path.join(output, name), bundle: true, plugins: [molstarCompatibilityPlugin()],
    });
}
await build({
    absWorkingDir: root, entryPoints: ["tests/perf/wall-transfer.probe.ts"], platform: "node",
    format: "esm", outfile: path.join(output, "wall-transfer.probe.mjs"),
    bundle: true, external: ["playwright", "chromium-bidi/*"],
});
