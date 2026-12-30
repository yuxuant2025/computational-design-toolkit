"""Rhino 8 adapter for geobridge: document anchor, units, and geometry conversion.

Everything Rhino-specific lives here so that the `geobridge` core stays pure
Python and testable outside Rhino. Runs in Rhino 8's Python 3 (CPython 3.9).

Document access uses Rhino.RhinoDoc.ActiveDoc rather than scriptcontext.doc,
because inside Grasshopper scriptcontext.doc is the Grasshopper document.
"""

import Rhino
import Rhino.Geometry as rg
import rhinoscriptsyntax as rs

from geobridge.anchor import SiteAnchor

ANCHOR_KEY = "geobridge.anchor"

_RHINO_UNITS = {
    Rhino.UnitSystem.Millimeters: "mm",
    Rhino.UnitSystem.Centimeters: "cm",
    Rhino.UnitSystem.Meters: "m",
    Rhino.UnitSystem.Kilometers: "km",
    Rhino.UnitSystem.Inches: "in",
    Rhino.UnitSystem.Feet: "ft",
}


# -------------------------------------------------------------------- units


def model_unit(doc=None):
    """geobridge unit name for the document's model units."""
    doc = doc or Rhino.RhinoDoc.ActiveDoc
    us = doc.ModelUnitSystem
    if us not in _RHINO_UNITS:
        raise ValueError(
            "Model units '{}' are not supported. Use millimetres, centimetres, metres, "
            "kilometres, inches or feet.".format(us)
        )
    return _RHINO_UNITS[us]


def tolerance(doc=None):
    return (doc or Rhino.RhinoDoc.ActiveDoc).ModelAbsoluteTolerance


# ------------------------------------------------------------------- anchor


def get_anchor(doc=None):
    """The site anchor stored in the document, or None."""
    doc = doc or Rhino.RhinoDoc.ActiveDoc
    text = doc.Strings.GetValue(ANCHOR_KEY)
    if not text:
        return None
    return SiteAnchor.from_json(text)


def set_anchor(anchor, doc=None):
    doc = doc or Rhino.RhinoDoc.ActiveDoc
    doc.Strings.SetString(ANCHOR_KEY, anchor.to_json())


def clear_anchor(doc=None):
    doc = doc or Rhino.RhinoDoc.ActiveDoc
    doc.Strings.Delete(ANCHOR_KEY)


def to_transform(matrix):
    """4x4 row-major list -> Rhino.Geometry.Transform."""
    xf = rg.Transform(1.0)
    for r in range(4):
        for c in range(4):
            xf[r, c] = matrix[r][c]
    return xf


def describe_anchor(anchor):
    lines = [
        "Site anchor{}".format(": " + anchor.name if anchor.name else ""),
        "  Base point (model origin): E {:,.4f}  N {:,.4f}  Z {:,.4f} {}".format(
            anchor.base_e, anchor.base_n, anchor.base_z, anchor.crs_unit),
        "  Model north bearing: {:.6f} deg (clockwise from grid north)".format(anchor.north_bearing_deg),
        "  Units: model {} -> CRS {}".format(anchor.model_unit, anchor.crs_unit),
        "  Coordinate system: {}".format("EPSG:{}".format(anchor.epsg) if anchor.epsg else "not set"),
    ]
    if anchor.grid_scale != 1.0:
        lines.append("  Grid scale factor: {:.8f}".format(anchor.grid_scale))
    return "\n".join(lines)


# --------------------------------------------------- GIS parts -> Rhino geometry


def _pt(p):
    return rg.Point3d(p[0], p[1], p[2] if len(p) > 2 else 0.0)


def part_to_geometry(kind, data, surfaces=False, tol=0.001):
    """Convert one part from `geobridge.layer.iter_parts` to a list of Rhino geometry."""
    if kind == "point":
        return [rg.Point(_pt(data))]
    if kind == "line":
        return [rg.PolylineCurve([_pt(p) for p in data])]
    curves = []
    for ring in data:
        pts = [_pt(p) for p in ring]
        if pts[0].DistanceTo(pts[-1]) > tol:
            pts.append(pts[0])
        curves.append(rg.PolylineCurve(pts))
    if surfaces:
        breps = rg.Brep.CreatePlanarBreps(curves, tol)
        if breps:
            return list(breps)
    return curves


# --------------------------------------------------- Rhino geometry -> GeoJSON


def _xyz(p):
    return (p.X, p.Y, p.Z)


def _ring(curve, tol):
    pl = _polyline(curve, tol)
    pts = [_xyz(p) for p in pl]
    if pts and pts[0] != pts[-1]:
        pts.append(pts[0])
    return pts


def _polyline(curve, tol):
    ok, pl = curve.TryGetPolyline()
    if ok:
        return list(pl)
    approx = curve.ToPolyline(tol, 0.0, 0.0, 0.0)
    ok, pl = approx.TryGetPolyline()
    return list(pl)


def geometry_to_geojson(geom, tol=None):
    """Rhino geometry -> GeoJSON geometry dict in model coordinates, or None."""
    tol = tol or tolerance()
    if isinstance(geom, rg.Point):
        return {"type": "Point", "coordinates": _xyz(geom.Location)}
    if isinstance(geom, rg.PointCloud):
        return {"type": "MultiPoint", "coordinates": [_xyz(p) for p in geom.GetPoints()]}
    if isinstance(geom, rg.Curve):
        if geom.IsClosed and geom.IsPlanar(tol):
            return {"type": "Polygon", "coordinates": [_ring(geom, tol)]}
        return {"type": "LineString", "coordinates": [_xyz(p) for p in _polyline(geom, tol)]}
    if isinstance(geom, rg.Hatch):
        outer = [_ring(c, tol) for c in geom.Get3dCurves(True)]
        inner = [_ring(c, tol) for c in geom.Get3dCurves(False)]
        return {"type": "Polygon", "coordinates": outer[:1] + inner} if outer else None
    if isinstance(geom, rg.Extrusion):
        geom = geom.ToBrep()
    if isinstance(geom, rg.Surface):
        geom = geom.ToBrep()
    if isinstance(geom, rg.Brep):
        polys = []
        for face in geom.Faces:
            outer, holes = None, []
            for loop in face.Loops:
                ring = _ring(loop.To3dCurve(), tol)
                if loop.LoopType == rg.BrepLoopType.Outer:
                    outer = ring
                elif loop.LoopType == rg.BrepLoopType.Inner:
                    holes.append(ring)
            if outer:
                polys.append([outer] + holes)
        if not polys:
            return None
        if len(polys) == 1:
            return {"type": "Polygon", "coordinates": polys[0]}
        return {"type": "MultiPolygon", "coordinates": polys}
    return None


# --------------------------------------------------------------- user text


def user_text(obj_id):
    keys = rs.GetUserText(obj_id) or []
    return {k: rs.GetUserText(obj_id, k) for k in keys}


def safe_layer_name(text):
    if text is None or str(text).strip() == "":
        return "blank"
    bad = '()[]{}:;"\'/\\'
    return "".join("_" if ch in bad else ch for ch in str(text)).strip() or "blank"


def ensure_layer(full_path, doc=None):
    """Create (if needed) a nested layer such as 'GIS::Soils::Hydric' and return its full path."""
    doc = doc or Rhino.RhinoDoc.ActiveDoc
    parent_id = None
    path = []
    for name in [n for n in full_path.split("::") if n]:
        path.append(name)
        current = "::".join(path)
        index = doc.Layers.FindByFullPath(current, -1)
        if index < 0:
            layer = Rhino.DocObjects.Layer()
            layer.Name = name
            if parent_id is not None:
                layer.ParentLayerId = parent_id
            index = doc.Layers.Add(layer)
        parent_id = doc.Layers[index].Id
    return "::".join(path)
