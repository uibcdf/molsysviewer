# Styles

Use a style to repeat the same visual choices across views. A scene style
sets the base representation through `view.styles.apply`. A focus style
highlights selected atoms through `view.styles.focus` and leaves the base
representation in place.

## Reusing a style from Studio

In **Whole**, click **Copy Python** to reuse the active scene style. Studio
shows the style's name or, for a registered style without a name, its tag.
The fragment contains the accepted settings, so a different definition of
that tag in another project cannot change the result. If your style uses a
user preset, load the same preset definition in the destination environment.

In **Selections**, each focus overlay has its own **Copy Python** button.
Replay the fragment on the same system with the same atom order and a free
tag. See [Copying a figure or representation to Python](../viewer/studio.md#copying-a-figure-or-representation-to-python).

## Quick start

The three most common entrypoints are:

1. Apply a built-in scene recipe.
2. Register a named style in a notebook or script.
3. Load a small project catalog from `_molsysviewer.py`.

If you are just starting, begin with a built-in tag:

```python
from molsysviewer import demo

view = demo["dialanine"]
view.styles.apply(tag="polymer-and-ligand")
view
```

## The main entrypoint

Every viewer exposes:

```python
view.styles
```

Current core operations:

- `view.styles.apply(...)`
- `view.styles.current()`
- `view.styles.info()`

## Apply a built-in style

MolSysViewer includes a small built-in battery of canonical scene recipes.

Current built-ins:

- `default`
- `polymer-cartoon`
- `polymer-and-ligand`
- `atomic-detail`
- `coarse-surface`
- `empty`

These built-ins are intentionally few. The goal is to offer a memorable
baseline battery, not a large menu of overlapping options.

Typical intent:

- `default`: current default scene baseline
- `polymer-cartoon`: polymer overview
- `polymer-and-ligand`: polymer context plus ligand-friendly detail
- `atomic-detail`: atomistic inspection
- `coarse-surface`: large-scale shape overview
- `empty`: intentionally blank starting point

Example:

```python
from molsysviewer import demo

view = demo["dialanine"]
view.styles.apply(tag="polymer-and-ligand")
view
```

You can inspect the built-in catalog:

```python
view.styles.builtin_tags()
view.styles.builtin_records()
```

## Apply a style object directly

You can also create a `Style` explicitly:

```python
from molsysviewer import Style, demo

view = demo["dialanine"]

style = Style(
    preset="atomic-detail",
    name="Inspection",
)

view.styles.apply(style=style)
```

## Register your own named styles

If you want reusable styles in a notebook or script, register them on the
viewer:

```python
from molsysviewer import Style, demo

view = demo["dialanine"]

view.styles.add(
    "inspection",
    Style(
        preset="atomic-detail",
        name="Inspection",
    ),
    description="Atomistic inspection baseline",
)

view.styles.apply(tag="inspection")
```

Useful registry helpers:

- `view.styles.add(...)`
- `view.styles.get(tag)`
- `view.styles.contains(tag)`
- `view.styles.tags()`
- `view.styles.records()`
- `view.styles.count()`
- `view.styles.clear(tag=None)`

This is usually the right choice inside notebooks when you want a small local
catalog without introducing project-level configuration yet.

## Editing a recipe

You can edit a recipe returned by a style query without changing the stored
recipe, the active scene or another view's built-ins. Nested parameter
dictionaries are copied at the input, registry and application boundaries.
Register or apply your edited recipe explicitly:

```python
from molsysviewer import Style, demo

view = demo["dialanine"]
view.styles.add("detail", Style(representation="ball-and-stick", params={"alpha": 1.0}))
recipe = view.styles.get("detail")
recipe.params["alpha"] = 0.6
assert view.styles.get("detail").params["alpha"] == 1.0
view.styles.add("transparent-detail", recipe)
view.styles.apply(tag="transparent-detail")
```

## Current style

To inspect the current scene style:

```python
view.styles.current()
view.styles.info()
```

This is useful in notebooks when you want to confirm the current scene baseline
before exporting or building more scene state on top of it.

## A typical workflow

One reasonable progression is:

1. Start from a built-in tag.
2. Tune your preferred baseline in code.
3. Register that baseline under a local tag.
4. Move it to `_molsysviewer.py` only when it becomes a repeated project habit.

## Relationship with presets

Right now, styles are built on top of the current preset/representation
machinery.

So:

- presets are still valid and useful
- styles give you a clearer scene-level vocabulary

If you already know you want one direct preset on the whole structure, this is
still valid:

```python
view.whole.set_representation(preset="polymer-cartoon")
```

If you want a more semantic and reusable scene recipe, prefer:

```python
view.styles.apply(tag="polymer-cartoon")
```

## Precedence and override rule

When you apply a tag, MolSysViewer resolves it in this order:

1. viewer-local registered styles
2. built-in canonical styles

So a notebook or project can intentionally override a built-in tag with a more
specific local meaning.

## Focus Styles

Focus styles are additive overlays that layer information on top of the existing
scene without resetting it.

Where a scene style says *"replace everything with this recipe"*, a focus style
says *"also show this property, here"*.

### Built-in focus styles

| Tag | Representation | What it highlights |
|---|---|---|
| `"hydrophobicity"` | molecular-surface | hydrophobicity coloring |
| `"secondary-structure"` | cartoon | secondary-structure classes |
| `"chain-id"` | cartoon | chain identifiers |
| `"element-cpk"` | ball-and-stick | element (CPK palette) |

Discover them in code:

```python
view.styles.builtin_focus_tags()
view.styles.builtin_focus_records()
```

### Apply a built-in focus style

In Studio, select atoms, open **Selection**, choose a **Focus style**, and
click **Apply focus style**. The overlay uses the selected atoms, including
partial residues. Use **Remove** on an overlay to delete it, or use scene
Undo/Redo to step through edits. Saved scene states and MSV sessions retain
the overlays.

```python
from molsysviewer import demo

view = demo["1TCD"]
view.styles.apply(tag="polymer-cartoon")          # set scene baseline first
view.styles.focus("hydrophobicity")               # add surface overlay on top
view
```

By default `focus()` covers the full system. Restrict it with `selection=`:

```python
view.styles.clear_focus("hydrophobicity")
view.styles.focus("hydrophobicity", tag="pocket-surface",
                  selection='chain_name == "A"')
```

The `tag` you provide (or the builtin name used as default) becomes both the
region tag and the focus-registry key.

### Apply a focus style with a custom representation

```python
view.styles.clear_focus("pocket-surface")
view.styles.focus(representation="spacefill", tag="vdw-view",
                  color_scheme="element_cpk")
```

### Apply an explicit Style object

```python
from molsysviewer import Style

focus_style = Style(
    representation="cartoon",
    kind="focus",
    name="Chain Overview",
    params={"color_scheme": "chain_default"},
)

view.styles.clear_focus("vdw-view")
view.styles.focus(style_or_tag=focus_style, tag="chain-overlay")
```

Note that `kind="focus"` is required, and `preset`/`user_preset` are not
accepted — focus styles work only through `representation`.

### Manage active focus overlays

```python
view.styles.focus_tags()            # list active overlays
view.styles.clear_focus("chain-overlay")   # remove one
view.styles.clear_focus()           # remove all
```

Clearing a focus overlay removes its underlying region from the scene and
from `view.regions`.

### Focus styles do not disturb the scene baseline

Applying a focus style does not call `view.whole.set_representation(...)`.
It creates an independent region. The scene style you set with
`view.styles.apply(...)` is untouched.

---

## Scope summary

| Kind | Effect | Entry-point |
|---|---|---|
| **scene** | resets the whole baseline | `view.styles.apply(...)` |
| **focus** | additive overlay via region | `view.styles.focus(...)` |

## Next related pages

- Built-in presets: {doc}`presets`
- User presets from JSON/YAML: {doc}`user_presets`
- Project-level `_molsysviewer.py`: {doc}`../introduction/project_configuration`
