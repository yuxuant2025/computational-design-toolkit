# Site Anchor

> **Pillar:** Geospatial Intelligence
> **Status:** Validated (core) · Rhino adapter smoke-tested · dialogs and Grasshopper component not yet tested by hand
> **Host:** Rhino 8 + Grasshopper (Python 3), no plugins
> **Version:** 0.1.0 · **Last validated:** 2026-12

Links a Rhino model's local coordinates to a State Plane coordinate system,
then moves geometry between the two in either direction. This lets the CAD
team (working in State Plane) and the Rhino/Revit team (working near the
origin) exchange geometry without lining it up by hand.

## Purpose and application

On most projects the civil and survey drawings are in **State Plane**: real
eastings and northings, often millions of feet from zero. The design model is
in **model space**: a project base point at the origin, often rotated so the
building grid is square to the screen. Every exchange between the two needs
the same move, rotation and unit change, and doing it by hand is slow and easy
to get slightly wrong.

Site Anchor stores that relationship once, inside the Rhino file:

- the **base point**: the State Plane easting, northing and elevation of the
  model origin;
- the **north bearing**: the compass bearing of the model's +Y axis,
  clockwise from grid north (0 = model is not rotated);
- the **units** of the model and of the State Plane zone;
- the **State Plane zone** (EPSG code), so the model can also be placed in
  longitude/latitude.

The same anchor is then used by [gis_import](../gis_import),
[gis_export](../gis_export) and the Grasshopper components, and can be saved
to a small `.json` file and shared with the team.

Not for: legal boundaries, construction staking, or anything that needs
survey-grade accuracy. See *Known limitations*.

## Method

For a model point (x, y, z), base point (E₀, N₀, Z₀), north bearing θ,
unit factor u (model unit → State Plane unit) and grid scale factor k
(default 1):

```text
E = E₀ + k·u·( x·cosθ + y·sinθ)
N = N₀ + k·u·(−x·sinθ + y·cosθ)
Z = Z₀ + u·z
```

The inverse undoes these steps. Both directions are also available as 4×4
matrices, which is how the Rhino script moves geometry: one transform per
move, so curves, surfaces and blocks move exactly, not point by point.

**Calibrate** works the other way round. Given two or more points known in
both systems (for example two property corners picked on the model and on the
survey), it finds the base point and rotation by least squares (a 2D rigid
fit) and reports the misfit at each point. A large misfit usually means a
wrong point pair or a unit mix-up, and the tool says which unit ratio would
explain it (for example, model in metres but State Plane in feet).

**US survey foot vs. international foot.** They differ by 2 parts per million
(about 0.6 ft across 300,000 ft). CAD files store plain numbers and don't
record which foot they mean. So when geometry is moved *to or from CAD*, a
State Plane value in US survey feet is written into a feet document unchanged,
the way CAD software expects. When the location is converted to
longitude/latitude, the correct foot for the zone is used.

## Rhino command script: `site_anchor.py`

Run it from `ScriptEditor` (see the [Geospatial README](../README.md#installation)).
It asks for one option:

| Option | What it does |
|--------|--------------|
| `Set` | Type in the zone's EPSG code, its unit, the base point (E, N, Z) and the north bearing. |
| `Calibrate` | Pick two or more model points and give their State Plane coordinates, typed or picked on CAD geometry already in State Plane. Shows the residuals, then asks whether to save. |
| `ToStatePlane` | Moves (or copies) selected objects from model space to State Plane coordinates, ready for *Export Selected* to CAD. |
| `ToModel` | Moves selected objects from State Plane coordinates (e.g. an imported CAD survey) into model space. |
| `Report` | Gives the State Plane coordinates and longitude/latitude of a picked point. |
| `Show` | Prints the current anchor. |
| `SaveFile` / `LoadFile` | Saves the anchor to, or loads it from, a `.json` file. |
| `Clear` | Removes the anchor from the document. |

The anchor is saved in the Rhino file (*Document User Text*, key
`geobridge.anchor`), so it travels with the model.

## Grasshopper component: `site_anchor_gh.py`

Paste into a *Python 3 Script* component and add these parameters.

| Input | Type | Description |
|-------|------|-------------|
| `geometry` | Geometry, list | Geometry to move. |
| `to_state_plane` | bool | True: model → State Plane. False: State Plane → model. |
| `anchor_json` | text, optional | An anchor, e.g. read from a `.json` file. Empty: the anchor saved in the Rhino document. |
| `geospatial_folder` | text, optional | The `Geospatial` folder, if the `.gh` file is saved elsewhere. |

| Output | Description |
|--------|-------------|
| `moved` | Moved copies of the geometry. |
| `anchor` | The anchor used, as JSON, for the other components. |
| `info` | A readable description of the anchor. |

## Python use (outside Rhino)

```python
from geobridge.anchor import SiteAnchor

anchor = SiteAnchor(base_e=7600700.0, base_n=713600.0, base_z=150.0,
                    north_bearing_deg=12.0, model_unit="ft", crs_unit="ft", epsg=2269)
anchor.to_crs(100, 50, 10)          # -> (E, N, Z) in State Plane
anchor.to_model(7600808.21, 713628.12, 160)

fit = SiteAnchor.fit(model_points, state_plane_points, model_unit="ft", crs_unit="us_ft")
fit.anchor, fit.rms, fit.residuals, fit.warnings
```

## Example data

[`../examples/synthetic_site_anchor.json`](../examples/synthetic_site_anchor.json):
a synthetic anchor in Oregon North (EPSG:2269, international feet), base
point rounded to 100 ft, rotated 12°. Load it with `LoadFile` and import any
of the example files with [gis_import](../gis_import).

## Known limitations

- **Not survey grade.** WGS 84 and the NAD83 realisations are treated as the
  same datum (about 1–2 m apart). The State Plane ↔ model move itself is
  exact; the longitude/latitude conversion carries this datum approximation.
- **Grid vs. ground.** The default grid scale factor is 1. Projects that use
  "ground" coordinates (State Plane scaled by a combined factor) can set
  `grid_scale` in the anchor file. The Rhino dialog does not ask for it.
- Three Alaska zone 1 codes (Hotine Oblique Mercator) are not supported.
- Geometry moved to State Plane sits millions of units from the origin, where
  Rhino's display and modelling precision drop. Move a copy, export it, and
  undo, rather than modelling out there.
- `Calibrate` in Rhino fits rotation and offset only (no scale); the Python
  `SiteAnchor.fit(..., fit_scale=True)` can also solve a scale. Points that
  disagree by more than a small residual should be checked, not averaged away.

## Validation status

| Check | Method | Result | Date |
|-------|--------|--------|------|
| Model ↔ State Plane round trip, rotation, units, matrices | automated, `tests/test_anchor.py`, `tests/test_units.py` | pass | 2026-12 |
| Calibration recovers a known anchor; residuals; unit-mismatch warnings | automated, `tests/test_anchor.py` | pass | 2026-12 |
| State Plane ↔ lon/lat vs. PROJ, all 903 zones | automated, `tests/test_crs.py` | worst error 0.0000002 m | 2026-12 |
| Anchor stored in and read from a Rhino document; `ToStatePlane` and `ToModel` transforms | `tools/rhino_smoke_test.py` in Rhino 8.29 | pass | 2026-12 |
| Interactive dialogs (`Set`, `Calibrate`, picking) | manual | not yet run | — |
| Grasshopper component | manual | not yet run | — |

## Changelog

- `0.1.0` (2026-12): first version.

## Attribution

- Zone parameters: [EPSG Geodetic Parameter Dataset](https://epsg.org)
  (IOGP), via [PROJ](https://proj.org).
- Projection formulas: IOGP Guidance Note 7-2.
