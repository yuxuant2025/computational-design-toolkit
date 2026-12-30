import pytest

from geobridge import attribute_map as am
from geobridge.layer import Layer, feature


# ------------------------------------------------------------ classification


def test_categorical_classes_are_sorted_unique_values():
    c = am.classify(["AE", "X", "AE", None, "VE"], method="categorical")
    assert c.labels == ["AE", "VE", "X"]
    assert c.index == [0, 2, 0, None, 1]


def test_equal_interval_breaks_span_the_range_evenly():
    c = am.classify(list(range(11)), method="equal", classes=5)
    assert c.breaks == pytest.approx([0, 2, 4, 6, 8, 10])


def test_maximum_value_falls_in_the_last_class():
    c = am.classify(list(range(11)), method="equal", classes=5)
    assert c.index[-1] == 4 and c.index[0] == 0


def test_quantile_classes_hold_roughly_equal_counts():
    c = am.classify(list(range(1, 13)), method="quantile", classes=4)
    counts = [c.index.count(i) for i in range(4)]
    assert counts == [3, 3, 3, 3]


def test_natural_breaks_find_obvious_clusters():
    vals = [1, 2, 3, 10, 11, 12, 20, 21, 22]
    c = am.classify(vals, method="jenks", classes=3)
    assert c.index == [0, 0, 0, 1, 1, 1, 2, 2, 2]


def test_auto_uses_categories_for_text_and_classes_for_numbers():
    assert am.classify(["a", "b"]).kind == "categorical"
    assert am.classify([1.0, 5.0, 9.0, 2.0, 7.0, 3.0]).kind == "numeric"


def test_numeric_field_with_few_distinct_values_is_treated_as_categories():
    c = am.classify([1, 2, 1, 2, 2])
    assert c.kind == "categorical" and c.labels == ["1", "2"]


def test_class_count_shrinks_to_the_number_of_distinct_values():
    c = am.classify([1, 1, 2, 2, 3, 3], method="quantile", classes=5)
    assert len(c.labels) <= 3


def test_missing_and_non_numeric_values_get_no_class_in_numeric_mode():
    c = am.classify([1, None, 5, "n/a", 9], method="equal", classes=2)
    assert c.index[1] is None and c.index[3] is None


def test_numeric_labels_show_ranges():
    c = am.classify([0, 10], method="equal", classes=2)
    assert c.labels == ["0 – 5", "5 – 10"]


def test_unknown_method_is_rejected():
    with pytest.raises(ValueError, match="method"):
        am.classify([1, 2, 3], method="magic")


# -------------------------------------------------------------------- colour


def test_ramp_endpoints_are_used_for_first_and_last_class():
    cols = am.ramp_colors("water", 5)
    assert cols[0] == am.hex_to_rgb(am.RAMPS["water"][0])
    assert cols[-1] == am.hex_to_rgb(am.RAMPS["water"][-1])


def test_categorical_palette_gives_distinct_colours_beyond_its_length():
    cols = am.categorical_colors(20)
    assert len(set(cols)) == 20


def test_unknown_ramp_is_rejected():
    with pytest.raises(ValueError, match="ramp"):
        am.ramp_colors("rainbow", 3)


# --------------------------------------------------------------------- style


def _layer(values):
    return Layer([feature(None, {"zone": v}) for v in values], epsg=4326)


def test_style_gives_each_feature_a_colour_and_builds_a_legend_with_counts():
    s = am.style(_layer(["AE", "X", "AE"]), "zone")
    assert s.colors[0] == s.colors[2] != s.colors[1]
    assert [(e.label, e.count) for e in s.legend] == [("AE", 2), ("X", 1)]


def test_features_without_a_value_are_grey_and_listed_as_no_data():
    s = am.style(_layer(["AE", None]), "zone")
    assert s.colors[1] == am.hex_to_rgb(am.NO_DATA)
    assert s.legend[-1].label == "No data" and s.legend[-1].count == 1


def test_style_reports_a_missing_field():
    with pytest.raises(ValueError, match="nope"):
        am.style(_layer(["AE"]), "nope")


def test_numeric_values_are_returned_for_extrusion():
    s = am.style(Layer([feature(None, {"d": v}) for v in (1.5, None, 3)]), "d", method="equal")
    assert s.values == [1.5, None, 3.0]


# ------------------------------------------------- natural breaks optimality


def _ssd(groups):
    total = 0.0
    for g in groups:
        m = sum(g) / len(g)
        total += sum((x - m) ** 2 for x in g)
    return total


def _brute_force_best(values, k):
    import itertools
    v = sorted(values)
    best = None
    for cuts in itertools.combinations(range(1, len(v)), k - 1):
        bounds = (0,) + cuts + (len(v),)
        s = _ssd([v[a:b] for a, b in zip(bounds, bounds[1:])])
        best = s if best is None else min(best, s)
    return best


@pytest.mark.parametrize("seed", range(15))
def test_natural_breaks_minimise_within_class_variance(seed):
    import random
    rng = random.Random(seed)
    values = [round(rng.uniform(0, 100), 2) for _ in range(rng.randint(6, 11))]
    k = rng.randint(2, 4)
    c = am.classify(values, method="jenks", classes=k)
    groups = [[v for v, i in zip(values, c.index) if i == j] for j in range(len(c.labels))]
    assert _ssd([g for g in groups if g]) == pytest.approx(_brute_force_best(values, len(c.labels)), abs=1e-6)


# ------------------------------------------------------- text-stored numbers


def test_parse_numbers_turns_numeric_text_into_numbers():
    assert am.parse_numbers(["1.5", "3", "", "abc", None, "-2e3", "1,200"]) == [1.5, 3.0, None, "abc", None, -2000.0, 1200.0]


def test_style_can_read_numbers_stored_as_text():
    layer = Layer([feature(None, {"d": v}) for v in ("1", "4", "9", "16", "25", "36", "")])
    s = am.style(layer, "d", parse_text_numbers=True)
    assert s.classification.kind == "numeric"
    assert s.values[0] == 1.0 and s.values[-1] is None
