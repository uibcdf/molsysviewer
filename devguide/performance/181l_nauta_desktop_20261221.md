# 181L on the Nauta desktop

On December 21, 2026, two GPU controls ran on Nauta's active Wayland seat.
The Quadro M2000 drove the display. The second browser trial selected the
GeForce GTX 1080 for Vulkan. Both used NVIDIA driver 580.196.07.
[Evidence and replay](../development_data.md#december-21-visible-181l-on-nauta)

## Linked Cycles in installed Qt

MolSysViewer `076fb2e0` and MolSysMT `93532a1b` ran from their exact local
wheels with Python 3.14.10 and Qt 6.11.2. The receiver verified 4,474
installed wheel members, then checked the paths and hashes of 1,952
loaded modules. Qt ran through XWayland (`xcb`) with WebGL2 on the
Quadro M2000. Blender 4.5.17 rendered the prepared project with Cycles on
CPU.

| Control | Observed result |
| --- | --- |
| Native input | A Qt mouse drag changed the camera. A native click selected 181L water HOH 326 O, source index 1438. The canvas showed the Asp10 O callout. |
| Approval | The approved PNG retained the original camera and section while the live preview advanced to the edited camera and section. |
| Cancellation | Closing the dock cancelled the running Blender job, removed its worker and left the Qt canvas open. No cancelled PNG was written. |
| Reopen | Opening the original session again restored the original `open-channel` cut and produced a fresh linked preview. |

The Qt control passed in 101.4 s. The receipt retains the displayed dock,
the independently rendered PNG and the exact wheels. This checks the
prepared 181L workflow on this desktop configuration.

## Visible Mol* Vulkan presentation

Chrome 158.0.8127.107 ran the frozen upstream Mol* `3e4c9b42` build. Both
WebGL2 and WebGPU picked Asp10 O in chain A, model 1, source index 82.
Browser screenshots contained scene pixels while Mol* viewport readbacks
were fully transparent.

| Visible route | Readback and device outcome |
| --- | --- |
| Default Chromium, Quadro M2000 | WebGL2 returned the same PNG for all five stages. WebGPU's baseline foreground overlap with the display was zero. Dawn recorded `VK_ERROR_OUT_OF_DEVICE_MEMORY` before the planned device-loss control. |
| Native Wayland, GTX 1080 for WebGPU | WebGPU reached the planned device loss and automatically fell back to WebGL2 on the Quadro. It kept eight selected Asp10 residue atoms and dropped zero renderables. Baseline and recovered viewport readbacks were still transparent. |

The visible presentation gate remains open. The two adapter trials
separate the observed Quadro allocation failure from the readback
discrepancy, which also occurred on the GTX 1080. The earlier Ixtlilton
offscreen control used a different Chrome version and GPU. An upstream
reproduction should isolate the viewport capture before changing the
provider or promoting WebGPU.

## Nauta restart investigation

The visible GTX 1080 trial finished at 16:28:10. A subsequent headless
trial was interrupted before it returned a receipt. The last persisted
entry from the previous boot was at 16:28:28. The next boot began at
16:29:30 local time on December 21. Systemd recorded no orderly shutdown,
EXT4 replayed its journal on `sda1`, and journald reported an unclean
user journal. The December 2 boot at 08:58 also showed filesystem recovery
and an unclean journal. The orderly reboot later that morning recorded
the expected shutdown targets.

The last `sar` and `atop` samples before the December 21 restart were at
16:20, before the test sequence. The `sar` interval averaged 96.55% idle
CPU and the sample had about 21.9 GiB of available RAM. The logs have no
power or temperature sampling for the gap. The prior-boot kernel search
found no matching NVIDIA Xid, thermal shutdown, kernel panic, machine
check or system memory exhaustion near the event. No crash dump was
found. A power interruption or protection trip is plausible, and the
logs leave its cause undetermined.

Read-only inspection after the restart showed enforced GPU limits of
198 W for the GTX 1080 and 75 W for the Quadro M2000. The measured idle
draws were approximately 8 W and 25 W. These readings cover the graphics
boards after reboot. Nauta exposed neither UPS telemetry nor the PSU's
rating. To distinguish an electrical supply interruption from a host
fault, obtain the UPS event log for 16:28–16:30 and identify the PSU and
what shares the same outlet or UPS. The follow-up used no stress test
and changed no power settings.
[NVIDIA power reading definitions](https://docs.nvidia.com/deploy/nvidia-smi/index.html#gpu-power-readings)

Diego reports that Nauta consistently restarts even under light load on
the GTX 1080. A replacement power supply is on order and expected in
January 2027. This narrows the trigger to workloads using that GPU.
The cause remains open until the hardware change can be assessed.
Defer GTX 1080 runs on Nauta until the replacement has been installed
and the host owner has checked stability. Run the headless capture
diagnostics and installed Jupyter controls on Ixtlilton in the meantime.
