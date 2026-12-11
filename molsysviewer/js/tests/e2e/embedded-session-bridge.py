"""Two independent client-rendered panels for the experimental host example."""

import asyncio
import json
import sys
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from molsysviewer.demo import demo
from molsysviewer.remote import RemoteSessionService
from molsysviewer.viewer import MolSysView


@asynccontextmanager
async def open_panel(load, *, admitted_origin=None):
    """Use one service and Python view per panel. Keep the URL in the host process."""
    port = 0 if admitted_origin is None else urlsplit(admitted_origin).port
    service = RemoteSessionService(render_on="client", listen_port=port)
    with MolSysView(transport=service.channel) as view:
        try:
            load(view)
            await service.start()
            if admitted_origin is not None and service.origin != admitted_origin:
                raise RuntimeError("The reopened panel changed its host-approved origin")
            yield service, view
        finally:
            await service.close()


async def expect(command):
    if (await asyncio.to_thread(sys.stdin.readline)).strip() != command:
        raise RuntimeError(f"Expected host step {command}")


async def ready(service):
    async with asyncio.timeout(30):
        await service.client_render_ready.wait()
        await service.client_structure_complete.wait()
    assert service.client_registration_count == 1
    assert service.failure is None


async def main():
    with demo["dialanine"] as witness, demo["pentalanine"] as source:

        def load(view):
            view.load(source.molsys)
            view.selections.add("first", atom_indices=[0, 18])
            view.selections.add("second", atom_indices=[1, 19])

        async with open_panel(lambda view: view.load(witness.molsys)) as (other, independent):
            origin = None
            for cycle in range(2):
                async with open_panel(load, admitted_origin=origin) as (service, view):
                    origin = service.origin
                    # Only the parent test reads this private pipe. Never log these URLs.
                    urls = {"panel": service.client_url, "witness": other.client_url}
                    print("MSV_EMBED=" + json.dumps(urls), flush=True)
                    await expect("attached")
                    await ready(service)
                    await ready(other)
                    assert view.active_selection.atom_indices == []
                    if cycle == 0:
                        independent.active_selection.set([2])
                    assert independent.active_selection.atom_indices == [2]
                    view.active_selection.set([0, 18])
                    print("MSV_SELECTED=true", flush=True)
                    await expect("activated")
                    async with asyncio.timeout(10):
                        while view.active_selection.atom_indices != [1, 19]:
                            await asyncio.sleep(0.025)
                    assert service.client_registration_count == 1
                    print("MSV_RETURNED=" + json.dumps(view.active_selection.atom_indices), flush=True)
                    await expect("removed")
                    async with asyncio.timeout(10):
                        while service.client_registered.is_set():
                            await asyncio.sleep(0.025)
                assert view.closed
                await ready(other)
                assert independent.active_selection.atom_indices == [2]
            independent.active_selection.set([2, 3, 4])
            print("MSV_SURVIVED=true", flush=True)
            await expect("stop")


asyncio.run(main())
