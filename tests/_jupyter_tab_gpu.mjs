/** Use the desktop compositor only for an explicitly requested visible run. */
export function visibleVulkan(hardware) {
    if (process.env.MOLSYSVIEWER_BENCHMARK_VISIBLE !== '1') return false;
    if (!hardware || !process.env.DISPLAY) throw Error('Visible Vulkan requires a hardware route and X11 display.');
    return true;
}

export async function desktopWitness(page) {
    const screen = await page.evaluate(() => ({
        state: document.visibilityState, width: window.screen.width, height: window.screen.height,
        outerWidth: window.outerWidth, outerHeight: window.outerHeight, dpr: window.devicePixelRatio,
    }));
    if (screen.state !== 'visible' || !screen.outerWidth || !screen.outerHeight) {
        throw Error('The browser window is not visible on the desktop.');
    }
    return screen;
}

export function tabVulkanArgs(route, visible = false) {
    const args = ['--enable-gpu', '--use-gl=angle', '--use-angle=vulkan', '--disable-software-rasterizer'];
    if (route === 'angle') return args;
    if (route === 'compositor') {
        args.splice(3, 0, '--enable-features=Vulkan', ...(visible ? [] : ['--disable-vulkan-surface']));
        return args;
    }
    throw Error('Select angle or compositor for the tab Vulkan control.');
}

export async function gpuProcesses(session) {
    const { processInfo } = await session.send('SystemInfo.getProcessInfo');
    return processInfo.filter(p => p.type.toLowerCase() === 'gpu').map(p => p.id);
}

/** Keep each native observation even when the process changes during a run. */
export async function checkGpuProcess(session, report, stage) {
    const processes = await gpuProcesses(session);
    report.gpu_processes[stage] = processes;
    const [pid] = processes;
    if (processes.length !== 1 || !Number.isSafeInteger(pid) || pid <= 0) {
        throw new Error(`Expected one Chromium GPU process at ${stage}`);
    }
    if (stage === "startup") report.gpu_pid = pid;
    if (pid !== report.gpu_pid) throw new Error(`Chromium GPU process changed at ${stage}`);
}

export function tabSurface(page) {
    return page.evaluate(() => {
        const host = document.querySelector('[data-active-view-id]');
        const selected = document.querySelector('[role="tab"][data-view-id][aria-selected="true"]');
        const canvases = [...(host?.children ?? [])].map(element => {
            const node = element.querySelector('[data-molsysviewer-canvas-output]');
            const controller = node && window.collectionControllers?.get(node);
            const gl = controller?.plugin.canvas3d?.webgl.gl;
            return {
                view: element.dataset.molsysviewerCollectionCanvas,
                controller: controller?.model.get('runtime_viewer_id'),
                lost: gl?.isContextLost() ?? null,
            };
        });
        return {
            events: window.tabContextEvents, controllers: window.retiredControllers?.length,
            selected: selected?.dataset.viewId, active: host?.dataset.activeViewId, canvases,
        };
    }).catch(() => null);
}

export async function watchTabGPU(browser, page, route) {
    const session = await browser.newBrowserCDPSession();
    const initial = await gpuProcesses(session);
    return async stage => {
        const final = await gpuProcesses(session).catch(() => []);
        const surface = await tabSurface(page);
        return { stage, route, initial, final, surface };
    };
}
