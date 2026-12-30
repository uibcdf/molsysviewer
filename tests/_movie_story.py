"""Explicit prepared-demo controls for the integrated Movie workflow.

This is a rendering/integration fixture, not a binding prediction. MolSysMT's
prepared lysozyme/HED example supplies the chemistry and coordinates. A relaxed
0.40 nm H--A cutoff intentionally supplies a candidate at 0.35 nm; the default
0.23 nm criterion yields no ligand/protein candidates. Neither is hidden.
Structures 1 and 2 are labeled synthetic controls, not a simulated trajectory.
"""

import base64
import hashlib
import json
import subprocess
import sys
import zipfile
from contextlib import contextmanager
from pathlib import Path

import molsysmt as msm
import numpy as np
from molsysviewer._pyunitwizard import puw
from molsysviewer.interactions import _analysis_signature

import molsysviewer as msv

ANALYSIS = "story-buch-candidates"
DEFAULT_ANALYSIS = "story-buch-default"
TIMES = [0, 500, 1000, 1500, 2000, 2500]


def make_story_view():
    source = msm.systems["T4 lysozyme L99A"]["t4_lysozyme_L99A.h5msm"]
    prepared = msm.convert(source)
    selection = "molecule_type=='protein' or group_name=='HED'"
    source_atoms = msm.select(prepared, selection=selection)
    molsys = msm.extract(prepared, selection=selection, structure_indices=[0, 0, 0])
    ligand = list(msm.select(molsys, selection="group_name=='HED'"))
    protein = list(msm.select(molsys, selection="molecule_type=='protein'"))
    pocket = list(msm.select(molsys, selection="molecule_type=='protein' and group_id in ['68','72','93']"))
    assert ligand and protein and pocket
    # Explicit test input: move only HED by 10 nm before calculating anything.
    moved = msm.get(molsys, selection=ligand, structure_indices=[1], coordinates=True)
    msm.set(
        molsys,
        selection=ligand,
        structure_indices=[1],
        coordinates=puw.quantity(puw.get_value(moved, to_unit="nm") + [10, 0, 0], "nm"),
    )
    view = msv.new_view(molsys)
    try:
        default = view.interactions.hbonds.get_buch_hbonds(
            name=DEFAULT_ANALYSIS,
            selection=ligand,
            selection_2=protein,
            structure_indices=[0, 1],
            pbc=False,
        )
        assert default.n_interactions == 0
        result = view.interactions.hbonds.get_buch_hbonds(
            name=ANALYSIS,
            selection=ligand,
            selection_2=protein,
            structure_indices=[0, 1],
            distance_threshold="0.40 nm",
            pbc=False,
        )
        assert result.n_interactions > 0
        assert result.evaluated_structure_indices.tolist() == [0, 1]
        relation = result.relation(int(result.query(structure_indices=[0]).to_dict()["relation_indices"][0]))
        roles = {row["role"]: row["atom_indices"].tolist() for row in relation["participants"]}
        hydrogen, acceptor = roles["hydrogen"][0], roles["acceptor"][0]
        coordinates = puw.get_value(view.get_coordinates(), to_unit="angstrom")
        site = coordinates[0, ligand].mean(axis=0)
        distances = (
            puw.get_value(
                msm.structure.get_distances(
                    molsys,
                    selection=[hydrogen],
                    selection_2=[acceptor],
                    pbc=False,
                ),
                to_unit="nm",
            )
            .reshape(-1)
            .tolist()
        )
        assert 0.23 < distances[0] <= 0.40 and distances[1] > 5
        context = {
            "schema": "molsysviewer.movie_story_control@1",
            "source": {
                "system": "T4 lysozyme L99A",
                "file": Path(source).name,
                "sha256": hashlib.sha256(Path(source).read_bytes()).hexdigest(),
                "preparation": "supplied MolSysMT prepared example; no preparation run by Movie",
            },
            "source_atom_indices": [int(i) for i in source_atoms],
            "source_structure_indices": [0, 0, 0],
            "controls": ["supplied pose", "synthetic HED translation +10 nm along x", "supplied copy; not evaluated"],
            "calculation": {
                "method": result.method,
                "distance_threshold_nm": 0.4,
                "pbc": False,
                "interpretation": "relaxed geometric candidates; not a binding or hydrogen-bond-strength claim",
                "default_0_23_nm_ligand_protein_result": "empty",
            },
            "units": {"distance": "nm", "coordinates": "angstrom", "movie_time": "ms"},
            "ligand": ligand,
            "pocket": pocket,
            "hydrogen": hydrogen,
            "acceptor": acceptor,
            "distances_nm": distances,
        }
        view.whole.hide()
        view.regions.add(atom_indices=protein, tag="protein", representation="cartoon", color=0x537DA8)
        view.regions.add(atom_indices=pocket, tag="pocket", representation="ball-and-stick", color=0x36B7D4).hide()
        view.regions.add(atom_indices=ligand, tag="ligand", representation="ball-and-stick", color=0xF28E2B).hide()
        view.interactions.add(ANALYSIS, tag="contacts").hide()
        view.interactions["contacts"].set_color(0xD32F9D)
        view.interactions["contacts"].set_radius("0.035 nm")
        view.annotations.add("HED ligand", atom_indices=[ligand[0]], tag="ligand-label").hide()
        view.annotations.add(
            "181L prepared example",
            position=puw.quantity(site, "angstrom"),
            offset_mode="camera",
            offset=(0, 4, 18),
            tag="phase",
        )
        view.measurements.add_distance([hydrogen], [acceptor], tag="candidate-distance").hide()
        view.trajectory_plot.show(
            {"H-A distance": distances},
            tag="candidate-distance",
            x_label="Control structure index",
            y_label="H-A distance (nm)",
            title="Coordinate distance; coverage is separate",
            colors=[0x149A49],
            width=380,
            height=220,
            observations=[context],
        )
        view.scene.set_legend([("HED ligand", 0xF28E2B), ("Buch candidates: H-A <= 0.40 nm", 0xD32F9D)])
        view.scene.set_background(0xFFFFFF)
        view.scene.set_lighting(ambient=0.6, diffuse=0.6)
        centre = coordinates[0, protein].mean(axis=0)
        overview = {"position": (centre + [0, 0, 105]).tolist(), "target": centre.tolist(), "up": [0, 1, 0]}
        close = {"position": (site + [0, 0, 32]).tolist(), "target": site.tolist(), "up": [0, 1, 0]}
        final = {"position": (centre + [80, 20, 70]).tolist(), "target": centre.tolist(), "up": [0, 1, 0]}
        view.movie.set_baseline(3000, camera=overview)

        def track(tag, domain, prop, keys, target=None):
            view.movie.add_track(
                {
                    "tag": tag,
                    "target": {"domain": domain, **({"tag": target} if target else {})},
                    "property": prop,
                    "keys": [{"time_ms": at, "value": value} for at, value in keys],
                }
            )

        track("camera", "camera", "pose", [(500, close), (1000, close), (2500, final), (3000, final)])
        track("structures", "structure", "index", [(1500, 1), (2000, 2), (2500, 0)])
        track("pocket", "region", "visible", [(500, True)], "pocket")
        track("ligand", "region", "visible", [(1000, True)], "ligand")
        track("contacts", "interaction", "visible", [(1000, True)], "contacts")
        track("ligand-label", "annotation", "visible", [(1000, True)], "ligand-label")
        track("distance", "measurement", "visible", [(1000, True), (1500, False), (2500, True)], "candidate-distance")
        track("ligand-style", "region", "representation", [(1000, "ball-and-stick"), (2500, "spacefill")], "ligand")
        track("lighting", "scene", "lighting", [(1000, {"ambient": 0.7, "diffuse": 0.6})])
        track(
            "phase",
            "annotation",
            "text",
            [
                (1000, "Buch candidates: H-A <= 0.40 nm"),
                (1500, "Synthetic separation: evaluated empty"),
                (2000, "Supplied copy: not evaluated"),
                (2500, "Supplied pose restored"),
            ],
            "phase",
        )
        return view, context
    except BaseException:
        view.close()
        raise


def read_movie_video(path):
    import imageio_ffmpeg

    reader = imageio_ffmpeg.read_frames(str(path), input_params=["-threads", "1"], output_params=["-threads", "1"])
    try:
        metadata = next(reader)
        width, height = metadata["size"]
        frames = [np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 3) for raw in reader]
    finally:
        reader.close()
    result = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-threads", "1", "-i", str(path), "-f", "ffmetadata", "-"],
        capture_output=True,
        check=True,
        timeout=10,
    )
    line = next(line for line in result.stdout.decode().splitlines() if line.lower().startswith("comment="))
    value = line.split("=", 1)[1]
    decoded = []
    escaped = False
    for char in value:
        if not escaped and char == "\\":
            escaped = True
        else:
            decoded.append(char)
            escaped = False
    return metadata, frames, json.loads("".join(decoded))


@contextmanager
def receive_movie_story(view, context, work, identity, *, evidence=None):
    """Check the same scientific state and real media on either widget transport."""
    import imageio.v2 as imageio

    references = []
    scientific = view.interactions.get_analysis(ANALYSIS)
    scientific_hash = _analysis_signature(scientific)
    all_science = {
        name: (analysis, _analysis_signature(analysis)) for name, analysis in view.molsys.interactions.items()
    }
    coordinates = puw.get_value(view.get_coordinates(), to_unit="nm").copy()
    scientific_calls = []
    previous = sys.getprofile()

    def profile(frame, event, argument):
        if previous:
            previous(frame, event, argument)
        if event == "call" and frame.f_code.co_name in {
            "get_buch_hbonds",
            "add_missing_hydrogens",
            "reconcile_protonation",
        }:
            if frame.f_globals.get("__name__", "").startswith("molsysmt."):
                scientific_calls.append(frame.f_code.co_name)

    def unchanged():
        assert view.interactions.get_analysis(ANALYSIS) is scientific
        assert _analysis_signature(scientific) == scientific_hash
        assert set(view.molsys.interactions) == set(all_science)
        assert all(
            view.molsys.interactions[name] is analysis and _analysis_signature(analysis) == signature
            for name, (analysis, signature) in all_science.items()
        )
        np.testing.assert_array_equal(puw.get_value(view.get_coordinates(), to_unit="nm"), coordinates)
        assert scientific_calls == [], scientific_calls

    def expected(at):
        sample = view.movie.evaluate(at)
        projected = view.interactions._frame(view.interactions["contacts"], sample["structure_index"])
        return {
            "sample": sample,
            "interaction": {key: projected[key] for key in ("status", "n_observations", "links")},
            "measurement_nm": context["distances_nm"][sample["structure_index"]],
        }

    identity = {
        **identity,
        "analysis_signature": scientific_hash,
        "analysis_signatures": {name: signature for name, (_, signature) in all_science.items()},
    }
    if evidence:
        (evidence / ("restored-origin.json" if identity["restored"] else "producer-origin.json")).write_text(
            json.dumps(identity, indent=2)
        )

    async def operation(event):
        nonlocal references
        action = event["action"]
        if action == "metadata":
            result = {
                "ok": True,
                "context": context,
                "expected": {str(at): expected(at) for at in [*TIMES, 3000]},
                **({"samples": [expected(at) for at in event["sample_times"]]} if "sample_times" in event else {}),
                "recipe": view.movie.to_dict(),
                "frame": view.player.index,
                "origin": identity,
            }
        elif action == "pause":
            import asyncio

            task = asyncio.create_task(view.movie.play_async(loop=True, timeout=30))
            try:
                async with asyncio.timeout(30):
                    while not task.done() and (view.movie._playback is None or view.movie._playback.last is None):
                        await asyncio.sleep(0.01)
                sample = await view.movie.pause_async()
                assert sample == await task
                result = {"ok": True, "sample": sample, "pending": len(view._frontend_requests._pending)}
            finally:
                if not task.done():
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
        elif action == "references":
            references = [imageio.imread(base64.b64decode(uri.split(",", 1)[1]))[:, :, :3] for uri in event["images"]]
            assert len(references) == 6
            result = {"ok": True}
        elif action == "seek":
            sample = await view.movie.seek_async(event["time_ms"], timeout=30)
            result = {"ok": True, "sample": sample}
        elif action == "play":
            sample = await view.movie.play_async(start_time_ms=0, timeout=30)
            result = {"ok": True, "sample": sample}
        elif action == "save":
            await view.save_session_async(work / "story.msv", timeout=30)
            with msv.load_session(work / "story.msv") as restored:
                assert restored.movie.to_dict() == view.movie.to_dict()
                assert _analysis_signature(restored.interactions.get_analysis(ANALYSIS)) == scientific_hash
                np.testing.assert_array_equal(puw.get_value(restored.get_coordinates(), to_unit="nm"), coordinates)
            result = {"ok": True, "frame": view.player.index, "recipe": view.movie.to_dict()}
        elif action == "export":
            path = work / ("story" + event["suffix"])
            answer = await view.movie.export_async(
                path, fps=2, width_px=1280, height_px=720, sample_level=0, timeout=30
            )
            assert answer["manifest"]["recipe"] == view.movie.to_dict()
            if event["suffix"] == ".html":
                result = {"ok": True, "manifest": answer["manifest"]}
            else:
                if event["suffix"] == ".zip":
                    with zipfile.ZipFile(path) as archive:
                        manifest = json.loads(archive.read("manifest.json"))
                        images = [imageio.imread(archive.read(f"frames/{i:08d}.png"))[:, :, :3] for i in range(6)]
                else:
                    metadata, images, manifest = read_movie_video(path)
                    assert metadata["size"] == (1280, 720) and metadata["fps"] == 2
                    assert abs(metadata["duration"] - 3) < 0.01
                assert manifest == answer["manifest"] and len(images) == len(references) == 6
                errors = [
                    float(np.abs(actual.astype(float) - reference.astype(float)).mean())
                    for actual, reference in zip(images, references, strict=True)
                ]
                assert max(errors) < (0.5 if event["suffix"] == ".zip" else 6), errors
                assert manifest["composition"]["source_context"]["plots"][0]["series"][0]["observation"] == context
                result = {"ok": True, "manifest": manifest, "reference_mean_rgb_errors": errors}
                if evidence:
                    for index in (0, 2, 4, 5):
                        imageio.imwrite(evidence / f"decoded-{index}{event['suffix']}.png", images[index], format="png")
            if evidence:
                (evidence / path.name).write_bytes(path.read_bytes())
        else:
            raise ValueError(action)
        unchanged()
        result["scientific_unchanged"] = True
        result["scientific_calls_during_playback"] = list(scientific_calls)
        return result

    sys.setprofile(profile)
    try:
        yield operation
    finally:
        sys.setprofile(previous)
