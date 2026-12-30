# Cold tabs and windows on the Ixtlilton RTX

The three 181L series met the historical allocation and maximum
switch limits. The **cold p95 remains above one second**. The
largest median cost after loading the structure was applying the
section plane. The current drawing and message order stays in place.

## Device and scope

On December 29, 2026 the Xorg service stopped during its preflight.
Seat 0 was free, display :42 had no socket or lock, and every
connector on the selected GPU reported disconnected. The tests
ran in headless Chromium 159.0.8154.58 with ANGLE Vulkan. The
[PCI probe](../development_data.md#december-21-visible-vulkan-on-ixtlilton)
exposed only the RTX 2080 Ti at `0000:03:00.0`. WebGL2 reported
NVIDIA and Vulkan 1.4.312. During each launch the GPU process
appeared on that device in the test service's cgroup. All owned
browser and kernel processes exited. Physical display and human
review remain separate.

The [software observation](cold_tabs_20261229.md) and the three GPU
launches used the same 16 module hashes, runtime digest, 181L
session, two independent views, 1920 × 1080 viewport and 1488 × 480
buffer at DPR 1. The cold package was `57058a18` with MolSysMT
`77bb6c10`. The window exercises used MolSysViewer `7e9b7cda`
and the same MolSysMT source. The mixed study used OpenCASTp
`36f73891`. The driver and reducer are at `313159b4`.

## Thirty switches per launch

Each session clicked B then A fifteen times. Each switch created
a fresh controller. All 31 topology packets in each launch matched
the software digest. The four site coordinates and camera vectors
matched for both views. The reducer verifies the target, host,
incoming and outgoing controllers and event order. The first
switch counts. The p95 is observation 29 in sorted order.

| Launch | Median through verified surface (ms) | p95 (ms) | Max (ms) | Click to active p95 (ms) |
| --- | ---: | ---: | ---: | ---: |
| Software reference | 6021.1 | 7802.1 | 7936.2 | 4201 |
| GPU stages | 1254.7 | 1570.3 | 2271.1 | 1311.4 |
| GPU with request timing | 1265.1 | 1603.6 | 2350.5 | 1272.9 |
| GPU with operation timing | 1262.4 | 1508.6 | 2309.1 | 1270.0 |

The Playwright interval includes automation and verification.
Click to active uses the page clock and a mutation observer.
In all three launches the peak staged WebGL allocation was
603,656,490 bytes. Sampled browser RSS peaked at 2,284,171,264
bytes. Each launch collected all 31 controllers. These diagnostic
runs retain their own status alongside the [historical budget](opening_baseline_20261226.md#all-30-cold-switches).

The last two launches recorded the incoming `draw_collection_mount`
message. It reached the member 170.7 ms after load at the median
in the second launch. The median from arrival to the draw wait was
351.0 ms. In the third launch that interval was 358.3 ms. The
verified draw itself took 23.1 ms at the median.

The third launch timed operations that ran after load and before
the draw wait. The 181L scene includes an active section, a pocket
surface, a region and overlays. Each switch applied one
`set_sections` in 222.2 ms at the median, one
`add_pocket_surface` in 97.1 ms and one `create_region` in
47.0 ms. The section began 22.4 ms after the request at the median.
The camera call took less than 0.1 ms at the median. These are
inclusive handler intervals. The request can arrive while earlier
work is running, and a handler can call another handler. Use the
individual clocks when attributing a delay.

The next comparison should isolate section application on a fresh
mount, including propagation to Whole, regions, focus and the
visible cut. Compare against the same scene, verify the camera,
clipping and overlay pixels, and keep the cancellation and earlier
draw checks. The [motion optimization](181l_clip_cost_20261217.md)
has a different scope.

## Window and recovery checks

The canvas and Studio traversed all four combinations of pin and
follow. A pinned endpoint kept its identity while a follower
acquired a new one. The disabled provider showed its unavailable
state, then recovered on retry. Both cameras survived saving and
reopening. With 181L the popup canvas went from 960 to 471 pixels
wide when docked and returned to 960 when floated. With dialanine
the corresponding widths were 960, 533 and 960.

The mixed study moved a translated 181L view to an independent
collection and back while OpenCASTp was pending. It preserved
17 features on the original, rejected an obsolete result and
recovered five members. Two independent collections with duplicate
titles retained keyboard selection and the requested frames across
redisplay. Five interrupted captures were checked.

A separate notebook exercised transfer, cancellation, capture
routing, context loss and retry. The lost context rejected the
switch. The next attempt restored frame 5. The pinned and active
outputs shared one playback clock. The first run ended with four
open outputs. The repeated run cleared those outputs and closed the
owners and views before checking the DOM. All four window exercises
ended with zero connected live WebGL surfaces. The largest observed
count was four in one page. The observer samples attached canvases
at checkpoints and uses weak keys.

The lifetime notebook opened, switched and cleared 30 collections.
All 60 native draws reported the same renderer. Each cycle restored
the Python widget registry and released the owner and both views.
The browser retained zero controllers after collection and left
zero canvases. The focused tests passed 135 cases, skipped two and
deselected eleven. Hosted CI remains pending.

## Replay

Use the [shared receipt](../development_data.md#december-29-vulkan-tabs-and-windows)
from the repository root. Review the verifier before executing it.

```bash
set -euo pipefail
data=/fast_data_2/MolI/molsysviewer/local_data
study=qualification/pre-1.0/2026-12-29-p6-tabs
P="$data/$study"
rg "  $study/SHA256SUMS$" devguide/development_data.sha256 | (cd "$data" && sha256sum -c -)
(cd "$P" && sha256sum --check --quiet SHA256SUMS)
PYTHONPATH="$PWD" python -B "$P/verify.py.txt"
```

For fresh measurements follow the [software replay](cold_tabs_20261229.md#repeat)
for the frozen provider, verified Rust extension, Recorda and
resource limits. Use a fresh scratch directory and the driver
commit above. Check the manifest of the PCI probe before running
it. Keep the old package in `$W/old` and the current one in a
separate source tree for the window checks. Verify both against
`inputs.json`. Use the MolI development environment and the
existing JS dependencies. Run one browser at a time, checking GPU
reserve before and after each run. Confirm the browser GPU process
belongs to the service and appears on the selected PCI device.

```bash
export PW_CHROMIUM_BIN=/usr/bin/google-chrome
unset DISPLAY XAUTHORITY WAYLAND_DISPLAY LIBGL_ALWAYS_SOFTWARE GALLIUM_DRIVER
unset MOLSYSVIEWER_EXPERIMENTAL_TYPED_TOPOLOGY MOLSYSVIEWER_EXPERIMENTAL_TOPOLOGY_CACHE
export DRI_PRIME='pci-0000_03_00_0!' VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.json
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json
export QT_QPA_PLATFORM=offscreen
mkdir "$W/old" "$W/current"
python -B "$data/qualification/pre-1.0/2026-12-21-ixtlilton-visible-vulkan/adapters.py.txt"
git archive 57058a18 molsysviewer | tar -x -C "$W/old"
git archive 7e9b7cda molsysviewer | tar -x -C "$W/current"
export PYTHONPATH="$W/frozen:$W/old:$PWD"
python -B tests/_jupyter_live_capture.py --profile collection-gpu-stages --output "$W/tabs"
python -B -m devtools.benchmarks.opening_baseline "$W/tabs" --gpu-stages
export PYTHONPATH="$W/frozen:$W/current:$PWD:$PWD/../opencastp/src"
export MOLSYSVIEWER_COLLECTION_VULKAN=1
for profile in collection-popups collection-mixed collection-tabs viewer-collection collection-lifetime; do
    python -B tests/_jupyter_live_capture.py --profile "$profile" --output "$W/$profile"
done
```

Prepare `$W/current` with the `molsysviewer` package from `7e9b7cda`
for the recorded window baseline. The final driver records both
request and operation timing in a single run. The earlier launches
used progressively fewer observers. The source package and
instrumentation revisions are separate in the receipt.
