"""Linear units used by CAD, BIM and GIS files, with exact conversion factors.

The US survey foot (1200/3937 m) and the international foot (0.3048 m) differ
by two parts per million. At State Plane coordinate magnitudes (millions of
feet) that is several feet, so the two are always kept distinct here.
"""

_TO_METERS = {
    "m": 1.0,
    "cm": 0.01,
    "mm": 0.001,
    "km": 1000.0,
    "ft": 0.3048,
    "us_ft": 1200.0 / 3937.0,
    "in": 0.0254,
}

_ALIASES = {
    "m": "m", "meter": "m", "meters": "m", "metre": "m", "metres": "m",
    "cm": "cm", "centimeter": "cm", "centimeters": "cm", "centimetre": "cm", "centimetres": "cm",
    "mm": "mm", "millimeter": "mm", "millimeters": "mm", "millimetre": "mm", "millimetres": "mm",
    "km": "km", "kilometer": "km", "kilometers": "km", "kilometre": "km", "kilometres": "km",
    "ft": "ft", "foot": "ft", "feet": "ft", "international foot": "ft", "intl_ft": "ft",
    "us_ft": "us_ft", "ftus": "us_ft", "us survey foot": "us_ft", "us survey feet": "us_ft",
    "foot_us": "us_ft", "us-ft": "us_ft", "survey foot": "us_ft",
    "in": "in", "inch": "in", "inches": "in",
}

UNITS = tuple(_TO_METERS)


def normalize(unit):
    """Return the canonical short name for a unit name or alias."""
    key = str(unit).strip().lower()
    if key in _ALIASES:
        return _ALIASES[key]
    raise ValueError(
        "Unknown unit '{}'. Use one of: {}.".format(unit, ", ".join(UNITS))
    )


def to_meters(unit):
    """Length of one `unit` in metres."""
    return _TO_METERS[normalize(unit)]


def factor(from_unit, to_unit):
    """Multiply a length in `from_unit` by this to get it in `to_unit`."""
    return to_meters(from_unit) / to_meters(to_unit)


def cad_factor(from_unit, to_unit):
    """Like `factor`, but for numbers stored in CAD/Rhino documents.

    CAD and Rhino have no US-survey-foot unit, so State Plane US-foot values are
    stored in "feet" drawings unchanged. Between ``us_ft`` and ``ft`` the
    numbers therefore carry over as-is (factor 1). All other pairs convert
    normally.
    """
    a, b = normalize(from_unit), normalize(to_unit)
    if {a, b} == {"us_ft", "ft"}:
        return 1.0
    return factor(a, b)
