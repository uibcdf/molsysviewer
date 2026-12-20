# Matched 181L Cycles CPU and OptiX stills

**The physical-GPU comparison for 181L passed.** Blender 4.5.17 LTS
used OptiX on Ixtlilton's RTX 2080 Ti at PCI `0000:03:00.0`, with
driver `580.196.07`. The test matched the Blender render PID to the
physical UUID in 18 NVIDIA compute-process samples. Its peak observed
device allocation was 1,104 MiB. Cycles reported samples 0, 1 and 24.
The driver observer and render process exited after the still.
[Retained images and receipts](../development_data.md#december-20-181l-cycles-optix-comparison)

The [development worker](../../devtools/benchmarks/cycles_cpu_worker.py)
takes an explicit GPU UUID. The host resolves its UUID, driver and
PCI address. Blender exposes the selected NVIDIA device to Cycles,
disables the CPU and any other enumerated device for that request, and
checks the selected OptiX device against the physical PCI slot. Both
the CUDA and OptiX disk caches belong to the job staging directory.
A request for an unavailable GPU preserves the previous output.
[Blender GPU rendering](https://docs.blender.org/manual/en/4.5/render/cycles/gpu_rendering.html)
· [NVIDIA cache controls](https://raytracing-docs.nvidia.com/optix9/api/group__optix__host__api__device__context.html)

## Image agreement

The two recipes keep the same binary, scene, camera, frozen observation,
24 samples, seed 181, lights, colour transform and 800 × 600 transparent
output. The [portable CPU figure](181l_cycles_figure_20261220.md) supplies
the exact same label and legend layer to both panels. RGB errors below
use the 8-bit encoded image in the shared opaque region, where both alpha
values are at least 250. The alpha error uses all 480,000 pixels.

| Check | Measured |
| --- | ---: |
| Half-alpha silhouette intersection over union | 1.0 |
| Pixels with any RGBA difference | 147 / 480,000 |
| Largest channel difference | 11 / 255 |
| Alpha changed pixels | 1 |
| Mean absolute alpha error | 0.00000625 / 255 |
| Mean absolute opaque RGB error | 0.00164 / 255 |
| 99th-percentile opaque RGB error | 0 / 255 |

The two OptiX launches have the same receipt fields except for the PNG
digest. They differ at two pixels by one RGB level, with identical
alpha. The [independent comparison](../../devtools/benchmarks/rendering_181l_cycles_gpu.py)
uses explicit limits for silhouette overlap, alpha and opaque RGB.
Both launches met those limits. The visual comparison retains
matching framing and the same annotation positions.

## Current boundary

The standalone GPU job took 5.757 s and the CPU control took 5.499 s
from service start through output validation. The CPU control reproduced
the archived PNG byte for byte with the current script. These short
cold jobs include Blender startup and device initialization. The 76
selected tests passed with Blender and the physical GPU enabled.
Use separate warm-worker measurements to evaluate preview latency.

The next step is to receive the completed 181L still in Studio and
verify that the posted result retains its frozen source while the
scientist changes the live Mol* camera. TcTIM hardware receiving,
render profiles and Jupyter/Qt qualification remain open.
[Phase 4 sequence](../pre_1_0_rendering_work_plan.md#4-still-images-with-blender-cycles)
