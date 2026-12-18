"""A separate, fixed-range colour treatment of the frozen TcTIM interface."""

import runpy
from hashlib import sha256

import numpy as np
from devtools.benchmarks.rendering_181l import canonical, digest, write_json
from devtools.benchmarks.rendering_181l_review import TCTIM_RECIPE

SOURCE = "088098923a86d718d3067cab633c95144c9f6459d69e4b3e987f0341ad3548c4"
LIMITS = [4.0, 8.0]
TICKS = [4.0 + i / 2 for i in range(9)]


def _identity(view):
    messages = view._build_export_messages()
    payload = next(m["payload"] for m in messages if m["op"] == "load_molsys_payload")
    xyz = np.asarray(payload["structures"][0]["coordinates"], dtype="<f8")
    if (
        xyz.shape != (3983, 3)
        or sha256(xyz.tobytes()).hexdigest() != "c430d05f242fe396dd345fa05b86314b43ed84f98e9828837b740278b7f195dd"
        or sha256(canonical(payload["atoms"])).hexdigest()
        != "aa74d208bacbb4da1461ae3d62fc1ffeb1710f48ae03fdf2c8b77048584dc630"
    ):
        raise ValueError("Unexpected TcTIM atom or coordinate identity")
    return messages


def _minimum_distances(analysis):
    """Read measured contacts, retaining the opposite participant of each minimum."""
    data = analysis.query(structure_indices=[0]).to_dict()
    nearest = {}
    for relation, value in zip(data["relation_indices"], data["measurements"]["distance"], strict=True):
        a, b = analysis.relation(int(relation))["participants"]
        (i,), (j,) = a["atom_indices"], b["atom_indices"]
        for index, partner in ((i, j), (j, i)):
            candidate = (float(value), int(partner))
            if index not in nearest or candidate < nearest[index]:
                nearest[int(index)] = candidate
    if len(nearest) != 68 or any(not LIMITS[0] <= distance <= LIMITS[1] for distance, _ in nearest.values()):
        raise ValueError("Unexpected TcTIM interface coverage or out-of-range distance")
    return nearest


def _mapping(view, report, palette, *, apply):
    from molsysviewer import pyunitwizard as puw

    def colour(distance):
        lo, hi = LIMITS
        return palette[round((distance - lo) / (hi - lo) * (len(palette) - 1))]

    nearest = _minimum_distances(view.interactions.get_analysis(report["analysis_name"]))
    rows = []
    for chain in ("A", "B"):
        region = view.regions[f"interface-{chain}"]
        if len(region.atom_indices) != 34 or not region.visible or region.representation != "spacefill":
            raise ValueError("Unexpected interface selection")
        for atom in region.atom_indices:
            distance, partner = nearest[int(atom)]
            rows.append(dict(atom=int(atom), chain=chain, distance=distance, partner=partner, color=colour(distance)))
        if apply:
            region.set_color_by_values(
                puw.quantity([nearest[int(atom)][0] for atom in region.atom_indices], "angstrom"),
                value_range=puw.quantity(LIMITS, "angstrom"),
                palette=palette,
                replace=True,
            )
    legend = [(f"{value:.1f} Å", colour(value)) for value in TICKS]
    if apply:
        view.scene.set_legend(legend, position="top-left")
    state = view.export_state()
    expected = {f"interface-{c}": {str(r["atom"]): r["color"] for r in rows if r["chain"] == c} for c in "AB"}
    if {region["tag"]: region["color_layer"] for region in state["regions"]} != expected:
        raise ValueError("The reopened colour assignment differs from the measured distances")
    if state["legend"] != {"items": [dict(label=k, color=v) for k, v in legend], "position": "top-left"}:
        raise ValueError("The saved distance key differs from the palette")
    return {"rows": rows, "legend": state["legend"]["items"], "camera": state["view"]["camera"]}


def describe(source, session, *, create=False):
    """Check the saved measurements independently, then verify the derived MSV."""
    from molsysviewer.colors import colors

    import molsysviewer as msv

    if digest(source) != SOURCE:
        raise ValueError("Unexpected TcTIM source")
    if create and session.exists():
        raise FileExistsError(session)
    api = runpy.run_path(str(TCTIM_RECIPE))
    palette = colors.get_palette("viridis").colors
    with msv.load_session(source) as view:
        _identity(view)
        report = api["scientific_record"](view, "interface")
        error = api["recalculate"](view, report)
        if report["n_contacts"] != 103 or report["source_id"] != "PDB:1TCD" or report["frame"] != 0:
            raise ValueError("Unexpected contact observation")
        original = view.export_state()
        expected = _mapping(view, report, palette, apply=True)
        if create:
            view.save_session(session)
    with msv.load_session(session) as reopened:
        observed = api["scientific_record"](reopened, "interface")
        if observed != report or _mapping(reopened, observed, palette, apply=False) != expected:
            raise ValueError("Scalar colours or scientific observation changed on replay")
        state = reopened.export_state()
        # Each set_color_by_values advances the region's draw order once.
        state.pop("legend")
        for before, after in zip(original["regions"], state["regions"], strict=True):
            original["order_high_water_mark"] += 1
            before["order"] = original["order_high_water_mark"]
            after["color_layer"] = before["color_layer"]
        if state != original:
            raise ValueError("Unexpected changes beyond the interface colours and key")
        messages = _identity(reopened)
    return {
        **expected,
        "source": SOURCE,
        "session": digest(session),
        "report": report,
        "max_error": error,
        "palette": palette,
        "range": LIMITS,
        "unit": "angstrom",
        "measure": "minimum opposing-chain Cα distance",
    }, messages


def prepare(source, directory):
    """Write the scientific record and a disposable projection from the reopened session."""
    directory.mkdir()
    record, messages = describe(source, directory / "distances.msv", create=True)
    write_json(directory / "observation.json", record)
    (directory / "scene.json").write_bytes(canonical({**record, "messages": messages}))
