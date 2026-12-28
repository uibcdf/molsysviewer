(User_Cookbook_Figure_Export_Workbench)=
# Build figure exports from the workbench

This recipe shows how to turn the current state of a viewer into a small,
reusable figure-export workflow.

The important idea is that figure export in MolSysViewer is no longer just
"save a screenshot".
You can now:

- inspect the figure settings under **Studio → Export**
- inspect the same export baseline from notebook/runtime state
- capture the current camera into a reusable `FigureSpec`
- derive small variants from that recipe
- and export a publication-oriented bundle in one pass

This is a good pattern when you want the interactive exploration phase and the
final figure-export phase to stay connected.

## Goal

You will:

1. open a demo viewer
2. inspect the scene from the shared workbench
3. capture the current camera into a `FigureSpec`
4. anchor that recipe to the workbench with `set_figure_spec`
5. export one figure
6. export a few named variants
7. export the standard publication bundle

## 1. Open a real viewer and expose the shared workbench

```python
import molsysviewer as mv

view = mv.demo["dialanine"]
view.set_panel_mode(panel="navigate", expanded=True)
view
```

Open **Studio → Export** to inspect the current figure settings:

- default figure preset
- default figure scale
- recommended figure variants

That baseline is intentionally modest, but it is useful because figure export
is now visible as part of the workbench story, not only as an API call.

From notebook code, the same workbench-facing story should already be visible
through the export API itself:

```python
view.get_camera_snapshot()
```

That means the interactive viewer state and the later export recipe can still
be discussed from Python without treating export as a disconnected subsystem.

## 2. Move the camera to the view you actually want

Use the normal viewer controls until the scene shows the orientation you want
to keep for your figures.

Once the view looks right, capture that camera into a reusable recipe:

```python
from molsysviewer.figures import FigureSpec

base_figure = FigureSpec.from_view(
    view,
    preset="publication-light",
    scale=2.0,
)
```

This is the key step.
You are not exporting yet.
You are turning the current interactive view into an explicit figure recipe.

## 3. Anchor the recipe to the workbench

Now that you have a recipe, tell the workbench about it.
This step updates **Studio → Export** to reflect your figure settings,
and also ensures the recipe is included in HTML exports:

```python
view.set_figure_spec(figure_spec=base_figure)
```

After this call, **Studio → Export** will show the chosen preset and scale
rather than only the default placeholders.

## 4. Export one figure from the recipe

In Jupyter, wait for the molecule to appear and pause playback. Run this
in a new cell. The experimental `image_async` method lets the kernel
receive the image while the cell waits.

```python
await view.export.image_async(
    "dialanine_publication_light.png",
    width_px=800,
    height_px=600,
    scale=base_figure.scale,
    preset=base_figure.preset,
    camera_snapshot=base_figure.camera_snapshot,
    timeout=15,
)
```

With the scale of 2 above, the PNG measures 1600 × 1200 pixels. The timeout
is in seconds. Cancelling before publication leaves the previous file
intact. Retry after the scene has settled if you change frames during export.

For a script or native Qt window, use the synchronous figure methods
below. To run a batch from a notebook, first save the current scene with
`await view.save_session_async("figures.msv")`. Open that file in a script
with `view = mv.load_session("figures.msv")` and rebuild the recipe from
the restored view.

```python
view.export.figure(
    "dialanine_publication_light.png",
    figure_spec=base_figure,
)
```

This keeps the chosen camera and figure settings explicit. A live export
waits for its own canvas reply. If it times out, the previous file stays
intact. Wait for the scene to finish loading and retry. A view without a
ready frontend uses the headless renderer.

### Try progressive lighting in Python

To bring out depth around a pocket, export a second PNG with screen-space
global illumination (SSGI). Keep the camera and size fixed when comparing
the two images. In a live notebook start with a small preview.

```python
lighting = {"mode": "ssgi", "iterations": 16, "denoise": True}
for name, option in [("ordinary", None), ("lit", lighting)]:
    await view.export.image_async(
        f"dialanine_{name}.png", width_px=400, height_px=300,
        camera_snapshot=base_figure.camera_snapshot,
        illumination=option, timeout=60,
    )
```

Use a power of two from 4 to 256 iterations. More iterations can reduce
grain and increase export time. Denoising defaults to `True`. SSGI uses
what is visible from the camera. Check the ordinary image before
interpreting a dark edge as a feature of the molecule.

When colour represents a measurement, use the same palette, units and
`value_range` for every panel. Lighting can make two atoms with the same
value look different. Nearby values can also share one palette colour.
Keep the colour key and the underlying measurements with your figure
so readers can check exact values.

In a script, pass the same option to `view.export.image` or
`view.export.figure`. To keep a separate recipe use
`lit = base_figure.with_overrides(illumination=lighting)`. Call
`view.set_figure_spec(lit)` to use it in **Studio → Export**.
Switch **Lighting** back to **Standard** or call
`view.set_figure_spec(base_figure)` to restore the original choice.
If the renderer cannot complete the requested lighting, the export
fails and leaves the previous file intact.

You can inspect the settings saved in the lit PNG with Pillow.

```python
import json
from PIL import Image

with Image.open("dialanine_lit.png") as image:
    lighting_record = json.loads(image.info["MolSysViewer illumination"])
print(lighting_record["requested"], lighting_record["actual"])
```

## 5. Derive small named variants

If you want a few closely related outputs, derive them from the same base
recipe instead of rebuilding everything by hand:

```python
variants = base_figure.build_variants(
    {
        "light": {},
        "dark": {"background": "dark", "preset": "publication-dark"},
        "transparent": {"background": "transparent"},
    }
)
```

Then export them to one directory:

```python
view.export.figure_variants(
    output_directory="dialanine_figures",
    stem="dialanine",
    variants=variants,
)
```

This gives you a small named batch without losing the connection to the same
base camera/state choice.

## 6. Use the standard publication bundle

If you do not want to define the variants yourself, use the built-in
publication bundle:

```python
view.export.figure_publication_set(
    output_directory="dialanine_publication_set",
    stem="dialanine",
    figure_spec=base_figure,
)
```

This currently exports the small standard bundle:

- `light`
- `dark`
- `transparent`

You can optionally also include the current-view variant:

```python
view.export.figure_publication_set(
    output_directory="dialanine_publication_set_with_current",
    stem="dialanine",
    figure_spec=base_figure,
    include_current=True,
)
```

## 7. Keep the recipe reusable

You can also derive a small override without mutating the base recipe:

```python
transparent_figure = base_figure.with_overrides(background="transparent")

view.export.figure(
    "dialanine_transparent.png",
    figure_spec=transparent_figure,
)
```

This is useful when one figure should stay the canonical baseline and the
others are just controlled deviations from it.

## Compose the prepared publication panels

In **Studio → Export → Compose publication proof**, choose a display-ready
sRGB molecular PNG with up to 8 bits per channel. Add an aligned annotation
layer and, for a two-panel layout, a separate plot. Set the paper, width and
resolution. Preview the composition and download PNG, SVG, PDF or the JSON
recipe. Keep that recipe with the original inputs to reproduce the figure.

An annotation PNG uses the same pixel dimensions as the molecular image.
An annotation SVG uses the same aspect ratio and coordinates relative to
its own `viewBox`. Plots can use either format. SVG layers support static
shapes, paths, text and simple presentation attributes. Use a standalone
layer with a `viewBox`. The Studio inputs share a 16 MiB transfer budget.
SVG and PDF retain supported vector layers. A PNG plot stays raster in any
download format. PDF and PNG rendering with SVG layers use `rsvg-convert`
from `librsvg`, available on conda-forge. PNG composition from PNG inputs
and SVG export use only the optional `figures` extra for Pillow.

From Python, preserve the physical layout and input hashes alongside the
output. Keep the original molecular session and any scientific figure
bundle to recover the scene and measurements.

```python
import json
from pathlib import Path

from molsysviewer import PublicationSpec

proof = PublicationSpec(layout="stacked", width_mm=178, ppi=300).compose(
    "molecule.png", annotations="annotations.svg", plot="plot.svg"
)
Path("publication.pdf").write_bytes(proof.render("pdf"))
Path("publication.json").write_text(json.dumps(proof.info(), indent=2) + "\n")
```

## Comparing named views at print size

To compare the size of two molecules, give them the same scale in Å per
pixel. Choose the order by tab title. You can close the project as soon as
the proof is ready. This example uses the bundled peptides, Pillow and a
headless renderer (Qt WebEngine or Playwright with Chromium).

```python
from pathlib import Path

import molsysviewer as msv

with msv.demo["dialanine"] as view_A, msv.demo["pentalanine"] as view_B:
    view_A.title = "Dialanine"
    view_B.title = "Pentalanine"
    view_B.player.go_to_structure(3)
    with msv.Viewer(view_A, view_B) as project:
        paper = msv.PublicationSpec(width_mm=178, ppi=300, paper="transparent")
        titles = ["Dialanine", "Pentalanine"]
        review = paper.review_views(project, titles)
        print(review["limits"], review["panels"])
        proof = paper.compose_views(project, titles, height_mm=95,
                                    margin_mm=3, bundle_path="peptides.zip")

Path("peptides.png").write_bytes(proof.render())
for panel in proof.info()["panels"]:
    print(panel["letter"], panel["title"], panel["structure_index"],
          panel["angstrom_per_pixel"])
```

Pass four unique titles to fill a two-by-two grid in reading order. For
a vertical pair, set `layout="stacked"` on the paper. The outer margin in
mm also separates panels. On transparent paper the labels keep an opaque
backing. Shorten a title or increase the width if a label will not fit.

Use one molecular viewport per view. For an interactive project, pause
playback, run `await project.save_project_async("poses.msvp")` in the
notebook and compose from `msv.load_project("poses.msvp")`. The default
`cameras="shared"` centres all atoms in each frame with a common
orthographic scale, retaining each viewing direction. With no stored
pose, the camera looks along the negative Z axis. Use `cameras="saved"`
to keep each recorded projection and zoom, including deliberate crops.

Each view can carry one active scalar colour property. For a single key,
pass `legends="shared"`. The property name, unit, element, range, full
palette and missing colour must match. The shared missing count sums rows
across panels, including repeated observations. To check readability,
inspect each legend's `low_contrast_rgb`. It lists assigned colours below
a 3-to-1 contrast ratio against white and dark backgrounds before lighting.
You retain control of the palette.

Keep your MSVP for later changes. The proof contains a raster composition,
including its labels, even when you wrap it in SVG or PDF.

### Rebuilding the panels on another machine

Copy `peptides.zip` to a machine with MolSysViewer, Pillow and the same
headless backend. In a fresh Python process, run

```python
import molsysviewer as msv

repeated = msv.PublicationSpec.replay_views("peptides.zip")
print(repeated.info()["replay"])
```

The ZIP contains `figure.png`, `recipe.json`, `manifest.json` and a full
molecular session per panel. You can open the PNG without a renderer.
Check `pixels_match` for the whole page, `panel_pixels_match` for the
molecular images in order, and `runtime_match` for the JavaScript bundle.
A change of fonts or graphics drivers can affect pixels. A changed
frame, camera or property scale stops reconstruction.

Choose a new ZIP name each time. MolSysViewer publishes it after the
last panel passes validation. Only reopen bundles from trusted sources.
The hashes detect accidental changes. They cannot identify the author.
Review the contents before sharing. The sessions omit the loader's
original file reference but include coordinates for all loaded frames,
saved analyses, user text and property sources.

### Choosing Cycles for structural panels

By default the molecular image comes from Mol* and includes its WebGL
layers. Studio, HTML overlays and transient hover marks stay outside
the proof. MolSysViewer draws titles, panel letters and scalar keys.
For an offline structural render, call `paper.review_views(project,
titles, renderer="cycles")` while the project is open. Check each
panel's `problem` and the reported `limits` before composing. This
content check works without Blender.

To use Blender 4.5 LTS with Cycles on CPU, pass `renderer="cycles"`
and a new `bundle_path` to `compose_views`. Select Blender on your PATH
or pass its local path as `blender_executable`. Use the same executable
when replaying that ZIP. The default is 16 samples per pixel. Choose
`samples` from 1 to 4096. The native path never needs Blender.

Cycles uses the structural meshes, spheres, cylinders, colours and
planar sections from a paused Mol* scene. Lighting, fog and depth
clipping differ. Use an explicit section for a cut. Annotations,
measurements, interaction overlays, shapes and dynamic regions block
this route. Each panel must fit within 4096 pixels per side. MolSysViewer
checks the available software, visible geometry and mesh size during
composition. A failure stops the whole batch.

## Why this workflow is worth using

This pattern is better than taking ad hoc screenshots because:

- the chosen camera becomes explicit
- small figure variants stay traceable to the same recipe
- publication outputs can be generated in batches
- figure export stays tied to the same reproducible viewer state you explored
  interactively

That is exactly the kind of workflow MolSysViewer should encourage before
`1.0.0`:

- interactive exploration first
- explicit figure recipe second
- reproducible exports last

## API surfaces used in this recipe

- `view.set_panel_mode(...)`
- `view.get_camera_snapshot()`
- `FigureSpec.from_view(...)`
- `view.set_figure_spec(figure_spec=...)`
- `FigureSpec.with_overrides(...)`
- `FigureSpec.build_variants(...)`
- `view.export.figure(...)`
- `view.export.figure_variants(...)`
- `view.export.figure_publication_set(...)`

## Verifying the TcTIM dimer interface from a figure

To send the image together with a recoverable scene, use
`view.export.figure_bundle(...)`. It writes the PNG with its observation
and the matching MSV into a new directory. Keep both files together.

A colleague receiving a figure for a MolI scientific briefing can trace its
highlighted residues back to the underlying observations. The downloadable
recipe uses the bundled TcTIM dimer (PDB 1TCD). Each orange sphere on chain A
and each blue sphere on chain B marks a protein Cα within 8 Å of a protein Cα
in the other chain. The calculation uses Cartesian distances at frame 0 and
disables periodic boundary conditions.

Download {download}`tctim_interface_figure.py <tctim_interface_figure.py>`
and run the following commands in an environment with MolSysViewer, a
MolSysMT provider supporting named interactions in H5MSM, NumPy and Pillow.
Creation also needs a working headless PNG backend.

MolSysViewer tries Qt WebEngine first and then Playwright with Chromium.
The default render wait is 45 seconds to accommodate software rendering.
If both attempts fail, the error lists the outcome for each backend.

Both headless backends use the Mol* PNG renderer after it has drawn the
restored scene. It applies the requested dimensions, scale, background and
camera, and keeps Studio notifications out of the image.

```bash
python tctim_interface_figure.py create tctim-evidence
python tctim_interface_figure.py verify tctim-evidence/tctim-interface.png
```

The first command writes a PNG and a self-contained MSV to a new directory.
Keep the two files together. The PNG embeds the sibling filename and SHA-256,
the named interaction set and analysis revisions, the camera and figure
settings, and the scientific observation. In a new Python process, the second
command reads the PNG, reopens the referenced session, recovers each residue
and recomputes all chain A × chain B Cα distances from its stored coordinates.
It checks which pairs satisfy the cutoff and compares their distances to a
2 × 10⁻⁵ Å absolute tolerance.

For this structure the result is **103 pairs and 68 distinct residues**, 34
on each chain. The JSON output includes their chain IDs, residue names and
numbers, contributing atom indices, and the largest distance discrepancy.
This example characterizes geometric proximity in one deposited structure.
The hashes detect changes to the supplied files and pixels. Keep the original
PNG when using an editor or publication system that strips PNG metadata.

To turn that table into an editable two-second Movie, use the verified PNG as
input. The recipe labels the first reported residue in each chain, selects its
contributing Cα and uses the two captions as the legend. Playback reveals the
two labels in sequence over the same frame and camera. Reopening the MSV gives
you the named calculation and both individually editable labels.

```bash
python tctim_interface_figure.py story tctim-evidence/tctim-interface.png residues.msv
```

## Sharing a plotted measurement with a gap

Use `view.export.figure_bundle(directory, observation=record, figure_spec=spec)`
to render the saved molecular scene and write a PNG and its sibling MSV.
Supply a producer-owned `schema` in the observation. For a data figure rendered
by another tool, pass its PNG as `filename` and include the plotting method and
units in the observation. The optional `figures` extra provides Pillow.
Download {download}`trajectory_gap_figure.py <trajectory_gap_figure.py>` and
run it in an environment with Matplotlib.

```bash
python trajectory_gap_figure.py create build/torsion-bundle
python trajectory_gap_figure.py verify build/torsion-bundle/signed-torsion.png
```

The example takes pentalanine frames 0, 8 and 3, then deliberately collapses
the central bond at source frame 8. The verifier reopens the MSV, compares the
saved plot and measurement, and recalculates the signed dihedral from the
vectors projected perpendicular to the central bond. In your own receiving
code, `molsysviewer.read_figure_evidence(png)` checks the pixels and sibling
session digest. Use your producer's method to verify the scientific result.

For an 8-bit PNG, the version 1 record reports `rgba_sha256` over decoded
RGBA pixels. A supplied 16-bit PNG keeps its original samples. Its version 2
record reports `png_sha256` over all PNG bytes except the embedded evidence
record itself. This includes any description you supply. Recompressing a
16-bit PNG can change that digest even when the pixels look identical.
Keep the bundled original for verification.

## Comparing two TIM dimers with the same camera

Download {download}`tim_homolog_figures.py <tim_homolog_figures.py>` and the
deposited mmCIFs for [TcTIM 1TCD](https://www.rcsb.org/structure/1TCD) and
[human TIM 1HTI](https://www.rcsb.org/structure/1HTI). The recipe accepts
plain or gzip-compressed mmCIF and checks each uncompressed SHA-256.

```bash
python tim_homolog_figures.py create 1TCD.cif.gz 1HTI.cif.gz build/tim-pair
python tim_homolog_figures.py verify 1TCD.cif.gz 1HTI.cif.gz build/tim-pair
```

The fit uses 16 named chain-A Cα pairs, retains both subunits in each image
and records unpaired author residues, the rigid transform and both input
hashes. The 16-point RMSD is 1.4917 Å. Blue spheres show the fitted landmarks.
Each PNG recovers its own session. Verification compares both cameras,
landmark selections and all recovered coordinates against the input and transform.

To inspect both aligned dimers in a live viewer, create a comparison MSV
from the same inputs. Its reference carries the explicit atom
correspondence and transform. Open the MSV in a notebook to pick paired
landmarks and rotate the two structures together.

```bash
python tim_homolog_figures.py compare 1TCD.cif.gz 1HTI.cif.gz build/tim-comparison.msv
```

## See also

- {doc}`../export/index`
- {doc}`addon_development`
