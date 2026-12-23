(User_Movie_Export)=
# Exporting movies

## Sharing an offline interactive movie (experimental)

To share a playable story without a Python session, export a version-2 Movie
as HTML:

```python
result = await view.movie.export_async("movie.html")
print(result["path"])
```

Send that single file, open it from disk, or host it on your website. It embeds
the installed runtime, molecular coordinates, selected interaction geometry and
the complete recipe. Playback needs WebGL2, but no network, Python kernel,
server or image codec. Play, Pause, Restart and a time slider use the same
timeline evaluator as preview. Playback starts paused. Seeking restores the
animated channels; it does not edit the original Python view.

HTML can be generated before displaying the view. In a standalone Python
script, use `asyncio.run(view.movie.export_async("movie.html"))`.

You can embed the exported file in an ordinary iframe:

```html
<iframe src="movie.html" title="Molecular movie"
        style="width:100%;height:540px;border:0"></iframe>
```

This first presentation profile supports static regions and the admitted
camera, structure, visibility and appearance channels. Dynamic regions and
incomplete or unsupported interaction projections are refused when the
Movie needs them. An unsupported series that starts hidden and has no
interaction or layer track is listed under `excluded_interaction_series`
in the manifest. Visible plots and legends are included, and plot
indicators follow the movie's structure.
Pass `include_overlays=False` to exclude them explicitly; the manifest records
exclusions. Canvas popups and authoring are unavailable
in this profile. Keep the `.msv` session for later scientific inspection and
editing: HTML contains visual projections, not a replacement H5MSM archive of
the complete named analyses. Source receiving is separate from published
package and native-host qualification.

HTML playback is continuous and responsive. `fps` and `sample_level` apply to
media, not HTML; pixel dimensions are nominal viewport hints in its manifest.
The returned manifest records the recipe, runtime version and SHA-256,
embedded-asset policy and composition. Existing outputs are preserved unless
you pass `overwrite=True`; publication is atomic after validation.

## Exporting independent tracks (experimental)

The development API `await view.movie.export_async(...)` exports a version-2
Movie through a live primary canvas with `movie_frame_capture` version 1.
Published-package and native Qt qualification remain separate from source tests.
The qualified public 0.24.0 package does not offer this new method.

After preparing a live view and its
[independent tracks](timeline.md#independent-tracks-experimental), you can write:

```python
result = await view.movie.export_async(
    "movie.mp4", fps="30000/1001", width_px=1280, height_px=720,
)
print(result["path"])
print(result["manifest"]["sampling"])
```

For development, add the third-party Movie dependencies to the qualified Conda
environment:

```bash
conda install -c conda-forge imageio imageio-ffmpeg
```

MP4/H.264 and WebM/VP9 or AV1 use `imageio-ffmpeg>=0.6.0`; media formats use
ImageIO for PNG decoding. The selected FFmpeg build must provide the encoder.
A missing renderer or encoder raises an error.

The default `codec="auto"` selects H.264 for MP4. For WebM it prefers VP9,
then AV1 if that FFmpeg build lacks VP9. This includes Windows distributions
that provide AV1 without VP9. The manifest records the requested and actual
codec, available choices, selection policy and executable SHA-256.

To require a particular codec, select it explicitly:

```python
result = await view.movie.export_async("movie.webm", codec="av1")
print(result["manifest"]["encoder"]["codec_family"])
```

Explicit `"h264"`, `"vp9"` and `"av1"` choices never substitute another codec.
H.264 requires MP4; VP9 and AV1 require WebM. PNG/HTML use `"auto"` and need
no video encoder. An incompatible or unavailable choice preserves the output
destination. Studio offers the same choices under **Video codec** and reports
the codec used after saving.

MP4/WebM use lossy YUV 4:2:0 video. Fine colored edges can blend, especially
at low resolution. Use PNG frames when you need the exact exported pixels.

This implementation exports camera, structure, visibility and the
[admitted appearance tracks](timeline.md#animating-appearance).
Keep untracked scene settings unchanged after authoring; explicit baseline
reset and reviewed rebase routes are described in the timeline documentation.
The [experimental Studio editor](index.md#authoring-in-studio-experimental-development-feature)
uses the same export API. Richer style recipes and complete authoring
acceptance remain in development.

You can also export lossless images:

```python
result = await view.movie.export_async("frames.zip", format="pngs", fps=25)
```

The ZIP holds numbered PNG files and `manifest.json`. Videos carry that
manifest in their comment metadata. It records the recipe, runtime/encoder
identity, frame-rate ratio, resolution, composition and render quality.
Keep your molecular session to edit the story later.

| Argument | Default | Meaning |
| --- | --- | --- |
| `fps` | `25` | Positive frames per second, up to 240; rational strings are accepted. |
| `width_px`, `height_px` | `1280`, `720` | Exact resolution. Video dimensions must be even. |
| `sample_level` | `2` | Mol* multisampling level, from 0 to 5; the interactive canvas keeps its settings. |
| `format` | inferred | `"mp4"`, `"webm"`, `"pngs"` or `"html"`. |
| `codec` | `"auto"` | H.264 for MP4; prefer VP9 then AV1 for WebM. Explicit `"h264"`, `"vp9"` or `"av1"` requires that codec. |
| `overwrite` | `False` | Replace an existing output only after successful completion. |
| `include_overlays` | `True` | Require support for visible scientific overlays. |
| `timeout` | `15.0` | Renderer/encoder wait budget in seconds, up to 300. |
| `on_progress` | `None` | Synchronous callback receiving completed-frame counts and movie time in milliseconds. |

Native labels and measurements are included. Visible plots and colour legends
are composed at the requested output resolution. Plots retain their title,
curve, axes, units, numeric readout and structure indicator. Buttons, sliders
and other authoring controls are excluded. The source data and supplied
calculation context, including units and structure mappings, are retained in
the manifest. Export does not invent missing scientific provenance.

For media, expand plot cards and return any detached cards to the canvas before
exporting. Keep their position, size and opacity fixed throughout the job.
An unavailable or changing overlay causes an error and preserves any existing
destination. To omit overlays explicitly, pass `include_overlays=False`.
The renderer must advertise `movie_overlay_capture` version 1.

Media composition maps card centres relative to the viewer viewport and scales
both dimensions uniformly, preserving the chart's aspect ratio when output and
canvas dimensions differ. It uses clean vector cards and a sans-serif font;
it does not photograph the surrounding interface. The manifest records the
source viewport in CSS pixels and the output rectangles in pixels. The current
profile admits at most 32 overlays and 8 MiB of vector content, with at most
256 legend entries and 16,384 label characters. These are explicit admission
limits, not a universal memory guarantee. HTML uses live responsive overlays
instead of raster composition.

Samples cover `[0, duration)` at a constant rate. A one-second movie at 25 fps
contains 25 samples, ending at 960 ms. Add a final hold when you want the ending
pose to remain visible. Each image is encoded before requesting the next.
The destination is published only after successful completion. Cancel the
Python task to cancel export; an interrupted job preserves an existing file.
The view stays at its last applied pose. Use `await view.movie.seek_async(0)`
to return to the start.

## Preparing structural samples for Blender in Jupyter (experimental)

Use an authored Movie on the primary notebook canvas to bake projects
for editing and rendering in Blender 4.5 LTS. Call
`await view.movie.prepare_cycles_async("samples.zip", fps=2)` and pass
`blender_executable` if Blender is absent from your path. Choose an
unused ZIP path and keep the perspective canvas size fixed. Select a
rate that yields at most 120 samples. MolSysViewer checks the Blender
version and Cycles availability before it moves the Movie to its first sample.

The ZIP contains one editable `.blend` per sample, the source MSV with
the Movie recipe, and a manifest with the exact times, structures,
cameras and project hashes. Each project uses the Cycles lighting rig.
Use static structural regions. The structural workflow supports up to 16
visible callouts with a single atom anchor, a leader line and one line of
text. Their coordinates follow the atom in each structure. Prepare scene
lighting, background tracks, plots and other overlays with the applicable
Movie export route. The command leaves the canvas at the last applied
sample. Cancel the Python task to stop preparation before publishing.

### Rendering the prepared structural Movie

In Jupyter, call `view.movie.configure_structural_cycles("samples.zip", work_dir="cycles-films")`.
In **Studio → Movie → Export**, select **Blender Cycles · structural**,
enter the MP4 path in the Python session and select **Render Cycles Movie**.
The frame rate and dimensions come from the prepared archive. Use **Cancel
operation** to stop a render while keeping any verified films.

Render the trusted project ZIP with the same authored Movie using
`await view.movie.export_cycles_async("movie.mp4", projects_path="samples.zip", work_dir="cycles-films")`.
You can reopen the extracted `source.msv` and run the same command without
displaying the canvas. Keep that file with the original trusted ZIP.
The exporter checks that the Movie recipe still matches the archive and
verifies the hashes of the session and Blender projects. If you edit the
Movie and want to render those changes, prepare a new ZIP.
The exporter uses Blender 4.5 LTS on CPU and the same optional
`imageio-ffmpeg` dependency as ordinary Movie video export. It checks
Blender and the FFmpeg `libx264` encoder before creating the render cache.
It keeps the sample rate from the
ZIP and encodes H.264 on white. Odd image dimensions gain one white pixel
at the right or bottom edge so the molecular image keeps its original size.
The MP4 draws the visible atom callouts over the molecular film, using
their projected positions in each sample.

Cancel the task to stop rendering and keep completed films. Retry with the
same ZIP, Blender executable, render settings and work directory to reuse
verified films. MolSysViewer checks the cached PNG, its receipt and the
corresponding project before reuse. A missing or damaged film is regenerated.
A changed Blender executable, render worker, project manifest or render
setting uses a separate set of films. Set `overwrite=True` to replace
an existing MP4 once the new video is complete. Keep the ZIP to render
again or edit the projects in Blender. The work directory can be removed
once you have finished rendering and reviewing the Movie.

(User_Movie_Prepared_Cycles)=
## Rendering a prepared Movie with Blender Cycles (experimental)

Use this development workflow when you have the prepared 181L/HED Movie.
You need the matching saved `.msv` and a directory with a trusted Blender
project, source packet and overlay for each sample. Reopen that `.msv`,
then call `view.movie.configure_prepared_cycles()` with the sample
directory, `session_path` and a writable `work_dir`. Set
`blender_executable` to Blender 4.5 LTS if it is absent from your path.
Configure a separately prepared set for each rate you need.
The 2 fps profile uses six samples and the 24 fps profile uses 72.

Choose **Blender Cycles** and the configured rate under **Studio → Movie →
Export → Render engine**, then enter a path in the Python session and click
**Render Cycles Movie**. From Python, use
`await view.movie.export_prepared_cycles_async()` with the MP4 path and the same
`fps`. Both routes produce a 1024 × 576 H.264 film on CPU with the
prepared scientific plot, legend and annotations. Blender performs the
rendering separately while the live Mol* canvas keeps its current pose.

Keep `work_dir` and the same prepared inputs to resume an interrupted
render. A retry checks completed frames before reusing them. When you allow
overwriting, the existing MP4 stays in place until encoding succeeds.
If you edit the Movie, prepare the matching samples again and reconfigure
the export. In Jupyter, display the `widget` of the pane returned by
`view.movie.open_prepared_cycles_preview()`. It seeks the live canvas
and renders a preview for the selected sample.

## Exporting legacy keyframes (version 1)

`view.movie.export()` renders each frame in the browser tick-by-tick
and stitches the PNG frames into a video file with `imageio`.
This synchronous compatibility route retains its historical collection and
sampling behavior. Use `export_async()` for the bounded version-2 workflow.

The host must be able to deliver renderer replies during this blocking
call. A connected canvas alone does not provide that guarantee in Jupyter.
For notebook media export, use the independent-track workflow above. You can
review and [migrate a compatible legacy recipe](timeline.md#reviewing-a-legacy-recipe)
before exporting.

### Legacy dependencies

```bash
pip install imageio[ffmpeg]
```

GIF output works with just `imageio`.  MP4 and WebM require the ffmpeg
plugin (`imageio[ffmpeg]`).  The dependency is checked at call time;
a clear `ImportError` is raised if it is missing.

### Basic usage

With a responsive renderer and a cached starting camera:

```{code-block} python
:caption: Version 1 with a host that services renderer replies during the call

# Build a timeline first
view.movie.add_camera_orbit(duration_ms=6000)

# Export to MP4 at 25 fps
path = view.movie.export("orbit.mp4", fps=25)
print(path)  # PosixPath('/path/to/orbit.mp4')
```

### Parameters

| Parameter | Default | Description |
|---|---|---|
| `path` | — | Output file path. Format inferred from extension. |
| `fps` | 25 | Frames per second. |
| `width_px` | canvas width | Output frame width in pixels. |
| `height_px` | canvas height | Output frame height in pixels. |
| `format` | — | Validated legacy hint; the filename suffix currently selects its writer. |

### Supported formats

| Extension | Codec | Requirements |
|---|---|---|
| `.mp4` | H.264 via ffmpeg | `imageio[ffmpeg]` |
| `.webm` | FFmpeg WebM writer default | `imageio[ffmpeg]` |
| `.gif` | Palette GIF | `imageio` (base) |

### Custom resolution

```{code-block} python
:caption: Version 1 with a responsive renderer

view.movie.export("orbit_hd.mp4", fps=30, width_px=1920, height_px=1080)
```

### How export works

1. Python computes `total_frames = floor(duration_ms / 1000 × fps) + 1`.
2. Python sends `play_movie` with `mode="export"` to the browser.
3. JS iterates frame by frame (no wall clock):
   - Applies the interpolated state for that frame's `time_ms`.
   - Waits for a fresh draw and captures a PNG of that scene.
   - Emits a `movie_frame` event with the PNG as a base64 data URI.
4. Python decodes each frame and builds a list of numpy arrays.
5. On `movie_export_done`, Python calls `imageio.mimwrite()` and returns
   the resolved file path.

This is a **blocking** call.  Python polls for completion at 50 ms intervals.
A default timeout of `max(60, duration_ms/1000 × 10 + 30)` seconds applies;
pass `timeout_s=...` to override.

### GIF example

```{code-block} python
:caption: Version 1 with a responsive renderer and ImageIO

view.movie.clear()
view.movie.add_camera_orbit(duration_ms=3000, n_keyframes=18)
view.movie.export("orbit_loop.gif", fps=15)
```

GIF uses a palette and can be larger than compressed video. Use a smaller
resolution or a lower output frame rate to reduce the file size.

### Saving a recipe and exporting later

```{code-block} python
:caption: Reload the recipe into a connected view of the compatible scene

view.movie.save("orbit.json")

# On a different view or session:
view_A.movie.load("orbit.json")
view_A.movie.export("orbit.mp4")
```
