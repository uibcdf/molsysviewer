"""Check the published scene placements before interacting with them in Chromium."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

# Keep this independent of Sphinx output. Dropping a notebook output can otherwise
# make an entire example disappear while the direct scene still loads.
PAGES = {
    "index.html": ["181L_benzene.html"],
    "content/user/introduction/installation.html": ["demo_1TCD.html"],
    "content/user/cookbook/molecular_workbench.html": ["workbench_sources.html", "workbench_interactions.html"],
    "content/user/export/html_export.html": ["demo_1TCD.html"],
    "content/user/export/sphinx_html_embedding.html": ["demo_1TCD.html"],
    "content/user/molecular_system/add.html": ["demo_dialanine.html", "two_demo_dialanine.html"],
    "content/user/molecular_system/append_structures.html": ["demo_dialanine.html", "two_structures_dialanine.html"],
    "content/user/molecular_system/get.html": ["demo_181L.html"],
    "content/user/molecular_system/info.html": ["demo_181L.html"],
    "content/user/molecular_system/loading_and_inspect.html": ["demo_pentalanine.html", "demo_181L.html"],
    "content/user/molecular_system/molecular_system.html": ["demo_pentalanine.html"],
    "content/user/molecular_system/remove.html": [
        "demo_181L.html",
        "demo_181L_no_water.html",
        "demo_pentalanine.html",
        "demo_pentalanine_removed_structures.html",
    ],
    "content/user/molecular_system/selection.html": ["demo_181L.html"],
    "content/user/molecular_system/set.html": ["demo_181L.html"],
    "content/user/molecular_system/structures.html": ["demo_pentalanine.html"],
    "content/user/molecular_system/topology.html": ["demo_pentalanine.html"],
    "content/user/viewer/camera_and_controls.html": [
        "181L_benzene_only_zoom.html",
        "181L_benzene_only_set_camera.html",
    ],
    "content/user/viewer/ui.html": ["demo_pentalanine.html"],
}


class _SceneFrames(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scenes = []

    def handle_starttag(self, tag, attrs):
        if tag != "iframe":
            return
        path = urlsplit(dict(attrs).get("src") or "").path
        if "_static/views/" in path:
            self.scenes.append(path.rsplit("/", 1)[-1])


def checked_embeds(site: Path) -> list[tuple[str, str]]:
    """Match actual iframe elements, including multiplicity. Chromium checks resolved URLs."""
    expected = [(host, scene) for host, scenes in PAGES.items() for scene in scenes]
    found = Counter()
    for page in site.rglob("*.html"):
        relative = page.relative_to(site)
        if relative.parts[0] in {"_static", "_sources", "_downloads"} or page.is_symlink():
            continue
        html = page.read_text(encoding="utf-8")
        if "_static/views/" not in html:
            continue
        parser = _SceneFrames()
        parser.feed(html)
        parser.close()
        found.update((relative.as_posix(), scene) for scene in parser.scenes)

    required = Counter(expected)
    if found != required:
        missing = list((required - found).elements())
        extra = list((found - required).elements())
        raise ValueError(f"Documentation scene placements differ. Missing {missing}, unexpected {extra}")
    return expected


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("site", type=Path)
    print(json.dumps(checked_embeds(cli.parse_args().site)))
