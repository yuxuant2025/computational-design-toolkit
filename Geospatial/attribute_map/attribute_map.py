#! python3
"""Attribute Map for Rhino 8: colour, extrude and label objects by any attribute.

Run from Rhino 8: ScriptEditor > open this file > Run (or `_-ScriptEditor _Run "<path>"`).

Works on any objects that carry user text, such as data brought in with
gis_import.py. Pick a field, and the script:

* colours each object by its value (categories, or number classes by equal
  interval, quantile or natural breaks),
* optionally extrudes closed curves and surfaces by a number field,
* optionally places a label with the value on each object,
* draws a legend with counts.
"""

import os
import sys

try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _HERE = os.getcwd()
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import Rhino.Geometry as rg  # noqa: E402
import rhinoscriptsyntax as rs  # noqa: E402
import scriptcontext as sc  # noqa: E402
from System.Drawing import Color  # noqa: E402

import geobridge_rhino as gr  # noqa: E402
from geobridge import attribute_map as am  # noqa: E402
from geobridge.layer import Layer, feature  # noqa: E402
from geobridge.layer import fields as layer_fields  # noqa: E402

TITLE = "Attribute Map"
HIDDEN_KEYS = {"gis.source"}


def _centroid(geom):
    if isinstance(geom, rg.Point):
        return geom.Location
    amp = None
    if isinstance(geom, rg.Curve) and geom.IsClosed:
        amp = rg.AreaMassProperties.Compute(geom)
    elif isinstance(geom, (rg.Brep, rg.Surface, rg.Extrusion, rg.Hatch)):
        amp = rg.AreaMassProperties.Compute(geom)
    if amp:
        return amp.Centroid
    return geom.GetBoundingBox(True).Center


def _extrude(geom, height):
    path = rg.LineCurve(rg.Point3d(0, 0, 0), rg.Point3d(0, 0, height))
    if isinstance(geom, rg.Curve) and geom.IsClosed and geom.IsPlanar():
        ext = rg.Extrusion.Create(geom, height, True)
        return ext.ToBrep() if ext else None
    if isinstance(geom, rg.Surface):
        geom = geom.ToBrep()
    if isinstance(geom, rg.Brep) and geom.Faces.Count == 1:
        face = geom.Faces[0]
        return face.CreateExtrusion(path, True)
    return None


def _flat(x, y, z):
    """World-XY plane at a point, so text lies flat whatever the active view."""
    return rg.Plane(rg.Point3d(x, y, z), rg.Vector3d.ZAxis)


def _legend(st, origin, size, field_name, layer):
    ids = [rs.AddText(field_name, _flat(origin.X, origin.Y + size * 1.8, origin.Z), size * 1.1)]
    for i, entry in enumerate(st.legend):
        y = origin.Y - i * size * 1.6
        x0, z = origin.X, origin.Z
        sq = rs.AddSrfPt([(x0, y, z), (x0 + size, y, z), (x0 + size, y + size, z), (x0, y + size, z)])
        rs.ObjectColor(sq, Color.FromArgb(*entry.color))
        ids.append(sq)
        ids.append(rs.AddText("{}  ({})".format(entry.label, entry.count), _flat(x0 + size * 1.5, y, z), size * 0.8))
    for oid in ids:
        rs.ObjectLayer(oid, layer)
    return ids


def main():
    ids = rs.GetObjects("Select objects to map (objects with attributes, e.g. from GIS Import)", preselect=True)
    if not ids:
        return
    feats = [feature(None, {k: v for k, v in gr.user_text(i).items() if k not in HIDDEN_KEYS}) for i in ids]
    layer = Layer(feats)
    names = layer_fields(layer)
    if not names:
        rs.MessageBox("The selected objects have no attributes (user text).", 0, TITLE)
        return
    field_name = rs.ListBox(names, "Field to map", TITLE, names[0])
    if not field_name:
        return
    method = rs.ListBox(["auto", "categorical", "natural breaks", "quantile", "equal interval"],
                        "Classification", TITLE, "auto")
    if not method:
        return
    method = {"natural breaks": "jenks", "equal interval": "equal"}.get(method, method)
    classes = 5
    ramp = "terrain"
    if method not in ("auto", "categorical"):
        classes = rs.GetInteger("Number of classes", 5, 2, 12) or 5
    preview = am.style(layer, field_name, method=method, classes=classes, parse_text_numbers=True)
    if preview.classification.kind == "numeric":
        ramp = rs.ListBox(sorted(am.RAMPS), "Colour ramp", TITLE, "terrain") or "terrain"
    st = am.style(layer, field_name, method=method, classes=classes, ramp=ramp, parse_text_numbers=True)

    rs.EnableRedraw(False)
    try:
        for oid, rgb in zip(ids, st.colors):
            rs.ObjectColor(oid, Color.FromArgb(*rgb))
        out_layer = gr.ensure_layer("GIS Map::" + gr.safe_layer_name(field_name))

        numeric = any(v is not None for v in st.values)
        if numeric and rs.GetString("Extrude by value?", "No", ["No", "Yes"]) == "Yes":
            scale = rs.GetReal("Height per unit of '{}'".format(field_name), 1.0)
            made = 0
            for oid, value, rgb in zip(ids, st.values, st.colors):
                if value is None or not scale:
                    continue
                brep = _extrude(rs.coercegeometry(oid), value * scale)
                if brep:
                    new = sc.doc.Objects.AddBrep(brep)
                    rs.ObjectLayer(new, out_layer)
                    rs.ObjectColor(new, Color.FromArgb(*rgb))
                    made += 1
            print("Extruded {} object(s).".format(made))

        if rs.GetString("Label objects with their value?", "No", ["No", "Yes"]) == "Yes":
            for oid, f in zip(ids, feats):
                v = f["properties"].get(field_name)
                if v not in (None, ""):
                    dot = rs.AddTextDot(str(v), _centroid(rs.coercegeometry(oid)))
                    rs.ObjectLayer(dot, out_layer)
    finally:
        rs.EnableRedraw(True)

    bbox = rs.BoundingBox(ids)
    diag = bbox[0].DistanceTo(bbox[6]) if bbox else 100.0
    origin = rs.GetPoint("Legend position (Enter to skip)")
    if origin:
        size = rs.GetReal("Legend swatch size", round(diag * 0.02, 3) or 1.0)
        if size:
            _legend(st, origin, size, field_name, gr.ensure_layer("GIS Map::Legend"))
    print("Mapped '{}' on {} object(s): {} ({} classes).".format(
        field_name, len(ids), st.classification.method, len(st.classification.labels)))


if __name__ == "__main__":
    main()
