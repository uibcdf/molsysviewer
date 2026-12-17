import { PluginContext } from 'molstar/lib/mol-plugin/context';
import { DefaultPluginSpec } from 'molstar/lib/mol-plugin/spec';
import { Shape } from 'molstar/lib/mol-model/shape';
import { ShapeRepresentation } from 'molstar/lib/mol-repr/shape/representation';
import { Mesh } from 'molstar/lib/mol-geo/geometry/mesh/mesh';
import { MeshBuilder } from 'molstar/lib/mol-geo/geometry/mesh/mesh-builder';
import { addSphere } from 'molstar/lib/mol-geo/geometry/mesh/builder/sphere';
import { Lines } from 'molstar/lib/mol-geo/geometry/lines/lines';
import { LinesBuilder } from 'molstar/lib/mol-geo/geometry/lines/lines-builder';
import { Vec2, Vec3 } from 'molstar/lib/mol-math/linear-algebra';
import { Color } from 'molstar/lib/mol-util/color';
import { now } from 'molstar/lib/mol-util/now';

async function createSurface() {
    const host = document.createElement('div');
    Object.assign(host.style, { position: 'relative', width: '480px', height: '360px' });
    const canvas = document.createElement('canvas');
    Object.assign(canvas.style, { width: '100%', height: '100%', display: 'block' });
    host.append(canvas); document.body.append(host);
    const plugin = new PluginContext(DefaultPluginSpec());
    let representation: ShapeRepresentation<Mesh, Mesh, Mesh.Params> | undefined;
    let line: ShapeRepresentation<Lines, Lines, Lines.Params> | undefined;
    let closed = false;
    const dispose = () => {
        if (closed) return;
        closed = true;
        try {
            if (line) { plugin.canvas3d?.remove(line); line.destroy(); }
            if (representation) { plugin.canvas3d?.remove(representation); representation.destroy(); }
        }
        finally { plugin.dispose(); host.remove(); }
    };
    try {
        await plugin.init();
        if (!await plugin.initViewerAsync(canvas, host)) throw new Error('Native WebGL initialization failed.');
        // Retain manual drawing while preventing unrelated animation ticks.
        plugin.animationLoop.stop();
        const c = plugin.canvas3d!;
        if (typeof (c.webgl.gl as WebGL2RenderingContext).fenceSync !== 'function') {
            throw new Error('This native GPU control requires WebGL2.');
        }
        const builder = MeshBuilder.createState(128, 64);
        builder.currentGroup = 0;
        addSphere(builder, Vec3.create(0, 0, 0), 3, 2);
        const mesh = MeshBuilder.getMesh(builder);
        representation = ShapeRepresentation((_ctx, data: Mesh) => Shape.create('native-sphere', data, data,
            () => Color(0x008800), () => 1, () => 'native-sphere'), Mesh.Utils);
        await representation.createOrUpdate({ alpha: 1 }, mesh).run();
        c.add(representation);
        // A second geometry requires a different pick program. Leave the sphere centre clear.
        const edges = LinesBuilder.create(1, 1);
        edges.add(-2, 3, 0, 2, 3, 0, 0);
        line = ShapeRepresentation((_ctx, data: Lines) => Shape.create('native-line', data, data,
            () => Color(0x224488), () => 1, () => 'native-line'), Lines.Utils);
        await line.createOrUpdate({ alpha: 1 }, edges.getLines()).run();
        c.add(line);
        c.requestCameraReset({ durationMs: 0 });
        c.requestDraw(); c.tick(now(), { isSynchronous: true });
        return { c, point: Vec2.create(canvas.clientWidth / 2, canvas.clientHeight / 2), dispose };
    } catch (error) { dispose(); throw error; }
}

async function lateRead(surface: Awaited<ReturnType<typeof createSurface>>) {
    const { c, point } = surface;
    c.requestDraw();
    c.tick(now(), { isSynchronous: true });
    const read = c.asyncIdentify(point);
    if (!read) throw new Error('Expected a native async read.');
    // A new WebGL fence cannot signal during the task that inserted it.
    // Poll past the native lag counter, then let the actual read complete.
    for (let i = 0; i < 7; i++) {
        if (read.tryGet() !== 'pending') throw new Error('Lost the outstanding GPU read during polling.');
    }
    await new Promise<void>(resolve => setTimeout(resolve, 40));
    const deadline = performance.now() + 2000;
    while (performance.now() < deadline) {
        const hit = read.tryGet();
        if (hit !== 'pending') return hit?.id ?? null;
        await new Promise<void>(resolve => requestAnimationFrame(() => resolve()));
    }
    throw new Error('Native read remained pending.');
}

/** Record the order of real WebGL calls during the first pick only. */
async function firstPick(surface: Awaited<ReturnType<typeof createSurface>>, asyncFirst: boolean) {
    const { c, point } = surface;
    const gl = c.webgl.gl;
    const { linkProgram, getAttribLocation, getUniformLocation } = gl;
    const links = new Set<WebGLProgram>();
    let beforeLookup: number | undefined;
    const lookup = (program: WebGLProgram) => {
        if (links.has(program)) beforeLookup ??= links.size;
    };
    try {
        gl.linkProgram = program => {
            links.add(program);
            linkProgram.call(gl, program);
        };
        gl.getAttribLocation = (program, name) => {
            lookup(program);
            return getAttribLocation.call(gl, program, name);
        };
        gl.getUniformLocation = (program, name) => {
            lookup(program);
            return getUniformLocation.call(gl, program, name);
        };
        const id = asyncFirst ? await lateRead(surface) : c.identify(point)?.id;
        return { id, parallel: !!c.webgl.extensions.parallelShaderCompile, linked: links.size, beforeLookup };
    } finally {
        Object.assign(gl, { linkProgram, getAttribLocation, getUniformLocation });
    }
}

async function observe(surface: Awaited<ReturnType<typeof createSurface>>, asyncFirst: boolean) {
    const { c, point } = surface;
    const camera = JSON.stringify(c.camera.getSnapshot());
    const first = await firstPick(surface, asyncFirst);
    const before = c.identify(point);
    if (!before || (c.getLoci(before.id).loci as any).shape?.name !== 'native-sphere') {
        throw new Error('Positive control: native synchronous picking must identify the visible sphere.');
    }
    c.requestDraw(); c.tick(now(), { isSynchronous: true });
    const pending = c.asyncIdentify(point);
    // Same JavaScript task: no sleep, input injection or pending read first.
    const during = c.identify(point);
    let resolved: ReturnType<NonNullable<typeof pending>['tryGet']> = 'pending';
    const deadline = performance.now() + 5000;
    while (resolved === 'pending' && performance.now() < deadline) {
        resolved = pending?.tryGet();
        if (resolved === 'pending') await new Promise<void>(r => requestAnimationFrame(() => r()));
    }
    const after = c.identify(point);
    if (!after || (c.getLoci(after.id).loci as any).shape?.name !== 'native-sphere') {
        throw new Error('Positive control: picking after async completion must still identify the sphere.');
    }
    const late = await lateRead(surface);
    return { first, before: before.id, during: during?.id ?? null, late,
        resolved: resolved && resolved !== 'pending' ? resolved.id : null, after: after.id,
        cameraUnchanged: camera === JSON.stringify(c.camera.getSnapshot()),
        cameraTransition: c.camera.transition.inTransition };
}

/** Same real-native GPU experiment for an original or explicitly repaired build. */
export async function probeNativePickingReadiness() {
    let first: Awaited<ReturnType<typeof createSurface>> | undefined;
    let second: Awaited<ReturnType<typeof createSurface>> | undefined;
    try {
        first = await createSurface();
        const primary = await observe(first, false);
        const witnessCamera = JSON.stringify(first.c.camera.getSnapshot());
        second = await createSurface();
        const peer = await observe(second, true);
        second.dispose(); second = undefined;
        const witness = first.c.identify(first.point);
        return { primary, peer, witness: witness?.id ?? null,
            witnessCameraUnchanged: witnessCamera === JSON.stringify(first.c.camera.getSnapshot()) };
    } finally { second?.dispose(); first?.dispose(); }
}
