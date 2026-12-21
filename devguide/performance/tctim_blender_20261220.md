# Measured TcTIM in an editable Blender project

MolSysViewer `5e2d7dcf` prepared the measured 1TCD interface as the
second Cycles scene. The portable input carries original frame 0,
103 unordered contact pairs with query rows and relation indices, 68
opposite-chain Cα minima and the fixed Viridis mapping from 4 to 8 Å.
The fresh Blender process reopened all 68 editable spheres with their
atom index, chain, residue, minimum and opposite atom. It recovered
the linked vector plot from the project text and verified the colour
and geometry of every site. [Shared artifacts and replay](../development_data.md#december-20-editable-tctim-and-studio-cycles)

## Geometry and measurements

The [browser readback](../../molsysviewer/js/tests/perf/tctim-blender-native.ts)
replayed the verified illustration fixture. Its 800 × 600 WebGL2
canvas reported 3,983 atoms, the published perspective camera and
68 scalar sites at the native 1.7 Å radius. The [numeric reader](../../devtools/benchmarks/rendering_tctim_blender.py)
recovered the original measurement query and the vector plot. It
recomputed each of the 103 pair distances from the source coordinates
and checked each selected minimum against its query row, opposite
atom and plotted mark. The plot retains both evaluated sites beyond
the cutoff as separate cells. The contact layer was hidden in the
source view, so the measured rows travel as data.
[Source quantitative controls](tctim_plot_20261218.md#recover-the-science)

The native cartoon GLB labels its material opaque and carries a
binary visibility mask in the vertex alphas. The transfer removed
26,140 hidden triangles and retained 149,244 visible triangles in
two editable meshes. A triangle that mixes visibility values fails
the transfer. The scene applies the same proper rotation used for
181L and a scale of 10 Å per Blender unit. The reopened projected
centres agreed with the native canvas within 0.00005 px in this run. The builder
assigns exact sRGB values to the spheres through linear material
inputs. Cycles lighting changes the displayed values. The embedded
plot and scientific record supply the numeric distances and scale.

## Live Studio and the prepared pair

At `a8551d5c` the real Jupyter kernel switched between CPU and the selected RTX
2080 Ti through OptiX. Both routes exported the PNG using the same
full camera. The live canvas moved while the CPU render was active. The test
downloaded and verified both images, then checked the cancellation
and unavailable-device behaviour. The output includes the
independent NVIDIA compute observation.
[Native receiving procedure](../development_data.md#december-20-editable-tctim-and-studio-cycles)

One rehearsal exposed a launcher-dependent file resolution failure.
Blender looked for the relative project argument in the checkout
when the inherited `PWD` differed from the child working directory.
The worker now passes the absolute staged project path. The CPU
lifecycle control deliberately sets a different launcher `PWD`.
The 181L regression also exposed a startup ordering issue in the
test. The browser now waits for the saved camera before requesting
the new pose.

The final revision passed all four native notebook cases on each
scene and ten focused worker, device, preview and mask tests. The
1TCD CPU PNG reproduced the independent worker render byte for byte.

On an active notebook, open the prepared pair explicitly.

```python
from pathlib import Path

import molsysviewer as msv

base = Path("/fast_data_2/MolI/molsysviewer/local_data/qualification/pre-1.0")
session = base / "2026-12-18-tctim-scalar-egl/distances.msv"
project = base / "2026-12-20-tctim-blender/receiver/1TCD.blend"
view = msv.load_session(session)
view.export.configure_cycles_still(project, session_path=session)
display(view)
```

Use **Studio → Export → Cycles still**. In Blender, the named
collections keep the context mesh and both sets of Cα sites
editable. **TcTIM linked distances.svg** is available in the Text
Editor and as a separate vector file. The browser control qualifies
one measured frame and a perspective camera. Visible Qt, installed
artifacts and the interim human print review remain separate checks.
