import assert from "node:assert";
import { execFileSync } from "node:child_process";
import process from "node:process";
import { chromium } from "./e2e-browser";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const PDB_TEXT = `
ATOM      1  N   GLY A   1      11.104  13.207   8.551  1.00 20.00           N
ATOM      2  CA  GLY A   1      12.560  13.329   8.276  1.00 20.00           C
END
`;

async function run() {
    const browser = await chromium.launch({
        headless: true,
        executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
        chromiumSandbox: false,
        args: [
            "--use-gl=angle",
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-dev-shm-usage",
        ],
    } as any);
    const page = await browser.newPage();
    await page.route("http://molsysviewer.test/", route => route.fulfill({
        contentType: "text/html",
        body: '<div id="root" style="width:800px;height:600px"></div>',
    }));
    await page.goto("http://molsysviewer.test/", { waitUntil: "networkidle" });
    await page.addScriptTag({ path: resolve(__dirname, "harness.bundle.js") });

    const result = await page.evaluate(async pdb => {
        const harness = (window as any).Harness;
        const controller = await harness.createController("root");
        await controller.handleMessage({ op: "load_structure_from_string", data: pdb, format: "pdb", label: "identity" });
        await controller.handleMessage({
            op: "add_sphere",
            options: { center: [11.1, 13.2, 8.5], radius: 1.5, color: 0x00ff00, alpha: 1, tag: "site1" },
        });
        await controller.handleMessage({
            op: "add_label",
            tag: "site1",
            options: { text: "site", tag: "site1", atom_indices: [0] },
        });
        const before = {
            shape: harness.inspectTaggedRefs(controller, "shape", "site1"),
            annotation: harness.inspectTaggedRefs(controller, "annotation", "site1"),
        };
        await controller.handleMessage({ op: "hide_layer", tag: "site1", kind: "shape" });
        const after = {
            shape: harness.inspectTaggedRefs(controller, "shape", "site1"),
            annotation: harness.inspectTaggedRefs(controller, "annotation", "site1"),
        };
        return { before, after };
    }, PDB_TEXT);

    assert.ok(result.before.shape.length > 0, "shape registered no Mol* nodes");
    assert.ok(result.before.annotation.length > 0, "annotation registered no Mol* nodes");
    assert.ok(result.before.shape.every((item: any) => !item.hidden), "shape started hidden");
    assert.ok(result.before.annotation.every((item: any) => !item.hidden), "annotation started hidden");
    assert.ok(result.after.shape.every((item: any) => item.hidden), "shape nodes did not hide");
    assert.ok(result.after.annotation.every((item: any) => !item.hidden), "same-tag annotation was hidden with shape");

    const snapshots = JSON.parse(execFileSync(
        process.env.PYTHON || "python", [resolve(__dirname, "indexed-links-bridge.py")],
        { encoding: "utf8", cwd: resolve(__dirname, "../../../..") },
    ));
    for (const stage of ["initial", "reopened"]) {
        await page.reload();
        await page.addScriptTag({ path: resolve(__dirname, "harness.bundle.js") });
        const picks = await page.evaluate(async ({ messages, initial }) => {
            const harness = (window as any).Harness;
            const controller = await harness.createController("root");
            for (const message of messages) await controller.handleMessage(message);
            const pick = (index: number) => harness.pickShapeGroup(controller, "edges", index);
            const first = pick(0);
            first.hover.entity_ref.model = "edited by consumer";
            const again = pick(0);
            if (!initial) return [again];
            const second = pick(1);
            // A native structure can omit an endpoint. Group zero must then
            // describe the second cylinder, including its original reference.
            const links = messages.find((m: any) => m.op === "add_network_links" && m.options.tag === "edges");
            const options = structuredClone(links.options);
            options.tag = "native-subset";
            options.atom_pairs[0][0] = 1000;
            await controller.handleMessage({ op: "add_network_links", options });
            return [again, second, harness.pickShapeGroup(controller, options.tag, 0)];
        }, { messages: snapshots[stage], initial: stage === "initial" });
        const expected = stage === "initial"
            ? [["A", [2, 5], [0, 1]], ["B", [12, 10], [3, 2]], ["B", [12, 10], [3, 2]]]
            : [["B", [12, 10], [2, 1]]];
        for (const [i, [model, source, local]] of expected.entries()) {
            for (const payload of [picks[i].context, picks[i].click, picks[i].hover, picks[i].selected]) {
                assert.equal(payload.tag, i === 2 ? "native-subset" : "edges");
                assert.deepEqual(payload.entity_ref, { model, residue: 7 });
                assert.equal(payload.atom_index_space, "source");
                assert.deepEqual(payload.source_atom_pair, source);
                assert.deepEqual(payload.atom_indices, local);
            }
        }
    }

    await browser.close();
    console.log("[E2E scene-object-identity] passed");
}

run().catch(error => {
    console.error(error);
    // process.exit, not process.exitCode: a failed assertion skips browser.close(),
    // so Chromium stays alive and the event loop never drains. Setting exitCode
    // would leave the process hanging until CI's timeout instead of failing fast.
    process.exit(1);
});
