"""One optional CPU Blender child with pinned inputs and a bounded idle lifetime."""

import asyncio
import json
import os
import shutil
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory

from .cycles_worker import WORKER, _read_result, _retire, _sha256


class WarmCyclesWorker:
    """Serve a serial linked comparison without keeping a process when idle."""

    def __init__(self, studio, *, idle_seconds=5):
        self.studio = studio
        self.idle_seconds = idle_seconds
        self._loop = asyncio.get_running_loop()
        self._worker_sha256 = _sha256(WORKER)
        self._number = 0
        self._launch = self._scratch = self._retiring = self._expiry = None

    def _verify(self):
        return (
            _sha256(self.studio.executable) == self.studio.executable_sha256
            and _sha256(self.studio.project) == self.studio.project_sha256
            and _sha256(WORKER) == self._worker_sha256
        )

    async def _start(self):
        self._scratch = TemporaryDirectory(prefix="msv-linked-warm-")
        work = Path(self._scratch.name)
        script = work / WORKER.name
        shutil.copyfile(self.studio.project, work / "input.blend")
        shutil.copyfile(WORKER, script)
        if _sha256(work / "input.blend") != self.studio.project_sha256 or _sha256(script) != self._worker_sha256:
            raise ValueError("A linked Blender input changed while preparing the worker.")
        self._launch = self._loop.create_task(
            asyncio.create_subprocess_exec(
                str(self.studio.executable),
                "--background",
                "--factory-startup",
                "--disable-autoexec",
                "--offline-mode",
                "--threads",
                "2",
                "--python-exit-code",
                "71",
                "--python",
                str(script),
                "--",
                str(work),
                "--serve",
                cwd=work,
                env={
                    **os.environ,
                    "BLENDER_USER_RESOURCES": str(work / "profile"),
                    "TMPDIR": str(work),
                    "OMP_NUM_THREADS": "1",
                    "OPENBLAS_NUM_THREADS": "1",
                },
                start_new_session=True,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
                limit=32 * 1024,
            )
        )

    def _begin_retirement(self):
        launch, scratch = self._launch, self._scratch
        self._launch = self._scratch = None
        if launch is None and scratch is None:
            return

        async def stop():
            try:
                if launch is not None:
                    await _retire(launch)
            finally:
                if scratch is not None:
                    scratch.cleanup()

        self._retiring = self._loop.create_task(stop())

    async def render(self, recipe, size, samples):
        if self._expiry is not None:
            self._expiry.cancel()
        if self._retiring is not None:
            await asyncio.shield(self._retiring)
            self._retiring = None
        if not await asyncio.to_thread(self._verify):
            await self.close()
            raise ValueError("A linked Blender input changed after configuration.")
        try:
            async with asyncio.timeout(30):
                if self._launch is None:
                    await self._start()
                process = await asyncio.shield(self._launch)
                self._number += 1
                job = str(self._number)
                folder = Path(self._scratch.name) / job
                folder.mkdir()
                try:
                    request = {
                        "size_px": list(size),
                        "samples": samples,
                        "seed": 181,
                        "threads": 2,
                        "denoise": False,
                        "live_camera": recipe["camera"],
                        "live_sections": recipe["sections"],
                        "source_session_sha256": self.studio.source_sha256,
                    }
                    (folder / "request.json").write_text(json.dumps(request, allow_nan=False))
                    process.stdin.write(f"{job}\n".encode())
                    await process.stdin.drain()
                    tail = deque(maxlen=10)
                    while line := await process.stdout.readline():
                        if line.strip() == f"MSV_CYCLES done {job}".encode():
                            break
                        tail.append(line.decode(errors="replace").strip()[:1024])
                    else:
                        raise RuntimeError("The linked Blender child exited. " + "\n".join(tail))
                    receipt = _read_result(folder, request) | {
                        "project_sha256": self.studio.project_sha256,
                        "script_sha256": self._worker_sha256,
                        "executable_sha256": self.studio.executable_sha256,
                    }
                    data = (folder / "still.png").read_bytes()
                finally:
                    shutil.rmtree(folder)
        except BaseException:
            await self.close()
            raise
        self._expiry = self._loop.call_later(self.idle_seconds, self._begin_retirement)
        return data, receipt, process.pid

    async def close(self):
        """Retire the child and await the cleanup of its private project."""
        if self._expiry is not None:
            self._expiry.cancel()
            self._expiry = None
        self._begin_retirement()
        if self._retiring is not None:
            await asyncio.shield(self._retiring)
            self._retiring = None
