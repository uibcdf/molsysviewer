"""Bounded Studio projections. MolSysMT owns residue membership and presence."""

from math import isfinite

_PAGE = 12


def contact_rows(request, result, status, pairs, data, limited, *, single_pair):
    """Return a sorted occurrence page and the selected row's sparse matrix position."""
    frame = request["frame"]
    if limited:
        return {"frame": frame, "limit_reason": "Contact table exceeds the inspection budget. Narrow the set."}, None

    sort = request.get("sort", "occurrence_index")
    descending = request.get("descending", False)
    offset = request.get("offset", 0)
    anchor = request.get("anchor")
    if (
        sort not in ("occurrence_index", "group_indices", "interaction_type", "distance", "fraction")
        or type(descending) is not bool
        or type(offset) is not int
        or offset < 0
        or (anchor is not None and (type(anchor) is not int or anchor < 0))
    ):
        raise ValueError("Invalid contact order, page or occurrence.")

    rows = []
    positions = {}
    if data is not None:
        # A single relation can contribute many occurrences. The provider
        # decides which relations project to exactly two loaded groups.
        positions = {index: i for i, pair in enumerate(pairs) for index in pair["relation_indices"]}
        distances = data["measurements"].get("distance")
        for query_offset, occurrence in enumerate(data["occurrence_indices"]):
            relation = int(data["relation_indices"][query_offset])
            if relation not in positions:
                continue
            pair = pairs[positions[relation]]
            distance = float(distances[query_offset]) if distances is not None else None
            rows.append(
                {
                    "occurrence_index": int(occurrence),
                    "relation_index": relation,
                    "query_offset": query_offset,
                    "interaction_type": result.relation_types[relation],
                    "group_indices": pair["group_indices"],
                    "distance": distance if distance is not None and isfinite(distance) else None,
                    "fraction": pair["fraction"],
                }
            )
        if single_pair:
            status = "observed" if rows else "evaluated-absent"

    # Stable ties keep provider order. Missing measures stay last in both directions.
    defined = [row for row in rows if row[sort] is not None]
    defined.sort(key=lambda row: row[sort], reverse=descending)
    ordered = defined + [row for row in rows if row[sort] is None]
    position = None
    if anchor is not None:
        for index, row in enumerate(ordered):
            if row["occurrence_index"] == anchor:
                offset = index // _PAGE * _PAGE
                position = positions[row["relation_index"]]
                break
    source = int(result.structure_source_indices[frame])
    return {
        "frame": frame,
        "source_frame": source if source >= 0 else None,
        "status": status,
        "distance_unit": result.measure_units.get("distance"),
        "selected": anchor if position is not None else None,
        "sort": sort,
        "descending": descending,
        "rows": ordered[offset : offset + _PAGE],
        "offset": offset,
        "next_offset": offset + _PAGE if offset + _PAGE < len(rows) else None,
        "total": len(rows),
    }, position
