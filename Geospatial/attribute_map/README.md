# Attribute Map

> **Pillar:** Geospatial Intelligence
> **Status:** Validated (classification) · Rhino adapter smoke-tested · dialogs and Grasshopper component not yet tested by hand
> **Host:** Rhino 8 + Grasshopper (Python 3), no plugins
> **Version:** 0.1.0 · **Last validated:** 2026-12

Colours, extrudes and labels objects in Rhino by any of their attributes, and
draws a legend, so GIS data shows its information in the design model rather
than appearing as plain linework.

![Software output: synthetic soils coloured by hydrologic group with stream and soil-moisture sensors, and synthetic flood zones coloured by zone](images/attribute_map_example.svg)

<sub>*Software output on synthetic data: soils (ArcGIS JSON, State Plane)
coloured by hydrologic group, flood zones (GeoJSON, longitude/latitude)
coloured by zone, with a stream and soil-moisture readings (Shapefiles, UTM)
on top, all placed by [gis_import](../gis_import) through one
[site anchor](../site_anchor). Drawn by
[`tools/render_example_figure.py`](../tools/render_example_figure.py) from the
same classification and colours the Rhino script applies.*</sub>

## Purpose and application

Imported GIS layers carry their information in attribute tables: soil type,
flood zone, depth to water, canopy height, sensor readings. In Rhino that
information is hidden in each object's properties, and checking it means
clicking objects one by one.

Attribute Map makes it visible. Pick a field and the objects are coloured by
it, with an optional extrusion by a number field (e.g. depth or height),
optional value labels, and a legend with counts. It works on any objects with
user text, not only GIS imports.

## Method

**Choosing the classification.** With *auto*, a field whose values are not
all numbers, or that has no more distinct values than the number of classes,
is treated as **categories**. Otherwise it is classed by **natural breaks**,
or by **quantile** for more than 1,000 values. Any method can also be chosen
directly:

| Method | Class limits | Use when |
|--------|--------------|----------|
| Categorical | One class per distinct value | Codes and names: flood zone, soil group, land cover |
| Natural breaks | Fisher–Jenks optimal: minimises the spread of values within classes | Clustered data, where the gaps are meaningful |
| Quantile | Same number of objects in each class | Ranking: top fifth, bottom fifth |
| Equal interval | Equal-width ranges between minimum and maximum | Values with a familiar scale (depth in feet, percent) |

Natural breaks uses Fisher's (1958) exact dynamic-programming solution, not
the iterative approximation in some GIS software, so the result is the true
optimum. The tests check it against brute force.

**Numbers stored as text.** Rhino user text is always text. Values such as
`"21.5"`, `"1,200"` or `"-2e3"` are read as numbers; blank values count as
*no data*. Objects with no data are shown grey (`#BDBDBD`), left out of the
class calculation, and counted as *No data* in the legend.

**Colours.** Categories use an 8-colour earth-tone palette, extended with
evenly spaced hues when there are more categories. Number classes use one of
three sequential ramps (light to dark): `terrain`, `water`, `vegetation`,
interpolated to the number of classes.

## Rhino command script: `attribute_map.py`

Run it from `ScriptEditor` (see the [Geospatial README](../README.md#installation)).

1. Select the objects (for example, a layer brought in with
   [gis_import](../gis_import)).
2. Choose the field, the classification method, and, for number fields, the
   number of classes and the colour ramp.
3. Optional: **extrude** by the value × a height factor. Closed planar curves
   and single-face surfaces are extruded as new objects; the originals are
   kept.
4. Optional: **label** each object with its value (text dots at the centre).
5. Optional: pick a point for the **legend** (title, swatches, labels with
   counts), or press Enter to skip.

Object colours are set on the selected objects. New extrusions and labels go
in layer `GIS Map::<field>`, the legend in `GIS Map::Legend`.

## Grasshopper component: `attribute_map_gh.py`

| Input | Type | Description |
|-------|------|-------------|
| `fields` | text, list | Attribute names (from [gis_import](../gis_import)). |
| `values` | tree | One branch per feature, values in the order of `fields`. |
| `field` | text | The attribute to map. |
| `method` | text, optional | `auto`, `categorical`, `jenks`, `quantile` or `equal`. Default `auto`. |
| `classes` | integer, optional | Number of classes for number fields. Default 5. |
| `ramp` | text, optional | `terrain`, `water` or `vegetation`. Default `terrain`. |
| `geospatial_folder` | text, optional | The `Geospatial` folder, if the `.gh` file is saved elsewhere. |

| Output | Description |
|--------|-------------|
| `colors` | One colour per feature. Connect to a *Custom Preview* with the imported geometry. |
| `class_index` | Class of each feature (−1 = no data). |
| `numbers` | Value of each feature as a number (empty when not a number), e.g. for *Extrude*. |
| `legend_labels` | Legend text, with counts. |
| `legend_colors` | Legend colours. |

## Python use (outside Rhino)

```python
from geobridge import readers, attribute_map as am

soils = readers.read("examples/synthetic_soils_esri.json")
st = am.style(soils, "KSAT_UM_S", method="jenks", classes=3, ramp="water")
st.colors                                     # one (r, g, b) per feature
[(e.label, e.count) for e in st.legend]
```

## Example data

[`../examples/`](../examples) holds synthetic flood zones, soils, a stream and
soil-moisture readings. Fields to try: `FLD_ZONE` / `ZONE_SUBTY` (flood
zones), `HYD_GROUP` / `DRAINAGE` / `KSAT_UM_S` (soils), `VWC_PCT` (sensors).
All values are invented.

## Known limitations

- The legend is drawn in the model as surfaces and text, at a size you set.
  It does not update if the objects or values change: run the script again.
- Extrusion works on closed planar curves and single-face surfaces;
  polysurfaces and open curves are skipped.
- Colours are object colours. Layer colours and materials are not changed,
  and render modes that ignore object colour will not show them.
- Natural breaks takes time proportional to classes × values²: instant for
  hundreds of objects, slow for many thousands. *Auto* switches to quantile
  above 1,000 values.
- A classification shows the data. It does not interpret it; the class
  limits are statistical, not regulatory thresholds.

## Validation status

| Check | Method | Result | Date |
|-------|--------|--------|------|
| Categorical, equal interval, quantile and natural breaks; no-data handling; numbers stored as text; colour ramps | automated, `tests/test_attribute_map.py` | pass | 2026-12 |
| Natural breaks equals the brute-force optimum on 15 random data sets | automated, `tests/test_attribute_map.py` | pass | 2026-12 |
| Colours applied, extrusion created, legend drawn in a Rhino document | `tools/rhino_smoke_test.py` in Rhino 8.29 | pass | 2026-12 |
| Interactive dialogs; Grasshopper component | manual | not yet run | — |

## Changelog

- `0.1.0` (2026-12): first version.

## Attribution

- W. D. Fisher (1958), "On Grouping for Maximum Homogeneity", *Journal of
  the American Statistical Association* 53(284).
- G. F. Jenks (1967), "The Data Model Concept in Statistical Mapping",
  *International Yearbook of Cartography* 7.
