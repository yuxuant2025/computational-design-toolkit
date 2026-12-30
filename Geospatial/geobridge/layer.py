"""A minimal in-memory layer: features with GeoJSON-style geometry and properties.

Every reader returns a `Layer`. Geometry is stored as GeoJSON geometry
objects (``{"type": ..., "coordinates": ...}``) with tuple coordinates, so the
model is the same no matter which file format it came from.
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Layer:
    features: List[dict]
    epsg: Optional[int] = None
    source: str = ""
    crs_declared: bool = False
    warnings: List[str] = field(default_factory=list)


def feature(geometry, properties=None):
    return {"geometry": geometry, "properties": dict(properties or {})}


def iter_parts(geometry):
    """Yield the simple parts of a geometry.

    * ``("point", (x, y[, z]))``
    * ``("line", [pt, pt, ...])``
    * ``("polygon", [outer_ring, hole_ring, ...])``
    """
    if not geometry:
        return
    t = geometry["type"]
    c = geometry.get("coordinates")
    if t == "Point":
        yield ("point", tuple(c))
    elif t == "MultiPoint":
        for p in c:
            yield ("point", tuple(p))
    elif t == "LineString":
        yield ("line", [tuple(p) for p in c])
    elif t == "MultiLineString":
        for line in c:
            yield ("line", [tuple(p) for p in line])
    elif t == "Polygon":
        yield ("polygon", [[tuple(p) for p in ring] for ring in c])
    elif t == "MultiPolygon":
        for poly in c:
            yield ("polygon", [[tuple(p) for p in ring] for ring in poly])
    elif t == "GeometryCollection":
        for g in geometry.get("geometries", []):
            for part in iter_parts(g):
                yield part
    else:
        raise ValueError("Unsupported geometry type '{}'.".format(t))


def map_coordinates(geometry, fn):
    """Return a copy of `geometry` with `fn(point_tuple) -> point_tuple` applied."""
    if not geometry:
        return geometry
    t = geometry["type"]
    if t == "GeometryCollection":
        return {"type": t, "geometries": [map_coordinates(g, fn) for g in geometry["geometries"]]}

    def walk(c, depth):
        if depth == 0:
            return tuple(fn(tuple(c)))
        return [walk(x, depth - 1) for x in c]

    depth = {"Point": 0, "MultiPoint": 1, "LineString": 1, "MultiLineString": 2,
             "Polygon": 2, "MultiPolygon": 3}[t]
    return {"type": t, "coordinates": walk(geometry["coordinates"], depth)}


def all_points(geometry):
    for kind, data in iter_parts(geometry):
        if kind == "point":
            yield data
        elif kind == "line":
            for p in data:
                yield p
        else:
            for ring in data:
                for p in ring:
                    yield p


def bounds(layer):
    """(xmin, ymin, xmax, ymax) over every coordinate in the layer, or None."""
    xs, ys = [], []
    for f in layer.features:
        for p in all_points(f["geometry"]):
            xs.append(p[0])
            ys.append(p[1])
    if not xs:
        return None
    return (min(xs), min(ys), max(xs), max(ys))


def fields(layer):
    """Property names across all features, in first-seen order."""
    seen = []
    for f in layer.features:
        for k in f["properties"]:
            if k not in seen:
                seen.append(k)
    return seen


def signed_area(ring):
    """Shoelace area: positive for counter-clockwise rings."""
    a = 0.0
    for i in range(len(ring) - 1):
        a += ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1]
    return a / 2.0


def point_in_ring(pt, ring):
    x, y = pt[0], pt[1]
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def group_rings_clockwise_outer(rings):
    """Group ESRI-style rings (outer clockwise, holes counter-clockwise) into polygons."""
    polygons = []
    holes = []
    for ring in rings:
        if signed_area(ring) <= 0:
            polygons.append([ring])
        else:
            holes.append(ring)
    if not polygons:  # all counter-clockwise: treat each as an outer ring
        return [[r] for r in holes]
    for hole in holes:
        owner = next((p for p in polygons if point_in_ring(hole[0], p[0])), polygons[-1])
        owner.append(hole)
    return polygons
