"""GIS Import: Grasshopper (Rhino 8 Python 3 Script component).

Paste this code into a Python 3 Script component and create these inputs and
outputs.

Inputs
    path               str                   .geojson, .json (GeoJSON or ArcGIS JSON) or .shp file.
    epsg               int (optional)        EPSG code of the file, when it does not declare one.
    anchor_json        str (optional)        Anchor JSON. Empty: use the anchor saved in the Rhino
                                             document (set with site_anchor.py).
    surfaces           bool (optional)       True: polygons as planar surfaces with holes.
                                             False/empty: boundary curves.
    geospatial_folder  str (optional)        Toolkit Geospatial folder, if the .gh is saved elsewhere.

Outputs
    geometry   Tree: one branch per feature, in model space.
    fields     Attribute names.
    values     Tree: one branch per feature, values in the order of `fields`.
    source     EPSG code used for the file.
    anchor     Anchor JSON used.
    messages   Notes and warnings from the reader.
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

from Grasshopper import DataTree  # noqa: E402
from Grasshopper.Kernel.Data import GH_Path  # noqa: E402

import geobridge_rhino as gr  # noqa: E402
from geobridge import convert, readers  # noqa: E402
from geobridge.anchor import SiteAnchor  # noqa: E402
from geobridge.layer import fields as layer_fields  # noqa: E402
from geobridge.layer import iter_parts  # noqa: E402

_path = globals().get("path")
if not _path or not os.path.exists(_path):
    raise RuntimeError("Connect a valid file path.")

_layer = readers.read(_path)
messages = list(_layer.warnings)
source = globals().get("epsg") or _layer.epsg
if not source:
    raise RuntimeError("The file's coordinate system is unknown. Connect its EPSG code to `epsg`.")

_json = globals().get("anchor_json")
_anchor = SiteAnchor.from_json(_json) if _json else gr.get_anchor()
if _anchor is None:
    raise RuntimeError("No anchor: connect anchor_json or set one in the document with site_anchor.py.")
if _anchor.model_unit != gr.model_unit():
    _anchor = SiteAnchor(**dict(_anchor.to_dict(), model_unit=gr.model_unit()))

_model = convert.layer_to_model(_layer, _anchor, src_epsg=source)
_tol = gr.tolerance()
_surfaces = bool(globals().get("surfaces"))

fields = layer_fields(_layer)
geometry = DataTree[object]()
values = DataTree[object]()
for i, f in enumerate(_model.features):
    p = GH_Path(i)
    for kind, data in iter_parts(f["geometry"]):
        for g in gr.part_to_geometry(kind, data, _surfaces, _tol):
            geometry.Add(g, p)
    for name in fields:
        v = f["properties"].get(name)
        values.Add("" if v is None else v, p)

anchor = _anchor.to_json()
