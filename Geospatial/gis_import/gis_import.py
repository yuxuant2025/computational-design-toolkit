#! python3
"""GIS Import for Rhino 8: bring GeoJSON, ArcGIS JSON or Shapefile data into model space.

Run from Rhino 8: ScriptEditor > open this file > Run (or `_-ScriptEditor _Run "<path>"`).

* Reads .geojson, .json (GeoJSON or ArcGIS/ESRI JSON) and .shp (+ .dbf, .prj).
* Places the data through the document's site anchor (see site_anchor.py). If the
  document has none yet, offers to create one at the centre of the data.
* Keeps every attribute on its object as user text, and can sort objects into
  sublayers by any field.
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

import rhinoscriptsyntax as rs  # noqa: E402
import scriptcontext as sc  # noqa: E402

import geobridge_rhino as gr  # noqa: E402
from geobridge import convert, crs, readers  # noqa: E402
from geobridge.layer import bounds, fields, iter_parts  # noqa: E402

TITLE = "GIS Import"
FILTER = "GIS files (*.geojson;*.json;*.shp)|*.geojson;*.json;*.shp|All files (*.*)|*.*||"


def _source_epsg(layer):
    if layer.epsg is not None:
        return layer.epsg
    code = rs.GetInteger("The file's coordinate system is unknown. Enter its EPSG code", 4326, 1)
    return code


def _new_anchor(layer, src):
    """Offer a new anchor at the centre of the data."""
    if crs.is_geographic(src):
        b = bounds(layer)
        lon, lat = (b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0
        zones = crs.zones_at(lon, lat)
        if not zones:
            rs.MessageBox("No State Plane zone covers this data. Set an anchor with a UTM code "
                          "using site_anchor.py first.", 0, TITLE)
            return None
        order = {"us_ft": 0, "ft": 1, "m": 2}
        zones.sort(key=lambda z: (order[z.unit], z.epsg))
        labels = ["EPSG:{}  {}".format(z.epsg, z.name) for z in zones]
        pick = rs.ListBox(labels, "No site anchor yet. Choose the State Plane zone for this project",
                          TITLE, labels[0])
        if not pick:
            return None
        epsg = int(pick.split()[0].split(":")[1])
    else:
        epsg = src
    anchor = convert.suggest_anchor(layer, epsg=epsg, model_unit=gr.model_unit(), src_epsg=src,
                                    name=os.path.splitext(os.path.basename(layer.source))[0])
    msg = ("Create a site anchor at the centre of the data?\n\n{}\n\nIf your team already has a "
           "project base point, cancel and enter it with site_anchor.py instead.").format(gr.describe_anchor(anchor))
    if rs.MessageBox(msg, 1, TITLE) != 1:
        return None
    gr.set_anchor(anchor)
    return anchor


def main():
    path = rs.OpenFileName("GIS file to import", FILTER)
    if not path:
        return
    layer = readers.read(path)
    for w in layer.warnings:
        print("Note:", w)
    src = _source_epsg(layer)
    if not src:
        return

    anchor = gr.get_anchor() or _new_anchor(layer, src)
    if anchor is None:
        return
    if anchor.model_unit != gr.model_unit():
        rs.MessageBox("The site anchor was set for {} but the document is in {}. Re-run site_anchor.py "
                      "(LoadFile or Set) in this document.".format(anchor.model_unit, gr.model_unit()), 0, TITLE)
        return
    model = convert.layer_to_model(layer, anchor, src_epsg=src)

    names = fields(layer)
    split_by = None
    if names:
        pick = rs.ListBox(["(one layer)"] + names, "Sort objects into sublayers by", TITLE, "(one layer)")
        if pick is None:
            return
        split_by = None if pick == "(one layer)" else pick
    surfaces = rs.GetString("Polygons as", "Curves", ["Curves", "Surfaces"]) == "Surfaces"

    base = os.path.splitext(os.path.basename(path))[0]
    parent = gr.ensure_layer("GIS::" + gr.safe_layer_name(base))
    tol = gr.tolerance()

    rs.EnableRedraw(False)
    count = 0
    try:
        for f in model.features:
            props = f["properties"]
            target = parent
            if split_by:
                target = gr.ensure_layer(parent + "::" + gr.safe_layer_name(props.get(split_by)))
            ids = []
            for kind, data in iter_parts(f["geometry"]):
                for geom in gr.part_to_geometry(kind, data, surfaces, tol):
                    oid = sc.doc.Objects.Add(geom)
                    if oid:
                        ids.append(oid)
            for oid in ids:
                rs.ObjectLayer(oid, target)
                for k, v in props.items():
                    rs.SetUserText(oid, str(k), "" if v is None else str(v))
                rs.SetUserText(oid, "gis.source", os.path.basename(path))
            if len(ids) > 1:
                g = rs.AddGroup()
                rs.AddObjectsToGroup(ids, g)
            count += len(ids)
    finally:
        rs.EnableRedraw(True)
    rs.ZoomExtents()
    print("Imported {} feature(s) as {} object(s) from {} (EPSG:{}) into layer {}.".format(
        len(model.features), count, os.path.basename(path), src, parent))


if __name__ == "__main__":
    main()
