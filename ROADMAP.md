# Roadmap

**Computational Design Toolkit: Computational Methods for Environmental
Intelligence & Spatial Design**

This roadmap turns a collection of individual design scripts into a coherent
toolkit of reliable, reusable, documented tools for environmental analysis and
spatial decision-making. The goal is a small number of well-tested modules,
not a large number of scripts.

Status markers: ✅ done · 🔄 in review · ⏳ planned · ⏸ awaiting a decision

## Phases at a glance

| Phase | Focus | Status |
|-------|-------|--------|
| 1 | Rebranding, documentation standards, audit | 🔄 in review |
| 2 | Geospatial Intelligence: getting public spatial data into Rhino | ⏳ |
| 3 | Ecological & Hydrological Analysis (the signature area) | ⏳ |
| 4 | Rule-Based Generative Design | ⏳ |
| 5 | Environmental Sensing | ⏳ |
| 6 | Integrated demonstration projects | ⏳ |

No new environmental tools will be developed until Phase 1 has been reviewed
and approved.

---

## Phase 1: Rebranding & repository organization

| Task | Status |
|------|--------|
| Audit every tool, asset, dependency, and the commit history | 🔄 [Documentation/INVENTORY.md](Documentation/INVENTORY.md) |
| Rewrite the root README around the four-pillar framework | 🔄 |
| Establish a visual identity and hero graphic | 🔄 [Documentation/VISUAL_IDENTITY.md](Documentation/VISUAL_IDENTITY.md) |
| Standard tool documentation template and validation levels | 🔄 [Documentation/TOOL_TEMPLATE.md](Documentation/TOOL_TEMPLATE.md) |
| Correct undocumented plugin dependencies and host versions in existing READMEs | 🔄 |
| Choose and apply an open-source licence | ⏸ see below |
| Physical directory migration to the target structure | ⏸ see below |

### Target structure

```text
computational-design-toolkit/
├── Geospatial/
├── Environmental_Analysis/
│   ├── Terrain/            (proposed addition: slope, rockfall)
│   ├── Hydrology/
│   ├── Ecology/
│   └── Microclimate/
├── Rule_Based_Generation/
├── Environmental_Sensing/
├── Utilities/
│   ├── Geometry/
│   ├── Modeling/
│   ├── Interoperability/
│   └── Illustrator/
├── Examples/
├── Documentation/
├── README.md
├── ROADMAP.md
└── LICENSE
```

This is a target, not a requirement to create empty folders. A folder is
created when its first tool arrives. The mapping from current paths is in
[INVENTORY.md](Documentation/INVENTORY.md#proposed-directory-migration-not-executed).

### Decisions requiring owner approval

1. **Licence.** Recommended: **MIT** for code and Grasshopper/Houdini
   definitions, because it is short, permissive, and widely used in
   computational-design tooling. Use **CC BY 4.0** for documentation and
   diagrams. Exclude project renders from both licences (all rights reserved)
   unless their reuse rights are confirmed. Alternative: Apache-2.0 for code,
   if an explicit patent grant matters to future contributors.
2. **Directory migration.** Move existing tools into the target structure with
   `git mv`, leaving a stub README at each old path for one release.
3. **Legacy entries.** Decide, entry by entry, which legacy definitions are
   migrated, updated, or retired (see INVENTORY.md, *Provenance* and
   *Dependencies*).
4. **Render images.** Replace the full-resolution renders (about 25 MB in
   total) with web-sized copies, or move them to Git LFS.
5. **First release.** Tag `v0.1.0` when Phase 1 is merged.

---

## Phase 2: Geospatial Intelligence

General-purpose tools that bring public geospatial data into Rhino and
Grasshopper, using established formats and documented coordinate reference
systems.

| Module | Description | Priority |
|--------|-------------|----------|
| GeoJSON Converter | Import and export geospatial vector geometry | P0 |
| DEM Importer | Convert elevation rasters (for example GeoTIFF) into terrain meshes | P0 |
| Coordinate Transformation | Convert between geographic and projected CRSs | P0 |
| OpenStreetMap Importer | Buildings, roads, waterways, landscape features | P1 |
| Land Cover Importer | Import and visualize public land-cover datasets | P1 |
| Public GIS Data Connector | Access public municipal and federal datasets | P2 |

The computational core is pure Python and testable without Rhino. Rhino
geometry conversion is a thin adapter layer on top.

## Phase 3: Ecological & Hydrological Analysis

The signature technical area. It builds on the existing slope, rainwater flow,
erosion, and rockfall tools.

| Module | Description | Priority |
|--------|-------------|----------|
| Terrain Analysis | Slope, aspect, elevation, terrain classification | P0 |
| Flow Accumulation | Terrain-driven drainage concentration (documented open method, such as D8) | P0 |
| Watershed Delineation | Contributing drainage areas | P0 |
| Inundation Mapping | Inundation depth under specified water-level scenarios | P1 |
| Planting Suitability | Environmental suitability from configurable criteria | P1 |
| Habitat Connectivity | Least-cost paths and connectivity analysis | P2 |
| Microclimate Analysis | Solar exposure, canopy shading, thermal conditions | P2 |
| Stormwater Retention | Preliminary retention and green-infrastructure sizing | P2 |

Every module documents its scientific assumptions, numerical limits, model
resolution, and appropriate use. These are simplified models for early design
exploration. They do not replace professionally validated hydrological or
engineering simulation.

## Phase 4: Rule-Based Generative Design

Tools that show how explicit environmental criteria and spatial constraints
generate design alternatives. The emphasis is on transparent, reproducible
processes rather than isolated forms.

- Suitability-driven planting generation
- Constraint-based pedestrian path generation
- Terrain-responsive spatial subdivision
- Multi-criteria spatial optimization
- Rule-based landscape configuration

Rules, constraints, thresholds, and objectives are exposed as configurable
inputs. Where it makes sense, a module generates several alternatives and
reports comparative performance metrics.

## Phase 5: Environmental Sensing

Lightweight workflows that connect time-series environmental data to spatial
models, using synthetic or appropriately licensed public data.

- Sensor CSV importer
- Time-series visualization
- Spatial interpolation of sensor measurements
- Soil moisture and temperature mapping
- Environmental data playback in Rhino
- Configurable threshold visualization

## Phase 6: Integrated demonstration projects

End-to-end case studies on public or synthetic site data. Flagship:
**Environmental Site Intelligence**.

```text
Public geospatial data → Terrain reconstruction → Hydrological analysis
  → Environmental suitability mapping → Rule-based spatial generation
  → Comparative performance evaluation
```

Each case study ships with its sample data, a reproducible workflow, source
code, visual outputs, documented assumptions, validation results, and known
limitations.

---

## Technical principles

- Modular, reusable code. Python is preferred for new algorithms.
- Keep computation separate from host adapters: a host-independent Python core,
  with thin Grasshopper, Rhino, or Houdini adapters on top.
- Minimal dependencies. Each one is documented with its version and licence.
- Document units, coordinate systems, input requirements, and outputs.
- Write automated tests for numerical algorithms. Validate against reference
  datasets or controlled synthetic cases with known answers, such as a plane
  of known slope or a cone with known drainage.
- Clearly mark Grasshopper definitions that can only be tested manually in
  Rhino.
- Never publish fabricated execution results, screenshots, benchmarks, or
  usage statistics.

## Maintenance

- **Cadence:** one substantial, tested module per month in preference to
  frequent small additions.
- **Versioning:** Semantic Versioning for the repository. Each tool also
  carries its own version in its README.
- **Release notes:** a `CHANGELOG.md` entry with every tagged release.
- **After Phase 1 approval:** issue templates (bug report, tool proposal),
  contribution guidelines, and CI that runs the Python tests.
- **Review:** each quarter, look at issues, feedback, related open-source
  projects, and opportunities for technical improvement.

## Scope, data, and attribution

- This is an independently developed personal project. New work excludes
  employer-owned or client-confidential code, data, imagery, and
  documentation, and proprietary or client-specific workflows. Legacy entries
  are reviewed against the same standard, and anything of uncertain ownership
  or licensing is flagged for review rather than published.
- Demonstrations use public, appropriately licensed, or synthetic data.
- External libraries, algorithms, plugins, and datasets are credited where
  they are used.
- Commit history is preserved. New work is committed when it is done, and is
  never backdated or presented as historical work.
