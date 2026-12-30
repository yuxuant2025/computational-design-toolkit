"""Coordinate reference systems: lookup by EPSG code and point transformation.

Supported
---------
* Geographic longitude/latitude: EPSG:4326 (WGS 84), 4269 (NAD83) and the
  NAD83 realisations 4152, 4759, 6318.
* All NAD83 State Plane zones (SPCS83) that use Lambert Conformal Conic or
  Transverse Mercator: 903 EPSG codes, in metres, US survey feet or
  international feet. The three Alaska zone 1 codes (Hotine Oblique Mercator)
  are not supported.
* UTM: NAD83 zones 1-23 north (EPSG:26901-26923) and WGS 84 zones 1-60 north
  and south (EPSG:32601-32660, 32701-32760).

Datum note
----------
WGS 84 and the NAD83 realisations are treated as identical. In the
contiguous US they differ by roughly 1-2 m, so results are suitable for
design and visualisation, not for survey-grade work.
"""

import json
import os

from . import units
from .projections import GRS80, WGS84, Ellipsoid, LambertConformalConic2SP, TransverseMercator

GEOGRAPHIC = {
    4326: "WGS 84",
    4269: "NAD83",
    4152: "NAD83(HARN)",
    4759: "NAD83(NSRS2007)",
    6318: "NAD83(2011)",
}

_TABLE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spcs_zones.json")
_table = None
_cache = {}


def _load_table():
    global _table
    if _table is None:
        with open(_TABLE_PATH) as f:
            data = json.load(f)
        _table = {
            "zones": {z["epsg"]: z for z in data["zones"]},
            "unsupported": {u["epsg"]: u for u in data["unsupported"]},
        }
    return _table


class ProjectedCRS:
    """A projected coordinate system: lon/lat (degrees) <-> easting/northing."""

    def __init__(self, epsg, name, unit, projection, bounds=None):
        self.epsg = epsg
        self.name = name
        self.unit = unit
        self.bounds = bounds  # (west, south, east, north) in degrees, or None
        self._proj = projection
        self._to_m = units.to_meters(unit)

    def forward(self, lon, lat):
        x, y = self._proj.forward(lon, lat)
        return (x / self._to_m, y / self._to_m)

    def inverse(self, e, n):
        return self._proj.inverse(e * self._to_m, n * self._to_m)

    def contains(self, lon, lat):
        if self.bounds is None:
            return True
        w, s, e, n = self.bounds
        return w <= lon <= e and s <= lat <= n

    def __repr__(self):
        return "ProjectedCRS(EPSG:{}, {!r}, unit={!r})".format(self.epsg, self.name, self.unit)


def is_geographic(epsg):
    return int(epsg) in GEOGRAPHIC


def get(epsg):
    """Return the `ProjectedCRS` for an EPSG code."""
    epsg = int(epsg)
    if epsg in _cache:
        return _cache[epsg]
    table = _load_table()
    if epsg in table["zones"]:
        result = _from_table(table["zones"][epsg])
    elif epsg in table["unsupported"]:
        u = table["unsupported"][epsg]
        raise ValueError(
            "EPSG:{} ({}) uses the {} projection, which is not supported.".format(
                epsg, u["name"], u["method"])
        )
    else:
        result = _utm(epsg)
        if result is None:
            if is_geographic(epsg):
                raise ValueError(
                    "EPSG:{} is a geographic (longitude/latitude) system, not a projected one.".format(epsg)
                )
            raise ValueError(
                "EPSG:{} is not a supported projected system. Supported: NAD83 State Plane "
                "zones and UTM zones.".format(epsg)
            )
    _cache[epsg] = result
    return result


def _from_table(z):
    ell = Ellipsoid(z["a"], z["inv_f"])
    if z["method"] == "lcc":
        proj = LambertConformalConic2SP(ell, z["lat0"], z["lon0"], z["lat1"], z["lat2"], z["fe"], z["fn"])
    else:
        proj = TransverseMercator(ell, z["lat0"], z["lon0"], z["k0"], z["fe"], z["fn"])
    return ProjectedCRS(z["epsg"], z["name"], z["unit"], proj, tuple(z["bounds"]))


def _utm(epsg):
    if 26901 <= epsg <= 26923:
        zone, south, ell, datum = epsg - 26900, False, GRS80, "NAD83"
    elif 32601 <= epsg <= 32660:
        zone, south, ell, datum = epsg - 32600, False, WGS84, "WGS 84"
    elif 32701 <= epsg <= 32760:
        zone, south, ell, datum = epsg - 32700, True, WGS84, "WGS 84"
    else:
        return None
    lon0 = -183.0 + 6.0 * zone
    proj = TransverseMercator(ell, 0.0, lon0, 0.9996, 500000.0, 10000000.0 if south else 0.0)
    name = "{} / UTM zone {}{}".format(datum, zone, "S" if south else "N")
    bounds = (lon0 - 3.0, -80.0 if south else 0.0, lon0 + 3.0, 0.0 if south else 84.0)
    return ProjectedCRS(epsg, name, "m", proj, bounds)


def zones_at(lon, lat):
    """State Plane zones whose area of use contains the point, by EPSG code."""
    table = _load_table()
    hits = []
    for code, z in sorted(table["zones"].items()):
        w, s, e, n = z["bounds"]
        if w <= lon <= e and s <= lat <= n:
            hits.append(get(code))
    return hits


def transform(points, src_epsg, dst_epsg):
    """Transform (x, y[, z]) points between two supported EPSG systems.

    Geographic points are (longitude, latitude). Z values pass through
    unchanged.
    """
    src_epsg, dst_epsg = int(src_epsg), int(dst_epsg)
    if src_epsg == dst_epsg:
        return [tuple(p) for p in points]
    src = None if is_geographic(src_epsg) else get(src_epsg)
    dst = None if is_geographic(dst_epsg) else get(dst_epsg)
    out = []
    for p in points:
        x, y = p[0], p[1]
        lon, lat = (x, y) if src is None else src.inverse(x, y)
        q = (lon, lat) if dst is None else dst.forward(lon, lat)
        out.append(q + tuple(p[2:]))
    return out
