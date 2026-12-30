# GIS Export

> **Pillar:** Geospatial Intelligence
> **Status:** Validated (conversion and writer) · Rhino adapter smoke-tested · dialogs and Grasshopper component not yet tested by hand
> **Host:** Rhino 8 + Grasshopper (Python 3), no plugins
> **Version:** 0.1.0 · **Last validated:** 2026-12

Sends design geometry from a Rhino model back to GIS as GeoJSON in
real-world coordinates, with its attributes, so a proposed footprint, path,
planting area or sample point opens in the right place in ArcGIS, QGIS or a
web map.

## Purpose and application

Design geometry lives in model space, which GIS software cannot place.
Sharing it with a GIS analyst, a client's web map or a planning portal
usually means sending a CAD file and having someone else georeference it.

GIS Export converts the selected objects through the document's
[site anchor](../site_anchor) and writes one GeoJSON file, which ArcGIS Pro
(*JSON To Features*), QGIS (drag and drop) and web maps open directly.

## Method

1. **Rhino geometry → GeoJSON geometry**, in model coordinates:
   - point → Point; point cloud → MultiPoint;
   - open curve → LineString; closed planar curve → Polygon;
   - hatch → Polygon with holes;
   - surface, extrusion, polysurface → one Polygon per face, with holes
     (trims), or a MultiPolygon if there are several faces.

   Curves that are not already polylines are approximated within the
   document's absolute tolerance.
2. **Attributes:** the object's user text, plus its `layer` and `name`.
   Objects brought in with [gis_import](../gis_import) therefore go back out
   with their original attributes.
3. **Coordinates:** model space → State Plane with the anchor, then, if
   chosen, State Plane → longitude/latitude.
4. **Write** the file:
   - *Longitude/latitude* (default): standard RFC 7946 GeoJSON in EPSG:4326,
     9 decimals (about 0.1 mm), polygons wound counter-clockwise, elevations
     in metres. Read by any GIS and web map.
   - *State Plane*: GeoJSON in the anchor's zone, 4 decimals, elevations in
     the zone's unit, with the coordinate system named in a `crs` member
     (`urn:ogc:def:crs:EPSG::<code>`). ArcGIS and QGIS read this; some web
     tools ignore it.

## Rhino command script: `gis_export.py`

Run it from `ScriptEditor` (see the [Geospatial README](../README.md#installation)).
The document needs a site anchor with an EPSG code (set it with
[site_anchor](../site_anchor)).

1. Select the objects.
2. Choose longitude/latitude or State Plane.
3. Choose the file name.

Unsupported objects (meshes, text, blocks, dots) are skipped and counted in
the command line.

## Grasshopper component: `gis_export_gh.py`

| Input | Type | Description |
|-------|------|-------------|
| `geometry` | Geometry, list | Points, curves, hatches, surfaces or breps, in model space. |
| `fields` | text, list, optional | Attribute names. |
| `values` | tree, optional | One branch per geometry item, values in the order of `fields` (the shape [gis_import](../gis_import) outputs). |
| `state_plane` | bool, optional | True: State Plane. False or empty: longitude/latitude. |
| `path` | text, optional | File to write. Empty: only output the text. |
| `write` | bool | Set to True (e.g. with a Button) to write the file. |
| `anchor_json` | text, optional | Anchor JSON. Empty: the anchor saved in the Rhino document. |
| `geospatial_folder` | text, optional | The `Geospatial` folder, if the `.gh` file is saved elsewhere. |

| Output | Description |
|--------|-------------|
| `geojson` | The GeoJSON text. |
| `info` | Summary. |

## Python use (outside Rhino)

```python
from geobridge import convert, writers
from geobridge.anchor import SiteAnchor
from geobridge.layer import Layer, feature

anchor = SiteAnchor.from_json(open("examples/synthetic_site_anchor.json").read())
footprint = feature({"type": "Polygon",
                     "coordinates": [[(0, 0), (120, 0), (120, 80), (0, 80), (0, 0)]]},
                    {"use": "pavilion"})
out = convert.model_to_layer(Layer([footprint]), anchor, dst_epsg=4326)
writers.write_geojson(out, "pavilion.geojson")
```

## Example data

Import any file from [`../examples/`](../examples) with
[gis_import](../gis_import), select it, and export it again. The exported
coordinates match the source file to within the curve tolerance (the
round-trip test below measured 2×10⁻¹⁴ degrees).

## Known limitations

- **Not survey grade.** WGS 84 and NAD83 are treated as the same datum
  (about 1–2 m apart).
- Rhino user text is text, so attribute values exported by the Rhino script
  are text (`"12.5"`, not `12.5`). Convert field types in GIS if needed. The
  Grasshopper component keeps numbers as numbers.
- A closed solid exports **every** face, walls and roof included, as 3D
  polygons. To export a building footprint, export its outline curve or
  bottom face.
- Curves are exported as straight segments within the document tolerance;
  arcs and splines are not kept as true curves.
- Meshes, text, text dots and block instances are not exported.
- Only GeoJSON is written. Convert to Shapefile or a geodatabase in GIS.

## Validation status

| Check | Method | Result | Date |
|-------|--------|--------|------|
| Model → lon/lat and State Plane; GIS → model → GIS round trip; RFC 7946 winding; `crs` member; file reads back identically | automated, `tests/test_convert.py` | pass | 2026-12 |
| Import → export round trip of a curve in Rhino | `tools/rhino_smoke_test.py` in Rhino 8.29 | 2×10⁻¹⁴° error | 2026-12 |
| Surfaces and hatches export as polygons | `tools/rhino_smoke_test.py` in Rhino 8.29 | pass | 2026-12 |
| Exported file opened in ArcGIS Pro and QGIS | manual | not yet run | — |
| Interactive dialogs; Grasshopper component | manual | not yet run | — |

## Changelog

- `0.1.0` (2026-12): first version.

## Attribution

- [RFC 7946](https://www.rfc-editor.org/rfc/rfc7946) (GeoJSON).
- Coordinate system parameters: [EPSG Geodetic Parameter Dataset](https://epsg.org)
  (IOGP), via [PROJ](https://proj.org).
