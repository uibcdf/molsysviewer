# Animated lighting for the prepared HED Movie

MolSysViewer `4de46b94` carries the
ambient and diffuse values evaluated by Movie into each prepared Cycles
project for the [24 fps HED sequence](hed_cycles_motion_20261220.md).
The transfer checks the captured Mol* values against the evaluated
Movie and freezes them with the camera, source frame and scientific overlays.
Prepared export checks the packet again against the opened Movie. Each
sequence uses one lighting mapping throughout. The settings and project
identity travel with the export, and each worker records the applied values
from the Blender lights and world node. [Replay and evidence](../development_data.md#december-20-animated-lighting-in-the-hed-movie)

`molstar-relative-rig@1` uses an intensity of 0.60 in both channels to
reproduce the established Cycles rig. The world strength is
`0.35 × ambient / 0.60`. The key, fill and rim energies are
`(2.0, 0.75, 1.3) × diffuse / 0.60`. Their directions remain relative
to the camera, with fixed angular sizes and neutral world color. Prepared
projects select this mapping by carrying both sampled intensities. The
existing fixed-rig data remains usable with the earlier packets.

## Two images with matched geometry

The control uses the same source frame, camera, geometry, contact, plot and
overlay bytes at 1 s. The calibrated pair uses Movie values `(0.60, 0.60)`
and `(0.75, 0.90)`. Blender reports world strengths of 0.35 and 0.4375
and key energies of 2.0 and 3.0. The calibrated image reproduces the earlier
fixed-rig PNG byte for byte. The adjusted image increases mean foreground
RGB by 16.08 8-bit channel units with identical alpha. The shared comparison
sheet shows the two films side by side.

## The HED Movie at 24 fps

The saved track ramps ambient from 0.60 to 0.70 over the first second and
holds it there. Diffuse stays at 0.60 in this Movie. The two-image control
also exercises the directional channel. The 72-frame control verifies the
Blender receipt against the prepared source at every frame and checks the
ambient response on the held camera from 500 to about 958 ms.
During that hold the world strength rises from 0.37917 to 0.40590,
with the key energy fixed at 2.0. The foreground becomes progressively
brighter, from a mean increase of 0.65 to 1.23 8-bit channel units over
the fixed-rig film.

The checker also compares every frame with the fixed-rig benchmark in
scientific metadata, projected labels, the composed scientific panel and
molecular alpha. It verifies three seconds of MP4 at 24 fps, with exact
presentation timestamps and reference-frame identity. This qualification
uses the prepared Python export route and its two four-thread CPU workers.
Configuration, rendering and encoding took 177.05 s on Ixtlilton. A retry
with one altered lighting receipt rebuilt that film, reused the remaining
71 and reproduced the 72 decoded frame hashes and presentation timestamps.
The focused suite passed 143 tests, including the fixed-rig 2 fps profile
in real Jupyter. Three other opt-in checks were skipped.
