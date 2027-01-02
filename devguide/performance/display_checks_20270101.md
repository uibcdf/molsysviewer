# Ixtlilton display checks before 1.0

**January 1, 2027.** The RTX 2080 Ti at `0000:03:00.0` was the
only adapter exposed by the verified Vulkan probe. NVIDIA reported
the display inactive and all 12 DRM connectors were disconnected.
The [on-demand Xorg session](../standalone_supported_environment.md)
needs the monitor on that adapter. Use the same browser build and
provider for a comparison. Record the actual connector, display
mode, graphics process, device and workload for each run.

## Checks in order

| Step | Development evidence and next observation |
| --- | --- |
| 1. Device | The adapter probe passed. Verify the connected HDMI output, Xorg session, 1920 × 1080 mode, 60 Hz and GPU reserve before starting. |
| 2. Context loss | The two-canvas control passed 18 readbacks on Mesa with Chrome 159.0.8154.112. Repeat both Vulkan routes on the RTX and retain the first GL error and process IDs for [#442](../pending_bugs/vulkan_collection_activation.md). |
| 3. Cold tabs | The three [historical series](tab_activation_20270101.md) reproduced the activation and retirement times. Repeat three matched launches per side, each with 30 switches. Check both cameras, clipping, first pick, the outgoing controller and the 1 s p95 goal. |
| 4. HP35 opening | The [C1](opening_baseline_20261226.md) and [December 31](transfer_ownership_20261231.md) receipts replayed. Compare new first draws with the 10.72 and 21.13 s targets for 104,856 and 314,568 atoms. Keep the two sizes and each browser route separate. |
| 5. First pick | The process observer checks startup, completion of the native pick and disposal. Repeat with the original molecular hit and the settled camera images. Measure the visible highlight separately. |
| 6. Interruption | The [replacement receipt](replacement_20261231.md) reproduced the sender and cancellation checks. Repeat cancellation, late delivery and fallback with the original scene visible and check that the outgoing client retires. |
| 7. Motion | The three 181L series reproduced draw p95 values of 340.3, 17.5 and 17.3 ms. Record presentation and dropped frames for 181L, TcTIM and HP35. Keep the delivery and draw clocks in the results. |
| 8. Movie | Measure forward and reverse seeks, scrubbing, pause, dynamic regions and the two intermediate Movie states. Verify frame identity and capture in the same view. |
| 9. Qt | The local transport and Qt Core checks passed. Repeat the native window, capture, close and recovery controls. Inspect pinned and following popups for [#12](https://git.uibcdf.org/MolI/molsysviewer/issues/12). |
| 10. Decisions | Recheck the affected ownership and cache paths, retain misses and failed runs, then review support with the maintainer before the [human walkthrough](../pre_1_0_human_review.md). |

The [headless RTX follow-up](../pending_bugs/vulkan_collection_activation.md#january-1-headless-repeat)
confirmed the compositor loss on Chrome 159.0.8154.112 and
completed 90 ANGLE switches with matching process evidence.
Start the physical session with both small controls.

## Browser controls

Run from the checkout in `MolI_dev@3.14`. Follow the
[device and resource setup](vulkan_tabs_20261229.md#replay) with
the verified inputs. For the visible pass keep the approved X11
display and its authorization in the service environment. Use fresh
output paths and a single browser at a time. Run the two-canvas
control first. A failing control retains its result. Record the
failure before deciding whether to continue to the notebook.

```bash
export MOLSYSVIEWER_BENCHMARK_VISIBLE=1
node devtools/benchmarks/tab_contexts.mjs "$W/compositor.json" compositor
node devtools/benchmarks/tab_contexts.mjs "$W/angle.json" angle
```

The visible switch opens Chromium with a window and allows the
compositor to use the Vulkan surface. The [receiver](../../tests/_jupyter_tab_gpu.mjs)
requires X11 and checks the browser window's visibility and dimensions.
For the headless control unset the switch and use separate paths.
The two routes have different compositor flags. A visible browser
state cannot by itself establish physical presentation.

For the 181L notebook use the [tab recovery replay](tab_recovery_20261231.md#replay)
and the same visible switch. For HP35 use the [six-launch setup](opening_baseline_20261226.md#reproduce-the-series)
with `MOLSYSVIEWER_HP35_VULKAN=1`. Keep the display variables in
the visible launch. For each completed set run

```bash
python -B -m devtools.benchmarks.opening_baseline "$W" --vulkan-hp35-checked
```

The new mode requires a single unchanged Chromium GPU PID in all
three samples of each run. It rejects missing or changed samples
and mixed desktop identities. The historical mode still replays
older receipts with only the startup PID. Correlate the browser PID
with the graphics samples on the selected PCI device. On failure
inspect the first error, the sampled PIDs and the native canvas.

The offline review verified the six input manifests for the visible
Vulkan and Qt studies, C1, the December 31 transfer, replacement and
tab results, and the additional program trace. The three December 31
reducers matched the retained summaries. The new observer also passed
a real Chromium software test and detected an intentionally incorrect
expected PID. The focused Python run passed 170 tests with 11 deselected.
The visible path still needs the physical display.
