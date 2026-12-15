// Native feasibility probe. Bundle this entry as an IIFE with build-molstar-probe.mjs.
// Pass Å coordinates for two pentalanine frames and one dialanine frame to compare().
import { OrderedSet } from "molstar/lib/mol-data/int";
import { Canvas3D, Canvas3DContext } from "molstar/lib/mol-canvas3d/canvas3d";
import { Mesh } from "molstar/lib/mol-geo/geometry/mesh/mesh";
import { MeshBuilder } from "molstar/lib/mol-geo/geometry/mesh/mesh-builder";
import { addSphere } from "molstar/lib/mol-geo/geometry/mesh/builder/sphere";
import { Vec2, Vec3 } from "molstar/lib/mol-math/linear-algebra";
import { Shape } from "molstar/lib/mol-model/shape";
import { ShapeRepresentation } from "molstar/lib/mol-repr/shape/representation";
import { AssetManager } from "molstar/lib/mol-util/assets";
import { Color } from "molstar/lib/mol-util/color";

async function compare(canvas: HTMLCanvasElement, molecules: number[][][]) {
    const context = Canvas3DContext.fromCanvas(canvas, new AssetManager(), { preserveDrawingBuffer: true });
    const panes = [0, 0.5].map(x => Canvas3D.create(context, {
        viewport: { name: "relative-frame", params: { x, y: 0, width: 0.5, height: 1 } },
    }));
    const models = [
        { name: "left", color: Color(0xff2020), coordinates: molecules[0] },
        { name: "right", color: Color(0x2020ff), coordinates: molecules[1] },
        { name: "independent", color: Color(0x2020ff), coordinates: molecules[2] },
    ];
    type Model = (typeof models)[number];
    const representations = await Promise.all(models.slice(0, 2).map(async model => {
        const repr = ShapeRepresentation(
            (_ctx, data: Model) => {
                const builder = MeshBuilder.createState();
                const origin = Vec3.fromArray(Vec3.zero(), data.coordinates[0], 0);
                data.coordinates.forEach((position, index) => {
                    const center = Vec3.sub(Vec3.zero(), Vec3.fromArray(Vec3.zero(), position, 0), origin);
                    builder.currentGroup = index;
                    addSphere(builder, center, index === 0 ? 1.5 : 0.25, 1);
                });
                return Shape.create(data.name, data, MeshBuilder.getMesh(builder), () => data.color,
                    () => 1, group => String(group));
            },
            Mesh.Utils,
        );
        await repr.createOrUpdate({}, model).run();
        return repr;
    }));
    function aim(pane: typeof panes[number], x = 0) {
        pane.camera.setState({
            target: Vec3.zero(), position: Vec3.create(x, 0, 30), up: Vec3.create(0, 1, 0),
            radius: 10, radiusMax: 20,
        });
        pane.requestDraw();
        pane.tick(performance.now(), { isSynchronous: true, updateControls: false });
    }
    for (const [index, pane] of panes.entries()) {
        pane.add(representations[index]);
        pane.handleResize();
        pane.commit(true);
        aim(pane);
    }
    function capture() {
        const gl = context.webgl.gl;
        return [0.25, 0.75].map(fraction => {
            const x = Math.floor(canvas.width * fraction);
            const y = Math.floor(canvas.height / 2);
            const pixels = new Uint8Array(4);
            gl.readPixels(x, y, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
            return Array.from(pixels);
        });
    }
    function picks() {
        return panes.map((pane, index) => {
            const pixel = Vec2.create(canvas.width * (index ? 0.75 : 0.25), canvas.height / 2);
            const loci = pane.getLoci(pane.identify(pixel)?.id).loci;
            return 'shape' in loci ? {
                model: loci.shape.name, group: 'groups' in loci ? OrderedSet.toArray(loci.groups[0].ids) : [],
                atomCount: loci.shape.sourceData.coordinates.length,
            } : loci.kind;
        });
    }
    const drawn = capture();
    const picked = picks();
    canvas.width = 640;
    for (const pane of panes) {
        pane.handleResize();
        pane.requestDraw();
        pane.tick(performance.now(), { isSynchronous: true });
    }
    const resized = { drawn: capture(), picked: picks() };
    await representations[1].createOrUpdate({}, models[2]).run();
    panes[1].commit(true);
    aim(panes[1]);
    const independent = picks();
    aim(panes[0], 4);
    const isolatedCamera = panes[1].camera.getSnapshot().position[0];
    panes[1].camera.setState(panes[0].camera.getSnapshot());
    panes[1].tick(performance.now(), { isSynchronous: true, updateControls: false });
    const forwardCamera = panes[1].camera.getSnapshot().position[0];
    aim(panes[1], -4);
    panes[0].camera.setState(panes[1].camera.getSnapshot());
    panes[0].tick(performance.now(), { isSynchronous: true, updateControls: false });
    const reverseCamera = panes[0].camera.getSnapshot().position[0];
    panes[1].dispose();
    panes[0].requestDraw();
    panes[0].tick(performance.now(), { isSynchronous: true });
    const survivor = capture()[0];
    panes[0].dispose();
    context.dispose();
    for (const repr of representations) repr.destroy();
    return { drawn, picked, resized, independent, isolatedCamera, forwardCamera, reverseCamera, survivor };
}
Object.assign(window, { compare });
