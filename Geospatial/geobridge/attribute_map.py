"""Thematic styling: colour features by any attribute and build a legend.

Text fields are shown as categories. Number fields are grouped into classes
by equal interval, quantile or natural breaks (Fisher-Jenks). Colours come
from the toolkit's palette: sequential ramps for numbers, a qualitative set
for categories, grey for missing values.
"""

import bisect
import colorsys
import math
import re
from dataclasses import dataclass, field
from typing import List, Optional

from .layer import fields as layer_fields

RAMPS = {
    "terrain": ["#F1EEDC", "#D8CCA4", "#B49F6C", "#8A7A52", "#5C5034"],
    "water": ["#E6F1F4", "#A9D0DC", "#6BA9BF", "#3D7F96", "#1D5470"],
    "vegetation": ["#EEF3E6", "#C5D8B4", "#94B98A", "#5E8C61", "#35573A"],
}
CATEGORICAL = ["#3D7F96", "#8A7A52", "#5E8C61", "#B8863B", "#C2553A", "#6B5B95", "#4A6670", "#9C6B8E"]
NO_DATA = "#BDBDBD"
METHODS = ("auto", "categorical", "equal", "quantile", "jenks")


@dataclass
class Classification:
    kind: str                      # "categorical" or "numeric"
    method: str
    labels: List[str]
    index: List[Optional[int]]     # class of each input value, None when missing
    breaks: Optional[List[float]] = None


@dataclass
class LegendEntry:
    label: str
    color: tuple
    count: int


@dataclass
class Style:
    field: str
    classification: Classification
    colors: List[tuple]            # (r, g, b) per feature
    legend: List[LegendEntry] = field(default_factory=list)
    values: List[Optional[float]] = field(default_factory=list)


# ------------------------------------------------------------------ helpers


def _number(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else None
    return None


def _fmt(x):
    if abs(x - round(x)) < 1e-9:
        return "{:d}".format(int(round(x)))
    return "{:.2f}".format(x).rstrip("0").rstrip(".")


_THOUSANDS = re.compile(r"^[-+]?\d{1,3}(,\d{3})+(\.\d+)?$")


def parse_numbers(values):
    """Convert numeric text ("21.5", "1,200", "-2e3") to floats; blank text to None.

    Rhino user text stores every attribute as text, so imported numbers come
    back as strings. Other text is left unchanged.
    """
    out = []
    for v in values:
        if isinstance(v, str):
            s = v.strip()
            if not s:
                out.append(None)
                continue
            if _THOUSANDS.match(s):
                s = s.replace(",", "")
            try:
                out.append(float(s))
            except ValueError:
                out.append(v)
        else:
            out.append(v)
    return out


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ---------------------------------------------------------- classification


def classify(values, method="auto", classes=5):
    """Assign each value to a class. See module docstring for the methods."""
    if method not in METHODS:
        raise ValueError("Unknown method '{}'. Use one of: {}.".format(method, ", ".join(METHODS)))
    present = [v for v in values if v is not None and v != ""]
    nums = [_number(v) for v in present]
    numeric = bool(present) and all(n is not None for n in nums)

    if method == "auto":
        if not numeric or len(set(nums)) <= classes:
            method = "categorical"
        else:
            method = "jenks" if len(nums) <= 1000 else "quantile"

    if method == "categorical":
        return _categorical(values)
    return _numeric(values, method, classes)


def _categorical(values):
    keys = {}
    for v in values:
        if v is None or v == "":
            continue
        n = _number(v)
        keys[str(v)] = (0, n, "") if n is not None else (1, 0.0, str(v))
    labels = sorted(keys, key=lambda k: keys[k])
    pos = {k: i for i, k in enumerate(labels)}
    index = [None if (v is None or v == "") else pos[str(v)] for v in values]
    return Classification("categorical", "categorical", labels, index)


def _numeric(values, method, classes):
    nums = [_number(v) for v in values]
    valid = sorted(n for n in nums if n is not None)
    if not valid:
        return Classification("numeric", method, [], [None] * len(values), [])
    k = max(1, min(int(classes), len(set(valid))))
    lo, hi = valid[0], valid[-1]
    if method == "equal":
        breaks = [lo + (hi - lo) * i / k for i in range(k + 1)]
    elif method == "quantile":
        n = len(valid)
        breaks = [lo] + [valid[int(math.ceil(i * n / k)) - 1] for i in range(1, k)] + [hi]
    else:
        breaks = [lo] + _jenks_upper_bounds(valid, k)
    # Drop duplicate breaks (possible with quantiles on repeated values).
    dedup = [breaks[0]]
    for b in breaks[1:]:
        if b > dedup[-1]:
            dedup.append(b)
    breaks = dedup if len(dedup) > 1 else [lo, hi]
    uppers = breaks[1:]
    last = len(uppers) - 1
    index = [None if n is None else min(bisect.bisect_left(uppers, n), last) for n in nums]
    labels = ["{} – {}".format(_fmt(breaks[i]), _fmt(breaks[i + 1])) for i in range(len(uppers))]
    return Classification("numeric", method, labels, index, breaks)


def _jenks_upper_bounds(data, k):
    """Fisher-Jenks natural breaks on sorted `data`: upper bound of each class."""
    n = len(data)
    inf = float("inf")
    lower = [[0] * (k + 1) for _ in range(n + 1)]
    var = [[inf] * (k + 1) for _ in range(n + 1)]
    for j in range(1, k + 1):
        lower[1][j] = 1
        var[1][j] = 0.0
    for l in range(2, n + 1):
        s1 = s2 = w = 0.0
        for m in range(1, l + 1):
            i3 = l - m + 1
            val = data[i3 - 1]
            s2 += val * val
            s1 += val
            w += 1
            v = s2 - (s1 * s1) / w
            i4 = i3 - 1
            if i4 != 0:
                for j in range(2, k + 1):
                    if var[l][j] >= v + var[i4][j - 1]:
                        lower[l][j] = i3
                        var[l][j] = v + var[i4][j - 1]
        lower[l][1] = 1
        var[l][1] = v
    uppers = [0.0] * k
    uppers[k - 1] = data[-1]
    idx = n
    for j in range(k, 1, -1):
        idx = lower[idx][j] - 1
        uppers[j - 2] = data[idx - 1]
    return uppers


# ------------------------------------------------------------------ colours


def ramp_colors(name, n):
    """`n` colours sampled evenly along a named sequential ramp (light -> dark)."""
    if name not in RAMPS:
        raise ValueError("Unknown ramp '{}'. Use one of: {}.".format(name, ", ".join(RAMPS)))
    stops = [hex_to_rgb(h) for h in RAMPS[name]]
    if n <= 0:
        return []
    if n == 1:
        return [stops[len(stops) // 2]]
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(stops) - 1)
        a = min(int(t), len(stops) - 2)
        f = t - a
        out.append(tuple(int(round(stops[a][c] + (stops[a + 1][c] - stops[a][c]) * f)) for c in range(3)))
    return out


def categorical_colors(n):
    """`n` distinct colours: the toolkit palette first, then evenly spread hues."""
    out = [hex_to_rgb(h) for h in CATEGORICAL[:n]]
    hue = 0.07
    while len(out) < n:
        hue = (hue + 0.618033988749895) % 1.0
        rgb = tuple(int(round(c * 255)) for c in colorsys.hls_to_rgb(hue, 0.45, 0.45))
        if rgb not in out:
            out.append(rgb)
    return out


# -------------------------------------------------------------------- style


def style(layer, field_name, method="auto", classes=5, ramp="terrain", parse_text_numbers=False):
    """Colour every feature of `layer` by `field_name` and build its legend.

    Set `parse_text_numbers` when values come from Rhino user text.
    """
    available = layer_fields(layer)
    if field_name not in available:
        raise ValueError("Field '{}' not found. Available fields: {}.".format(
            field_name, ", ".join(available) or "(none)"))
    raw = [f["properties"].get(field_name) for f in layer.features]
    if parse_text_numbers:
        raw = parse_numbers(raw)
    c = classify(raw, method=method, classes=classes)
    palette = categorical_colors(len(c.labels)) if c.kind == "categorical" else ramp_colors(ramp, len(c.labels))
    grey = hex_to_rgb(NO_DATA)
    colors = [grey if i is None else palette[i] for i in c.index]
    legend = [LegendEntry(label, palette[i], c.index.count(i)) for i, label in enumerate(c.labels)]
    missing = c.index.count(None)
    if missing:
        legend.append(LegendEntry("No data", grey, missing))
    return Style(field_name, c, colors, legend, [_number(v) for v in raw])
