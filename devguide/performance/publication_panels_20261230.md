# P7 named publication panels

**December 30, 2026.** The two-panel figure took 7.44 s to
compose and publish at the median with the environment that
reproduced the reference PNG. Replaying the ZIP took 4.92 s.
The Mesa control took 16.47 s to publish and 5.95 s to replay.
Separate renderer probes identified ANGLE on the RTX 2080 Ti
and ANGLE on llvmpipe respectively.

## Verification

The [native pair](../../tests/test_publication_panels.py#L188)
uses the public `PublicationSpec.compose_views` call with a
new bundle destination. The original fixture checks the molecule,
print geometry and immutable proof. The driver also reads the ZIP,
verifies the embedded PNG and both MSV hashes and runs
`PublicationSpec.replay_views`. Each of six fresh processes
reproduced its own figure and both panel hashes exactly.

The first panel shows pentalanine at local index 2, frame 3 of
the source sequence 0, 8, 3. The second shows dialanine at
index 0. The projected alpha mask covered at least 60 of the 62
pentalanine atoms at the chosen frame and fewer than 30 at
frame 0. All 22 dialanine atoms matched. The orthographic
scale was 0.08946443 Å per pixel for both panels. The RMSF key
in nanometres had one missing value among three groups.
These are supplied examples.

The transparent sheet measured 886 × 490 pixels at 150 ppi.
Each scene measured 416 × 324. The fixture checked clear
borders and opaque headings. The cameras, coordinate hashes,
atom colours, frame mappings, panel rectangles and legend agreed
across both environments. Each capture froze fresh sessions.

For the failure check the driver replaced the temporary B
session with A after A had rendered. The second capture rejected
the changed session. The earlier PNG and ZIP retained their
hashes. The new destination stayed absent until a successful
retry. All temporary sessions and Qt views were retired.

## Renderer comparison

The first series used explicit Mesa and Vulkan settings.
It differed from the [December 27 pair](../development_data.md#december-27-named-publication-panels)
at 2,829 pixels, with 2,139 in A and 690 in B. The geometry
outside the two scenes was identical. The original revision
`f28e4488` with its providers produced the same alternate PNG
under these settings. With the overrides removed, that revision
and all three current runs matched the archived PNG byte for byte.

The isolated controls reproduced the alternate image with
`__EGL_VENDOR_LIBRARY_FILENAMES` set to
`/usr/share/glvnd/egl_vendor.d/50_mesa.json` alone.
Changing only `LIBGL_ALWAYS_SOFTWARE`, `GALLIUM_DRIVER`,
`LP_NUM_THREADS` or `VK_DRIVER_FILES` kept the reference pixels.
The single-variable controls used the earlier providers with
the current MolSysViewer.

Both Qt WebEngine 6.11.2 profiles requested SwiftShader. A separate
probe read the actual WebGL2 renderer and buffer on each panel
after capture. With the default EGL selection it reported ANGLE
on NVIDIA GeForce RTX 2080 Ti. With Mesa it reported ANGLE on
llvmpipe with LLVM 22.1.2. Both used OpenGL ES 3.2 at device
pixel ratio 1. The probes reproduced the corresponding PNGs.
These observations establish the current paths. The December 27
records lack a renderer query.

## Timings

The clock starts at `compose_views` with the project prepared
and stops when the proof and ZIP are available. The separate
replay runs in the same process. Panel intervals include session
reopening and Qt export. Grid layout, compositing, PNG encoding
and bundle publication are separate. Values are milliseconds.

| Reference configuration | Run 1 | Run 2 | Run 3 | Median |
| --- | ---: | ---: | ---: | ---: |
| Compose and publish | 7074.85 | 7437.68 | 7529.12 | 7437.68 |
| Panel A | 4141.28 | 4462.62 | 4509.57 | 4462.62 |
| Panel B | 2755.21 | 2787.94 | 2841.14 | 2787.94 |
| Replay | 4865.07 | 4919.59 | 5151.91 | 4919.59 |

| Median operation | Reference | Mesa |
| --- | ---: | ---: |
| Prepare grid | 15.16 | 16.47 |
| Freeze both sessions | 77.16 | 66.24 |
| Qt export A | 4222.16 | 10902.82 |
| Qt export B | 2499.19 | 4853.75 |
| Composite both images | 2.36 | 3.95 |
| Encode final PNG | 17.28 | 15.90 |
| Publish ZIP | 6.90 | 7.03 |
| Compose and publish | 7437.68 | 16474.82 |
| Replay | 4919.59 | 5945.59 |

The Qt exports account for most of the elapsed time. The runs
were grouped by configuration. The timings describe the two
raster outputs from the same code. The 23 focused publication tests passed with two
Cycles cases deselected. The physical print review and hosted
CI remain pending.

## Replay

Use the [shared record](../development_data.md#december-30-publication-panels)
and the [frozen providers](marked_png_20261230.md#replay) at
`b5acd6e4`. Verify the runtime, 16 provider and package modules
and four panel and fixture modules against the retained records.
Set `R` to the verified directory and `W` to fresh scratch.
Review the drivers first. The commands run from the checkout.

```bash
cp "$R/driver.py.txt" "$W/driver.py"
cp "$R/diagnostic.py.txt" "$W/diagnostic.py"
cp "$R/gl.py.txt" "$W/gl.py"
bash -euo pipefail "$R/panelnormal.sh.txt"
```

The launch scripts record the original temporary directory.
Replace its path with the new task-owned directory before use.
The reference script clears the five graphics overrides and
sets the Qt flags. Use a separate scratch directory for the
Mesa timing series and add the five settings from the start
of the script back before the run loop. The diagnostic scripts
use the [older providers](opening_baseline_20261226.md#reproduce-the-series)
with MolSysMT `865997f7` and PyUnitWizard `0185077f`.
Use `$W/oldmt` and `$W/oldunits` for these exports and
`$W/old` for the original MolSysViewer tree. Verify the old
source inventory and native extension before running the controls.
The offline verifier checks the recorded measurements and hashes.
