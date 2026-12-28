# Analysis

Definitions that **measure and evaluate** a design rather than generate form —
environmental and spatial performance tools. Mostly Grasshopper, with one
Houdini exception.

Where [`Geometry/`](../Geometry) and [`Modeling_Help/`](../Modeling_Help) produce
geometry, the definitions here take geometry as input and return numbers, maps,
or diagrams: how much sun a surface gets, what can be seen from a point, how
steep a site is, and so on. Each result is meant to feed back into a design
decision.

## Index

| Topic | What it does |
|-------|--------------|
| [slope](slope) | Evaluate grade across a terrain surface; flag buildable / unbuildable zones. |
| [rainwater_flow](rainwater_flow) | Trace rainwater flow paths across a terrain surface. |
| [rockfall](rockfall) | Kangaroo physics drop simulation for rockfall-hazard studies on steep sites. |
| [erosion](erosion) | Houdini heightfield simulation of terrain erosion over time. |

## Planned

| Tool | What it measures |
|------|------------------|
| solar exposure | Sun-hours / incident radiation across a surface over a date range. |
| view analysis (isovist) | What is visible from a viewpoint — area, perimeter, openness. |

## Software

- Rhino + Grasshopper: all topics except `erosion` (definitions were saved
  with Rhino 8 / Grasshopper 8.29)
- `rainwater_flow` additionally requires the **SonicFlow** plugin
- `rockfall` uses **Kangaroo 2**, which ships with Rhino 7 and later
- `erosion` requires SideFX Houdini (saved with Houdini 21.0) instead of
  Rhino/Grasshopper

See the [repository inventory](../Documentation/INVENTORY.md) for dependency
and validation status.
