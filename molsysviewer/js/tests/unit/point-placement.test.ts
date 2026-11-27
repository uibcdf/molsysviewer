import assert from "node:assert/strict";
import test from "node:test";
import { Vec3 } from "molstar/lib/mol-math/linear-algebra";
import { intersectWorkPlane } from "../../src/ui/point-placement";

test("work-plane intersections honour the full normal and the viewing depth", () => {
    const plane: Parameters<typeof intersectWorkPlane>[2] = {
        point: [1, 0, 1], normal: [Math.SQRT1_2, 0, Math.SQRT1_2], unit: "angstrom",
    };
    const near = Vec3.create(2, 8, 6);
    const far = Vec3.create(2, 8, -6);
    assert.deepEqual(intersectWorkPlane(near, far, plane), [2, 8, 0]);
    assert.equal(intersectWorkPlane(Vec3.create(2, 8, 6), Vec3.create(2, 8, 2), plane), undefined);
    assert.equal(intersectWorkPlane(Vec3.create(2, 8, 1), Vec3.create(2, 9, 1), plane), undefined);
    assert.equal(intersectWorkPlane(near, near, plane), undefined);
});
