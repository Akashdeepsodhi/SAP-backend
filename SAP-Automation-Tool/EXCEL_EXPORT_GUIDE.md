# Excel Export Feature Guide

## Overview
The SAP Automation Tool now exports flagged rows to Excel files instead of printing them to the terminal. This provides a more professional and shareable output format with formatting, color-coding, and organized data presentation.

## Features

### 1. **Single Excel Workbook with Multiple Sheets**
   - All results are exported to a single timestamped Excel file (e.g., `flagged_rows_20231115_143022.xlsx`)
   - Each rule gets its own dedicated worksheet
   - A summary sheet provides an overview of all rules and their status

### 2. **Summary Sheet**
   - **Columns**: Rule ID, Control Title, Table, Column, Flagged Rows, Status
   - **Color Coding**:
     - 🟩 **PASSED** (green): No flagged rows found
     - 🟥 **FLAGGED** (red): Rows flagged by the rule
   - Easy overview to identify problem areas at a glance

### 3. **Individual Rule Sheets**
   Each sheet contains:
   - **Rule Information Section**: Rule ID, Control Title, Category, Table, Column, Operation, Logic Description
   - **Flagged Rows Section**: Complete dataset with all columns
   - **Formatting**:
     - Headers with blue background and white text
     - Bordered cells for better readability
     - Auto-adjusted column widths
     - Wrapped text for long content

### 4. **Professional Formatting**
   - Color-coded headers and status indicators
   - Consistent styling across all sheets
   - Borders around data for clarity
   - Auto-sized columns (max 50 characters)

## Usage

### Default Behavior (Export to Excel)
```bash
python -m src.automation.tools.run_operation_rules \
  --excel "Copy of User_Access_Review_SAP.xlsx" \
  --table "USR02=./data/usr02.csv" \
  --table "AGR_USERS=./data/agr_users.csv" \
  --authorized-code 1000 --basis-admin BASIS_USER
```
**Result**: Excel file created in `flagged_results/` directory

### Specify Custom Output Directory
```bash
python -m src.automation.tools.run_operation_rules \
  --excel "Copy of User_Access_Review_SAP.xlsx" \
  --table "USR02=./data/usr02.csv" \
  --table "AGR_USERS=./data/agr_users.csv" \
  --output-dir "./reports/2024"
```
**Result**: Excel file created in `./reports/2024/` directory

### Print to Terminal Instead (Legacy Behavior)
```bash
python -m src.automation.tools.run_operation_rules \
  --excel "Copy of User_Access_Review_SAP.xlsx" \
  --table "USR02=./data/usr02.csv" \
  --table "AGR_USERS=./data/agr_users.csv" \
  --no-excel \
  --show-empty
```
**Result**: Results printed to terminal (no Excel file created)

## Command-Line Arguments

### New Arguments
- `--output-dir PATH` (default: `flagged_results`)
  - Specifies the directory where the Excel file will be saved
  - Directory is created automatically if it doesn't exist
  - Example: `--output-dir "./audit_reports"`

- `--no-excel` (flag)
  - Disables Excel export and uses the old terminal output
  - Useful for debugging or when Excel is not needed
  - Example: `--no-excel --show-empty`

### Existing Arguments
All existing arguments work as before:
- `--excel`: Path to operation rules workbook
- `--sheet`: Sheet name containing control definitions
- `--table`: Table mappings (can be repeated)
- `--authorized-code`: Authorized company codes
- `--sensitive-tcode`: Sensitive transaction codes
- `--basis-admin`: Basis administrator users
- `--firefighter-id`: Firefighter IDs for monitoring
- `--allowed-duration-days`: Duration threshold for role assignments
- `--today`: Override evaluation date
- `--show-empty`: Include controls with no flagged rows

## Example Output Structure

```
flagged_results/
└── flagged_rows_20231115_143022.xlsx
    ├── SUMMARY (Sheet 1)
    ├── FI__INACTIVE_USERS_1 (Sheet 2)
    ├── FI__LOCKED_USERS_WITH_ROLES_2 (Sheet 3)
    ├── FI__PASSWORD_AGE_VIOLATION_3 (Sheet 4)
    └── FI__UNAUTHORIZED_TCODE_ACCESS_4 (Sheet 5)
```

## File Naming

- Format: `flagged_rows_YYYYMMDD_HHMMSS.xlsx`
- Timestamp automatically generated when the tool runs
- Example: `flagged_rows_20231115_143022.xlsx`
- Allows multiple runs without file overwrites

## Implementation Details

### Module: `src/automation/tools/excel_export.py`
- **Class**: `ExcelExporter`
- **Main Method**: `export_results(results, output_dir)`
- Uses the `openpyxl` library for Excel file generation
- Includes automatic styling and formatting

### Modified Module: `src/automation/tools/run_operation_rules.py`
- Integrated `ExcelExporter` for automatic export
- New command-line arguments for output control
- Backward compatible with `--no-excel` flag for legacy behavior

## Troubleshooting

### Issue: Excel file not created
- Check that the output directory exists or has write permissions
- Ensure `openpyxl` is installed: `pip install openpyxl`
- Verify the tool ran successfully (check console for errors)

### Issue: Sheet name too long
- Sheet names are automatically truncated to 31 characters (Excel limit)
- Invalid characters are replaced with underscores

### Issue: Large files
- For very large datasets, opening the Excel file may take time
- The tool itself completes quickly; it's just Excel opening that may be slow

## Integration with Other Tools

The Excel export feature integrates seamlessly with:
- **Validation tools**: Use the same openpyxl infrastructure
- **CI/CD pipelines**: Output files can be archived or emailed automatically
- **Data analysis**: Excel files can be further processed by other tools

## Dependencies

- `openpyxl` (already in `requirements.txt`)
- `pandas`
- `PyYAML`

No additional packages need to be installed.
