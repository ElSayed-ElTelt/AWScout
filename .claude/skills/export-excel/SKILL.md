---
name: export-excel
description: Export the latest AWS scan JSON file to a formatted Excel workbook. Use when the user asks to export, download, or create an Excel file from scan results.
---

Export the latest AWS scan results to Excel.

## Steps

1. Find the most recent scan file in `./output/` — prefer `scan_all` files, otherwise use the most recently modified file.
2. Check the top-level keys of the JSON file. It will be one of two formats:
   - `scan_all` format: has a `"services"` key
   - Single-service format: has `"service"` and `"result"` keys instead
   The export script handles both automatically — no action needed, just don't run the script twice.
3. Run the export script **once**:
```bash
python .claude/skills/export-excel/export_to_excel.py ./output/<latest_file>.json
```
4. Tell the user the path to the generated `.xlsx` file.
5. Give a brief summary of what sheets were created and how many rows each contains.
