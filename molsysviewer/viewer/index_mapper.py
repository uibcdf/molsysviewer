# molsysviewer/viewer/index_mapper.py

from __future__ import annotations

from typing import Any

import molsysmt as msm
import numpy as np

from .._private.smonitor.warnings import (
    IndexMapDegradedWarning,
    IndexMapDroppedIndicesWarning,
    warn,
)
from .._private.smonitor_emit import emit_suppressed_exception


class IndexMapper:
    """Helper class to map between original/global indices and local viewer-loaded indices."""

    def __init__(
        self,
        molecular_system: Any,
        selection: str | Any = "all",
        structure_indices: str | Any = "all",
        syntax: str = "MolSysMT",
        *,
        build_atoms: bool = True,
        build_structures: bool = True,
    ):
        self.selection = selection
        self.structure_indices = structure_indices
        self.syntax = syntax
        self.build_atoms = build_atoms
        self.build_structures = build_structures
        self.degraded: bool = False
        self.degraded_reason: str | None = None
        self.last_dropped_indices: dict[str, list[int]] = {}
        self.last_translation_error: str | None = None
        self.original_atoms: list[int] | None = None
        self.original_structures: list[int] | None = None

        # 1. Atom Indices Mapping
        if build_atoms:
            from molsysmt.native import MolSys

            try:
                original_atoms = msm.select(molecular_system, selection=selection, syntax=syntax)
                if isinstance(original_atoms, np.ndarray):
                    self.original_atoms = original_atoms.tolist()
                else:
                    self.original_atoms = list(original_atoms)
                # Native MolSys.extract sorts atom subsets when it owns a
                # topology. select() can instead return the caller's order.
                # Structure selectors and topology-free inputs keep their order.
                if isinstance(molecular_system, MolSys) and molecular_system.topology is not None:
                    self.original_atoms.sort()
            except Exception as exc:
                self.degraded = True
                self.degraded_reason = f"msm.select failed while building atom index map: {exc}"
                emit_suppressed_exception(
                    "IndexMapper.__init__.select",
                    exc,
                    context={"selection": repr(selection), "syntax": syntax},
                )
                warn(IndexMapDegradedWarning(self.degraded_reason), stacklevel=2)
                try:
                    n_atoms = int(msm.get(molecular_system, element="system", n_atoms=True))
                except Exception as fallback_exc:
                    emit_suppressed_exception(
                        "IndexMapper.__init__.n_atoms_fallback",
                        fallback_exc,
                        context={"selection": repr(selection), "syntax": syntax},
                    )
                    n_atoms = 1
                self.original_atoms = list(range(n_atoms))

        self.atom_to_local = (
            {orig: local for local, orig in enumerate(self.original_atoms)} if self.original_atoms is not None else {}
        )

        # 2. Structure/Frame Indices Mapping
        if build_structures:
            if structure_indices is None or (isinstance(structure_indices, str) and structure_indices == "all"):
                try:
                    n_structures = int(msm.get(molecular_system, element="system", n_structures=True))
                except Exception as system_exc:
                    emit_suppressed_exception(
                        "IndexMapper.__init__.n_structures_system",
                        system_exc,
                        context={"structure_indices": repr(structure_indices)},
                    )
                    try:
                        n_structures = int(msm.get(molecular_system, element="structure", n_structures=True))
                    except Exception as structure_exc:
                        emit_suppressed_exception(
                            "IndexMapper.__init__.n_structures_structure",
                            structure_exc,
                            context={"structure_indices": repr(structure_indices)},
                        )
                        n_structures = 1
                self.original_structures = list(range(n_structures))
            else:
                if isinstance(structure_indices, np.ndarray):
                    self.original_structures = structure_indices.tolist()
                elif isinstance(structure_indices, (list, tuple, range)):
                    self.original_structures = list(structure_indices)
                else:
                    self.original_structures = [int(structure_indices)]

        self.structure_to_local = (
            {orig: local for local, orig in enumerate(self.original_structures)}
            if self.original_structures is not None
            else {}
        )

    def _record_dropped_indices(self, context: str, dropped: list[int]) -> None:
        self.last_dropped_indices[context] = dropped
        if dropped:
            warn(
                IndexMapDroppedIndicesWarning(
                    extra={"count": len(dropped), "context": context, "dropped": dropped},
                ),
                stacklevel=2,
            )

    def _as_sequence(self, values: Any, context: str) -> list[Any]:
        try:
            return list(values)
        except TypeError as exc:
            self.last_translation_error = f"{context} expected an iterable, got {type(values).__name__}: {exc}"
            warn(IndexMapDegradedWarning(self.last_translation_error), stacklevel=2)
            return []

    def to_local_atom(self, original_index: int | None) -> int | None:
        if original_index is None:
            return None
        try:
            return self.atom_to_local.get(int(original_index))
        except (TypeError, ValueError):
            return None

    def to_local_atoms(self, original_indices: Any) -> Any:
        if original_indices is None:
            return None
        if isinstance(original_indices, (int, np.integer)):
            return self.to_local_atom(int(original_indices))
        if isinstance(original_indices, str):
            return original_indices

        res = []
        dropped = []
        for idx in self._as_sequence(original_indices, "to_local_atoms"):
            local_idx = self.to_local_atom(idx)
            if local_idx is None:
                try:
                    dropped.append(int(idx))
                except (TypeError, ValueError):
                    dropped.append(idx)
                continue
            res.append(local_idx)
        self._record_dropped_indices("to_local_atoms", dropped)
        if isinstance(original_indices, np.ndarray):
            return np.array(res, dtype=original_indices.dtype)
        return res

    def to_original_atom(self, local_index: int | None) -> int | None:
        if local_index is None:
            return None
        if self.original_atoms is None:
            return None
        try:
            return self.original_atoms[int(local_index)]
        except (IndexError, ValueError, TypeError):
            return None

    def to_original_atoms(self, local_indices: Any) -> Any:
        if local_indices is None:
            return None
        if isinstance(local_indices, (int, np.integer)):
            return self.to_original_atom(int(local_indices))
        if isinstance(local_indices, str):
            return local_indices

        res = []
        dropped = []
        for idx in self._as_sequence(local_indices, "to_original_atoms"):
            orig_idx = self.to_original_atom(idx)
            if orig_idx is None:
                try:
                    dropped.append(int(idx))
                except (TypeError, ValueError):
                    dropped.append(idx)
                continue
            res.append(orig_idx)
        self._record_dropped_indices("to_original_atoms", dropped)
        if isinstance(local_indices, np.ndarray):
            return np.array(res, dtype=local_indices.dtype)
        return res

    def to_local_structure(self, original_index: int | None) -> int | None:
        if original_index is None:
            return None
        try:
            return self.structure_to_local.get(int(original_index))
        except (TypeError, ValueError):
            return None

    def to_local_structures(self, original_indices: Any) -> Any:
        if original_indices is None:
            return None
        if isinstance(original_indices, (int, np.integer)):
            return self.to_local_structure(int(original_indices))
        if isinstance(original_indices, str):
            return original_indices

        res = []
        dropped = []
        for idx in self._as_sequence(original_indices, "to_local_structures"):
            local_idx = self.to_local_structure(idx)
            if local_idx is None:
                try:
                    dropped.append(int(idx))
                except (TypeError, ValueError):
                    dropped.append(idx)
                continue
            res.append(local_idx)
        self._record_dropped_indices("to_local_structures", dropped)
        if isinstance(original_indices, np.ndarray):
            return np.array(res, dtype=original_indices.dtype)
        return res

    def to_original_structure(self, local_index: int | None) -> int | None:
        if local_index is None:
            return None
        if self.original_structures is None:
            return None
        try:
            return self.original_structures[int(local_index)]
        except (IndexError, ValueError, TypeError):
            return None

    def to_original_structures(self, local_indices: Any) -> Any:
        if local_indices is None:
            return None
        if isinstance(local_indices, (int, np.integer)):
            return self.to_original_structure(int(local_indices))
        if isinstance(local_indices, str):
            return local_indices

        res = []
        dropped = []
        for idx in self._as_sequence(local_indices, "to_original_structures"):
            orig_idx = self.to_original_structure(idx)
            if orig_idx is None:
                try:
                    dropped.append(int(idx))
                except (TypeError, ValueError):
                    dropped.append(idx)
                continue
            res.append(orig_idx)
        self._record_dropped_indices("to_original_structures", dropped)
        if isinstance(local_indices, np.ndarray):
            return np.array(res, dtype=local_indices.dtype)
        return res
