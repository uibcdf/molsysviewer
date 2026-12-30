# Native programs during cold 181L tab changes

**December 30, 2026.** The [P6 phase measurements](cold_tab_work_20261230.md)
isolated the initial camera commit and application of the section.
Two new 30-switch probes followed the objects and WebGL programs
inside those calls. A separate comparison tested deferring shader
acquisition for emissive and tracing variants. The change lives in
a disposable build.

## What the renderer creates

MolSysViewer `633845f6` used the same 181L session, MolSysMT
`77bb6c10`, Recorda `90017534`, PyUnitWizard 0.29.7 and Rust
extension as the earlier study. The kernel checked the 16 module
origins and hashes. The runtime matched `ef1380b2`. The installed
npm dependency was Mol* 5.13.1. The local source checkout on
`master` at `3e4c9b42` and tag `v5.13.1` at `a4e9cc79` served as
references. The [receipt](../development_data.md#december-30-tab-programs)
identifies the actual native files.

The observers recorded resource counts, program acquisitions,
links and finalization calls on the incoming controller. The
second observer also recorded first use through `gl.useProgram`.
It assigned local numbers to objects with weak keys and recorded
only counts, identities and versions of the selected arrays.
Neither observer requested another draw during the timed switch.

| Checkpoint | Objects in the scene | Live programs |
| --- | ---: | ---: |
| Before the initial fit | 0 | 35 |
| After the initial fit | 8 | 53 |
| Immediately before the section | 19 | 68 |
| Immediately after the section | 21 | 99 |
| Verified draw | 22 | 99 |

The initial commit added eight Whole objects. The cartoon mesh
had a draw count of 354,540. The other seven objects were five
sphere sets and two cylinder sets. The region added six sphere
sets and three cylinder sets. Two further meshes were present
before the cut. The section changed the clip count from zero to
one on all 17 Whole and region objects. Their identities, draw
counts, group counts and visibility stayed fixed. The other two
meshes kept their original clip count.

The second observer compared the array identities, sizes and
versions for the cartoon mesh and five cylinder sets. They
matched before the cut, after it and at the verified draw. The
sphere sets use a position and group texture. This observer
checked the sphere objects and counts and omitted that texture.
The section also added a mesh with two clips and a text object.
One more mesh appeared before the verified draw.

## Program work

All 30 switches in each probe had the same counts. The first fit
acquired 48 program handles and created 18 programs. The mesh,
sphere and cylinder families each acquired six new variants.
The prefix created 15 further mesh programs. Applying the section
acquired 116 handles and created 31 programs. Eighteen were the
one-clip variants for the three molecular families. The remainder
covered the two-clip mesh, text and one postprocessing program.

The second probe observed 65 new programs after attaching the
observer, including one setup program. Of these, 23 linked and
21 reached first use. The 44 unused programs included 11 emissive,
11 tracing, ten pick, ten marking and two depth variants. The
first draw after the section submitted six links for the one-clip
variants. The observed scene had no selection or pointer input.

Median elapsed times in the second probe, in milliseconds, include
the first switch. Acquisition and finalization are inclusive host
intervals. The location lookups are nested inside finalization.
These measurements establish where the browser spent time on
the calling thread. GPU execution time requires separate clocks.

| Stage | New programs | Links | Acquisition | Finalization | Uniform lookup |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fit | 18 | 6 | 44.8 | 35.8 | 35.5 |
| Prefix | 15 | 5 | 35.9 | 23.4 | 20.9 |
| Section | 31 | 5 | 71.4 | 52.1 | 51.1 |
| Through the verified draw after the section | 0 | 6 | 0.1 | 16.8 | 15.4 |

For the fit the p95 of uniform lookup alone reached 134.1 ms.
The actual `compileShader` calls took at most 0.1 ms in total
at the median per stage. The time inside the lookup can include
waiting for the driver. The section timing also includes the
Mol* state update and drawing while that update is underway.

## Comparison

The [earlier HP35 study](hp35_async_20261216.md#cost-when-the-delayed-work-is-needed)
found a first-use penalty when delaying depth, emissive and tracing.
Here the scratch adapter delays only acquisition of the vertex and
fragment shaders for emissive and tracing. It retains source generation
at construction, the program keys, the synchronous compute path
and immediate acquisition for picking, marking and depth. The
first link acquires the shaders. Destroying an unused program
releases only acquired resources.

The initial isolated build used a symlink for the dependencies.
The bundle digest differed. A local copy of the same installed
dependencies reproduced the exact runtime digest before the adapter
was added. The experiment used this isolated package with the same
providers as the baseline. One post-run check compared the state
module against the older December 29 checkout. The first baseline
matched all 16 module hashes against the current reference and
was retained. The remaining launches used the corrected check.

The three pairs ran in baseline–pilot, pilot–baseline and
baseline–pilot order. Each launch used a fresh browser and
kernel on the headless RTX 2080 Ti. Each cell gives median and
nearest-rank p95 in milliseconds. The verified draw uses the
page clock. The full check uses the Playwright clock.

| Pair | Draw, baseline | Draw, pilot | Full check, baseline | Full check, pilot |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1005.2 / 1215.4 | 954.0 / 1164.2 | 1365.8 / 1594.0 | 1283.1 / 1506.5 |
| 2 | 995.6 / 1217.3 | 976.3 / 1221.2 | 1313.5 / 1699.3 | 1321.5 / 1717.7 |
| 3 | 1015.4 / 1288.0 | 974.7 / 1270.6 | 1335.3 / 2032.5 | 1322.8 / 1978.2 |

Every baseline recorded 130 shader compilations per switch.
Every pilot recorded 86. The 22 deferred programs account for
44 fewer calls. The section handler median fell by 14–19 ms.
The draw median fell by 19–51 ms. The draw p95 fell by 51.2 ms
and 17.4 ms in pairs 1 and 3 and rose by 3.9 ms in pair 2.
The full check missed the one-second target in all six launches.

All 240 switches across the two probes and three pairs preserved
the same topology packet, four sites, camera, frame, empty
selection and cut. The final A and B PNG files and the images
after moving and rotating the plane matched the earlier hashes.
All eight launches released their controllers and processes.
The staged WebGL byte count peaked at 603,656,490 in each.

## First use and disposition

The software control used a native sphere with llvmpipe. It
removed the last owner, checked that the two optional handles
remained unlinked, reacquired them and forced both programs
to link. The first observer counted links for the entire
context. Other programs also linked. The corrected observer
followed the two exact WebGL handles. Each linked once and
reported success. A second request reused both. The ordinary
image matched between builds before and after the check.

The baseline issued 16 shader compilations before activation and
16 through activation. The pilot issued 12 and 20 respectively.
The forced request included other pending programs. The measured
intervals were 11.9 and 13.6 ms in one software run. The pilot
also passed the native picking readiness scenario on the
sequential software path. This control checks activation and
ordinary pixels. Actual emissive and tracing images, first-use
latency on the RTX and the parallel driver path remain open.

**Keep the current runtime.** The small median gain and variable
tail leave the target open. The deferred work needs a first-use
comparison on the actual optional passes before a product change.
The next P6 investigation should focus on the first verified
draw and the long waits at uniform lookup. Keep the required
camera fit and section projection. P7 and P8 can proceed with
the existing runtime.

## Replay

Verify the [shared record](../development_data.md#december-30-tab-programs).
Use the [same providers and GPU settings](cold_tab_work_20261230.md#replay)
and a fresh directory `W`. Check out `633845f6` in a separate
tree and match the version stamp in `inputs.json`. Use the
verified npm installation. Set `R` to the receipt directory.
Review the text files before use. The build script checks the
unmodified bundle against the checkout before changing the
scratch adapter. The two imports select the package through
`PYTHONPATH` in both the driver and the notebook.

```bash
export W R
bash "$R/build-pilot.sh.txt"
mkdir -p "$W/driver/tests"
ln -s "$PWD/molsysviewer" "$W/driver/molsysviewer"
ln -s "$PWD/docs" "$W/driver/docs"
cp tests/_jupyter_{live_capture,collection_budget}.py "$W/driver/tests/"
cp "$R/browser.mjs.txt" "$W/driver/tests/_jupyter_viewer_collection.mjs"
for run in native1 native2 base1 pilot1 pilot2 base2 base3 pilot3; do
    side="$PWD"
    observer=detail
    case "$run" in
        native1) observer=initial ;;
        pilot*) side="$W/pilot" ;;
    esac
    cp "$R/$observer.mjs.txt" "$W/driver/tests/_jupyter_collection_stages.mjs"
    export PYTHONPATH="$W/provider:$W/frozen:$side:$PWD"
    python -B "$W/driver/tests/_jupyter_live_capture.py" --profile collection-gpu-stages --output "$W/$run"
    python -B -m devtools.benchmarks.opening_baseline "$W/$run" --gpu-work
done
```

Check each process and PCI device separately. For the software
activation control, restore the software environment, copy
`activation.ts.txt` and `activation.mjs.txt` to `W` without
the final suffix and run `node "$W/activation.mjs"`. Compare
program counts and image hashes. The [native picking guard](../reporting_protocol.md#native-picking-readiness-browser-guard-profile)
uses the isolated JavaScript package.
