# Repository inventory and audit

**Audit date:** 2026-12-28 · **Commit audited:** `2e2b955` (`main`)

This document records what the repository contains at the start of the
rebranding (Phase 1 in [ROADMAP.md](../ROADMAP.md)), how each entry fits the
toolkit's new direction, and the dependency, compatibility, licensing, and
validation issues found.

## How the audit was done

- Every tracked file was listed and every README was read.
- Each Grasshopper `.gh` file was decompressed and its archive metadata read:
  declared plugin libraries, the Grasshopper version that last saved it, the
  document date, and the component types it contains. This is a static
  reading of the file. **No definition was opened or run in Rhino as part of
  this audit.**
- The Houdini `.hip` file header was read for its save version.
- Python and ExtendScript sources were read in full.

## Summary

| | Count |
|---|---|
| Source files | 16: 14 Grasshopper definitions, 1 Houdini scene, 1 ExtendScript script (plus 2 GhPython sources extracted from one definition) |
| Top-level sections | 5 (`Geometry/`, `Analysis/`, `Modeling_Help/`, `Rhino_to_Revit/`, `Illustrator/`) |
| Entries with automated tests | 0 |
| Entries with a reproducible example (input data and expected output) | 0 |
| Entries whose README lists every plugin the file declares | 9 of 15 definitions/scenes (before this PR's dependency fixes) |
| Repository licence | none (see [Licensing](#licensing)) |

## Inventory

**Alignment** rates how directly an entry supports the four pillars:
*High* means it is a direct foundation for a planned module, *Medium* means it
is related or supporting, and *Low* means it is useful but outside the core
direction. Low-alignment entries are kept and become supporting utilities.

**Status** uses the levels defined in [TOOL_TEMPLATE.md](TOOL_TEMPLATE.md#validation-status).
All current entries are *Unverified*: none has a documented example run.

### Analysis (proposed pillar: Environmental Analysis)

| Entry | Host | Plugins declared in file | Last saved with | Alignment | Notes |
|-------|------|--------------------------|-----------------|-----------|-------|
| [slope](../Analysis/slope) | Grasshopper | none (native only) | Grasshopper 8.29 | **High** | Computes slope from mesh face normals (dot product with world Z). The clearest candidate for a tested Python core in Phase 3 (Terrain Analysis, P0). |
| [rainwater_flow](../Analysis/rainwater_flow) | Grasshopper | **SonicFlow 1.0** (third-party; author not recorded in file) | Grasshopper 8.29 | **High** (topic) | The flow tracing itself runs inside the SonicFlow `Flow` component, so the algorithm cannot be inspected or tested from this repository. Phase 3 Flow Accumulation should replace it with a documented open method (for example D8). |
| [rockfall](../Analysis/rockfall) | Grasshopper | Kangaroo 2 (ships with Rhino 7+) | Grasshopper 8.29 | Medium | Component graph: `Populate 3D` start points, `Load` goal along −Z, `BouncySolver`. A physics visualization, not a calibrated rockfall-hazard model; the README must say so. |
| [erosion](../Analysis/erosion) | Houdini | stock heightfield SOPs | Houdini 21.0.700 | Medium | Terrain is procedural noise, not imported elevation data. Houdini-only, so it sits outside the Rhino/Python pipeline; keep it as a reference study. |

### Geometry (proposed: Utilities / Geometry)

| Entry | Host | Plugins declared in file | Last saved with | Alignment | Notes |
|-------|------|--------------------------|-----------------|-----------|-------|
| [Lofting Lattice With Grid](../Geometry/Lofting_Lattice_With_Grid) | Grasshopper + GhPython | none; uses **Python 3 Script** components | Grasshopper 8.29 | Low | Best-documented entry and the model for the template. Python 3 Script components need **Rhino 8**, so the README's "Rhino 7 or later" is incorrect. Extracted `.py` files have not been compared against the code embedded in the `.gh`. |
| [Circle Packing](../Geometry/Circle_Packing) | Grasshopper | **Kangaroo 0.082** (Kangaroo 1, legacy) | Grasshopper 0.9.0006 | Low | Kangaroo 1 is not bundled with Rhino 7/8 and must be installed separately; the README listed no plugin. |

### Modeling Help (proposed: Utilities / Modeling)

| Entry | Host | Plugins declared in file | Last saved with | Alignment | Notes |
|-------|------|--------------------------|-----------------|-----------|-------|
| [contour](../Modeling_Help/contour) | Grasshopper | none | Grasshopper 0.9.0076 | Medium | Contouring is directly useful once DEM import exists (Phase 2). |
| [tween](../Modeling_Help/tween) | Grasshopper | **CORE.GH**, **LunchBox 2015** | Grasshopper 0.9.0076 | Low | Largest file in the section (1.7 MB decompressed); plugins were not listed. |
| [diagrid](../Modeling_Help/diagrid) | Grasshopper | **BullAnt**, **LunchBox 2016** | Grasshopper 0.9.0076 | Low | Plugins were not listed. |
| [fillet](../Modeling_Help/fillet) | Grasshopper | **BullAnt** | Grasshopper 0.9.0076 | Low | Plugin was not listed. |
| [perforation](../Modeling_Help/perforation) | Grasshopper | none | Grasshopper 0.9.0076 | Low | |
| [ramp](../Modeling_Help/ramp) — `ramp_with_landing` | Grasshopper | none | Grasshopper 1.0.0007 (Rhino 7) | Low | |
| [ramp](../Modeling_Help/ramp) — `spiral_ramp` | Grasshopper | none | Grasshopper 1.0.0007 (Rhino 7) | Low | |

### Rhino to Revit (proposed: Utilities / Interoperability)

| Entry | Host | Plugins declared in file | Last saved with | Alignment | Notes |
|-------|------|--------------------------|-----------------|-----------|-------|
| [block_to_family](../Rhino_to_Revit/block_to_family) | Grasshopper | **Rhino.Inside.Revit 1.35** | Grasshopper 8.29 | Medium | Rhino.Inside.Revit is required but was not listed. |
| [elefront_bake_attributes](../Rhino_to_Revit/elefront_bake_attributes) | Grasshopper | eleFront 5.2 | Grasshopper 8.29 | Medium | Also uses Rhino 8 model-object components (`Query Model Objects`, `Model Object`), so it needs **Rhino 8**. |

### Illustrator (proposed: Utilities / Illustrator)

| Entry | Host | Dependencies | Alignment | Notes |
|-------|------|--------------|-----------|-------|
| [stroke-to-fill](../Illustrator/stroke-to-fill) | ExtendScript | none | Low | Known bug, already documented in its README: `NoColor` is assigned as a constructor, not an instance, and `stroked` is set to `true`. Not yet fixed. |

## Findings

### Dependencies

Six entries declare plugins that their READMEs did not mention: Circle Packing
(Kangaroo 1), rainwater_flow (SonicFlow), tween (CORE.GH, LunchBox), diagrid
(BullAnt, LunchBox), fillet (BullAnt), and block_to_family (Rhino.Inside.Revit).
This PR corrects the **Software** sections of those READMEs. Plugin versions
are the ones recorded in the files; whether current plugin releases still
open them has not been tested.

Two of these plugins are a concern for long-term use. **Kangaroo 1** has been
superseded by Kangaroo 2. The **SonicFlow** author and licence are not
recorded in the file. A tool whose core computation lives in a closed or
unmaintained plugin cannot be validated.

### Host compatibility

Six definitions were last saved with Grasshopper 8.29 (Rhino 8), two with
Grasshopper 1.0.0007 (Rhino 7), and six with Grasshopper 0.9 (before Rhino 6).
Rhino 7 and 8 can usually open 0.9-era files, but the legacy plugins those
files depend on may not load. Three
entries need Rhino 8 for certain: Lofting Lattice With Grid (Python 3 Script
components), elefront_bake_attributes (Rhino 8 model-object components), and
block_to_family (Rhino.Inside.Revit build for Rhino 8). Section READMEs that
say "Rhino 7 or later" are corrected in this PR to name the version each file
was saved with. Nothing has been tested in Rhino 7.

### Validation

- No entry has automated tests, a documented example input, or a recorded
  example output, so every entry is **Unverified**.
- Grasshopper, Houdini, and Illustrator entries can only be manually tested.
  New numerical algorithms should be written as host-independent Python with
  automated tests, with thin Grasshopper adapters on top (see ROADMAP.md,
  Technical principles).
- The analysis tools describe what they compute but not their assumptions,
  units, resolution limits, or appropriate use. The new template requires
  this.

### Licensing

- The repository has **no licence file**. By default that means all rights
  reserved: others may view and fork on GitHub but have no clear right to
  reuse the code. A licence proposal is in [ROADMAP.md](../ROADMAP.md#decisions-requiring-owner-approval)
  and has **not** been applied.
- Grasshopper definitions reference third-party plugins but do not contain
  plugin binaries, so they do not redistribute plugin code. Each plugin's
  licence still governs anyone who installs it to run the definition.
- Project renders (Lofting Lattice With Grid, Circle Packing) should be
  licensed separately from code, or excluded from the code licence.

### Provenance

The repository's policy is to publish only work authored by the repository
owner. Legacy definitions (those not saved in Grasshopper 8) predate this
toolkit and are being reviewed by the owner for provenance, plugin currency,
and continued fit before any are migrated into the new structure.

### Repository hygiene

- Large render images (up to 8.8 MB each, about 25 MB in total) are committed
  directly. Web-sized copies, or Git LFS, would keep clones small.
- There are no issue templates, contribution guidelines, release notes, or
  version tags yet. These are scheduled after Phase 1 approval (see
  ROADMAP.md).

## Proposed directory migration (not executed)

Paths are unchanged in this PR so that existing links keep working. Once the
owner approves, the proposed mapping is:

| Current path | Proposed path |
|--------------|---------------|
| `Analysis/slope` | `Environmental_Analysis/Terrain/slope` |
| `Analysis/rockfall` | `Environmental_Analysis/Terrain/rockfall` |
| `Analysis/rainwater_flow` | `Environmental_Analysis/Hydrology/rainwater_flow` |
| `Analysis/erosion` | `Environmental_Analysis/Hydrology/erosion` |
| `Geometry/*` | `Utilities/Geometry/*` |
| `Modeling_Help/*` | `Utilities/Modeling/*` |
| `Rhino_to_Revit/*` | `Utilities/Interoperability/*` |
| `Illustrator/*` | `Utilities/Illustrator/*` |

`Environmental_Analysis/Terrain/` is an addition to the roadmap's target
structure, because slope and rockfall are terrain analyses rather than
hydrology, ecology, or microclimate. The move would use `git mv` so that file
history is kept. A stub `README.md` would stay at each old section path for
one release, pointing to the new location, because GitHub does not redirect
moved folders.
