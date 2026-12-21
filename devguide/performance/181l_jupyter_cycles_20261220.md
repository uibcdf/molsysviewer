# 181L Cycles rendering in a native Jupyter notebook

MolSysViewer `d3dc083c` ran the prepared 181L project through
JupyterLab, ipykernel, anywidget and the embedded Studio. The same
kernel rendered on CPU and on the selected RTX 2080 Ti through
OptiX. The browser saved both PNGs using **Download Cycles PNG** and
checked their bytes against the producing receipts.
[Replay command and shared evidence](../development_data.md#december-20-native-jupyter-cycles)

| Control | Observation |
| --- | --- |
| CPU still | Studio captured a perspective camera at `[37, -2, 60]` Å and produced an 800 × 600 still. The canvas moved to `[57, 19, 53]` Å while the kernel's Blender child was active. |
| Cancellation | Studio stopped a second Blender process. The earlier PNG and Python receipt survived. The kernel reported zero remaining Blender children and frontend capture requests. |
| Unavailable OptiX device | A complete UUID absent from the NVIDIA inventory produced the specific device error. No Blender child or replacement PNG appeared, and Python retained the CPU receipt. |
| Physical OptiX | Studio restored the full CPU pose, including the up vector. CPU and OptiX receipts recorded the same Blender camera transform. NVIDIA's compute inventory associated the kernel's Blender child with the selected UUID. |

The CPU and OptiX runs used 96 and 48 samples respectively. The
checks cover device and camera fidelity, the original scientific
source and the bytes delivered to the browser. The earlier
[matched-sampling image study](181l_cycles_optix_20261220.md)
provides the controlled pixel comparison.

The first hardware rehearsal reached OptiX but failed the comparison
of the camera transforms. It restored only the camera position for
the second render and the captured up vectors differed. The retained
control resets and verifies the complete camera before comparing the
two producer transforms.

The new device diagnostic distinguishes an unavailable GPU before
worker launch. The last successful receipt belongs to the view and
stays available after reconfiguring the render device. The evidence
records the actual kernel imports, Blender executable and runtime
hashes, NVIDIA process observation and process cleanup. The four
notebook cases ran in 56.5 seconds in JupyterLab 4.6.6, Chrome
159.0.8154.58 and Python 3.14.10. All eight selected engine and
receiving tests passed. Visible Qt,
installed-package qualification and wider scene transfer remain open.

## Transfer to TcTIM

The [TcTIM follow-up](tctim_blender_20261220.md) completed the second
editable project and repeated both device routes in native Jupyter.

Use the [measured 1TCD interface](tctim_plot_20261218.md) and the
[independent illustration fixture](tctim_illustration_20261220.md)
as the second scene. Preserve the saved frame, all 103 contact rows,
68 Cα minima with their atom pairs, and the exact 4–8 Å Viridis
mapping before handing geometry to Blender. Verify the recovered
values and linked plot independently of the lit molecular image.
The two-paper comparison already shows that lighting can change
apparent colour while the scalar assignments stay fixed. The existing
scalar, plot and illustration controls passed all 25 checks before
the transfer.
