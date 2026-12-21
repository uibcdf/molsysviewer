# The first Movie sequence rendered through Cycles

The [181L benchmark](../../devtools/benchmarks/rendering_181l_cycles_movie.py)
at `da06feb6` authors a camera orbit with Movie and then reopens the saved MSV.
The three-second recipe produces six samples at
`0, 500, 1000, 1500, 2000, 2500` ms. It rotates 24° around the
published camera target while holding source structure 0 and the
prepared structural cut. A separate analytical orbit checks every
evaluated camera before sending it to Blender. The returned camera
matrices preserve the project's rotation, origin and Å scale.
[Shared video, recipe and replay command](../development_data.md#december-20-181l-cycles-movie)

The run uses six 640 × 480 transparent PNGs, 24 Cycles samples per
image and four CPU threads. The Movie encoder receives one frame at
a time, composited over white. FFmpeg writes H.264 with the Movie
manifest embedded. A separate decoder verifies the video duration,
the six presentation timestamps and the closest source of every
decoded image. The untouched PNGs retain straight alpha. The
prepared project supplies the molecular geometry and the channel.
Scientific plot and native label composition remain part of a later
sequence control.

## Measured cost

On Ixtlilton, the uninterrupted run took 31.87 seconds end to end.
Individual cold Blender jobs took 4.32–4.65 seconds. Encoding and
decoding verification took 0.97 seconds. The six decoded images
matched their respective source frames in order. Mean absolute
channel errors were 0.56–0.68 in 8-bit RGB over the matted images.
The complete interruption, restart and independent reproduction
campaign took 92.17 seconds and peaked at 646 MiB under a four-CPU
quota. This profile used Blender 4.5.17 and the optional
imageio-ffmpeg 0.6.0 provider with its FFmpeg 7.0.2 binary.
The focused Movie and worker suite passed 97 tests. Three live
browser and notebook checks were outside the selected profile.

## Interruption and recovery

The control cancels the third Blender process after sampling begins.
It checks that the child exits, the third temporary frame disappears
and the first two PNGs remain. A changed sample count is refused in
the same work directory. The test then corrupts the second PNG and
retries the original recipe. It reuses the first frame and regenerates
the second through sixth frames. The resumed and uninterrupted PNGs,
producer receipts and MP4 reproduce byte for byte.

This is a source benchmark for a prepared, immutable scene and a
camera track. The standard live Movie export and its Mol* renderer
remain on their existing routes. The next integrated control is a
Movie with real frame and overlay changes, followed by native Studio
delivery and a higher frame-rate motion review.
