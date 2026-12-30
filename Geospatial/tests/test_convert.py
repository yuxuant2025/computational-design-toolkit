import json

import pytest

from geobridge import convert, crs, readers, writers
from geobridge.anchor import SiteAnchor
from geobridge.layer import Layer, feature, iter_parts, signed_area

# Empire State Building, approximately.
LON, LAT = -73.9857, 40.7484
NY_LI_FT = 2263  # NAD83 / New York Long Island (ftUS)


def _anchor(**kw):
    e, n = crs.get(NY_LI_FT).forward(LON, LAT)
    args = dict(base_e=e, base_n=n, model_unit="ft", crs_unit="us_ft", epsg=NY_LI_FT)
    args.update(kw)
    return SiteAnchor(**args)


def _point_layer(lon, lat, z=None, epsg=4326):
    c = (lon, lat) if z is None else (lon, lat, z)
    return Layer([feature({"type": "Point", "coordinates": c}, {"id": 1})], epsg=epsg)


def _first_point(layer):
    return next(iter_parts(layer.features[0]["geometry"]))[1]


# ----------------------------------------------------------- GIS -> model


def test_lonlat_point_at_the_anchor_lands_on_the_model_origin():
    out = convert.layer_to_model(_point_layer(LON, LAT), _anchor())
    assert _first_point(out)[:2] == pytest.approx((0.0, 0.0), abs=1e-6)


def test_lonlat_point_lands_where_state_plane_and_anchor_put_it():
    a = _anchor(north_bearing_deg=15.0)
    lon, lat = LON + 0.002, LAT + 0.001
    expected = a.to_model(*crs.get(NY_LI_FT).forward(lon, lat))
    got = _first_point(convert.layer_to_model(_point_layer(lon, lat), a))
    assert got[:2] == pytest.approx(expected[:2], abs=1e-6)


def test_properties_are_kept():
    out = convert.layer_to_model(_point_layer(LON, LAT), _anchor())
    assert out.features[0]["properties"] == {"id": 1}


def test_state_plane_source_in_another_zone_unit_is_converted():
    # Same location given in the metre version of the zone.
    e, n = crs.get(32118).forward(LON, LAT)
    out = convert.layer_to_model(_point_layer(e, n, epsg=32118), _anchor())
    assert _first_point(out)[:2] == pytest.approx((0.0, 0.0), abs=1e-5)


def test_geographic_elevations_in_metres_become_model_feet():
    out = convert.layer_to_model(_point_layer(LON, LAT, z=10.0), _anchor())
    assert _first_point(out)[2] == pytest.approx(10.0 / 0.3048)


def test_source_epsg_argument_overrides_the_layer():
    e, n = crs.get(NY_LI_FT).forward(LON, LAT)
    layer = _point_layer(e, n, epsg=None)
    out = convert.layer_to_model(layer, _anchor(), src_epsg=NY_LI_FT)
    assert _first_point(out)[:2] == pytest.approx((0.0, 0.0), abs=1e-6)


def test_unknown_source_system_raises():
    with pytest.raises(ValueError, match="EPSG"):
        convert.layer_to_model(_point_layer(1e6, 2e5, epsg=None), _anchor())


def test_anchor_without_epsg_cannot_place_lonlat_data():
    with pytest.raises(ValueError, match="EPSG"):
        convert.layer_to_model(_point_layer(LON, LAT), _anchor(epsg=None))


def test_anchor_without_epsg_uses_the_source_projected_system():
    e, n = crs.get(NY_LI_FT).forward(LON, LAT)
    out = convert.layer_to_model(_point_layer(e + 100, n, epsg=NY_LI_FT), _anchor(epsg=None))
    assert _first_point(out)[0] == pytest.approx(100 * 1200 / 3937 / 0.3048, rel=1e-9)


def test_anchor_unit_must_match_its_zone():
    with pytest.raises(ValueError, match="unit"):
        convert.layer_to_model(_point_layer(LON, LAT), _anchor(crs_unit="m"))


# ----------------------------------------------------------- model -> GIS


def test_model_origin_exports_to_the_anchor_location_in_lonlat():
    model = Layer([feature({"type": "Point", "coordinates": (0.0, 0.0, 0.0)}, {})])
    out = convert.model_to_layer(model, _anchor(), dst_epsg=4326)
    assert out.epsg == 4326
    assert _first_point(out)[:2] == pytest.approx((LON, LAT), abs=1e-9)


def test_model_to_state_plane_matches_anchor():
    a = _anchor(north_bearing_deg=-8.0)
    model = Layer([feature({"type": "Point", "coordinates": (120.0, -40.0)}, {})])
    out = convert.model_to_layer(model, a, dst_epsg=NY_LI_FT)
    assert _first_point(out) == pytest.approx(a.to_crs(120.0, -40.0)[:2], abs=1e-6)


def test_round_trip_gis_model_gis():
    a = _anchor(north_bearing_deg=33.0)
    src = Layer([feature({"type": "Polygon", "coordinates": [[
        (LON, LAT), (LON + 0.001, LAT), (LON + 0.001, LAT + 0.001), (LON, LAT)]]}, {"k": "v"})],
        epsg=4326)
    back = convert.model_to_layer(convert.layer_to_model(src, a), a, dst_epsg=4326)
    ring_in = src.features[0]["geometry"]["coordinates"][0]
    ring_out = back.features[0]["geometry"]["coordinates"][0]
    for p, q in zip(ring_in, ring_out):
        assert q[:2] == pytest.approx(p[:2], abs=1e-9)


# ---------------------------------------------------------- anchor suggestion


def test_suggested_anchor_sits_near_the_data_on_round_numbers():
    layer = _point_layer(LON, LAT)
    a = convert.suggest_anchor(layer, epsg=NY_LI_FT, model_unit="ft")
    e, n = crs.get(NY_LI_FT).forward(LON, LAT)
    assert a.base_e % 100 == 0 and a.base_n % 100 == 0
    assert abs(a.base_e - e) <= 50 and abs(a.base_n - n) <= 50
    assert a.crs_unit == "us_ft" and a.epsg == NY_LI_FT


# -------------------------------------------------------------- GeoJSON out


def _square_layer(epsg, clockwise):
    ring = [(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)] if clockwise else [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]
    hole = [(0.2, 0.2), (0.4, 0.2), (0.4, 0.4), (0.2, 0.2)]
    return Layer([feature({"type": "Polygon", "coordinates": [ring, hole]}, {"name": "sq"})], epsg=epsg)


def test_wgs84_output_follows_rfc7946_without_a_crs_member():
    doc = json.loads(writers.write_geojson(_square_layer(4326, clockwise=True)))
    assert doc["type"] == "FeatureCollection"
    assert "crs" not in doc


def test_wgs84_output_uses_right_hand_rule():
    doc = json.loads(writers.write_geojson(_square_layer(4326, clockwise=True)))
    outer, hole = doc["features"][0]["geometry"]["coordinates"]
    assert signed_area(outer) > 0  # counter-clockwise
    assert signed_area(hole) < 0   # clockwise


def test_projected_output_declares_its_epsg():
    doc = json.loads(writers.write_geojson(_square_layer(NY_LI_FT, clockwise=False)))
    assert doc["crs"]["properties"]["name"] == "urn:ogc:def:crs:EPSG::2263"


def test_written_geojson_reads_back_identically(tmp_path):
    path = tmp_path / "out.geojson"
    writers.write_geojson(_square_layer(NY_LI_FT, clockwise=False), str(path))
    back = readers.read(str(path))
    assert back.epsg == NY_LI_FT
    assert back.features[0]["properties"] == {"name": "sq"}


def test_unserialisable_property_values_are_written_as_text():
    layer = Layer([feature({"type": "Point", "coordinates": (1.0, 2.0)}, {"obj": object()})], epsg=4326)
    doc = json.loads(writers.write_geojson(layer))
    assert isinstance(doc["features"][0]["properties"]["obj"], str)
