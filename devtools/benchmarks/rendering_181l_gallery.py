"""Controlled 181L colour variants at one physical size, using the same two cameras."""

import argparse
from pathlib import Path

from devtools.benchmarks import rendering_181l_panels as panels
from devtools.benchmarks.rendering_181l_panels import _check

from molsysviewer import Style, load_session

SLATE = {"name": "uniform", "params": {"value": 0x9DA9B8}}
# Frozen 181L chain order only. Replace the first entry of Mol*'s
# many-distinct palette. Verify the ligand assignments in the renderer.
CHAIN_COLORS = [0x9DA9B8, 0xD95F02, 0x7570B3, 0xE7298A, 0x66A61E]
CHAINS = {
    "name": "chain-id",
    "params": {
        "asymId": "auth",
        "palette": {"name": "colors", "params": {"list": {"kind": "set", "colors": CHAIN_COLORS}}},
    },
}
STYLES = {
    "auto": {},
    "neutral": {"molstar_color_theme": SLATE},
    "carbon": {"molstar_color_theme": {"name": "element-symbol", "params": {"carbonColor": SLATE}}},
    "selective": {"molstar_color_theme": {"name": "element-symbol", "params": {"carbonColor": CHAINS}}},
}


def prepare(source, folder):
    """Apply one change to fresh copies of the neutral Studio work file."""
    for name, params in STYLES.items():
        target = folder / name
        target.mkdir()
        session = target / "style.msv"
        with load_session(source) as view:
            panels.scene(view)
            original = view.export_state()
            whole = original["whole"]
            _check(whole["preset"] == "auto" and whole["params"] == STYLES["neutral"], "Unexpected Studio base")
            expected = dict(original, whole=dict(whole, params=params))
            if name != "neutral":
                view.styles.apply(style=Style(preset="auto", params=params))
                _check(view.export_state() == expected, "Style changed more than the global colour theme")
                _check(view.history.undo() and view.export_state() == original, "Undo changed the source")
                _check(view.history.redo() and view.export_state() == expected, "Redo changed the variant")
            view.save_session(session)
        with load_session(session) as saved:
            _check(saved.export_state() == expected, "Reopening changed the style")
        panels.prepare(session, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    prepare(args.source, args.folder)
