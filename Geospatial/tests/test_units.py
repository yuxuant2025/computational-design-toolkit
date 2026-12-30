import pytest

from geobridge import units


def test_international_foot_is_exactly_0_3048_m():
    assert units.to_meters("ft") == 0.3048


def test_us_survey_foot_is_1200_over_3937_m():
    assert units.to_meters("us_ft") == 1200.0 / 3937.0


def test_factor_converts_between_units():
    assert units.factor("m", "mm") == pytest.approx(1000.0)
    assert units.factor("ft", "in") == pytest.approx(12.0)


def test_us_and_international_feet_differ_by_two_parts_per_million():
    # 1 international foot expressed in US survey feet.
    assert units.factor("ft", "us_ft") == pytest.approx(0.999998, abs=1e-9)


@pytest.mark.parametrize(
    "alias, canonical",
    [
        ("metre", "m"),
        ("meters", "m"),
        ("foot", "ft"),
        ("feet", "ft"),
        ("US survey foot", "us_ft"),
        ("ftUS", "us_ft"),
        ("Millimeters", "mm"),
        ("inches", "in"),
    ],
)
def test_aliases_normalise_to_canonical_names(alias, canonical):
    assert units.normalize(alias) == canonical


def test_unknown_unit_raises_with_the_name_in_the_message():
    with pytest.raises(ValueError, match="furlong"):
        units.normalize("furlong")


def test_cad_factor_treats_survey_and_international_feet_as_the_same_numbers():
    # CAD/Rhino have no survey-foot unit: State Plane US-foot values sit in "feet" files as-is.
    assert units.cad_factor("us_ft", "ft") == 1.0
    assert units.cad_factor("ft", "us_ft") == 1.0


def test_cad_factor_converts_between_other_units():
    assert units.cad_factor("m", "mm") == pytest.approx(1000.0)
    assert units.cad_factor("us_ft", "m") == pytest.approx(1200.0 / 3937.0)
