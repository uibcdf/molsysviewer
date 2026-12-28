import { PluginContext } from 'molstar/lib/mol-plugin/context';
import { DefaultPluginSpec } from 'molstar/lib/mol-plugin/spec';
import { Shape } from 'molstar/lib/mol-model/shape';
import { ShapeRepresentation } from 'molstar/lib/mol-repr/shape/representation';
import { Mesh } from 'molstar/lib/mol-geo/geometry/mesh/mesh';
import { MeshBuilder } from 'molstar/lib/mol-geo/geometry/mesh/mesh-builder';
import { addSphere } from 'molstar/lib/mol-geo/geometry/mesh/builder/sphere';
import { Lines } from 'molstar/lib/mol-geo/geometry/lines/lines';
import { LinesBuilder } from 'molstar/lib/mol-geo/geometry/lines/lines-builder';
import { Mat4, Vec2, Vec3 } from 'molstar/lib/mol-math/linear-algebra';
import { Color } from 'molstar/lib/mol-util/color';
import { now } from 'molstar/lib/mol-util/now';
import type { AsyncPickData } from 'molstar/lib/mol-canvas3d/passes/pick';
import { resizeCanvas } from 'molstar/lib/mol-canvas3d/util';
import { Interval } from 'molstar/lib/mol-data/int';
import { MarkerAction } from 'molstar/lib/mol-util/marker-action';
import { EveryLoci } from 'molstar/lib/mol-model/loci';
import { Wiggle } from 'molstar/lib/mol-theme/wiggle';
import { Visual } from 'molstar/lib/mol-repr/visual';
import { waitForSmaaTextures } from '../../src/plugin/image-assets';

async function createNativeCanvas() {
    const host = document.createElement('div');
    Object.assign(host.style, { position: 'relative', width: '480px', height: '360px' });
    const canvas = document.createElement('canvas');
    Object.assign(canvas.style, { width: '100%', height: '100%', display: 'block' });
    host.append(canvas); document.body.append(host);
    const plugin = new PluginContext(DefaultPluginSpec());
    let disposed = false;
    const close = () => {
        if (disposed) return;
        disposed = true;
        try { plugin.dispose(); } finally { host.remove(); }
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
        return { c, canvas, close, drawPass: plugin.canvas3dContext!.passes.draw };
    } catch (error) { close(); throw error; }
}

async function createSphere() {
    const builder = MeshBuilder.createState(128, 64);
    builder.currentGroup = 0;
    addSphere(builder, Vec3.create(0, 0, 0), 3, 2);
    const mesh = MeshBuilder.getMesh(builder);
    const representation = ShapeRepresentation((_ctx, data: Mesh) => Shape.create('native-sphere', data, data,
        () => Color(0x008800), () => 1, () => 'native-sphere'), Mesh.Utils);
    await representation.createOrUpdate({ alpha: 1 }, mesh).run();
    return representation;
}

async function createSurface() {
    const { c, canvas, close } = await createNativeCanvas();
    let representation: ShapeRepresentation<Mesh, Mesh, Mesh.Params> | undefined;
    let line: ShapeRepresentation<Lines, Lines, Lines.Params> | undefined;
    let closed = false;
    const dispose = () => {
        if (closed) return;
        closed = true;
        try {
            if (line) { c.remove(line); line.destroy(); }
            if (representation) { c.remove(representation); representation.destroy(); }
        }
        finally { close(); }
    };
    try {
        representation = await createSphere();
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
        return { c, canvas, representation, point: Vec2.create(canvas.clientWidth / 2, canvas.clientHeight / 2), dispose };
    } catch (error) { dispose(); throw error; }
}

/** Hold two real render items on the same cached shader, then release and reacquire it. */
export async function probeNativeProgramOwnership() {
    const { c, canvas, close, drawPass } = await createNativeCanvas();
    const { gl, resources } = c.webgl;
    const create = gl.createProgram, destroy = gl.deleteProgram;
    const live = new Set<WebGLProgram>();
    const handles: ReturnType<typeof resources.program>[] = [];
    const owners = new Set<Awaited<ReturnType<typeof createSphere>>>();
    const acquire = resources.program;
    const add = async () => {
        const sphere = await createSphere();
        owners.add(sphere);
        const start = handles.length;
        c.add(sphere);
        c.commit(true);
        const captured = handles.slice(start);
        const program = (variant: 'marking' | 'pick') => {
            const found = captured.filter(p => p.variant === variant);
            if (found.length !== 1) throw Error(`Expected one ${variant} handle, got ${found.length}.`);
            return found[0];
        };
        return { sphere, pick: program('pick'), mark: program('marking') };
    };
    const remove = ({ sphere }: Awaited<ReturnType<typeof add>>) => {
        c.remove(sphere);
        c.commit(true);
        sphere.destroy();
        owners.delete(sphere);
    };
    const draw = () => {
        c.requestDraw();
        c.tick(now(), { isSynchronous: true });
        if (gl.isContextLost() || gl.getError() !== gl.NO_ERROR) throw Error('Invalid shared-program draw.');
        return canvas.toDataURL();
    };
    const centre = () => c.identify(Vec2.create(canvas.clientWidth / 2, canvas.clientHeight / 2))?.id;
    const cycle = async () => {
        const ext = gl.getExtension('WEBGL_lose_context');
        if (!ext) throw Error('WebGL context loss is unavailable.');
        const until = (event: string) => new Promise<void>((resolve, reject) => {
            const id = setTimeout(() => reject(Error('Missing ' + event)), 15000);
            canvas.addEventListener(event, () => { clearTimeout(id); resolve(); }, { once: true });
        });
        const lost = until('webglcontextlost');
        ext.loseContext();
        await lost;
        if (!c.webgl.isContextLost) throw Error('Context loss was not observed.');
        // Chrome authorizes restoration after dispatch of the cancelled loss event.
        await new Promise<void>(resolve => requestAnimationFrame(() => resolve()));
        const restored = until('webglcontextrestored');
        ext.restoreContext();
        await restored;
        if (c.webgl.isContextLost) throw Error('Context stayed lost.');
    };
    try {
        c.setProps({ multiSample: { mode: 'off' } });
        resources.program = (...args) => {
            const p = acquire(...args);
            handles.push(p);
            return p;
        };
        // Settle the native camera helper before counting sphere submissions.
        resources.linkPrograms(['marking']);
        resources.finalizePrograms(['marking'], true);
        const a = await add(), b = await add();
        const shared = a.pick.id === b.pick.id && a.mark.id === b.mark.id;
        c.requestCameraReset({ durationMs: 0 });
        draw();
        const pending = !a.mark.isReady() && !a.pick.isReady();
        remove(a);
        draw();
        const retained = centre()?.objectId === b.sphere.renderObjects[0].id && b.pick.isReady();
        remove(b);
        await cycle();
        // Observe both submission and finalization. Neither should consume
        // an unowned marking program, even after restoring the context.
        let links = 0;
        const link = gl.linkProgram;
        try {
            gl.linkProgram = program => { links++; link.call(gl, program); };
            resources.linkPrograms(['marking']);
            resources.finalizePrograms(['marking'], true);
        } finally { gl.linkProgram = link; }
        const unusedReady = b.mark.isReady();
        const third = await add(), fourth = await add();
        const reused = third.mark.id === a.mark.id && fourth.mark.id === a.mark.id;
        remove(fourth);
        c.requestCameraReset({ durationMs: 0 });
        const initial = draw();
        const hit = centre();
        if (!hit || hit.objectId !== third.sphere.renderObjects[0].id) throw Error('Wrong sphere after reacquisition.');
        c.mark(c.getLoci(hit), MarkerAction.Highlight);
        const firstMark = draw();
        await waitForSmaaTextures(drawPass.marking);
        const marked = draw();
        const ready = third.mark.isReady();
        // Track exact handles created in the final context through disposal.
        gl.createProgram = () => {
            const program = create.call(gl);
            if (program) live.add(program);
            return program;
        };
        gl.deleteProgram = program => {
            if (program) live.delete(program);
            destroy.call(gl, program);
        };
        await cycle();
        const restored = draw();
        const picked = centre()?.objectId === hit.objectId;
        remove(third);
        const remaining = c.reprCount.value;
        const parallel = !!c.webgl.extensions.parallelShaderCompile;
        const programs = live.size;
        close();
        return { parallel, shared, pending, retained, links, unusedReady, reused, ready, picked,
            initial, firstMark, marked, restored, remaining, programs, undisposed: live.size };
    } finally {
        gl.createProgram = create; gl.deleteProgram = destroy;
        resources.program = acquire;
        for (const sphere of owners) { c.remove(sphere); sphere.destroy(); }
        close();
    }
}

/** Render the same mesh through zero, active and restored animation states. */
export async function probeNativeAnimationVariants() {
    const { c, canvas, representation, dispose } = await createSurface();
    const gl = c.webgl.gl;
    const use = gl.useProgram;
    const programs = new Set<WebGLProgram>();
    try {
        gl.useProgram = program => {
            if (program) programs.add(program);
            use.call(gl, program);
        };
        c.setProps({ multiSample: { mode: 'off' } });
        c.resetTime(0);
        let time = 0;
        const draw = () => {
            c.requestDraw();
            c.tick((time += 300) as now.Timestamp, { isSynchronous: true });
            return canvas.toDataURL();
        };
        const frames = [];
        for (const [name, wiggleAmplitude, tumbleAmplitude] of [
            ['static', 0, 0], ['wiggle', 1, 0], ['tumble', 0, 1], ['both', 1, 1],
            ['layer', 0, 0], ['restored', 0, 0],
        ] as const) {
            const animation = { ...representation.props.animation, wiggleAmplitude, tumbleAmplitude };
            await representation.createOrUpdate({ animation }).run();
            // One mesh group and one instance. The layer contributes even with zero base amplitude.
            const wiggle = name === 'layer' ? Wiggle(EveryLoci.kind, [{ loci: EveryLoci, value: 1 }]) : Wiggle.Empty;
            Visual.setWiggle(representation.renderObjects[0], wiggle, (_, apply) => apply(Interval.ofBounds(0, 1)), true);
            c.update(representation, true);
            c.setProps({ renderer: { enableAnimation: true } });
            programs.clear();
            const first = draw(), second = draw();
            const has = (uniform: string) => [...programs].some(p => gl.getUniformLocation(p, uniform) !== null);
            const uniforms = [has('uWiggleAmplitude'), has('uTumbleAmplitude')];
            c.setProps({ renderer: { enableAnimation: false } });
            const paused = draw();
            if (gl.getError() !== gl.NO_ERROR || gl.isContextLost()) throw Error('Invalid native animation draw.');
            frames.push({ name, uniforms, first, second, paused });
        }
        return frames;
    } finally {
        gl.useProgram = use;
        dispose();
    }
}

/** Draw while an updated representation is still waiting for its scene commit. */
export async function probeNativeClipCommit() {
    const { c, canvas, representation, dispose } = await createSurface();
    const gl = c.webgl.gl;
    try {
        c.setProps({ multiSample: { mode: 'off' } });
        const draw = () => {
            c.requestDraw();
            c.tick(now(), { isSynchronous: true });
            if (gl.isContextLost() || gl.getError() !== gl.NO_ERROR) throw Error('Invalid native clip draw.');
            return canvas.toDataURL();
        };
        const plane = {
            type: 'plane' as const, invert: false, position: Vec3.zero(), scale: Vec3.create(1, 1, 1),
            rotation: { axis: Vec3.create(1, 0, 0), angle: 0 }, transform: Mat4.identity(),
        };
        representation.setState({ syncManually: true });
        const original = draw();
        let previous = original;
        // A moved plane keeps the same program. Both its arrays and the count must wait.
        for (const objects of [[plane], [{ ...plane, invert: true }], []]) {
            await representation.createOrUpdate({ clip: { variant: 'pixel', objects } }).run();
            if (draw() !== previous) throw Error('An uncommitted clip changed the visible mesh.');
            c.update(representation);
            c.commit(true);
            const next = draw();
            if (next === previous) throw Error('A committed clip did not change the visible mesh.');
            previous = next;
        }
        if (previous !== original) throw Error('Removing the clip failed to restore the sphere.');
    } finally { dispose(); }
}

/** Separate pointer delivery from the tick consuming its native pick. */
export async function createHoverSurface() {
    const { c, canvas, point, dispose } = await createSurface();
    try {
        // Use a resolved buffer to reproduce the race independently of driver speed.
        if (!c.identify(point) || c.identify(Vec2.create(8, 8))) {
            throw new Error('Expected a sphere at the centre and background at the corner.');
        }
        // Freeze the rendered frame so highlighting cannot dirty the next pick.
        c.pause(true);
        const { left, top } = canvas.getBoundingClientRect();
        const events: { page: number[] | null, kind: string }[] = [];
        const sub = c.interaction.hover.subscribe(({ page, current }) => {
            events.push({ page: page ? [...page] : null, kind: current.loci.kind });
        });
        let t: number = now();
        return {
            left, top,
            tick() {
                t += 1 + 1000 / c.props.interaction.maxFps;
                c.tick(t as now.Timestamp, { isSynchronous: true });
                return events.splice(0);
            },
            dispose() { sub.unsubscribe(); dispose(); },
        };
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
    return resolvedId(read, 2000);
}

async function resolvedId(read: AsyncPickData, timeout: number) {
    const deadline = performance.now() + timeout;
    for (;;) {
        // A delayed animation callback can arrive after the fence has signalled.
        // Check the actual result before deciding whether to schedule another poll.
        const hit = read.tryGet();
        if (hit !== 'pending') return hit?.id ?? null;
        if (performance.now() >= deadline) throw new Error('Native read remained pending.');
        await new Promise<void>(resolve => requestAnimationFrame(() => resolve()));
    }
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
    if (!pending) throw new Error('Expected an outstanding pick before synchronous identification.');
    const resolved = await resolvedId(pending, 5000);
    const after = c.identify(point);
    if (!after || (c.getLoci(after.id).loci as any).shape?.name !== 'native-sphere') {
        throw new Error('Positive control: picking after async completion must still identify the sphere.');
    }
    const late = await lateRead(surface);
    return { first, before: before.id, during: during?.id ?? null, late,
        resolved, after: after.id,
        cameraUnchanged: camera === JSON.stringify(c.camera.getSnapshot()),
        cameraTransition: c.camera.transition.inTransition };
}

/** A read started before a resize must never consume a new viewport's bytes. */
async function checkPickResize(surface: Awaited<ReturnType<typeof createSurface>>) {
    const { c, canvas } = surface;
    const gl = c.webgl.gl;
    const initial = c.identify(surface.point)?.id;
    if (!initial || gl.getError() !== gl.NO_ERROR) throw Error('Expected a clean, visible sphere before resizing.');
    const centre = () => Vec2.create(canvas.clientWidth / 2, canvas.clientHeight / 2);
    const draw = () => { c.requestDraw(); c.tick(now(), { isSynchronous: true }); };
    const size = (width: number, height: number) => {
        const host = canvas.parentElement!;
        host.style.width = width + 'px'; host.style.height = height + 'px';
        resizeCanvas(canvas, host);
        if (canvas.clientWidth !== width || canvas.clientHeight !== height) throw Error('Unexpected canvas layout.');
    };
    const same = (id: typeof initial | null) => id?.objectId === initial.objectId
        && id.instanceId === initial.instanceId && id.groupId === initial.groupId;
    // Keep a live read when a host repeats an unchanged layout. Then grow,
    // shrink, swap axes at equal area and grow by one CSS pixel.
    for (const [width, height] of [[480, 360], [720, 540], [360, 270], [270, 360], [271, 360]]) {
        const changed = canvas.clientWidth !== width || canvas.clientHeight !== height;
        draw();
        const pending = c.asyncIdentify(centre());
        if (!pending || pending.tryGet() !== 'pending') throw Error('Expected a pending screen pick.');
        if (changed) size(width, height);
        c.handleResize();
        const prior = await resolvedId(pending, 5000);
        const error = gl.getError();
        if (error !== gl.NO_ERROR || (changed ? prior !== null : !same(prior))) {
            throw Error(`Invalid pick after resize to ${width}x${height}: GL ${error}, hit ${JSON.stringify(prior)}`);
        }
        draw();
        // Verify the new pixel synchronously first. This also drains earlier
        // GPU work before testing the next fence under its own time budget.
        const picked = c.identify(centre())?.id ?? null;
        if (!same(picked)) throw Error(`Lost the sphere after resize to ${width}x${height}.`);
        draw();
        const fresh = c.asyncIdentify(centre());
        if (!fresh) throw Error('Expected another asynchronous pick.');
        const retired = changed ? pending.tryGet() : undefined;
        const hit = await resolvedId(fresh, 5000);
        const glError = gl.getError();
        if (retired !== undefined || !same(hit) || glError !== gl.NO_ERROR) {
            throw Error(`Sphere after resize: ${JSON.stringify({ width, height, initial, retired, hit, glError })}`);
        }
    }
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
        await checkPickResize(second);
        second.dispose(); second = undefined;
        const witness = first.c.identify(first.point);
        return { primary, peer, witness: witness?.id ?? null,
            witnessCameraUnchanged: witnessCamera === JSON.stringify(first.c.camera.getSnapshot()) };
    } finally { second?.dispose(); first?.dispose(); }
}
