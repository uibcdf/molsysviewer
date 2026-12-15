from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT))

from molsysviewer.demo import demo

from molsysviewer import pyunitwizard as puw


def _new_view():
    view = demo["dialanine"]
    sent: list[dict] = []
    view._ready = True  # noqa: SLF001
    view.widget.send = lambda message: sent.append(message)  # type: ignore[method-assign]
    view._sync_whole_summary_runtime()  # noqa: SLF001 - the Whole panel owns the Undo control
    view.shapes.add_sphere(
        center=puw.quantity([0.0, 0.0, 0.0], "angstrom"),
        radius=puw.quantity(3.0, "angstrom"),
        color="#ff4040",
        alpha=0.8,
        tag="site",
        skip_digestion=True,
    )
    view.shapes.add_set_alpha_spheres(
        centers=puw.quantity([[5.0, 0.0, 0.0]], "angstrom"),
        radii=puw.quantity([1.0], "angstrom"),
        atom_centers=puw.quantity([[8.0, 0.0, 0.0]], "angstrom"),
        color_atoms=0x556677,
        alpha_atoms=0.6,
        tag="alpha-set",
        skip_digestion=True,
    )
    for tag, levels in (("pocket", [0.1]), ("pocket-multi", [0.1, 0.4])):
        view.shapes.add_pocket_blob(
            centers=puw.quantity([[0.0, 0.0, 0.0]], "angstrom"),
            radii=puw.quantity([3.0], "angstrom"),
            iso_levels=levels,
            iso_colors=[0x18A999, 0xF6BD60][: len(levels)],
            iso_alphas=[0.3] * len(levels),
            tag=tag,
        )
    view.shapes.add_pocket_surface(atom_indices=[0, 1], grid={"smoothness": 1.4}, tag="lining")
    return view, sent


def initial_payload() -> dict:
    _view, sent = _new_view()
    return {"initial_messages": sent}


def lifecycle_payload(events: list[dict]) -> dict:
    view, sent = _new_view()
    original = view.shapes.get("site")
    witness = view.shapes.get("alpha-set")
    view.history.clear()
    sent.clear()
    message_batches = []
    states = []
    for event in events:
        view._handle_frontend_event(event)  # noqa: SLF001
        message_batches.append(list(sent))
        sent.clear()
        shape = view.shapes.get("site", skip_digestion=True)
        info = None if shape is None else view.shapes.info("site", skip_digestion=True)
        resolved = view.shapes.resolve(original.reference)
        resolved_witness = view.shapes.resolve(witness.reference)
        states.append(
            {
                "exists": shape is not None,
                "visible": info["visible"] if info else None,
                "color": info["color"] if info else None,
                "original_resolves": resolved is not None and resolved is shape,
                "restored_handle": resolved is not None and resolved is not original,
                "witness_restored": resolved_witness is not None
                and resolved_witness is not witness
                and resolved_witness is view.shapes.get("alpha-set"),
                "undo_depth": len(view.history._undo),  # noqa: SLF001
            }
        )
    return {"message_batches": message_batches, "states": states}


def main() -> None:
    raw = sys.stdin.read().strip()
    payload = lifecycle_payload(json.loads(raw)) if raw else initial_payload()
    print(json.dumps(payload, default=lambda value: value.item()))


if __name__ == "__main__":
    main()
