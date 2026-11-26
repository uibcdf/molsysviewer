(User_Cookbook_Movie_Recipes)=
# Movie recipes

Use these experimental version-2 recipes to plan an orbit, a trajectory sweep,
or a scene reveal. You can build and inspect the tracks in Python before displaying
the view. Preview and media capture use a connected canvas. See {doc}`../movie/export`
for export formats and optional encoders.

## Recipe 1 — Camera orbit

Move the camera around a small system by setting four quarter-turn keys at a
constant distance from the target. The last half-second holds the final pose
so it appears in a video that samples up to, but excluding, the end time.

```python
import molsysviewer as msv

view = msv.demo["dialanine"]
camera = {"position": [0, 0, 35], "target": [0, 0, 0], "up": [0, 1, 0]}
view.movie.set_baseline(4500, camera=camera)

orbit_keys = [
    {"time_ms": time_ms, "value": {**camera, "position": position}}
    for time_ms, position in [
        (1000, [35, 0, 0]),
        (2000, [0, 0, -35]),
        (3000, [-35, 0, 0]),
        (4000, [0, 0, 35]),
    ]
]
view.movie.add_track({
    "tag": "orbit",
    "target": {"domain": "camera"},
    "property": "pose",
    "keys": orbit_keys,
})
assert view.movie.evaluate(2000)["camera"]["position"] == [0.0, 0.0, -35.0]
view.movie.save("orbit.json")
```

The camera position and target are in Å. The up vector is dimensionless and
key times are in milliseconds. To slow the orbit down, increase the times and
the recipe duration.

Display `view` in Jupyter. In a later cell, preview the plan and export it
after playback finishes:

```{code-block} python
:caption: Jupyter cell with a connected view and MP4 encoder

await view.movie.play_async()
result = await view.movie.export_async("orbit.mp4", fps=25)
print(result["path"])
```

## Recipe 2 — Trajectory sweep

Extract ten structures from pentalanine. The keys use the zero-based indices
of the new view's structures. The camera stays at its baseline pose.

```python
with msv.demo["pentalanine"] as view_A:
    view_B = view_A.extract(structure_indices=list(range(0, 100, 10)))

view_B.movie.set_baseline(2500, camera=camera)
view_B.movie.add_track({
    "tag": "sweep",
    "target": {"domain": "structure"},
    "property": "index",
    "keys": [
        {"time_ms": 200 * index, "value": index}
        for index in range(view_B.player.n_structures)
    ],
})
assert view_B.movie.evaluate(1000)["structure_index"] == 5
```

For a longer trajectory, choose the structures you need first. Increase the
interval between keys to leave each structure on screen longer.

## Recipe 3 — Visibility storyboard

Create two illustrative regions before recording the baseline. Each visibility
track names the region it controls. The regions appear at 1 and 2 seconds.

```python
view_C = msv.demo["dialanine"]
view_C.regions.add(atom_indices=[0, 1, 2], tag="site", representation="spacefill").hide()
view_C.regions.add(atom_indices=[5, 6, 7], tag="nearby", representation="ball-and-stick").hide()
view_C.movie.set_baseline(3000, camera=camera)
for tag, show_at_ms in [("site", 1000), ("nearby", 2000)]:
    view_C.movie.add_track({
        "tag": f"show-{tag}",
        "target": {"domain": "region", "tag": tag},
        "property": "visible",
        "keys": [{"time_ms": show_at_ms, "value": True}],
    })

view_C.save_session("storyboard.msv")
with msv.load_session("storyboard.msv") as view_D:
    at_1500_ms = {item["tag"]: item["visible"] for item in view_D.movie.evaluate(1500)["visibility"]}
    assert at_1500_ms["site"] and not at_1500_ms["nearby"]
```

Keep the session when you want to edit the scene and recipe later. To share
just the interactive presentation, export HTML. You can run this cell without
displaying `view_C`. The reader opens the file in a WebGL2 browser.

```{code-block} python
:name: movie-cookbook-html

result = await view_C.movie.export_async("storyboard.html")
print(result["path"])
```

## Recipe 4 — Combined orbit and sweep

Add a camera track to the trajectory from Recipe 2. The camera turns while the
structure track continues on its own timing.

```python
view_B.movie.add_track({
    "tag": "camera-turn",
    "target": {"domain": "camera"},
    "property": "pose",
    "keys": [{"time_ms": 2000, "value": {**camera, "position": [35, 0, 0]}}],
})
sample = view_B.movie.evaluate(2000)
assert sample["structure_index"] == 9
assert sample["camera"]["position"] == [35.0, 0.0, 0.0]
```

## Choosing an output

Use MP4 or WebM for video, a PNG ZIP for frame-by-frame editing, or HTML for
offline interactive playback. The [version-1 compatibility exporter](../movie/export.md#exporting-legacy-keyframes-version-1)
also supports GIF on hosts that can process renderer replies while Python waits.
