# Roadmap

This page describes the development branch and the scope under review for
1.0. See {doc}`../user/introduction/installation` for the published packages.

## Working with molecular scenes

A `View` owns one scene, its molecular system, camera and scientific
overlays. A `Viewer` organizes independent views in tabs. A separate
window can stay pinned to one view or follow the active tab. See
{doc}`../user/viewer/collections` for the notebook workflow.

MolSysMT supplies the molecular data model, selection and scientific
operations. MolSysViewer provides visualization, interaction, scene
composition and the host for optional tools. The {doc}`../showcase/addons`
catalog links to the providers responsible for additional analyses.

## Priorities for 1.0

- **Scientific identity.** Check atom selections, structure indices and
  annotations through extraction, comparison and recovery. The comparison
  walkthrough uses two frames of the same trajectory.
- **Interaction.** Verify keyboard navigation, switching tabs and targeting
  independent windows. An action started in one view must never silently
  change a different view.
- **Reproducibility.** Review what travels with {doc}`../user/export/state`,
  a session or a collection project. Confirm the live camera and frame after
  saving, reopening and repeated use in a single Jupyter kernel.
- **Publication.** Verify figure capture, {doc}`../user/movie/index` authoring
  and playback, video and offline HTML. The development branch includes
  independent tracks and Studio authoring. The published version and the
  host determine which export paths are available.

## Rendering and host scope

Interactive scenes use Mol* 5.13.1 and WebGL. Optional Blender 4.5 LTS
provides a separate Cycles rendering path. The 1.0 review covers structural
stills and MP4 movies rendered on the CPU from the primary Linux Jupyter
canvas. Hardware acceleration and broader scene coverage need separate
validation.

The local Qt host remains experimental. Supported remote sessions,
WebGPU and adoption of Mol* 6 lie outside the 1.0 baseline.

## Before release

Review the public examples and support claims in both projects, complete
the hands-on walkthrough, then select compatible MolSysMT and MolSysViewer
builds. Verify installation, the notebook workflows, the browser runtime
and the published scene embeds with those builds. Development results
apply to the revisions tested.
