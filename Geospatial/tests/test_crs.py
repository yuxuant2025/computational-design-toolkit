"""Projection accuracy is checked against PROJ reference points.

The reference files in tests/data were produced by tools/build_zone_table.py
with pyproj. geobridge itself does not use pyproj.
"""

import json
import os

import pytest

from geobridge import crs, units

DATA = os.path.join(os.path.dirname(__file__), "data")


def _load(name):
    with open(os.path.join(DATA, name)) as f:
        return json.load(f)["points"]


SPCS_POINTS = _load("spcs_reference.json")
UTM_POINTS = _load("utm_reference.json")

ONE_MM = 0.001  # metres


def _tol(epsg):
    return ONE_MM / units.to_meters(crs.get(epsg).unit)


# ------------------------------------------------------------ accuracy vs PROJ


@pytest.mark.parametrize("epsg, lon, lat, x, y", SPCS_POINTS)
def test_state_plane_forward_matches_proj_within_1mm(epsg, lon, lat, x, y):
    e, n = crs.get(epsg).forward(lon, lat)
    assert e == pytest.approx(x, abs=_tol(epsg))
    assert n == pytest.approx(y, abs=_tol(epsg))


@pytest.mark.parametrize("epsg, lon, lat, x, y", SPCS_POINTS)
def test_state_plane_inverse_matches_proj(epsg, lon, lat, x, y):
    lo, la = crs.get(epsg).inverse(x, y)
    assert lo == pytest.approx(lon, abs=1e-8)  # ~1 mm
    assert la == pytest.approx(lat, abs=1e-8)


@pytest.mark.parametrize("epsg, lon, lat, x, y", UTM_POINTS)
def test_utm_forward_matches_proj_within_1mm(epsg, lon, lat, x, y):
    e, n = crs.get(epsg).forward(lon, lat)
    assert e == pytest.approx(x, abs=ONE_MM)
    assert n == pytest.approx(y, abs=ONE_MM)


@pytest.mark.parametrize("epsg, lon, lat, x, y", UTM_POINTS)
def test_utm_inverse_matches_proj(epsg, lon, lat, x, y):
    lo, la = crs.get(epsg).inverse(x, y)
    assert lo == pytest.approx(lon, abs=1e-8)
    assert la == pytest.approx(lat, abs=1e-8)


# ------------------------------------------------------------------- lookup


def test_zone_lookup_reports_name_and_unit():
    z = crs.get(2263)
    assert z.name == "NAD83 / New York Long Island (ftUS)"
    assert z.unit == "us_ft"


def test_international_foot_zone_reports_ft():
    assert crs.get(2222).unit == "ft"  # NAD83 / Arizona East (ft)


def test_unknown_code_raises_with_helpful_message():
    with pytest.raises(ValueError, match="EPSG:999999"):
        crs.get(999999)


def test_oblique_mercator_zone_is_reported_as_unsupported():
    with pytest.raises(ValueError, match="not supported"):
        crs.get(26931)  # NAD83 / Alaska zone 1


def test_geographic_codes_are_recognised():
    assert crs.is_geographic(4326)
    assert crs.is_geographic(4269)
    assert not crs.is_geographic(2263)


def test_zones_at_point_include_the_local_state_plane_zone():
    codes = [z.epsg for z in crs.zones_at(-73.9857, 40.7484)]  # Manhattan
    assert 2263 in codes
    assert 2229 not in codes


# ---------------------------------------------------------------- transform


def test_transform_between_geographic_and_state_plane_round_trips():
    pts = [(-73.9857, 40.7484), (-73.95, 40.70)]
    sp = crs.transform(pts, 4326, 2263)
    back = crs.transform(sp, 2263, 4326)
    for (a, b), (c, d) in zip(pts, back):
        assert c == pytest.approx(a, abs=1e-9)
        assert d == pytest.approx(b, abs=1e-9)


def test_transform_between_two_projected_systems():
    lonlat = (-73.9857, 40.7484)
    via_metres = crs.transform([crs.get(2263).forward(*lonlat)], 2263, 32118)[0]
    direct = crs.get(32118).forward(*lonlat)  # NAD83 / New York Long Island (metres)
    assert via_metres == pytest.approx(direct, abs=1e-6)


def test_transform_keeps_z_values():
    out = crs.transform([(-73.9857, 40.7484, 12.5)], 4326, 2263)
    assert out[0][2] == 12.5


def test_transform_same_system_returns_copies():
    pts = [(1.0, 2.0)]
    assert crs.transform(pts, 2263, 2263) == [(1.0, 2.0)]
