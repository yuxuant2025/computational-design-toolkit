"""Write a `Layer` to GeoJSON.

* Longitude/latitude (EPSG:4326, or a NAD83 geographic code) is written as
  standard RFC 7946 GeoJSON: no ``crs`` member, polygons wound by the
  right-hand rule (outer rings counter-clockwise, holes clockwise). ArcGIS,
  QGIS, Mapbox and web maps all read this.
* Projected coordinates (State Plane, UTM) are written with the legacy
  ``crs`` member (``urn:ogc:def:crs:EPSG::<code>``) so that QGIS and GDAL
  place them correctly. Some tools ignore that member and assume lon/lat;
  use EPSG:4326 output for those.
"""

import json

from . import crs
from .layer import signed_area


def write_geojson(layer, path=None, precision=None):
    """Serialise `layer` as a GeoJSON FeatureCollection. Writes to `path` if given."""
    geographic = layer.epsg is None or crs.is_geographic(layer.epsg)
    if precision is None:
        precision = 9 if geographic else 4
    doc = {"type": "FeatureCollection"}
    if not geographic:
        doc["crs"] = {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::{}".format(layer.epsg)}}
    doc["features"] = [
        {"type": "Feature",
         "properties": {k: _jsonable(v) for k, v in f["properties"].items()},
         "geometry": _geometry(f["geometry"], precision, geographic)}
        for f in layer.features
    ]
    text = json.dumps(doc, ensure_ascii=False)
    if path:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
    return text


def _jsonable(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _jsonable(x) for k, x in v.items()}
    return str(v)


def _pt(p, precision):
    return [round(float(v), precision) for v in p]


def _ring(ring, precision, ccw):
    pts = [tuple(p) for p in ring]
    if pts and pts[0] != pts[-1]:
        pts.append(pts[0])
    if ccw is not None and (signed_area(pts) > 0) != ccw:
        pts.reverse()
    return [_pt(p, precision) for p in pts]


def _polygon(rings, precision, rhr):
    return [_ring(r, precision, (i == 0) if rhr else None) for i, r in enumerate(rings)]


def _geometry(g, precision, rhr):
    if not g:
        return None
    t, c = g["type"], g.get("coordinates")
    if t == "GeometryCollection":
        return {"type": t, "geometries": [_geometry(x, precision, rhr) for x in g["geometries"]]}
    if t == "Point":
        return {"type": t, "coordinates": _pt(c, precision)}
    if t in ("MultiPoint", "LineString"):
        return {"type": t, "coordinates": [_pt(p, precision) for p in c]}
    if t == "MultiLineString":
        return {"type": t, "coordinates": [[_pt(p, precision) for p in line] for line in c]}
    if t == "Polygon":
        return {"type": t, "coordinates": _polygon(c, precision, rhr)}
    if t == "MultiPolygon":
        return {"type": t, "coordinates": [_polygon(p, precision, rhr) for p in c]}
    raise ValueError("Unsupported geometry type '{}'.".format(t))
