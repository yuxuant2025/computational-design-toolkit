"""Regenerate the Shapefile and .prj fixtures in tests/data.

Developer tool only: needs pyshp and pyproj (``pip install pyshp pyproj``).
The toolkit's own readers do not use either library; these fixtures let the
tests check geobridge against files written by independent software.

    python tools/build_test_fixtures.py
"""

import json
import os

import shapefile  # pyshp
from pyproj import CRS

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "tests", "data")


def write_prj(base, epsg):
    with open(base + ".prj", "w") as f:
        f.write(CRS.from_epsg(epsg).to_wkt("WKT1_ESRI"))


def main():
    os.makedirs(DATA, exist_ok=True)

    # Polygons in NY Long Island State Plane (US ft): one with a hole, one multipart.
    base = os.path.join(DATA, "zones_polygon")
    w = shapefile.Writer(base, shapeType=shapefile.POLYGON)
    w.field("ZONE", "C", size=10)
    w.field("AREA_AC", "N", size=12, decimal=3)
    w.field("FLOODWAY", "L")
    w.field("SURVEYED", "D")
    w.field("COUNT", "N", size=6, decimal=0)
    outer = [(1000000, 200000), (1000000, 201000), (1001000, 201000), (1001000, 200000), (1000000, 200000)]  # clockwise
    hole = [(1000200, 200200), (1000400, 200200), (1000400, 200400), (1000200, 200400), (1000200, 200200)]  # counter-clockwise
    w.poly([outer, hole])
    w.record("AE", 21.5, True, "20240315", 7)
    a = [(1002000, 200000), (1002000, 200500), (1002500, 200500), (1002500, 200000), (1002000, 200000)]
    b = [(1003000, 200000), (1003000, 200300), (1003300, 200300), (1003300, 200000), (1003000, 200000)]
    w.poly([a, b])
    w.record("X", 3.25, False, None, None)
    w.close()
    write_prj(base, 2263)

    # 3D polylines (PolyLineZ) in UTM 18N.
    base = os.path.join(DATA, "streams_linez")
    w = shapefile.Writer(base, shapeType=shapefile.POLYLINEZ)
    w.field("NAME", "C", size=20)
    w.linez([[(583000, 4507000, 10.0), (583100, 4507050, 9.5), (583200, 4507150, 9.0)]])
    w.record("Café Brook")  # non-ASCII text, written as UTF-8
    w.close()
    write_prj(base, 32618)

    # Points in geographic WGS 84.
    base = os.path.join(DATA, "samples_point")
    w = shapefile.Writer(base, shapeType=shapefile.POINT)
    w.field("ID", "N", size=4, decimal=0)
    w.field("PH", "F", size=8, decimal=2)
    w.point(-73.9857, 40.7484)
    w.record(1, 6.8)
    w.point(-73.95, 40.70)
    w.record(2, 7.25)
    w.close()
    write_prj(base, 4326)

    # ESRI WKT samples for .prj detection.
    samples = {str(c): CRS.from_epsg(c).to_wkt("WKT1_ESRI")
               for c in (2263, 32118, 2229, 2222, 6539, 26918, 32618, 32760, 4326, 4269, 2766)}
    with open(os.path.join(DATA, "prj_samples.json"), "w") as f:
        json.dump(samples, f, indent=1)
    print("fixtures written to", DATA)


if __name__ == "__main__":
    main()
