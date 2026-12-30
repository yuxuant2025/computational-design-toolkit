"""GIS Export: Grasshopper (Rhino 8 Python 3 Script component).

Paste this code into a Python 3 Script component and create these inputs and
outputs.

Inputs
    geometry           GeometryBase, list access   Points, curves, hatches, surfaces or breps.
    fields             str, list access (optional) Attribute names.
    values             Tree (optional)             One branch per geometry item, values in the order
                                                   of `fields` (the shape gis_import_gh.py outputs).
    state_plane        bool (optional)             True: write in the anchor's State Plane zone.
                                                   False/empty: longitude/latitude (standard GeoJSON).
    path               str (optional)              File to write. Empty: only output the text.
    write              bool                        Set True (e.g. with a Button) to write the file.
    anchor_json        str (optional)              Anchor JSON. Empty: the document's anchor.
    geospatial_folder  str (optional)              Toolkit Geospatial folder, if the .gh is saved elsewhere.

Outputs
    geojson    The GeoJSON text.
    info       Summary.
"""

import os
import sys


def _toolkit_root(folder=None):
    candidates = [folder] if folder else []
    try:
        path_ = ghenv.Component.OnPingDocument().FilePath  # noqa: F821
        d = os.path.dirname(path_) if path_ else None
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
from geobridge import convert, writers  # noqa: E402
from geobridge.anchor import SiteAnchor  # noqa: E402
from geobridge.layer import Layer, feature  # noqa: E402

_json = globals().get("anchor_json")
_anchor = SiteAnchor.from_json(_json) if _json else gr.get_anchor()
if _anchor is None or _anchor.epsg is None:
    raise RuntimeError("Need an anchor with an EPSG code (anchor_json input or site_anchor.py).")
if _anchor.model_unit != gr.model_unit():
    _anchor = SiteAnchor(**dict(_anchor.to_dict(), model_unit=gr.model_unit()))

_names = list(globals().get("fields") or [])
_tree = globals().get("values")
_branches = [list(b) for b in _tree.Branches] if _tree is not None and _tree.BranchCount else []

_feats, _skipped = [], 0
for i, g in enumerate(globals().get("geometry") or []):
    gj = gr.geometry_to_geojson(g) if g is not None else None
    if gj is None:
        _skipped += 1
        continue
    props = {}
    if i < len(_branches):
        props = {n: v for n, v in zip(_names, _branches[i])}
    _feats.append(feature(gj, props))

_dst = _anchor.epsg if globals().get("state_plane") else 4326
_out = convert.model_to_layer(Layer(_feats), _anchor, dst_epsg=_dst)
geojson = writers.write_geojson(_out)

_path = globals().get("path")
if globals().get("write") and _path:
    with open(_path, "w", encoding="utf-8") as fh:
        fh.write(geojson)
info = "{} feature(s), EPSG:{}{}{}".format(
    len(_feats), _dst, ", skipped {}".format(_skipped) if _skipped else "",
    ", written to " + _path if globals().get("write") and _path else "")
