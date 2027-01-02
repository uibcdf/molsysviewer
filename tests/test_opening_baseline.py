"""Replay checks for the large-system and tab baselines without a GPU or site data."""

import ast
import json
import runpy
from pathlib import Path

import pytest
from devtools.benchmarks.opening_baseline import (
    BROWSER_LIMIT,
    REQUIRED_MODULES,
    WEBGL_LIMIT,
    _check_framing,
    _hp35_gpu,
    _hp35_pick,
    _identity_ms,
    _launch,
    _tab_gpu,
    cold_switches,
    phase_times,
    summarize_hp35,
    tab_activation_costs,
    tab_intervals,
    tab_work_intervals,
)


def _events(offset, *steps):
    # The wall clock is shared, but perf_counter and performance.now are not.
    return [
        {"event": name, "ms": offset + t, "epoch_ms": 100_000 + t, "bytes": nbytes[0] if nbytes else 0}
        for name, t, *nbytes in steps
    ]


@pytest.fixture
def opening():
    return (
        _events(
            8_000,
            ("session_load_start", 10),
            ("h5msm_start", 12),
            ("h5msm_end", 17),
            ("session_load_end", 26),
            ("display", 30),
            ("serialize_start", 40),
            ("serialize_end", 45),
            ("structure_data_begin_send", 46),
            ("structure_data_chunk_send", 55, 4),
            ("structure_data_chunk_send", 65, 2),
        ),
        _events(
            50,
            ("cell_dispatch", 1),
            ("structure_data_begin_received", 52),
            ("structure_data_chunk_received", 58, 4),
            ("structure_data_chunk_received", 71, 2),
            ("native_load_start", 72),
            ("native_load_end", 86),
            ("first_confirmed_draw", 97),
            ("pick_start", 98),
            ("pick_confirmed", 100),
        ),
    )


def test_distinct_clocks_and_nested_costs(opening):
    assert phase_times(*opening, 6) == {
        "setup": 9,
        "load": 16,
        "h5msm": 5,
        "loaded_to_display": 4,
        "display_to_serializer": 10,
        "serialize": 5,
        "send_to_receive": 25,
        "metadata": 6,
        "native": 14,
        "apply_to_draw": 11,
        "draw": 96,
        "draw_to_pick": 3,
        "probe": 2,
        "pick": 99,
    }


def test_typed_topology_times_are_nested_and_correlated(opening):
    kernel, browser = opening
    kernel[3:3] = _events(
        8_000, ("identity_start", 18), ("identity_end", 21), ("identity_start", 22), ("identity_end", 24)
    )
    kernel[10:10] = _events(8_000, ("project_start", 41), ("project_end", 43), ("encode_start", 43), ("encode_end", 44))
    kernel[15].update(topology=2, bytes=10)
    browser[1]["bytes"] = 10
    browser[2:2] = _events(50, ("structure_data_begin_ack", 54))
    phases = phase_times(kernel, browser, 6)
    assert (phases["project"], phases["encode"], phases["begin_to_ack"], phases["identities"]) == (2, 1, 2, 5)
    browser[1]["bytes"] = 9
    with pytest.raises(ValueError, match="Topology byte count"):
        phase_times(kernel, browser, 6)
    browser[1]["bytes"] = 10
    kernel.pop(4)
    with pytest.raises(ValueError, match="session identity"):
        phase_times(kernel, browser, 6)


def test_static_topology_identity_intervals_stay_inside_session_load(opening):
    kernel, _ = opening
    kernel[3:3] = _events(8_000, ("identity_start", 18), ("identity_end", 21))
    assert _identity_ms(kernel) == 3
    kernel[4]["ms"] = 8027
    with pytest.raises(ValueError, match="session identity"):
        _identity_ms(kernel)


def test_hp35_pick_tracks_native_hit_without_renderer_local_object_id():
    pick = dict(model=0, id=dict(objectId=7, instanceId=0, groupId=2), x=42, y=32)
    report = dict(open=dict(pick=pick), scene=dict(width=1008, height=480))
    assert _hp35_pick(report) == (0, 0, 2)
    pick["id"]["objectId"] = 18
    assert _hp35_pick(report) == (0, 0, 2)
    pick["id"]["groupId"] = 3
    assert _hp35_pick(report) == (0, 0, 3)
    pick["model"] = 1
    with pytest.raises(ValueError, match="pick witness"):
        _hp35_pick(report)
    pick.update(model=0, x=1008)
    with pytest.raises(ValueError, match="pick witness"):
        _hp35_pick(report)


def test_missing_and_duplicate_events(opening):
    kernel, browser = opening
    with pytest.raises(ValueError, match="pick_confirmed"):
        phase_times(kernel, browser[:-1], 6)
    with pytest.raises(ValueError, match="pick_confirmed"):
        phase_times(kernel, [*browser, browser[-1]], 6)


def test_byte_total_and_chunk_boundaries(opening):
    kernel, browser = opening
    with pytest.raises(ValueError, match="byte count"):
        phase_times(kernel, browser, 5)
    browser[2]["bytes"], browser[3]["bytes"] = 2, 4
    with pytest.raises(ValueError, match="chunks disagree"):
        phase_times(kernel, browser, 6)


@pytest.mark.parametrize("invalid", [float("nan"), -1, 0])
def test_clock_skew_or_pick_before_draw(opening, invalid):
    kernel, browser = opening
    browser[-1]["ms"] = invalid
    with pytest.raises(ValueError, match="Out-of-order"):
        phase_times(kernel, browser, 6)
    browser[-1]["ms"] = 150
    kernel[0]["epoch_ms"] = invalid
    with pytest.raises(ValueError, match="timing"):
        phase_times(kernel, browser, 6)


def test_frame_must_resolve_before_replaying_the_section():
    trace = _events(0, ("native_load_start", 0), ("camera_change", 1), ("native_load_end", 2), ("section_disc", 4))
    trace[1].update(radius=120, target=[1, 2, 3])
    trace[3].update(camera=120, radius=36)
    scene = dict(discRadius=36, lastDraw=10, camera=dict(radius=120, target=[1, 2, 3]))
    fixed = dict(discRadius=36, lastDraw=20)
    _check_framing(trace, scene, fixed)
    with pytest.raises(ValueError, match="section radius"):
        _check_framing(trace, scene, dict(fixed, discRadius=15))
    trace[1]["ms"] = 3
    with pytest.raises(ValueError, match="Unresolved"):
        _check_framing(trace, scene, fixed)


@pytest.fixture
def switches():
    return {
        "draws": [
            dict(name="A" if i % 2 else "B", controllers=i + 2, bytes=12, staged=[5, 7], ms=i + 1) for i in range(30)
        ],
        "retained": 0,
        "kernel": {"peak_rss": 400},
        "heap": {"closed": 200},
    }


@pytest.mark.parametrize(
    ("profile", "renderer", "outcome", "stages", "error"),
    [
        ("collection-stages", "llvmpipe", "diagnostic", False, "profile"),
        ("collection-budget", "NVIDIA RTX 2080 Ti", "passed", True, "profile"),
        ("collection-budget", "SwiftShader", "passed", False, "renderer"),
        ("collection-stages", "NVIDIA RTX 2080 Ti", "diagnostic", True, "renderer"),
        ("collection-stages", "llvmpipe", "passed", True, "failed"),
        ("collection-budget", "NVIDIA RTX 2080 Ti", "diagnostic", False, "failed"),
    ],
)
def test_software_stages_cannot_substitute_for_hardware(tmp_path, profile, renderer, outcome, stages, error):
    cmd = dict(
        profile=profile,
        state="completed",
        exit_code=0,
        browser_exit_code=0,
        process_cleanup=dict(survivors=[], errors=[]),
    )
    (tmp_path / "command-result.json").write_text(json.dumps(cmd))
    (tmp_path / "baseline-inputs.json").write_text(json.dumps(dict(modules=dict.fromkeys(REQUIRED_MODULES))))
    (tmp_path / "observations.json").write_text(json.dumps(dict(renderer=renderer, outcome=outcome)))
    with pytest.raises(ValueError, match=error):
        _launch(tmp_path, tabs=True, stages=stages)


def test_hp35_gpu_processes_distinguish_historical_and_current_evidence():
    historical = {"gpu_pid": 42}
    _hp35_gpu(historical, required=False)
    with pytest.raises(ValueError, match="Incomplete"):
        _hp35_gpu(historical, required=True)
    current = dict(historical, gpu_processes={"startup": [42], "picked": [42], "closed": [42]})
    _hp35_gpu(current, required=True)
    del current["gpu_processes"]["picked"]
    with pytest.raises(ValueError, match="Incomplete"):
        _hp35_gpu(current, required=False)


@pytest.mark.parametrize("stage", ["startup", "picked", "closed"])
@pytest.mark.parametrize("processes", [[], [43], [42, 43], [42.0]])
def test_hp35_gpu_process_discontinuity_is_rejected(stage, processes):
    samples = {"startup": [42], "picked": [42], "closed": [42]}
    samples[stage] = processes
    with pytest.raises(ValueError, match=stage):
        _hp35_gpu(dict(gpu_pid=42, gpu_processes=samples), required=True)


def test_hp35_vulkan_diagnostic_rejects_other_hardware_lanes(tmp_path):
    folder = tmp_path / "large-1"
    folder.mkdir()
    command = dict(
        profile="scale-baseline",
        state="completed",
        exit_code=0,
        browser_exit_code=0,
        node_runtime=dict(sha256="node"),
        process_cleanup=dict(survivors=[], errors=[]),
        peak_bytes=dict(samples=1, process_rss=1, browser_rss=1, tree_rss=2),
    )
    inputs = dict(modules=dict.fromkeys(REQUIRED_MODULES, ["path", "digest"]), runtime="runtime")
    report = dict(
        outcome="passed",
        chrome="chrome",
        viewport=dict(width=1440, height=1100),
        open=dict(native=dict(renderer="ANGLE (NVIDIA RTX 2080 Ti, OpenGL)")),
    )
    for name, data in (("command-result", command), ("baseline-inputs", inputs), ("observations", report)):
        (folder / f"{name}.json").write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Vulkan renderer for HP35"):
        summarize_hp35(tmp_path, vulkan=True)
    report["open"]["native"]["renderer"] = "ANGLE (NVIDIA RTX 2080 Ti, Vulkan)"
    report["vulkanRoute"] = "angle"
    report["desktop"] = dict(state="visible", width=1920, height=1080, outerWidth=1440, outerHeight=1100, dpr=1)
    report["timing"] = {"runtime": "runtime"}
    (folder / "observations.json").write_text(json.dumps(report))
    visible, _, _ = _launch(folder, tabs=False)
    assert visible["desktop"] == report["desktop"]
    assert visible["vulkan_route"] == "angle"
    report["vulkanRoute"] = "other"
    (folder / "observations.json").write_text(json.dumps(report))
    with pytest.raises(ValueError, match="Vulkan route"):
        _launch(folder, tabs=False)
    report["vulkanRoute"] = "compositor"
    for field, invalid in (("state", "hidden"), ("outerWidth", 0), ("dpr", 2)):
        altered = dict(report, desktop={**report["desktop"], field: invalid})
        (folder / "observations.json").write_text(json.dumps(altered))
        with pytest.raises(ValueError, match="desktop"):
            _launch(folder, tabs=False)
    del report["desktop"]
    (folder / "observations.json").write_text(json.dumps(report))
    headless, _, _ = _launch(folder, tabs=False)
    assert visible != headless


def test_gpu_stage_diagnostics_require_matching_profile_and_renderer(tmp_path):
    cmd = dict(
        profile="collection-gpu-stages",
        state="completed",
        exit_code=0,
        browser_exit_code=0,
        process_cleanup=dict(survivors=[], errors=[]),
    )
    (tmp_path / "command-result.json").write_text(json.dumps(cmd))
    (tmp_path / "baseline-inputs.json").write_text(json.dumps(dict(modules=dict.fromkeys(REQUIRED_MODULES))))
    (tmp_path / "observations.json").write_text(json.dumps(dict(renderer="llvmpipe", outcome="diagnostic")))
    with pytest.raises(ValueError, match="renderer"):
        _launch(tmp_path, tabs=True, stages=True, gpu_stages=True)
    with pytest.raises(ValueError, match="profile"):
        _launch(tmp_path, tabs=True, stages=True)
    with pytest.raises(ValueError, match="profile"):
        _launch(tmp_path, tabs=True)


@pytest.mark.parametrize(
    "fault",
    [
        "route",
        "restart",
        "failure",
        "no_pid",
        "lost",
        "controller",
        "count",
        "selection",
        "event",
        "missing_event",
        "missing_log",
    ],
)
def test_vulkan_receipt_requires_the_same_gpu_and_an_intact_final_surface(tmp_path, fault):
    report = {"vulkanRoute": "angle", "draws": [{"trace": {"target": "A"}}]}
    canvas = dict(view="A", controller="A", lost=False)
    surface = dict(controllers=31, active="A", selected="A", canvases=[canvas], events=[])
    health = dict(route="angle", stage="complete", initial=[887], final=[887], surface=surface)
    source = tmp_path / "tab-health.json"
    source.write_text(json.dumps(health))
    (tmp_path / "contexts.json").write_text("[]")
    assert _tab_gpu(tmp_path, report) == "angle"
    if fault == "route":
        report["vulkanRoute"] = "compositor"
    elif fault == "restart":
        health["final"] = [888]
    elif fault == "failure":
        (tmp_path / "tab-failure.json").write_text("{}")
    elif fault == "missing_log":
        (tmp_path / "contexts.json").unlink()
    elif fault == "no_pid":
        health.update(initial=[], final=[])
    elif fault == "lost":
        canvas["lost"] = True
    elif fault == "controller":
        canvas["controller"] = "B"
    elif fault == "count":
        surface["controllers"] = 30
    elif fault == "selection":
        surface["selected"] = "B"
    else:
        surface["events"].append(dict(type="webglcontextlost", active=False, attached=True))
        if fault == "event":
            (tmp_path / "contexts.json").write_text(json.dumps(surface["events"]))
    source.write_text(json.dumps(health))
    with pytest.raises(ValueError):
        _tab_gpu(tmp_path, report)


def test_cold_stages_follow_the_clicked_tab_and_previous_controller(switches):
    rows = switches["draws"]
    for i, row in enumerate(rows):
        start = 100 * i
        row["trace"] = dict(
            serial=i + 2,
            retired=i + 1,
            target=row["name"],
            host=row["name"],
            click=start,
            start=start + 1,
            created=start + 3,
            load=start + 5,
            loaded=start + 13,
            wait=start + 16,
            drawn=start + 17,
            dispose=start + 21,
            disposed=start + 24,
            active=start + 19,
            sampled=start + 33,
        )
    assert list(tab_intervals(rows))[1] == {
        "click_to_start": 1,
        "start_to_created": 2,
        "created_to_load": 2,
        "load_to_loaded": 8,
        "loaded_to_wait": 3,
        "wait_to_drawn": 1,
        "drawn_to_active": 2,
        "active_to_dispose": 2,
        "dispose_to_disposed": 3,
        "disposed_to_sampled": 9,
        "click_to_active": 19,
    }
    for change in (
        dict(target="A"),
        dict(host="A", target="A"),
        dict(host="C", target="C"),
        dict(serial=2),
        dict(retired=1),
        dict(load=None),
        dict(wait=float("nan")),
        dict(active=202),
        dict(click=100),
    ):
        original = rows[2]["trace"]
        rows[2]["trace"] = {**original, **change}
        with pytest.raises(ValueError, match="switch 3"):
            list(tab_intervals(rows))
        rows[2]["trace"] = original


def test_draw_request_can_arrive_during_the_previous_load(switches):
    row = switches["draws"][0]
    row["trace"] = dict(
        serial=2,
        retired=1,
        host="B",
        target="B",
        click=0,
        start=1,
        created=2,
        load=3,
        received=5,
        loaded=7,
        wait=10,
        drawn=11,
        active=12,
        dispose=13,
        disposed=14,
        sampled=15,
    )
    sample = next(tab_intervals([row]))
    assert sample["loaded_to_received"] == -2
    assert sample["received_to_wait"] == 5
    row["trace"]["prefix"] = [dict(op="layer", start=7, end=8), dict(op="layer", start=9, end=10)]
    assert tab_work_intervals(row) == {
        "click_to_drawn": 11,
        "click_to_sampled": 15,
        "prefix_gaps": 1,
        "prefix_work": 2,
        "op:layer": 2,
    }
    row["trace"]["prefix"][1]["start"] = 7
    with pytest.raises(ValueError, match="operation order"):
        tab_work_intervals(row)
    row["trace"]["received"] = 11
    with pytest.raises(ValueError, match="draw request"):
        next(tab_intervals([row]))


def test_tab_activation_partitions_work_across_draw_request(switches):
    row = switches["draws"][0]
    row["trace"] = dict(
        host="b", target="b", serial=2, retired=1, click=0, start=1, created=2, load=3, loaded=7,
        received=11, wait=18, drawn=22, active=23, dispose=24, disposed=27, sampled=28,
        prefix=[
            dict(op="add_pocket_surface", start=7, end=9),
            dict(op="set_sections", start=10, end=13),
            dict(op="set_sections", start=14, end=15),
            dict(op="label", start=15, end=18),
        ],
    )
    assert next(tab_activation_costs([row])) == dict(
        before_load=3, native_load=4, sections=4, pocket=2, other_handlers=3, gaps=2,
        draw=4, activation=1, click_to_active=23, sections_after_request=3, pocket_after_request=0,
        retirement=3,
    )
    row["trace"]["received"] = 4
    costs = next(tab_activation_costs([row]))
    assert costs["sections_after_request"] == 4 and costs["pocket_after_request"] == 2
    del row["trace"]["received"]
    with pytest.raises(ValueError, match="Missing draw request"):
        next(tab_activation_costs([row]))


def test_nearest_rank_and_distinct_switch_goals(switches):
    stats = cold_switches(switches, BROWSER_LIMIT)
    assert stats["p95_ms"] == 29
    assert stats["median_ms"] == 15.5
    assert stats["target_met"] and stats["within_budget"]
    switches["draws"][0]["ms"] = 1000
    switches["draws"][1]["ms"] = 2000
    slower = cold_switches(switches, BROWSER_LIMIT)
    assert not slower["target_met"] and slower["within_budget"]
    assert not cold_switches(switches, BROWSER_LIMIT + 1)["within_budget"]
    switches["draws"][0].update(bytes=WEBGL_LIMIT + 1, staged=[WEBGL_LIMIT, 1])
    assert not cold_switches(switches, BROWSER_LIMIT)["within_budget"]


@pytest.mark.parametrize(
    "modification",
    [
        {"name": "B"},
        {"controllers": 2},
        {"staged": [12]},
        {"bytes": 11},
        {"ms": float("nan")},
    ],
)
def test_unverified_switch(switches, modification):
    switches["draws"][1].update(modification)
    with pytest.raises(ValueError, match="switch 2"):
        cold_switches(switches, 50)


def test_missing_switches_or_retained_controllers(switches):
    with pytest.raises(ValueError, match="retained"):
        cold_switches(dict(switches, retained=1), 50)
    switches["draws"].pop()
    with pytest.raises(ValueError, match="Missing switches"):
        cold_switches(switches, 50)


def test_source_receiver_cannot_silently_replace_installed_checks(tmp_path, monkeypatch):
    cells = runpy.run_path(str(Path(__file__).with_name("_jupyter_scale_movie.py")))["notebook_cells"]
    for key in ("STUDY", "FIXTURE"):
        monkeypatch.setenv("MOLSYSVIEWER_HP35_" + key, str(tmp_path))
    monkeypatch.delenv("MOLSYSVIEWER_INSTALLED_OBSERVER", raising=False)
    with pytest.raises(KeyError, match="MOLSYSVIEWER_INSTALLED_OBSERVER"):
        cells(tmp_path, {}, trace_mount=True)
    source = cells(tmp_path, {}, trace_mount=True, source=True)[0]
    assert "baseline-inputs.json" in source and "record_loaded" not in source
    for key in ("OBSERVER", "PAIR_RECEIPT"):
        monkeypatch.setenv("MOLSYSVIEWER_INSTALLED_" + key, __file__)
    installed = cells(tmp_path, {}, trace_mount=True)[0]
    assert "checker.record_loaded" in installed and "baseline-inputs.json" not in installed
    for code in (source, installed):
        compile(code, "<HP35 receiver>", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
