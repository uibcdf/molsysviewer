"""Time real provider discovery or synchronous MSV reconstruction in a fresh process.

Run without arguments for an empty View, or pass one MSV path. The stage
intervals can be nested. Keep this process separate from the display timings.
"""

import argparse
import json
import shutil
from contextlib import ExitStack
from functools import wraps
from importlib import import_module
from importlib.metadata import EntryPoint
from pathlib import Path
from time import perf_counter_ns
from unittest.mock import patch


def measure(path=None):
    import molsysviewer as msv

    view_type = msv.View
    addons = import_module("molsysviewer.addons")
    events = []
    systems = {}

    def observe(owner, name, label=None):
        call = getattr(owner, name)

        @wraps(call)
        def timed(*args, **kwargs):
            stage = label(*args, **kwargs) if label else name
            if name == "_structure_identity":
                # Retain references for this short process to prevent id reuse.
                _, index = systems.setdefault(id(args[0]), (args[0], len(systems)))
                stage += f"/{index}"
            begin = perf_counter_ns()
            try:
                return call(*args, **kwargs)
            finally:
                events.append((stage, (begin - start) / 1e6, (perf_counter_ns() - begin) / 1e6))

        stack.enter_context(patch.object(owner, name, timed))

    with ExitStack() as stack:
        observe(addons.GlobalAddonsRegistry, "discover")
        observe(EntryPoint, "load", lambda ep: "entry/" + ep.value)
        observe(addons, "_coerce_addon_spec", lambda candidate, source_name: "spec/" + source_name)
        if path is not None:
            import molsysmt

            session = import_module("molsysviewer.session")
            for method in ("_read_session", "_check_session_bindings", "_restore_session_scene"):
                observe(session, method)
            for method in ("load", "_prepare_source_import", "import_state"):
                observe(view_type, method)
            observe(import_module("molsysviewer.new_view"), "new_view")
            state = import_module("molsysviewer.viewer.state")
            for method in ("_structure_identity", "_read_atom_identities", "_needs_nullable_labels"):
                observe(state, method)
            # Attribute only queries nested inside a column read to identity.
            observe(molsysmt, "get")
            observe(molsysmt, "convert")
            observe(shutil, "copyfileobj")
        start = perf_counter_ns()
        view = view_type() if path is None else msv.load_session(path)
        elapsed = (perf_counter_ns() - start) / 1e6
    return view, dict(elapsed_ms=elapsed, stages_ms=sorted(events, key=lambda row: row[1]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", type=Path, nargs="?")
    opened, report = measure(parser.parse_args().session)
    try:
        report["addons"] = opened.addons.available()
        report["discovery_failures"] = len(opened.addons.discovery_failures())
        print(json.dumps(report))
    finally:
        opened.close()
