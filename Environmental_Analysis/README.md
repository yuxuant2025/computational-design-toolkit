# Environmental Analysis

Tools that **measure and evaluate** a site rather than generate form. They take
terrain or design geometry as input and return numbers, maps, or diagrams that
feed back into a design decision: how steep the ground is, where water runs,
where loose material travels, how terrain erodes over time.

These are simplified models for early-stage design exploration. They are not
substitutes for professionally validated hydrological, geotechnical, or
engineering analysis.

## Terrain

| Tool | What it does | Host · dependencies |
|------|--------------|---------------------|
| [slope](Terrain/slope) | Grade across a terrain mesh from face normals; flags buildable and unbuildable zones. | Grasshopper · native only |
| [rockfall](Terrain/rockfall) | Kangaroo physics drop onto terrain under gravity, to visualize where loose material travels on steep sites. | Grasshopper · Kangaroo 2 |

## Hydrology

| Tool | What it does | Host · dependencies |
|------|--------------|---------------------|
| [rainwater_flow](Hydrology/rainwater_flow) | Traces surface-runoff paths across terrain from seeded start points. | Grasshopper · SonicFlow plugin |
| [erosion](Hydrology/erosion) | Hydraulic erosion and flow-field visualization on a procedural heightfield. | Houdini 21 · stock heightfield SOPs |

## In development

| Tool | What it measures |
|------|------------------|
| Aspect & terrain classification | Slope direction and terrain classes from elevation data. |
| Flow accumulation & watersheds | Where drainage concentrates and which areas contribute to it. |
| Solar exposure | Sun-hours / incident radiation across a surface over a date range. |

## Software

- Rhino + Grasshopper: all tools except `erosion` (definitions were saved
  with Rhino 8 / Grasshopper 8.29)
- `rainwater_flow` additionally requires the **SonicFlow** plugin
- `rockfall` uses **Kangaroo 2**, which ships with Rhino 7 and later
- `erosion` requires SideFX Houdini (saved with Houdini 21.0) instead of
  Rhino/Grasshopper
