# GIS Import

> **Pillar:** Geospatial Intelligence
> **Status:** Validated (readers and placement) · Rhino adapter smoke-tested · dialogs and Grasshopper component not yet tested by hand
> **Host:** Rhino 8 + Grasshopper (Python 3), no plugins
> **Version:** 0.1.0 · **Last validated:** 2026-12

Brings GIS data (GeoJSON, ArcGIS JSON or Shapefile) into a Rhino model at
the right place, scale and rotation, and keeps every attribute on its object
so it can be read, sorted and mapped while designing.

## Purpose and application

GIS layers (flood zones, soils, streams, contours, survey points, land cover)
usually come from ArcGIS, QGIS or a public data portal, in longitude/latitude
or a projected coordinate system. Rhino has no built-in way to read most of
them, and the usual workarounds (going through CAD, or plugins that import at
raw coordinates) lose the attributes or put the data millions of feet from
the model.

GIS Import reads the file, converts it through the document's
[site anchor](../site_anchor), and places it in model space. Data from
different files and coordinate systems lands in the same place as the CAD
survey and the design model.

## Method

1. **Read** the file with `geobridge.readers` (pure Python, no GDAL):
   - `.geojson` / `.json`: GeoJSON, or ArcGIS (Esri) JSON as exported from
     ArcGIS feature services and *Features To JSON*. The format is detected
     from the content.
   - `.shp` with its `.dbf`, `.prj` and optional `.cpg`: points, multipoints,
     lines and polygons, with or without Z. Text fields are decoded with the
     `.cpg` code page (UTF-8 if absent); number, date and yes/no fields are
     typed.
2. **Identify the coordinate system.** GeoJSON follows RFC 7946 (no `crs`
   member = longitude/latitude). ArcGIS JSON carries a `wkid`. For Shapefiles,
   the `.prj` text is matched against the State Plane and UTM parameter table.
   If none of this works, the script asks for the EPSG code.
3. **Convert** every coordinate: file system → State Plane (through
   longitude/latitude if needed) → model space with the site anchor.
4. **Build Rhino geometry.** Points become points, lines become polylines,
   and polygons become closed polylines or planar surfaces with holes. In
   Shapefiles and ArcGIS JSON, holes are recognised by ring direction
   (outer rings clockwise, holes counter-clockwise).

If the document has no anchor yet, the script offers to create one: it lists
the State Plane zones covering the data (US survey foot zones first) and puts
the base point at the centre of the data, rounded to 100 units. If your team
already has a project base point, enter it with `site_anchor` first instead.

## Rhino command script: `gis_import.py`

Run it from `ScriptEditor` (see the [Geospatial README](../README.md#installation)).

1. Pick the file.
2. If needed, give the EPSG code or confirm a new anchor.
3. Choose whether to sort objects into sublayers by a field (for example by
   flood zone or soil group).
4. Choose *Curves* or *Surfaces* for polygons.

Result:

- Objects go into layer `GIS::<file name>`, with sublayers `GIS::<file name>::<value>`
  if sorted by a field.
- Every attribute is stored as user text on the object (*Properties >
  Attribute User Text*), plus `gis.source` with the file name. Empty values
  are stored as empty text.
- The parts of a multi-part feature are grouped.

## Grasshopper component: `gis_import_gh.py`

| Input | Type | Description |
|-------|------|-------------|
| `path` | text | `.geojson`, `.json` or `.shp` file. |
| `epsg` | integer, optional | EPSG code, when the file does not declare one. |
| `anchor_json` | text, optional | Anchor JSON. Empty: the anchor saved in the Rhino document. |
| `surfaces` | bool, optional | True: polygons as planar surfaces with holes. False: boundary curves. |
| `geospatial_folder` | text, optional | The `Geospatial` folder, if the `.gh` file is saved elsewhere. |

| Output | Description |
|--------|-------------|
| `geometry` | Tree, one branch per feature, in model space. |
| `fields` | Attribute names. |
| `values` | Tree, one branch per feature, values in the order of `fields`. |
| `source` | EPSG code used for the file. |
| `anchor` | Anchor JSON used. |
| `messages` | Notes and warnings from the reader. |

`fields` and `values` connect straight to the [attribute_map](../attribute_map)
and [gis_export](../gis_export) components.

## Python use (outside Rhino)

```python
from geobridge import readers, convert
from geobridge.anchor import SiteAnchor

anchor = SiteAnchor.from_json(open("examples/synthetic_site_anchor.json").read())
layer = readers.read("examples/synthetic_soils_esri.json")   # layer.epsg == 2269
model = convert.layer_to_model(layer, anchor)                # GeoJSON-like features in model units
```

## Example data

All four example files in [`../examples/`](../examples) are synthetic and
are in three coordinate systems: longitude/latitude, Oregon North State Plane
(international feet) and UTM 10N. Load
`synthetic_site_anchor.json` with `site_anchor > LoadFile` in a feet
document, then import each file: they line up around the origin within about
±1,000 ft.

## Known limitations

- **Not survey grade.** WGS 84 and NAD83 are treated as the same datum
  (about 1–2 m apart).
- Elevations from longitude/latitude data are assumed to be in metres, per
  RFC 7946.
- Coordinate systems other than State Plane, UTM and longitude/latitude
  (e.g. Web Mercator, local grids, other countries) must be reprojected in
  GIS first. The script says when it does not recognise one.
- Not read: true curves in ArcGIS JSON (`curvePaths`, `curveRings`),
  Shapefile MultiPatch, M (measure) values, File Geodatabases, GeoPackage
  and KML. Export these as GeoJSON or Shapefile first.
- All features are loaded into memory: fine for site-scale layers
  (thousands of features), slow for county-wide datasets. Clip in GIS first.
- Polygons that are not planar (3D rings) import as curves only.

## Validation status

| Check | Method | Result | Date |
|-------|--------|--------|------|
| GeoJSON, ArcGIS JSON and Shapefile readers: all geometry types, holes, Z, UTF-8 text, typed fields, `.prj` → EPSG for 11 coordinate systems | automated, `tests/test_readers.py` | pass | 2026-12 |
| Placement through the anchor from lon/lat, State Plane and UTM | automated, `tests/test_convert.py` | pass | 2026-12 |
| All four example files placed in a Rhino document; nested layers; surfaces; user text | `tools/rhino_smoke_test.py` in Rhino 8.29 | pass | 2026-12 |
| Interactive dialogs | manual | not yet run | — |
| Grasshopper component | manual | not yet run | — |

## Changelog

- `0.1.0` (2026-12): first version.

## Attribution

- [RFC 7946](https://www.rfc-editor.org/rfc/rfc7946) (GeoJSON), *Esri
  Shapefile Technical Description* (1998), Esri JSON geometry format.
- Coordinate system parameters: [EPSG Geodetic Parameter Dataset](https://epsg.org)
  (IOGP), via [PROJ](https://proj.org).
