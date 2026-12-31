"""Actual native chemistry and lifetime controls for the bounded Mol* build seam."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "molsysviewer/js"


_REVIEW_TARGETS = {
    "component-cache": "lib/mol-model-formats/structure/basic/properties.js",
    "image-assets": "lib/mol-canvas3d/passes/smaa.js",
    "image-illumination": "lib/mol-canvas3d/passes/tracing.js",
    "picking-readiness": "lib/mol-canvas3d/helper/pick-helper.js",
    "pick-fence": "lib/mol-canvas3d/passes/pick.js",
    "pick-linking": "lib/mol-canvas3d/helper/shader-manager.js",
    "hover-target": "lib/mol-canvas3d/helper/interaction-events.js",
    "animation-variants": "lib/mol-gl/shader/chunks/common-animation.glsl.js",
    "cylinder-interior": "lib/mol-gl/shader/cylinders.frag.js",
    "cylinder-near": "lib/mol-gl/shader/cylinders.vert.js",
    "clip-state": "lib/mol-gl/webgl/render-item.js",
    "section-progress": "lib/mol-plugin-state/manager/structure/component.js",
    "pending-programs": "lib/mol-gl/webgl/resources.js",
    "marking-preparation": "lib/mol-canvas3d/passes/marking.js",
    "marking-depth": "lib/mol-gl/shader/chunks/apply-marking.glsl.js",
    "depth-levels": "lib/mol-canvas3d/passes/hi-z.js",
}


def test_reviewed_readers_cover_their_native_inputs():
    def files(name):
        return set(json.loads((JS / "scripts" / f"reviewed-{name}.json").read_text(encoding="utf-8"))["files"])

    assert files("image-illumination") == {
        "lib/mol-canvas3d/passes/image.js",
        "lib/mol-canvas3d/passes/illumination.js",
        "lib/mol-canvas3d/passes/tracing.js",
        "lib/mol-plugin/util/viewport-screenshot.js",
    }
    assert files("image-assets") == {
        "lib/mol-canvas3d/passes/image.js",
        "lib/mol-canvas3d/passes/draw.js",
        "lib/mol-canvas3d/passes/marking.js",
        "lib/mol-canvas3d/passes/postprocessing.js",
        "lib/mol-canvas3d/passes/smaa.js",
        "lib/mol-gl/webgl/texture.js",
    }
    pick_sources = {
        "lib/mol-canvas3d/helper/pick-helper.js",
        "lib/mol-canvas3d/passes/pick.js",
    }
    assert files("picking-readiness") == pick_sources | {"lib/mol-canvas3d/camera/util.js"}
    assert files("pick-fence") == pick_sources | {
        "lib/mol-canvas3d/helper/ray-helper.js",
        "lib/mol-canvas3d/helper/interaction-events.js",
    }
    assert files("hover-target") == pick_sources | {
        "lib/mol-canvas3d/helper/interaction-events.js",
        "lib/mol-canvas3d/canvas3d.js",
        "lib/mol-util/input/input-observer.js",
    }
    assert files("pick-linking") == {
        "lib/mol-canvas3d/canvas3d.js",
        "lib/mol-canvas3d/helper/shader-manager.js",
        "lib/mol-gl/webgl/program.js",
        "lib/mol-gl/webgl/resources.js",
    }
    assert files("animation-variants") == {
        "lib/mol-geo/geometry/animation.js",
        "lib/mol-geo/geometry/wiggle-data.js",
        "lib/mol-gl/renderable/schema.js",
        "lib/mol-gl/shader-code.js",
        "lib/mol-gl/shader/chunks/common-animation.glsl.js",
        "lib/mol-gl/webgl/render-item.js",
        "lib/mol-gl/webgl/resources.js",
    }
    assert files("cylinder-interior") == {
        _REVIEW_TARGETS["cylinder-interior"],
        "lib/mol-gl/shader/cylinders.vert.js",
        "lib/mol-gl/shader/chunks/common-clip.glsl.js",
        "lib/mol-gl/shader-code.js",
        "lib/mol-gl/renderer.js",
        "lib/mol-geo/geometry/cylinders/cylinders.js",
    }
    assert files("cylinder-near") == files("cylinder-interior") | {
        "lib/mol-canvas3d/camera.js",
        "lib/mol-gl/shader/chunks/assign-clipping-varying.glsl.js",
    }
    assert files("section-progress") == {
        _REVIEW_TARGETS["section-progress"],
        "lib/mol-state/state.js",
        "lib/mol-state/state/builder.js",
        "lib/mol-task/execution/observable.js",
        "lib/mol-task/util/scheduler.js",
        "lib/mol-plugin/util/task-manager.js",
        "lib/mol-plugin-state/transforms/representation.js",
        "lib/mol-repr/structure/units-representation.js",
    }
    geometries = {
        "mesh",
        "points",
        "spheres",
        "cylinders",
        "text",
        "lines",
        "direct-volume",
        "image",
        "texture-mesh",
        "merged",
    }
    assert files("clip-state") == {
        _REVIEW_TARGETS["clip-state"],
        "lib/mol-gl/renderable.js",
        "lib/mol-gl/renderable/schema.js",
        "lib/mol-geo/geometry/base.js",
        "lib/mol-util/clip.js",
        "lib/mol-util/value-cell.js",
        "lib/mol-gl/render-object.js",
        "lib/mol-gl/webgl/program.js",
        *(f"lib/mol-gl/renderable/{name}.js" for name in geometries),
    }
    shared = {"lib/mol-canvas3d/canvas3d.js", "lib/mol-gl/webgl/context.js", "lib/mol-gl/webgl/resources.js"}
    assert files("pending-programs") == shared | {
        "lib/mol-canvas3d/helper/shader-manager.js",
        "lib/mol-gl/webgl/program.js",
        "lib/mol-gl/webgl/render-item.js",
        "lib/mol-util/reference-cache.js",
    }
    assert files("depth-levels") == shared | {_REVIEW_TARGETS["depth-levels"]}
    assert files("marking-depth") == {
        _REVIEW_TARGETS["marking-depth"],
        "lib/mol-gl/renderer.js",
        "lib/mol-canvas3d/passes/marking.js",
        "lib/mol-gl/shader-code.js",
        "lib/mol-gl/shader/chunks/common.glsl.js",
        "lib/mol-gl/shader/chunks/common-frag-params.glsl.js",
    }
    assert files("marking-preparation") == shared | {
        "lib/mol-canvas3d/passes/draw.js",
        "lib/mol-canvas3d/passes/marking.js",
        "lib/mol-gl/compute/util.js",
        "lib/mol-gl/webgl/program.js",
        "lib/mol-gl/webgl/render-item.js",
        "lib/mol-util/reference-cache.js",
    }


def _reviewed_checkout(tmp_path):
    scripts = tmp_path / "scripts"
    shutil.copytree(JS / "scripts", scripts)
    provider = JS / "node_modules/molstar"
    native = tmp_path / "node_modules/molstar"
    native.mkdir(parents=True)
    shutil.copy2(provider / "package.json", native / "package.json")
    version = json.loads((provider / "package.json").read_text(encoding="utf-8"))["version"]
    assert {p.stem.removeprefix("reviewed-") for p in scripts.glob("reviewed-*.json")} == set(_REVIEW_TARGETS)
    for name, target in _REVIEW_TARGETS.items():
        review = json.loads((scripts / f"reviewed-{name}.json").read_text(encoding="utf-8"))
        assert review["issue"] and review["version"] == version and target in review["files"]
        for file, digest in review["files"].items():
            assert hashlib.sha256((provider / file).read_bytes()).hexdigest() == digest
            (native / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(provider / file, native / file)
    return native


@pytest.mark.parametrize(
    "boundary,fault",
    [
        ("image-assets", "none"),
        ("depth-levels", "conflict"),
        ("marking-preparation", "duplicate_anchor"),
        ("marking-depth", "duplicate_anchor"),
        ("animation-variants", "missing_target"),
        ("animation-variants", "duplicate_target"),
    ]
    + [(name, fault) for name in _REVIEW_TARGETS for fault in ("digest", "missing", "substitution", "after_setup")],
)
def test_build_guards_reviewed_native_inputs(tmp_path, fault, boundary):
    """Check lazy inputs at setup and actual resolved files on load."""
    node = shutil.which("node")
    assert node is not None
    native = _reviewed_checkout(tmp_path)
    victim = native / _REVIEW_TARGETS[boundary]
    entry = tmp_path / "entry.js"
    entry.write_text("export const control = 1;\n")
    extra = ""
    if fault == "digest":
        victim.write_text(victim.read_text(encoding="utf-8") + "\n// Changed.\n", encoding="utf-8")
    elif fault == "missing":
        victim.unlink()
    elif fault == "duplicate_target":
        adapter = tmp_path / "scripts/molstar/animation-variants.mjs"
        adapter.write_text(
            adapter.read_text(encoding="utf-8") + "\nanimationVariants.push(animationVariants[0]);\n",
            encoding="utf-8",
        )
    elif fault in ("conflict", "duplicate_anchor", "missing_target"):
        manifest = tmp_path / "scripts" / f"reviewed-{boundary}.json"
        review = json.loads(manifest.read_text(encoding="utf-8"))
        if fault == "missing_target":
            del review["files"]["lib/mol-gl/renderable/schema.js"]
        elif fault == "conflict":
            review["files"]["lib/mol-gl/webgl/resources.js"] = "0" * 64
        else:
            entry = victim
            target = _REVIEW_TARGETS[boundary]
            anchor = {
                "marking-preparation": "export class MarkingPass {",
                "marking-depth": (
                    "    if (uMarkingDepthTest) {\n"
                    "        float markingDepth = unpackRGBAToDepthWithAlpha("
                    "texture2D(tDepth, gl_FragCoord.xy / uDrawingBufferSize)).x;"
                ),
            }[boundary]
            source = victim.read_text(encoding="utf-8")
            assert source.count(anchor) == 1
            victim.write_text(source + f"\n/*\n{anchor}\n*/\n", encoding="utf-8")
            digest = hashlib.sha256(victim.read_bytes()).hexdigest()
            # Keep overlapping reviews consistent so the build reaches the edit.
            for path in manifest.parent.glob("reviewed-*.json"):
                if path == manifest:
                    continue
                current = json.loads(path.read_text(encoding="utf-8"))
                if target in current["files"]:
                    current["files"][target] = digest
                    path.write_text(json.dumps(current), encoding="utf-8")
            review["files"][target] = digest
        manifest.write_text(json.dumps(review), encoding="utf-8")
    elif fault == "substitution":
        entry = tmp_path / "second/node_modules/molstar" / _REVIEW_TARGETS[boundary]
        entry.parent.mkdir(parents=True)
        shutil.copy2(victim, entry)
    elif fault == "after_setup":
        entry = victim
        extra = (
            ', { name: "change", setup(b) { b.onStart(() => appendFile('
            + json.dumps(str(victim))
            + ', "// changed")); } }'
        )
    output = tmp_path / "output.js"
    builder = tmp_path / "build.mjs"
    builder.write_text(
        f"import {{ build }} from {json.dumps((JS / 'node_modules/esbuild/lib/main.js').as_uri())};\n"
        'import { appendFile } from "node:fs/promises";\n'
        'import { molstarCompatibilityPlugin } from "./scripts/molstar-compatibility.mjs";\n'
        f"await build({{ entryPoints: [{json.dumps(str(entry))}], outfile: {json.dumps(str(output))}, "
        f"bundle: true, plugins: [molstarCompatibilityPlugin(){extra}] }});\n"
    )
    result = subprocess.run([node, str(builder)], capture_output=True, text=True, timeout=30)
    if fault == "none":
        assert result.returncode == 0, result.stdout + result.stderr
        assert output.is_file()
    else:
        assert result.returncode != 0
        assert not output.exists()
        if fault in ("digest", "after_setup"):
            assert f"{boundary} source differs" in result.stderr
        if fault == "substitution":
            assert "Unexpected Mol* provider" in result.stderr
        if fault == "conflict":
            assert "Conflicting Mol* reviews" in result.stderr
        if fault == "duplicate_anchor":
            assert "did not match exactly once" in result.stderr
        if fault == "missing_target":
            assert "Missing Mol* animation-variants review target" in result.stderr
        if fault == "duplicate_target":
            assert "Duplicate Mol* animation-variants review target" in result.stderr


def test_cylinder_backports_share_caps_and_preserve_native_depth():
    """Verify proxy coverage and analytical rejection in the actual 5.13.1 build."""
    node = shutil.which("node")
    assert node is not None
    program = """
        import { build } from 'esbuild';
        import { molstarCompatibilityPlugin } from './scripts/molstar-compatibility.mjs';
        const result = await build({
            stdin: {
                contents: "export * from 'molstar/lib/mol-gl/shader/cylinders.frag.js';" +
                          "export * from 'molstar/lib/mol-gl/shader/cylinders.vert.js';",
                resolveDir: process.cwd()
            },
            bundle: true, write: false, format: 'esm', plugins: [molstarCompatibilityPlugin()]
        });
        const url = 'data:text/javascript;base64,' + Buffer.from(result.outputFiles[0].contents).toString('base64');
        process.stdout.write(JSON.stringify(await import(url)));
    """
    built = json.loads(subprocess.check_output([node, "--input-type=module", "-e", program], cwd=JS, timeout=30))
    vertex = built["cylinders_vert"]
    assert "if (gl_Position.z < -gl_Position.w) { gl_Position.z = -gl_Position.w; }" in " ".join(vertex.split())
    assert "mvPosition.z -=" not in vertex
    shader = built["cylinders_frag"]
    assert "if (fragmentDepth < 0.0) discard;" in shader
    assert "if (fragmentDepth > 1.0) discard;" in shader
    block = shader[
        shader.index("    if (uDoubleSided || solidInterior || depthBack)") : shader.index("\n}\n\nvoid main()")
    ]
    assert block.count("inside = fragmentDepth > 0.0;") == 3
    assert block.index("if (!inside)") < block.index("if (topCap") < block.index("if (inside)")
    assert block.count("solidInteriorCap(") == block.count("solidInteriorBackCap(") == 1
    assert hashlib.sha256((block + "\n").encode()).hexdigest() == (
        "3f67da21a2e31df431d4d4fb229a1e10c5124c1dcefe1a80fb50e91c45295ec7"
    )


def test_component_cache_repair_preserves_native_chemistry_and_releases_inputs(tmp_path):
    """Only the weak cache releases tables/buffers; both native readers agree."""
    node = shutil.which("node")
    assert node is not None
    builder = tmp_path / "build.mjs"
    builder.write_text(
        f"import {{ build }} from {json.dumps((JS / 'node_modules/esbuild/lib/main.js').as_uri())};\n"
        f"import {{ molstarCompatibilityPlugin }} from "
        f"{json.dumps((JS / 'scripts/molstar-compatibility.mjs').as_uri())};\n"
        'import { writeFile } from "node:fs/promises";\n'
        "const adapted = process.argv[2] === 'adapted';\n"
        "const result = await build({ entryPoints: [process.argv[3]], outfile: process.argv[4],\n"
        '  absWorkingDir: process.argv[5], nodePaths: [process.argv[5] + "/node_modules"],\n'
        '  bundle: true, platform: "node", format: "esm", metafile: true,\n'
        "  plugins: adapted ? [molstarCompatibilityPlugin()] : [] });\n"
        'await writeFile(process.argv[4] + ".inputs.json", JSON.stringify(result.metafile.inputs));\n',
        encoding="utf-8",
    )
    results = {}
    for variant in ["native", "adapted"]:
        output = tmp_path / f"{variant}.mjs"
        build = subprocess.run(
            [node, str(builder), variant, str(JS / "tests/fixtures/molstar-component-cache.mjs"), str(output), str(JS)],
            cwd=JS,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert build.returncode == 0, build.stdout + build.stderr
        inputs = json.loads(Path(str(output) + ".inputs.json").read_text(encoding="utf-8"))
        native_inputs = [(JS / name).resolve() for name in inputs if "molstar/" in name]
        assert native_inputs, "The native control must actually include Mol*."
        assert all(path.is_relative_to(JS / "node_modules/molstar") for path in native_inputs)
        observed = subprocess.run(
            [node, "--expose-gc", str(output)],
            cwd=JS,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert observed.returncode == 0, observed.stdout + observed.stderr
        results[variant] = json.loads(observed.stdout)

    assert results["adapted"]["summaries"] == results["native"]["summaries"]
    released = [{"data": False, "table": False, "bytes": 0}] * 30
    pinned = [{"data": True, "table": True, "bytes": 256 * 1024}] * 30
    for category in ("absent", "empty", "populated"):
        assert results["native"]["retained"][category] == (released if category == "populated" else pinned)
        assert results["adapted"]["retained"][category] == released


def test_native_probe_alias_overrides_an_unqualified_ancestor(tmp_path):
    """An out-of-package entry must consume the explicitly requested real Mol*."""
    node = shutil.which("node")
    assert node is not None
    provider = JS / "node_modules/molstar"
    version = json.loads((provider / "package.json").read_text(encoding="utf-8"))["version"]
    foreign = tmp_path / "node_modules/molstar"
    foreign.mkdir(parents=True)
    (foreign / "package.json").write_text(json.dumps({"name": "molstar", "version": "99.0.0"}), encoding="utf-8")
    fault = foreign / "lib/mol-model-formats/structure/basic/properties.js"
    fault.parent.mkdir(parents=True)
    fault.write_text('throw new Error("UNQUALIFIED_NATIVE_SELECTED");\n', encoding="utf-8")
    entry = tmp_path / "probe.mjs"
    entry.write_text(
        'import { getChemicalComponentMap } from "molstar/lib/mol-model-formats/structure/basic/properties";\n'
        "console.log(typeof getChemicalComponentMap);\n",
        encoding="utf-8",
    )
    output = tmp_path / "qualified.cjs"
    built = subprocess.run(
        [node, str(JS / "scripts/build-molstar-probe.mjs"), str(entry), str(provider), str(output), version],
        cwd=JS,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert built.returncode == 0, built.stdout + built.stderr
    evidence = json.loads(Path(str(output) + ".inputs.json").read_text(encoding="utf-8"))
    assert evidence["provider"]["root"] == str(provider.resolve())
    assert evidence["provider"]["version"] == version
    assert evidence["native_inputs"]
    for name, digest in evidence["native_inputs"].items():
        path = Path(name)
        assert path.is_relative_to(provider.resolve())
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    observed = subprocess.run([node, str(output)], capture_output=True, text=True, timeout=30)
    assert observed.returncode == 0, observed.stdout + observed.stderr
    assert observed.stdout.strip() == "function"


@pytest.mark.parametrize("fault", ["version", "origin"])
def test_native_probe_refuses_unqualified_inputs_before_emitting(tmp_path, fault):
    """Identity faults fail closed and leave no supposedly qualified executable."""
    node = shutil.which("node")
    assert node is not None
    provider = JS / "node_modules/molstar"
    version = json.loads((provider / "package.json").read_text(encoding="utf-8"))["version"]
    foreign = tmp_path / "foreign"
    foreign.mkdir()
    (foreign / "package.json").write_text(json.dumps({"name": "molstar", "version": "99.0.0"}), encoding="utf-8")
    module = foreign / "foreign.js"
    module.write_text('export const fault = "foreign provider";\n', encoding="utf-8")
    entry = tmp_path / "probe.mjs"
    entry.write_text(
        'export { getChemicalComponentMap } from "molstar/lib/mol-model-formats/structure/basic/properties";\n'
        + (f"export {{ fault }} from {json.dumps(str(module))};\n" if fault == "origin" else ""),
        encoding="utf-8",
    )
    output = tmp_path / "rejected.cjs"
    built = subprocess.run(
        [
            node,
            str(JS / "scripts/build-molstar-probe.mjs"),
            str(entry),
            str(provider),
            str(output),
            "99.0.0" if fault == "version" else version,
        ],
        cwd=JS,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert built.returncode != 0
    expected = "requires molstar" if fault == "version" else "different Mol* origin"
    assert expected in built.stderr
    assert not output.exists()
    assert not Path(str(output) + ".inputs.json").exists()
