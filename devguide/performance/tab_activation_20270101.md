# Cold 181L activation and retirement

**January 1, 2027.** Keep the current scene and draw sequence. The
[activation reducer](../../devtools/benchmarks/opening_baseline.py)
partitions the time from click to active tab on the page clock. It
also reports how much section and surface work happened after receipt
of the draw request. The [P6 target](../pre_1_0_speed_and_maintenance_plan.md#starting-targets-and-outstanding-measurements)
remains open. The next hardware check starts with
[#442](../pending_bugs/vulkan_collection_activation.md).

## Three verified Vulkan series

The [December 31 receiver](tab_recovery_20261231.md) recorded 30
switches per launch. The first counts. Each row gives medians in ms
except for the last column. Parentheses give the part of the handler
after the request arrived. The request can arrive during load or
within a handler. The overlap measures queued work. A faster handler
could move the wait into the next draw.

| Launch | Before load | Native load | Pocket | Sections | Draw | Retirement | Activation p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fixedAngle | 416 | 251 | 157 (136) | 324 (324) | 61 | 79 | 2,241 |
| contrast | 254 | 145 | 79 (69) | 215 (215) | 31 | 51 | 1,104 |
| angle2 | 264 | 145 | 80 (39) | 208 (208) | 31 | 51 | 1,314 |

All 90 section handlers ran after request receipt. In the two quicker
launches the median time before native load already exceeded either
handler. The [earlier motion trial](selection_section_20261229.md#the-cold-section)
reduced the section median without a consistent gain through the
full switch. Keep the normal initial clip update. The five failed
launches remain in their original record.

## Four short software runs

On Ixtlilton the display was disconnected. MolSysViewer `7a52ad13`,
MolSysMT `9c862563`, Recorda `90017534`, PyUnitWizard 0.29.7 and
Chrome 159.0.8154.112 used Mesa Vulkan llvmpipe. The
[shared receipt](../development_data.md#january-1-tab-activation)
records the runtime digest, 21 checked module paths and hashes and
the verified native extension. Each fresh kernel opened two copies of
the same 181L session. The driver removed the selected objects before
showing the collection. It kept the region, alpha spheres, triangle
faces, annotations, Whole and selection. Each run switched B then A
three times at 1920 × 1080 with a 1488 × 480 buffer and DPR 1.

| Scene in run order | First activation | Median activation | Native load | Pocket | Sections | Draw | Retirement | Full check |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Both | 7,689 | 3,310 | 337 | 36 | 74 | 2,082 | 2,286 | 6,514 |
| Pocket only | 3,104 | 2,878 | 347 | 379 | 344 | 696 | 2,968 | 7,340 |
| Neither | 3,180 | 2,379 | 359 | 0 | 256 | 575 | 1,746 | 5,487 |
| Section only | 3,702 | 2,469 | 391 | 0 | 81 | 1,081 | 2,107 | 5,794 |

All values are ms. The last column is the median Playwright check.
Retirement starts after activation. In the scene without either object
the empty `set_sections` operation still took 15–791 ms. Draw waits
there spanned 34–1,217 ms. The two intervals varied in opposite
directions. The driver checked the actual clip count because the
message also clears old planes. Camera position, target and up matched
in every run. Mol* fitted a radius of 30.702 Å with the section and
30.534 Å without it. Each run checked frame zero, 1,441 atoms, four
sites and seven identical binary packets. All 28 controllers cleared
after collection. Peak staged WebGL allocation was 603,656,490 bytes
and peak sampled browser RSS was 2,694,496,256 bytes. No active or
attached context loss was recorded.

These are diagnostic scenes with one launch each. The fit and workload
changed. The results cannot establish a p95 or an isolated speedup.
The same Chrome build passed the two-canvas software control with
18 correct pixel reads and a single GPU process throughout. On the
connected display, repeat the control first. Then compare the complete
scene across three matched launches per side. Include both fresh draws
when restoring a camera, first picking, clip propagation, pixels and
the outgoing controller's lifetime. Test any change against the
original scene and the existing memory limits.

## Replay

Verify the [shared files](../development_data.md#january-1-tab-activation).
For a single historical launch run
`python -B -m devtools.benchmarks.opening_baseline "$D/contrast" --gpu-activation`
with `D` pointing at the December 31 receipt. The command requires 30
switches and validates GPU identity and process lifetime. The short
software verifier checks six switches independently. For a new
diagnostic copy `prepare.py.txt`, `probe.py.txt` and `run.sh.txt`
into fresh scratch, remove the `.txt` suffixes and replace the retired
scratch path in the shell script. Run the preparation script and then
the shell script from the source checkout. The individual browser
profiles and server logs are disposable. The scoped Python checks
passed 54 cases with six live tests deselected.
