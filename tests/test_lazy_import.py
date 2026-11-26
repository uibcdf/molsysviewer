from __future__ import annotations

import json
import subprocess
import sys

import pytest


def test_top_level_import_is_lazy_and_public_api_materializes_on_demand():
    code = r"""
import json
import sys
import molsysviewer as m

before = {
    "demo": "molsysviewer.demo" in sys.modules,
    "viewer": "molsysviewer.viewer" in sys.modules,
    "pyunitwizard": "molsysviewer._pyunitwizard" in sys.modules,
    "config": "molsysviewer.config" in sys.modules,
    "checked_dep": bool(getattr(m, "_checked_dep", False)),
}
materialized = {
    "view": m.MolSysView.__name__,
    "new_view": callable(m.new_view),
    "demo": type(m.demo).__name__,
    "pyunitwizard": m.pyunitwizard.__name__,
    "addon": m.AddonSpec.__name__,
    "config": m.config.__name__,
}
print(json.dumps({"before": before, "materialized": materialized}))
"""

    completed = subprocess.run(
        [sys.executable, "-c", code],
        check=True,
        capture_output=True,
        text=True,
    )
    result = json.loads(completed.stdout)

    # `_pyunitwizard` is deliberately *not* lazy. The unit policy is declared
    # when this package is imported, so that `puw.configure.report()` describes
    # the session from the start and a user calling PyUnitWizard directly after
    # importing molsysviewer does not get NoStandardsError. Everything else on
    # the public surface stays lazy, which is what the rest of this asserts.
    assert result["before"] == {
        "demo": False,
        "viewer": False,
        "pyunitwizard": True,
        "config": False,
        "checked_dep": True,
    }
    assert result["materialized"] == {
        "view": "MolSysView",
        "new_view": True,
        "demo": "DemoCatalog",
        "pyunitwizard": "pyunitwizard",
        "addon": "AddonSpec",
        "config": "molsysviewer.config",
    }


@pytest.mark.parametrize("startup", ["cold", "pint_loaded", "application_policy"])
def test_import_preserves_pint_registry_and_application_policy(startup):
    code = """
import sys
import warnings

import pyunitwizard as puw

startup = sys.argv[1]
puw.configure.set_pint_registry_cache(False)
assert not puw.configure.has_active_policy()
if startup != "cold":
    quantity = puw.quantity(2.0, "nm", form="pint", parser="pint")
if startup == "application_policy":
    puw.configure.set_standard_units(["angstrom"], provenance="application")

warnings.filterwarnings("error", message="The pint backend is already loaded", category=RuntimeWarning)
import molsysviewer

settings = puw.configure.report()
if startup == "application_policy":
    assert settings["provenance"] == "application"
    assert list(puw.configure.get_standard_units()) == ["angstrom"]
else:
    assert settings["provenance"] == "molsysviewer"
    assert puw.configure.get_default_form() == "pint"
    assert puw.configure.get_default_parser() == "pint"

if startup == "cold":
    assert puw.configure.get_pint_registry_cache() is not None
else:
    assert puw.configure.get_pint_registry_cache() is None
    another = puw.quantity(3.0, "nm", form="pint", parser="pint")
    assert puw.get_value(quantity + another, to_unit="nm") == 5.0
"""
    result = subprocess.run([sys.executable, "-c", code, startup], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
