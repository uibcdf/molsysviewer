from __future__ import annotations

import asyncio
import json
import sys

from molsysviewer.demo import demo
from molsysviewer.remote import RemoteSessionService
from molsysviewer.viewer import MolSysView

from molsysviewer import AddonPanelSpec, AddonPanelWidget, AddonSpec, AddonWorkspaceSpec, addons


class RemoteReportPanel(AddonPanelWidget):
    _esm = """
let mounts = 0;
export function render({model, el}) {
    el.dataset.remotePanelMounts = String(++mounts);
    const output = document.createElement('output');
    output.dataset.remotePanelState = 'true';
    el.appendChild(output);
    const receive = message => {
        if (message.type === 'state') output.textContent = message.state.summary;
    };
    model.on('msg:custom', receive);
    return () => {
        model.off('msg:custom', receive);
        document.body.dataset.remotePanelUnmounted = 'true';
    };
}
"""

    def on_mount(self, view, *, skip_digestion=False):
        self.push_state({"summary": "Panel state from Python"})


async def main() -> None:
    addon_panel = "--addon-panel" in sys.argv
    source_view = demo["dialanine" if addon_panel else "pentalanine"]
    service = RemoteSessionService(render_on="client")
    view = MolSysView(transport=service.channel)
    if addon_panel:
        addons.register(
            AddonSpec(
                name="remote-report",
                workspaces=(AddonWorkspaceSpec(id="remote-report", title="Remote report", entry_panel="report"),),
                panels=(AddonPanelSpec(id="report", title="Report", widget_class=f"{__name__}.RemoteReportPanel"),),
            )
        )
    try:
        if addon_panel:
            view.addons.enable("remote-report")
        view.load(source_view.molsys, skip_digestion=True)
        client_url = await service.start()
        print("MSV_CLIENT_RENDER_SESSION=" + json.dumps({"client_url": client_url}), flush=True)
        picks = asyncio.Queue()
        while True:
            command = (await asyncio.to_thread(sys.stdin.readline)).strip()
            if command == "stop" or not command:
                break
            if command == "open-workbench":
                view.set_panel_mode("addons")
                continue
            if command == "client-structure":
                await asyncio.wait_for(service.client_structure_complete.wait(), timeout=30)
                print(
                    "MSV_CLIENT_RENDER_STRUCTURE=" + json.dumps({"registrations": service.client_registration_count}),
                    flush=True,
                )
                continue
            if command == "camera":
                previous = view._last_camera_snapshot  # noqa: SLF001
                view._request_camera_snapshot(timeout_s=0)  # noqa: SLF001
                async with asyncio.timeout(10):
                    while view._last_camera_snapshot is previous:  # noqa: SLF001
                        await asyncio.sleep(0.025)
                print(
                    "MSV_CLIENT_RENDER_CAMERA=" + json.dumps(view._last_camera_snapshot),  # noqa: SLF001
                    flush=True,
                )
                continue
            if command == "arm-pick":
                view.on_click(picks.put_nowait)
                print("MSV_PICK_READY=true", flush=True)
                continue
            if command == "molecular-pick":
                try:
                    async with asyncio.timeout(10):
                        pick = await picks.get()
                        while pick["kind"] == "structure" and not view.active_selection.atom_indices:
                            await asyncio.sleep(0.025)
                finally:
                    view.off_click(picks.put_nowait)
                print(
                    "MSV_CLIENT_RENDER_SELECTION="
                    + json.dumps(
                        {
                            "kind": pick["kind"],
                            "picked": pick.get("atom_indices", []),
                            "selected": view.active_selection.atom_indices,
                        }
                    ),
                    flush=True,
                )
                continue
            if command == "state":
                print(
                    "MSV_CLIENT_RENDER_STATE="
                    + json.dumps(
                        {
                            "n_atoms": int(view._molsys.get_n_atoms()),  # noqa: SLF001
                            "selection_count": len(view.active_selection.atom_indices),
                            "trajectory_frame": view.current_structure_index,
                            "whole_representation": view.whole.representation,
                        }
                    ),
                    flush=True,
                )
                continue
            raise ValueError(f"unknown E2E bridge command: {command}")
        try:
            await asyncio.wait_for(service.client_structure_complete.wait(), timeout=30)
        except TimeoutError:
            pass
        print(
            "MSV_CLIENT_RENDER_RESULT="
            + json.dumps(
                {
                    "ready": service.client_render_ready.is_set(),
                    "structure_complete": service.client_structure_complete.is_set(),
                    "n_atoms": int(view._molsys.get_n_atoms()),  # noqa: SLF001
                    "registrations": service.client_registration_count,
                    "whole_representation": view.whole.representation,
                    "active_selection_count": len(view.active_selection.atom_indices),
                    "trajectory_frame": view.current_structure_index,
                    "service_failure": service.failure,
                }
            ),
            flush=True,
        )
    finally:
        await service.close()
        view.close()
        source_view.close()
        if addon_panel:
            addons.unregister("remote-report")


asyncio.run(main())
