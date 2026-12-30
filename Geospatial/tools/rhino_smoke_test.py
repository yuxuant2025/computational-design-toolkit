#! python3
"""Non-interactive smoke test of the Rhino adapter, run inside Rhino 8.

It uses the synthetic example data in a headless (invisible, in-memory)
document, so it never touches open or saved files. With Rhino 8 running:

    ScriptEditor > open this file > Run
    (or from a terminal: rhinocode script <path-to-this-file>)

Results are printed and written to geobridge_rhino_smoke_test.json in the
system temp folder.
"""

import json
import os
import sys
import tempfile
import traceback

try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _HERE = os.getcwd()
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import Rhino  # noqa: E402
import Rhino.Geometry as rg  # noqa: E402
import rhinoscriptsyntax as rs  # noqa: E402
import scriptcontext as sc  # noqa: E402
from System.Drawing import Color  # noqa: E402

import geobridge_rhino as gr  # noqa: E402
from geobridge import attribute_map as am  # noqa: E402
from geobridge import convert, readers, units  # noqa: E402
from geobridge.anchor import SiteAnchor  # noqa: E402
from geobridge.layer import Layer, feature, iter_parts  # noqa: E402

EXAMPLES = os.path.join(_ROOT, "examples")
results = []


def check(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": str(detail)})
    print("{}  {}  {}".format("PASS" if ok else "FAIL", name, detail))


def run(doc):
    doc.ModelUnitSystem = Rhino.UnitSystem.Feet
    check("model unit read from document", gr.model_unit(doc) == "ft", gr.model_unit(doc))

    with open(os.path.join(EXAMPLES, "synthetic_site_anchor.json")) as f:
        anchor = SiteAnchor.from_json(f.read())
    gr.set_anchor(anchor, doc)
    check("anchor stored in and read back from the document", gr.get_anchor(doc) == anchor)

    # ---- import every example file
    imported = {}
    tol = gr.tolerance(doc)
    for name, surfaces in (("synthetic_floodplain.geojson", False), ("synthetic_soils_esri.json", True),
                           ("synthetic_stream.shp", False), ("synthetic_soil_moisture.shp", False)):
        layer = readers.read(os.path.join(EXAMPLES, name))
        model = convert.layer_to_model(layer, anchor)
        lname = gr.ensure_layer("GIS::" + gr.safe_layer_name(os.path.splitext(name)[0]), doc)
        ids = []
        for f in model.features:
            for kind, data in iter_parts(f["geometry"]):
                for geom in gr.part_to_geometry(kind, data, surfaces, tol):
                    oid = doc.Objects.Add(geom)
                    rs.ObjectLayer(oid, lname)
                    for k, v in f["properties"].items():
                        rs.SetUserText(oid, k, "" if v is None else str(v))
                    ids.append(oid)
        imported[name] = (layer, ids)
        bb = rs.BoundingBox(ids)
        inside = bb and all(abs(p.X) < 1500 and abs(p.Y) < 1500 for p in bb)
        check("import {} ({} objects) lands near the model origin".format(name, len(ids)), ids and inside,
              "bbox x {:.0f}..{:.0f}".format(bb[0].X, bb[6].X) if bb else "no objects")

    check("nested layers created", doc.Layers.FindByFullPath("GIS::synthetic_soils_esri", -1) >= 0)
    soil_ids = imported["synthetic_soils_esri.json"][1]
    check("soil polygons became surfaces", all(isinstance(rs.coercegeometry(i), rg.Brep) for i in soil_ids))
    check("attributes kept as user text", rs.GetUserText(soil_ids[0], "MUSYM") == "SyA",
          rs.GetUserText(soil_ids[0], "MUSYM"))

    # ---- export round trip: floodplain curves back to lon/lat
    flood_layer, flood_ids = imported["synthetic_floodplain.geojson"]
    gj = gr.geometry_to_geojson(rs.coercegeometry(flood_ids[0]), tol)
    out = convert.model_to_layer(Layer([feature(gj, {})]), anchor, dst_epsg=4326)
    a = flood_layer.features[0]["geometry"]["coordinates"][0]
    b = out.features[0]["geometry"]["coordinates"][0]
    err = max(max(abs(p[0] - q[0]), abs(p[1] - q[1])) for p, q in zip(a, b))
    check("curve export returns to the original lon/lat", err < 1e-7, "max error {:.2e} deg".format(err))

    gj = gr.geometry_to_geojson(rs.coercegeometry(soil_ids[0]), tol)
    check("surface export gives a polygon", gj and gj["type"] == "Polygon" and len(gj["coordinates"][0]) >= 4,
          gj and gj["type"])

    crv = rs.coercegeometry(flood_ids[0])
    hatches = rg.Hatch.Create(crv, 0, 0.0, 1.0, tol)
    gj = gr.geometry_to_geojson(hatches[0], tol) if hatches else None
    check("hatch export gives a polygon", gj and gj["type"] == "Polygon", gj and gj["type"])

    # ---- site anchor: model -> State Plane -> model
    probe = rs.AddPoint((100.0, 50.0, 10.0))
    m = anchor.to_crs_matrix()
    f = units.cad_factor(anchor.crs_unit, gr.model_unit(doc))
    m = [[v * f for v in row] for row in m[:3]] + [m[3]]
    rs.TransformObject(probe, gr.to_transform(m))
    p = rs.PointCoordinates(probe)
    e, n, z = anchor.to_crs(100.0, 50.0, 10.0)
    check("ToStatePlane puts the point at its State Plane coordinates",
          abs(p.X - e) < 1e-6 and abs(p.Y - n) < 1e-6 and abs(p.Z - z) < 1e-6,
          "E {:.4f} N {:.4f}".format(p.X, p.Y))
    m = anchor.to_model_matrix()
    f = units.cad_factor(gr.model_unit(doc), anchor.crs_unit)
    m = [[row[0] * f, row[1] * f, row[2] * f, row[3]] for row in m[:3]] + [m[3]]
    rs.TransformObject(probe, gr.to_transform(m))
    p = rs.PointCoordinates(probe)
    check("ToModel brings it back", abs(p.X - 100) < 1e-6 and abs(p.Y - 50) < 1e-6 and abs(p.Z - 10) < 1e-6,
          "{:.6f}, {:.6f}, {:.6f}".format(p.X, p.Y, p.Z))

    # ---- attribute map on the soil surfaces
    feats = [feature(None, gr.user_text(i)) for i in soil_ids]
    st = am.style(Layer(feats), "KSAT_UM_S", method="jenks", classes=3, ramp="water", parse_text_numbers=True)
    for oid, rgb in zip(soil_ids, st.colors):
        rs.ObjectColor(oid, Color.FromArgb(*rgb))
    c = rs.ObjectColor(soil_ids[0])
    check("attribute colours applied", (c.R, c.G, c.B) == tuple(st.colors[0]), (c.R, c.G, c.B))
    sq = rs.AddSrfPt([(0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0)])
    txt = rs.AddText("legend", rg.Plane(rg.Point3d(12, 0, 0), rg.Vector3d.ZAxis), 5)
    check("legend swatch and text can be drawn", sq is not None and txt is not None)
    ext = rg.Extrusion.Create(rs.coercegeometry(flood_ids[0]), 20.0, True)
    check("closed curves extrude for value heights", ext is not None)



_previous = sc.doc
_doc = Rhino.RhinoDoc.CreateHeadless(None)
sc.doc = _doc  # rhinoscriptsyntax works on scriptcontext.doc
try:
    run(_doc)
except Exception:
    check("smoke test ran without errors", False, traceback.format_exc())
finally:
    sc.doc = _previous
    _doc.Dispose()
out_path = os.path.join(tempfile.gettempdir(), "geobridge_rhino_smoke_test.json")
with open(out_path, "w") as fh:
    json.dump({"rhino": str(Rhino.RhinoApp.Version), "results": results}, fh, indent=1)
print("{} of {} checks passed. Results: {}".format(sum(r["ok"] for r in results), len(results), out_path))
