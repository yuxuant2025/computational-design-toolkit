import json
import os

import pytest

from geobridge import crs, readers
from geobridge.layer import fields, iter_parts

DATA = os.path.join(os.path.dirname(__file__), "data")


def parts(layer, i=0):
    return list(iter_parts(layer.features[i]["geometry"]))


# ------------------------------------------------------------------ GeoJSON

FC = {
    "type": "FeatureCollection",
    "features": [
        {"type": "Feature", "properties": {"name": "well", "depth_ft": 40},
         "geometry": {"type": "Point", "coordinates": [-73.98, 40.75]}},
        {"type": "Feature", "properties": {"name": "creek"},
         "geometry": {"type": "LineString", "coordinates": [[-73.98, 40.75, 3.0], [-73.97, 40.76, 2.0]]}},
        {"type": "Feature", "properties": {"name": "pond", "class": "wetland"},
         "geometry": {"type": "Polygon", "coordinates": [
             [[-73.99, 40.74], [-73.98, 40.74], [-73.98, 40.75], [-73.99, 40.75], [-73.99, 40.74]],
             [[-73.988, 40.742], [-73.988, 40.744], [-73.986, 40.744], [-73.988, 40.742]]]}},
        {"type": "Feature", "properties": {},
         "geometry": {"type": "MultiPolygon", "coordinates": [
             [[[0, 0], [1, 0], [1, 1], [0, 0]]], [[[2, 2], [3, 2], [3, 3], [2, 2]]]]}},
        {"type": "Feature", "properties": {"name": "empty"}, "geometry": None},
    ],
}


def test_geojson_features_and_properties_are_read():
    layer = readers.read_geojson(FC)
    assert len(layer.features) == 5
    assert layer.features[0]["properties"] == {"name": "well", "depth_ft": 40}


def test_geojson_without_crs_member_is_wgs84_per_rfc7946():
    layer = readers.read_geojson(FC)
    assert layer.epsg == 4326
    assert layer.crs_declared is False


def test_geojson_parts_expose_points_lines_and_polygons_with_holes():
    layer = readers.read_geojson(FC)
    assert parts(layer, 0) == [("point", (-73.98, 40.75))]
    assert parts(layer, 1) == [("line", [(-73.98, 40.75, 3.0), (-73.97, 40.76, 2.0)])]
    kind, rings = parts(layer, 2)[0]
    assert kind == "polygon" and len(rings) == 2


def test_geojson_multipolygon_yields_one_part_per_polygon():
    layer = readers.read_geojson(FC)
    assert [k for k, _ in parts(layer, 3)] == ["polygon", "polygon"]


def test_geojson_null_geometry_yields_no_parts():
    assert parts(readers.read_geojson(FC), 4) == []


def test_fields_lists_every_property_name_in_first_seen_order():
    assert fields(readers.read_geojson(FC)) == ["name", "depth_ft", "class"]


@pytest.mark.parametrize("name, epsg", [
    ("urn:ogc:def:crs:EPSG::2263", 2263),
    ("EPSG:2263", 2263),
    ("urn:ogc:def:crs:OGC:1.3:CRS84", 4326),
    ("urn:ogc:def:crs:EPSG::4269", 4269),
])
def test_geojson_legacy_crs_member_is_honoured(name, epsg):
    doc = dict(FC, crs={"type": "name", "properties": {"name": name}})
    layer = readers.read_geojson(doc)
    assert layer.epsg == epsg
    assert layer.crs_declared is True


def test_geojson_projected_coordinates_without_crs_are_flagged():
    doc = {"type": "Feature", "properties": {},
           "geometry": {"type": "Point", "coordinates": [1000000.0, 200000.0]}}
    layer = readers.read_geojson(doc)
    assert layer.epsg is None
    assert any("longitude/latitude" in w for w in layer.warnings)


def test_bare_geometry_and_geometry_collection_are_accepted():
    gc = {"type": "GeometryCollection", "geometries": [
        {"type": "Point", "coordinates": [1, 2]},
        {"type": "LineString", "coordinates": [[0, 0], [1, 1]]}]}
    layer = readers.read_geojson(gc)
    assert [k for k, _ in parts(layer)] == ["point", "line"]


def test_geojson_can_be_read_from_text():
    assert len(readers.read_geojson(json.dumps(FC)).features) == 5


# ---------------------------------------------------------------- ESRI JSON

ESRI = {
    "geometryType": "esriGeometryPolygon",
    "spatialReference": {"wkid": 102718, "latestWkid": 2263},
    "fields": [{"name": "ZONE", "type": "esriFieldTypeString"}],
    "features": [
        {"attributes": {"ZONE": "AE"}, "geometry": {"rings": [
            [[0, 0], [0, 10], [10, 10], [10, 0], [0, 0]],        # clockwise: outer
            [[2, 2], [4, 2], [4, 4], [2, 4], [2, 2]],            # counter-clockwise: hole
            [[20, 0], [20, 5], [25, 5], [25, 0], [20, 0]],       # clockwise: second outer
        ]}},
    ],
}


def test_esri_json_rings_are_grouped_into_polygons_with_holes():
    layer = readers.read_esri_json(ESRI)
    ps = parts(layer)
    assert [k for k, _ in ps] == ["polygon", "polygon"]
    assert len(ps[0][1]) == 2 and len(ps[1][1]) == 1


def test_esri_json_prefers_latest_wkid():
    assert readers.read_esri_json(ESRI).epsg == 2263


def test_esri_json_attributes_become_properties():
    assert readers.read_esri_json(ESRI).features[0]["properties"] == {"ZONE": "AE"}


def test_esri_json_paths_and_points():
    doc = {"spatialReference": {"wkid": 4326}, "features": [
        {"attributes": {}, "geometry": {"paths": [[[0, 0], [1, 1]], [[2, 2], [3, 3]]]}},
        {"attributes": {}, "geometry": {"x": 5, "y": 6}},
        {"attributes": {}, "geometry": {"points": [[1, 1], [2, 2]]}},
    ]}
    layer = readers.read_esri_json(doc)
    assert [k for k, _ in parts(layer, 0)] == ["line", "line"]
    assert parts(layer, 1) == [("point", (5.0, 6.0))]
    assert [k for k, _ in parts(layer, 2)] == ["point", "point"]


# --------------------------------------------------------------- Shapefile


def test_shapefile_polygon_with_hole_and_multipart():
    layer = readers.read_shapefile(os.path.join(DATA, "zones_polygon.shp"))
    first = parts(layer, 0)
    assert len(first) == 1 and len(first[0][1]) == 2  # outer + hole
    assert [k for k, _ in parts(layer, 1)] == ["polygon", "polygon"]


def test_shapefile_attributes_are_typed():
    props = readers.read_shapefile(os.path.join(DATA, "zones_polygon.shp")).features[0]["properties"]
    assert props == {"ZONE": "AE", "AREA_AC": 21.5, "FLOODWAY": True,
                     "SURVEYED": "2024-03-15", "COUNT": 7}


def test_shapefile_blank_values_are_none():
    props = readers.read_shapefile(os.path.join(DATA, "zones_polygon.shp")).features[1]["properties"]
    assert props["SURVEYED"] is None and props["COUNT"] is None


def test_shapefile_prj_sets_epsg():
    assert readers.read_shapefile(os.path.join(DATA, "zones_polygon.shp")).epsg == 2263
    assert readers.read_shapefile(os.path.join(DATA, "streams_linez.shp")).epsg == 32618
    assert readers.read_shapefile(os.path.join(DATA, "samples_point.shp")).epsg == 4326


def test_shapefile_polyline_z_keeps_elevations_and_utf8_text():
    layer = readers.read_shapefile(os.path.join(DATA, "streams_linez.shp"))
    kind, pts = parts(layer)[0]
    assert kind == "line" and pts[0] == (583000.0, 4507000.0, 10.0)
    assert layer.features[0]["properties"]["NAME"] == "Café Brook"


def test_shapefile_points():
    layer = readers.read_shapefile(os.path.join(DATA, "samples_point.shp"))
    assert parts(layer, 1) == [("point", (-73.95, 40.70))]
    assert layer.features[1]["properties"] == {"ID": 2, "PH": 7.25}


# ------------------------------------------------------------- WKT / .prj

with open(os.path.join(DATA, "prj_samples.json")) as _f:
    PRJ = json.load(_f)


def _same_projection(a, b):
    """Two EPSG codes describe the same projection (datum realisation may differ)."""
    pa, pb = crs.get(a), crs.get(b)
    pts = [(-74.0, 40.7), (-118.0, 34.0), (-75.0, 40.0)]
    return pa.unit == pb.unit and all(
        pytest.approx(pa.forward(*p), abs=1e-6) == pb.forward(*p) for p in pts)


@pytest.mark.parametrize("code", ["2263", "32118", "2229", "2222", "6539", "26918", "32618", "32760", "2766"])
def test_projected_prj_is_matched_to_an_equivalent_epsg_code(code):
    found = readers.epsg_from_wkt(PRJ[code])
    assert found is not None
    assert found == int(code) or _same_projection(found, int(code))


@pytest.mark.parametrize("code", ["2263", "32118", "26918"])
def test_base_nad83_prj_returns_exact_code(code):
    assert readers.epsg_from_wkt(PRJ[code]) == int(code)


@pytest.mark.parametrize("code", ["4326", "4269"])
def test_geographic_prj_is_recognised(code):
    assert readers.epsg_from_wkt(PRJ[code]) == int(code)


def test_unrecognised_wkt_returns_none():
    assert readers.epsg_from_wkt('PROJCS["Made_Up",PROJECTION["Mercator"]]') is None


# --------------------------------------------------------------- dispatch


def test_read_dispatches_on_extension_and_content(tmp_path):
    gj = tmp_path / "a.geojson"
    gj.write_text(json.dumps(FC))
    ej = tmp_path / "b.json"
    ej.write_text(json.dumps(ESRI))
    assert readers.read(str(gj)).epsg == 4326
    assert readers.read(str(ej)).epsg == 2263
    assert readers.read(os.path.join(DATA, "samples_point.shp")).epsg == 4326


def test_read_rejects_unknown_extension(tmp_path):
    p = tmp_path / "x.kml"
    p.write_text("<kml/>")
    with pytest.raises(ValueError, match="kml"):
        readers.read(str(p))
