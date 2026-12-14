"""Keep embedded examples visible in the documentation deployment check."""

from pathlib import Path

import pytest
from devtools.e2e.docs_scene_inventory import PAGES, checked_embeds


def test_every_published_scene_has_a_host():
    views = Path(__file__).resolve().parents[1] / "docs/_static/views"
    assert {scene for scenes in PAGES.values() for scene in scenes} == {path.name for path in views.glob("*.html")}


@pytest.fixture
def site(tmp_path):
    for host, scenes in PAGES.items():
        page = tmp_path / host
        page.parent.mkdir(parents=True, exist_ok=True)
        prefix = "../" * (len(Path(host).parts) - 1)
        page.write_text(
            "".join(f'<iframe src="{prefix}_static/views/{scene}"></iframe>' for scene in scenes),
            encoding="utf-8",
        )
    return tmp_path


def test_published_placements_ignore_code_samples_and_comments(site):
    (site / "examples.html").write_text(
        '&lt;iframe src="_static/views/sample.html"&gt;'
        '<!-- <iframe src="_static/views/retired.html"></iframe> -->'
        '<iframe src="other/example.html"></iframe>',
        encoding="utf-8",
    )
    placements = checked_embeds(site)
    assert len(placements) == sum(map(len, PAGES.values()))
    assert ("content/user/molecular_system/remove.html", "demo_pentalanine_removed_structures.html") in placements


def test_missing_notebook_output_is_detected_even_when_other_hosts_use_the_same_scene(site):
    (site / "content/user/export/html_export.html").write_text("<p>Example</p>", encoding="utf-8")
    with pytest.raises(ValueError, match=r"Missing .*html_export\.html.*demo_1TCD\.html"):
        checked_embeds(site)


def test_live_placeholder_in_troubleshooting_is_detected(site):
    page = site / "content/user/troubleshooting/docs_embeds.html"
    page.parent.mkdir()
    page.write_text('<iframe src="../../../_static/views/figure.html"></iframe>', encoding="utf-8")
    with pytest.raises(ValueError, match=r"unexpected .*docs_embeds\.html.*figure\.html"):
        checked_embeds(site)


@pytest.mark.parametrize("host", ["index.html", "new.html"])
def test_duplicate_or_unreviewed_placement_is_detected(site, host):
    with (site / host).open("a", encoding="utf-8") as stream:
        stream.write('<iframe src="_static/views/181L_benzene.html"></iframe>')
    with pytest.raises(ValueError, match="unexpected .*181L_benzene"):
        checked_embeds(site)
