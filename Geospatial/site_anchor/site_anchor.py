#! python3
"""Site Anchor for Rhino 8: link model space to State Plane, then move geometry between them.

Run from Rhino 8: ScriptEditor > open this file > Run (or `_-ScriptEditor _Run "<path>"`).

Options
-------
Set          Enter the project base point's State Plane coordinates and model north bearing.
Calibrate    Fit the anchor from two or more matching points (model vs State Plane).
ToStatePlane Move selected objects from model space to State Plane coordinates (for CAD).
ToModel      Move selected objects from State Plane coordinates into model space.
Report       Show the State Plane (and lon/lat) coordinates of a picked point.
Show         Print the current anchor.
SaveFile     Save the anchor to a .json file to share with the team.
LoadFile     Load an anchor from a .json file.
Clear        Remove the anchor from this document.
"""

import os
import sys

try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _HERE = os.getcwd()
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import rhinoscriptsyntax as rs  # noqa: E402
import scriptcontext as sc  # noqa: E402

import geobridge_rhino as gr  # noqa: E402
from geobridge import crs, units  # noqa: E402
from geobridge.anchor import SiteAnchor  # noqa: E402

OPTIONS = ["Set", "Calibrate", "ToStatePlane", "ToModel", "Report", "Show", "SaveFile", "LoadFile", "Clear"]


def _ask_epsg(current=None):
    code = rs.GetInteger("EPSG code of the State Plane zone (0 = none; e.g. 2263 NY Long Island ftUS)",
                         current or 0, 0)
    if code is None:
        return False, None
    if code == 0:
        return True, None
    try:
        zone = crs.get(code)
    except ValueError as e:
        rs.MessageBox(str(e), 0, "Site Anchor")
        return False, None
    print("Using {} ({}).".format(zone.name, zone.unit))
    return True, code


def _ask_crs_unit(epsg):
    if epsg:
        return crs.get(epsg).unit
    choice = rs.ListBox(["us_ft (US survey foot)", "ft (international foot)", "m (metre)"],
                        "Unit of the State Plane coordinates", "Site Anchor")
    return choice.split()[0] if choice else None


def cmd_set(existing):
    ok, epsg = _ask_epsg(existing.epsg if existing else None)
    if not ok:
        return
    crs_unit = _ask_crs_unit(epsg)
    if not crs_unit:
        return
    d = existing
    e = rs.GetReal("Base point easting ({})".format(crs_unit), d.base_e if d else 0.0)
    n = rs.GetReal("Base point northing ({})".format(crs_unit), d.base_n if d else 0.0) if e is not None else None
    z = rs.GetReal("Base point elevation ({})".format(crs_unit), d.base_z if d else 0.0) if n is not None else None
    b = rs.GetReal("Model north bearing, degrees clockwise from grid north",
                   d.north_bearing_deg if d else 0.0) if z is not None else None
    if b is None:
        return
    name = rs.GetString("Anchor name (optional)", d.name if d and d.name else "") or ""
    anchor = SiteAnchor(e, n, z, b, gr.model_unit(), crs_unit, epsg=epsg, name=name)
    gr.set_anchor(anchor)
    print(gr.describe_anchor(anchor))


def _parse_xyz(text):
    vals = [float(v) for v in text.replace(";", ",").split(",") if v.strip()]
    if len(vals) not in (2, 3):
        raise ValueError("Type E,N or E,N,Z")
    return tuple(vals)


def cmd_calibrate(existing):
    ok, epsg = _ask_epsg(existing.epsg if existing else None)
    if not ok:
        return
    crs_unit = _ask_crs_unit(epsg)
    if not crs_unit:
        return
    mode = rs.ListBox(["Type State Plane coordinates", "Pick points on CAD geometry already in State Plane"],
                      "How will you give the State Plane coordinates?", "Site Anchor")
    if not mode:
        return
    pick_cad = mode.startswith("Pick")
    model_pts, crs_pts = [], []
    while True:
        i = len(model_pts) + 1
        msg = "Model point {} (Enter to finish)".format(i) if i > 2 else "Model point {}".format(i)
        mp = rs.GetPoint(msg)
        if mp is None:
            break
        if pick_cad:
            cp = rs.GetPoint("Same point on the State Plane (CAD) geometry")
            if cp is None:
                break
            # CAD geometry carries State Plane numbers in document units.
            f = units.cad_factor(gr.model_unit(), crs_unit)
            cp = (cp.X * f, cp.Y * f, cp.Z * f)
        else:
            text = rs.GetString("State Plane E,N[,Z] of model point {} ({})".format(i, crs_unit))
            if not text:
                break
            try:
                cp = _parse_xyz(text)
            except ValueError as e:
                print(e)
                continue
        model_pts.append((mp.X, mp.Y, mp.Z))
        crs_pts.append(cp)
    if len(model_pts) < 2:
        print("Calibration needs at least two point pairs.")
        return
    fit = SiteAnchor.fit(model_pts, crs_pts, gr.model_unit(), crs_unit, epsg=epsg,
                         name=existing.name if existing else "")
    report = [gr.describe_anchor(fit.anchor),
              "Residuals ({}): {}".format(crs_unit, ", ".join("{:.4f}".format(r) for r in fit.residuals)),
              "RMS: {:.4f} {}".format(fit.rms, crs_unit)] + ["WARNING: " + w for w in fit.warnings]
    print("\n".join(report))
    if rs.MessageBox("\n".join(report) + "\n\nSave this anchor?", 4, "Site Anchor") == 6:
        gr.set_anchor(fit.anchor)
        print("Anchor saved.")


def _move(anchor, to_state_plane):
    ids = rs.GetObjects("Select objects to move {}".format("to State Plane" if to_state_plane else "into model space"),
                        preselect=True)
    if not ids:
        return
    copy = rs.GetString("Keep originals?", "No", ["No", "Yes"]) == "Yes"
    m = anchor.to_crs_matrix() if to_state_plane else anchor.to_model_matrix()
    if to_state_plane:
        # Result: State Plane numbers expressed in document units, the way CAD stores them
        # (US survey feet sit unchanged in a feet document).
        f = units.cad_factor(anchor.crs_unit, gr.model_unit())
        m = [[v * f for v in row] for row in m[:3]] + [m[3]]
    else:
        # Input: State Plane numbers in document units -> CRS units first.
        f = units.cad_factor(gr.model_unit(), anchor.crs_unit)
        m = [[row[0] * f, row[1] * f, row[2] * f, row[3]] for row in m[:3]] + [m[3]]
    rs.TransformObjects(ids, gr.to_transform(m), copy)
    rs.ZoomExtents()
    print("{} {} object(s).".format("Copied" if copy else "Moved", len(ids)))
    if to_state_plane:
        print("Coordinates now read as State Plane values. Use Export Selected to send them to CAD.")


def cmd_report(anchor):
    p = rs.GetPoint("Point to report")
    if p is None:
        return
    e, n, z = anchor.to_crs(p.X, p.Y, p.Z)
    lines = ["State Plane: E {:,.4f}  N {:,.4f}  Z {:,.4f} ({})".format(e, n, z, anchor.crs_unit)]
    if anchor.epsg:
        lon, lat = crs.get(anchor.epsg).inverse(e, n)
        lines.append("Longitude/latitude: {:.8f}, {:.8f}".format(lon, lat))
    print("\n".join(lines))
    rs.MessageBox("\n".join(lines), 0, "Site Anchor")


def main():
    anchor = gr.get_anchor()
    if anchor:
        print(gr.describe_anchor(anchor))
    else:
        print("No site anchor in this document yet. Use Set or Calibrate.")
    choice = rs.GetString("Site Anchor", "Show", OPTIONS)
    if not choice or choice not in OPTIONS:
        return
    if choice in ("ToStatePlane", "ToModel", "Report", "SaveFile") and anchor is None:
        rs.MessageBox("Set or calibrate a site anchor first.", 0, "Site Anchor")
        return
    if choice == "Set":
        cmd_set(anchor)
    elif choice == "Calibrate":
        cmd_calibrate(anchor)
    elif choice == "ToStatePlane":
        _move(anchor, True)
    elif choice == "ToModel":
        _move(anchor, False)
    elif choice == "Report":
        cmd_report(anchor)
    elif choice == "Show":
        rs.MessageBox(gr.describe_anchor(anchor) if anchor else "No anchor set.", 0, "Site Anchor")
    elif choice == "SaveFile":
        path = rs.SaveFileName("Save site anchor", "Site anchor (*.json)|*.json||", None, "site_anchor.json")
        if path:
            with open(path, "w") as f:
                f.write(anchor.to_json())
            print("Saved", path)
    elif choice == "LoadFile":
        path = rs.OpenFileName("Load site anchor", "Site anchor (*.json)|*.json||")
        if path:
            with open(path) as f:
                loaded = SiteAnchor.from_json(f.read())
            if loaded.model_unit != gr.model_unit():
                print("Note: the anchor was made in {} and this document is in {}. Unit conversion "
                      "is handled automatically.".format(loaded.model_unit, gr.model_unit()))
                loaded = SiteAnchor(**dict(loaded.to_dict(), model_unit=gr.model_unit()))
            gr.set_anchor(loaded)
            print(gr.describe_anchor(loaded))
    elif choice == "Clear":
        gr.clear_anchor()
        print("Anchor removed.")
    sc.doc.Views.Redraw()


if __name__ == "__main__":
    main()
