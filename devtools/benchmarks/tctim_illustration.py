"""Compare native illustration treatments on the same measured 1TCD interface."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from devtools.benchmarks.rendering_181l import canonical, digest, write_json
from devtools.benchmarks.rendering_181l_illustration import recipe
from devtools.benchmarks.tctim_plot import STEM, verify
from devtools.benchmarks.tctim_scalar import describe
from PIL import Image, ImageDraw, ImageFont

TREATMENTS = {
    "baseline": dict(fill=None, outline=None, ignoreOutline=True, scales={"300": 2}),
    "dark-combined": recipe("opaque"),
    "dark-outline": {**recipe("opaque"), "fill": None},
    "fill": recipe("fill"),
    "ignored": recipe("ignored"),
    "light-combined": recipe("pearl_opaque"),
    "light-outline": {**recipe("pearl_opaque"), "fill": None},
}
TREATMENTS["restored"] = TREATMENTS["baseline"]
BACKGROUNDS = {"white": "#ffffff", "navy": "#101824"}
ADDON_MESSAGES = {"set_addon_runtime_summary", "set_addon_context_items"}
DECEMBER_20_SCENE_SHA256 = "228555762c2b3fc7ebe9926fa00a6fd0b42c68a1f9fdea8e114286ff9bb8b5a9"


def inputs(data):
    base = data / "qualification" / "pre-1.0"
    return (
        base / "2026-12-16-tctim-hover-egl" / "interface.msv",
        base / "2026-12-18-tctim-scalar-egl",
        base / "2026-12-18-tctim-plot-egl" / "full" / "bundle",
    )


def fixture(data):
    source, scalar, _ = inputs(data)
    observation, messages = describe(source, scalar / "distances.msv")
    if canonical(observation) != canonical(json.loads((scalar / "observation.json").read_text())):
        raise ValueError("The quantitative observation changed")
    return {
        **observation,
        "messages": [message for message in messages if message["op"] not in ADDON_MESSAGES],
        "illustration": TREATMENTS,
    }


def checked_run(run, fixture_path, reference):
    scene = json.loads(fixture_path.read_text())
    data = json.loads((run / "print.json").read_text())
    records = data["records"]
    if data["fixture"] != digest(fixture_path) or "RTX 2080 Ti" not in data["renderer"]:
        raise ValueError("Incorrect projection or renderer")
    if [r["stage"] for r in records] != list(TREATMENTS):
        raise ValueError("Missing, repeated or misordered treatment")
    expected_sites = reference["sites"]
    if len([site for site in expected_sites if site["hits"] == [site["atom"]] * 5]) != 20:
        raise ValueError("The reference lacks the 20 visible control sites")
    control = records[0]["illustration"]
    colours = {(r["chain"], r["atom"]): r["color"] for r in scene["rows"]}
    for record in records:
        name = record["stage"]
        state = record["before"]
        art = record["illustration"]
        treatment = TREATMENTS[name]
        outlined = treatment["outline"] is not None and not treatment["ignoreOutline"]
        expected_outline = treatment["outline"]
        if (
            record["sites"] != expected_sites
            or {(s["chain"], s["atom"]): s["color"] for s in record["sites"]} != colours
            or record["labels"] != reference["labels"]
            or record["swatches"] != reference["swatches"]
            or record["box"] != reference["box"]
            or state != record["after"]
            or state["frame"] != 0
            or state["atoms"] != 3983
            or any(state["pose"][k] != scene["camera"][k] for k in ("position", "up", "target"))
            or record["actual"]
            != dict(mode="ssgi", iterations=64, denoise=True, schedule="ssgi-ramp-v1", sample_level=4)
            or record["sampleLevel"] != 4
            or art["ignoreOutline"] != treatment["ignoreOutline"]
            or art["radius"] != (1 if outlined else None)
            or art["transparent"] != (expected_outline["includeTransparent"] if outlined else None)
        ):
            raise ValueError(f"Changed science, camera, key or render settings in {name}")
        if expected_outline is not None:
            expected = {"name": "on", "params": {**expected_outline, "scale": treatment["scales"]["300"]}}
        else:
            expected = {"name": "off", "params": {}}
        if art["outline"] != expected:
            raise ValueError(f"Unexpected native outline in {name}")
        intensities = [light["intensity"] for light in art["light"]]
        fill = treatment["fill"]
        ambient = control["ambientIntensity"] if fill is None else fill["ambient"]
        diffuse = [light["intensity"] for light in control["light"]] if fill is None else [fill["diffuse"]]
        if art["ambientIntensity"] != ambient or intensities != diffuse:
            raise ValueError(f"Unexpected native fill in {name}")
        if name != "restored" and digest(run / f"{name}.png") != record["hash"]:
            raise ValueError(f"Changed native PNG in {name}")
    by_name = {row["stage"]: row for row in records}
    if not by_name["restored"]["hash"] == by_name["ignored"]["hash"] == by_name["baseline"]["hash"]:
        raise ValueError("The control was not restored or ignored contours affected it")
    return data


def sample_pixels(panel, visible):
    rgb = np.asarray(panel, dtype=np.int16)
    centres = {}
    gradients = []
    for site in visible:
        x, y = site["x"], site["y"]
        patch = rgb[y - 2 : y + 3, x - 2 : x + 3]
        centres[site["atom"]] = np.median(patch, axis=(0, 1)).astype(int).tolist()
        gradients.append(sum(np.abs(np.diff(patch, axis=axis)).mean() for axis in (0, 1)) / 2)

    def difference(a, b):
        return max(abs(x - y) for x, y in zip(centres[a], centres[b], strict=True))

    return {
        "same_distance_rgb_max": difference(768, 2680),
        "nearby_distances_rgb_max": difference(768, 701),
        "mean_patch_variation": float(np.mean(gradients)),
        "centres": centres,
    }


def _check_replay(recorded, recovered):
    # The two UI summaries gained fields after the original 1TCD run.
    # Upgrade only that exact input, keeping native receipts tied to its bytes.
    if sha256(recorded).hexdigest() == DECEMBER_20_SCENE_SHA256:
        scene = json.loads(recorded)
        for message in scene["messages"]:
            if message["op"] == "set_whole_summary":
                message["has_atom_colors"] = False
            elif message["op"] == "set_interaction_summaries":
                message["system_revision"] = 1
        recorded = canonical(scene)
    if recorded != canonical(recovered):
        raise ValueError("The replay input differs from the recovered scene")


def review(data, fixture_path, run, output, *, repeat=None):
    source, scalar, bundle = inputs(data)
    _check_replay(fixture_path.read_bytes(), fixture(data))
    original = verify(source, scalar / "ordinary.png", bundle)
    reference = json.loads((scalar / "primary.json").read_text())["records"][0]
    run_data = checked_run(run, fixture_path, reference)
    if repeat is not None:
        other = checked_run(repeat, fixture_path, reference)
        if other["renderer"] != run_data["renderer"] or other["browser"] != run_data["browser"]:
            raise ValueError("The runs used different renderers")
        for before, after in zip(run_data["records"], other["records"], strict=True):
            if any(before[k] != after[k] for k in ("hash", "sites", "illustration", "before", "actual")):
                raise ValueError(f"Independent native replay diverged in {before['stage']}")
    visible = [s for s in reference["sites"] if s["hits"] == [s["atom"]] * 5]
    sheet_path = bundle / f"{STEM}.png"
    with Image.open(sheet_path) as im:
        sheet = im.convert("RGB")
    x, y, width, height = original["observation"]["molecule"]
    metrics = {}
    preview = Image.new("RGB", (820, 1160), "#e9eef1")
    labels = ImageDraw.Draw(preview)
    font = ImageFont.load_default(size=17)
    treatments = [name for name in TREATMENTS if name not in {"ignored", "restored"}]
    labels.text(
        (20, 12), "TcTIM (1TCD) | Viridis 4 to 8 angstroms | Full sheets include the plot", "#183144", font=font
    )
    for index, background in enumerate(BACKGROUNDS):
        labels.text((20 + 400 * index, 40), background.capitalize(), "#183144", font=font)
    output.mkdir()
    for index, name in enumerate(treatments):
        with Image.open(run / f"{name}.png") as im:
            rgba = im.convert("RGBA")
        if rgba.size != (width, height) or rgba.getchannel("A").getextrema() != (0, 255):
            raise ValueError(f"Expected a transparent print layer in {name}")
        metrics[name] = {}
        for column, (background, colour) in enumerate(BACKGROUNDS.items()):
            panel = Image.alpha_composite(Image.new("RGBA", rgba.size, colour), rgba).convert("RGB")
            for chip in reference["swatches"]:
                if bytes(panel.getpixel((chip["x"], chip["y"]))) != chip["color"].to_bytes(3, "big"):
                    raise ValueError(f"Changed quantitative key in {name} on {background}")
            metrics[name][background] = sample_pixels(panel, visible)
            composed = sheet.copy()
            composed.paste(panel, (x, y))
            composed.save(output / f"{name}-{background}.png", dpi=(300, 300))
            thumbnail = panel.resize((226, 169), Image.Resampling.LANCZOS)
            px, py = 20 + 400 * column, 65 + index * 180
            preview.paste(thumbnail, (px, py))
            labels.text((px + 239, py + 73), name.replace("-", " "), "#183144", font=font)
    preview.save(output / "preview.png")
    write_json(
        output / "summary.json",
        dict(
            molecular_panel=[x, y, width, height],
            original_sheet=digest(sheet_path),
            source_observation=digest(scalar / "observation.json"),
            visible_sites=[s["atom"] for s in visible],
            fixture=digest(fixture_path),
            independent_replay=repeat is not None,
            metrics=metrics,
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("data", type=Path)
    prepare.add_argument("fixture", type=Path)
    compare = commands.add_parser("review")
    for path in ("data", "fixture", "run", "output"):
        compare.add_argument(path, type=Path)
    compare.add_argument("--repeat", type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        with args.fixture.open("xb") as handle:
            handle.write(canonical(fixture(args.data)))
    else:
        review(args.data, args.fixture, args.run, args.output, repeat=args.repeat)
