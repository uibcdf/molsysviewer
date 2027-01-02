"""Run with pytest on the client environment for the PyUnitWizard 0.29.8 adoption check."""

from importlib.metadata import version

import numpy as np
import pytest
from packaging.version import Version


@pytest.fixture(scope="module")
def units():
    import pyunitwizard as puw

    assert Version(puw.__version__) == Version(version("pyunitwizard")) >= Version("0.29.8"), puw.__file__
    import molsysviewer as msv

    assert msv.pyunitwizard is puw
    yield puw
    # Optional readers can change module search order while opening a structure.
    assert Version(puw.__version__) == Version(version("pyunitwizard")), puw.__file__


def section_point_nm(units, point):
    from molsysviewer.demo import demo

    with demo["dialanine"] as view:
        section = view.scene.add_section(point, [1.0, 0.0, 0.0], tag="scale")
        return units.get_value(section.get_point(), to_unit="nm")


@pytest.mark.parametrize("dtype", [np.int64, np.uint64, np.float64])
@pytest.mark.parametrize(
    ("unit", "values", "expected"),
    [
        ("pm", [249, 250, 251], [0.249, 0.25, 0.251]),
        ("angstrom", [4, 5, 6], [0.4, 0.5, 0.6]),
    ],
)
def test_strict_length_cutoff_survives_section_placement(units, unit, values, expected, dtype):
    point = units.quantity(np.array(values, dtype=dtype), unit, form="pint")
    for result in (units.get_value(point, to_unit="nm"), section_point_nm(units, point)):
        np.testing.assert_allclose(result, expected, rtol=1e-12, atol=0)
        # A one-ULP error can pass allclose and include the atom at the cutoff.
        np.testing.assert_array_equal(np.asarray(result) < expected[1], [True, False, False])


@pytest.mark.parametrize("form", ["pint", "quantities"])
def test_separate_units_preserve_si_scale_and_section_position(units, form):
    if form == "quantities":
        pytest.importorskip("quantities")
    expected_nm = np.array([2.0, -1.0, 0.25])
    point = units.quantity(expected_nm.copy(), "nm", form=form)
    # Inspect the backend's own SI value before any conversion back through PyUnitWizard.
    metres = point.rescale("m") if form == "quantities" else point.to("m")
    np.testing.assert_allclose(metres.magnitude, expected_nm * 1e-9, rtol=1e-12, atol=0)
    np.testing.assert_allclose(section_point_nm(units, point), expected_nm, rtol=1e-12, atol=0)


def test_numeric_text_with_native_unit_preserves_length(units):
    pq = pytest.importorskip("quantities")
    value = units.quantity("2", pq.nm)
    assert units.get_value(value, to_unit="nm") == 2


def test_angular_speed_preserves_radians(units):
    with units.context(default_form="pint", default_parser="pint", standard_units=["Hz", "rad/s"]):
        result = units.standardize(units.quantity(180, "degree/s"))
        assert units.has_unit(result, "rad/s")
        assert result.magnitude == pytest.approx(np.pi)
