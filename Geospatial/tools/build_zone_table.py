"""Regenerate geobridge/spcs_zones.json and tests/data/spcs_reference.json.

Developer tool only: it needs pyproj (``pip install pyproj``), which the
toolkit itself does not. Zone parameters are read from the EPSG Geodetic
Parameter Dataset bundled with PROJ; reference points are projected with PROJ
so that geobridge's own projection code can be checked against it.

    python tools/build_zone_table.py
"""

import json
import os

from pyproj import CRS, Transformer
from pyproj.database import query_crs_info
from pyproj.enums import PJType

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

PARAM_KEYS = {
    "Latitude of false origin": "lat0",
    "Longitude of false origin": "lon0",
    "Latitude of 1st standard parallel": "lat1",
    "Latitude of 2nd standard parallel": "lat2",
    "Easting at false origin": "fe",
    "Northing at false origin": "fn",
    "Latitude of natural origin": "lat0",
    "Longitude of natural origin": "lon0",
    "Scale factor at natural origin": "k0",
    "False easting": "fe",
    "False northing": "fn",
}
METHODS = {
    "Lambert Conic Conformal (2SP)": "lcc",
    "Transverse Mercator": "tm",
}
UNITS = {"metre": "m", "US survey foot": "us_ft", "foot": "ft"}


def zone_record(code):
    crs = CRS.from_epsg(code)
    op = crs.coordinate_operation
    method = METHODS.get(op.method_name)
    if method is None:
        return None, op.method_name
    rec = {"epsg": int(code), "name": crs.name, "method": method,
           "unit": UNITS[crs.axis_info[0].unit_name], "datum": crs.datum.name}
    for p in op.params:
        key = PARAM_KEYS[p.name]
        if key in ("fe", "fn"):
            rec[key] = p.value * p.unit_conversion_factor  # metres
        elif key == "k0":
            rec[key] = p.value
        else:
            rec[key] = p.value  # degrees
    ell = crs.ellipsoid
    rec["a"] = ell.semi_major_metre
    rec["inv_f"] = ell.inverse_flattening
    aou = crs.area_of_use
    rec["bounds"] = [aou.west, aou.south, aou.east, aou.north]
    return rec, None


def main():
    infos = query_crs_info(auth_name="EPSG", pj_types=PJType.PROJECTED_CRS)
    zones, skipped = [], []
    for info in infos:
        if info.deprecated or "NAD83" not in info.name:
            continue
        crs = CRS.from_epsg(int(info.code))
        op = crs.coordinate_operation
        if op is None or "SPCS" not in op.name:
            continue
        rec, why = zone_record(info.code)
        if rec is None:
            skipped.append((int(info.code), info.name, why))
        else:
            zones.append(rec)
    zones.sort(key=lambda r: r["epsg"])

    out = {
        "source": "EPSG Geodetic Parameter Dataset via PROJ {}".format(
            __import__("pyproj").proj_version_str),
        "note": "NAD83 State Plane Coordinate System (SPCS83) zones. Lengths in metres, angles in degrees.",
        "unsupported": [{"epsg": c, "name": n, "method": m} for c, n, m in skipped],
        "zones": zones,
    }
    with open(os.path.join(ROOT, "geobridge", "spcs_zones.json"), "w") as f:
        json.dump(out, f, separators=(",", ":"))

    # Reference points: area-of-use centre and a point toward its south-west corner.
    # Projected from each zone's own geographic CRS, so that no datum shift is mixed
    # into the reference values (geobridge treats the NAD83 realisations as identical).
    ref = []
    for z in zones:
        w, s, e, n = z["bounds"]
        if e < w:  # area of use crosses the antimeridian
            e += 360.0
        crs = CRS.from_epsg(z["epsg"])
        tr = Transformer.from_crs(crs.geodetic_crs, crs, always_xy=True)
        for lon, lat in (((w + e) / 2, (s + n) / 2), (w + 0.2 * (e - w), s + 0.2 * (n - s))):
            lon = (lon + 180.0) % 360.0 - 180.0
            x, y = tr.transform(lon, lat)
            ref.append([z["epsg"], lon, lat, x, y])
    with open(os.path.join(ROOT, "tests", "data", "spcs_reference.json"), "w") as f:
        json.dump({"source": "PROJ {} (zone geodetic CRS -> zone, always_xy)".format(
            __import__("pyproj").proj_version_str), "points": ref}, f, separators=(",", ":"))
    # UTM reference points (zones are generated in code, not stored in the table).
    utm = []
    for code in list(range(26901, 26924)) + list(range(32601, 32661)) + list(range(32701, 32761)):
        crs = CRS.from_epsg(code)
        lon0 = [p.value for p in crs.coordinate_operation.params
                if p.name == "Longitude of natural origin"][0]
        south = code >= 32701
        tr = Transformer.from_crs(crs.geodetic_crs, crs, always_xy=True)
        for dlon, lat in ((0.0, -30.0 if south else 40.0), (2.5, -5.0 if south else 62.0),
                          (-2.9, -55.0 if south else 5.0)):
            x, y = tr.transform(lon0 + dlon, lat)
            utm.append([code, lon0 + dlon, lat, x, y])
    with open(os.path.join(ROOT, "tests", "data", "utm_reference.json"), "w") as f:
        json.dump({"source": "PROJ {} (EPSG:4326 -> UTM, always_xy)".format(
            __import__("pyproj").proj_version_str), "points": utm}, f, separators=(",", ":"))
    print("zones:", len(zones), "skipped:", len(skipped), "reference points:", len(ref),
          "utm points:", len(utm))
    for s in skipped:
        print("  skipped", s)


if __name__ == "__main__":
    main()
