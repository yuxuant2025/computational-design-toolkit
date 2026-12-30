"""Move layers between GIS coordinates and model space through a `SiteAnchor`.

    GIS file (lon/lat, State Plane, UTM)  --layer_to_model-->  model space
    model space                           --model_to_layer-->  GIS (any supported EPSG)

Elevations: geographic data is assumed to carry Z in metres; projected data
carries Z in its CRS unit. Both are converted to the anchor's units.
"""

from . import crs, units
from .anchor import SiteAnchor
from .layer import Layer, bounds, feature, map_coordinates


def _anchor_crs(anchor, fallback_epsg=None):
    """Return (epsg, unit) of the system the anchor's base point is expressed in."""
    if anchor.epsg is not None:
        zone = crs.get(anchor.epsg)
        if zone.unit != anchor.crs_unit:
            raise ValueError(
                "The anchor's CRS unit is '{}' but EPSG:{} uses '{}'. Set the anchor's crs_unit "
                "to '{}'.".format(anchor.crs_unit, anchor.epsg, zone.unit, zone.unit)
            )
        return anchor.epsg, zone.unit
    if fallback_epsg is None or crs.is_geographic(fallback_epsg):
        raise ValueError(
            "The site anchor has no EPSG code, so data in longitude/latitude cannot be placed. "
            "Give the anchor the EPSG code of its State Plane zone."
        )
    zone = crs.get(fallback_epsg)
    if zone.unit != anchor.crs_unit:
        raise ValueError(
            "The data is in EPSG:{} ({}), but the anchor's CRS unit is '{}'.".format(
                fallback_epsg, zone.unit, anchor.crs_unit)
        )
    return fallback_epsg, zone.unit


def _z_unit(epsg):
    return "m" if crs.is_geographic(epsg) else crs.get(epsg).unit


def layer_to_model(layer, anchor, src_epsg=None):
    """Return a copy of `layer` with coordinates in the anchor's model space."""
    src = src_epsg if src_epsg is not None else layer.epsg
    if src is None:
        raise ValueError(
            "The layer's coordinate system is unknown. Pass src_epsg with its EPSG code."
        )
    src = int(src)
    target, target_unit = _anchor_crs(anchor, src)
    zf = units.factor(_z_unit(src), target_unit)

    def fn(p):
        q = crs.transform([p[:2]], src, target)[0]
        if len(p) > 2:
            return anchor.to_model(q[0], q[1], p[2] * zf)
        return anchor.to_model(q[0], q[1], 0.0)[:2]

    feats = [feature(map_coordinates(f["geometry"], fn), f["properties"]) for f in layer.features]
    return Layer(feats, epsg=None, source=layer.source, warnings=list(layer.warnings))


def model_to_layer(layer, anchor, dst_epsg=4326):
    """Return a copy of a model-space `layer` in GIS coordinates (`dst_epsg`)."""
    dst = int(dst_epsg)
    source, source_unit = _anchor_crs(anchor, None if crs.is_geographic(dst) else dst)
    zf = units.factor(source_unit, _z_unit(dst))

    def fn(p):
        e, n, z = anchor.to_crs(p[0], p[1], p[2] if len(p) > 2 else 0.0)
        q = crs.transform([(e, n)], source, dst)[0]
        return (q[0], q[1], z * zf) if len(p) > 2 else q

    feats = [feature(map_coordinates(f["geometry"], fn), f["properties"]) for f in layer.features]
    return Layer(feats, epsg=dst, source=layer.source)


def suggest_anchor(layer, epsg, model_unit="ft", src_epsg=None, round_to=100.0, name=""):
    """Propose a site anchor at the centre of the layer, on round State Plane numbers.

    Use it when a project has no agreed base point yet. If the team already has
    one (from the survey, CAD or Revit), enter that instead.
    """
    src = int(src_epsg if src_epsg is not None else layer.epsg)
    zone = crs.get(epsg)
    projected = Layer([feature(map_coordinates(f["geometry"],
                                               lambda p: crs.transform([p[:2]], src, epsg)[0]), {})
                       for f in layer.features])
    b = bounds(projected)
    if b is None:
        raise ValueError("The layer has no coordinates.")
    ce, cn = (b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0
    return SiteAnchor(round(ce / round_to) * round_to, round(cn / round_to) * round_to,
                      0.0, 0.0, model_unit, zone.unit, epsg=epsg, name=name)
