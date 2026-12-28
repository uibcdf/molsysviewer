"""Compare stored interchain contacts on two explicitly related group axes."""

from __future__ import annotations

import csv
import io
import json
import math
from contextlib import ExitStack
from pathlib import Path

import molsysmt as msm

from ..interactions import _atom_group_indices, _to_plain

_MAX_OCCURRENCES = 50_000
_MAX_CELLS = 100_000
_MAX_BYTES = 64 * 1024 * 1024


def _check_size(cells):
    if cells > _MAX_CELLS:
        raise ValueError("Narrow the comparison to at most 100,000 pair and structure combinations.")


def _groups(molsys, indices):
    ordered = sorted(indices)
    if not ordered:
        return {}
    data = msm.get(
        molsys,
        element="group",
        selection=ordered,
        output_type="dictionary",
        chain_index=True,
        chain_id=True,
        group_id=True,
        group_name=True,
        skip_digestion=True,
    )
    return {
        group: {key: values[i] if values is not None else None for key, values in data.items()}
        for i, group in enumerate(ordered)
    }


def _observations(query, pairs):
    """Join the provider's sparse pair membership to its public occurrence pages."""
    membership = {index: key for key, row in pairs.items() for index in row["relation_indices"]}
    observations = {}
    offset = 0
    while offset < query.n_interactions and membership:
        page = query.to_page(offset=offset, limit=200, max_participant_atoms=16384)
        for i, occurrence in enumerate(page["occurrence_indices"]):
            relation = int(page["relation_indices"][i])
            if relation not in membership:
                continue
            frame = int(page["structure_indices"][i])
            key = membership[relation]
            images = None
            if page["image_vectors"] is not None:
                start, stop = page["image_offsets"][i : i + 2]
                images = page["image_vectors"][start:stop]
            observations.setdefault((key, frame), []).append(
                {
                    "occurrence_index": int(occurrence),
                    "relation_index": relation,
                    "evidence": page["evidence"][i],
                    "image_vectors": images,
                    "measurements": {
                        name: float(values[i]) if math.isfinite(values[i]) else None
                        for name, values in page["measurements"].items()
                    },
                }
            )
        offset += len(page["occurrence_indices"])
        if not len(page["occurrence_indices"]):
            raise ValueError("The stored interaction page ended before its declared size.")
    return observations


def _side(obj, mapped, weights):
    obj._assert_current()
    view = obj._view
    if view.closed or view._opening is not None:
        raise ValueError("Interface comparison requires two available systems.")
    manager = view.interactions
    record = next(item for item in manager.records() if item["tag"] == obj.tag)
    if record["broken"]:
        raise ValueError("Repair the interaction set before comparing interfaces.")
    source = manager.get_analysis(obj.analysis_name, skip_digestion=True)
    scope = record["filter"]
    query = manager.query(obj.analysis_name, **scope, skip_digestion=True)
    if not callable(getattr(query, "temporal_presence", None)) or not callable(getattr(query, "to_page", None)):
        raise ValueError("Comparing stored interfaces requires MolSysMT temporal_presence and to_page.")
    if query.n_interactions > _MAX_OCCURRENCES or source.n_structures > _MAX_CELLS:
        raise ValueError("Narrow the interaction filter or extract fewer structures before comparison.")
    groups = _atom_group_indices(view.molsys)
    if not mapped.issubset(set(groups)):
        raise ValueError("group_pairs must refer to loaded groups with atoms on each side.")
    sampled = manager._structures(scope["structure_indices"], view.molsys)
    page = query.temporal_presence(
        sampled, weights=weights, atom_group_indices=groups, limit=max(1, query.n_interactions)
    )
    if len(page["rows"]) != page["total"]:
        raise ValueError("Incomplete residue-pair overview.")
    labels = _groups(view.molsys, mapped | {group for row in page["rows"] for group in row["group_indices"]})
    pairs = {}
    for row in page["rows"]:
        key = tuple(row["group_indices"])
        chains = [labels[group]["chain_index"] for group in key]
        if any(chain is None or chain < 0 for chain in chains):
            raise ValueError("A contact lacks a loaded chain index.")
        if chains[0] != chains[1]:
            pairs[key] = row
    _check_size(len(pairs) * source.n_structures)
    included = dict(zip(page["structure_indices"], page["weights"], strict=True))
    evaluated = set(source.evaluated_structure_indices)
    frames = []
    for frame, original in enumerate(source.structure_source_indices):
        frames.append(
            {
                "frame": frame,
                "source_frame": int(original) if original >= 0 else None,
                "sampled": frame in included,
                "evaluated": frame in evaluated,
                "input_weight": 1.0 if weights is None else float(weights[frame]),
                "weight": included.get(frame),
            }
        )
    relations = {}
    observations = _observations(query, pairs)
    for row in pairs.values():
        for index in row["relation_indices"]:
            relation = source.relation(index)
            for participant in relation["participants"]:
                participant["source_atom_indices"] = source.atom_source_indices[participant["atom_indices"]]
            relations[str(index)] = relation
    metadata = {
        **{key: record[key] for key in ("tag", "analysis_name", "analysis_revision", "query_revision", "filter")},
        **{
            key: page[key]
            for key in (
                "method",
                "parameters",
                "source_id",
                "software",
                "measure_units",
                "evaluation_scope",
                "denominator",
                "n_unprojectable_occurrences",
            )
        },
        "source_n_atoms": source.source_n_atoms,
        "source_n_structures": source.source_n_structures,
        "n_intrachain_pairs": page["total"] - len(pairs),
        "n_sampled": len(included),
        "n_evaluated": len(page["evaluated_structure_indices"]),
        "coverage": frames,
        "relations": relations,
        "groups": {str(index): label for index, label in labels.items()},
    }
    return metadata, pairs, observations


def _pair(side, key):
    if key is None:
        return None
    metadata, pairs, observations = side
    chains = [metadata["groups"][str(group)]["chain_index"] for group in key]
    if any(chain is None or chain < 0 for chain in chains) or chains[0] == chains[1]:
        raise ValueError("group_pairs maps an interchain contact outside the other interface.")
    row = pairs.get(key)
    frames = []
    for sample in metadata["coverage"]:
        items = observations.get((key, sample["frame"]), [])
        if not sample["sampled"]:
            status = "excluded"
        elif not sample["evaluated"]:
            status = "unevaluated"
        else:
            status = "observed" if items else "evaluated-absent"
        frames.append(
            {
                "frame": sample["frame"],
                "status": status,
                "count": len(items) if sample["sampled"] and sample["evaluated"] else None,
                "observations": items,
            }
        )
    # An empty mapped pair is absent from the sparse overview. Its evaluated
    # denominator still belongs to the set. An unmapped pair never reaches here.
    return {
        "group_indices": list(key),
        "numerator": row["numerator"] if row else 0.0,
        "fraction": row["fraction"] if row else (0.0 if metadata["denominator"] else None),
        "n_present": row["n_present"] if row else 0,
        "frames": frames,
    }


def _mapped(key, mapping):
    if all(group in mapping for group in key):
        return tuple(sorted(mapping[group] for group in key))
    return None


def compare(primary, reference, group_pairs, weights, reference_weights):
    mapping = dict(group_pairs)
    inverse = {right: left for left, right in group_pairs}
    if not mapping or len(mapping) != len(group_pairs) or len(mapping) != len(inverse):
        raise ValueError("group_pairs requires a nonempty one-to-one correspondence.")
    left = _side(primary, set(mapping), weights)
    right = _side(reference, set(inverse), reference_weights)
    keys = [(key, _mapped(key, mapping)) for key in left[1]]
    keys.extend((other, key) for key in right[1] if (other := _mapped(key, inverse)) not in left[1])
    cells = sum(
        len(side[0]["coverage"])
        for pair in keys
        for side, key in zip((left, right), pair, strict=True)
        if key is not None
    )
    _check_size(cells)
    rows = []
    for first, second in keys:
        a = _pair(left, first)
        b = _pair(right, second)
        delta = None
        if a and b and a["fraction"] is not None and b["fraction"] is not None:
            delta = b["fraction"] - a["fraction"]
        rows.append({"primary": a, "reference": b, "reference_minus_primary": delta})
    return _to_plain(
        {
            "schema": "molsysviewer.interface-comparison@1",
            "group_pairs": group_pairs,
            "primary": left[0],
            "reference": right[0],
            "pairs": rows,
        }
    )


def _json(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def _records(report):
    """Keep all user strings inside JSON objects or arrays, including CSV cells."""
    for column, side in enumerate(("primary", "reference")):
        meta = report[side]
        mapping = {pair[column]: pair[1 - column] for pair in report["group_pairs"]}
        provenance = {
            key: meta[key]
            for key in (
                "analysis_name",
                "tag",
                "source_id",
                "source_n_atoms",
                "source_n_structures",
                "method",
                "parameters",
                "software",
            )
        }
        provenance["evaluation_mode"] = meta["evaluation_scope"]["mode"]
        common = {
            "schema": report["schema"],
            "side": side,
            "provenance": _json(provenance),
            "analysis_revision": meta["analysis_revision"],
            "query_revision": meta["query_revision"],
            "filter": _json(meta["filter"]),
            "measure_units": _json(meta["measure_units"]),
            "denominator": meta["denominator"],
            "n_sampled": meta["n_sampled"],
            "n_evaluated": meta["n_evaluated"],
            "n_unprojectable_occurrences": meta["n_unprojectable_occurrences"],
            "n_intrachain_pairs": meta["n_intrachain_pairs"],
        }
        entries = [(i, pair) for i, pair in enumerate(report["pairs"]) if pair[side] is not None]
        # An empty interface still has a sampled axis and a denominator.
        for index, entry in entries or [(None, None)]:
            pair = entry[side] if entry else None
            groups = pair["group_indices"] if pair else []
            mapped = _json([mapping.get(group) for group in groups])
            labels = _json([meta["groups"][str(group)] for group in groups])
            for sample in meta["coverage"]:
                point = pair["frames"][sample["frame"]] if pair else None
                items = point["observations"] if point else []
                relations = {str(row["relation_index"]) for row in items}
                yield {
                    **common,
                    "pair_index": index,
                    "group_indices": _json(groups),
                    "groups": labels,
                    "other_group_indices": mapped,
                    "n_present": pair["n_present"] if pair else None,
                    "numerator": pair["numerator"] if pair else None,
                    "fraction": pair["fraction"] if pair else None,
                    "reference_minus_primary": entry["reference_minus_primary"] if entry else None,
                    **sample,
                    "status": point["status"] if point else "coverage",
                    "count": point["count"] if point else None,
                    "observations": _json(items),
                    "relations": _json({key: meta["relations"][key] for key in relations}),
                }


def comparison_files(report, limit=_MAX_BYTES):
    """Serialize exactly the reviewed report, without running a second query."""
    document = _json(report) + "\n"
    size = len(document.encode("utf-8"))
    if size > limit:
        raise ValueError("Narrow the comparison before export. The report exceeds its byte limit.")
    stream = io.StringIO(newline="")
    writer = None
    for record in _records(report):
        if writer is None:
            writer = csv.DictWriter(stream, fieldnames=list(record))
            writer.writeheader()
        writer.writerow(record)
        if size + stream.tell() > limit:
            raise ValueError("Narrow the comparison before export. The table exceeds its byte limit.")
    table = stream.getvalue()
    if size + len(table.encode("utf-8")) > limit:
        raise ValueError("Narrow the comparison before export. The table exceeds its byte limit.")
    return {"comparison.json": document, "contacts.csv": table}


def write_comparison(report, directory):
    files = comparison_files(report)
    destination = Path(directory)
    with ExitStack() as rollback:
        destination.mkdir()
        rollback.callback(destination.rmdir)
        for name, text in files.items():
            path = destination / name
            with path.open("x", encoding="utf-8", newline="") as stream:
                rollback.callback(path.unlink, missing_ok=True)
                stream.write(text)
        rollback.pop_all()
