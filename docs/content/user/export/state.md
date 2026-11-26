# Saving and restoring a scene

`save_state` writes what you built — regions, overlays, measurements, colours,
representations — to a JSON file, and `load_state` puts it back on a viewer.

**It does not carry the molecular system.** Load the structure first, then the state. That
is what keeps the file small and shareable: the same scene can be applied to any compatible
structure, and the file describes your work rather than duplicating the data.

If you would rather have one file that reopens on its own, system included, that is a
{doc}`session`.

## Saving

```python
import molsysviewer as msv

view = msv.demo["1TCD"]
view.regions.add(selection='molecule_type=="protein"', tag="prot", representation="cartoon")
view.measurements.add_distance(
    selection_a="atom_index==[0]",
    selection_b="atom_index==[10]",
    tag="d1",
)

path = "scene.json"
view.save_state(path)
```

The write is atomic: the file appears complete or not at all, so an interrupted save
cannot leave you with half a scene.

## Capturing the live canvas

For the camera you see now, display `view` first. In a later Jupyter cell, use:

```{code-block} python
:name: live-state-capture
:caption: Jupyter cell with a connected, displayed view

await view.save_state_async(path)
```

This waits for an acknowledged draw before writing. The current runtime captures
the camera, structure, playback settings and frame-dependent scene together,
including during trajectory playback; it does not pause or navigate your view.
Studio's Save action uses this same service. In Qt, Studio runs it on the
application's event loop.

The default five-second deadline covers renderer capture and waits for scene
ownership, not filesystem I/O. An unavailable or hidden canvas may refuse or
time out; return it to the foreground and retry. Capture failure or cancellation
before writing preserves an existing destination. Resuming an expired renderer
request cannot write the file later. The final atomic write runs on the owning
thread; these methods do not promise a RAM limit or background disk cancellation.

Keep `save_state(...)` for synchronous scripts and headless use. It writes the
current scene with a best-effort camera refresh; a busy notebook may only supply
the cached camera. `export_state()` also uses the cache. The asynchronous method
requires a connected capture-capable renderer and keeps the same state format.

## Restoring

```python
view_A = msv.demo["1TCD"]
view_A.load_state("scene.json")

view_A.regions.tags()
view_A.measurements.tags()
```

## What is in the file

| In | Not in |
| --- | --- |
| regions, with the selection that produced each one | the molecular system |
| annotations, measurements, shapes | undo/redo history |
| stored selections and the active selection | named interaction analyses |
| layers and clipping sections | Movie recipes |
| the whole's representation and colour | |
| **the vantage point**: camera, current structure index, playback settings | |
| configured scene background, ambient/diffuse lighting, box display and PNG options | unrecorded renderer settings such as fog |

The vantage point travels under a `view` key. Use `save_state_async` or Studio
Save when you need an acknowledged live vantage point. `save_state` can request
a best-effort camera refresh but cannot wait for a busy notebook to reply;
`export_state()` records the cached camera when available. A view can also
receive an explicit Python camera before rendering. If there is no camera,
the camera entry is absent. The current structure and playback settings can
still be recorded for a loaded system.

A region is stored as **the rule that produced it** *and* as the atoms that rule resolved
to. Onto the same structure the atoms are used. Onto a different one the rule is
re-resolved, because replaying the indices would address different atoms — which is what
used to happen. Anything without a rule is re-resolved by atom identity instead, and what
cannot be resolved either way arrives marked broken, with a warning naming the mismatch.

The remaining exclusions are deliberate; the boundary is set out in
`devguide/archive/what_save_state_promises.md`.

## Restoring onto a scene that is not empty

By default a load replaces what is there. To add instead:

```python
view_B = msv.demo["1TCD"]
view_B.regions.add(selection='molecule_type=="water"', tag="solvent", representation="line")

view_B.load_state("scene.json", clear_first=False)
view_B.regions.tags()
```

Both regions are now in the scene: the one that was there and the one that arrived.

Tags can collide, and `on_conflict` decides what happens then.

Loading the same file again collides on `prot`. With `"skip"` the scene keeps what it
already has:

```python
view_B.load_state("scene.json", clear_first=False, on_conflict="skip")
view_B.regions.tags()
```

The default would have refused instead — and refused *before* applying anything, so a
conflict never leaves the scene half-loaded.

`"rename"` is the third option: it keeps both, giving the incoming region a new tag. Reach
for it when the two really are different things that happen to share a name — two copies
of the same region will overlap, and MolSysViewer warns about that for good reason.

## Dictionaries instead of files

`export_state()` and `import_state()` are the same thing without the file, for when you
want to keep the scene in a variable, send it somewhere, or diff two of them:

```python
snapshot = view.export_state()
view_A.import_state(snapshot)
```

`export_state → import_state → export_state` is stable: the second export equals the
first.

## Versions

The document carries `version: 2`. A build reads its own version and **refuses** an older
one rather than guessing at a migration. If you have archived state files, keep the
MolSysViewer version that wrote them until a migration path is decided.

## Sharing the result

Use {doc}`session` to share a scene with its molecular system. For a portable
interactive rendering use {doc}`html_export`. For the actual pixels, export a
PNG from the canvas.
