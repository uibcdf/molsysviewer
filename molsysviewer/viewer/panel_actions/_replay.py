"""Render Studio recipes from accepted data. Only fixed templates supply Python syntax."""

import hashlib
import json
import platform

from ..._private.python_snippets import python_call, python_data, python_state_fragment


def source_maps(records):
    """Keep the two ordered run maps without load paths, labels or per-session IDs."""
    return [
        {
            axis: {key: record[axis][key] for key in ("encoding", "runs", "status") if key in record[axis]}
            for axis in ("atom_map", "structure_map")
        }
        for record in records
    ]


def replay_header(view, *, units, **details):
    from molsysmt import __version__ as msm_version

    from ... import __version__
    from ...widget import MolSysViewerWidget

    sources = view._export_source_state()
    if not sources:
        raise ValueError("Load a molecular system with source correspondence before copying this recipe.")
    state = view.chemical_state_index
    replay = python_data(
        {
            "binding": sources["binding"],
            "maps": source_maps(sources["records"]),
            "chemical_state": None if state is None else int(state),
            "software": {
                "python": platform.python_version(),
                "molsysviewer": __version__,
                "molsysmt": msm_version,
                "runtime_sha256": MolSysViewerWidget._viewer_js_digest,
            },
            "units": units,
            **details,
        }
    )
    return (
        "# Prepare view with the same molecular input and index order.\n"
        f"replay = {replay!r}\n"
        "scene = view.export_state()\n"
        "sources = scene.get('sources', {})\n"
        "maps = [{axis: record[axis] for axis in ('atom_map', 'structure_map')}\n"
        "        for record in sources.get('records', [])]\n"
        "if (sources.get('binding') != replay['binding'] or maps != replay['maps']\n"
        "        or view.chemical_state_index != replay['chemical_state']):\n"
        "    raise ValueError('Load the matching molecular input, source maps and chemical state.')\n"
    )


def copy_interaction_filter_python(view, content):
    tag = content.get("tag")
    record = next((row for row in view.interactions.records() if row["tag"] == tag), None)
    check_revision = "request_id" in content or "query_revision" in content
    if not record or record["broken"] or (check_revision and content.get("query_revision") != record["query_revision"]):
        raise ValueError("The saved filter changed or is unavailable. Refresh the set before copying.")
    result = view.interactions.get_analysis(record["analysis_name"])
    header = replay_header(
        view,
        units={"measures": dict(result.measure_units), "radius": "nm"},
        analysis={"name": record["analysis_name"], "method": result.method, "software": dict(result.software)},
    )
    # Native import verifies the full analysis signature before creating a set.
    # The destination owns its layers and add-on associations.
    record.pop("owner", None)
    record.pop("layer_hidden", None)
    return (
        header
        + "# Load the named analysis first. Import checks its revision before adding the set.\n"
        + python_state_fragment(interaction_state_version=2, interactions=[record])
    )


def _movie_plan(data):
    # Reuse the prepared scene. A complete Movie document may include paths,
    # credentials, measured series and private add-on data in its baseline.
    baseline = data["baseline"]
    scene = baseline.pop("scene")
    scene.pop("sources", None)
    navigation = {key: scene.pop(key) for key in ("view", "environment") if key in scene}
    digest = hashlib.sha256(json.dumps(scene, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return (
        "import hashlib, json\n"
        "base = {k: v for k, v in scene.items() if k not in ('sources', 'view', 'environment')}\n"
        f"if hashlib.sha256(json.dumps(base, sort_keys=True, allow_nan=False).encode()).hexdigest() != {digest!r}:\n"
        "    raise ValueError('Prepare the same Movie baseline scene before copying the timeline.')\n"
        f"movie = {data!r}\n"
        f"movie['baseline']['scene'] = dict(base, sources=sources, **{navigation!r})\n"
        "view.movie.from_dict(movie)\n"
        "try:\n"
        "    view.movie.validate()\n"
        "except Exception:\n"
        "    view.movie.clear()\n"
        "    raise"
    )


def copy_movie_python(view, content):
    from .._movie_timeline import MOVIE_TIMELINE_VERSION

    if "request_id" in content or "revision" in content:
        view.movie._studio_owner()._editable(content)
    data = python_data(view.movie.to_dict())
    if data["molsysmovie_version"] == MOVIE_TIMELINE_VERSION:
        view.movie.validate()
        plan = _movie_plan(data)
    else:
        if not data["keyframes"]:
            raise ValueError("Create a Movie before copying the timeline.")
        if any(key.get("layer_visibility") for key in data["keyframes"]):
            raise ValueError("Review the legacy visibility targets in Python before copying this Movie.")
        if any(key.get("structure_index", 0) >= view.player.n_structures for key in data["keyframes"]):
            raise ValueError("A legacy Movie key is outside the loaded trajectory.")
        plan = python_call("view.movie.from_dict", (data,))
    return (
        replay_header(view, units={"time": "ms", "camera_length": "angstrom"})
        + "if view.movie.to_dict().get('keyframes') != []:\n"
        "    raise ValueError('Use a view with an empty Movie timeline.')\n" + plan
    )
