import math
import random

import pytest

from geobridge.anchor import SiteAnchor


def approx_pt(p, abs_tol=1e-9):
    return pytest.approx(p, abs=abs_tol)


# ---------------------------------------------------------------- translation


def test_model_origin_maps_to_base_point():
    a = SiteAnchor(base_e=1000.0, base_n=2000.0, model_unit="ft", crs_unit="ft")
    assert a.to_crs(0, 0, 0) == approx_pt((1000.0, 2000.0, 0.0))


def test_unrotated_same_unit_anchor_is_a_pure_offset():
    a = SiteAnchor(base_e=1000.0, base_n=2000.0, model_unit="ft", crs_unit="ft")
    assert a.to_crs(10, 5, 0) == approx_pt((1010.0, 2005.0, 0.0))


def test_base_elevation_and_model_z_add():
    a = SiteAnchor(0, 0, base_z=150.0, model_unit="ft", crs_unit="ft")
    assert a.to_crs(0, 0, 12.0)[2] == pytest.approx(162.0)


# ------------------------------------------------------------------- rotation


def test_bearing_90_points_model_north_due_east():
    a = SiteAnchor(0, 0, north_bearing_deg=90.0, model_unit="m", crs_unit="m")
    assert a.to_crs(0, 1, 0) == approx_pt((1.0, 0.0, 0.0))


def test_bearing_90_points_model_east_due_south():
    a = SiteAnchor(0, 0, north_bearing_deg=90.0, model_unit="m", crs_unit="m")
    assert a.to_crs(1, 0, 0) == approx_pt((0.0, -1.0, 0.0))


def test_bearing_30_turns_model_north_clockwise():
    a = SiteAnchor(500, 500, north_bearing_deg=30.0, model_unit="m", crs_unit="m")
    e, n, _ = a.to_crs(0, 10, 0)
    assert e == pytest.approx(500 + 10 * math.sin(math.radians(30)))
    assert n == pytest.approx(500 + 10 * math.cos(math.radians(30)))


# ---------------------------------------------------------------------- units


def test_metre_model_into_us_survey_foot_crs():
    a = SiteAnchor(0, 0, model_unit="m", crs_unit="us_ft")
    assert a.to_crs(1, 0, 0)[0] == pytest.approx(3937.0 / 1200.0)


def test_international_foot_model_into_us_survey_foot_crs_keeps_the_2ppm_difference():
    a = SiteAnchor(0, 0, model_unit="ft", crs_unit="us_ft")
    assert a.to_crs(1_000_000, 0, 0)[0] == pytest.approx(999_998.0, abs=1e-6)


def test_vertical_values_are_converted_with_the_same_unit_factor():
    a = SiteAnchor(0, 0, model_unit="m", crs_unit="ft")
    assert a.to_crs(0, 0, 0.3048)[2] == pytest.approx(1.0)


def test_grid_scale_applies_horizontally_but_not_vertically():
    a = SiteAnchor(0, 0, grid_scale=0.9999, model_unit="m", crs_unit="m")
    e, n, z = a.to_crs(10000, 0, 100)
    assert e == pytest.approx(9999.0)
    assert z == pytest.approx(100.0)


# ------------------------------------------------------------------- inverse


def test_to_model_inverts_to_crs():
    a = SiteAnchor(
        987654.321, 210987.654, base_z=33.0, north_bearing_deg=-17.25,
        grid_scale=0.99996, model_unit="mm", crs_unit="us_ft",
    )
    rng = random.Random(1)
    for _ in range(50):
        p = (rng.uniform(-1e5, 1e5), rng.uniform(-1e5, 1e5), rng.uniform(-1e3, 1e3))
        assert a.to_model(*a.to_crs(*p)) == approx_pt(p, 1e-6)


# ------------------------------------------------------------------- matrices


def _apply(m, p):
    x, y, z = p
    return tuple(m[r][0] * x + m[r][1] * y + m[r][2] * z + m[r][3] for r in range(3))


def test_crs_matrix_matches_point_transform():
    a = SiteAnchor(1000, 2000, base_z=5, north_bearing_deg=12.5,
                   grid_scale=0.9999, model_unit="m", crs_unit="us_ft")
    p = (12.0, -7.5, 3.0)
    assert _apply(a.to_crs_matrix(), p) == approx_pt(a.to_crs(*p), 1e-7)


def test_model_matrix_matches_inverse_point_transform():
    a = SiteAnchor(1000, 2000, base_z=5, north_bearing_deg=12.5,
                   model_unit="m", crs_unit="us_ft")
    q = (1050.0, 1980.0, 9.0)
    assert _apply(a.to_model_matrix(), q) == approx_pt(a.to_model(*q), 1e-7)


def test_matrices_are_four_by_four_with_affine_last_row():
    m = SiteAnchor(1, 2).to_crs_matrix()
    assert len(m) == 4 and all(len(r) == 4 for r in m)
    assert m[3] == [0.0, 0.0, 0.0, 1.0]


# ---------------------------------------------------------------- persistence


def test_json_round_trip_preserves_every_parameter():
    a = SiteAnchor(1, 2, base_z=3, north_bearing_deg=4, grid_scale=0.9,
                   model_unit="mm", crs_unit="us_ft", epsg=2263, name="Test site")
    b = SiteAnchor.from_json(a.to_json())
    assert b == a


def test_unknown_units_are_rejected():
    with pytest.raises(ValueError):
        SiteAnchor(0, 0, model_unit="parsec")


# ------------------------------------------------------------- calibration


def _pairs(anchor, model_pts):
    return [anchor.to_crs(*p) for p in model_pts]


def test_fit_recovers_offset_and_bearing_from_two_points():
    truth = SiteAnchor(1_001_234.5, 189_876.25, north_bearing_deg=23.0,
                       model_unit="ft", crs_unit="us_ft")
    model = [(0, 0, 0), (250, 120, 0)]
    fit = SiteAnchor.fit(model, _pairs(truth, model), model_unit="ft", crs_unit="us_ft")
    assert fit.anchor.base_e == pytest.approx(truth.base_e, abs=1e-6)
    assert fit.anchor.base_n == pytest.approx(truth.base_n, abs=1e-6)
    assert fit.anchor.north_bearing_deg == pytest.approx(23.0, abs=1e-9)
    assert fit.rms == pytest.approx(0.0, abs=1e-6)


def test_fit_with_model_points_away_from_origin():
    truth = SiteAnchor(500_000, 300_000, north_bearing_deg=-41.0,
                       model_unit="m", crs_unit="m")
    model = [(100, 100, 0), (180, 90, 0), (130, 220, 0)]
    fit = SiteAnchor.fit(model, _pairs(truth, model), model_unit="m", crs_unit="m")
    q = (40.0, -12.0, 0.0)
    assert fit.anchor.to_crs(*q) == approx_pt(truth.to_crs(*q), 1e-6)


def test_fit_recovers_base_elevation_when_z_given():
    truth = SiteAnchor(0, 0, base_z=212.5, model_unit="ft", crs_unit="ft")
    model = [(0, 0, 10), (100, 0, 20)]
    fit = SiteAnchor.fit(model, _pairs(truth, model), model_unit="ft", crs_unit="ft")
    assert fit.anchor.base_z == pytest.approx(212.5)


def test_fit_reports_residuals_for_noisy_points():
    truth = SiteAnchor(10_000, 20_000, north_bearing_deg=5.0, model_unit="ft", crs_unit="ft")
    model = [(0, 0, 0), (300, 0, 0), (300, 200, 0), (0, 200, 0)]
    crs = _pairs(truth, model)
    crs[2] = (crs[2][0] + 0.5, crs[2][1], crs[2][2])  # one point surveyed 0.5 ft off
    fit = SiteAnchor.fit(model, crs, model_unit="ft", crs_unit="ft")
    assert 0.1 < fit.rms < 0.5
    assert len(fit.residuals) == 4
    assert max(fit.residuals) == fit.max_residual


def test_fit_needs_at_least_two_points():
    with pytest.raises(ValueError, match="two"):
        SiteAnchor.fit([(0, 0, 0)], [(1, 1, 0)])


def test_fit_rejects_mismatched_point_counts():
    with pytest.raises(ValueError, match="same number"):
        SiteAnchor.fit([(0, 0, 0), (1, 0, 0)], [(1, 1, 0)])


def test_fit_warns_when_model_units_look_wrong():
    # Model actually drawn in metres but declared as feet.
    truth = SiteAnchor(1_000_000, 500_000, north_bearing_deg=10, model_unit="m", crs_unit="ft")
    model = [(0, 0, 0), (100, 0, 0), (0, 80, 0)]
    fit = SiteAnchor.fit(model, _pairs(truth, model), model_unit="ft", crs_unit="ft")
    assert any("unit" in w.lower() for w in fit.warnings)


def test_fit_with_scale_reports_the_scale_factor():
    truth = SiteAnchor(0, 0, grid_scale=0.99992, model_unit="m", crs_unit="m")
    model = [(0, 0, 0), (1000, 0, 0), (0, 1000, 0)]
    fit = SiteAnchor.fit(model, _pairs(truth, model), model_unit="m", crs_unit="m", fit_scale=True)
    assert fit.anchor.grid_scale == pytest.approx(0.99992, abs=1e-9)
