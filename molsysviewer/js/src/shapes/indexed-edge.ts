/** The submitted pair stays separate from the current display indices. */
export interface EdgeOrigin {
    atom_index_space: "source" | "molecular_system" | "viewer_local";
    source_atom_pair: [number, number];
}

export interface IndexedEdgePick extends EdgeOrigin {
    atom_indices: [number, number];
    entity_ref?: Record<string, unknown>;
}

export function indexedEdgePick(data: Record<string, unknown>, group: number): IndexedEdgePick | undefined {
    const edge = Array.isArray(data.links) ? data.links[group]?.indexedEdge : undefined;
    // Interaction callbacks and selection consumers may retain or edit their copy.
    return edge && structuredClone(edge);
}
