#! python3
"""GIS Export for Rhino 8: send model geometry to GIS as GeoJSON in real-world coordinates.

Run from Rhino 8: ScriptEditor > open this file > Run (or `_-ScriptEditor _Run "<path>"`).

* Points, curves, closed planar curves (as polygons), hatches, surfaces and
  polysurface faces are exported. Curves are approximated within the model
  tolerance.
* Each object's user text becomes its attributes, plus its layer and name.
* Output is either standard GeoJSON in longitude/latitude (EPSG:4326, read by
  ArcGIS, QGIS and web maps) or GeoJSON in the anchor's State Plane zone.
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

import geobridge_rhino as gr  # noqa: E402
from geobridge import convert, writers  # noqa: E402
from geobridge.layer import Layer, feature  # noqa: E402

TITLE = "GIS Export"


def main():
    anchor = gr.get_anchor()
    if anchor is None:
        rs.MessageBox("This document has no site anchor. Set one with site_anchor.py first.", 0, TITLE)
        return
    if anchor.epsg is None:
        rs.MessageBox("The site anchor has no EPSG code, so the location cannot be written. "
                      "Add the State Plane zone's EPSG code with site_anchor.py (Set).", 0, TITLE)
        return
    if anchor.model_unit != gr.model_unit():
        rs.MessageBox("The site anchor was set for {} but the document is in {}.".format(
            anchor.model_unit, gr.model_unit()), 0, TITLE)
        return

    ids = rs.GetObjects("Select objects to export", preselect=True)
    if not ids:
        return
    options = ["Longitude/latitude (EPSG:4326), standard GeoJSON",
               "State Plane (EPSG:{})".format(anchor.epsg)]
    target = rs.ListBox(options, "Coordinate system of the exported file", TITLE, options[0])
    if not target:
        return
    dst = 4326 if target == options[0] else anchor.epsg

    tol = gr.tolerance()
    feats, skipped = [], 0
    for oid in ids:
        geom = gr.geometry_to_geojson(rs.coercegeometry(oid), tol)
        if geom is None:
            skipped += 1
            continue
        props = gr.user_text(oid)
        props.setdefault("layer", rs.ObjectLayer(oid))
        name = rs.ObjectName(oid)
        if name:
            props.setdefault("name", name)
        feats.append(feature(geom, props))
    if not feats:
        rs.MessageBox("None of the selected objects can be exported.", 0, TITLE)
        return

    out = convert.model_to_layer(Layer(feats), anchor, dst_epsg=dst)
    path = rs.SaveFileName("Save GeoJSON", "GeoJSON (*.geojson)|*.geojson||", None, "export.geojson")
    if not path:
        return
    writers.write_geojson(out, path)
    print("Wrote {} feature(s) to {} (EPSG:{}).{}".format(
        len(feats), os.path.basename(path), dst,
        " Skipped {} unsupported object(s).".format(skipped) if skipped else ""))


if __name__ == "__main__":
    main()
