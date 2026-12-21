# Reproducible 181L Movie with an animated structural cut

The prepared 181L benchmark evaluates the recovered Movie at six times
from 0 to 2,500 ms. The first experiment kept the cut alongside the Movie
in its render plan. The follow-up saves the section anchor as a Movie
`section.point` track in the MSV. It encodes a linear sweep from −4 to +6 Å
along the original normal and retains the source frame. Cycles receives
the evaluated point converted from nm to Å. An independent translation
check verifies the sampled points. [Implementation](../../devtools/benchmarks/rendering_181l_cycles_movie.py)

## Geometry and annotations

A fresh Blender 4.5.17 process rebuilds the structural meshes from the
prepared project for each sample. The retained number of structural faces
increased from 142,622 to 289,922 through six distinct cuts. The cavity wall
kept its 4,536 faces and both mouth cuts. The largest observed crossing
into the discarded half-space was approximately 0.00000061 Å.

The composer projects the frozen source-atom centroids using each
evaluated perspective camera in Å. It checks the presence of the callout
at each projected anchor and marks Asp10 O as projected. The renderer
returns its actual camera matrix, cut and source identity. The verifier
compares these against the plan and reconstructs the composited PNG from
the transparent Cycles film. The standalone films and composed samples
remain available in the shared archive.

## Interruption and recovered video

The interruption stopped Blender during sampling of the third frame.
Two complete frames survived, with no partial third frame or MP4.
Removing the section track from the requested plan was refused. The
original restart reused the two complete frames and rendered the remaining
four. The uninterrupted comparison reproduced the six films, their six
composited PNGs, six renderer records, plan and MP4 byte for byte.

An independent FFmpeg decoder matched every frame to its corresponding
matted PNG. The MP4 lasts three seconds and carries presentation times
of 0, 0.5, 1, 1.5, 2 and 2.5 seconds. The interrupted campaign, restart and
continuous comparison took 101 seconds at a four-CPU limit. The CPU
render used 640 × 480 pixels and 24 samples per frame. FFmpeg 7.0.2 was
loaded from the isolated `imageio-ffmpeg` 0.6.0 install.

This qualifies the prepared 181L workflow with a cut specified by the
saved Movie and its original section geometry. Chromium replayed the
same MSV as an offline HTML, observed six native clip positions out of
order, and checked three repeated draws including two after reopening.
All positions, normals and retained sides matched the Cycles input.
A separate Jupyter control used the Movie editor to create and edit a
section key. Ten seeks read the edited anchor from Mol* before export
and MSV recovery. Cycles
reused the first two renders after interruption and reproduced the
continuous output byte for byte. This receiving covers the prepared
181L assets. [Shared outputs and replay](../development_data.md#december-21-saved-movie-section-and-third-widget)

## Rotation and translation in the same Movie

The `--rotate-section` recipe retains the original anchor motion and
adds an 18° normal track. An analytical great-circle calculation checks
all six evaluated directions. Cycles keeps the 4,536-face channel wall
and both mouth planes fixed. The structural face count grows from
142,622 to 301,940. The largest discarded-side crossing is
approximately 1.1 × 10⁻⁶ Å. The annotation composer checks the three projected
source anchors at each sample.

The interrupted pass reused two finished frames. The resumed PNGs,
renderer records and MP4 matched the uninterrupted output byte for byte.
The offline Chromium replay compared both the anchor and normal with
the Cycles input in nine completed draws, including reverse seeks and
two draws after reopening.
[Inputs, receipts and replay](../development_data.md#december-21-movie-section-orientation)
