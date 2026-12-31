from io import BytesIO
from shutil import which
from xml.etree import ElementTree as ET

import pytest
from molsysviewer._private import publication
from molsysviewer.figures import PublicationSpec

Image = pytest.importorskip("PIL.Image")


def png(size, colour):
    target = BytesIO()
    with Image.new("RGBA", size, colour) as image:
        image.save(target, format="PNG")
    return target.getvalue()


def test_publication_png_has_physical_size_and_independent_annotations(tmp_path):
    file = tmp_path / "molecular.png"
    file.write_bytes(png((120, 90), (0, 80, 100, 200)))
    notes = png((120, 90), (200, 0, 50, 90))
    spec = PublicationSpec(paper="transparent")
    annotated = spec.compose(file, annotations=notes)
    bare = spec.compose(file)
    file.unlink()

    assert annotated.info()["size_px"] == [2102, 1608]
    assert annotated.info()["scene_rect_px"] == bare.info()["scene_rect_px"]
    assert annotated.info()["inputs"]["molecular"] == bare.info()["inputs"]["molecular"]
    with Image.open(BytesIO(annotated.render())) as im, Image.open(BytesIO(bare.render())) as control:
        assert im.info["dpi"] == pytest.approx((300, 300), abs=0.01)
        assert im.getpixel((0, 0)) == control.getpixel((0, 0)) == (0, 0, 0, 0)
        assert im.getpixel((100, 100)) != control.getpixel((100, 100))
    with Image.open(BytesIO(annotated.render(preview=True))) as preview:
        assert max(preview.size) == 1000
        assert "dpi" not in preview.info


def test_vector_plot_remains_text_and_keeps_the_declared_clip():
    svg = b"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="5 6 80 60">
        <rect width="140" height="100" fill="#005500"/>
        <text id="row-1" x="8" y="20" font-size="10">Thr76 4.433</text></svg>"""
    spec = PublicationSpec(layout="stacked", paper="dark")
    proof = spec.compose(png((120, 90), (0, 80, 100, 200)), plot=svg)
    tree = ET.fromstring(proof.render("svg"))
    assert tree.attrib["width"] == "178mm"
    assert tree.find(".//{*}text").text == "Thr76 4.433"
    assert tree.find(".//{*}text").attrib["id"] == "layer-plot-row-1"
    assert tree.find(".//{*}g").attrib["clip-path"] == "url(#clip-plot)"
    assert proof.info()["plot_rect_px"][2] == proof.info()["scene_rect_px"][2]

    if which("rsvg-convert"):
        with Image.open(BytesIO(proof.render())) as im:
            assert im.size == proof.size_px
            assert im.getpixel((0, 0)) == (16, 24, 39, 255)
            assert im.getpixel((40, im.height - 150)) == (16, 24, 39, 255)
        pdf = proof.render("pdf")
        assert pdf.startswith(b"%PDF-") and b"/Font " in pdf
        assert proof.render("pdf") == pdf


def test_vector_proof_reuses_only_its_own_bounded_svg(monkeypatch):
    plot = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4 3"><text>Thr76</text></svg>'
    spec = PublicationSpec(layout="stacked")
    film = png((4, 3), "red")
    proof = spec.compose(film, plot=plot)
    original = proof.render("svg")
    assert proof.render("svg") is original
    assert spec.compose(film, plot=plot.replace(b"Thr76", b"Thr77")).render("svg") != original

    monkeypatch.setattr(publication, "_MAX_CACHED_SVG_BYTES", len(original) - 1)
    large = spec.compose(film, plot=plot)
    assert large.render("svg") == original
    assert large._svg_cache is None
    assert spec.compose(film, plot=plot).info() == proof.info()


@pytest.mark.parametrize(
    "node",
    [b'<image href="file:///a.png"/>', b'<rect fill="url(a.svg)"/>', b"<style>rect{fill:red}</style>"],
)
def test_svg_layer_rejects_active_content_and_external_references(node):
    svg = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4 3">' + node + b"</svg>"
    with pytest.raises(ValueError, match="Unsupported SVG layer"):
        PublicationSpec().compose(png((4, 3), "red"), annotations=svg)


def test_proof_rejects_misaligned_layers_and_an_undeclared_plot():
    with pytest.raises(ValueError, match="align"):
        PublicationSpec().compose(png((4, 3), "red"), annotations=png((4, 4), "red"))
    with pytest.raises(ValueError, match="two-panel"):
        PublicationSpec(layout="stacked").compose(png((4, 3), "red"))
