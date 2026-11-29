from __future__ import annotations

from ..layers import Layer, Shape


def normalize_new_shape_tag(view, tag: str) -> str:
    text = str(tag).strip()
    managers = getattr(view, "_tag_managers", {})
    manager = managers.get("shape")
    if manager is not None:
        return manager.validate(text)
    if text == "":
        raise ValueError("Shape tag must be a non-empty string.")
    objects = getattr(view, "_scene_objects", {})
    if ("shape", text) in objects:
        raise ValueError(f"Shape tag {text!r} already exists.")
    return text


def register_shape_layer(
    view,
    tag: str,
    layer_tag: str | None = None,
    meta: dict | None = None,
    *,
    restored: bool = False,
    history_reference: str | None = None,
) -> Shape:
    normalized_tag = normalize_new_shape_tag(view, tag)
    normalized_layer_tag = str(layer_tag).strip() if layer_tag is not None else normalized_tag
    manager = getattr(view, "shapes", None)
    inputs = None if restored or manager is None else manager._active_derivation()
    if hasattr(view, "_ensure_layer_group"):
        view._ensure_layer_group(  # noqa: SLF001
            normalized_layer_tag,
            kind="shape",
            provenance="user" if layer_tag is not None else "auto",
        )
    else:
        layers = getattr(view, "_layers", None)
        if layers is not None and normalized_layer_tag not in layers:
            layers[normalized_layer_tag] = Layer(view, normalized_layer_tag, kind="shape", meta={})
    return register_shape_handle(
        view, normalized_tag, normalized_layer_tag, meta, derived_from=inputs, history_reference=history_reference
    )


def register_shape_handle(
    view, tag: str, layer_tag: str, meta: dict | None, *, derived_from=None, history_reference: str | None = None
) -> Shape:
    """Register an already validated tag and group, including on the batch path."""
    objects = getattr(view, "_scene_objects", None)
    if objects is None:
        objects = {}
        setattr(view, "_scene_objects", objects)
    shape = Shape(view, tag, layer_tag=layer_tag, meta=dict(meta or {}))
    shape._derived_from = derived_from
    if history_reference is not None:
        shape._reference = history_reference
    objects[("shape", tag)] = shape
    manager = getattr(view, "shapes", None)
    if manager is not None:
        manager._by_reference[shape.reference] = shape
    return shape
