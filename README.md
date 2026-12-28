# Computational Design Toolkit

**Computational Methods for Environmental Intelligence & Spatial Design**

![Framework diagram: Geospatial Intelligence feeds Environmental Analysis, which feeds Rule-Based Generation, with Environmental Sensing feeding time-series data back into analysis](Documentation/assets/hero_framework.svg)

<sub>*Conceptual diagram, not software output. Filled markers are tools in this
repository today; hollow markers are planned (see [ROADMAP.md](ROADMAP.md)).*</sub>

A toolkit for reading a site's spatial and environmental conditions and turning
them into explicit, reproducible design decisions. It is built on Rhino +
Grasshopper, Python, and Houdini, and developed by **Yuxuan Tu**.

The toolkit grew out of scripts written for architecture and landscape
projects. It is being reorganized around four methods, each answering one
question about a site. The tables below separate what exists today from what
is planned.

## Framework

| | Method | Question | Today |
|---|--------|----------|-------|
| **01** | **Geospatial Intelligence** | What is the spatial context? | Planned: GeoJSON, DEM, and coordinate-system tools |
| **02** | **Environmental Analysis** | What are the environmental conditions? | **4 tools**: slope, rainwater flow, rockfall, erosion |
| **03** | **Rule-Based Generation** | How do constraints become spatial decisions? | Planned. The parametric geometry systems below are the starting point. |
| **04** | **Environmental Sensing** | How do conditions change over time? | Planned |

Supporting utilities (parametric geometry, modeling aids, Rhino ↔ Revit
interoperability, and Illustrator automation) cover the day-to-day modeling
and production work around these methods.

## Available tools

**Status** follows the levels in the [documentation template](Documentation/TOOL_TEMPLATE.md#validation-status).
Every current entry is **Unverified**: it is published and documented, but
not yet run against a documented example with a recorded result. Raising
these to *Manually tested* or *Validated* is part of Phase 3.

### 02 · Environmental Analysis

| Tool | What it does | Host · dependencies | Status |
|------|--------------|---------------------|--------|
| [Slope analysis](Analysis/slope) | Grade across a terrain mesh from face normals; flags buildable and unbuildable zones. | Grasshopper · native only | Unverified |
| [Rainwater flow](Analysis/rainwater_flow) | Traces surface-runoff paths across terrain from seeded start points. | Grasshopper · SonicFlow plugin | Unverified |
| [Rockfall simulation](Analysis/rockfall) | Kangaroo physics drop onto terrain under gravity, to visualize where loose material travels. | Grasshopper · Kangaroo 2 | Unverified |
| [Erosion simulation](Analysis/erosion) | Hydraulic erosion and flow-field visualization on a procedural heightfield. | Houdini 21 · stock SOPs | Unverified |

### Supporting utilities

| Area | Tool | What it does | Host · dependencies |
|------|------|--------------|---------------------|
| Geometry | [Lofting Lattice With Grid](Geometry/Lofting_Lattice_With_Grid) | Stacked lofted slabs cut from a surface, plus a 3D beam grid trimmed to a lofted solid. | Grasshopper (Rhino 8) · GhPython 3 |
| Geometry | [Circle Packing](Geometry/Circle_Packing) | Non-overlapping circles packed inside a boundary, used as a floor pattern. | Grasshopper · Kangaroo 1 (legacy) |
| Modeling | [contour](Modeling_Help/contour) | Evenly spaced section or contour curves through geometry. | Grasshopper · native |
| Modeling | [tween](Modeling_Help/tween) | Interpolated in-between curves between two profiles. | Grasshopper · CORE.GH, LunchBox |
| Modeling | [ramp](Modeling_Help/ramp) | Straight ramps with landings; helical ramps. | Grasshopper · native |
| Modeling | [perforation](Modeling_Help/perforation) | Attractor-driven openings across a panel. | Grasshopper · native |
| Modeling | [diagrid](Modeling_Help/diagrid) | Diagonal structural grid over a roof surface. | Grasshopper · BullAnt, LunchBox |
| Modeling | [fillet](Modeling_Help/fillet) | Offset a curve and round its corners. | Grasshopper · BullAnt |
| Interoperability | [block_to_family](Rhino_to_Revit/block_to_family) | Rhino block instances to Revit family instances. | Grasshopper (Rhino 8) · Rhino.Inside.Revit |
| Interoperability | [elefront_bake_attributes](Rhino_to_Revit/elefront_bake_attributes) | Bake geometry with key/value attributes for downstream BIM use. | Grasshopper (Rhino 8) · eleFront 5 |
| Illustrator | [stroke-to-fill](Illustrator/stroke-to-fill) | Move each path's stroke colour to its fill and clear the stroke. | Illustrator ExtendScript · has a [known issue](Illustrator/stroke-to-fill#known-issue) |

Dependency and compatibility details for every entry are in the
[repository inventory](Documentation/INVENTORY.md).

## Planned

The next modules, in priority order, are detailed in [ROADMAP.md](ROADMAP.md):

- **Geospatial (P0):** GeoJSON converter, DEM-to-terrain importer, coordinate
  transformation.
- **Environmental Analysis (P0):** terrain analysis (slope, aspect,
  classification), flow accumulation, watershed delineation, each as a tested
  Python core with a Grasshopper adapter.
- **Rule-Based Generation, Environmental Sensing, integrated case studies:**
  after the geospatial and analysis foundations are in place.

New algorithms are written in host-independent Python with automated tests,
and Rhino/Grasshopper adapters are layered on top, so that results can be
checked outside a CAD session.

## Repository layout

Existing paths are kept for now so that links continue to work. The proposed
move into the target structure (`Geospatial/`, `Environmental_Analysis/`,
`Rule_Based_Generation/`, `Environmental_Sensing/`, `Utilities/`) is waiting for
approval. The mapping is in the
[inventory](Documentation/INVENTORY.md#proposed-directory-migration-not-executed).

| Folder | Contents | Proposed home |
|--------|----------|---------------|
| [`Analysis/`](Analysis) | Terrain and hydrology analysis | `Environmental_Analysis/` |
| [`Geometry/`](Geometry) | Resolved geometry systems from projects | `Utilities/Geometry/` |
| [`Modeling_Help/`](Modeling_Help) | Small reusable modeling aids | `Utilities/Modeling/` |
| [`Rhino_to_Revit/`](Rhino_to_Revit) | Rhino ↔ Revit interoperability | `Utilities/Interoperability/` |
| [`Illustrator/`](Illustrator) | Adobe Illustrator automation | `Utilities/Illustrator/` |
| [`Documentation/`](Documentation) | Template, inventory, visual identity, shared assets | unchanged |

## Requirements

| Host | Used by |
|------|---------|
| Rhino 8 + Grasshopper | All Grasshopper tools. Lofting Lattice, block_to_family, and elefront_bake_attributes need Rhino 8; the others were saved in earlier versions and have not been re-tested in Rhino 8. |
| Grasshopper plugins | Listed per tool above and in each tool's README. Install from [Food4Rhino](https://www.food4rhino.com/) or the Rhino Package Manager. |
| SideFX Houdini 21 | Erosion simulation |
| Autodesk Revit + Rhino.Inside.Revit | block_to_family |
| Adobe Illustrator | stroke-to-fill |

## Documentation standards

Every tool README follows [Documentation/TOOL_TEMPLATE.md](Documentation/TOOL_TEMPLATE.md):
purpose, method, inputs and outputs, requirements, usage, example data, example
output, limitations, and validation status. Figures follow
[Documentation/VISUAL_IDENTITY.md](Documentation/VISUAL_IDENTITY.md), and every
image is labelled as software output, a canvas snapshot, a project render, or
a conceptual diagram.

The analysis tools are simplified models for early-stage design exploration.
They are not substitutes for professionally validated hydrological,
geotechnical, or engineering analysis.

## Licence

No licence has been applied yet, so all rights are reserved by default. A
licence proposal is under review in [ROADMAP.md](ROADMAP.md#decisions-requiring-owner-approval).

## Authorship

Developed independently by Yuxuan Tu as a personal project. New work excludes
employer-owned and client-confidential code, data, and imagery, and
demonstrations use public or synthetic data. Legacy entries are being reviewed
against the same standard (see the [inventory](Documentation/INVENTORY.md#provenance)).
Third-party plugins, libraries, and algorithms are credited where they are
used.

The Phase 1 reorganization (this README, the roadmap, the documentation
standards, and the inventory) was drafted with AI assistance and reviewed by
the author.
