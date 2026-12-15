import assert from "node:assert/strict";
import test from "node:test";
import { channelMesh, channelProfile, stationColors, type ChannelTubeOptions } from "../../src/shapes/channel-profile";

const centers: [number, number, number][] = [[0, 0, 0], [4, 0, 0], [8, 0, 0], [12, 0, 0]];
const radii = [2, 0.5, 2, 1];
const colors = [0x335599, 0xff0033, 0x117744, 0x876543];
const path = { centers, radii, colors };
const near = (a: number, b: number) => assert.ok(Math.abs(a - b) < 1e-5, `${a} != ${b}`);

for (const tube_style of ["smooth", "segments"] as const) {
    test(`${tube_style} preserves every station and assigns whole triangles to the original groups`, () => {
        for (const smoothing_subdivisions of [0, 1, 2, 5]) {
            const profile = channelProfile({ ...path, smoothing_subdivisions, tube_style });
            assert.deepEqual(profile.colors, colors);
            const mesh = channelMesh(profile, 16);
            const xyz = mesh.vertexBuffer.ref.value, groups = mesh.groupBuffer.ref.value;
            const indices = mesh.indexBuffer.ref.value;
            const found = new Set<number>();
            for (let i = 0; i < mesh.vertexCount; i++) {
                const x = xyz[3 * i], r = Math.hypot(xyz[3 * i + 1], xyz[3 * i + 2]);
                assert.ok(x >= 0 && x <= 12);
                if (r === 0 && (x === 0 || x === 12)) continue; // end cap centers
                const station = x / 4;
                if (Number.isInteger(station)) {
                    near(r, radii[station]);
                    assert.equal(groups[i], station);
                    found.add(station);
                }
                assert.ok(r >= 0.5 - 1e-5 && r <= 2 + 1e-5);
            }
            assert.deepEqual([...found], [0, 1, 2, 3]);
            for (let i = 0; i < mesh.triangleCount * 3; i += 3) {
                assert.equal(groups[indices[i]], groups[indices[i + 1]]);
                assert.equal(groups[indices[i]], groups[indices[i + 2]]);
            }
        }
    });
}

test("coincident stations reuse one section and retain the original span groups", () => {
    const a = centers[0], b = centers[1], c: [number, number, number] = [4, 3, 0];
    for (const tube_style of ["smooth", "segments", "rings"] as const) {
        const options = { tube_style, smoothing_subdivisions: 3 };
        const reference = channelMesh(channelProfile({ ...options, centers: [a, b, c], radii: [1, 2, 3] }), 16);
        const mesh = channelMesh(channelProfile({
            ...options, centers: [a, a, b, b, b, c, c], radii: [1, 1, 2, 2, 2, 3, 3],
        }), 16);
        assert.equal(mesh.triangleCount, reference.triangleCount);
        assert.equal(mesh.vertexCount, reference.vertexCount);
        assert.deepEqual(mesh.vertexBuffer.ref.value, reference.vertexBuffer.ref.value);
        const groups = mesh.groupBuffer.ref.value.slice(0, mesh.vertexCount);
        assert.deepEqual([...new Set(groups)], tube_style === "rings" ? [0, 2, 5] : [1, 2, 4, 5]);
    }
});

test("a curved profile preserves the transverse plane and radius at each source point", () => {
    const curve: ChannelTubeOptions = { centers: [[0, 0, 0], [1, 2, 3], [2, 2, 6], [5, 1, 8]], radii };
    const mesh = channelMesh(channelProfile({ ...curve, smoothing_subdivisions: 3 }), 12);
    const v = mesh.vertexBuffer.ref.value;
    const points = curve.centers!;
    // Interior sections have the central difference as their normal.
    for (const i of [1, 2]) {
        const axis = points[i + 1].map((x, k) => x - points[i - 1][k]);
        const hits = new Set<string>();
        for (let j = 0; j < mesh.vertexCount; j++) {
            if (mesh.groupBuffer.ref.value[j] !== i) continue;
            const d = points[i].map((x, k) => v[j * 3 + k] - x);
            if (Math.abs(axis.reduce((sum, x, k) => sum + x * d[k], 0)) > 1e-5) continue;
            near(Math.hypot(...d), radii[i]);
            hits.add(d.map(x => x.toFixed(4)).join(","));
        }
        assert.ok(hits.size >= 12);
    }
});

test("rings form separate tori in the supplied planes, even with a closed station", () => {
    const mesh = channelMesh(channelProfile({
        ...path, tube_style: "rings", normals: centers.map(() => [2, 0, 0]),
        thickness: 0.05, radii: [2, 0.5, 0, 1],
    }), 24);
    const xyz = mesh.vertexBuffer.ref.value, groups = mesh.groupBuffer.ref.value;
    assert.deepEqual([...new Set(groups.slice(0, mesh.vertexCount))], [0, 1, 3]);
    for (let i = 0; i < mesh.vertexCount; i++) {
        const dx = xyz[3 * i] - centers[groups[i]][0];
        const dr = Math.hypot(xyz[3 * i + 1], xyz[3 * i + 2]) - radii[groups[i]];
        near(Math.hypot(dx, dr), 0.05);
    }
    const ids = mesh.indexBuffer.ref.value;
    for (let i = 0; i < 3 * mesh.triangleCount; i += 3) {
        assert.equal(groups[ids[i]], groups[ids[i + 1]]);
        assert.equal(groups[ids[i]], groups[ids[i + 2]]);
    }
});

test("radius, solvent and path-length palettes follow stations, with explicit colors taking priority", () => {
    const palette = [0x000000, 0xffffff];
    const options = { centers, radii, palette };
    const byRadius = stationColors({ ...options, color_by: "radius" });
    assert.deepEqual([byRadius[0], byRadius[1], byRadius[2]], [0xffffff, 0, 0xffffff]);
    assert.deepEqual(stationColors({ ...options, color_by: "solvent", solvent_distances: radii }), byRadius);
    assert.deepEqual(stationColors({ ...options, color_mode: "distance" }), [0, 0x555555, 0xaaaaaa, 0xffffff]);
    assert.deepEqual(stationColors({ ...options, color_by: "radius", colors }), colors);
});
