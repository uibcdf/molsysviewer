from __future__ import annotations

from concurrent.futures import Future
from typing import Any, Callable, Mapping

import numpy as np

from ..._private.python_snippets import python_call, python_state_fragment
from ..._pyunitwizard import puw
from ...figures import FigureSpec
from ._replay import replay_header
from .comparison_tabs import compare_tab, list_comparison_tabs

_POSE_UNITS = {"camera_length": "angstrom", "coordinates": "angstrom", "box": "angstrom", "time": "ps"}


def _section(view: Any, content: Mapping[str, Any], action: str):
    tag = content.get("tag")
    if not isinstance(tag, str) or not tag.strip():
        raise ValueError(f"{action} requires a non-empty section tag.")
    section = view._scene_objects.get(("section", tag.strip()))
    if section is None:
        raise ValueError(f"No section found with tag {tag!r}.")
    return section


def _vector(content: Mapping[str, Any], key: str) -> list[float]:
    raw = content.get(key)
    if not isinstance(raw, (list, tuple)) or len(raw) != 3:
        raise ValueError(f"{key} must be a 3-element vector.")
    return [float(value) for value in raw]


def _point_quantity(content: Mapping[str, Any]):
    raw = content.get("point")
    if isinstance(raw, Mapping):
        magnitude = raw.get("magnitude")
        unit = raw.get("unit")
        if not isinstance(unit, str) or not unit.strip():
            raise ValueError("point.unit must be a non-empty unit string.")
        if not isinstance(magnitude, (list, tuple)) or len(magnitude) != 3:
            raise ValueError("point.magnitude must be a 3-element vector.")
        return puw.quantity([float(value) for value in magnitude], unit.strip())
    return puw.quantity(_vector(content, "point"), "nm")


def toggle_background(view: Any, content: Mapping[str, Any]) -> None:
    if "mode" not in content:
        view._send({"op": "toggle_background"})
        return
    view.scene.set_background(content["mode"])


def reset_view(view: Any, content: Mapping[str, Any]) -> None:
    del content
    view.camera.reset(skip_digestion=True)


def toggle_spin(view: Any, content: Mapping[str, Any]) -> None:
    if "enabled" not in content:
        view._send({"op": "toggle_spin"})
        return
    view.scene.spin(enabled=bool(content["enabled"]))


def toggle_swing(view: Any, content: Mapping[str, Any]) -> None:
    if "enabled" not in content:
        view._send({"op": "toggle_swing"})
        return
    view.scene.swing(enabled=bool(content["enabled"]))


def set_camera_mode(view: Any, content: Mapping[str, Any]) -> None:
    view.scene.set_projection(str(content.get("mode") or "perspective"))


def set_trajectory_comparison(view: Any, content: Mapping[str, Any]) -> None:
    index = content["structure_index"]
    sync_cameras = content.get("sync_cameras", True)
    comparison = view._trajectory_comparison
    if "comparison_revision" in content:
        _require_current_comparison(view, content)
    if index is not None and comparison and "reference" in comparison:
        if index != comparison["structure_index"]:
            raise ValueError("The reference structure changed. Update the active comparison.")
        if type(sync_cameras) is not bool:
            raise ValueError("Choose whether to synchronize the two cameras.")
        view.update_structure_comparison(sync_cameras=sync_cameras)
    else:
        view.set_trajectory_comparison(index, sync_cameras=sync_cameras)


def _require_current_comparison(view, content):
    revision = content.get("comparison_revision")
    if type(revision) is not int or revision != view._trajectory_comparison_revision:
        raise ValueError("The comparison changed. Review the current reference and try again.")


def update_structure_comparison(view: Any, content: Mapping[str, Any]) -> None:
    _require_current_comparison(view, content)
    pairs, representation = content.get("reference_atom_pairs"), content.get("representation")
    if not isinstance(pairs, list) or not isinstance(representation, str):
        raise ValueError("Choose a right representation and provide a list of atom pairs.")
    view.update_structure_comparison(reference_atom_pairs=pairs, representation=representation)


def set_fog(view: Any, content: Mapping[str, Any]) -> None:
    view.scene.set_fog(
        enabled=bool(content.get("enable", True)),
        intensity=float(content.get("intensity", 0.15)),
    )


def create_section_from_selection(view: Any, content: Mapping[str, Any]) -> None:
    if view._molsys is None:
        raise ValueError("create_section_from_selection requires a loaded molecular system.")
    atom_indices = list(view.active_selection.atom_indices)
    if not atom_indices:
        raise ValueError("create_section_from_selection requires a non-empty active selection.")

    from molsysmt.structure import get_center

    center = get_center(
        view._molsys,
        selection=atom_indices,
        structure_indices=[view.current_structure_index],
        syntax="MolSysMT",
        skip_digestion=True,
    )
    center_nm = np.squeeze(np.asarray(puw.get_value(center, to_unit="nm"), dtype=float))
    if center_nm.ndim == 2:
        center_nm = center_nm.mean(axis=0)

    raw_forward = content.get("camera_forward")
    normal = (
        np.asarray(raw_forward, dtype=float)
        if isinstance(raw_forward, (list, tuple)) and len(raw_forward) == 3
        else np.asarray([0.0, 0.0, -1.0], dtype=float)
    )
    norm = float(np.linalg.norm(normal))
    if norm < 1e-10:
        raise ValueError("camera_forward must be a non-zero vector.")
    view.scene.add_section(
        point=puw.quantity(center_nm.tolist(), "nm"),
        normal=(normal / norm).tolist(),
    )


def set_section_visibility(view: Any, content: Mapping[str, Any]) -> None:
    section = _section(view, content, "set_section_visibility")
    visible = content.get("visible")
    hidden = content.get("hidden")
    if visible is not None:
        target_visible = bool(visible)
    elif hidden is not None:
        target_visible = not bool(hidden)
    else:
        target_visible = not section.visible
    (section.show if target_visible else section.hide)(skip_digestion=True)


def set_section_point(view: Any, content: Mapping[str, Any]) -> None:
    _section(view, content, "set_section_point").set_point(_point_quantity(content))


def set_section_normal(view: Any, content: Mapping[str, Any]) -> None:
    _section(view, content, "set_section_normal").set_normal(_vector(content, "normal"))


def set_section_invert(view: Any, content: Mapping[str, Any]) -> None:
    _section(view, content, "set_section_invert").set_invert(bool(content.get("invert", False)))


def remove_section(view: Any, content: Mapping[str, Any]) -> None:
    _section(view, content, "remove_section").delete(skip_digestion=True)


def _figure_python(spec: FigureSpec) -> str:
    lines = ["from molsysviewer import FigureSpec", "spec = " + python_call("FigureSpec", kwargs=spec.info())]
    if spec.camera_snapshot is not None:
        lines.append("view.set_camera_snapshot(spec.camera_snapshot)")
    lines.append("view.set_figure_spec(spec)")
    return "\n".join(lines)


def _comparison_python(pose):
    comparison = pose.get("trajectory_comparison")
    if (
        not comparison
        or not pose.get("camera")
        or (not comparison["sync_cameras"] and not comparison.get("reference_camera"))
    ):
        raise ValueError("Open a live comparison to capture both viewpoints before copying.")
    return python_state_fragment(
        view={
            "camera": pose["camera"],
            "structure_index": pose["structure_index"],
            "picking_level": pose.get("picking_level", "group"),
            "trajectory_comparison": comparison,
        }
    )


def copy_comparison_python(view: Any, content: Mapping[str, Any]) -> str | Future:
    revision = content.get("comparison_revision")
    if view._trajectory_comparison is None or (
        ("request_id" in content or "comparison_revision" in content)
        and (type(revision) is not int or revision != view._trajectory_comparison_revision)
    ):
        raise ValueError("The comparison changed. Open the current comparison before copying.")

    def render(pose):
        return replay_header(view, units=_POSE_UNITS) + _comparison_python(pose)

    if "request_id" not in content:
        return render(view._export_view_state())
    return _copy_live_python(view, content, render)


def copy_figure_python(view: Any, content: Mapping[str, Any]) -> str | Future:
    from ...figures import _workbench_figure_spec

    def render(pose):
        spec = _workbench_figure_spec(view, camera_snapshot=pose.get("camera"))
        header = replay_header(view, units={**_POSE_UNITS, "scale": "dimensionless"})
        if "trajectory_comparison" in pose:
            command = _comparison_python(pose)
        else:
            command = python_call("view.player.go_to_structure", (pose["structure_index"],))
        return header + command + "\n" + _figure_python(spec)

    if "request_id" not in content:
        return render(view._export_view_state())
    return _copy_live_python(view, content, render)


def copy_camera_python(view: Any, content: Mapping[str, Any]) -> str | Future:
    from ..visual_capture import _camera

    if view._trajectory_comparison is not None:
        raise ValueError("A comparison has two cameras. Save a session to keep both or close the comparison first.")

    def render(snapshot):
        return python_call("view.camera.set_snapshot", (snapshot,))

    if "request_id" not in content:
        snapshot = view.camera.get_snapshot()
        if not snapshot:
            raise ValueError("Open a live canvas to capture its camera before copying.")
        return render(_camera(snapshot))
    return _copy_live_python(view, content, lambda pose: render(pose["camera"]))


def _copy_live_python(view: Any, content: Mapping[str, Any], render: Callable[[dict], str]) -> Future:
    """Use the originating canvas for Studio, even before passive camera telemetry arrives."""
    from ..visual_capture import finish_live_capture, prepare_live_capture, schedule_capture_expiry, send_live_capture

    captured, ticket = prepare_live_capture(view, timeout=10.0, endpoint_id=content.get("_capture_endpoint_id"))
    schedule_capture_expiry(view, ticket)
    result = Future()

    def completed(future):
        if not result.set_running_or_notify_cancel():
            return
        try:
            reply = future.result()
            with view._system_edits._locked():
                state = finish_live_capture(view, captured, reply).state
                code = render(state["view"])
        except Exception as error:
            result.set_exception(error)
        else:
            result.set_result(code)

    ticket.future.add_done_callback(completed)
    send_live_capture(view, ticket, protocol_version=captured.protocol_version)
    return result


def set_figure_spec(view: Any, content: Mapping[str, Any]) -> None:
    preset = str(content.get("figure_preset") or "publication-light")
    background = "dark" if "dark" in preset else "white"
    if "transparent" in content.get("figure_variants", []):
        background = "transparent"
    view.set_figure_spec(
        FigureSpec(
            preset=preset,
            scale=float(content.get("figure_scale", 2.0)),
            background=content.get("figure_background", background),
            illumination=content.get("figure_illumination"),
        ),
        skip_digestion=True,
    )


def export_html(view: Any, content: Mapping[str, Any]) -> None:
    if callable(getattr(view.widget, "publish_download", None)):
        view._request_remote_html_download()
    else:
        request_id = content.get("request_id")
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("export_html requires a frontend download request_id.")
        view._transmit_widget_message(
            {
                "op": "html_export_ready",
                "request_id": request_id,
                "filename": "molsysviewer.html",
                "html": view._build_download_html(),
            }
        )


def download_image(view: Any, content: Mapping[str, Any]) -> None:
    del content
    view._request_remote_image_download()


HANDLERS = {
    "reset_view": reset_view,
    "toggle_background": toggle_background,
    "toggle_spin": toggle_spin,
    "toggle_swing": toggle_swing,
    "set_camera_mode": set_camera_mode,
    "set_trajectory_comparison": set_trajectory_comparison,
    "update_structure_comparison": update_structure_comparison,
    "list_comparison_tabs": list_comparison_tabs,
    "compare_tab": compare_tab,
    "set_fog": set_fog,
    "create_section_from_selection": create_section_from_selection,
    "set_section_visibility": set_section_visibility,
    "set_section_point": set_section_point,
    "set_section_normal": set_section_normal,
    "set_section_invert": set_section_invert,
    "remove_section": remove_section,
    "set_figure_spec": set_figure_spec,
    "copy_figure_python": copy_figure_python,
    "copy_camera_python": copy_camera_python,
    "copy_comparison_python": copy_comparison_python,
    "download_image": download_image,
    "export_html": export_html,
}
