from __future__ import annotations

import asyncio
import json
import sys

from molsysviewer.demo import demo
from molsysviewer.remote import RemoteSessionService, RenderWorkerConfig
from molsysviewer.viewer import MolSysView


async def main() -> None:
    print("MSV_REMOTE_STAGE=loading-demo", file=sys.stderr, flush=True)
    source_view = demo["pentalanine"]
    service = RemoteSessionService(RenderWorkerConfig(startup_timeout=30, shutdown_timeout=5))
    view = MolSysView(transport=service.channel)
    try:
        view.load(source_view.molsys, skip_digestion=True)
        print("MSV_REMOTE_STAGE=starting-service", file=sys.stderr, flush=True)
        client_url = await service.start()
        print("MSV_REMOTE_STAGE=launching-worker", file=sys.stderr, flush=True)
        diagnostics = await service.launch_worker()
        print("MSV_REMOTE_STAGE=waiting-for-structure", file=sys.stderr, flush=True)
        await service.worker_host.wait_for_structure(timeout=30)
        print(
            "MSV_REMOTE_SESSION="
            + json.dumps(
                {
                    "client_url": client_url,
                    "pid": diagnostics.pid,
                    "renderer": diagnostics.renderer,
                    "webgl2": diagnostics.webgl2,
                    "software_rendering": diagnostics.software_rendering,
                }
            ),
            flush=True,
        )
        upload_started = False
        while True:
            command = (await asyncio.to_thread(sys.stdin.readline)).strip()
            if not command:
                # EOF also follows an assertion failure in the browser. Close
                # the worker directly without waiting for more client input.
                # Record only state and lengths. URLs, request IDs and image
                # data belong to the authenticated session.
                image = view._last_image_export_event  # noqa: SLF001
                print(
                    "MSV_REMOTE_ABORT_STATE="
                    + json.dumps(
                        {
                            "worker_connected": service.worker_host.worker_connected.is_set(),
                            "worker_failed": service.worker_host.failure is not None,
                            "recoveries": service.worker_recovery_count,
                            "pending_images": len(view._pending_remote_image_downloads),  # noqa: SLF001
                            "image_reply": image is not None,
                            "image_failed": bool(image and (image.get("success") is False or image.get("error_type"))),
                            "published_bytes": {
                                media: len(data)
                                for _, media, data in service._downloads.values()  # noqa: SLF001
                                if media in {"image/png", "text/html"}
                            },
                        }
                    ),
                    file=sys.stderr,
                    flush=True,
                )
                return
            if command == "stop":
                if upload_started:
                    await service.worker_host.wait_for_structure(timeout=30)
                break
            if command == "prepare-upload":
                # The HTTP response acknowledges Python loading the file.
                # Require a fresh worker acknowledgement before teardown.
                service.worker_host.structure_complete.clear()
                upload_started = True
                print("MSV_REMOTE_UPLOAD_READY=true", flush=True)
                continue
            if command == "camera":
                previous = view._last_camera_snapshot  # noqa: SLF001
                view._request_camera_snapshot(timeout_s=0)  # noqa: SLF001
                await asyncio.wait_for(
                    _wait_until(lambda before=previous: view._last_camera_snapshot is not before),  # noqa: SLF001
                    timeout=10,
                )
                print("MSV_REMOTE_CAMERA=" + json.dumps(view._last_camera_snapshot), flush=True)  # noqa: SLF001
                continue
            if command == "selection":
                await asyncio.wait_for(_wait_until(lambda: view.get_last_click_event() is not None), timeout=10)
                pick = view.get_last_click_event()
                print(
                    "MSV_REMOTE_SELECTION="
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
            if command == "kill-worker":
                process = service.worker_host.worker._process  # noqa: SLF001
                if process is None:
                    raise RuntimeError("E2E render worker has no managed process")
                previous_pid = process.pid
                process.terminate()
                await process.wait()
                await asyncio.wait_for(
                    _wait_until(
                        lambda: service.worker_recovery_count == 1 or service.worker_recovery_state == "failed"
                    ),
                    timeout=45,
                )
                if service.worker_recovery_state == "failed":
                    raise RuntimeError(
                        "render-worker recovery failed: "
                        + json.dumps(
                            {
                                "service_failure": service.failure,
                                "host_failure": service.worker_host.failure,
                                "worker_failure": service.worker_host.worker.failure,
                                "worker_state": service.worker_host.worker.state,
                                "worker_connected": service.worker_host.worker_connected.is_set(),
                                "stderr_tail": service.worker_host.worker.stderr_tail,
                            }
                        )
                    )
                await service.worker_host.wait_for_structure(timeout=30)
                recovered = service.worker_host.worker.diagnostics
                if recovered is None:
                    raise RuntimeError("Recovered worker did not report renderer diagnostics")
                print(
                    "MSV_REMOTE_WORKER_RECOVERED="
                    + json.dumps(
                        {
                            "previous_pid": previous_pid,
                            "pid": recovered.pid,
                            "renderer": recovered.renderer,
                            "webgl2": recovered.webgl2,
                            "software_rendering": recovered.software_rendering,
                            "state": service.worker_recovery_state,
                        }
                    ),
                    flush=True,
                )
                continue
            raise ValueError(f"unknown E2E bridge command: {command}")
        peer_diagnostics = await service.worker_host.worker.peer_diagnostics()
        for event in (
            service.video_connected,
            service.input_channel_open,
            service.worker_input_received,
        ):
            try:
                await asyncio.wait_for(event.wait(), timeout=5)
            except TimeoutError:
                pass
        print(
            "MSV_REMOTE_RESULT="
            + json.dumps(
                {
                    "video_connected": service.video_connected.is_set(),
                    "input_channel_open": service.input_channel_open.is_set(),
                    "registrations": service.client_registration_count,
                    "worker_input_received": service.worker_input_received.is_set(),
                    "whole_visible": view.whole.visible,
                    "whole_representation": view.whole.representation,
                    "trajectory_frame": view.current_structure_index,
                    "n_atoms": int(view._molsys.get_n_atoms()) if view._molsys is not None else 0,
                    "label": view._last_label,
                    "active_selection_count": len(view.active_selection.atom_indices),
                    "context_kind": (view.get_last_context_event() or {}).get("kind"),
                    "context_action": (view.get_last_context_action_event() or {}).get("action"),
                    "service_failure": service.failure,
                    "worker_host_failure": service.worker_host.failure,
                    "worker_recovery_count": service.worker_recovery_count,
                    "worker_recovery_state": service.worker_recovery_state,
                    "worker_peer_diagnostics": peer_diagnostics,
                }
            ),
            flush=True,
        )
    finally:
        print("MSV_REMOTE_STAGE=closing-service", file=sys.stderr, flush=True)
        await service.close()
        view.close()
        source_view.close()


async def _wait_until(predicate) -> None:
    while not predicate():
        await asyncio.sleep(0.05)


asyncio.run(main())
