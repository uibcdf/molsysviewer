---
summary: The large-system message benchmark counts a collapsed hierarchy and repeatedly hides an already hidden region.
issue: MolI/molsysviewer#425
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: medium
verification: reproduced
area: [benchmarks, studio, regions]
guard: molsysviewer/js/tests/perf/message-toll.perf.ts
normative:
blocked_by: []
supersedes: []
---

# Message timing with a deferred System panel

On `6512b6c1`, `npm run test:perf` loaded 95,000 atoms but stopped at
`expected the hierarchy strip to contain residue nodes`. System defers
strip creation until first expansion. In Chromium we observed zero
residue buttons while collapsed and 9,500 after opening the real toggle.
The molecular model remained intact. The old median also included four
requests to hide an already hidden region.

The [benchmark](../../molsysviewer/js/tests/perf/message-toll.perf.ts)
checks both states in the same controller. Each of the five hides per
state starts with a verified visible region and finishes with a verified
hidden one. Timing excludes the restore and the assertions. The first
expansion must expose the single chain from ALA 1 to ALA 9500 with
one button per residue. Counting too early, losing the region or skipping
the visibility change now fails the run.

With Chrome 159.0.8154.58 and SwiftShader on Linux, both states passed
the existing median budgets of 5 ms for an unknown message and 20 ms
for hiding a region. The first corrected run measured 0.3 and 0.1 ms
respectively in both states. The second benchmark received the expected
1,000 requests in 1,000 dynamic frames. The canvas is paused during
message timing. Assess draw and presentation latency separately.
See the [runner profile](../reporting_protocol.md#message-benchmark-guard-profile).
