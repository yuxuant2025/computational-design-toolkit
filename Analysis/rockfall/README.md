# Rockfall Simulation

A Kangaroo physics simulation that drops a rigid body ("rock") onto a terrain /
site surface and lets it roll and bounce under gravity, tracing its path.
Used for rockfall-hazard studies on steep sites, and as a physical
(rather than vector-field) way to visualize the path loose material or water
would take down a slope.

_Component graph (read from the file, not yet run-tested): `Populate 3D` start
points, a Kangaroo `Load` goal along −Z for gravity, and Kangaroo's
`BouncySolver`. This is a physics visualization, not a calibrated
rockfall-hazard model._

## File

| File | What it does |
|------|--------------|
| [`rockfall_simulation.gh`](rockfall_simulation.gh) | Kangaroo-driven rigid-body drop simulation over a terrain surface. |

## Usage

1. Open in Grasshopper (saved with Rhino 8). Kangaroo 2 ships with Rhino 7
   and later.
2. Reference the terrain surface.
3. Set the drop point(s) and rock properties (size, bounce/friction), then run
   the Kangaroo solver.

## Software

- Rhino + Grasshopper (saved with Rhino 8 / Grasshopper 8.29)
- Kangaroo 2 (bundled with Rhino 7 and later)
