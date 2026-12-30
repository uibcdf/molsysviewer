/** Observe a cold mount without retaining any controller or notebook node in the trace. */
export function installTabClock() {
    const mounts = new WeakMap(), listeners = new WeakMap();
    const now = () => performance.now();
    let count = 0, pending;
    window.addEventListener('click', event => {
        const button = event.target.closest?.('[role="tab"][data-view-id]');
        if (button) pending = { click: now(), target: button.dataset.viewId };
    }, true);
    new MutationObserver(records => {
        for (const { target } of records) {
            if (pending && target.dataset.activeViewId === pending.target) pending.active ??= now();
        }
    }).observe(document, { subtree: true, attributes: true, attributeFilter: ['data-active-view-id'] });

    window.traceCollection = Controller => {
        const create = Controller.create;
        Controller.create = async function (...args) {
            const start = now();
            const controller = await create.apply(this, args);
            const host = controller.canvasHost.closest('[data-molsysviewer-collection-canvas]');
            const mount = { serial: ++count, start, created: now(), host: host?.dataset.molsysviewerCollectionCanvas };
            mount.prefix = [];
            // Observe the member's draw request independently of its queued application.
            const incoming = message => {
                if (message?.action !== 'draw_collection_mount') return;
                if (mount.received !== undefined) throw Error('Repeated draw request for this mount');
                mount.received = now();
                mount.camera = Boolean(message.payload.camera);
                controller.model.off('msg:custom', incoming);
            };
            controller.model.on('msg:custom', incoming);
            listeners.set(controller, incoming);
            mounts.set(controller, mount);
            return controller;
        };
        for (const [name, start, end] of [
            ['loadArrayNativeMolSysPayload', 'load', 'loaded'],
            ['waitForCollectionDraw', 'wait', 'drawn'],
        ]) {
            const method = Controller.prototype[name];
            Controller.prototype[name] = async function (...args) {
                const row = mounts.get(this);
                if (!row || start in row) throw new Error('Missing or repeated cold mount stage: ' + name);
                row[start] = now();
                const value = await method.apply(this, args);
                row[end] = now();
                return value;
            };
        }
        for (const method of ['handleMessage', 'setCameraSnapshot']) {
            const original = Controller.prototype[method];
            Controller.prototype[method] = async function (...args) {
                const row = mounts.get(this);
                if (!row || row.wait !== undefined) return original.apply(this, args);
                const entry = {op: method === 'handleMessage' ? args[0]?.op : method, start: now()};
                row.prefix.push(entry);
                try {
                    return await original.apply(this, args);
                } finally {
                    entry.end = now();
                }
            };
        }
        const dispose = Controller.prototype.dispose;
        Controller.prototype.dispose = function (...args) {
            const old = mounts.get(this);
            if (old) this.model.off('msg:custom', listeners.get(this));
            const start = now();
            const value = dispose.apply(this, args);
            if (old && pending) Object.assign(pending, { retired: old.serial, dispose: start, disposed: now() });
            return value;
        };
    };
    window.readCollectionClock = controller => {
        const gl = controller.plugin.canvas3d.webgl.gl;
        const trace = { ...pending, ...mounts.get(controller), sampled: now(),
            buffer: [gl.drawingBufferWidth, gl.drawingBufferHeight], dpr: window.devicePixelRatio };
        pending = undefined;
        return trace;
    };
}
