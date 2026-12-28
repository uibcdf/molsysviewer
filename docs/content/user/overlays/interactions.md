(User_Overlays_Interactions)=
# Visualizing interactions

Use Interactions to show chemically interpreted relationships while retaining
their method, measurements and evaluated structures. A named scientific analysis
is stored in your view's molecular system. A tagged visual set selects what to
draw from that analysis. You can create several sets from the same data.

For basic interaction display, use MolSysMT **0.23.0 or later** with
MolSysViewer **0.24.0 or later**. MolSysMT provides the calculations and
H5MSM storage directly. You can use both without registering an add-on.

For the **contact persistence map and timeline**, use MolSysMT **0.24.0**
or a later build that provides `Interactions.temporal_presence()`.
MolSysMT 0.23.0 lacks this operation.

Interactions results, queries/pages and detection families remain **experimental**,
including in MolSysMT 1.0. A qualified package pair does not make the scientific
profiles stable or promise compatibility with every future provider version.
Observation indices belong to one version of an analysis: saving and querying
preserve them, but replacing or remapping the analysis can reassign them.

## Choosing a source

The floating Studio card has an **Interactions** tab with three routes:

- **Calculate:** choose a supported interaction family and its scientific
  parameters, save the result under a name, then create a visual set.
- **Stored analysis:** create a visual set from an analysis already in the system.
- **H5MSM file:** load one named analysis, then create its visual set. The path
  addresses the Python session's filesystem.

Python calculation uses the visible structure by default. In Studio, choose
**Calculate structures** independently of **Display structures**. Request all
structures or an explicit list when you need broader calculation coverage.
Playback only queries saved results;
it does not calculate new interactions. A structure evaluated without results and
a structure that was never evaluated have different statuses.

Public molecular-data setters invalidate old evaluated coverage. Direct changes
to raw arrays require explicit invalidation. Changing coordinates or calculation
parameters does not automatically recalculate an analysis.

Inspection pages bound the observations and participants copied after constructing
a query. They do not bound total memory: queries can retain indexes and metadata
can grow with the structure count. The current workflow loads named analyses into
memory; it does not provide public file queries without loading the selected
H5MSM analysis.

Buch uses a hydrogen–acceptor distance criterion, with a default threshold of
2.3 Å. This is a particular criterion, not a general certification of hydrogen
bonds. Disulfide candidates are geometric sulfur–sulfur contacts; calculating them
does not add covalent bonds to the topology. Periodic calculations require valid
box vectors and preserve the images chosen by the detector.

## Calculating from Python

Calculate first, then add a visual set. The returned result is retained in
`view.molsys.interactions`; adding or hiding a visual set does not recalculate it.
This example evaluates every structure in a three-structure view:

```python
import molsysviewer as msv

with msv.demo["pentalanine"] as trajectory:
    view = trajectory.extract(structure_indices=[0, 8, 3])
result = view.interactions.hbonds.get_buch_hbonds(
    name="hydrogen_bonds", structure_indices="all", pbc=False,
)
hbonds = view.interactions.add("hydrogen_bonds", tag="hbonds")
```

You can inspect any evaluated structure and control the set independently:

```python
observations = view.interactions.inspect("hbonds", structure_index=2)
hbonds.hide()
hbonds.show()
```

Use a distinct analysis name for another calculation. Existing names are not
overwritten. Calculating does not add covalent bonds or alter molecular topology.
Each method has an explicit signature; scientific defaults and profiles follow
the corresponding MolSysMT detector. For example, the generic hydrogen-bond
getter defaults to Baker–Hubbard, whereas `get_buch_hbonds` explicitly selects Buch.

## Supported families and their graphics

The methods below belong to `view.interactions`. Pass `name=...` and the
scientific parameters required by the selected getter. Studio calls the same
family getters. There is no generic public `compute()` operation.

| Family | Python getter | Graphic representation |
| --- | --- | --- |
| Hydrogen bonds | `hbonds.get_hbonds`, `hbonds.get_buch_hbonds`, `hbonds.get_luzard_chandler_hbonds` | Hydrogen–acceptor link; donor, hydrogen and acceptor remain inspectable. |
| Disulfide candidates | `disulfides.get_disulfide_candidates` | Sulfur–sulfur candidate link; no covalent bond is added. |
| Ionic contacts | `ionic.get_ionic_interactions` | Positive–negative participant guide, using centroids for compound participants. |
| Pi–pi | `pi_pi.get_pi_pi_interactions` | Ring-centroid guide. |
| Cation–pi | `cation_pi.get_cation_pi_interactions` | Cation-to-ring-centroid guide. |
| Halogen bonds | `halogen_bonds.get_halogen_bonds` | Halogen–acceptor link; all four scientific participant roles are retained. |
| Hydrophobic contacts | `hydrophobic.get_hydrophobic_interactions` | Contact link between the observed participants. |
| Metal coordination candidates | `metal_coordination.get_metal_coordination` | Metal–ligand candidate link. |
| Water bridges | `water_bridges.get_water_bridges` | Two or three hydrogen–acceptor segments per occurrence for one or two water mediators. |

A centroid guide is a visual aid. Its length does not replace a detector's
recorded measurement, such as the minimum distance between charged groups.
An observation can produce several segments; the displayed occurrence count
and segment count therefore need not match. Compound participants split across
a periodic boundary are reported as unsupported rather than silently unwrapped.

## Declaring file correspondence

An independent analysis must use the same atom and structure order as your loaded
system. You must explicitly declare that correspondence. If the order differs,
provide ordered source atom and structure maps. Dimension and index validation do
not prove that a file belongs to your system; source labels preserve provenance
without authenticating the origin.

H5MSM can contain a full molecular system and named analyses, or only named
analyses. Loading an analysis through Interactions does not replace coordinates.
Saving a MolSysViewer session preserves the system, complete analyses and visual
references together. A visual state file alone needs the corresponding scientific
analyses already loaded.

## Saving named analyses

Use `view.interactions.save` to keep scientific results in an interactions-only
H5MSM file. Choose one analysis name or a nonempty list; omit `analysis_names`
to save every named analysis in the view. The file retains complete analyses
and their atom/structure index domains, rather than the visual set's filter.
It contains neither molecular coordinates nor scene styles.

```python
view.interactions.save("hydrogen_bonds.h5msm", analysis_names="hydrogen_bonds")
reloaded = view.interactions.load(
    "hydrogen_bonds.h5msm", analysis_name="hydrogen_bonds",
    name="hydrogen_bonds_reloaded", assume_aligned=True,
)
```

Here the file was saved from the same unchanged system, so its indices are
aligned. For an independent file, verify correspondence before declaring
`assume_aligned=True`. Loading adds scientific data; call `add` when you also
want a visual set. Existing analysis names are not overwritten.

Saving refuses an existing destination unless you supply `overwrite=True`.
Names are validated before writing, and a completed file replaces the destination
only after serialization succeeds. Saving analyses is distinct from saving a
session, which retains the molecular system and scene together.

## Filtering and inspecting a set

The display filter is independent of the calculation scope. Filtering cannot
create observations for atoms or structures that were not evaluated.

| Mode | Retained interactions |
| --- | --- |
| `involving_selection` | At least one participant atom is in your selection. |
| `within_selection` | All participant atoms are in your selection. |
| `across_selection_boundary` | Participant atoms are both inside and outside your selection. |
| `between_selections` | Participants touch both disjoint selections A and B. Exclusive confines all atoms to their union. |

Atom and structure indices are local to the loaded system. You can supply
nonconsecutive integer lists. The selection dock fills the same selections used
by the Python API.

Each saved card offers Focus, Show/Hide, Edit, Inspect and Delete. Edit changes
the filter, color, opacity or radius in one undoable Apply operation. Layers
control visibility through the existing scene controls. Deleting a set retains
its scientific analysis. Delete an unreferenced analysis explicitly from the
stored-analysis section when you want to remove the data.

Inspect shows the current frame's participants, roles, measurements and units,
evidence, periodic images and occurrence identities. It also states the
calculation scope. Compound participants remain inspectable even when their
graphic representation is unsupported. Inspect the recorded measurement and unit
when interpreting a guide or candidate link.

### Exploring an interface by residue

In the development version, open **Interface report** on a saved set in live
Studio. It lists the residues in interchain observations that match the set's
filter for the current structure. Click a residue to focus the camera on the
whole residue. The analysis name and structure stay visible above the list.

Each residue has one row per canonical chain and group, even when it participates
in several observations. The report uses participants with chain and group
identities. It includes observations with unavailable graphics and distinguishes
an empty evaluated interface from a structure outside the analysis or display
scope. For a report that reaches its size limit, narrow the set's display filter.

Use `view.interactions.interface_report(tag, structure_index=...)` in Python
to read the same rows. Their atom indices identify the contributing atoms.
When you reopen an MSV, generate the report from its saved analysis and set.

### Reading another inspection page

`inspect` returns a bounded page of observations for one structure. Its `total`
counts filtered occurrences; `next_offset` identifies the next page. Stop when
it is `None`, and check `limit_reason` before treating inspection as complete.
Use the returned offset instead of assuming that every page has the requested
length. In this demo, switch to local structure 1 to inspect its hydrogen bonds:

```python
view.player.go_to_structure(1)
page = view.interactions.inspect("hbonds", offset=0, limit=1)
if page["next_offset"] is not None:
    page = view.interactions.inspect("hbonds", offset=page["next_offset"], limit=1)
```

Inspection remains available when the selected set is too large to draw. It
does not require copying every occurrence into a Python dictionary. Check the
page's `status` and `limit_reason`: excluded or unevaluated structures and
participant/byte limits are explicit, rather than silently incomplete results.

### Selecting or focusing an observation

Studio's inspector offers **Select participants** and **Focus participants**
for each observation. Python provides the same operations. Inspect the visible
structure first, then use the occurrence identifier and revisions from that
latest page:

```python
page = view.interactions.inspect("hbonds", limit=50)
if page["observations"]:
    occurrence = page["observations"][0]["occurrence_index"]
    identity = dict(
        structure_index=page["frame"],
        analysis_revision=page["analysis_revision"],
        query_revision=page["query_revision"],
    )
    atoms = view.interactions.select_observation("hbonds", occurrence, **identity)
    view.interactions.focus_observation("hbonds", occurrence, **identity)
```

Selection includes every atom in each participant, including compound rings or
groups. Focus uses their canonical molecular coordinates; it does not unwrap
periodic images. After changing the visible structure, filter or analysis,
inspect again. A stale identity or an occurrence absent from the latest page
is rejected before selection or camera changes. Editing the returned dictionary
does not change the internally retained participants.

## Understanding limits

Live projection is bounded to 50,000 selected observations and 8 MiB of geometry
per set and frame. Inspection pages contain at most 200 observations (50 in
Studio), with a 512 KiB reply budget and bounds on compound participant details.
The published provider supports bounded occurrence pages, which the inspector
uses without serializing the whole analysis. A fallback for results without that
page interface checks materialization before copying the selected frame.
An oversized request reports a limit
with its count; narrow the filter to inspect it. These budgets do not bound the
memory occupied by the loaded trajectory or complete scientific analysis.

Static HTML embeds frame geometry within a 64 MiB interaction budget and fails
explicitly when that budget is exceeded. Overlapping sets currently repeat that
geometry. The scientific inspector requires a live Python session.

See {doc}`../cookbook/interactions_workbench` for the executable Python workflow.

## Following an observed contact through a trajectory

In **Studio → Interactions → Inspect**, choose **Source frames** on an
occurrence. The table follows that particular relation and retains duplicate
observations in its count. An evaluated frame where the relation was absent
shows zero. Unevaluated frames and frames excluded by the displayed filter
have no count. Select a frame to move the viewer and inspect the observations
there. **Select participants** and **Focus participants** use the displayed
occurrence and its current analysis and query revisions.

For a runnable example, download the {download}`pentalanine script <../cookbook/contact_timeline.py>`
beside your notebook. The script creates a set named `contact` and opens
on structure 3, where the contact is present. Use a MolSysMT build with
`Interactions.temporal_presence`.

```python
from contact_timeline import make_view

view = make_view()
page = view.interactions.inspect("contact")
row = page["observations"][0]
frames = view.interactions.observation_frames(
    "contact", row["occurrence_index"], structure_index=page["frame"],
    analysis_revision=page["analysis_revision"], query_revision=page["query_revision"],
    offset=0, limit=20,
)
assert [item["source_frame"] for item in frames["rows"]] == [0, 8, 3, 0, 8]
assert [item["count"] for item in frames["rows"]] == [1, 0, None, 1, None]
```

Each row includes the local frame, the provider's source frame when mapped,
the coverage status and the occurrence count. Use `next_offset` for the next
page. The result also records the source, filter, method, parameters and
measurement units. Multiple atom relations can refer to the same residue pair.

## Mapping contact persistence

Open **Contact persistence** on a named interaction set in a live Studio
connected to a MolSysMT backend that supplies `Interactions.temporal_presence`.
The map and **Pair statistics** list summarize observed residue pairs in that
set's filter. They show the fraction of evaluated structure weight in which a
pair was observed. Parallel observations and distinct atom-level relations for
the same pair contribute one presence per structure. An evaluated structure
with no matching observation contributes to the denominator. Unevaluated and
filter-excluded structures do not contribute. A zero denominator yields an
undefined fraction.

The map is sparse and paginated. It counts observations that project to
two distinct MolSysMT groups, such as residues or ligands. Studio reports
the number outside that projection. Weights default to one. To change them,
enter one nonnegative weight per loaded structure in local order.

In development builds after 0.26.0, enter **Minimum persistence (%)** and
choose **Apply weights and filter**. For example, enter `60` to keep pairs
present in at least 60% of the evaluated weight. Studio filters the whole
map and **Pair statistics** before dividing them into pages. It compares
the original fraction. A pair present in two of three equally weighted
structures displays 66.67% and falls just below a minimum of `66.67`.
A minimum of `0` includes defined zeros. Leave the field blank to include
undefined values too. The analysis, 3D display and saved plots stay
unchanged. Reapply weights and the minimum after reopening a session.

### Following one contact

To distinguish two contacts between the same residues, use the **ID**
column in **Contact persistence**. Each row describes one observation in
the current loaded structure. The **Groups** column uses loaded group
indices, so matching residue labels on different chains stay distinct.
Check the source index alongside the loaded structure index when a
trajectory repeats a model.

1. Choose a column heading to sort by ID, group pair, family, distance
   or persistence. Choose it again to reverse the order. The table covers
   all matching pairs across the map pages. Missing distances appear
   as **—** at the end in either order.
2. Choose an ID to select that observation's atoms and inspect its
   measurements. Studio opens the matching map page, marks the cell and
   plots counts for the whole pair. Two IDs can select the same atoms.
3. To start on the canvas, right-click an interaction and choose
   **Inspect This Interaction…**. Studio locates its ID and leaves your
   working atom selection in place. If the minimum hides the pair or the
   contact spans more than two groups, use the individual inspection
   details. The map keeps its filter.

After moving the player independently, choose **Show contacts for
structure** to refresh the rows. During playback Studio keeps the map
and drops rows from the previous structure. If the table would exceed
the inspection budget, Studio explains the limit and keeps the map
available. Use **Inspect** for individual pages of observations.

### Following a pair

Select a cell to see the pair's counts by loaded structure. The bars
count individual observations, so three parallel observations can produce
a bar of height three and still contribute only one presence. All pages
use the same peak for that pair. **0** means evaluated and absent.
**U** means unevaluated and **X** means excluded by the set's filter.
Hover or use the arrow keys to inspect a bar's source frame and weight.
Click or press **Enter** on a bar or table button to move to that structure
and select the participating atoms. A structure without observations
clears the selection. **Back to map** returns to the same page and filter.

Use `view.interactions.contact_persistence(tag)` for the same summary in
Python. Pass `weights=` to use explicit weights. In Python the minimum
is a fraction, so `min_persistence=0.6` corresponds to `60` in Studio.
The map returns `total` matching pairs and `unfiltered_total` observed pairs.
For a single timeline, pass `group_pair=(a, b)` with two loaded group
indices and omit the minimum. Pages provide
`next_offset`, and the Python result retains contributing catalog relation
indices, the analysis and query identities, and scientific provenance.
You can edit a returned report without changing the scene. Use
`view.interactions[tag].set_filter(structure_indices=[0, 2])` to change
the set's sampled structures explicitly.

### Following a contact across repeated frames

Continue with the pentalanine view from the preceding example.
The script uses a distance threshold of
7.2 Å between atoms 0 and 18 without periodic wrapping. This threshold
separates two example structures and has no chemical interpretation.

```python
view.show()
```

Open **Interactions → Contact persistence** on the **contact** set.
Choose the **ACE 1 × ALA 3** cell. Focus a structure button and press
**Enter**. Watch the left pane, the active selection and the plot while
the right pane stays on loaded structure 1.

| Loaded structure | Source frame | Coverage | Plotted count |
| --- | --- | --- | --- |
| 0 | 0 | Observed | 1 |
| 1 | 8 | Evaluated, absent | 0 |
| 2 | 3 | Unevaluated | Gap |
| 3 | 0 | Observed | 1 |
| 4 | 8 | Excluded by the display filter | Gap |

Structures 0 and 3 both select atoms 0 and 18 at about 7.127 Å. At
structure 1 their distance is about 7.308 Å and the selection clears.
The plot uses loaded indices so the two copies of source frame 0 stay
distinct. Both count toward the example's 2/3 persistence. Repeating
frames this way changes their statistical weight.

Save the comparison with `view.save_session("contact.msv")`. When you
reopen it, the plot retains the original counts and coverage. If you
change the filter, reopen the persistence map to inspect the new sample.
The saved plot still describes the original one.

## Comparing two interfaces

In the development version, choose **Compare interfaces** on a saved
interaction set. Pick a reference set from this view or another tab in
the same live notebook output. Check that the two methods, search scopes
and filters answer the question you have in mind. For example, a pair
can disappear simply because one filter excludes its interaction family.

1. Read the loaded group indices in square brackets on each persistence
   map. Enter a one-to-one **Group map** such as `0:3, 249:251` to match
   group 0 to group 3 and group 249 to group 251. A residue number can
   occur on several chains. Use the index in the loaded system.
2. Leave the weights blank to give each structure weight one. To change
   either side, enter one nonnegative value per loaded structure, including
   those outside the filter. The two lists can have different lengths.
3. Choose **Compare stored interfaces**. The table shows up to 20
   interchain pairs. Hover over the indices for residue names. Δ is
   reference minus primary in percentage points. **Download CSV** and
   **Download JSON** include the entire comparison. Use **Refresh sets**
   after editing a reference.

Each side counts a pair once per structure with at least one matching
observation. Only sampled, evaluated structures contribute their weights
to the denominator. For example, suppose a pair has three observations
in the first structure, zero in the second, an unevaluated third and
an excluded fourth. Its persistence is 1/2 with uniform weights and 2/3
with `2,1,50,100`. The change is +16.67 percentage points after rounding.
The persistence map's minimum has no effect on the comparison.

**Unmatched** means that the mapping omits a group. **Undefined** means
that the evaluated weight is zero. A mapped pair with zero persistence
had no matching observation with positive weight in that sample. The
comparison includes pairs observed on at least one side. It neither
aligns coordinates nor pairs frames.

### Checking an interface after reopening

Download the {download}`TcTIM script <../cookbook/tctim_interface_figure.py>`
alongside your notebook. This example uses the real 1TCD structure and
an 8 Å Cα distance cutoff between chains A and B without periodic wrapping.
The group indices correspond directly because the second view reopens
the very same system. Choose a new output directory each time.

```python
from tctim_interface_figure import prepare_scene

with msv.demo["1TCD"] as primary:
    prepare_scene(primary)
    rows = primary.interactions.interface_report("interface")["residues"]
    mapping = [(row["group_index"], row["group_index"]) for row in rows]
    primary.save_session("tctim.msv")
    with msv.load_session("tctim.msv") as reopened:
        comparison = primary.interactions.compare_interfaces(
            "interface", reopened.interactions["interface"],
            group_pairs=mapping, output_directory="tctim-comparison",
        )

assert len(comparison["pairs"]) == 103
assert all(pair["reference_minus_primary"] == 0 for pair in comparison["pairs"])
```

`comparison.json` holds the explicit mapping, the two filters, methods,
units, search scopes, source indices, participant atoms and individual
observations. In `contacts.csv`, join the two sides by `pair_index`.
Each row describes one loaded structure on one side. `other_group_indices`
follows the order in `group_indices`. A blank count distinguishes an
unevaluated or excluded structure from an evaluated zero. If a side has
no pairs, rows marked `coverage` still describe its sample. Both exports
read saved observations and require MolSysMT's `temporal_presence` and
`to_page` methods. You can reopen and compare without the original detector.
