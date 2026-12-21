"""Transport for the prepared publication proof in Studio."""

import base64
import binascii
import json

from ..._private.publication import MAX_ASSET_BYTES
from ...figures import PublicationSpec

_MAX_ENCODED = 4 * ((MAX_ASSET_BYTES + 2) // 3)
_FORMATS = {"png": "image/png", "svg": "image/svg+xml", "pdf": "application/pdf", "json": "application/json"}


def compose_publication(_view, content):
    options = content.get("recipe")
    if not isinstance(options, dict) or options.keys() != {"layout", "paper", "width_mm", "ppi"}:
        raise ValueError("The publication recipe is incomplete.")
    spec = PublicationSpec(**options)
    format = content.get("format")
    preview = content.get("preview")
    if format not in tuple(_FORMATS) or type(preview) is not bool or (preview and format != "png"):
        raise ValueError("Choose PNG, SVG, PDF or the JSON recipe. Preview is only available as PNG.")
    files = content.get("files")
    if not isinstance(files, dict) or not {"molecular"} <= files.keys() <= {"molecular", "annotations", "plot"}:
        raise ValueError("Choose a molecular PNG and optional aligned annotations and plot.")
    if any(not isinstance(value, str) for value in files.values()) or sum(map(len, files.values())) > _MAX_ENCODED:
        raise ValueError("Studio accepts up to 16 MiB of publication inputs per request.")
    try:
        assets = {name: base64.b64decode(encoded, validate=True) for name, encoded in files.items()}
    except (ValueError, binascii.Error) as exc:
        raise ValueError("A publication input could not be transferred.") from exc
    proof = spec.compose(assets["molecular"], annotations=assets.get("annotations"), plot=assets.get("plot"))
    result = proof.info()
    output = (
        (json.dumps(result, indent=2) + "\n").encode() if format == "json" else proof.render(format, preview=preview)
    )
    if len(output) > MAX_ASSET_BYTES:
        raise ValueError("The publication proof is too large for Studio. Reduce the print size or use Python.")
    plot = result["plot_rect_px"]
    return {
        "format": format,
        "preview": preview,
        "mime": _FORMATS[format],
        "base64": base64.b64encode(output).decode("ascii"),
        "size_px": result["size_px"],
        "plot_width_mm": plot[2] / result["size_px"][0] * spec.width_mm if plot else None,
    }
