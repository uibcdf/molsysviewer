/** Exercise the offline gallery and its linear-light colour transforms in a real browser. */
import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import { chromium } from "playwright";

const browser = await chromium.launch({ executablePath: process.env.PW_CHROMIUM_BIN });
try {
    const page = await browser.newPage({ viewport: { width: 1360, height: 890 } });
    const failures = [];
    page.on("pageerror", error => failures.push(error.message));
    page.on("request", req => {
        if (!/^(file|data):/.test(req.url())) failures.push(req.url());
    });
    await page.goto(pathToFileURL(process.argv[2]).href);
    const captions = page.locator("figcaption");
    await page.waitForFunction(() => document.querySelector("#summary").textContent.includes("300 ppi"));
    const widths = () => page.locator("canvas").evaluateAll(all => all.map(el => el.clientWidth));
    const [left, right] = await widths();
    assert.ok(left > 500 && Math.abs(left-right) <= 1);
    const hashes = () => page.evaluate(async () => Promise.all([...document.querySelectorAll("canvas")].map(async el =>
        Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", el.getContext("2d").getImageData(0,0,800,600).data))))));
    const original = await hashes();
    assert.notDeepEqual(original[0],original[1]);
    assert.deepEqual(await captions.allTextContents(), ["Sample 1", "Sample 2"]);
    if (process.argv[3]) await page.screenshot({path:process.argv[3], fullPage:true});
    await page.click("#swap");
    await page.waitForFunction(() => document.querySelector("figcaption").textContent === "Sample 2");
    assert.deepEqual(await hashes(), original.reverse());
    const combos = new Set();
    for (let i=0; i<6; ++i) {
        await page.selectOption("#pair", String(i));
        await page.evaluate(() => draw());
        assert.deepEqual(await captions.allTextContents(), ["Sample 1", "Sample 2"]);
        await page.click("#reveal");
        await page.waitForSelector('#reveal[aria-pressed="true"]');
        const pair = (await captions.allTextContents()).map(c => c.replace(/^Sample [12] · /, ""));
        assert.ok(pair.every(name => name && !name.startsWith("Sample ")));
        combos.add(pair.sort().join("/"));
    }
    assert.equal(combos.size,6);
    if (process.argv[5] === "--illustration") {
        for (const [pair, paper, label, background] of [
            ["0", "white", "dark", "#ffffff"], ["4", "navy", "light", "#101824"],
        ]) {
            await page.selectOption("#pair", pair);
            await page.selectOption("#background", background);
            await page.evaluate(() => draw());
            await page.click("#reveal");
            await page.waitForSelector('#reveal[aria-pressed="true"]');
            assert.deepEqual(await captions.allTextContents(), [
                "Sample 1 · Slate protein carbons", "Sample 2 · Fill and " + label + " outlines",
            ]);
            for (const camera of ["A", "B"]) {
                await page.selectOption("#camera", camera);
                await page.evaluate(() => draw());
                await page.locator("section").screenshot({ path: process.argv[4] + "/" + paper + "-" + camera + ".png" });
            }
        }
    }
    await page.selectOption("#background", "#101824");
    for (const id of ["A","B"]) for (const ppi of ["300","600"]) {
        await page.selectOption("#camera",id);
        await page.selectOption("#ppi",ppi);
        for (const mode of ["rgb","grey","protan","deutan","tritan"]) {
            await page.selectOption("#mode",mode);
            await page.evaluate(() => draw());
            const label = await page.textContent("#summary");
            assert.ok(label.startsWith(id) && label.includes(ppi));
            if (process.argv[4] && id === "B" && ppi === "600" && ["grey", "deutan"].includes(mode)) {
                await page.locator("section").screenshot({ path: process.argv[4] + "/" + mode + ".png" });
            }
            if (mode==="grey") {
                assert.ok(await page.evaluate(() => {
                    const bytes = document.querySelector("canvas").getContext("2d").getImageData(0,0,800,600).data;
                    return bytes.every((v,i) => i%4===3 ? v===255 : v===bytes[i-i%4]);
                }));
            }
        }
    }
    const swatches = await page.evaluate(() => Object.fromEntries(Object.entries(filters).map(([name,m]) => {
        const samples = new Uint8ClampedArray([255,0,0,255,0,255,0,255,0,0,255,255,128,128,128,255]);
        simulate(samples,m);
        return [name, Array.from(samples).filter((_,i) => i%4!==3)];
    })));
    await page.setViewportSize({width:390,height:844});
    const narrow = await widths();
    assert.equal(narrow[0],narrow[1]);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
    assert.deepEqual(failures,[]);
    console.log(JSON.stringify(swatches));
} finally {
    await browser.close();
}
