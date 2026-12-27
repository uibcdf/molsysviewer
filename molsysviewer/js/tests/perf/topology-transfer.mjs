/** Isolate browser main-thread decode after receipt, before Mol* creation. */
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

import { build } from "esbuild";
import { chromium } from "playwright";

const directory = process.argv[2];
const { outputFiles } = await build({
    entryPoints: [fileURLToPath(new URL("../../src/messages/typed-topology.ts", import.meta.url))],
    bundle: true, write: false, format: "iife", globalName: "Topology",
});
const browser = await chromium.launch({ executablePath: process.env.PW_CHROMIUM_BIN });
try {
    const page = await browser.newPage();
    // Serve only the four local files without creating a network listener.
    const names = ["v1.json", "v2.json", "lengths.json", "columns.bin"];
    await page.route("**/*", async route => {
        const name = new URL(route.request().url()).pathname.slice(1);
        if (!name) return route.fulfill({ body: "<html></html>", contentType: "text/html" });
        if (!names.includes(name)) return route.abort();
        return route.fulfill({ body: await readFile(join(directory, name)) });
    });
    await page.goto("http://topology.invalid/");
    await page.addScriptTag({ content: outputFiles[0].text });
    const receipt = await page.evaluate(async () => {
        const [v1, v2, lengths, bytes] = await Promise.all([
            fetch("v1.json").then(r => r.text()), fetch("v2.json").then(r => r.text()),
            fetch("lengths.json").then(r => r.json()), fetch("columns.bin").then(r => r.arrayBuffer()),
        ]);
        let offset = 0;
        const buffers = lengths.map(size => {
            const view = new DataView(bytes.slice(offset, offset + size));
            offset += size;
            return view;
        });
        if (offset !== bytes.byteLength) throw new Error("Column byte count differs");
        function compare(a, b, path) {
            if (a === b) return;
            if (!a || !b || typeof a !== "object" || typeof b !== "object") throw new Error(path);
            if (Array.isArray(a)) {
                if (!Array.isArray(b) || a.length !== b.length) throw new Error(path);
                for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) throw new Error(path + "[" + i + "]");
                return;
            }
            const keys = Object.keys(a);
            if (keys.length !== Object.keys(b).length) throw new Error(path);
            for (const k of keys) compare(a[k], b[k], path + "." + k);
        }
        const samples = [];
        for (let i = 0; i < 3; i++) {
            const results = {}, ms = {};
            for (const version of (i === 1 ? [2, 1] : [1, 2])) {
                const start = performance.now();
                if (version === 1) {
                    results[1] = JSON.parse(v1);
                } else {
                    const { topology } = JSON.parse(v2);
                    results[2] = window.Topology.decodeTypedTopology(topology, buffers, topology.rows.atom);
                    if (!results[2].bonds) delete results[2].bonds;
                }
                ms[version] = performance.now() - start;
            }
            compare(results[1], results[2], "topology");
            samples.push(ms);
        }
        return { equal: true, decode_ms: samples };
    });
    console.log(JSON.stringify({ chrome: browser.version(), ...receipt }));
} finally {
    await browser.close();
}
