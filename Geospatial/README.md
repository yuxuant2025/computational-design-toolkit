# Geospatial Intelligence

Tools that bring **real-world spatial data into the design model and send
design geometry back out**, without anyone moving geometry by hand.

The problem they solve: a project team works on several platforms at once.
Civil and survey drawings in CAD sit in **State Plane coordinates** (eastings
and northings in the millions of feet). Rhino and Revit models sit in **model
space**, near the origin, often rotated to the building grid. GIS data
arrives as GeoJSON, ArcGIS JSON or Shapefiles, in longitude/latitude or yet
another coordinate system. Each hand-off means lining files up again, and
small errors (a wrong rotation, international vs. US survey feet) slip
through.

These tools treat that as one problem. A **site anchor** records once, in the
Rhino file, how model space relates to State Plane. Every other tool uses
that anchor, so geometry always lands in the same place, whichever platform
it came from.

![Software output: synthetic soils, flood zones, stream and sensor data from four file formats and three coordinate systems, placed in one model space and coloured by attribute](attribute_map/images/attribute_map_example.svg)

<sub>*Software output: the synthetic example data in this folder, read and
placed by these tools and drawn by
[`tools/render_example_figure.py`](tools/render_example_figure.py). Four
files in three coordinate systems line up in one model space.*</sub>

## Tools

| Tool | What it does | Host |
|------|--------------|------|
| [site_anchor](site_anchor) | Links model space to a State Plane zone (base point, north rotation, units), then moves geometry between the two in either direction. Can calibrate the link from matching points. | Rhino 8 + Grasshopper |
| [gis_import](gis_import) | Reads GeoJSON, ArcGIS JSON and Shapefiles into model space, keeping every attribute on its object. | Rhino 8 + Grasshopper |
| [gis_export](gis_export) | Writes model geometry and its attributes to GeoJSON in real-world coordinates, for ArcGIS, QGIS or web maps. | Rhino 8 + Grasshopper |
| [attribute_map](attribute_map) | Colours, extrudes and labels objects by any attribute, with a legend. | Rhino 8 + Grasshopper |

A typical round trip:

```text
 CAD survey (State Plane) ──┐
 GIS layers (any CRS) ──────┼─► site_anchor ─► gis_import ─► attribute_map ─► design work
                            │        │                                             │
                            │        └──────── ToStatePlane ◄──────────────────────┤
 back to CAD ◄──────────────┘                                                      │
 back to GIS ◄──────────────────────────────── gis_export ◄────────────────────────┘
```

## How it is built

```text
Geospatial/
├── geobridge/            Pure-Python core: no Rhino, no third-party packages
│   ├── anchor.py         Site anchor: model space <-> State Plane, calibration fit
│   ├── crs.py            Coordinate systems: State Plane, UTM, lon/lat
│   ├── projections.py    Lambert Conformal Conic and Transverse Mercator
│   ├── spcs_zones.json   Parameters of 903 State Plane (NAD83) zones
│   ├── readers.py        GeoJSON, ArcGIS JSON, Shapefile (.shp/.dbf/.prj/.cpg)
│   ├── writers.py        GeoJSON
│   ├── convert.py        Whole layers between file coordinates and model space
│   ├── attribute_map.py  Classification (natural breaks, quantile, ...) and colours
│   └── units.py
├── geobridge_rhino.py    Rhino adapter: geometry conversion, anchor storage, layers
├── site_anchor/          Rhino command script + Grasshopper component
├── gis_import/           Rhino command script + Grasshopper component
├── gis_export/           Rhino command script + Grasshopper component
├── attribute_map/        Rhino command script + Grasshopper component
├── examples/             Synthetic example data
├── tests/                Automated tests for geobridge
└── tools/                Scripts that generate the zone table, test data and examples
```

All the coordinate maths lives in `geobridge`, which runs in any Python 3.9+
(including Rhino 8's) and is covered by automated tests. The Rhino and
Grasshopper scripts are thin layers on top: they ask for input, convert
geometry, and call `geobridge`.

## Installation

1. Download or clone this repository. Keep the `Geospatial` folder together:
   the scripts find `geobridge` next to them.
2. Rhino 8 (Windows or Mac). **No plugins and no `pip` packages are needed.**
3. **Rhino command scripts:** run `ScriptEditor`, open a script (for example
   `site_anchor/site_anchor.py`) and press Run. To make it a button or
   alias, use the command `_-ScriptEditor _Run "<full path to the script>"`.
4. **Grasshopper components:** add a *Python 3 Script* component, paste in
   the `*_gh.py` file, and create the inputs and outputs listed at the top of
   that file. If the `.gh` file is saved outside the `Geospatial` folder,
   connect the folder path to the `geospatial_folder` input.

Rhino keeps imported Python modules in memory. After updating these files,
restart Rhino so the new versions load.

## Coordinate systems supported

- **State Plane (SPCS 83):** all 903 NAD83 zones in the EPSG dataset, in
  every realisation (NAD83, HARN, NSRS2007, 2011) and unit (metre, US survey
  foot, international foot). The three Alaska zone 1 codes (EPSG 26931,
  3468 and 6394, which use the Hotine Oblique Mercator projection) are not
  supported, and the tools say so if asked for them.
- **UTM:** NAD83 (EPSG 26901–26923) and WGS 84 (32601–32660, 32701–32760).
- **Longitude/latitude:** WGS 84 (4326), NAD83 (4269) and its realisations.

The datum realisations are treated as the same. Between WGS 84 and NAD83 that
ignores a shift of roughly 1–2 m. That is fine for design and site context,
but **this is not survey-grade software**: for legal boundaries and
construction staking, use the surveyor's coordinates and software.

## Tests

The core is tested against PROJ, the reference library used by GIS software:

| Check | Result |
|-------|--------|
| 1,806 State Plane points (2 per zone) and 429 UTM points, forward and inverse, vs. PROJ | worst error 0.0000002 m forward, 0.000000000001° inverse |
| Site anchor round trips, rotation, units, calibration fit, unit-mismatch warnings | pass |
| Readers: GeoJSON, ArcGIS JSON, Shapefile (points, lines, polygons with holes, Z, UTF-8 text, typed fields, `.prj` → EPSG) | pass |
| Classification: natural-breaks result checked against brute force on 15 random data sets | pass |
| Total | 4,613 tests pass |

Run them with `pytest` from the `Geospatial` folder (`pip install pytest`).
The Rhino side was checked with [`tools/rhino_smoke_test.py`](tools/rhino_smoke_test.py),
which runs the adapter in Rhino 8 against the example data (17 of 17 checks
pass). The scripts' interactive dialogs and the Grasshopper components have
not yet been tested by hand; see each tool's *Validation status*.

The scripts in `tools/` are for development only. They regenerate the zone
table, test data and examples, and need `pyproj` and `pyshp`. The tools
themselves do not.

## Example data

Everything in [`examples/`](examples) is **synthetic**: invented shapes and
values placed in northern Oregon, generated by
[`tools/build_examples.py`](tools/build_examples.py). Field names follow
public conventions (FEMA flood zones, NRCS soil hydrologic groups) so the
files look like what you would download, but no feature represents a real
place.

| File | Format | Coordinate system | Contents |
|------|--------|-------------------|----------|
| `synthetic_floodplain.geojson` | GeoJSON | lon/lat (EPSG:4326) | Flood zones; one polygon has a hole |
| `synthetic_soils_esri.json` | ArcGIS JSON | Oregon North, ft (EPSG:2269) | Soil map units with hydrologic group and conductivity |
| `synthetic_stream.shp` | Shapefile, 3D line | UTM 10N (EPSG:26910) | A stream centreline with elevations |
| `synthetic_soil_moisture.shp` | Shapefile, points | UTM 10N (EPSG:26910) | Eight soil-moisture readings |
| `synthetic_site_anchor.json` | Site anchor | Oregon North, ft (EPSG:2269) | Anchor used for all of the above |

## Attribution

- State Plane and UTM parameters come from the
  [EPSG Geodetic Parameter Dataset](https://epsg.org) (IOGP), extracted with
  [PROJ](https://proj.org) through [pyproj](https://pyproj4.github.io/pyproj/).
- Projection formulas follow IOGP Guidance Note 7-2, *Coordinate Conversions
  and Transformations including Formulas*.
- Natural breaks: Jenks (1967), using the optimal classification of Fisher
  (1958).
- File formats: [RFC 7946](https://www.rfc-editor.org/rfc/rfc7946) (GeoJSON),
  the Esri Shapefile Technical Description (1998), and the Esri JSON geometry
  format.
