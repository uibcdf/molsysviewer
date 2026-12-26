#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
import inspect
import json
import re
import sys
import textwrap
from pathlib import Path
from typing import Any, Iterable

ROOT_PATTERN = re.compile(r"(?:view(?:_[A-Z])?|viewer|msv|mv|molsysviewer)")
CHAIN_PATTERN = re.compile(rf"\b{ROOT_PATTERN.pattern}(?:\.[A-Za-z_]\w*)+")
FENCE_PATTERN = re.compile(r"^[ \t]*```([^\n]*)\n(.*?)^[ \t]*```[ \t]*$", re.DOTALL | re.MULTILINE)
HISTORICAL_SNAPSHOTS = {
    "architecture_snapshot_2025_11.md",
    "architecture_snapshot_2026_01.md",
}


def _markdown_sources(text: str) -> Iterable[tuple[str, int]]:
    for match in FENCE_PATTERN.finditer(text):
        language = match.group(1).strip().lower()
        if language not in {"", "python", "python3", "py", "{code-block} python", "{code-cell} python"}:
            continue
        source = textwrap.dedent(match.group(2))
        if language.startswith("{"):
            source = re.sub(r"\A(?::[^\n]*\n)+", "", source)
        yield source, text.count("\n", 0, match.start(2)) + 1


def _python_sources(path: Path) -> Iterable[tuple[str, int]]:
    if path.suffix == ".py":
        yield path.read_text(encoding="utf-8"), 1
        return
    if path.suffix == ".ipynb":
        notebook = json.loads(path.read_text(encoding="utf-8"))
        for cell_index, cell in enumerate(notebook.get("cells", []), start=1):
            if cell.get("cell_type") == "code":
                yield "".join(cell.get("source", [])), cell_index
            elif cell.get("cell_type") == "markdown":
                for source, _ in _markdown_sources("".join(cell["source"])):
                    yield source, cell_index
        return
    if path.suffix == ".md":
        yield from _markdown_sources(path.read_text(encoding="utf-8"))


def _chains(source: str, tree: ast.Module | None) -> set[str]:
    if tree is None:
        return {
            chain
            for chain in CHAIN_PATTERN.findall(source)
            if chain.split(".")[-1] not in {"js", "map"}
            and not any(part.startswith("_") for part in chain.split(".")[1:])
        }
    chains: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Attribute):
            continue
        parts = [node.attr]
        value = node.value
        while isinstance(value, ast.Attribute):
            parts.append(value.attr)
            value = value.value
        if isinstance(value, ast.Name) and ROOT_PATTERN.fullmatch(value.id):
            chain = ".".join([value.id, *reversed(parts)])
            if not any(part.startswith("_") for part in chain.split(".")[1:]):
                chains.add(chain)
    return chains


def _resolve(root: Any, chain: str) -> Any:
    current = root
    for attribute in chain.split(".")[1:]:
        if current is None:
            # A loaded-system proxy is unavailable on an empty live view. Its
            # deeper API belongs to MolSysMT and is outside this resolver.
            return None
        current = getattr(current, attribute)
    return current


def _usage_errors(tree: ast.Module, resolved: dict[str, Any], package: Any) -> Iterable[str]:
    """Check signatures and literal catalog lookups without executing the example."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript):
            catalog = resolved.get(ast.unparse(node.value))
            if catalog is package.systems:
                yield f"{ast.unparse(node)} uses a subscript on an attribute-only catalog"
            if catalog is package.demo and isinstance(node.slice, ast.Constant):
                # Mapping membership could construct a view. Iterate just the keys.
                if node.slice.value not in tuple(package.demo):
                    yield f"{ast.unparse(node)} unknown demo key"
        if not isinstance(node, ast.Call):
            continue
        name = ast.unparse(node.func)
        function = resolved.get(name)
        if not callable(function):
            continue
        try:
            signature = inspect.signature(function)
        except (ValueError, TypeError):
            continue  # Some native functions expose no signature.
        explicit = {kw.arg: None for kw in node.keywords if kw.arg is not None}
        # An ellipsis in a schematic call or an unpacked mapping can supply
        # missing parameters. Still reject unsupported explicit keywords.
        args = [
            arg
            for arg in node.args
            if not isinstance(arg, ast.Starred) and not (isinstance(arg, ast.Constant) and arg.value is Ellipsis)
        ]
        complete = len(args) == len(node.args) and len(explicit) == len(node.keywords)
        bind = signature.bind if complete else signature.bind_partial
        try:
            bind(*args, **explicit)
        except TypeError as exc:
            yield f"{name}() {exc}"


def _files(roots: Iterable[Path]) -> Iterable[Path]:
    for root in roots:
        if root.is_file():
            yield root
            continue
        for path in sorted(root.rglob("*")):
            if any(part in {"_build", ".ipynb_checkpoints"} for part in path.parts):
                continue
            if path.suffix in {".md", ".ipynb", ".py"} and path.name not in HISTORICAL_SNAPSHOTS:
                yield path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check package, View and Viewer names and signatures in Python examples."
    )
    parser.add_argument("roots", nargs="+", type=Path)
    args = parser.parse_args(argv)

    import molsysviewer
    from molsysviewer import View, Viewer

    unresolved: list[tuple[Path, int, str]] = []
    sources = 0
    with View() as view, Viewer(view) as viewer:
        roots = dict.fromkeys(("msv", "mv", "molsysviewer"), molsysviewer)
        for path in _files(args.roots):
            # Historical examples use "viewer" as a module alias. Once bound
            # to a collection in this document, require collection attributes.
            viewer_roots = (viewer, molsysviewer)
            for source, location in _python_sources(path):
                sources += 1
                try:
                    tree = ast.parse(source)
                except SyntaxError:
                    tree = None  # IPython magics and fragments still get the name check.
                if tree is not None:
                    for node in ast.walk(tree):
                        if isinstance(node, ast.Name) and node.id == "viewer" and isinstance(node.ctx, ast.Store):
                            viewer_roots = (viewer,)
                        if isinstance(node, ast.alias) and node.name == "molsysviewer" and node.asname == "viewer":
                            viewer_roots = (molsysviewer,)
                resolved = {}
                for chain in sorted(_chains(source, tree)):
                    name = chain.partition(".")[0]
                    for root in viewer_roots if name == "viewer" else (roots.get(name, view),):
                        try:
                            resolved[chain] = _resolve(root, chain)
                            break
                        except (AttributeError, RuntimeError):
                            continue
                    else:
                        unresolved.append((path, location, chain))
                if tree is not None:
                    unresolved.extend((path, location, error) for error in _usage_errors(tree, resolved, molsysviewer))

    for path, location, chain in unresolved:
        print(f"{path}:{location}: unresolved API chain {chain}")
    if unresolved:
        print(f"{len(unresolved)} unresolved API chain(s).", file=sys.stderr)
        return 1
    print(f"API resolver: 0 unresolved chains across {sources} sources.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
