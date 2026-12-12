import { Vec3 } from "molstar/lib/mol-math/linear-algebra";

/** Both Mol* Clip.getPlane and its shader rotate +Y into the clipped half-space. */
export function clipPlaneRotation(normal: ArrayLike<number>) {
    const n = Vec3.create(normal[0], normal[1], normal[2]);
    const axis = Vec3.cross(Vec3(), Vec3.unitY, n);
    const sine = Vec3.magnitude(axis);
    const cosine = Vec3.dot(Vec3.unitY, n);
    if (!sine) return { axis: Vec3.create(1, 0, 0), angle: cosine < 0 ? 180 : 0 };
    return { axis: Vec3.normalize(axis, axis), angle: Math.atan2(sine, cosine) * 180 / Math.PI };
}
