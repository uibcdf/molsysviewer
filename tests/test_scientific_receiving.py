"""Guard the scientific clock reducer with a deliberately stale contact projection."""

import pytest
from devtools.benchmarks.opening_baseline import _check_unit_provider
from devtools.benchmarks.scientific_receiving import _links, verify


def test_unit_provider_keeps_historical_identity_and_checks_new_runs():
    identity = {}
    _check_unit_provider({"units": "0.29.7"}, "units", identity)
    assert identity == {}
    _check_unit_provider({"units": "0.29.8", "pyunitwizard_metadata": "0.29.8"}, "units", identity)
    assert identity == {"pyunitwizard": "0.29.8"}
    with pytest.raises(ValueError, match="Unverified kernel"):
        _check_unit_provider({"units": "0.29.8", "pyunitwizard_metadata": "0.29.7"}, "units", {})
    with pytest.raises(ValueError, match="Unverified kernel"):
        _check_unit_provider({"units": "0.29.8"}, "units", {})


def test_scientific_series_needs_three_independent_launches(tmp_path):
    with pytest.raises(ValueError, match="three launches"):
        verify([tmp_path] * 3)


def test_a_changed_frame_must_lose_the_old_geometric_claim():
    result = dict(frame=0, op="edit", status="unevaluated", links=[], count=0)
    native = dict(status="unevaluated", visible=False, links=[], count=0)
    _links(result, native, [], [])
    for mismatch in (dict(status="evaluated"), dict(visible=True), dict(count=1), dict(links=[{}])):
        with pytest.raises(ValueError, match="coverage"):
            _links(result, dict(native, **mismatch), [], [])


def test_native_contact_endpoints_follow_source_coordinates_in_angstroms():
    roles = dict(donor=0, hydrogen=1, acceptor=2)
    row = dict(frame=0, roles=roles)
    link = dict(
        participants=[dict(role=k, atom_indices=[v]) for k, v in roles.items()],
        measure_units={"distance": "nm"},
        start=[0, 0, 0],
        end=[0, 0, 0.3],
    )
    result = dict(frame=0, op="show", status="evaluated", count=1, links=[link])
    native = dict(status="evaluated", count=1, visible=True, links=[dict(start=[0, 0, 0], end=[0, 0, 3])])
    xyz = [[0, 0, -0.1], [0, 0, 0], [0, 0, 0.3]]
    _links(result, native, [row], xyz)
    native["links"][0]["end"] = [0, 0, 0.3]
    with pytest.raises(ValueError, match="endpoint"):
        _links(result, native, [row], xyz)
