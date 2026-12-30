"""Draw the example figure used in the Geospatial READMEs.

Runs the synthetic example data through geobridge (read -> site anchor ->
model space -> attribute map) and draws the result as an SVG. Every
coordinate and colour in the figure is computed by geobridge; this script only
draws it. No third-party packages needed.

    python tools/render_example_figure.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from geobridge import attribute_map as am  # noqa: E402
from geobridge import convert, readers  # noqa: E402
from geobridge.anchor import SiteAnchor  # noqa: E402
from geobridge.layer import iter_parts  # noqa: E402

EX = os.path.join(ROOT, "examples")
OUT = os.path.join(ROOT, "attribute_map", "images", "attribute_map_example.svg")

W, H = 1200, 700
PANEL = 540          # px per map panel
EXTENT = 1100.0      # model feet shown either side of the origin


def load(name, anchor):
    return convert.layer_to_model(readers.read(os.path.join(EX, name)), anchor)


def to_px(p, ox):
    s = PANEL / (2 * EXTENT)
    return (ox + PANEL / 2 + p[0] * s, 80 + PANEL / 2 - p[1] * s)


def path_d(rings, ox):
    d = []
    for ring in rings:
        pts = [to_px(p, ox) for p in ring]
        d.append("M" + " L".join("{:.1f},{:.1f}".format(*q) for q in pts) + " Z")
    return " ".join(d)


def rgb(c):
    return "rgb({},{},{})".format(*c)


def panel(layer, style, ox, title, overlay):
    out = ['<g>', '<text x="{}" y="62" class="h">{}</text>'.format(ox, title),
           '<clipPath id="c{0}"><rect x="{0}" y="80" width="{1}" height="{1}"/></clipPath>'.format(ox, PANEL),
           '<rect x="{}" y="80" width="{}" height="{}" fill="#FFFFFF" stroke="#D5D2C6"/>'.format(ox, PANEL, PANEL),
           '<g clip-path="url(#c{})">'.format(ox)]
    for f, col in zip(layer.features, style.colors):
        for kind, data in iter_parts(f["geometry"]):
            if kind == "polygon":
                out.append('<path d="{}" fill="{}" fill-rule="evenodd" stroke="#FFFFFF" stroke-width="1"/>'.format(
                    path_d(data, ox), rgb(col)))
    out += overlay(ox)
    out.append("</g>")
    ly = 80 + PANEL + 28
    for i, e in enumerate(style.legend):
        x = ox
        y = ly + i * 22
        out.append('<rect x="{}" y="{}" width="14" height="14" fill="{}" stroke="#8A9599" stroke-width="0.5"/>'.format(x, y - 11, rgb(e.color)))
        out.append('<text x="{}" y="{}" class="l">{} ({})</text>'.format(x + 20, y, e.label, e.count))
    out.append("</g>")
    return out


def main():
    with open(os.path.join(EX, "synthetic_site_anchor.json")) as f:
        anchor = SiteAnchor.from_json(f.read())
    flood = load("synthetic_floodplain.geojson", anchor)
    soils = load("synthetic_soils_esri.json", anchor)
    stream = load("synthetic_stream.shp", anchor)
    sensors = load("synthetic_soil_moisture.shp", anchor)

    soil_style = am.style(soils, "HYD_GROUP")
    flood_style = am.style(flood, "ZONE_SUBTY")
    # Recolour the categories on the water ramp, darkest = most hazardous.
    hazard = ["0.2 PCT ANNUAL CHANCE FLOOD HAZARD", "FLOODWAY FRINGE", "FLOODWAY"]
    water = dict(zip(hazard, am.ramp_colors("water", 3)))
    flood_style.colors = [water[f["properties"]["ZONE_SUBTY"]] for f in flood.features]
    for e in flood_style.legend:
        e.color = water[e.label]
    vwc = am.style(sensors, "VWC_PCT", method="equal", classes=4, ramp="water")

    def stream_and_sensors(ox):
        g = []
        for f in stream.features:
            for kind, pts in iter_parts(f["geometry"]):
                d = "M" + " L".join("{:.1f},{:.1f}".format(*to_px(p, ox)) for p in pts)
                g.append('<path d="{}" fill="none" stroke="#1D5470" stroke-width="2.5"/>'.format(d))
        for f, col in zip(sensors.features, vwc.colors):
            for kind, p in iter_parts(f["geometry"]):
                x, y = to_px(p, ox)
                g.append('<circle cx="{:.1f}" cy="{:.1f}" r="6" fill="{}" stroke="#1F2A2E"/>'.format(x, y, rgb(col)))
        x, y = to_px((0, 0), ox)
        g.append('<path d="M{0:.1f},{1:.1f} m-8,0 h16 m-8,-8 v16" stroke="#C2553A" stroke-width="2"/>'.format(x, y))
        return g

    def stream_only(ox):
        g = []
        for f in stream.features:
            for kind, pts in iter_parts(f["geometry"]):
                d = "M" + " L".join("{:.1f},{:.1f}".format(*to_px(p, ox)) for p in pts)
                g.append('<path d="{}" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-dasharray="6 4"/>'.format(d))
        x, y = to_px((0, 0), ox)
        g.append('<path d="M{0:.1f},{1:.1f} m-8,0 h16 m-8,-8 v16" stroke="#C2553A" stroke-width="2"/>'.format(x, y))
        return g

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="{0}" height="{1}" viewBox="0 0 {0} {1}">'.format(W, H + 60),
           "<style>.h{font:600 18px 'Helvetica Neue',Helvetica,Arial,sans-serif;fill:#1F2A2E}"
           ".l{font:13px 'Helvetica Neue',Helvetica,Arial,sans-serif;fill:#1F2A2E}"
           ".s{font:italic 13px 'Helvetica Neue',Helvetica,Arial,sans-serif;fill:#5B6B70}</style>",
           '<rect width="{}" height="{}" fill="#F6F5F0"/>'.format(W, H + 60),
           '<text x="48" y="30" class="s">Software output: geobridge on SYNTHETIC example data, in model space '
           '(feet) around the site anchor (red cross). Drawn by tools/render_example_figure.py.</text>']
    svg += panel(soils, soil_style, 48, "Soils by hydrologic group (ArcGIS JSON, State Plane)", stream_and_sensors)
    svg += panel(flood, flood_style, 48 + PANEL + 64, "Flood hazard zones (GeoJSON, lon/lat)", stream_only)
    svg.append('<text x="48" y="{}" class="s">Stream (Shapefile, UTM 10N) and soil-moisture sensors '
               '(Shapefile, UTM 10N; darker = wetter) are overlaid on the soils; the stream is dashed on the flood map.</text>'.format(H + 44))
    svg.append("</svg>")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        f.write("\n".join(svg))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
