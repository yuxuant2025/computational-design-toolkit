"""Site Anchor: Grasshopper (Rhino 8 Python 3 Script component).

Paste this code into a Python 3 Script component and create these inputs and
outputs (right-click the component > zoom in to add/rename parameters).

Inputs
    geometry           GeometryBase, list access   Geometry to move.
    to_state_plane     bool                        True: model -> State Plane. False: State Plane -> model.
    anchor_json        str (optional)              Anchor from a .json file or another component.
                                                   Empty: use the anchor saved in the Rhino document
                                                   (set with site_anchor.py).
    geospatial_folder  str (optional)              Path to the toolkit's Geospatial folder. Not needed
                                                   when the .gh file is saved inside that folder.

Outputs
    moved              Moved copies of the geometry.
    anchor             The anchor used, as JSON (connect to other geobridge components).
    info               Description of the anchor.
"""

import os
import sys


def _toolkit_root(folder=None):
    candidates = [folder] if folder else []
    try:
        path = ghenv.Component.OnPingDocument().FilePath  # noqa: F821 (provided by Grasshopper)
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

import geobridge_rhino as gr  # noqa: E402
from geobridge import units  # noqa: E402
from geobridge.anchor import SiteAnchor  # noqa: E402

_json = globals().get("anchor_json")
_anchor = SiteAnchor.from_json(_json) if _json else gr.get_anchor()
if _anchor is None:
    raise RuntimeError("No anchor: connect anchor_json or set one in the document with site_anchor.py.")

_doc_unit = gr.model_unit()
if _anchor.model_unit != _doc_unit:
    _anchor = SiteAnchor(**dict(_anchor.to_dict(), model_unit=_doc_unit))

if globals().get("to_state_plane"):
    _m = _anchor.to_crs_matrix()
    _f = units.cad_factor(_anchor.crs_unit, _doc_unit)
    _m = [[v * _f for v in row] for row in _m[:3]] + [_m[3]]
else:
    _m = _anchor.to_model_matrix()
    _f = units.cad_factor(_doc_unit, _anchor.crs_unit)
    _m = [[row[0] * _f, row[1] * _f, row[2] * _f, row[3]] for row in _m[:3]] + [_m[3]]
_xf = gr.to_transform(_m)

moved = []
for g in (globals().get("geometry") or []):
    if g is None:
        continue
    d = g.Duplicate()
    d.Transform(_xf)
    moved.append(d)

anchor = _anchor.to_json()
info = gr.describe_anchor(_anchor)
