# Visual identity

The toolkit's graphics should read like scientific figures and landscape
analysis drawings, not marketing material. Real computational output comes
first: maps, terrain models, analytical diagrams, canvas snapshots. Decoration
comes last, if at all.

## Principles

1. **Show real output.** Prefer an actual result of a tool (a slope map, a
   flow network, a Grasshopper canvas) over an illustration of the idea.
2. **Label every image's nature** in its caption or alt text, using one of
   these labels:
   - *Software output*: produced directly by the tool, unedited except for
     cropping.
   - *Canvas snapshot*: a screenshot of the Grasshopper or Houdini graph.
   - *Project render*: a render of a project that used the tool's output.
   - *Conceptual diagram*: drawn by hand to explain an idea; not software output.
3. **Name the data.** Every map or terrain figure states its data source
   (public dataset and licence, or "synthetic") and its units.
4. **Restraint.** Use one accent colour per figure where possible. Use colour
   to encode data, not to decorate.
5. **Accessibility.** Never encode meaning in red against green alone. Check
   sequential ramps for monotonic lightness. Give every image alt text.

## Palette

Neutral base colours, plus one accent per pillar, plus two sequential ramps
for data. The hex values are fixed so that figures produced by different tools
match.

### Base

| Role | Hex | Use |
|------|-----|-----|
| Ink | `#1F2A2E` | Primary text, linework |
| Slate | `#5B6B70` | Secondary text, arrows, axes |
| Rule | `#D5D2C6` | Borders, gridlines |
| Paper | `#F6F5F0` | Figure background |
| White | `#FFFFFF` | Panels on paper |

### Pillar accents

| Pillar | Hex | Reference |
|--------|-----|-----------|
| 01 Geospatial Intelligence | `#8A7A52` | survey ochre / terrain |
| 02 Environmental Analysis | `#3D7F96` | water |
| 03 Rule-Based Generation | `#5E8C61` | vegetation |
| 04 Environmental Sensing | `#B8863B` | instrument amber |
| Alert / threshold exceeded | `#C2553A` | use sparingly |

### Sequential ramps (light → dark)

| Ramp | Stops | Typical data |
|------|-------|--------------|
| Terrain | `#F1EEDC` `#D8CCA4` `#B49F6C` `#8A7A52` `#5C5034` | elevation, slope |
| Water | `#E6F1F4` `#A9D0DC` `#6BA9BF` `#3D7F96` `#1D5470` | flow accumulation, depth, moisture |

For diverging data, such as a difference between two scenarios, use Water on
one side, Terrain on the other, and Paper at the midpoint.

## Typography

GitHub renders Markdown in its own fonts, so typography applies to figures and
diagrams only.

| Use | Font stack |
|-----|-----------|
| Titles, labels | `"Helvetica Neue", Helvetica, Arial, sans-serif` |
| Numbers, codes, section indices | `SFMono-Regular, Menlo, Consolas, monospace` |

- Sentence case for titles. Small monospace capitals for section indices
  (`01`, `02`).
- Minimum label size: 13 px at the figure's native width.

## Figure conventions

- Background: Paper `#F6F5F0`, drawn as an explicit rectangle so that figures
  read correctly in GitHub's dark mode.
- Format: SVG for diagrams. PNG for software output and canvas snapshots, at
  most 2400 px wide and ideally under 1 MB. JPG only for photographic renders.
- File names: `<tool_slug>_output_<view>.png`, `<tool_slug>_snapshot.png`,
  `<tool_slug>_render_<view>.jpg`, `<topic>_diagram.svg`.
- Put a scale bar and north arrow on any map in projected coordinates, and
  state the CRS (EPSG code) in the caption.

## Assets

| File | Type | Description |
|------|------|-------------|
| [`assets/hero_framework.svg`](assets/hero_framework.svg) | Conceptual diagram | README hero image: the four-pillar framework, with available and planned tools. |
