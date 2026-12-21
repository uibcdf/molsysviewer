"""Compare a frozen OpenCASTp wall in native WebGPU and WebGL2."""

import argparse
import base64
import json
import time
from hashlib import sha256
from pathlib import Path

import numpy as np

from .rendering_181l import digest

SIZE = 256
WGSL = """
struct Vertex {
    @builtin(position) position: vec4f,
    @location(0) world: vec3f,
    @location(1) @interpolate(flat) triangle: u32,
};
struct Setup { projection: mat4x4f, planes: array<vec4f, 2>, controls: vec4f };
@group(0) @binding(0) var<uniform> setup: Setup;

@vertex fn vertex(@location(0) world: vec3f, @builtin(vertex_index) i: u32) -> Vertex {
    let moved = world + vec3f(setup.controls.x, 0, 0);
    var position = setup.projection * vec4f(moved, 1);
    position.z = 0.5 * (position.z + position.w);
    return Vertex(position, moved, i / 3u + 1u);
}

@fragment fn fragment(input: Vertex) -> @location(0) vec4f {
    for (var i = 0; i < 2; i++) {
        if (setup.controls.y > 0 && dot(vec4f(input.world, 1), setup.planes[i]) > 0) { discard; }
    }
    let pick = input.triangle;
    return vec4f(f32(pick & 255u) / 255, f32(pick >> 8u) / 255, 0, setup.controls.z);
}
"""


def frozen(study):
    geometry = study / "primary/geometry"
    scene = json.loads((study / "scene.json").read_bytes())
    record = json.loads((geometry / "native.json").read_bytes())
    positions = np.fromfile(geometry / "positions.f32le", dtype="<f4").reshape(-1, 3)
    triangles = np.fromfile(geometry / "triangles.u32le", dtype="<u4").reshape(-1, 3)
    for file in ("positions.f32le", "triangles.u32le"):
        if digest(geometry / file) != record["files"][file]:
            raise ValueError(f"Changed native input {file}.")
    vertices = positions[triangles]
    (wall,) = (row for row in record["clipped"] if row["scope"] == "channel-wall")
    planes = np.array(
        [[*row["normal"], -np.dot(row["point"], row["normal"])] for row in wall["planes"] if not row["invert"]],
        dtype="<f4",
    )
    if planes.shape != (2, 4):
        raise ValueError("Expected both outward planes on the archived channel wall.")
    camera = scene["camera"]
    origin, target, up = (np.array(camera[key], dtype=float) for key in ("position", "target", "up"))
    backward = origin - target
    backward /= np.linalg.norm(backward)
    right = np.cross(up, backward)
    right /= np.linalg.norm(right)
    rotation = np.stack((right, np.cross(backward, right), backward))
    view = np.eye(4)
    view[:3, :3], view[:3, 3] = rotation, -rotation @ origin
    scale = 1 / np.tan(camera["fov"] / 2)
    near, far = 1, 250
    perspective = np.array(
        [
            [scale, 0, 0, 0],
            [0, scale, 0, 0],
            [0, 0, (near + far) / (near - far), 2 * near * far / (near - far)],
            [0, 0, -1, 0],
        ]
    )
    matrix = perspective @ view
    return vertices, matrix, planes, wall["owner"]


def _picks(vertices, matrix, planes, pixels, shift, clipped):
    """Independent world-space intersection of pixel rays and source triangles."""
    result = []
    inverse = np.linalg.inv(matrix)
    vertices = vertices.astype(np.float64) + [shift, 0, 0]
    a, b, c = vertices.transpose(1, 0, 2)
    edge1, edge2 = b - a, c - a
    project = vertices @ matrix[:, :3].T + matrix[:, 3]
    if np.any(project[:, :, 3] <= 0):
        raise ValueError("The frozen wall crosses the camera eye.")
    screen = project[:, :, :2] / project[:, :, 3, None]
    lower, upper = screen.min(axis=1) - 1e-7, screen.max(axis=1) + 1e-7
    for x, y in pixels:
        ndc = [(x + 0.5) * 2 / SIZE - 1, 1 - (y + 0.5) * 2 / SIZE]
        relevant = np.flatnonzero(((lower <= ndc) & (upper >= ndc)).all(axis=1))
        if not relevant.size:
            result.append(0)
            continue
        start, end = (inverse @ [*ndc, depth, 1] for depth in (-1, 1))
        origin = start[:3] / start[3]
        direction = end[:3] / end[3] - origin
        left, right = edge1[relevant], edge2[relevant]
        cross = np.cross(direction, right)
        det = np.sum(left * cross, axis=1)
        usable = np.abs(det) > 1e-12
        denominator = np.where(usable, det, 1)
        distance = origin - a[relevant]
        u = np.sum(distance * cross, axis=1) / denominator
        q = np.cross(distance, left)
        v = q @ direction / denominator
        t = np.sum(right * q, axis=1) / denominator
        hit = usable & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0)
        if clipped:
            world = origin + t[:, None] * direction
            hit &= ((world @ planes[:, :3].T + planes[:, 3]) <= 0).all(axis=1)
        candidates = np.flatnonzero(hit)
        result.append(int(relevant[candidates[np.argmin(t[candidates])]] + 1) if candidates.size else 0)
    return result


def _device(wgpu):
    adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
    if adapter.info["vendor_id"] != 0x10DE or adapter.info["adapter_type"] != "DiscreteGPU":
        raise ValueError(f"Expected a physical NVIDIA GPU, received {adapter.info}")
    return adapter.request_device_sync()


def _draws(wgpu, device, vertices, matrix, planes, cases):
    shader = device.create_shader_module(code=WGSL)
    vertex = device.create_buffer_with_data(data=vertices, usage=wgpu.BufferUsage.VERTEX)
    constants = device.create_buffer(size=112, usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
    pipeline = device.create_render_pipeline(
        layout="auto",
        vertex={
            "module": shader,
            "entry_point": "vertex",
            "buffers": [
                {
                    "array_stride": 12,
                    "attributes": [{"format": "float32x3", "offset": 0, "shader_location": 0}],
                }
            ],
        },
        depth_stencil={"format": "depth24plus", "depth_write_enabled": True, "depth_compare": "less"},
        fragment={"module": shader, "entry_point": "fragment", "targets": [{"format": "rgba8unorm"}]},
    )
    uniforms = device.create_bind_group(
        layout=pipeline.get_bind_group_layout(0),
        entries=[
            {"binding": 0, "resource": {"buffer": constants, "offset": 0, "size": 112}},
        ],
    )
    colour = device.create_texture(
        size=(SIZE, SIZE, 1),
        format="rgba8unorm",
        usage=wgpu.TextureUsage.RENDER_ATTACHMENT | wgpu.TextureUsage.COPY_SRC,
    )
    depth = device.create_texture(size=(SIZE, SIZE, 1), format="depth24plus", usage=wgpu.TextureUsage.RENDER_ATTACHMENT)
    results = []
    for shift, clipped, alpha in cases:
        start = time.perf_counter()
        data = np.concatenate((matrix.T.ravel(), planes.ravel(), [shift, clipped, alpha, 0])).astype("<f4")
        device.queue.write_buffer(constants, 0, data)
        encoder = device.create_command_encoder()
        draw = encoder.begin_render_pass(
            color_attachments=[
                {"view": colour.create_view(), "clear_value": (0, 0, 0, 0), "load_op": "clear", "store_op": "store"}
            ],
            depth_stencil_attachment={
                "view": depth.create_view(),
                "depth_clear_value": 1.0,
                "depth_load_op": "clear",
                "depth_store_op": "discard",
            },
        )
        draw.set_pipeline(pipeline)
        draw.set_bind_group(0, uniforms)
        draw.set_vertex_buffer(0, vertex)
        draw.draw(vertices.size // 3)
        draw.end()
        device.queue.submit([encoder.finish()])
        raw = device.queue.read_texture({"texture": colour}, {"bytes_per_row": SIZE * 4}, (SIZE, SIZE, 1))
        results.append((bytes(raw), time.perf_counter() - start))
    return results


def _trajectory_planes(wgpu, device, folder):
    manifest = json.loads((folder / "manifest.json").read_bytes())
    atoms, frames = manifest["atoms"], manifest["structures"]
    path = folder / manifest["arrays"][0]
    expected = dict(
        (name, checksum)
        for checksum, name in (line.split(maxsplit=1) for line in (folder / "SHA256SUMS").read_text().splitlines())
    )
    source_digest = digest(path)
    if source_digest != expected[path.name]:
        raise ValueError("Changed trajectory coordinates.")
    coordinates = np.memmap(path, dtype="<u4", mode="r", shape=(frames, 3, atoms))
    source = device.create_buffer(
        size=coordinates[0].nbytes, usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST
    )
    target = device.create_buffer(
        size=coordinates[0].nbytes, usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
    )
    shader = device.create_shader_module(
        code="""
        @group(0) @binding(0) var<storage, read> source: array<u32>;
        @group(0) @binding(1) var<storage, read_write> destination: array<u32>;
        @compute @workgroup_size(128) fn unpack(@builtin(global_invocation_id) id: vec3u) {
            let n = arrayLength(&source) / 3u;
            let i = id.x;
            if (i >= n) { return; }
            destination[i * 3u] = source[i];
            destination[i * 3u + 1u] = source[n + i];
            destination[i * 3u + 2u] = source[n * 2u + i];
        }
    """
    )
    pipeline = device.create_compute_pipeline(layout="auto", compute={"module": shader, "entry_point": "unpack"})
    bindings = device.create_bind_group(
        layout=pipeline.get_bind_group_layout(0),
        entries=[{"binding": i, "resource": {"buffer": buffer}} for i, buffer in enumerate((source, target))],
    )
    steps = []
    for frame in (0, 5, 9, 5, 0):
        start = time.perf_counter()
        device.queue.write_buffer(source, 0, coordinates[frame])
        encoder = device.create_command_encoder()
        command = encoder.begin_compute_pass()
        command.set_pipeline(pipeline)
        command.set_bind_group(0, bindings)
        command.dispatch_workgroups((atoms + 127) // 128)
        command.end()
        device.queue.submit([encoder.finish()])
        raw = bytes(device.queue.read_buffer(target))
        elapsed = time.perf_counter() - start
        if raw != coordinates[frame].T.tobytes():
            raise ValueError(f"Native WebGPU changed coordinates or atom order in frame {frame}.")
        steps.append({"frame": frame, "seconds_upload_compute_readback": elapsed, "sha256": sha256(raw).hexdigest()})
    return {
        "atoms": atoms,
        "source_sha256": source_digest,
        "bytes_per_frame": source.size,
        "buffers_reused": True,
        "steps": steps,
    }


def run(study, output, scale):
    import wgpu

    vertices, matrix, planes, owner = frozen(study)
    cases = [(0, False, 1), (0, True, 0.58), (4, True, 0.58)]
    device = _device(wgpu)
    adapter = dict(device.adapter_info)
    drawn = _draws(wgpu, device, vertices, matrix, planes, cases)
    device.destroy()
    recovered = _device(wgpu)
    trajectory = []
    try:
        (replay,) = _draws(wgpu, recovered, vertices, matrix, planes, [cases[1]])
        if dict(recovered.adapter_info) != adapter or replay[0] != drawn[1][0]:
            raise ValueError("A fresh physical device changed the clipped wall.")
        if scale is not None:
            trajectory = [_trajectory_planes(wgpu, recovered, scale / case) for case in ("large", "xlarge")]
    finally:
        recovered.destroy()
    output.mkdir()
    record = {
        "owner": owner,
        "triangles": len(vertices),
        "adapter": adapter,
        "wgpu": wgpu.__version__,
        "destroy_recreate_identical": True,
        "cases": [],
        "trajectory_buffers": trajectory,
    }
    for index, ((shift, clipped, alpha), (raw, seconds)) in enumerate(zip(cases, drawn, strict=True)):
        (output / f"{index}.rgba").write_bytes(raw)
        channels = np.frombuffer(raw, dtype=np.uint8).reshape(SIZE, SIZE, 4)
        ids = channels[:, :, 0].astype("uint32") + channels[:, :, 1].astype("uint32") * 256
        visible = ids != 0
        if not visible.any() or np.unique(channels[:, :, 3][visible]).tolist() != [round(alpha * 255)]:
            raise ValueError("Unexpected coverage or alpha in the physical draw.")
        pixels = [(x, y) for y in range(1, SIZE, 3) for x in range(1, SIZE, 3)]
        expected = _picks(vertices, matrix, planes, pixels, shift, clipped)
        actual = [int(ids[y, x]) for x, y in pixels]
        mismatches = []
        for (x, y), reference, picked in zip(pixels, expected, actual, strict=True):
            if reference == picked:
                continue
            # Eight fractional raster positions cover a narrow band around
            # hardware edge quantization on an eight-bit subpixel grid.
            d = 1 / 128
            neighbourhood = [(x + ox, y + oy) for ox in (-d, 0, d) for oy in (-d, 0, d)]
            if picked not in _picks(vertices, matrix, planes, neighbourhood, shift, clipped):
                raise ValueError(
                    f"Wall pick at {(x, y)}: GPU {picked}, CPU {reference} at {shift} Å with clip={clipped}."
                )
            mismatches.append([x, y, reference, picked])
        if sum(a != 0 for a in actual) < 20:
            raise ValueError("The source mesh occupies too few independent ray samples.")
        record["cases"].append(
            {
                "shift_angstrom": shift,
                "clipped": clipped,
                "alpha": alpha,
                "seconds_gpu_submit_readback": seconds,
                "pixels": int(visible.sum()),
                "independent_picks": len(actual),
                "wall_picks": sum(a != 0 for a in actual),
                "sha256": sha256(raw).hexdigest(),
                "subpixel_edge_disagreements": mismatches,
            }
        )
    browser = {
        "vertices": base64.b64encode(vertices.tobytes()).decode(),
        "matrix": matrix.T.ravel().tolist(),
        "planes": planes.ravel().tolist(),
        "size": SIZE,
        "cases": cases,
        "wgsl": WGSL,
    }
    (output / "comparison-input.json").write_text(json.dumps(browser))
    (output / "native.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--scale", type=Path, help="Root of the archived HP35 large and xlarge fixture directories")
    run(**vars(parser.parse_args()))
