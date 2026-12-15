---
summary: Studio subpanel for Interactions.
issue: uibcdf/molsysviewer#56
status: partial
opened: 2026-07-30
closed:
verification: measured
area: [interaction, ui]
guard:
normative:
blocked_by: []
supersedes: []
---

# Studio Subpanel — Interactions (UI Design Specification)

**Partial delivery, 2026-12-14.** [MolI/molsysviewer#17](https://git.uibcdf.org/MolI/molsysviewer/issues/17)
retains the advanced controls proposed below. Studio offers a sparse
group-pair map, explicit weights, an inclusive minimum and a navigable
count chart when the provider supplies temporal presence. The
[map contract](../../../docs/content/user/overlays/interactions.md#mapping-contact-persistence)
applies the minimum to defined fractions before pagination. One filtered
request obtains the sparse observed pairs from MolSysMT and sends only
the requested page to Studio. The timeline uses a common peak across pages.
The [keyboard check](../../../molsysviewer/js/tests/e2e/interactions-subpanel-scenarios.ts)
follows all five rows of a reopened comparison and checks the selection,
both panes' endpoint coordinates and a retained plot.
The [example](../../../docs/content/user/overlays/interactions.md#following-a-contact-across-repeated-frames)
creates the plot in Python. A filter change leaves that historical plot
intact. An automatic overview for every set, filtering the 3D geometry
by persistence and third-party table imports remain proposals.
The July 2026 sketches follow the
[Interactions domain design](interactions_domain.md).
**Review 2026-10-03:** the current minimal subpanel already contains native family
calculation controls, stored analyses/visual sets, bounded occurrence pages and
row selection/focus. This record owns advanced growth, not implementation of a
missing base panel. A count-series action is conditional on the provider's public
reduction/coverage contract; full persistence analytics remain post-1.0.
**Scope update (2026-09-28):** `uibcdf/molsysviewer#114` owns a minimal
pre-1.0 Interactions subpanel, designed only after its Python API and after
inspection of the current Studio panels. This specification remains the
post-1.0 advanced UI plan. Its multi-family controls, persistence timeline,
and Mol* `GPU/Fast` label are unvalidated design sketches, not 1.0 promises.
**Visual Language:** Standard Studio Workbench design system (`panels/ui-helpers.ts`).  
The current minimal design is in [the active pre-1.0 report](../../archive/interactions_minimum_before_1_0.md#studio-subpanel-design-2026-09-30).
It follows the current panel source, distinguishes stored analyses from visual
sets, and documents empty/unevaluated states and the three native source routes.
The broader sketches below do not replace that bounded design.

---

## 1. Overview & Core Purpose

The **Interactions** subpanel manages scientifically derived atom–atom relations (hydrogen bonds, salt bridges, $\pi$-stacking, hydrophobic contacts, halogen bonds) across single structures and multi-frame trajectories.

Unlike anonymous geometric shapes, an **`InteractionSet`** is a scientific object defined by a **reproducible criterion** (or explicit pair mapping), tracking per-frame topology, contact persistence ($\%$, $0.0\text{–}1.0$), and count series over time.

This document specifies the UX/UI layout, interaction flow, and frontend-to-backend seam contracts for **`InteractionsPanel`**.

---

## 2. Layout & Structure

The subpanel follows the established 3-part Studio layout:

```
┌─ Interactions ────────────────────────────────────── [3] ─┐
│                                                           │
│  • 2 of 3 interaction sets visible   [ Show all ] [ Hide ]│
│                                                           │
│  New interaction set                                      │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ Mode: (•) Criterion   ( ) Explicit   ( ) File/DF    │  │
│  │ Kind: [ Hydrogen Bond (H-Bond)                  ▼ ] │  │
│  │ Target A: [ Anchor A ] (Ligand / 12 atoms)          │  │
│  │ Target B: [ Anchor B ] (Active Site / 45 atoms)     │  │
│  │ Criterion: [ Luzar-Chandler                     ▼ ] │  │
│  │ Cutoffs: Dist: [ 0.35 ] nm   Angle: [ 30 ] °        │  │
│  │ [ Calculate & Create Interactions ]                 │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                           │
│  Saved interaction sets                                   │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ • site_hbonds                                       │  │
│  │   hbond · 4 active edges · 85% avg persistence      │  │
│  │   [ Focus ] [ 👁 ] [ Edit ] [ 🗑 ]                   │  │
│  │   Timeline: [ ██████████░░░████████ ] 3/4 (85%)     │  │
│  └─────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────┘
```

---

## 3. Section 1: Top Status & Visibility Card

Located immediately below the `Interactions` header:

```
┌────────────────────────────────────────────────────────┐
│  • 2 of 3 interaction sets visible   [ Show all] [Hide]│
└────────────────────────────────────────────────────────┘
```

*   **Status Indicator Dot:** Green (`#34d399`) with subtle glow when at least one interaction set is visible; neutral gray (`rgba(244,244,245,0.28)`) when empty or all hidden.
*   **Readout:** `X of Y interaction sets visible`.
*   **Global Actions:** Compact **`[ Show all ]`** and **`[ Hide all ]`** buttons dispatching `show_all_interactions` and `hide_all_interactions`.

---

## 4. Section 2: `New interaction set` Form

The creation card provides a tabbed/mode-driven creation flow matching the three data sources defined in `interactions_domain.md`:

### 4.1 Mode A: Criterion-Based (Calculated via MolSysMT or Mol*)
Used for automatic calculation of hydrogen bonds, salt bridges, or $\pi$-stacking based on scientific criteria:

*   **Kind Dropdown:** Select interaction type (`Hydrogen Bond`, `Salt Bridge`, `Pi-Stacking`, `Hydrophobic Contact`, `Halogen Bond`).
*   **Engine Radio (future design only):** MolSysMT criterion versus Mol* browser calculation, if both are validated and exposed. Neither `Exact` nor `GPU/Fast` is an established performance or scientific claim.
*   **Target Staging Buttons:**
    *   **`[ Anchor A ]`**: Captures selection for group A (e.g. `Ligand (12 atoms)`).
    *   **`[ Anchor B ]`**: Captures selection for group B (e.g. `Active Site (45 atoms)`).
*   **Criterion & Cutoffs:**
    *   Criterion selector (e.g. `Luzar-Chandler`, `Buch`).
    *   Distance cutoff input (in `nm`, e.g. `0.35 nm`).
    *   Angle cutoff input (in degrees, e.g. `30 °`).
*   **Initial Style Parameters:**
    *   Color picker (`#34d399`).
    *   Line pattern (`Solid` / `Dashed`).
    *   Opacity slider ($0.0\text{–}1.0$).
*   **Creation Button:** **`[ Calculate & Create Interactions ]`** dispatches `create_interaction`.

### 4.2 Mode B: Explicit Pair Mapping
Used when a Python script pre-calculates atom pairs per frame (`0: [(3, 105), (12, 204)]`).

### 4.3 Mode C: File / Third-Party Data
Used when importing interaction tables directly from Pandas DataFrames or external analysis pipelines (ProLIF, PLIP, GetContacts).

---

## 5. Section 3: `Saved interaction sets` Cards

Each saved `InteractionSet` renders as a card in the list:

### 5.1 Collapsed Card (Clean View)
```
┌────────────────────────────────────────────────────────┐
│  • site_hbonds                                         │
│    hbond · 4 active edges · 85% avg persistence       │
│    [ Focus ] [ 👁 ] [ Edit ] [ 🗑 ]                    │
│                                                        │
│  Persistence timeline:                                 │
│  [  ██████████░░░████████  ] (Frame 12/50: 3 bonds)    │
└────────────────────────────────────────────────────────┘
```

*   **Primary Identity:** Name/tag (`site_hbonds`), kind (`hbond`), active edge count, and average persistence ($\%$ of trajectory frames where contacts exist).
*   **Button Bar (`btnRow`):**
    *   **`[ Focus ]`**: Centers the 3D camera on the interaction network centroid.
    *   **`[ 👁 / ⦻ ]`**: Toggles visibility of the interaction set.
    *   **`[ Edit ]`**: Expands/collapses the inline edit sub-form.
    *   **`[ 🗑 ]`**: Deletes the interaction set.
*   **Persistence Timeline Sparkline:** Visual bar showing contact frequency across frames. Hovering or scrubbing displays per-frame bond counts.

### 5.2 Expanded Card (`[ Edit ]` Clicked)
```
┌────────────────────────────────────────────────────────┐
│  • site_hbonds                                         │
│    hbond · 4 active edges · 85% avg persistence       │
│    [ Focus ] [ 👁 ] [ Edit ] [ 🗑 ]                    │
│ ────────────────────────────────────────────────────── │
│  [ Input: site_hbonds____________ ] [ Rename ]         │
│  [ Input: user-layer_____________ ] [ Set layer ]      │
│                                                        │
│  Style & Thresholds:                                   │
│  Colour:    [ █ #34d399 ]   Pattern: [ Dashed ▼ ]      │
│  Radius:    [ 0.05 ] nm     Alpha:   [======o==] 0.85  │
│  Min Persistence Filter: [====o========] >= 50%       │
└────────────────────────────────────────────────────────┘
```

---

## 6. Proposed actions and message contracts

The table records the original proposals. The current [Python handlers](../../../molsysviewer/viewer/panel_actions/interactions.py)
accept `min_persistence` in `inspect_contact_persistence` for map requests.
Changing this local report leaves scene history untouched.

| Frontend Action | Target Backend Handler | Payload Arguments |
| :--- | :--- | :--- |
| `create_interaction` | `create_interaction` | `kind`, `mode`, `atom_indices_a`, `atom_indices_b`, `criterion`, `cutoffs`, `color`, `pattern`, `alpha`, `tag` |
| `toggle_interaction_visibility` | `toggle_interaction_visibility` | `tag` |
| `rename_interaction` | `rename_interaction` | `tag`, `new_tag` |
| `set_interaction_layer` | `set_interaction_layer` | `tag`, `layer` |
| `delete_interaction` | `delete_interaction` | `tag` |
| `set_interaction_style` | `set_interaction_style` | `tag`, `color`, `pattern`, `radius`, `alpha` |
| `set_interaction_filter` | `set_interaction_filter` | `tag`, `min_persistence` |
| `show_all_interactions` | `show_all_interactions` | — |
| `hide_all_interactions` | `hide_all_interactions` | — |

---

## 7. History & Coalescing Discipline

*   Slider modifications (`Alpha`, `Radius`, `Min Persistence Filter`) invoke `begin_scene_history_coalescing` on `focus`/`pointerdown` and `end_scene_history_coalescing` on `change`/`blur`.
*   This ensures that continuous slider drags produce a single undo/redo transaction in scene history (Contract S6).
