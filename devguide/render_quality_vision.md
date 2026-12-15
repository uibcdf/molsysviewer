# VISION: High-Fidelity Rendering and Blender Integration

> **Roadmap Status:** Strategic vision for **Post-1.0**. Focused on publication-grade aesthetics and cinematic production.

## Feasibility check on 181L

On December 15, 2026, a local experiment used MolSysViewer
[`32a30bef`](https://git.uibcdf.org/MolI/molsysviewer/commit/32a30bef6c83d5ff710813b2e50f063bcea67f43),
the [saved 181L wall](development_data.md#december-11-surface-and-comparison-replay)
and the installed Mol* 5.13.1 in Chromium 159 with SwiftShader. The
[fixture](../molsysviewer/js/tests/e2e/surface-replay-fixture.py) verifies
the input digest. The experiment used the native renderer directly.
Neither Blender nor a hardware GPU was tested. The public API and the
post-1.0 scope remain unchanged.

**Still images.** Mol* already offers [screen-space global illumination](https://molstar.org/illumination/)
in WebGL. Its [image pass](https://github.com/molstar/molstar/blob/v5.13.1/src/mol-canvas3d/passes/image.ts#L120)
selects progressive illumination when enabled and supported, otherwise
it takes the ordinary render path. After the first draw and
[image asset readiness](../molsysviewer/js/src/plugin/image-assets.ts),
the test checked the saved camera before and after each 320 × 240
capture. Switching from multisampling at level 2 to four illumination
iterations changed 14,087 pixels by more than three levels in at least
one RGB channel. Switching back reproduced the original PNG byte for
byte. This establishes a reversible change. Image quality, print sizes,
hardware cost and temporal stability still need evaluation.

**Blender handoff.** The [native GLB exporter](https://github.com/molstar/molstar/blob/v5.13.1/src/extensions/geo-export/glb-exporter.ts)
produced 13 meshes, two materials, no camera, no named nodes and no
channel tag. A positive-Z clipping plane through the lining centroid
changed ten structural render objects and the PNG. The GLB remained
byte-identical (11,672,748 bytes). The test changed the structural
clip alone, without adding handles or a disc. A mesh-only handoff
can therefore conceal an exposed pocket.

**Suggested order for evaluation.** First test optional illumination on
[still exports](image_export_direction.md).
Then try a single frame in [Blender Cycles](https://www.cycles-renderer.org/features/)
with an explicit scene description for units, transforms, camera,
visibility, clipping, labels and object identity. Check the two mouths,
the 53 lining atoms and the Asp10 O annotation against the original.
Report unsupported features before export. After that check, reuse
the [Movie timeline](movie_timeline_design.md) to drive a short frame
sequence. Interactive notebook preview can follow separately.

## Problem Statement
While Mol* (the current engine) provides excellent real-time performance and illustrative styles, it is limited by the constraints of WebGL for true photorealistic rendering. High-impact journal covers and professional outreach videos often require advanced features like:
- Physical-based raytracing (path tracing).
- Complex material properties (subsurface scattering, advanced glass/transparency).
- Cinematic depth of field and motion blur.

## Proposed Solutions

### 1. High-Performance GPU Rendering (Native)
Explore alternatives to WebGL to break current graphical limitations:
- **WebGPU Transition:** Investigate moving Mol* or a parallel renderer to WebGPU for native access to modern GPU features like compute shaders and improved raytracing kernels.
- **Qt/PySide6 Offscreen Rendering:** For the standalone mode, leverage Qt's ability to interface with high-end raytracing engines (like Intel OSPRay or NVIDIA OptiX) to generate publication-quality frames without a browser.

### 2. The Blender Bridge
Instead of reinventing a high-end renderer, MolSysViewer should leverage **Blender**, the industry-standard open-source 3D suite.
- **Direct Export to `.blend`:** Translate the MolSysViewer scene (structures, regions, shapes, and camera) into a Blender file.
- **"Blender Mode" in Jupyter Widget:** Explore the possibility of an interactive "Blender View" directly inside the notebook canvas. This could be achieved via:
    - A background Blender instance streaming frames to the widget.
    - Using Blender's Python API to update a high-fidelity viewport that mirrors the Mol* interactive state.

### 3. Molecular Materials Library
Provide a set of pre-configured shaders (e.g., "Frosted Protein", "Metallic DNA") that look consistent across both Mol* (approximate) and Blender (photorealistic).

## Benefits
- **Scientific Storytelling:** The "Blender Mode" would allow researchers to compose their cinematic scenes without leaving the Jupyter environment.
- **Unified Workflow:** One click to go from interactive exploration (Mol*) to high-fidelity production (Blender).
- **GPU Mastery:** Native GPU raytracing ensures that even without Blender, MolSysViewer remains a top-tier tool for scientific figures.

## Implementation Path
- Investigate the `MolecularNodes` Blender add-on as a potential backend.
- Research WebGPU support in Mol* and sibling projects.
- Prototype a "Headless Blender" worker that can receive scene messages from the MolSysViewer widget.
- Phase 1: Static `.blend` export.
- Phase 2: Integrated "Blender Mode" preview in the Jupyter widget.

