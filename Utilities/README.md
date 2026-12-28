# Utilities

Supporting tools for the day-to-day modeling and production work around the
analysis: parametric geometry systems, small reusable modeling aids, Rhino ↔
Revit interoperability, and Adobe Illustrator automation.

| Folder | Contents |
|--------|----------|
| [Geometry](Geometry) | Resolved geometry systems from real projects. Each one includes its source definition, any extracted component code, and renders where available. |
| [Modeling](Modeling) | Small, project-agnostic Grasshopper definitions for everyday modeling tasks. |
| [Interoperability](Interoperability) | Tools that carry geometry and parametric data from Rhino/Grasshopper into Revit/BIM. |
| [Illustrator](Illustrator) | ExtendScript (`.jsx`) automation for Adobe Illustrator. |

## Index

| Area | Tool | What it does | Host · dependencies |
|------|------|--------------|---------------------|
| Geometry | [Lofting Lattice With Grid](Geometry/Lofting_Lattice_With_Grid) | Stacked lofted slabs cut from a surface, plus a 3D beam grid trimmed to a lofted solid. | Grasshopper (Rhino 8) · GhPython 3 |
| Geometry | [Circle Packing](Geometry/Circle_Packing) | Non-overlapping circles packed inside a boundary, used as a floor pattern. | Grasshopper · Kangaroo 1 (legacy) |
| Modeling | [contour](Modeling/contour) | Evenly spaced section or contour curves through geometry. | Grasshopper · native |
| Modeling | [tween](Modeling/tween) | Interpolated in-between curves between two profiles. | Grasshopper · CORE.GH, LunchBox |
| Modeling | [ramp](Modeling/ramp) | Straight ramps with landings; helical ramps. | Grasshopper · native |
| Modeling | [perforation](Modeling/perforation) | Attractor-driven openings across a panel. | Grasshopper · native |
| Modeling | [diagrid](Modeling/diagrid) | Diagonal structural grid over a roof surface. | Grasshopper · BullAnt, LunchBox |
| Modeling | [fillet](Modeling/fillet) | Offset a curve and round its corners. | Grasshopper · BullAnt |
| Interoperability | [block_to_family](Interoperability/block_to_family) | Rhino block instances to Revit family instances. | Grasshopper (Rhino 8) · Rhino.Inside.Revit |
| Interoperability | [elefront_bake_attributes](Interoperability/elefront_bake_attributes) | Bake geometry with key/value attributes for downstream BIM use. | Grasshopper (Rhino 8) · eleFront 5 |
| Illustrator | [stroke-to-fill](Illustrator/stroke-to-fill) | Move each path's stroke colour to its fill and clear the stroke. | Illustrator ExtendScript |
