"""Offline checks for first picks and session reconstruction."""

import pytest
from devtools.benchmarks.startup_receiving import check_atoms, sample


@pytest.fixture
def evidence():
    source = dict(view="first", names=["H1", "CH3"], angstroms=[[2, 1, 0], [2, 2.09, 0]], bytes={"buffers": 24})
    native = dict(
        view="first",
        done=True,
        frame=0,
        method="loadArrayNativeMolSysPayload",
        buffers=24,
        atoms=[[1, "CH3", 2, 2.09, 0], [0, "H1", 2, 1, 0.000001]],
        uploads={"calls": 3, "ms": 0.2},
        resources={"attribute": 24},
        renderer="test",
        representations=["Ball & Stick"],
        pick={"kind": "element-loci", "moving": False},
        ms=dict(
            dispatch=1,
            received=4,
            nativeStart=5,
            nativeEnd=8,
            firstDraw=9,
            draw=10,
            firstCheck=10.5,
            firstProbe=11,
            pickStart=17,
            hit=18,
        ),
    )
    return source, native


def test_reordered_atoms_and_layout_delay_are_included(evidence):
    source, native = evidence
    result = sample("jupyter", source, native)
    assert result["max_error_angstrom"] == pytest.approx(1e-6)
    assert result["total_ms"] == 17
    assert result["probe_ms"] == 1
    assert result["layout_wait_ms"] == 6
    assert result["draw_wait_ms"] == 1
    assert result["projection_wait_ms"] == 0.5
    assert result["receive_to_loader_ms"] == 1
    source.update(ms={"through_hit_poll": 29}, bytes={"json": 200})
    native.update(method="loadMolSysPayload")
    assert sample("qt", source, native)["total_ms"] == 29


@pytest.mark.parametrize(
    "row",
    [
        [1, "H1", 2, 1, 0],
        [-1, "CH3", 2, 2.09, 0],
        [0, "CH3", 2, 1, 0],
        [0, "H1", 0.2, 0.1, 0],
        [0, "H1", 2, 1, float("nan")],
    ],
)
def test_invalid_identity_or_position_rejected(evidence, row):
    source, native = evidence
    with pytest.raises(ValueError):
        check_atoms(source, [native["atoms"][0], row])


@pytest.mark.parametrize(
    ("key", "value", "reason"),
    [
        ("view", "second", "owner"),
        ("frame", None, "frame"),
        ("frame", False, "frame"),
        ("frame", 1, "frame"),
        ("buffers", 12, "binary"),
        ("atoms", [], "structure"),
        ("pick", {"kind": "empty-loci", "moving": False}, "hit"),
        ("pick", {"kind": "element-loci", "moving": True}, "hit"),
    ],
)
def test_incomplete_or_wrong_scene_rejected(evidence, key, value, reason):
    source, native = evidence
    with pytest.raises(ValueError, match=reason):
        sample("jupyter", source, {**native, key: value})


def test_cannot_reorder_observed_stages(evidence):
    source, native = evidence
    native["ms"]["hit"] = native["ms"]["draw"]
    with pytest.raises(ValueError, match="order"):
        sample("jupyter", source, native)


@pytest.mark.parametrize("with_movie", [False, True])
def test_session_observer_reports_the_loaded_system_and_restores_the_functions(tmp_path, with_movie):
    import molsysmt as msm
    from devtools.benchmarks.startup_stages import measure
    from molsysviewer.demo import demo
    from molsysviewer.viewer import state

    path = tmp_path / "dialanine.msv"
    with demo["dialanine"] as view:
        if with_movie:
            view.movie.set_baseline(500, camera={"position": [0, 0, 10], "target": [0, 0, 0], "up": [0, 1, 0]})
        view.save_session(path)

    def observed_functions():
        return state._structure_identity, state._read_atom_identities, state._needs_nullable_labels, msm.get

    originals = observed_functions()
    opened, report = measure(path)
    with opened:
        assert observed_functions() == originals
        assert opened.molsys.get_n_atoms() == 22
        events = report["stages_ms"]
        assert {"_read_session", "load", "_restore_session_scene"} <= {name for name, _, _ in events}
        identities = [event for event in events if event[0].startswith("_structure_identity/")]
        expected = ["_structure_identity/0", "_structure_identity/1"] if with_movie else ["_structure_identity/0"]
        assert [name for name, _, _ in identities] == expected
        if with_movie:
            assert opened.movie.evaluate(125)["camera"]["position"] == [0, 0, 10]
        for _, start, duration in identities:
            nested = [(name, t, ms) for name, t, ms in events if start <= t and t + ms <= start + duration]
            assert any(name == "_needs_nullable_labels" for name, _, _ in nested)
            [(begin, elapsed)] = [(t, ms) for name, t, ms in nested if name == "_read_atom_identities"]
            assert any(name == "get" and begin <= t and t + ms <= begin + elapsed for name, t, ms in nested)
    with pytest.raises(FileNotFoundError):
        measure(tmp_path / "absent.msv")
    assert observed_functions() == originals
