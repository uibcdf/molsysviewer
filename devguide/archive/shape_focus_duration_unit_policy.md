---
summary: Preserve whole-millisecond shape focus durations across unit policies.
issue: MolI/molsysviewer#370
status: resolved
opened: 2026-11-25
closed: 2026-11-25
severity: medium
verification: reproduced
area: [camera, shapes, units]
guard: tests/shapes/test_shapes.py::test_shape_focus_duration_keeps_integral_and_fractional_milliseconds
normative:
blocked_by: []
supersedes: []
---

# Shape focus duration across unit policies

Under a femtosecond standard, the public focus path converted `250 ms` to
femtoseconds and then back to `249.99999999999997 ms`. The integer camera
message carried 249. The picosecond standard produced 250 for the same input.
The guard reproduced the difference with a real view.

Object-focus digestion now validates dimensionality and converts directly to
the receiver's millisecond unit. This keeps the existing integer wire field
and truncation toward zero for fractional values, including an input one
representable float below 250. The guard checks both public focus routes,
seconds and milliseconds, the `duration_ms` alias and precedence, zero, and
intentional fractions under both application policies.

[Forgejo #370](https://git.uibcdf.org/MolI/molsysviewer/issues/370)
