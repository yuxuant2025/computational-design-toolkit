"""Regenerate the synthetic example data in Geospatial/examples.

All example data is SYNTHETIC: invented shapes and values placed on a rural
location in northern Oregon so that the coordinate handling can be exercised.
It does not describe any real flood zone, soil survey, stream or sensor.

GeoJSON and ESRI JSON are written with geobridge itself. The Shapefiles need
pyshp (developer dependency only): ``pip install pyshp``.

    python tools/build_examples.py
"""

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from geobridge import crs, writers  # noqa: E402
from geobridge.anchor import SiteAnchor  # noqa: E402
from geobridge.layer import Layer, feature  # noqa: E402

OUT = os.path.join(ROOT, "examples")
ZONE = 2269                    # NAD83 / Oregon North (ft), international feet
CENTER = (-122.85, 45.60)      # rural area, synthetic data only
CE, CN = crs.get(ZONE).forward(*CENTER)


def sp(dx, dy):
    """State Plane point at an offset (feet) from the site centre."""
    return (CE + dx, CN + dy)


def ring(points):
    pts = [sp(*p) for p in points]
    return pts + [pts[0]]


def to(epsg, pts):
    return [tuple(round(v, 9 if crs.is_geographic(epsg) else 4) for v in p)
            for p in crs.transform(pts, ZONE, epsg)]


def stream_centreline():
    # A meandering stream crossing the site from south-west to north-east.
    return [(x, 120 * math.sin(x / 260.0) + 0.35 * x) for x in range(-900, 901, 60)]


def floodplain():
    """GeoJSON in longitude/latitude: flood hazard zones along the stream."""
    line = stream_centreline()

    def band(width):
        left = [(x, y + width) for x, y in line]
        right = [(x, y - width) for x, y in reversed(line)]
        return left + right

    feats = []
    for zone, width, bfe, subtype in (("X", 420, None, "0.2 PCT ANNUAL CHANCE FLOOD HAZARD"),
                                      ("AE", 240, 182.0, "FLOODWAY FRINGE"),
                                      ("AE", 90, 178.5, "FLOODWAY")):
        outer = ring(band(width))
        rings = [to(4326, outer)]
        if zone == "AE" and width == 240:
            island = ring([(-180, 60), (-60, 40), (-40, 150), (-170, 170)])  # a small island
            rings.append(to(4326, island))
        feats.append(feature({"type": "Polygon", "coordinates": rings},
                             {"FLD_ZONE": zone, "ZONE_SUBTY": subtype, "STATIC_BFE": bfe,
                              "DEPTH_FT": None if bfe is None else round((bfe - 170.0), 1),
                              "SOURCE": "SYNTHETIC"}))
    return Layer(feats, epsg=4326)


def soils_esri_json():
    """ArcGIS-style FeatureSet JSON in State Plane (the format 'Features To JSON' writes)."""
    units_ = [
        ("SyA", "A", "Well drained", 28.0, [(-900, -700), (-900, 100), (-250, 300), (-150, -700)]),
        ("WoB", "B", "Moderately well drained", 9.0, [(-150, -700), (-250, 300), (350, 450), (500, -700)]),
        ("HlC", "C", "Somewhat poorly drained", 3.0, [(500, -700), (350, 450), (900, 600), (900, -700)]),
        ("Mu", "D", "Poorly drained", 0.4, [(-900, 100), (-900, 700), (900, 700), (900, 600),
                                             (350, 450), (-250, 300)]),
    ]
    feats = []
    for i, (sym, hyd, drain, ksat, pts) in enumerate(units_, 1):
        r = ring(pts)
        if sum(r[j][0] * r[j + 1][1] - r[j + 1][0] * r[j][1] for j in range(len(r) - 1)) > 0:
            r.reverse()  # ESRI outer rings are clockwise
        feats.append({"attributes": {"OBJECTID": i, "MUSYM": sym, "HYD_GROUP": hyd,
                                     "DRAINAGE": drain, "KSAT_UM_S": ksat, "SOURCE": "SYNTHETIC"},
                      "geometry": {"rings": [[[round(x, 4), round(y, 4)] for x, y in r]]}})
    return {"displayFieldName": "MUSYM", "geometryType": "esriGeometryPolygon",
            "spatialReference": {"wkid": ZONE, "latestWkid": ZONE},
            "fields": [{"name": n, "type": t} for n, t in (
                ("OBJECTID", "esriFieldTypeOID"), ("MUSYM", "esriFieldTypeString"),
                ("HYD_GROUP", "esriFieldTypeString"), ("DRAINAGE", "esriFieldTypeString"),
                ("KSAT_UM_S", "esriFieldTypeDouble"), ("SOURCE", "esriFieldTypeString"))],
            "features": feats}


def shapefiles():
    import shapefile  # pyshp, developer dependency
    from pyproj import CRS

    utm = 26910  # NAD83 / UTM zone 10N, metres
    prj = CRS.from_epsg(utm).to_wkt("WKT1_ESRI")

    base = os.path.join(OUT, "synthetic_stream")
    w = shapefile.Writer(base, shapeType=shapefile.POLYLINEZ)
    w.field("NAME", "C", size=30)
    w.field("ORDER", "N", size=2, decimal=0)
    w.field("SOURCE", "C", size=12)
    line = stream_centreline()
    xy = to(utm, [sp(x, y) for x, y in line])
    zs = [round(54.0 + 0.004 * (900 - x), 3) for x, _ in line]  # metres, falling downstream
    w.linez([[(x, y, z) for (x, y), z in zip(xy, zs)]])
    w.record("Synthetic Creek", 2, "SYNTHETIC")
    w.close()
    with open(base + ".prj", "w") as f:
        f.write(prj)

    base = os.path.join(OUT, "synthetic_soil_moisture")
    w = shapefile.Writer(base, shapeType=shapefile.POINT)
    w.field("SENSOR", "C", size=8)
    w.field("VWC_PCT", "F", size=6, decimal=1)
    w.field("READ_DATE", "D")
    w.field("SOURCE", "C", size=12)
    samples = [(-700, -500, 14.2), (-300, -100, 22.5), (0, 50, 31.0), (250, 300, 36.8),
               (600, 500, 41.5), (-500, 400, 27.3), (400, -400, 18.9), (750, -100, 24.4)]
    for i, (dx, dy, vwc) in enumerate(samples, 1):
        x, y = to(utm, [sp(dx, dy)])[0]
        w.point(x, y)
        w.record("S{:02d}".format(i), vwc, "20250612", "SYNTHETIC")
    w.close()
    with open(base + ".prj", "w") as f:
        f.write(prj)


def main():
    os.makedirs(OUT, exist_ok=True)
    writers.write_geojson(floodplain(), os.path.join(OUT, "synthetic_floodplain.geojson"))
    with open(os.path.join(OUT, "synthetic_soils_esri.json"), "w") as f:
        json.dump(soils_esri_json(), f, indent=1)
    anchor = SiteAnchor(round(CE / 100) * 100, round(CN / 100) * 100, base_z=150.0,
                        north_bearing_deg=12.0, model_unit="ft", crs_unit="ft", epsg=ZONE,
                        name="Synthetic example site")
    with open(os.path.join(OUT, "synthetic_site_anchor.json"), "w") as f:
        f.write(anchor.to_json())
    shapefiles()
    print("examples written to", OUT)


if __name__ == "__main__":
    main()
