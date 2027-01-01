/** Launch and identify the headless tab receiver, including GPU restarts before a switch. */
export function tabVulkanArgs(route) {
    const args = ['--enable-gpu', '--use-gl=angle', '--use-angle=vulkan', '--disable-software-rasterizer'];
    if (route === 'angle') return args;
    if (route === 'compositor') {
        args.splice(3, 0, '--enable-features=Vulkan', '--disable-vulkan-surface');
        return args;
    }
    throw Error('Select angle or compositor for the tab Vulkan control.');
}

export async function gpuProcesses(session) {
    const { processInfo } = await session.send('SystemInfo.getProcessInfo');
    return processInfo.filter(p => p.type.toLowerCase() === 'gpu').map(p => p.id);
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
