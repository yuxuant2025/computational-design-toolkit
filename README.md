# Computational Design Toolkit

**Computational Methods for Environmental Intelligence & Spatial Design**

![Framework diagram: Geospatial Intelligence feeds Environmental Analysis, which informs Natural Geometry Generation, with Environmental Sensing feeding time-series data back into analysis](.github/assets/hero_framework.svg)

<sub>*Conceptual diagram, not software output. Filled markers are tools in this
repository today; hollow markers are in development.*</sub>

A toolkit for reading a landscape's spatial and environmental conditions and
generating natural geometry (terrain, rock, vegetation, and water) from
explicit, reproducible rules. It is built on Rhino +
Grasshopper, Python, and Houdini, and developed by **Yuxuan Tu**.

The toolkit grew out of scripts written for architecture and landscape
projects. It is organized around four methods, each answering one question
about a site:

| | Method | Question |
|---|--------|----------|
| **01** | **Geospatial Intelligence** | What is the spatial context? |
| **02** | **Environmental Analysis** | What are the environmental conditions? |
| **03** | **Natural Geometry Generation** | How can natural form be generated from rules? |
| **04** | **Environmental Sensing** | How do conditions change over time? |

Supporting utilities (parametric geometry, modeling aids, Rhino ↔ Revit
interoperability, and Illustrator automation) cover the day-to-day modeling
and production work around these methods.

## Repository structure

```text
computational-design-toolkit/
├── Geospatial/             site_anchor, gis_import, gis_export, attribute_map
├── Environmental_Analysis/
│   ├── Terrain/            slope, rockfall
│   └── Hydrology/          rainwater_flow, erosion
└── Utilities/
    ├── Geometry/           Lofting Lattice With Grid, Circle Packing
    ├── Modeling/           contour, tween, ramp, perforation, diagrid, fillet
    ├── Interoperability/   block_to_family, elefront_bake_attributes
    └── Illustrator/        stroke-to-fill
```

New sections (`Natural_Geometry/`, `Environmental_Sensing/`) will be added
as their first tools are published.

## Geospatial Intelligence

Tools that move real-world spatial data into the design model and back out.
A **site anchor** saved in the Rhino file records how model space relates to
State Plane, so CAD drawings in State Plane, GIS layers in any supported
coordinate system, and the Rhino model all line up without manual moves.

| Tool | What it does | Host · dependencies |
|------|--------------|---------------------|
| [site_anchor](Geospatial/site_anchor) | Links model space to a State Plane zone (base point, north rotation, units) and moves geometry between them; can calibrate from matching points. | Rhino 8 + Grasshopper · none |
| [gis_import](Geospatial/gis_import) | GeoJSON, ArcGIS JSON and Shapefiles into model space, with every attribute kept on its object. | Rhino 8 + Grasshopper · none |
| [gis_export](Geospatial/gis_export) | Model geometry and attributes to GeoJSON in real-world coordinates, for ArcGIS, QGIS and web maps. | Rhino 8 + Grasshopper · none |
| [attribute_map](Geospatial/attribute_map) | Colours, extrudes and labels objects by any attribute (categories, natural breaks, quantile, equal interval), with a legend. | Rhino 8 + Grasshopper · none |

The coordinate maths is a pure-Python library (`Geospatial/geobridge`)
covering all 903 NAD83 State Plane zones and UTM, tested against PROJ to
better than a millimetre. See the [Geospatial README](Geospatial) for the
details, limitations and synthetic example data.

## Environmental Analysis

| Tool | What it does | Host · dependencies |
|------|--------------|---------------------|
| [slope](Environmental_Analysis/Terrain/slope) | Grade across a terrain mesh from face normals; flags buildable and unbuildable zones. | Grasshopper · native only |
| [rockfall](Environmental_Analysis/Terrain/rockfall) | Kangaroo physics drop onto terrain under gravity, to visualize where loose material travels on steep sites. | Grasshopper · Kangaroo 2 |
| [rainwater_flow](Environmental_Analysis/Hydrology/rainwater_flow) | Traces surface-runoff paths across terrain from seeded start points. | Grasshopper · SonicFlow plugin |
| [erosion](Environmental_Analysis/Hydrology/erosion) | Hydraulic erosion and flow-field visualization on a procedural heightfield. | Houdini 21 · stock heightfield SOPs |

These are simplified models for early-stage design exploration. They are not
substitutes for professionally validated hydrological, geotechnical, or
engineering analysis.

## Utilities

| Area | Tool | What it does | Host · dependencies |
|------|------|--------------|---------------------|
| Geometry | [Lofting Lattice With Grid](Utilities/Geometry/Lofting_Lattice_With_Grid) | Stacked lofted slabs cut from a surface, plus a 3D beam grid trimmed to a lofted solid. | Grasshopper (Rhino 8) · GhPython 3 |
| Geometry | [Circle Packing](Utilities/Geometry/Circle_Packing) | Non-overlapping circles packed inside a boundary, used as a floor pattern. | Grasshopper · Kangaroo 1 (legacy) |
| Modeling | [contour](Utilities/Modeling/contour) | Evenly spaced section or contour curves through geometry. | Grasshopper · native |
| Modeling | [tween](Utilities/Modeling/tween) | Interpolated in-between curves between two profiles. | Grasshopper · CORE.GH, LunchBox |
| Modeling | [ramp](Utilities/Modeling/ramp) | Straight ramps with landings; helical ramps. | Grasshopper · native |
| Modeling | [perforation](Utilities/Modeling/perforation) | Attractor-driven openings across a panel. | Grasshopper · native |
| Modeling | [diagrid](Utilities/Modeling/diagrid) | Diagonal structural grid over a roof surface. | Grasshopper · BullAnt, LunchBox |
| Modeling | [fillet](Utilities/Modeling/fillet) | Offset a curve and round its corners. | Grasshopper · BullAnt |
| Interoperability | [block_to_family](Utilities/Interoperability/block_to_family) | Rhino block instances to Revit family instances. | Grasshopper (Rhino 8) · Rhino.Inside.Revit |
| Interoperability | [elefront_bake_attributes](Utilities/Interoperability/elefront_bake_attributes) | Bake geometry with key/value attributes for downstream BIM use. | Grasshopper (Rhino 8) · eleFront 5 |
| Illustrator | [stroke-to-fill](Utilities/Illustrator/stroke-to-fill) | Move each path's stroke colour to its fill and clear the stroke. | Illustrator ExtendScript |

## In development

- **Geospatial Intelligence:** DEM-to-terrain mesh, OpenStreetMap import.
- **Environmental Analysis:** aspect and terrain classification, flow
  accumulation, watershed delineation, written as tested Python modules
  with Grasshopper components on top.
- **Natural Geometry Generation:** procedural terrain and landforms, rocks
  and boulders, vegetation scattering, and streams, ponds, and shorelines.

## Requirements

| Host | Used by |
|------|---------|
| Rhino 8 + Grasshopper | All Grasshopper tools. The Geospatial tools, Lofting Lattice With Grid, block_to_family, and elefront_bake_attributes require Rhino 8 (Python 3). |
| Grasshopper plugins | Listed per tool above and in each tool's README. Install from [Food4Rhino](https://www.food4rhino.com/) or the Rhino Package Manager. |
| SideFX Houdini 21 | erosion |
| Autodesk Revit + Rhino.Inside.Revit | block_to_family |
| Adobe Illustrator | stroke-to-fill |

## License

Code and Grasshopper/Houdini definitions are released under the
[MIT License](LICENSE). Project renders and screenshots in `images/` folders
are not covered by this license; all rights reserved.
