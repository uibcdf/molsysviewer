"""The closed inventory of public callables and the argument digesters they still need.

Gate 9 of the pre-1.0 plan asks for every public callable to carry `@digest`. The count
that motivated it — 286 decorated against 515 not — was taken over every non-underscore
name in the package, and that is not the same set as the supported public API. It counts
implementation methods that happen to lack a leading underscore and that no user can
reach, and it says nothing about the part that actually costs time.

This produces two things instead:

**A public surface defined by reachability, not by spelling.** A callable is public when a
user can reach it from `import molsysviewer` or from a `MolSysView` instance by attribute
access, never passing through an underscore name. That is mechanical, it is what a user
can actually type, and it is closed: the walk terminates, so the result is a set rather
than an estimate.

**The size of the remaining work in the unit the work is done in.** Decorating a function
is one line; declaring the arguments it introduces is the job. `STRICTNESS = "warn"` means
decorating a callable whose arguments are undeclared trades a silent hole for a warning on
every call, so the number that matters is *distinct argument names with no digester*, not
function count.

Run it:

    python devtools/public_api_inventory.py            # the report
    python devtools/public_api_inventory.py --json     # the machine-readable inventory

`tests/test_public_api_inventory.py` pins the result so the surface cannot grow
undigested without a visible, deliberate change.
"""

from __future__ import annotations

import argparse
import inspect
import json
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType
from typing import Any, Iterator, NamedTuple

from molsysviewer.demo import demo

import molsysviewer

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOT = Path(molsysviewer.__file__).resolve().parent
DIGESTER_DIRECTORY = PACKAGE_ROOT / "_private" / "argdigest" / "argument"
BASELINE_PATH = Path(__file__).resolve().parent / "public_api_inventory_baseline.json"

#: Arguments that are never a user's to declare: the digestion escape hatch and the
#: instance itself.
NOT_USER_ARGUMENTS = frozenset({"self", "cls", "skip_digestion"})

# All ordinary public functions must expose the same digestion contract.
DELIBERATELY_NOT_DIGESTED: dict[str, str] = {}

#: How deep the attribute walk goes. The public surface is a handful of managers hanging
#: off the view and off the package; anything deeper is reached through one of them.
MAX_DEPTH = 4


class PublicCallable(NamedTuple):
    path: str
    qualified_name: str
    module: str
    caller: str
    digested: bool
    arguments: tuple[str, ...]
    explicit_skip: bool
    source_file: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "qualified_name": self.qualified_name,
            "module": self.module,
            "caller": self.caller,
            "digested": self.digested,
            "arguments": list(self.arguments),
            "explicit_skip": self.explicit_skip,
            "source_file": self.source_file,
        }


def declared_digesters() -> set[str]:
    """The argument names that already have a digester.

    `DIGESTION_STYLE = "package"` means one module per argument name, so the file names
    are the inventory. Reading the directory rather than importing keeps this usable even
    while a digester is mid-edit.
    """

    return {path.stem for path in DIGESTER_DIRECTORY.glob("*.py") if not path.stem.startswith("_")}


def _is_digested(function: Any) -> bool:
    """`@digest` records its plan on the wrapper, and `functools.wraps` carries it out
    through `@signal` and `@dep_digest`."""

    return getattr(function, "digestion_plan", None) is not None


def _user_arguments(function: Any) -> tuple[str, ...]:
    try:
        signature = inspect.signature(function)
    except (TypeError, ValueError):
        return ()

    return tuple(
        name
        for name, parameter in signature.parameters.items()
        if name not in NOT_USER_ARGUMENTS
        # `*others` is bound as one tuple under that name and digested like any other, so
        # it needs a digester. `**kwargs` is not: ArgDigest digests each key by its own
        # name, never the mapping.
        and parameter.kind is not parameter.VAR_KEYWORD
    )


def _module_of(value: Any) -> str | None:
    if isinstance(value, ModuleType):
        # A module has no `__module__`; it *is* one. `molsysviewer.config.…` and
        # `molsysviewer.tools.…` are public entry points, so the walk has to descend
        # into submodules or it silently misses them.
        return getattr(value, "__name__", None)
    module = getattr(value, "__module__", None)
    return module if isinstance(module, str) else None


def _owned_by_molsysviewer(value: Any) -> bool:
    """Ours, and not behind the private door.

    `_private` is excluded by name rather than by reachability: a public module that
    imports `digest` re-exports it as `molsysviewer.<module>.digest`, so reachability
    alone would enter it. That single import accounted for 38 apparent public callables.
    """

    module = _module_of(value)
    if module is None:
        return False
    parts = module.split(".")
    return parts[0] == "molsysviewer" and "_private" not in parts


def _public_names(owner: Any) -> list[str]:
    """The names `owner` offers, by Python's own convention rather than by ours.

    For a module: `__all__` when it declares one — 38 do — and otherwise the
    non-underscore names *defined there*. The "defined there" test is what stops the
    walk from counting every imported helper as a new public callable of every module
    that imports it.

    For an instance: whatever `dir()` reports, since a method is defined on the class,
    not on the module the instance is reached through.
    """

    if isinstance(owner, ModuleType):
        declared = getattr(owner, "__all__", None)
        if declared is not None:
            return [name for name in declared if not name.startswith("_")]
        own_name = getattr(owner, "__name__", None)
        names = []
        for name in dir(owner):
            if name.startswith("_"):
                continue
            try:
                value = getattr(owner, name)
            except Exception:
                continue
            if isinstance(value, ModuleType) or _module_of(value) == own_name:
                names.append(name)
        return names

    return [name for name in dir(owner) if not name.startswith("_")]


def _caller(owner: Any, name: str, value: Any) -> str:
    """Report the ArgDigest owner separately from the defining module and any public alias."""
    module = value.__module__
    if inspect.ismethod(value) and not isinstance(value.__self__, type):
        module = type(value.__self__).__module__
    elif isinstance(owner, type) and inspect.isfunction(inspect.getattr_static(owner, name)):
        # The class entry describes the same instance method as the bound view entry.
        module = owner.__module__
    return f"{module}.{getattr(value, '__name__', name)}"


def walk_public_surface(roots: dict[str, Any]) -> Iterator[PublicCallable]:
    """Every callable reachable from `roots` without passing through an underscore name.

    Instances are walked, not classes: `view.regions` is what a user holds, and reaching
    the manager through the instance is what makes it public. A class that is only ever
    constructed internally is therefore never visited, which is the whole point.
    """

    seen_objects: set[int] = set()
    seen_paths: set[str] = set()
    queue: list[tuple[str, Any, int]] = [(name, value, 0) for name, value in roots.items()]

    while queue:
        path, owner, depth = queue.pop(0)
        if id(owner) in seen_objects or depth > MAX_DEPTH:
            continue
        seen_objects.add(id(owner))

        for name in _public_names(owner):
            if isinstance(owner, type):
                declared = inspect.getattr_static(owner, name)
                if not (
                    inspect.isfunction(declared)
                    or isinstance(declared, (classmethod, staticmethod))
                    or _owned_by_molsysviewer(declared)
                ):
                    continue
            try:
                value = getattr(owner, name)
            except Exception:
                # A property that needs state we do not have is not a callable surface.
                continue

            child_path = f"{path}.{name}"
            if child_path in seen_paths:
                continue

            if callable(value) and not isinstance(value, type):
                if not _owned_by_molsysviewer(value):
                    continue
                seen_paths.add(child_path)
                module = getattr(value, "__module__", "?")
                yield PublicCallable(
                    path=child_path,
                    qualified_name=f"{module}.{getattr(value, '__qualname__', name)}",
                    module=module,
                    caller=_caller(owner, name, value),
                    digested=_is_digested(value),
                    arguments=_user_arguments(value),
                    source_file=(
                        Path("molsysviewer")
                        / Path(inspect.getsourcefile(inspect.unwrap(value))).resolve().relative_to(PACKAGE_ROOT)
                    ).as_posix(),
                    explicit_skip=(
                        (parameter := inspect.signature(value).parameters.get("skip_digestion")) is not None
                        and parameter.default is False
                        and parameter.kind in (inspect.Parameter.KEYWORD_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
                    ),
                )
            elif _owned_by_molsysviewer(value):
                queue.append((child_path, value, depth + 1))


@contextmanager
def public_roots():
    """Yield the reviewed real manager/handle roots, with explicit fixture cleanup."""
    view = demo["dialanine"]
    try:
        view.widget.send = lambda _message: None  # type: ignore[attr-defined]

        # A `Region` and a `Selection` are public objects a user holds, but they are reached
        # by indexing a manager rather than by attribute access, so the walk cannot find them
        # on its own. Creating one of each puts their methods in the inventory; without this
        # the whole `view.regions[tag].*` surface is invisible.
        view.regions.add(selection="atom_index==[0,1]", tag="_inventory_probe")
        view.selections.add("_inventory_probe", atom_indices=[0, 1])

        # `molsysviewer.remote` is a root rather than something the walk finds, because
        # importing the package does not import it: it is a submodule a user reaches
        # deliberately, or through the `molsysviewer-server` console script. Without this the
        # whole remote-session surface is invisible to the inventory, and therefore to the
        # capability audit that reads it -- which is how a feature can ship in a release the
        # project's own inventory does not know exists.
        import molsysviewer.remote as molsysviewer_remote
        from molsysviewer.interactions import InteractionSet

        shape_probe = view.shapes.add_sphere(tag="_shape_inventory")
        annotation_probe = view.annotations.add("probe", atom_indices=[0], tag="_annotation_inventory")
        measurement_probe = view.measurements.add_distance(
            selection_a=[0], selection_b=[1], tag="_measurement_inventory"
        )
        layer_probe = view.layers.add("_layer_inventory")
        section_probe = view.scene.add_section(point=[0, 0, 0], normal=[1, 0, 0], tag="_section_inventory")
        interaction_probe = InteractionSet(view, "_inventory_probe", analysis_name="_inventory_probe", filter={})

        roots = {
            "molsysviewer": molsysviewer,
            "molsysviewer.remote": molsysviewer_remote,
            "view": view,
            "view.regions[…]": view.regions["_inventory_probe"],
            "view.selections[…]": view.selections["_inventory_probe"],
            "view.interactions[…]": interaction_probe,
            "view.shapes[…]": shape_probe,
            "view.annotations[…]": annotation_probe,
            "view.measurements[…]": measurement_probe,
            "view.layers[…]": layer_probe,
            "view.sections[…]": section_probe,
        }
        yield roots
    finally:
        view.close()


def build_inventory() -> dict[str, Any]:
    with public_roots() as roots:
        callables = sorted(set(walk_public_surface(roots)), key=lambda item: item.path)

    digesters = declared_digesters()
    exempt = [item for item in callables if item.path in DELIBERATELY_NOT_DIGESTED]
    undigested = [item for item in callables if not item.digested and item.path not in DELIBERATELY_NOT_DIGESTED]

    missing: dict[str, list[str]] = {}
    for item in callables:
        for argument in item.arguments:
            if argument not in digesters:
                missing.setdefault(argument, []).append(item.path)

    return {
        "callables": [item.as_dict() for item in callables],
        "totals": {
            "public_callables": len(callables),
            "digested": sum(1 for item in callables if item.digested),
            "undigested": len(undigested),
            "exempt": len(exempt),
            "declared_digesters": len(digesters),
            "missing_digesters": len(missing),
        },
        "undigested": sorted(item.path for item in undigested),
        "missing_skip_digestion": sorted(item.path for item in callables if not item.explicit_skip),
        "exempt": sorted(item.path for item in exempt),
        "missing_digesters": {name: sorted(paths) for name, paths in sorted(missing.items())},
    }


def baseline_of(inventory: dict[str, Any]) -> dict[str, Any]:
    """The part the guard pins: what is undigested, and which arguments are undeclared.

    Deliberately not the whole inventory. Adding a *digested* callable is free and should
    not touch a baseline file; adding an undigested one is the thing that has to be seen.
    """

    return {
        "totals": inventory["totals"],
        "undigested": inventory["undigested"],
        "missing_skip_digestion": inventory["missing_skip_digestion"],
        "missing_digesters": sorted(inventory["missing_digesters"]),
    }


def _report(inventory: dict[str, Any]) -> str:
    totals = inventory["totals"]
    missing = inventory["missing_digesters"]

    lines = [
        "Public API inventory (reachable from `import molsysviewer` and from a view)",
        "",
        f"  public callables      {totals['public_callables']:>5}",
        f"    digested            {totals['digested']:>5}",
        f"    undigested          {totals['undigested']:>5}",
        f"    missing explicit bypass {len(inventory['missing_skip_digestion']):>5}",
        f"  declared digesters    {totals['declared_digesters']:>5}",
        f"  MISSING digesters     {totals['missing_digesters']:>5}   <- the size of the job",
        "",
    ]

    if missing:
        lines.append("Missing digesters, most demanded first:")
        ranked = sorted(missing.items(), key=lambda item: (-len(item[1]), item[0]))
        for name, paths in ranked[:40]:
            lines.append(f"  {len(paths):>3}x  {name:<32} e.g. {paths[0]}")
        if len(ranked) > 40:
            lines.append(f"  ... and {len(ranked) - 40} more")

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit the inventory as JSON")
    parser.add_argument(
        "--write-baseline",
        action="store_true",
        help="rewrite the committed baseline the regression guard compares against",
    )
    arguments = parser.parse_args()

    inventory = build_inventory()

    if arguments.write_baseline:
        BASELINE_PATH.write_text(json.dumps(baseline_of(inventory), indent=2) + "\n", encoding="utf-8")
        print(f"wrote {BASELINE_PATH.relative_to(ROOT)}")
        return

    print(json.dumps(inventory, indent=2) if arguments.json else _report(inventory))


if __name__ == "__main__":
    main()
