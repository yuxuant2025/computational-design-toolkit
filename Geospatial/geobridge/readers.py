"""Read GIS vector files into a `Layer`: GeoJSON, ArcGIS (ESRI) JSON and Shapefile.

Pure Python, no GDAL. Coordinates are returned exactly as stored in the file;
`Layer.epsg` records the coordinate system when the file declares one.
"""

import json
import os
import re
import struct

from . import crs as crs_mod
from .layer import Layer, feature, group_rings_clockwise_outer

SUPPORTED = (".geojson", ".json", ".shp")


def read(path):
    """Read a .geojson, .json (GeoJSON or ESRI JSON) or .shp file."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".shp":
        return read_shapefile(path)
    if ext in (".geojson", ".json"):
        with open(path, encoding="utf-8-sig") as f:
            doc = json.load(f)
        layer = read_esri_json(doc) if _looks_like_esri(doc) else read_geojson(doc)
        layer.source = path
        return layer
    raise ValueError(
        "Unsupported file type '{}'. Supported: {}.".format(ext or path, ", ".join(SUPPORTED))
    )


# ------------------------------------------------------------------ GeoJSON


def read_geojson(doc):
    """Read a GeoJSON FeatureCollection, Feature or geometry (dict or text)."""
    if isinstance(doc, str):
        doc = json.loads(doc)
    t = doc.get("type")
    if t == "FeatureCollection":
        feats = [feature(f.get("geometry"), f.get("properties")) for f in doc.get("features", [])]
    elif t == "Feature":
        feats = [feature(doc.get("geometry"), doc.get("properties"))]
    else:
        feats = [feature(doc, {})]
    feats = [feature(_tuples(f["geometry"]), f["properties"]) for f in feats]

    layer = Layer(feats)
    declared = _epsg_from_crs_member(doc.get("crs"))
    if declared is not None:
        layer.epsg, layer.crs_declared = declared, True
    elif _all_lonlat(feats):
        layer.epsg = 4326  # RFC 7946: GeoJSON without a crs member is WGS 84 lon/lat.
    else:
        layer.warnings.append(
            "Coordinates are not longitude/latitude (values beyond ±180/±90) and the file "
            "does not declare a coordinate system. Specify its EPSG code."
        )
    return layer


def _tuples(geometry):
    if not geometry:
        return None
    if geometry.get("type") == "GeometryCollection":
        return {"type": "GeometryCollection",
                "geometries": [_tuples(g) for g in geometry.get("geometries", [])]}

    def walk(c):
        if c and isinstance(c[0], (int, float)):
            return tuple(float(v) for v in c)
        return [walk(x) for x in c]

    return {"type": geometry["type"], "coordinates": walk(geometry["coordinates"])}


def _epsg_from_crs_member(member):
    if not member:
        return None
    name = (member.get("properties") or {}).get("name", "")
    if "CRS84" in name.upper():
        return 4326
    m = re.search(r"EPSG:+(?:[\d.]*:)?(\d+)\s*$", name, re.I)
    return int(m.group(1)) if m else None


def _all_lonlat(feats):
    from .layer import all_points

    for f in feats:
        for p in all_points(f["geometry"]):
            if abs(p[0]) > 180.0 or abs(p[1]) > 90.0:
                return False
    return True


# ----------------------------------------------------------------- ESRI JSON


def _looks_like_esri(doc):
    if not isinstance(doc, dict):
        return False
    if "spatialReference" in doc or "geometryType" in doc:
        return True
    feats = doc.get("features") or []
    return bool(feats) and isinstance(feats[0], dict) and "attributes" in feats[0]


def read_esri_json(doc):
    """Read an ArcGIS FeatureSet JSON (as written by ArcGIS 'Features To JSON')."""
    if isinstance(doc, str):
        doc = json.loads(doc)
    feats = []
    for f in doc.get("features", []):
        feats.append(feature(_esri_geometry(f.get("geometry")), f.get("attributes")))
    layer = Layer(feats)
    sr = doc.get("spatialReference") or {}
    for key in ("latestWkid", "wkid"):
        code = sr.get(key)
        if code is not None and _is_supported(code):
            layer.epsg, layer.crs_declared = int(code), True
            break
    else:
        if sr.get("wkt"):
            layer.epsg = epsg_from_wkt(sr["wkt"])
            layer.crs_declared = layer.epsg is not None
    if layer.epsg is None:
        layer.warnings.append("The file's spatial reference was not recognised. Specify its EPSG code.")
    return layer


def _esri_geometry(g):
    if not g:
        return None
    if "rings" in g:
        rings = [[tuple(float(v) for v in p) for p in r] for r in g["rings"]]
        polys = group_rings_clockwise_outer(rings)
        if len(polys) == 1:
            return {"type": "Polygon", "coordinates": polys[0]}
        return {"type": "MultiPolygon", "coordinates": polys}
    if "paths" in g:
        paths = [[tuple(float(v) for v in p) for p in path] for path in g["paths"]]
        if len(paths) == 1:
            return {"type": "LineString", "coordinates": paths[0]}
        return {"type": "MultiLineString", "coordinates": paths}
    if "points" in g:
        return {"type": "MultiPoint", "coordinates": [tuple(float(v) for v in p) for p in g["points"]]}
    if "x" in g and "y" in g:
        pt = (float(g["x"]), float(g["y"]))
        if g.get("z") is not None:
            pt += (float(g["z"]),)
        return {"type": "Point", "coordinates": pt}
    return None


def _is_supported(code):
    try:
        code = int(code)
    except (TypeError, ValueError):
        return False
    if crs_mod.is_geographic(code):
        return True
    try:
        crs_mod.get(code)
        return True
    except ValueError:
        return False


# ----------------------------------------------------------------- Shapefile

_NULL, _POINT, _POLYLINE, _POLYGON, _MULTIPOINT = 0, 1, 3, 5, 8


def read_shapefile(path):
    """Read a .shp with its .dbf (attributes) and .prj (coordinate system)."""
    base = os.path.splitext(path)[0]
    geoms = _read_shp(base + ".shp")
    records = _read_dbf(base + ".dbf", _encoding(base)) if os.path.exists(base + ".dbf") else []
    feats = []
    for i, g in enumerate(geoms):
        props = records[i] if i < len(records) else {}
        feats.append(feature(g, props))
    layer = Layer(feats, source=path)
    prj = base + ".prj"
    if os.path.exists(prj):
        with open(prj, encoding="utf-8", errors="replace") as f:
            layer.epsg = epsg_from_wkt(f.read())
        layer.crs_declared = layer.epsg is not None
        if layer.epsg is None:
            layer.warnings.append("The .prj coordinate system was not recognised. Specify its EPSG code.")
    else:
        layer.warnings.append("No .prj file: the coordinate system is unknown. Specify its EPSG code.")
    return layer


def _read_shp(path):
    with open(path, "rb") as f:
        data = f.read()
    if struct.unpack(">i", data[0:4])[0] != 9994:
        raise ValueError("{} is not a Shapefile.".format(path))
    pos, out = 100, []
    while pos + 8 <= len(data):
        length = struct.unpack(">i", data[pos + 4:pos + 8])[0] * 2
        rec = data[pos + 8:pos + 8 + length]
        pos += 8 + length
        out.append(_shape(rec))
    return out


def _shape(rec):
    st = struct.unpack("<i", rec[0:4])[0]
    base = st % 10 if st < 30 else st
    has_z = 10 < st < 20
    if base == _NULL or st == 31:
        return None  # null shapes and MultiPatch are skipped
    if base == _POINT:
        x, y = struct.unpack("<2d", rec[4:20])
        if has_z:
            return {"type": "Point", "coordinates": (x, y, struct.unpack("<d", rec[20:28])[0])}
        return {"type": "Point", "coordinates": (x, y)}
    if base == _MULTIPOINT:
        n = struct.unpack("<i", rec[36:40])[0]
        xy = struct.unpack("<{}d".format(2 * n), rec[40:40 + 16 * n])
        pts = [(xy[2 * i], xy[2 * i + 1]) for i in range(n)]
        if has_z:
            zoff = 40 + 16 * n + 16
            zs = struct.unpack("<{}d".format(n), rec[zoff:zoff + 8 * n])
            pts = [p + (z,) for p, z in zip(pts, zs)]
        return {"type": "MultiPoint", "coordinates": pts}
    if base in (_POLYLINE, _POLYGON):
        nparts, npts = struct.unpack("<2i", rec[36:44])
        starts = list(struct.unpack("<{}i".format(nparts), rec[44:44 + 4 * nparts]))
        off = 44 + 4 * nparts
        xy = struct.unpack("<{}d".format(2 * npts), rec[off:off + 16 * npts])
        pts = [(xy[2 * i], xy[2 * i + 1]) for i in range(npts)]
        if has_z:
            zoff = off + 16 * npts + 16
            zs = struct.unpack("<{}d".format(npts), rec[zoff:zoff + 8 * npts])
            pts = [p + (z,) for p, z in zip(pts, zs)]
        ends = starts[1:] + [npts]
        rings = [pts[s:e] for s, e in zip(starts, ends)]
        if base == _POLYLINE:
            if len(rings) == 1:
                return {"type": "LineString", "coordinates": rings[0]}
            return {"type": "MultiLineString", "coordinates": rings}
        polys = group_rings_clockwise_outer(rings)
        if len(polys) == 1:
            return {"type": "Polygon", "coordinates": polys[0]}
        return {"type": "MultiPolygon", "coordinates": polys}
    raise ValueError("Unsupported Shapefile shape type {}.".format(st))


def _encoding(base):
    cpg = base + ".cpg"
    if os.path.exists(cpg):
        with open(cpg) as f:
            name = f.read().strip()
        return name or None
    return None


def _read_dbf(path, encoding=None):
    with open(path, "rb") as f:
        data = f.read()
    nrec = struct.unpack("<I", data[4:8])[0]
    hlen, rlen = struct.unpack("<HH", data[8:12])
    fields_ = []
    pos = 32
    while pos < hlen - 1 and data[pos] != 0x0D:
        name = data[pos:pos + 11].split(b"\x00")[0].decode("ascii", "replace").strip()
        ftype = chr(data[pos + 11])
        flen, fdec = data[pos + 16], data[pos + 17]
        fields_.append((name, ftype, flen, fdec))
        pos += 32
    out = []
    for i in range(nrec):
        rec = data[hlen + i * rlen: hlen + (i + 1) * rlen]
        if not rec or rec[0:1] == b"*":
            continue
        off, props = 1, {}
        for name, ftype, flen, fdec in fields_:
            raw = rec[off:off + flen]
            off += flen
            props[name] = _dbf_value(raw, ftype, fdec, encoding)
        out.append(props)
    return out


def _decode(raw, encoding):
    for enc in ([encoding] if encoding else []) + ["utf-8", "latin-1"]:
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("latin-1")


def _dbf_value(raw, ftype, fdec, encoding):
    text = _decode(raw, encoding).strip().strip("\x00")
    if ftype == "C":
        return text
    if ftype in ("N", "F"):
        if not text or "*" in text:
            return None
        try:
            return int(text) if ftype == "N" and fdec == 0 and "." not in text else float(text)
        except ValueError:
            return None
    if ftype == "L":
        if text in ("T", "t", "Y", "y"):
            return True
        if text in ("F", "f", "N", "n"):
            return False
        return None
    if ftype == "D":
        if len(text) == 8 and text.isdigit() and text != "00000000":
            return "{}-{}-{}".format(text[0:4], text[4:6], text[6:8])
        return None
    return text


# --------------------------------------------------------------------- WKT

_GEOG_DATUMS = [
    ("NAD_1983_2011", 6318),
    ("NAD_1983_NSRS2007", 4759),
    ("NORTH_AMERICAN_1983_HARN", 4152),
    ("NAD_1983_HARN", 4152),
    ("NORTH_AMERICAN_1983", 4269),
    ("NORTH_AMERICAN_DATUM_1983", 4269),
    ("WGS_1984", 4326),
    ("WGS84", 4326),
]
_REALISATION_HINTS = [("2011", "2011"), ("NSRS2007", "2007"), ("HARN", "High Accuracy"),
                      ("CORS96", "1996"), ("PA11", "PA11")]


def epsg_from_wkt(wkt):
    """Best-effort EPSG code for an ESRI or OGC WKT1 string (.prj contents)."""
    text = wkt.strip()
    if not text:
        return None
    m = re.search(r'AUTHORITY\["EPSG",\s*"?(\d+)"?\]\s*\]\s*$', text)
    if m and _is_supported(m.group(1)):
        return int(m.group(1))
    datum = (re.search(r'DATUM\["([^"]+)"', text) or [None, ""])[1].upper()
    if text.upper().startswith("GEOGCS"):
        for key, code in _GEOG_DATUMS:
            if key in datum:
                return code
        return None
    if not text.upper().startswith("PROJCS"):
        return None

    proj = (re.search(r'PROJECTION\["([^"]+)"', text) or [None, ""])[1].lower()
    params = {k.lower(): float(v) for k, v in re.findall(r'PARAMETER\["([^"]+)",\s*([-\d.eE+]+)\]', text)}
    units_found = re.findall(r'UNIT\["[^"]*",\s*([-\d.eE+]+)', text)
    if not units_found:
        return None
    to_m = float(units_found[-1])
    if abs(to_m - 1.0) < 1e-12:
        unit = "m"
    elif abs(to_m - 1200.0 / 3937.0) < 1e-12:
        unit = "us_ft"
    elif abs(to_m - 0.3048) < 1e-12:
        unit = "ft"
    else:
        return None
    fe = params.get("false_easting", 0.0) * to_m
    fn = params.get("false_northing", 0.0) * to_m
    lon0 = params.get("central_meridian", params.get("longitude_of_origin", 0.0))
    lat0 = params.get("latitude_of_origin", 0.0)

    if "lambert_conformal_conic" in proj:
        want = {"method": "lcc", "lat0": lat0, "lon0": lon0,
                "sp": sorted([params.get("standard_parallel_1", lat0),
                              params.get("standard_parallel_2", params.get("standard_parallel_1", lat0))])}
    elif "transverse_mercator" in proj or "gauss_kruger" in proj:
        k0 = params.get("scale_factor", 1.0)
        utm = _utm_code(datum, lon0, lat0, k0, fe, fn, unit)
        if utm:
            return utm
        want = {"method": "tm", "lat0": lat0, "lon0": lon0, "k0": k0}
    else:
        return None

    table = crs_mod._load_table()["zones"].values()
    matches = []
    for z in table:
        if z["method"] != want["method"] or z["unit"] != unit:
            continue
        if abs(z["fe"] - fe) > 1e-3 or abs(z["fn"] - fn) > 1e-3:
            continue
        if abs(z["lat0"] - want["lat0"]) > 1e-7 or abs(z["lon0"] - want["lon0"]) > 1e-7:
            continue
        if want["method"] == "lcc":
            if any(abs(a - b) > 1e-7 for a, b in zip(sorted([z["lat1"], z["lat2"]]), want["sp"])):
                continue
        elif abs(z["k0"] - want["k0"]) > 1e-10:
            continue
        matches.append(z)
    if not matches:
        return None
    for key, hint in _REALISATION_HINTS:
        if key in datum:
            for z in matches:
                if hint in z["datum"]:
                    return z["epsg"]
    for z in matches:
        if z["datum"] == "North American Datum 1983":
            return z["epsg"]
    return matches[0]["epsg"]


def _utm_code(datum, lon0, lat0, k0, fe, fn, unit):
    if unit != "m" or abs(k0 - 0.9996) > 1e-12 or abs(fe - 500000.0) > 1e-6 or lat0 != 0.0:
        return None
    zone = (lon0 + 183.0) / 6.0
    if abs(zone - round(zone)) > 1e-9:
        return None
    zone = int(round(zone))
    south = abs(fn - 10000000.0) < 1e-6
    if "WGS" in datum:
        return (32700 if south else 32600) + zone
    if "NORTH_AMERICAN_1983" in datum and not south and 1 <= zone <= 23:
        return 26900 + zone
    return None
