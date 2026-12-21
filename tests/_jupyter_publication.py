"""Installed publication receiving with frozen 181L and TcTIM figures."""

import argparse
import json
import os
import subprocess
from hashlib import file_digest, sha256
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile


def wheel_receipt(wheel, prefix, revision):
    import molsysmt

    import molsysviewer as msv

    def digest(path):
        with path.open("rb") as stream:
            return file_digest(stream, "sha256").hexdigest()

    directory = Path(msv.__file__).resolve().parent
    if directory != prefix.resolve() / "molsysviewer":
        raise ValueError("The receiving interpreter did not import the requested installed wheel.")
    profiles = (
        "__init__.py",
        "viewer.js",
        "figures.py",
        "_private/publication.py",
        "viewer/panel_actions/publication.py",
    )
    with ZipFile(wheel) as archive:
        members = {path: sha256(archive.read("molsysviewer/" + path)).hexdigest() for path in profiles}
    if any(digest(directory / path) != expected for path, expected in members.items()):
        raise ValueError("The installed publication modules differ from the wheel.")
    provider = Path(molsysmt.__file__).resolve()
    native = Path(import_module("molsysmt._rust").__file__).resolve()
    git = subprocess.run(["git", "-C", str(provider.parent), "rev-parse", "HEAD"], capture_output=True, text=True)
    return {
        "version": msv.__version__,
        "git": revision,
        "wheel": wheel.name,
        "wheel_sha256": digest(wheel),
        "installed_package": str(directory),
        "installed_sha256": members,
        "provider_version": molsysmt.__version__,
        "provider_git": git.stdout.strip() if git.returncode == 0 else None,
        "provider_native_sha256": digest(native),
        "provider_python_sha256": digest(provider),
    }


def notebook_cells(output, expected):
    data = (Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"]) / "qualification/pre-1.0").resolve(strict=True)
    installed = Path(os.environ["MOLSYSVIEWER_PUBLICATION_WHEEL_RECEIPT"]).resolve(strict=True)
    return [
        f"""
import hashlib, importlib, json
from pathlib import Path
import molsysviewer as msv
import numpy as np
import molsysmt as msm
from PIL import Image

out = Path({str(output)!r})
data = Path({str(data)!r})
receipt = json.loads(Path({str(installed)!r}).read_bytes())
def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()
def check_origins():
    expected = {expected!r}
    actual = {{name: Path(importlib.import_module(name).__file__).resolve() for name in expected}}
    assert all(actual[name] == Path(expected[name]).resolve() for name in expected), actual
    assert actual['molsysviewer'].parent == Path(receipt['installed_package']), 'Wheel origin changed'
    assert msv.__version__ == receipt['version'], 'Wheel version changed'
    for file, sha in receipt['installed_sha256'].items():
        assert digest(actual['molsysviewer'].parent / file) == sha, file
    assert digest(actual['molsysmt._rust']) == receipt['provider_native_sha256'], 'Provider native bytes changed'
    assert digest(actual['molsysmt']) == receipt['provider_python_sha256'], 'Provider Python bytes changed'
    return {{name: {{'path': str(path), 'sha256': digest(path)}} for name, path in actual.items()}}

reference = data / '2026-12-21-publication-api/studio'
published = json.loads((reference / 'independent-receiver.json').read_bytes())
wall = data / '2026-12-21-rendering-followup/181L-proof'
tc = data / '2026-12-18-tctim-plot-egl/full/bundle'
inputs = {{
    '181L-film.png': wall / 'cycles.png', '181L-overlay.png': wall / 'overlay.png',
    'TcTIM-film.png': data / '2026-12-20-tctim-illustration-egl/primary/images/baseline.png',
    'TcTIM-plot.svg': data / '2026-12-20-tctim-blender/packet/plot.svg',
}}
assert all(digest(path) == published['input_sha256'][name] for name, path in inputs.items()), 'Composition inputs changed'
(out / 'publication-inputs.json').write_text(json.dumps({{name: str(path) for name, path in inputs.items()}}))
origins = check_origins()
wall_bundle = msv.read_figure_evidence(wall / '181L-approved.png')
tc_bundle = msv.read_figure_evidence(tc / 'TcTIM-interface.png')

def open_view(session):
    view = msv.load_session(session)
    view.set_dimensions(width='100%', height='620px')
    view.set_panel_mode(panel='navigate', expanded=True)
    return view

def wall_identity(view):
    state = view.export_state()
    return {{'anchors': [{{'tag': item['tag'], 'anchor': item['anchor']}} for item in state['annotations']],
            'sections': state['sections'], 'frame': state['view']['structure_index']}}

def tc_identity(view):
    state = view.export_state()
    frame = state['view']['structure_index']
    result = view.interactions.get_analysis('ca-contacts')
    query = result.query(structure_indices=[frame]).to_dict()
    coordinates = msm.pyunitwizard.get_value(msm.get(view.molsys, element='atom', coordinates=True),
                                             to_unit='angstrom')[frame]
    rows = []
    minima = {{}}
    for index, distance in zip(query['relation_indices'], query['measurements']['distance'], strict=True):
        left, right = result.relation(int(index))['participants']
        a, b = (entry['atom_indices'][0] for entry in (left, right))
        assert np.isclose(np.linalg.norm(coordinates[a] - coordinates[b]), distance, atol=2e-5, rtol=0)
        rows.append([int(a), int(b), float(distance)])
        for atom, partner in ((a,b),(b,a)):
            minima[atom] = min(minima.get(atom, (float('inf'), -1)), (float(distance), int(partner)))
    assert len(rows) == 103
    sites = tc_bundle['observation']['scalar']['rows']
    assert len(minima) == len(sites) == 68
    for site in sites:
        distance, partner = minima[site['atom']]
        assert partner == site['partner'] and abs(distance - site['distance']) < 2e-5
    return {{'frame': frame, 'rows': rows, 'matched_scalar_sites': len(sites)}}

wview = open_view(wall / '181L-approved.msv')
wall_baseline = wall_identity(wview)
assert wall_baseline['frame'] == 0 and len(wall_baseline['anchors']) == 3, wall_baseline
assert wall_baseline['anchors'] == [{{'tag': note['tag'], 'anchor': note['anchor']}}
                                 for note in wall_bundle['observation']['annotations']], (
                                     'Reopened 181L anchors differ from the approved figure', wall_baseline['anchors'])
wview
""",
        """
assert wall_identity(wview) == wall_baseline
tview = open_view(tc / 'TcTIM-interface.msv')
tc_baseline = tc_identity(tview)
assert tc_baseline['frame'] == 0
tview
""",
        """
assert wall_identity(wview) == wall_baseline and tc_identity(tview) == tc_baseline
observed = {}
for name in ('181L-dark.png','TcTIM-stacked.png','TcTIM-stacked.pdf','TcTIM-stacked.json'):
    file = out / name
    assert digest(file) == published['output_sha256'][name], name
    observed[name] = digest(file)
recipe = json.loads((out / 'TcTIM-stacked.json').read_bytes())
with Image.open(out / '181L-dark.png') as png:
    assert png.size == (2102, 1608) and abs(png.info['dpi'][0] - 300) < 0.01
wview.close()
tview.close()
with msv.load_session(wall / '181L-approved.msv') as reopened:
    assert wall_identity(reopened) == wall_baseline
with msv.load_session(tc / 'TcTIM-interface.msv') as restored:
    assert tc_identity(restored) == tc_baseline and check_origins() == origins
    proof = msv.PublicationSpec(**recipe['recipe']).compose(inputs['TcTIM-film.png'], plot=inputs['TcTIM-plot.svg'])
    assert proof.info() == recipe
    pdf = proof.render('pdf')
    assert pdf == (out / 'TcTIM-stacked.pdf').read_bytes()
    assert proof.render() == (out / 'TcTIM-stacked.png').read_bytes()
    (out / 'TcTIM-reopened.pdf').write_bytes(pdf)
(out / 'publication-kernel.json').write_text(json.dumps({
    'wheel': receipt, 'imports': origins, 'downloads': observed, 'scenes': {
        '181L': wall_baseline, 'TcTIM': tc_baseline},
    'restored_pdf_sha256': digest(out / 'TcTIM-reopened.pdf'),
    'evidence': {'181L': wall_bundle['session_sha256'], 'TcTIM': tc_bundle['session_sha256']},
}, indent=2) + '\\n')
restored = open_view(tc / 'TcTIM-interface.msv')
print('PUBLICATION RECOVERED')
restored
""",
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify the wheel and record the receiving interpreter's inputs.")
    parser.add_argument("wheel", type=Path)
    parser.add_argument("prefix", type=Path)
    parser.add_argument("revision")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(wheel_receipt(args.wheel, args.prefix, args.revision), indent=2) + "\n")
