"""One cold and one new warm View of the same file, shared with the Qt probe."""

import hashlib
import json
import os
import resource
import sys
from contextlib import ExitStack, contextmanager
from pathlib import Path
from time import perf_counter_ns

CASES = {"dialanine": ("dialanine", 22), "181l": ("L_181", 1441)}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Launch:
    def __init__(self, output, case):
        self.output = Path(output)
        self.case = case
        self.times = {}
        self.hooks = ExitStack()
        self.payloads = []
        self.preloaded = "molsysviewer" in sys.modules
        with self.time("import"):
            import molsysviewer as msv

        with self.time("resolve"):
            self.view_type = msv.View

    @contextmanager
    def time(self, key):
        start = perf_counter_ns()
        try:
            yield
        finally:
            self.times[key] = (perf_counter_ns() - start) / 1e6

    def _observe(self, owner, attribute, key):
        # Time the outer call only. Keep result references until after picking
        # so measuring the metadata size cannot delay the first hit.
        original = getattr(owner, attribute)

        def measured(*args, **kwargs):
            if key in self.times:
                return original(*args, **kwargs)
            self.times[key] = None
            with self.time(key):
                result = original(*args, **kwargs)
            if key != "convert":
                self.payloads.append((key, result))
            return result

        self.hooks.callback(setattr, owner, attribute, original)
        setattr(owner, attribute, measured)

    def load(self, view):
        import molsysmt
        from molsysviewer.loaders import array_native_molsys
        from molsysviewer.viewer import core

        import molsysviewer as msv

        self.view = view
        self.path = Path(getattr(msv.systems, CASES[self.case][0]).path)
        self._observe(molsysmt, "convert", "convert")
        self._observe(core, "serialize_array_native_molsys", "array")
        self._observe(array_native_molsys, "serialize_array_native_molsys", "array")
        self._observe(core, "build_json_molsys_message", "json")
        with self.time("load"):
            view.load(str(self.path))

    def notebook(self):
        with self.time("construct"):
            view = self.view_type()
        self.load(view)
        with self.time("show"):
            result = view.show()
        return result

    def add_regions(self):
        """Use two overlapping windows with equal sizes so a stale selection fails on identity."""
        import molsysmt as msm

        groups = [int(i) for i in msm.get(self.view.molsys, element="atom", group_index=True)]
        for start, tag in enumerate(("first", "second")):
            atoms = [i for i, group in enumerate(groups) if group in (start, start + 1)]
            region = self.view.regions.add(atom_indices=atoms, tag=tag, representation="ball-and-stick")
            if list(region.select()) != atoms:
                raise ValueError(f"Incorrect atom membership in {tag}")

    def selection(self, level):
        """Sample the kernel after the browser has finished each picking series."""
        import molsysmt as msm

        selected = self.view.active_selection
        groups = msm.get(self.view.molsys, element="atom", group_index=True)
        witness = dict(
            view=self.view.id,
            level=selected.element_level,
            atoms=selected.atom_indices,
            groups=selected.group_indices,
            group_by_atom=[int(x) for x in groups],
        )
        (self.output / f"{level}-selection.json").write_text(json.dumps(witness), encoding="utf-8")

    def finish(self, phase):
        self.hooks.close()
        from importlib.metadata import version

        from molsysviewer.widget import MolSysViewerWidget
        from packaging.version import Version

        from molsysviewer import pyunitwizard

        units = pyunitwizard.__version__
        metadata = version("pyunitwizard")
        if Version(units) < Version("0.29.7") or Version(units) != Version(metadata):
            raise ValueError(f"PyUnitWizard requires matching versions >=0.29.7 (module {units}, metadata {metadata})")
        inputs = json.loads((self.output / "baseline-inputs.json").read_text(encoding="utf-8"))
        for name, (origin, checksum) in inputs["modules"].items():
            actual = Path(object.__getattribute__(sys.modules[name], "__dict__")["__file__"]).resolve()
            if actual != Path(origin).resolve() or digest(actual) != checksum:
                raise ValueError(f"Unexpected module {name} at {actual}")
        if inputs["runtime"] != MolSysViewerWidget._viewer_js_digest:
            raise ValueError("Unexpected widget runtime")
        system = self.view.molsys
        coordinates = pyunitwizard.get_value(system.structures.coordinates, to_unit="angstroms")
        if coordinates.shape != (1, CASES[self.case][1], 3) or self.view.widget.runtime_viewer_id != self.view.id:
            raise ValueError("Unexpected input shape or widget identity")
        sizes = {}
        for key, payload in self.payloads:
            if key == "array":
                sizes["buffers"] = sum(b.nbytes for b in (*payload.buffers, *payload.topology_buffers))
                payload = payload.metadata
            sizes[key] = len(json.dumps(payload, separators=(",", ":")).encode())
        report = dict(
            pid=os.getpid(),
            pyunitwizard=units,
            pyunitwizard_metadata=metadata,
            preloaded=self.preloaded,
            case=self.case,
            view=self.view.id,
            file=self.path.name,
            sha256=digest(self.path),
            ms=self.times,
            bytes=sizes,
            peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            names=list(system.topology.atoms.atom_name),
            angstroms=coordinates[0].tolist(),
        )
        (self.output / f"{phase}-python.json").write_text(json.dumps(report, allow_nan=False), encoding="utf-8")


def notebook_cells(output, expected, *, profile="startup"):
    case = os.environ["MOLSYSVIEWER_STARTUP_CASE"] if profile == "startup" else "181l"
    if case not in CASES:
        raise ValueError(case)
    cells = [
        f"import runpy\nLaunch = runpy.run_path({str(Path(__file__).resolve())!r})['Launch']\n"
        f"trial = Launch({str(output)!r}, {case!r})\ntrial.notebook()",
        "try:\n    trial.finish(globals().get('phase', 'cold'))\n    phase = 'warm'\n"
        "finally:\n    trial.view.close()\n    del trial",
    ]
    setup = "trial.add_regions()"
    if profile.endswith(("-layers", "-comparison")):
        layers = Path(__file__).resolve().with_name("_jupyter_studio_layers.py")
        compare = profile.endswith("-comparison")
        setup += f"\nrunpy.run_path({str(layers)!r})['add_layers'](trial, comparison={compare})"
    if profile.startswith("studio-"):
        cells[1:1] = [setup, "trial.selection('region')"]
    elif profile.startswith("interaction"):
        cells[1:1] = [
            "trial.selection('group')\ntrial.view.active_selection.set_picking_level('atom')",
            "trial.selection('atom')",
        ]
        if profile != "interaction":
            cells.insert(1, setup)
    return cells
