# Block to Family

Converts Rhino block instances into Revit family instances, bridging a
Rhino/Grasshopper model into a Revit/BIM workflow.

## File

| File | What it does |
|------|--------------|
| [`block_to_family.gh`](block_to_family.gh) | Reads Rhino block instances and maps them to Revit families. |

## Usage

1. Open in Grasshopper inside Revit through **Rhino.Inside.Revit** (Rhino 8).
2. Reference the Rhino blocks to convert.
3. Set the target Revit family / category mapping.

## Software

- Rhino 8 + Grasshopper
- Rhino.Inside.Revit (required; the file was saved with version 1.35)
- Revit (destination for the converted families)
