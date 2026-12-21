# Movie timeline model — first M1 implementation and design

This refines the accepted pre-1.0
[Movie requirement and M0 findings](pending_proposals/pre_1_0_movie_authoring_export_and_agent_timeline.md)
under [#320](https://github.com/uibcdf/molsysviewer/issues/320).

The experimental Python implementation supports independent camera, structure,
visibility and a bounded appearance catalogue. The
[implemented API and recipe example](../docs/content/user/movie/timeline.md#independent-tracks-experimental)
cover a detached baseline, edits, validation, arbitrary-time evaluation and
JSON/session persistence. The JavaScript runtime exports
`compileMovieTimeline(recipe)` for the same channels. Python's live
`seek_async()` validates binding and applies a sample through existing scene
owners, with a version-2 visual capture barrier on the primary canvas. Existing
version-1 playback uses its original recipe.
The first version-2 export route, `await view.movie.export_async(...)`, streams
correlated images to MP4/H.264, WebM/VP9 or a PNG/manifest ZIP. The
[receiving record](movie_export_receiving_20261110.json) separates source
encoder, browser and API scopes. Uniform colours/alpha, simple molecular
representations, annotation text, RGB background and ambient/diffuse lighting
have their first implementation. Tagged structural sections have independent
anchor and normal tracks. Anchors interpolate in nm. Signed unit normals use
the shortest spherical arc and consecutive opposite directions require an
intermediate key. The section owner applies both geometry values together.
The recorded visibility and inversion stay fixed. Offline playback and the
[prepared 181L Cycles workflow](performance/181l_section_movie_20261221.md)
consume the same tracks. Acknowledged baseline capture and explicit
recorded-scene reset, serialized static-scene checks and reviewed headless
rebasing are implemented. Supported live environment capture and asynchronous
rebase reviews extend that route. Reviewed version-2 target/frame imports have
their first [source receiving](movie_import_receiving_20261111.json), including
headless correspondence, native popup/session and decoded-media checks.
The admitted legacy migration profile is source-received. Studio now has an
experimental editor over this same Python owner; its host and catalogue scope
is specified below. Richer renderer/style catalogues, complete authoring
acceptance and richer portable profiles remain open. The first self-contained
web player is described below.
The [appearance receipt](movie_appearance_receiving_20261110.json) retains its
separate numerical, native-node, popup, session and media evidence.
The sections below describe the broader M1–M6 design and its remaining work.

## Studio authoring: first M2 slice

Connected Studio offers **Movie**, with Timeline, Preview and Export tabs.
Timeline captures an initial scene and edits typed targets, properties and
keys. Object-name suggestions come from that recorded scene; representations
come from the Python catalogue. Track headers are paged by 20 and selected
keys by 100. Inspection never sends the molecular coordinates or scientific
analysis arrays as editor state. Scene metadata can still scale with the
number of recorded objects; this is not an out-of-memory query promise.

The accepted plan remains `view.movie`. The panel sends intents to a private
Python adapter; it owns no second recipe, evaluator, rendering clock or
scientific calculation. Unfinished forms survive navigation and unrelated
summaries. Replacing a plan, removing a track and restoring the recorded scene
require explicit confirmation. Existing-key replacement requires a separate
choice. Validation errors preserve the last accepted recipe and molecular data.

The workflow follows the horizontal tabs pattern: only the active tab is in
the Tab sequence; Left/Right wrap, Home/End move to the ends and activate the
local content immediately, and Tab enters the selected labelled panel. Native
Enter/Space activation and visible keyboard focus are retained. These local
changes do not submit an edit or move the molecular scene. Saved-key actions
include the track, full numeric seconds and raw milliseconds in their
accessible names; visible seconds no longer use fixed three-decimal rounding.
The [focused keyboard receipt](movie_authoring_keyboard_receiving_20261114.json)
receives the primary and both popup endpoints, without claiming full
accessibility or all actual-host acceptance.

Every edit carries the Movie revision. A concurrent Python/other-window edit
keeps the form but disables applying it until the user reviews the updated
plan and chooses **Use kept draft**. The server also rejects a stale command
that was already in transit. An unrelated seek reply cannot clear this gate
or discard unsaved duration/key values. The authenticated
connector supplies both the intent owner and the actual canvas. Live capture,
seek, preview and export use that canvas through private context variables;
ordinary Python calls retain the primary-canvas default and unchanged
signatures. Detached Studio opened from a canvas popup retains that canvas.
Correlated editor pages and identifiers are never replayed into another popup.

There is one owned long operation and a separate pause control. Jobs use the
widget's existing callback host and its running asyncio loop. Closing their
owner/canvas or the View retires queued/in-flight work; cancellation cannot
publish a late recipe. The adapter never starts a worker thread, installs a
global event-loop policy or calls `asyncio.run()` behind an interactive UI.
Without the compatible renderer and integrated async host, live buttons are
disabled and the reason is visible. The ordinary Qt host does not yet qualify
this live route; an application-owned loop integration remains required.
Static HTML has no Python editing authority and offers no Movie editor.

Preview uses the existing arbitrary-time seek/play/pause/reset APIs. Export
uses the existing bounded MP4, WebM and PNG/manifest ZIP writer, with progress,
cancellation and explicit overwrite/overlay policy. The destination is a path
in the Python session, including for a remote session. Browser download and
the complete integrated scientific story remain separate M4/M5 work. The
composition slice below extends this original editor/export scope. This slice does not
complete #320. The original adapted-transport receiving does not qualify an
actual notebook; that boundary has its separate receiving below. Installed,
hosted, native Qt and postponed human acceptance remain separate.

### Actual notebook and Python/Studio ownership

The [actual Jupyter receiving](movie_jupyter_receiving_20261112.json) uses the
same isolated server/kernel owner as work-file capture, with the explicit
`--profile movie` route. Its pytest guard is
`tests/test_movie_studio.py::test_live_jupyter_movie_authoring`; core browser CI
registers this actual-host step in addition to the adapted-transport Movie
entry. Registration is not a hosted result. The kernel checks its own Viewer,
MolSysMT, PyUnitWizard and native-module origins and native binary digest before
constructing the real three-structure pentalanine view.

The exact public Movie async entries delegate scene access to their bounded
preparation/sample/commit owners. They retain pending molecular-edit refusal,
but do not reject solely because a callback on another kernel thread briefly
owns the scene. Capture/rebase commit waits within the original observation
deadline. Export rejects a plan changed during encoder preparation before
publishing a destination. Synchronous scene methods and `skip_digestion`
retain their ordinary guard.

Correlated live/control Movie intents may await scene admission using the
existing unlock callback and widget host. This is one invocation admitted after
unlock, not a retry of a scientific operation. Owner endpoint, recipe revision
or cancellation job is revalidated then; stale plans and closed Views cannot
apply a late intention. Ordinary synchronous scene edits keep their existing
refusal behavior. Admission can wait for the current foreground owner; the
renderer/capture budget remains the original budget once its async operation
is admitted.

Preview completion uses a thread-safe Future adapted to the waiting caller's
loop, with cancellation shielding. Python and Studio share one existing
execution owner: each can pause a preview started by the other. Connected
Studio projects Python-started preview/capture/export activity too. Such an
operation has no Studio cancellation job; the GUI does not offer a false
Cancel action, and its Python task retains cancellation authority.

Receiving covers typed keys, kept drafts after Python edits, fresh native
structure/region/annotation draws, physical popup camera input, nested detached
Studio preview and both pause directions, PNG/manifest export, independent
session recovery and closing the initiator before releasing an actual held
reply. Original failed entries and negative-to-positive ownership controls
remain preserved under #365/#366. This does not complete Qt integration,
authoring/accessibility review, portable web, overlay composition or M5.

## Portable web presentation: first M4 profile

`await view.movie.export_async("movie.html")` (or `format="html"`) writes one
self-contained offline presentation. This extends the existing digested and
signaled API. An isolated state-import owner borrows the current MolSys,
restores the recorded baseline and projects it through the existing static
export owners. It closes before publication. No source scene, coordinates or
named analysis is edited. A job marker retains exclusive Movie ownership and
projects Python-started activity to Studio. Cancellation, closed/superseded
owners, invalid parameters and callback failures preserve destinations; final
publication uses sibling/no-clobber filesystem semantics.

The page embeds the full recipe, molecular projection, bounded static
interaction series and installed runtime. Its manifest identifies that runtime
by version and SHA-256, embedded assets, responsive viewport hints and
composition. No CDN, local-source-path dependency, kernel, server or codec is
required. Visual interaction series are not a complete H5MSM analysis archive;
retain the MSV session for scientific editing and data recovery. The profile
refuses dynamic regions and partial/unsupported/over-limit interaction
projections. Current visible DOM plots and legends are included with detached
scientific context, or explicitly excluded and recorded. The composition
slice below extends the original web receipt. No popup player or
shared/network-runtime profile is promised here.

`MovieWebPlayer` compiles the same complete version-2 recipe, serializes native
scene writes and paces its single clock on completed coherent draws. Layer
gates derive from the baseline and preserve untracked hidden members, including
after appearance rebuilds. Interaction style changes reuse their occurrence
series. Seek storms retain only the latest queued intention. Explicit seek
and new playback invalidate material caches so exploration cannot redefine a
later sample. Pause drains the accepted sample; disposal retires the clock,
queued writes, draw wait and DOM listeners. Play/Pause/Restart, a labeled time
slider and seconds readout fit a compact bottom bar. Playback starts paused;
ordinary pointer/wheel exploration pauses it.

The [web receipt](movie_web_receiving_20261112.json) records the original #367
complete-recipe refusal, unit correction and offline native file/iframe
receiving. Its guard is
`tests/test_movie_web.py::test_native_offline_movie_presentation` with
`MOLSYSVIEWER_MOVIE_BROWSER_TEST=1`; unselected skips do not qualify it. The
same `movie-web` entry is registered in core browser CI. This does not complete
#320, M2 host/accessibility review, M5, installed/hosted
or human acceptance.

## Scientific overlay composition: first M4 profile

Media export negotiates `movie_overlay_capture: [1]` in addition to the
existing Movie frame capability. Python declares typed `(kind, tag)` identities
for every visible trajectory plot and colour legend. The addressed renderer
must return that exact set. It snapshots clean, closed SVG primitives from the
existing plot/legend owners, then rasterizes them at the requested output
resolution onto the same owned Mol* image. No arbitrary DOM photograph, external
image/font/resource, authoring controls or new scientific calculation is used.
XML text nodes preserve literal titles, labels and raw-value tooltips.

`molsysviewer.movie_composition@1` records the viewer host viewport in CSS
pixels, source card rectangles, output rectangles in pixels, card opacity and
chart view-box dimensions. The `normalized-centres-uniform-scale@1` rule maps
centres by their viewport fractions and uses the smaller output/source ratio
for both dimensions. This preserves chart and text aspect ratio for different
output shapes. The host rectangle includes docked space; source positions are
not inferred from the narrower molecular drawing area. Media plots retain
their title and chart/readout in a clean dark card with a sans-serif font.
Legend text retains measured wrapping. Browser/device font metrics can differ;
this profile does not promise byte-identical rendering across platforms.

Scientific context is detached once into the manifest: series, supplied method
and observation metadata, units, input/structure mappings and legend labels.
It does not invent provenance absent from the producer. Each frame carries
only a small checked layout descriptor; raw SVG stays in the renderer. Python
independently checks projection, finite dimensions, bounds and exact identities.
The first actual frame supplies the layout before the encoder opens, so video
metadata and PNG manifests contain the same geometry. Later frames must retain
it, including opacity/view-box, while playheads/readouts follow Movie structures.

Expanded cards must be inside the addressed canvas. Missing, detached, minimized
or out-of-bounds cards are refused with recovery instructions. Source overlay
replacement, a viewport/card move/resize or opacity change during export fails
without publishing over an existing destination. Renderer snapshots before
and after a frame additionally reject mid-capture changes. Explicit
`include_overlays=False` remains an audited exclusion. Fixed named failure
types map to authored diagnostics; arbitrary renderer text/paths are not echoed.
Cancellation shares the existing owned screenshot task and retires image-load
listeners/object URLs. Admission limits are 32 overlays, 8 MiB SVG, 256 legend
entries and 16,384 label characters; these are not a general RAM guarantee.

HTML embeds the current scientific overlay context through the existing static
export owners, independently of the older baseline. Its overlays remain live
and responsive and follow offline structure seeks; it does not use raster media
composition or require image codecs. The player reserves its measured bottom
control area through the shared card/legend owners, updating the reservation
on host/bar resize and releasing it on disposal. Default notebook/media cards
retain zero reservation. Cards keep desired dimensions and fit the available
area; authoring a private DOM placement is not required.

The [composition receipt](movie_composition_receiving_20261112.json) records
actual PNG/MP4 pixels, structure-specific playheads, context, failure/atomicity
controls and offline HTML receiving. The native pytest selector is
`tests/test_movie_composition.py::test_native_movie_overlay_composition` with
`MOLSYSVIEWER_MOVIE_BROWSER_TEST=1`, also registered as `movie-composition` in
core browser CI. An unselected skip is not receiving. This bounded source
profile does not complete M4/M5, actual Jupyter/Qt composition, accessibility,
installed/hosted or postponed human acceptance, and does not close #320.

## Integrated molecular story: first M5 source profile

The [integrated receipt](movie_story_receiving_20261112.json) receives a single
Python-authored story refined through the actual Studio Timeline/Preview forms.
Camera approach and rotation, pocket/ligand visibility, ligand representation,
labels, a distance measurement, lighting, interaction projection and scientific
plot/legend overlays travel together through forward/reverse seeks, preview,
PNG ZIP, H.264 MP4, VP9 WebM, independent session recovery and offline HTML.
The native guard is
`tests/test_movie_story.py::test_native_integrated_molecular_movie`, selected
with `MOLSYSVIEWER_MOVIE_BROWSER_TEST=1`; `movie-story` also runs in the core
browser lane. Its 360-second suite budget covers three encoders, an independent
Python recovery and offline seeking/playback; individual product deadlines are
unchanged. An unselected skip or registration is not executed receiving.

The control uses MolSysMT's supplied prepared T4 lysozyme L99A/HED example,
not implicit Movie preparation. Two analyses are calculated explicitly before
playback. The default Buch 0.23 nm H–A criterion gives no ligand/protein
candidates; the explicit relaxed 0.40 nm criterion gives one at approximately
0.349757 nm. A second structure is a declared synthetic HED translation of
10 nm along x, evaluated with no results. A third supplied-pose copy is left
unevaluated. These are rendering/integration controls, not a molecular dynamics
trajectory, binding prediction or validation of hydrogen-bond strength.
Original source hashes, atom mappings, calculation parameters, units and control
descriptions accompany the plot and exported manifest.

Independent coordinate distances protect measurement values; native interaction
occurrence indices and link endpoints protect projection across structures.
Assertions inspect actual render-object visibility, since source/baseline
summary flags need not reflect a Movie visibility override. Both named analyses
and all coordinates remain unchanged. Native call observation rejects new Buch
or molecular-preparation calls during the received operations. Decoded media
are compared against six separately captured native reference images, rather
than only checking output existence. Another Python authority restores the
saved session; the exported HTML then seeks and plays after Python closes,
with no HTTP requests. Final source receiving also includes a visual review of
the camera-facing phase caption and the scientific overlays.

This receives M5's first complete source story in the transport-adapted browser
host. It does not qualify this integrated story in actual Jupyter, native Qt,
installed artifacts, covering hosted CI or postponed human observations.
M2 host/accessibility review, richer accepted profiles and consolidated #320
acceptance remain open. The original audit counters and publication pauses do
not change.

## One model, several consumers

A Movie is a detached scene baseline, molecular/scene correspondence, a finite
duration and independent typed property tracks. An evaluator produces a complete
desired visual state at an arbitrary time. Preview, seeking, image sampling,
video encoding, portable web playback and later agent authoring consume that
same validated model. An agent produces an inspectable plan; it does not acquire
a private playback engine or run molecular preparation during playback.

Keep `view.movie` as the Python owner. Timeline editing, validation, inspection,
serialization and pure evaluation work without a frontend. Applying a pose,
capturing the current camera and rendering require their explicit live-host
contracts. `to_dict()`/inspection and accepted imports have no nested aliases;
an invalid edit/import leaves both the previous timeline and scene unchanged.
ArgDigest, SMonitor, existing scene identities and PyUnitWizard remain the
owning boundaries. A new schema does not promote scientific interactions.

An empty Movie remains a legitimate unconfigured manager: `clear()` returns to
that state and does not invent a baseline or alter the scene. A configured
positive-duration plan with no changing tracks is a valid static hold. Do not
carry forward the old requirement for two global keyframes. GUI form drafts
remain separate from the accepted plan; an unfinished form cannot replace the
last valid movie. Empty serialization must be an explicit supported variant,
not a malformed executable plan accidentally admitted by the reader.

## Baseline, targets and changes to the molecular system

The baseline reuses a detached scene-state record and explicitly supplied camera;
it does not recursively contain its own Movie. Scientific coordinates and
analyses are referenced once through session/web assets, not copied into each
key. A recipe references those assets and cannot alone promise a playable web
presentation. A session contains the necessary molecular system and analyses.

Targets use existing domain/tag identity, with region UID correspondence where
that existing contract applies. A tag alone is not a cross-domain identity.
Tracks refer to existing regions, shapes, annotations, measurements, interaction
representations, layers and overlays; they do not invent a competing object
registry. New objects can be authored before the baseline with initial
visibility false. Showing an interaction uses supplied analysis and preserves
evaluated-empty versus unevaluated structure coverage.

Validation checks target existence, compatible property/representation,
structure bounds and declared molecular correspondence. Missing or ambiguous
targets are errors, not silent omissions. Renaming, extraction or atom/structure
remapping uses the existing correspondence tools and an explicit target map;
if a required target cannot survive, the derived timeline is reported unusable
until repaired. Do not infer correspondence from `source_id` or authenticate
arbitrary raw molecular edits. Managed edits invalidate the affected compiled
plan. Arbitrary external edits still require explicit application/invalidation.
Asset digests establish byte correspondence with a preserved plan, not the
authenticity of a molecular source or the scientific validity of an analysis.

Changing the scene after baseline capture cannot silently redefine the movie.
Live application first checks its serialized static scene; runtime revisions
then retire intervening edits. Incompatible edits require explicit reset or
reviewed rebasing. Importing a recipe alone does not apply it to the scene;
existing import/session target and scientific binding validation remains.

### Reviewed rebase and serialized scene checks

`review_rebase(camera=None)` proposes the current Python scene/frame, retaining
all track/key values and the original baseline camera by default. It returns
`molsysviewer.movie_rebase_review@1`: original-recipe/current-scene fingerprints,
camera input, bounded change summaries, affected implicit-start tracks,
conflicts and a candidate. It never applies either scene or recipe. Only
`rebase(review)` accepts it: rederive and compare the complete review, reject
pending Movie jobs, stale/edited data and missing/replaced scientific/region
identities, recheck context after validation, then install the candidate with
no scene commands. Booleans remain distinct from numbers; JSON integer-valued
float round trips are admitted. These hashes are change detectors, not origin
authentication. This route is headless and motion should be paused; the separate
acknowledged `review_rebase_async()` route is described below. Explicit target
remapping remains open.

The scene definition masks fields owned by tracks and normalizes renderable
collections by domain/tag. Ignore camera/frame/playback navigation, editor
selections, export preferences, DOM plots and allocation counters. Projected
box frame indices and aggregate group flags are derived state. Preserve all
other serialized object definitions, styles, anchors, scientific/query
references, memberships and ordering. Seek/preview/export and `validate()`
check this definition; pure recipe/session operations retain their existing
binding checks. Runtime revision barriers still protect in-flight work.
This is the recorded-state catalogue plus explicitly observed supported
environment channels, not arbitrary native Mol* settings. No trajectory or occurrence array is copied into
individual keys or change summaries.

Movie layer visibility composes a gate over member intent before issuing final
member deltas. A visible baseline layer preserves each member's baseline flag;
an initially hidden layer opens untracked members as visible because ordinary
Layer.hide has no latent per-member visibility record. Explicit member tracks
retain their own intent; a closed gate wins. The evaluator reports logical
channels, and application uses the recorded baseline to compose them. Do not
show-all then hide some members again, or use current aggregate flags as a
new baseline on reverse seek. Ordinary layer APIs are unchanged. The portable
web adapter must receive the same composition before its own qualification.

## Channels and interpolation

Each track owns one `(domain, target, property)`; simultaneous keys in different
tracks are independent. There is one writer per property. Duplicate keys at the
same time in a track, overlapping writers and unsupported properties are
rejected transactionally. Explicit key replacement is an edit operation.

| Property | Values and evaluation |
| --- | --- |
| Camera pose | Target, positive target distance and orthonormal orientation; interpolate target/distance and shortest-arc unit quaternion orientation. Reject degenerate input. Keep projection mode separate and discrete. |
| Camera lens/clipping | Supported field of view, fog and clipping settings with finite ranges; interpolate only fields whose renderer contract admits continuous change. |
| Structure | Explicit structure indices; held discrete keys. A sweep helper expands a declared ordered list into keys and never interpolates coordinates implicitly. |
| Object/layer visibility | Boolean step keys through the existing domain and region enable/visibility semantics. A hidden representation does not erase an analysis. |
| Representation | A validated representation recipe; step change. Preflight rejects a representation incompatible with its target. |
| Colour/opacity | Explicit supported uniform colour or colour-map recipe; discrete maps, continuous uniform RGB/opacity only. Interpolate uniform colour in linear-light sRGB and record that definition, with cross-language transfer/rounding tests. No implicit recalculation of colour properties. |
| Labels, measurements and overlays | Text/content/anchor recipes step; visibility and supported opacity have their own tracks. Reuse existing atom/coordinate anchor and quantity contracts. |
| Lighting/background | Explicit supported renderer fields, with validated finite ranges. Discrete presets are expanded to recorded settings; unsupported controls fail validation. |

The table describes the complete direction, not arbitrary Mol* settings. The
currently admitted appearance catalogue is specified below. For continuous keys,
interpolation uses the outgoing key's named easing. A baseline value is the
implicit key at zero when no explicit zero key exists. Before the first explicit
step key the baseline holds; after the last key the last value holds. Evaluation
is a pure function of baseline, tracks and time: reverse seek, loops and repeated
seeks produce the same values. Inserting a visibility key cannot split a camera
segment. A full orbit uses intermediate keys to express its intended path,
rather than asking shortest-arc interpolation to infer a complete turn.

Camera orientation uses shortest-arc quaternion interpolation. JavaScript uses
the installed Mol* quaternion and vector primitives, with the same near-parallel
threshold as Python. At a half-turn tie (`abs(dot) <= 1e-12`), both evaluators
make the first quaternion component above that tolerance positive, in XYZW
order, and interpolate as if the dot product were zero. This selects one of the
equally short arcs consistently when roundoff changes the sign of the dot.

### Explicit Cartesian camera segments

A version-2 recipe may explicitly set
`camera_interpolation="cartesian-constant-up@1"`. The default remains the
quaternion rule above. This profile interpolates camera position and target
component-wise as `a + (b-a) * f`, with the outgoing easing. It admits only
constant submitted up vectors and finite coordinate increments. The final
sample derives its orthonormal up as usual. An explicit pose at time zero
replaces the baseline without creating a fictitious zero-duration segment.

Before accepting a recipe or edit, check every continuous segment. With
`d = position - target`, normalized constant up `u`, and endpoint scale
`s = max(norm(d0), norm(d1))`, minimize the length of
`cross(u, d0/s) + f * (cross(u, d1/s) - cross(u, d0/s))` for `f` in `[0,1]`.
Reject a minimum at or below `1e-12`. This conservative bound protects
unsampled focus/parallel crossings; it may also reject ill-conditioned
otherwise nonsingular paths. Numerical extreme-scale model controls do not
qualify Mol* rendering at those scales: the installed renderer retains its
own look-at thresholds and squared-norm limits.

The marker survives detached inspection, track edits, rebase, reviewed
version-2 import, session recovery and compact preview recipes. Python and
TypeScript use the same admission rule, while independent affine position/
target controls and the native browser guard receive ordinary molecular-scale
seeks, preview, popup convergence and session recovery. This is a prerequisite
for legacy migration, not a delivered version-1 conversion route.

### Received appearance catalogue

| Target | Property | Initial contract |
| --- | --- | --- |
| Whole/region | `representation` | Canonical public simple type; discrete keys. A simple explicit baseline representation is required. Presets and inherit need a later recipe contract. |
| Whole/region | `color`, `alpha` | Uniform structural RGB and opacity in `[0, 1]`. Reuse the existing representation setter with one combined material update per target; retain baseline parameters and region order. Own per-atom colour layers are refused for a uniform colour track. |
| Sphere | `color`, `alpha` | Existing sphere mutators; other shape families await their own qualified adapters. |
| Interaction visual | `color`, `alpha` | Existing style owner; no calculation or modification of named scientific results. |
| Annotation | `text` | Discrete text through the existing anchored annotation owner. |
| Scene | `background`, `lighting` | Explicit RGB; a complete `{ambient, diffuse}` record with intensities in `[0, 1]`. These baseline values must be configured explicitly. Specular is not an independent channel because the current renderer maps it to diffuse. |

Colours are canonical 24-bit integers. Recipes using colour tracks record
`color_interpolation: "linear-light-srgb-half-up@1"`: decode sRGB, interpolate
linear-light components, encode sRGB and quantize to 8-bit with nearest/half-up
rounding. The transfer follows the [W3C conversion definitions](https://www.w3.org/TR/css-color-4/#color-conversion-code);
the rounding/versioned recipe rule belongs to MolSysViewer. A Decimal control
and the real Python/TypeScript oracle guard it. Alpha and intensities interpolate
independently; representation and text hold discrete values. If a uniform
colour cannot be derived from the baseline theme, an explicit key at zero is
required. No native defaults or scientific colour calculations are guessed.

Samples add an `appearance` list only when such tracks exist. Older three-channel
samples retain their shape. Live application requires `movie_appearance: [1]`;
an older renderer is refused. The compact preview recipe carries only the
required appearance fields, not molecular coordinates or analysis occurrences.
Untracked material-parameter changes on an animated structural target require
a reviewed new baseline. The serialized static-scene check and reviewed rebase
are described above; supported observed environment and live rebase semantics
are described below. Simple region updates reuse the existing component/representation
nodes, including type changes, rather than deleting them for each material key.
They retain region priority throughout the update and preserve the existing
parent-bond context for ball-and-stick/line representations. The native guard
checks the actual boundary half-link mesh groups after reverse seeks.

The optional state `environment` stores declared background intent and configured
ambient/diffuse values. Parsing uses a closed field catalogue before mutation.
Partial lighting calls accumulate; specular fallback is recorded as diffuse.
Work files and Movie baselines preserve these settings. As with camera/navigation,
ordinary object Undo does not restore viewport environment. This is not a full
resolved renderer snapshot or qualification of arbitrary external Mol* edits.

## Time and physical quantities

All times are finite and nonnegative, duration is positive and every key is
within duration. Keep existing numeric `*_ms` arguments explicitly in
milliseconds; general quantity arguments use the public PyUnitWizard boundary.
Persist time and camera length quantities with their explicit field/unit
contracts. Camera orientation/up and opacity are dimensionless. A v1 camera's
position/target are explicitly Å; its up vector is dimensionless despite the
old docstring's wording. Never apply the length unit to up.

Export specifies a rational positive frame rate `p/q` and constant-rate samples
`t_k = k*q/p`, with `N = max(1, ceil(duration_seconds*p/q))` samples over the
half-open movie interval. Evaluate the first sample at zero and do not append
an extra encoded frame merely to display the exact endpoint. The final encoded
sample precedes the duration by at most one frame interval; inspection/preview
can evaluate the exact endpoint, and an explicit final hold supplies a desired
ending. The manifest records duration, exact sampling rule, rate, sample count
and nominal constant-rate encoded duration `N*q/p`. Container timestamp
quantization is checked on decoded output for received cases; the rational
does not claim exact container timing on every codec/rate combination.
Variable-rate exports need a separate contract.

Python and TypeScript share a numerical oracle authored on a three-structure
pentalanine trajectory, with boundary and reversed seeks, same-tag targets in
distinct domains, and a generic half turn. `tests/test_movie_export.py` checks
half-open sampling, rational rates, boundaries and constant-space scheduling,
then sends the declared rate through actual H.264/VP9 encoders.
Finite JSON and safe integer bounds apply at the transport boundary. No field
silently changes under a different application unit policy.

## Python authoring and planned application

The implemented methods author and evaluate generic typed tracks:

```python
view.movie.set_baseline(duration_ms, camera=camera, state=scene)
view.movie.set_duration(duration_ms)
view.movie.add_track(track)                 # one tagged target/property and its keys
view.movie.update_track(tag, keys=keys)
view.movie.remove_track(tag)
view.movie.validate()                      # raises if binding or targets are invalid
view.movie.evaluate(time_ms)               # detached desired state
await view.movie.seek_async(time_ms, timeout=5.0)
await view.movie.play_async(loop=False, start_time_ms=0.0, timeout=5.0)
await view.movie.pause_async()
await view.movie.export_async(path, fps="30000/1001", width_px=1280, height_px=720)
view.movie.to_dict()
view.movie.from_dict(recipe)
review = view.movie.review_import(recipe, target_map=target_map, structure_index_map=new_to_old)
view.movie.apply_import(review)             # acceptance does not apply scene commands
```

Live application, baseline capture and recorded-scene reset have draw
acknowledgments:

```python
await view.movie.capture_baseline_async(2000, timeout=5.0)
await view.movie.reset_async(timeout=5.0)     # restore baseline before zero keys
review = await view.movie.review_rebase_async(timeout=5.0)
view.movie.rebase(review)                   # explicit acceptance after review
```

Capture starts a new empty plan from the primary renderer's observed camera
and structure. It does not pause trajectory motion. The existing version-2
capture barrier owns static-scene/scientific consistency; pending Movie jobs
are refused. Candidate preparation can wait for scene ownership, but final
recipe installation runs on the resumed caller with no subsequent yield.
Cancellation after a preparation grant therefore cannot install a baseline.
The explicit `movie_environment_capture: [1]` capability additionally receives
actual RGB background and ambient/primary directional-light intensities from
that same completed draw. Both intensities must fit the existing [0, 1]
catalogue; no clamping or fabricated defaults are allowed. Other light layout,
colour, postprocessing and renderer settings are not a complete native snapshot.
The optional baseline `environment_capture: {version: 1, intent: ...}` retains
the original declared intent; full resolved values live in scene.environment.
Python and TypeScript validate the same closed metadata/value profile.

Static comparison permits the original declared intent or the observed values,
not arbitrary later edits. Live application replays the observed constants and
lets property tracks supply their final values directly. Ordinary state/session
capture without this explicit Movie request keeps its existing protocol shape.

`review_rebase_async()` uses that same observation owner, with no recipe/scene
mutation. Its `capture` record identifies a private per-view ticket; the owner
retains at most one observation. The resumed caller publishes it only after
deadline, recipe and captured-scene validation with no subsequent yield. Failed
or cancelled captures preserve the previous valid review. Acceptance verifies
the exact regenerated report against the private observation and current
scene/science, including reentrant preflight changes. Camera/frame telemetry
alone does not replace the reviewed moment. New successful reviews supersede
old tickets; recipe replacement, molecular projection/reset and close release
their retained molecular reference. Tickets are not persisted or portable;
accepted candidate baselines and environment metadata are.

Reset retains the recipe and molecular system. It preflights the recorded
state using the existing isolated restore owner, then restores its scene
objects once as one object-Undo operation. Recorded camera/frame and stopped
motion are confirmed by the same coherent draw barrier as seeking. Time-zero
keys do not override this baseline; ordinary `seek_async(0)` still applies
them. Reset uses state-import environment/export-preference semantics and
hides an absent baseline box. It may recreate object handles and does not
promise rollback of accepted scene commands after a timeout. It is a restore
of the recorded state catalogue, not a snapshot of arbitrary Mol* settings.

### Reviewed version-2 imports

Keep `from_dict()` as strict restoration of an already corresponding recipe.
The import boundary is `review_import(data, *, target_map=None,
structure_index_map=None, camera=None)` followed by explicit
`apply_import(review)`. It uses the prepared destination scene as its new
baseline. Its initial frame retains the source baseline frame through the
declared structure map. Its baseline camera keeps the source pose unless
`camera` explicitly replaces it. It does not import old scene objects, edit
molecular data, transform camera keys or recalculate/remap scientific analyses.

```python
review = view.movie.review_import(recipe, target_map=[
    {"source": {"domain": "region", "tag": "site"},
     "target": {"domain": "region", "tag": "pocket"}}
])
view.movie.apply_import(review)  # after checking changes/conflicts/warnings
```

Map records have explicit domain/tag pairs and are one-to-one. Version-2 maps
retain the target domain. A changed molecular binding requires explicit maps
for every tagged track target and a new-to-old `structure_index_map`, using
the existing structure-correspondence convention. Each referenced source frame
needs one destination; absent or duplicate destinations are conflicts. An
unmapped same-name region/analysis must retain its existing identity. Region
UIDs are local to a View: also compare the molecular definition and its region
dependency closure, retaining a definition digest in the association record. An
explicit scientific-target substitution reports both associations and does
not claim global occurrence identity or authenticate the declared correspondence.
Camera keys remain in their original world coordinates. The review exposes
baseline and implicit-start changes; acceptance preserves keys except declared
frame-index substitutions. Persist compact import provenance, not a recursive
copy of every parent recipe.

The optional `provenance` record uses `molsysviewer.movie_import@1`: source
recipe SHA-256/version/binding, declared target and structure maps, per-track
old/new associations and warning codes. It describes the import accepted at
that moment, not the current validity of edited tracks or authentication of
source data. Rebase and track edits retain it; another import replaces it with
its direct parent's digest/associations rather than nesting parent recipes.
Python and TypeScript validate it. Compact renderer recipes omit this history;
JSON, sessions and media manifests retain it.

Reviews retain one private source/options ticket per destination. Regenerate
the full report against that ticket and the current destination before installing
the candidate; reject edits, stale context and active Movie work. Failed review
construction preserves the previous accepted plan and valid review. Accepted
imports do not apply scene commands and remain headless/composable.

### Reviewed legacy migration

`review_import()` also admits a bounded version-1 migration profile.
Existing version-1 `from_dict()` and playback remain available. Restoration
does not silently convert a legacy artifact; migration uses the same detached
review, private ticket and explicit `apply_import()` boundary as version 2.

Legacy version 1 has global keyframes, Cartesian camera interpolation and
rounded structure sweeps. Migration must not silently substitute quaternion
motion or held structure endpoints. The first admitted migration profile
requires complete camera/structure channels across the global keys, whenever
those channels occur. It retains Cartesian movement with an explicit camera
interpolation marker and compiles rounded sweeps into bounded discrete events.
The explicit Cartesian profile above supplies its camera prerequisite.
Constant-up, nonsingular Cartesian segments preserve physical camera orientation;
the final pose derives its orthonormal up as in the version-2 evaluator.
Unsupported/unsafe paths and partial global channels are named conflicts.
The legacy `__proto__` visibility tag is also refused: the original sampler
ignored its boolean value, so assigning a typed target would add a new effect.
Legacy visibility tags require explicit mapping from
`{"domain": "legacy", "tag": ...}` to an existing tagged scene domain.
A camera-free legacy recipe requires an explicit baseline camera;
an override may not alter a recorded camera path. Before the first legacy
camera key, the first recorded pose is held, matching the original sampler.

Structure compilation uses the original outgoing easing and positive-tie
`Math.round` semantics. Each change starts at the first representable binary64
timestamp that reaches the new integer under the original operation order;
descending ties are not converted with Python's `round()`. Coincident events
coalesce to the actual sampled value. A conservative preflight of
`1 + sum(abs(next_index - previous_index))` must not exceed 100,000 serialized
events. This budget is not a universal renderer-memory guarantee. All actual
intermediate frames must resolve uniquely through a supplied new-to-old map,
or match declared destination indices when no map is supplied.

Legacy recipes lack source binding and initial scene visibility. Receipt
`molsysviewer.movie_import@2` records source version 1 and
`source_binding: null`; source target identities remain empty. It retains the
source digest, explicit maps, real destination identities and warning codes.
Sparse visibility uses the prepared destination's initial values before its
first key and reports affected tracks. Acceptance declares correspondence,
without authenticating origins or performing alignment. Version-2 imports keep
their existing `@1` receipt and actual source binding. Importing a migrated
recipe again records only its immediate version-2 parent, not recursive history.

`tests/test_movie_legacy.py` protects the public review/acceptance, safe-path
refusal, intermediate-frame maps, exact boundaries, sparse visibility, session
recovery and executable example. Shared fixtures compare the public migration
to the actual legacy TS sampler. The Movie seek browser guard additionally
checks imported discrete steps, primary/popup draws, preview and sessions.
This bounded profile is not a claim that every historical artifact can migrate.

The export job has a correlated identity, synchronous progress callbacks,
task cancellation and a detached result manifest. Synchronous existing
calls need a declared compatibility route; a notebook cannot block its own
comm event loop while waiting for frames. Preserve user-facing semantics or
provide an explicit reviewed migration rather than silent signature drift.

## Application, playback and export ownership

The first live route is a single Python seek. It validates the recipe and
reserves the reply before applying commands, pauses trajectory and camera
motion, and sets the evaluated camera and structure. It applies visibility through existing
member owners, composing Movie layer gates before issuing final deltas. One
scene history operation groups those visibility changes. The primary canvas samples
the camera and structure after frame projections and draw are current. The
reply must match the pose and stopped structure. Cancellation or timeout
retires the request and can leave already accepted changes on screen. A changed
recipe, scene or navigation intent invalidates the acknowledgment.

Version-2 preview uses a single primary-renderer clock. The first draw request
passes a compact evaluator recipe containing the tracks and the baseline values
needed by them. Every response acknowledges the actual draw and proposes the
next sample at the renderer's monotonic time. The Python owner checks the
proposal against its recipe and issues the next sample through ordinary scene
commands. There is one outstanding draw. Popups receive scene projections
from that clock. Samples with unchanged visibility avoid overlay snapshots,
and the recipe never carries trajectory coordinates. Preview may skip times
under load and always applies the terminal sample on normal non-looping
completion. Pause drains the pending draw and returns its sample. Seeking
drains preview before starting a distinct request. A session saved after pause
restores the visible scene and the recipe.

One execution owner arbitrates Movie, trajectory playback and camera spin/rock.
Starting Movie explicitly pauses competing motion. Each application has a
generation/request identity and awaits structure data, representation/anchor
refresh, overlays and actual final draw. Stale work cannot report completion
for a replacement job. Stop drains pending writes and leaves the observed pose;
Reset explicitly returns to baseline. Neither implicitly restarts prior clocks.
Reuse the existing frontend request, coherent-capture and owned streaming
boundaries instead of introducing another uncorrelated event list. A stopped
or sought Movie records its applied time and visual overrides with the scene;
coherent saving must preserve that actual pose and its executable timeline,
rather than refusing every scene that has ever used Movie visibility.

Evaluate independent channels first, then apply only differences through
existing scene owners; do not rebuild the entire scene at each frame. Bound
in-flight frames and encoded storage. Video export streams frames to a qualified
encoder with backpressure and uses an atomic destination. Cancellation, host
loss, unavailable codecs and invalid images produce explicit terminal outcomes,
clean up owned resources and preserve an existing destination. A placeholder
image is never a successful movie. The export manifest retains plan/assets,
runtime/encoder identity, units, sampling, resolution and actual outcome.

The initial export route requires version-2 capture plus the explicit
`movie_frame_capture: [1]` capability on the primary canvas. It never falls
back to a placeholder. Each frame carries its job, index, dimensions,
composition and multisampling level. Python checks the echoed metadata and
PNG dimensions before decoding; a stale or malformed reply cannot complete a
new job. Revision changes during export refuse publication. Serialized
static-definition checks reject unreviewed changes to the recorded catalogue;
explicit reviewed rebasing can adopt intentional scene edits before export.
Observed supported environment channels and acknowledged live rebase reviews
extend M1; reviewed version-2 mapping is received, while legacy migration and
richer catalogues remain open. The
recorded state catalogue does not imply a snapshot of every renderer setting.

Export uses Mol*'s public image pass in an independently owned task. Abort is
cooperative at its task checkpoints and never calls a global task abort. An
in-flight GPU operation retains screenshot ownership until it actually settles.
The Movie default multisampling level is 2; the helper's previous photographic
settings are restored and interactive-canvas quality is not changed. The
renderer's remaining deadline includes the draw barrier and image capture.

Python sends one decoded RGB frame at a time to a single-thread FFmpeg pipe,
with backpressure and finite waits. The keyword-only `codec="auto"` keeps MP4
on libx264/CRF 18/medium/faststart. WebM auto-selection prefers libvpx-vp9,
then libaom-av1 when VP9 is absent; both use CRF 30 without a target bitrate.
Explicit `h264`, `vp9` and `av1` choices require their exact native encoder
and a compatible container. PNG/HTML admit only `auto`. AV1 additionally
records `cpu_used=6`; row multithreading is disabled and threads remain one.
Bounded version/encoder queries share one preparation deadline, inspect the
same executable later used for encoding and retire only their own subprocess.
Native failure, output overflow and missing codec remain distinct outcomes.
The manifest records `molsysviewer.movie_codecs@1`, requested/actual codec,
ordered candidates, available choices, explicit colour conversion, provider
version and executable digest. Studio exposes the same choice behind its
collapsed Video codec controls and displays the selected codec after saving.
Source support is not native Windows/installed acceptance. PNG ZIP
stores each lossless image immediately and appends the manifest; videos embed
it as comment metadata. Both paths use a temporary sibling destination, then
atomic no-clobber publication by default or explicit atomic replacement.
Task cancellation retires the owned encoder and removes temporary output,
preserving any existing destination. The view remains at its last applied pose.

Media composition explicitly includes the molecular canvas and selected visual
overlays, without Studio, toolbars or authoring controls. Native geometry and
DOM plots/legends cannot silently receive different export treatment. The same
composition descriptor declares included layers and their placement at export
resolution. An unsupported visible overlay needs a clear refusal or an explicit
user choice to exclude it; a successful file cannot quietly omit part of the
authored story. Historical figure context remains available in the preserved
plan/assets even when its expandable details are not painted into each frame.

Portable web export contains the same plan, molecular/analysis assets and
identified runtime, plus a player with play/pause/seek and an explicit asset
loading policy. It must work from its documented deployment route without a
Python kernel, and must not quietly depend on an owner's local paths. Offline
packaging and network dependencies must be stated and tested separately.

## Migration and receiving

The version-2 recipe is fully validated before replacement. Migrate detached
v1 camera/structure keys into independent tracks with explicit units and a
supplied baseline. Resolve old untyped visibility tags only when unambiguous;
otherwise require a domain map. Preserve the original recipe and return a
migration report. Unknown future schema versions are rejected.

M1 acceptance needs genuine bundled molecular demos, immutable inspection,
invalid-import preservation, target collisions/remapping, nondefault units,
cross-language arbitrary-time oracles and save/reopen integration. M2–M6 then
receive the actual pocket/ligand/interactions/labels story, calm Studio
authoring, both popup routes, real final draws, useful readable video and
portable web playback. Source tests do not substitute for these outputs or
their installed/native/human scopes.
