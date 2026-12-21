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

A follow-up headless trial on Nauta was interrupted by a reboot before
it returned a receipt. The subsequent journal check found no entries
for the test unit or matching kernel GPU errors in the previous boot.
The cause of the reboot and the headless comparison remain undetermined.
