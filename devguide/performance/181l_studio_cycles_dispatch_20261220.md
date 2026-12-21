# Starting a prepared Cycles still from Studio

MolSysViewer `c84bd42f` enabled **Render with Cycles (CPU)** in the
embedded Studio. The Chromium control used the real 181L publication
session, the self-contained editable Blender project and Blender
4.5.17 LTS. It changed the camera from the project's original position
to `[37, -2, 60]` Å, started a 96-sample Cycles render, then moved the
live camera to `[57, 19, 53]` Å while the Blender process was running.
The 800 × 600 PNG used the captured pose. The check compared the
direction of the requested camera with the rendered Blender transform.
[Inputs, commands, screenshot and receipt](../development_data.md#december-20-studio-cycles-dispatch)

A second click started a different Blender process. The cancel button
reaped that process, preserved the earlier PNG and retained its
receipt. Adding a sphere changed the scene binding and Studio
refused the next request before launching Blender. The same panel
then displayed and downloaded the previously qualified OptiX still.
The live camera kept its later position. The control found the preview
and the job state absent from the portable export messages.
[OptiX reference run](181l_cycles_optix_20261220.md)

## Run with the prepared pair

Open the original saved session. Give MolSysViewer the matching
trusted `.blend` and select a Blender executable. The default lookup
uses Blender on PATH. Explicit Python configuration can also select
one physical NVIDIA GPU by UUID for OptiX.

```python
from pathlib import Path

import molsysviewer as msv

root = Path("/fast_data_2/MolI/molsysviewer/local_data/qualification/pre-1.0")
session = root / "2026-12-15-181l-publication/publication-egl/181L-publication.msv"
project = root / "2026-12-20-181l-editable-blender/181L.blend"
view = msv.load_session(session)
view.export.configure_cycles_still(project, session_path=session)
display(view.widget)
```

Use **Studio → Export → Cycles still**. Reframe the live perspective
view and click **Render with Cycles (CPU)**. Download the completed PNG
in Studio. Read `view.export.last_cycles_still_observation` for the
input hashes, captured camera, Blender build and actual device. The
current control uses the fixed 800 × 600 still profile.

## Next receiving checks

The run used the production widget runtime and Python view via the
adapted notebook transport on Linux and Python 3.14.10. Chromium
completed the check in 49.0 s. TypeScript, 539 JavaScript unit tests
and 148 focused Python tests passed. The Python run skipped the
unselected physical OptiX and real Jupyter Movie lanes.

The [native Jupyter follow-up](181l_jupyter_cycles_20261220.md)
verified direct OptiX dispatch and an unavailable device. Qualify
visible Qt separately. The initial adapter binds the prepared
single-structure 181L project. Extend the portable project contract
with a TcTIM control that carries the exact scientific values and colours.
