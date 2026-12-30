"""Attribute Map: Grasshopper (Rhino 8 Python 3 Script component).

Paste this code into a Python 3 Script component and create these inputs and
outputs. Connect `fields` and `values` straight from the GIS Import component,
then feed `colors` to a Custom Preview together with the imported geometry.

Inputs
    fields             str, list access        Attribute names.
    values             Tree                    One branch per feature, values in the order of `fields`.
    field              str                     The attribute to map.
    method             str (optional)          auto, categorical, jenks, quantile or equal. Default auto.
    classes            int (optional)          Number of classes for number fields. Default 5.
    ramp               str (optional)          terrain, water or vegetation. Default terrain.
    geospatial_folder  str (optional)          Toolkit Geospatial folder, if the .gh is saved elsewhere.

Outputs
    colors          One colour per feature (System.Drawing.Color).
    class_index     Class of each feature (-1 = no data).
    numbers         Numeric value of each feature (None when not a number), e.g. for extrusion.
    legend_labels   Legend text, with counts.
    legend_colors   Legend colours.
"""

import os
import sys


def _toolkit_root(folder=None):
    candidates = [folder] if folder else []
    try:
        path = ghenv.Component.OnPingDocument().FilePath  # noqa: F821
        d = os.path.dirname(path) if path else None
        for _ in range(4):
            if not d:
                break
            candidates += [d, os.path.join(d, "Geospatial")]
            d = os.path.dirname(d)
    except Exception:
        pass
    for c in candidates:
        if c and os.path.isdir(os.path.join(c, "geobridge")):
            return c
    raise RuntimeError("Set geospatial_folder to the toolkit's Geospatial folder (the one containing 'geobridge').")


_root = _toolkit_root(globals().get("geospatial_folder"))
if _root not in sys.path:
    sys.path.insert(0, _root)

from System.Drawing import Color  # noqa: E402

from geobridge import attribute_map as am  # noqa: E402
from geobridge.layer import Layer, feature  # noqa: E402

_names = list(globals().get("fields") or [])
_tree = globals().get("values")
_branches = [list(b) for b in _tree.Branches] if _tree is not None and _tree.BranchCount else []
_layer = Layer([feature(None, dict(zip(_names, b))) for b in _branches])

_style = am.style(
    _layer, globals().get("field"),
    method=globals().get("method") or "auto",
    classes=globals().get("classes") or 5,
    ramp=globals().get("ramp") or "terrain",
    parse_text_numbers=True,
)

colors = [Color.FromArgb(*c) for c in _style.colors]
class_index = [-1 if i is None else i for i in _style.classification.index]
numbers = _style.values
legend_labels = ["{} ({})".format(e.label, e.count) for e in _style.legend]
legend_colors = [Color.FromArgb(*e.color) for e in _style.legend]
