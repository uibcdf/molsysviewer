from __future__ import annotations

from typing import Any, Literal, Sequence, Union

from depdigest import dep_digest
from smonitor import signal

from ._private.argdigest import digest
from ._private.argdigest.argument.background import digest_background
from ._private.smonitor.warnings import EmptySelectionWarning, warn
from .loaders._chemical_state import projection_state_index
from .viewer import MolSysView

Selection = Union[str, Sequence[int]]
StructureIndices = Union[str, Sequence[int]]


def _new_view_signal_extra(args: tuple[Any, ...], kwargs: dict[str, Any]) -> dict[str, Any]:
    molecular_system = kwargs.get("molecular_system", args[0] if args else None)
    reused_view = kwargs.get("view") is not None
    load_mode = kwargs.get("load_mode", "selection")
    syntax = kwargs.get("syntax", "MolSysMT")
    molecular_system_form = None
    if molecular_system is not None:
        try:
            import molsysmt as msm

            molecular_system_form = msm.get_form(molecular_system)
        except Exception:
            molecular_system_form = type(molecular_system).__name__
    return {
        "load_mode": load_mode,
        "syntax": syntax,
        "reused_view": reused_view,
        "molecular_system_form": molecular_system_form,
    }


@dep_digest("molsysmt")
@signal(tags=["load", "factory"], extra_factory=_new_view_signal_extra)
@digest()
def new_view(
    molecular_system: Any = None,
    selection: Selection = "all",
    structure_indices: StructureIndices = "all",
    *,
    syntax: str = "MolSysMT",
    load_mode: Literal["selection", "all"] = "selection",
    debug_js: bool | None = None,
    view: MolSysView | None = None,
    skip_digestion: bool = False,
    viewer_mode: str | None = None,
    controls_mode: str | None = None,
    panel_mode_style: str | None = None,
    height: str = "480px",
    chemical_state: int | str = "reference",
    background: Any = None,
) -> MolSysView:
    """Create and return a MolSysView, optionally loading a molecular system.

    This is a convenience factory. It instantiates a MolSysView (unless one is
    provided via ``view``), calls ``view.load(...)`` with the given inputs, and
    returns the view.

    Parameters
    ----------
    syntax
        Selection syntax understood by MolSysMT.
    chemical_state
        Chemical-state index to display, or ``"reference"``. One state is
        used for every loaded structure. Atom and structure selection retain
        their usual MolSysMT semantics.
    background
        Canvas background, as accepted by ``view.scene.set_background()``.
        Use ``"dark"``, ``"light"``, or a custom color. With ``None``, a new
        view uses the default background and a supplied view keeps its own.
        An explicit background is applied to a supplied view after loading
        succeeds.
    skip_digestion
        Whether to skip MolSysViewer digestion for this call.
    load_mode
        - ``"selection"`` (default): the selection is used to subset the system
          before loading. The view only contains the selected atoms.
        - ``"all"``: the full system is loaded, the global representation is
          hidden, and a region tagged ``"selection"`` is created for the given
          selection (it inherits the global representation or uses ``"auto"``).
    """

    owns_view = view is None
    if owns_view:
        view = MolSysView(
            debug_js=debug_js,
            viewer_mode=viewer_mode,
            controls_mode=controls_mode,
            panel_mode_style=panel_mode_style,
            height=height,
            background=background,
        )
    elif background is not None and skip_digestion is True:
        background = digest_background(background, caller="molsysviewer.new_view.new_view")

    try:
        loaded_view = _load_initial_system(
            view,
            molecular_system,
            selection=selection,
            structure_indices=structure_indices,
            syntax=syntax,
            load_mode=load_mode,
            chemical_state=chemical_state,
        )
        if not owns_view and background is not None:
            loaded_view.scene.set_background(background, skip_digestion=True)
        return loaded_view
    except BaseException as error:
        if owns_view:
            try:
                view.close()
            except BaseException as cleanup_error:
                # Keep the original load/selection failure and its traceback.
                # A separate close failure must remain visible without replacing it.
                error.add_note(f"Factory-owned View cleanup also failed: {cleanup_error!r}")
        raise


def _load_initial_system(
    view: MolSysView,
    molecular_system: Any,
    *,
    selection: Selection = "all",
    structure_indices: StructureIndices = "all",
    syntax: str = "MolSysMT",
    load_mode: str = "selection",
    replace: bool = False,
    chemical_state: int | str = "reference",
) -> MolSysView:
    """Shared factory/host loading policy; replacement remains a host decision."""
    if load_mode not in ("selection", "all"):
        raise ValueError("load_mode must be 'selection' or 'all'")

    if molecular_system is None:
        if projection_state_index(chemical_state) is not None:
            raise ValueError("Load a molecular system to select a chemical_state.")
        return view

    # A replacement must reject an invalid visual selection before replacing
    # the old system. Use the scientific owner's selector on the same axes.
    if replace and load_mode == "all":
        import molsysmt as msm

        msm.select(molecular_system, selection=selection, structure_indices=structure_indices, syntax=syntax)

    if load_mode == "selection":
        view.load(
            molecular_system,
            selection=selection,
            structure_indices=structure_indices,
            syntax=syntax,
            mode="replace" if replace else "add",
            skip_digestion=True,
            chemical_state=chemical_state,
        )
        return view

    view.load(
        molecular_system,
        selection="all",
        structure_indices=structure_indices,
        syntax=syntax,
        mode="replace" if replace else "add",
        skip_digestion=True,
        chemical_state=chemical_state,
    )
    selected_atoms = list(view.whole.select(selection=selection, syntax=syntax, skip_digestion=True))
    if selected_atoms == []:
        warn(
            EmptySelectionWarning(extra={"selection": repr(selection)}),
            stacklevel=2,
        )
        return view

    region = view.regions.add(selection, tag="selection", syntax=syntax, skip_digestion=True)
    region.set_representation("inherit", skip_digestion=True)
    view.whole.hide()
    return view
