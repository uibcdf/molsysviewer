# HP35 interruption and transport lifetime

**December 28, 2026. [P2](../pre_1_0_speed_and_maintenance_plan.md#work-and-evidence)
remains open.** IPython acknowledged cancellation while the reader was
still running. A short operation could safely replace the old one. Closing
a view after fallback now releases its extra molecular JSON copy while
the caller keeps the variable. These are Python measurements on Ixtlilton.
The dedicated monitor was disconnected.

## Which revision ran

Every measured run used the same development provider, [MolSysMT #811](https://git.uibcdf.org/MolI/molsysmt/pulls/811)
at `d484bc257a751daac9961c1e2330d90719e1715d`. See the
[ordered identity comparison](startup_20261228.md#ordered-atom-identity)
for the separate provider timing. Each process compared the paths and
hashes of loaded MolSysViewer, MolSysMT and MolSysMT add-on files with
the exported sources and verified native extension. The
[receipt](../development_data.md#december-28-hp35-lifetime) retains
every trial, observer and file inventory.

| Receipt key | MolSysViewer revision | Use |
| --- | --- | --- |
| `base` | `68bdd4aa3769e1a4e84262cb1e2d0e951088d55e` | Original cancellation |
| `fixed` | `7aec0ddd487b0153cfbf14e5ac0f672a20d360fe` | [Opening retirement](../archive/retired_session_opening.md) and original JSON cache |
| `closed` | `0d3b06df6998a7bcfdba1520da45d726eabbca4a` | [JSON release on close](../archive/closed_molecular_cache.md) |

## Interrupt a read and replace an opening

Three rounds each launched two fresh kernels. The revision order was
`base/fixed`, `fixed/base`, `base/fixed`. Each ran both sizes in increasing
order after creating the small systems. All 1,992 loaded file identities
matched per kernel. The only changes in that set were the version stamp
and `session.py`. Each session contains ten structures.

1. Cancel during `reading_system`. The original annotated pentalanine,
   undo history and molecular object survive.
2. Request a dialanine session during `checking_identity`. A cancellation
   must reach the original caller with its cause. The replacement has 22
   atoms and its own title. Wait for the first reader and check the object
   and exported state again.
3. Retry HP35 in the same view. Verify ordered identity, selection
   `[5, 15]`, source binding and records, all ten structures and the
   saved Movie recipe. All twelve retries passed.

The table gives medians in milliseconds. All interruption clocks start at
the request. Acknowledgement means the calling task caught cancellation.
The reader clock stops in the worker completion callback. Replacement
ends when the smaller session has opened. The last column times a separate
warm retry.

| Atoms | Revision | Cancel ack | Reader done | Replace ack | Old reader done | Replacement done | Retry |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 104,856 | base | 0.097 | 963 | 1.511 | 294 | 550 | 2,561 |
| 104,856 | fixed | 0.102 | 979 | 1.970 | 277 | 563 | 2,548 |
| 314,568 | base | 0.107 | 2,637 | 0.978 | 1,137 | 388 | 7,039 |
| 314,568 | fixed | 0.104 | 2,635 | 1.063 | 1,085 | 357 | 7,172 |

In all three larger cases on `fixed`, the old reader returned after the
replacement. No late state change occurred. Weak references were sampled
after the worker finished and the owner loop ran again, without forcing
collection. Every direct cancellation released the operation and reader.
The six superseded operations remained reachable on `base` and all six
were released on `fixed`. The readers were gone on both sides. Peak RSS
across the three kernels was 943 and 941 MiB respectively. This change
addresses the lifetime of the operation. It provides no guarantee that
closing every Python object frees its entire graph immediately.

## Binary delivery and fallback

A fresh process opened each session and observed the real Python sender at
`widget.send`. Start the clock at `ready`, after loading. Advertise
`binary_structure_data: [1]` and a 4 MiB buffer limit. Acknowledge the
begin message. Either accept each chunk and complete, or reject the first
chunk with a matching `structure_data_error`. The latter must warn,
cancel once and deliver one complete JSON molecule. End timing on return
from the final event. The observer supplies acknowledgements immediately.
This excludes wire encoding, client decoding, rendering and real round trips.

The first two blocks used `fixed`, then `closed`. Each alternated the route
order for three launches per size and route. The table reports sender
costs within a revision. An independent series alternates revisions for
the memory comparison below.

| Atoms | Revision | Binary ms | Reject then JSON ms | After first chunk in rejection ms | Peak MiB binary / rejection |
| ---: | --- | ---: | ---: | ---: | ---: |
| 104,856 | fixed | 1,195 | 6,025 | 4,825 | 570 / 1,013 |
| 104,856 | closed | 1,176 | 5,983 | 4,806 | 570 / 1,013 |
| 314,568 | fixed | 3,548 | 18,346 | 14,835 | 984 / 2,346 |
| 314,568 | closed | 3,545 | 18,259 | 14,741 | 984 / 2,346 |

These are medians. The peak spans the process through delivery, before
the independent array checks. It includes loading the source. The binary
sender emits four chunks at 104,856 atoms and ten at 314,568. No JSON
projection was built on that path. In every run the transfer released
its payload once. A late acknowledgement and completion sent nothing.

Every delivered molecule had the same ordered atom and bond digest as
the binary metadata for that size. All ten coordinate and box arrays
matched the independent HP35 fixtures exactly for binary. Maximum absolute
errors in the JSON path were 0.00001526 Å for coordinates and 0.00000763 Å
for boxes, within 0.00002 Å. In the rejection runs the observer also
checked the first binary chunk before examining the complete JSON.

### Where the fallback time goes

Two additional runs on `closed` timed the original functions separately.
Each row is one diagnostic. The inventory columns are included in their
respective builders. Timings are in seconds.

| Atoms | Binary builder | Of which inventory | JSON builder | Of which inventory | Defensive copy | Whole sender |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 104,856 | 1.12 | 1.09 | 1.44 | 1.10 | 3.26 | 5.88 |
| 314,568 | 3.34 | 3.22 | 4.33 | 3.26 | 9.86 | 17.61 |

The largest interval was the defensive copy of the materialized message.
Both builders also serialized static data. For a follow-up, test a more
efficient copy against this control in alternating processes. Mutate a
delivered coordinate, box and topology column in one client. Verify that
the cache, the molecular source, a second client and a later export all
retain their original values. Preserve stale revision rejection and the
binary path's zero JSON builds. Measure peak RSS as well as time before
considering adoption. The [December 29 trials](hp35_sender_20261229.md)
address this follow-up.

## Memory after closing

The separate fallback series used three new processes per revision and
size in `fixed/closed`, `closed/fixed`, `fixed/closed` order. The observer
dropped its outbound messages before checking RSS. Collect cycles at each
checkpoint. First keep the open view, then close it while retaining the
variable, then delete it. This separates the lifetime of the portable
copy from the lifetime of the source itself.

All values are MiB. Each column gives the median of three processes
except the column listing each close result by round.

| Atoms | Revision | Delivered | Closed | Closed by round | Dropped |
| ---: | --- | ---: | ---: | --- | ---: |
| 104,856 | fixed | 842 | 842 | 842, 843, 842 | 511 |
| 104,856 | closed | 842 | 576 | 521, 576, 576 | 565 |
| 314,568 | fixed | 1,669 | 1,669 | 1,670, 1,669, 1,669 | 815 |
| 314,568 | closed | 1,669 | 867 | 867, 866, 909 | 815 |

An operating system can keep freed pages resident. RSS also includes
the runtime and the mapped reference arrays. Use the direct checks for
ownership. All six controls kept the materialized projection after close.
All six with the fix released the cache while retaining the view. Every
view weak reference cleared after dropping the variable and collecting.
The peak during delivery still includes the cost of building JSON.

## Repeat

Use the [verified input procedure](../development_data.md#verify-inputs-from-a-clone)
and the [receipt](../development_data.md#december-28-hp35-lifetime). Match
Linux, Python 3.14.10 in `MolI_dev@3.14`, warm OS caches, four CPUs, one
thread per numerical library, 6 GiB memory high and 8 GiB maximum. Leave
experimental topology switches unset. Use a short temporary path for
kernel IPC. Use the same [kernel driver](../../tests/_jupyter_async_opening.py)
from `7aec0ddd` on both sides. A normal repeat on the checkout uses

```bash
export DATA=/fast_data_2/MolI/molsysviewer/local_data/qualification/pre-1.0
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
python -B -m tests._jupyter_async_opening "$DATA"
```

For a revision comparison, run from the repository root with a fresh
temporary directory `W`. Use the MolSysMT
[export helper](https://git.uibcdf.org/MolI/molsysmt/src/commit/4c120436103b1086668e751b2431c5b71cadd73a/devtools/scripts/check_viewer_pair.py)
to export MolSysViewer packages under `$W/base`, `$W/fixed` and
`$W/closed`. Export MolSysMT and its add-on to `$W/frozen`. Use
`native_extension` with the verified wheel from `3cf36e507`. Use a
separate working directory for the observations so the checkout cannot
shadow these packages. Set `R` to the verified receipt and `REPO` to
the MolSysViewer checkout. Copy the recorded observers into scratch only.

```bash
export W DATA
cp "$R/frozen.json" "$W/"
for name in provenance verify_kernel delivery
do
    cp "$R/$name.py.txt" "$W/$name.py"
done
cd "$W"
export SIDE=fixed RUN=1
export PYTHONPATH="$W/$SIDE:$W/frozen:$REPO"
python -B verify_kernel.py
python -B delivery.py large binary "$RUN"
python -B delivery.py large reject "$RUN"
```

Repeat with distinct run identifiers, `xlarge` and the revision orders
above. Update `PYTHONPATH` each time `SIDE` changes. The receipt includes
the actual observed paths relative to each export. Validate any new
imports against the full corresponding Git trees before extending this
inventory.

For the separate stage profile, use `SIDE=closed` and copy the
`boundaries.py.txt` observer to `$W/boundaries.py`. Run
`python -B boundaries.py large reject stage` and repeat with `xlarge`.
These observers record inclusive intervals. Exclude them from the
uninstrumented timing series.

## Separate source compatibility check

MolSysMT integrated [#811](https://git.uibcdf.org/MolI/molsysmt/pulls/811)
at [d02ab624](https://git.uibcdf.org/MolI/molsysmt/commit/d02ab62439887324cf07e7f36104a3471e9318c2).
The merge includes other changes. The topology getter matched byte for
byte. The basic getter differed in formatting and had the same Python
syntax tree. Each export matched its own Git source. Keep the measurements
attributed to the original provider.

An initial collection selected the checkout through the test import path.
The provenance check stopped it before execution. Exporting the tests,
`pytest.ini`, `pyproject.toml` and developer tools alongside `closed`
kept the checkout off the import path. From that directory use
`PYTHONPATH="$W/closed:$W/integrated"`, with MolSysMT and its add-on
exported from the merge to `$W/integrated`. Run `python -B -m pytest
--receptor=llm` on the test modules listed under `receive` in `checks.json`.
The observer verified 1,902 files at collection and 2,099 at completion.
All 208 cases passed with zero skips. Both variants of
`test_studio_supersedes_session_with_independent_sources_before_transport`
emitted the existing `IncompatibleBoxWarning` when combining independent
systems. The earlier 20 opening and 29 transport and close controls
overlap this selection.

## Still open

Repeat [C1](opening_baseline_20261226.md#reproduce-the-series) with the
dedicated display attached, verify the renderer device and hold the
provider constant. Check first draw and first successful molecular pick,
visible cancellation, late events, the previous scene and actual client
disposal on both routes. The 30% first-draw target, browser memory,
human review and qualification of the installed pair remain open.
