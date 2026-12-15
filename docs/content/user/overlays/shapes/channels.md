# Inspecting a channel and its narrowest section

Use a tube to follow a route through a structure. Switch to rings to see
each sampled opening without filling the space between them. A station is
one position along the route, with a center and a radius supplied by your
analysis. The examples below use the development version after 0.26.0.

## Check the input scale

This illustrative path is 12 Å long. Its second station has a radius of
0.5 Å. You can supply the centers and radii in different length units.
The optional `entity_refs` list gives each station a JSON object that a
pick returns as `entity_ref`. Keep these references in input order even
when your source identifiers are nonconsecutive.

```python
import molsysviewer as msv
from molsysviewer import pyunitwizard as puw

view = msv.MolSysView()
centers = puw.quantity([[0, 0, 0], [0.4, 0, 0], [0.8, 0, 0], [1.2, 0, 0]], "nm")
radii = puw.quantity([2.0, 0.5, 2.0, 1.0], "angstrom")
refs = [{"path": "A", "station": i} for i in [7, 4, 9, 1]]
path = dict(centers=centers, radii=radii, entity_refs=refs)
tube = view.shapes.add_channel_tube(
    **path, color_by="radius", palette=["#df3648", "#129e92"],
    smoothing_subdivisions=2, radial_segments=24, alpha=0.6, tag="path",
)
view
```

`smoothing_subdivisions` smooths the route between input centers.
The smooth tube passes through every center and linearly interpolates
the supplied radii. A pick on either half of a span identifies the station
at that end. The profile describes samples. A gate along an edge may be
narrower than either sample and needs a separate measurement.

Two consecutive stations can share a center and radius. The tube skips
the zero-length span and keeps both references. Pick the incoming span
to inspect the first station or the outgoing span to inspect the last.
The path needs at least two distinct centers. At a repeated center the
automatic ring uses the first station. Use `add_rings` to supply separate
planes explicitly.

## Compare sections

```python
tube.hide()
sections = view.shapes.add_channel_tube(
    **path, tube_style="rings", colors=[0x129E92, 0xDF3648, 0x129E92, 0xEEA33B],
    radial_segments=48, tag="sections",
)
```

Each ring is perpendicular to the direction between the neighboring
centers. An endpoint uses its one adjacent span. A zero radius has no
visible ring. For a plane supplied by your analysis, pass its nonzero
normal directly to `add_rings`. Here the analysis has identified station
4, at index 1, as the narrowest sample.

```python
sections.hide()
tube.show()
neck = view.shapes.add_rings(
    centers=centers[1:2], normals=[[1, 0, 0]], radii=radii[1:2],
    thickness=puw.quantity(0.08, "angstrom"), colors=[0xDF3648],
    entity_refs=refs[1:2], tag="neck",
)
```

## Choose a representation

| `tube_style` | What you see |
|---|---|
| `"smooth"` | A continuous tube with shared transverse planes. This is the default. |
| `"segments"` | Straight, tapered spans with a separate axis for each span. |
| `"rings"` | One circle at each open station. |
| `"surface"` | A Gaussian envelope of the spheres. A pick identifies the contributing center. |

Use `color_by="radius"` for the supplied radii, `"distance"` for cumulative
length along the input polyline, or `"solvent"` with one numeric
`solvent_distances` value per station in a common unit. A palette spans
the range of this profile. Use explicit `colors` to compare several paths
with the same thresholds. These take priority over the palette.

## Follow a moving route

Supply `structure_centers` as a length quantity with shape
`(n_structures, n_stations, 3)`. Keep the same station order and number
of radii in every structure. The molecular system supplies the trajectory.

See the [channel recipe](../../cookbook/channel_tube.md) for styling and
[the pocket guide](pockets.md) for a triangulated mouth.
