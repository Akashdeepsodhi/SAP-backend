# Architecture Overview

## Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    run_operation_rules.py                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  1. Parse Arguments                                             │
│     ├── --output-dir (NEW)                                      │
│     └── --no-excel (NEW)                                        │
│                                                                  │
│  2. Load Rules & Data                                           │
│     ├── Parse operation rules from Excel                        │
│     └── Load table data from CSV/XLSX                           │
│                                                                  │
│  3. Execute Rules                                               │
│     └── Run operation executor on each rule                     │
│                                                                  │
│  4. Collect Results                                             │
│     └── Store all OperationResult objects                       │
│                                                                  │
│  5. Export (NEW!)                                               │
│     ├─ IF --no-excel flag set:                                  │
│     │  └─ Print to terminal (old behavior)                      │
│     │                                                           │
│     └─ ELSE (DEFAULT):                                          │
│        └─ Call ExcelExporter.export_results()                   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    excel_export.py (NEW!)                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ExcelExporter.export_results()                                 │
│  ├─ Create output directory                                     │
│  ├─ Generate timestamped filename                               │
│  ├─ Create new Workbook                                         │
│  ├─ For each result:                                            │
│  │  ├─ If flagged_rows count > 0:                               │
│  │  │  ├─ Sanitize sheet name                                   │
│  │  │  ├─ Create new sheet                                      │
│  │  │  ├─ Write rule metadata                                   │
│  │  │  ├─ Write flagged rows data                               │
│  │  │  ├─ Apply formatting (colors, borders)                    │
│  │  │  └─ Auto-size columns                                     │
│  │  │                                                           │
│  │  └─ Else:                                                    │
│  │     └─ Add to summary (no sheet created)                     │
│  │                                                              │
│  ├─ Create SUMMARY sheet (first)                                │
│  │  ├─ Rule ID, Control Title, Table, Column                   │
│  │  ├─ Flagged Rows count, Status                               │
│  │  └─ Color-code status (red=flagged, green=passed)            │
│  │                                                              │
│  └─ Save workbook to file                                       │
│     └─ flagged_results/flagged_rows_YYYYMMDD_HHMMSS.xlsx       │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  Excel Workbook │
                    ├─────────────────┤
                    │ [SUMMARY]       │◄───┐ Color-coded
                    │ [RULE_1]        │    │ Professional
                    │ [RULE_2]        │    │ Formatting
                    │ [RULE_3]        │    │ with Borders
                    │ [RULE_4]        │◄───┘
                    │ ...             │
                    └─────────────────┘
```

## Class Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     ExcelExporter                           │
├─────────────────────────────────────────────────────────────┤
│ - _logger: Logger                                           │
├─────────────────────────────────────────────────────────────┤
│ + __init__(logger_name: str)                               │
│ + export_results(                                           │
│     results: List[OperationResult],                         │
│     output_dir: str | Path                                 │
│   ) -> None                                                 │
│                                                             │
│ - _sanitize_sheet_name(name: str) -> str    (static)        │
└─────────────────────────────────────────────────────────────┘
              │                     │
              │ imports             │ uses
              ▼                     ▼
        ┌──────────────┐    ┌──────────────────┐
        │ OperationResult  │    │ openpyxl Workbook│
        └──────────────┘    └──────────────────┘
              │                     │
              │ contains            │ creates
              ▼                     ▼
        ┌──────────────┐    ┌──────────────────┐
        │ OperationRule    │    │ Excel Sheet      │
        │ + flagged_rows   │    │ (with formatting)│
        └──────────────┘    └──────────────────┘
```

## File Structure After Changes

```
SAP-Automation-Tool/
├── src/automation/
│   ├── tools/
│   │   ├── run_operation_rules.py      (MODIFIED)
│   │   │   └─ Added: --output-dir, --no-excel args
│   │   │   └─ Added: ExcelExporter import
│   │   │   └─ Modified: main() to use export
│   │   │
│   │   └── excel_export.py             (NEW FILE)
│   │       └─ ExcelExporter class
│   │       └─ export_results() method
│   │       └─ _sanitize_sheet_name() helper
│   │
│   └── operations/
│       └── models.py
│           └─ OperationResult (used by exporter)
│
├── README.md                           (UPDATED)
│   └─ Added Excel export documentation
│
├── EXCEL_EXPORT_GUIDE.md              (NEW)
│   └─ Comprehensive user guide
│
├── CHANGES_SUMMARY.md                 (NEW)
│   └─ Summary of all changes
│
└── requirements.txt
    └─ openpyxl (already present)
```

## Command Flow Example

```
User runs:
$ python -m src.automation.tools.run_operation_rules \
    --excel "Copy of User_Access_Review_SAP.xlsx" \
    --table "USR02=./data/usr02.csv" \
    --authorized-code 1000 \
    --output-dir "./reports"

            │
            ▼
┌──────────────────────────────────┐
│ 1. Parse command-line arguments  │
│    output_dir = "./reports"      │
│    no_excel = False (default)    │
└──────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────┐
│ 2. Load and execute rules        │
│    Produce OperationResult list  │
│    [Result1, Result2, Result3]   │
└──────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────┐
│ 3. Check if --no-excel set?      │
│    NO (default)                  │
└──────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────┐
│ 4. Call ExcelExporter            │
│    .export_results()             │
└──────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────┐
│ 5. Create ./reports directory    │
│    (if not exists)               │
└──────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────┐
│ 6. Create Excel workbook         │
│    Generate filename with        │
│    timestamp                     │
└──────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────┐
│ 7. For each result:              │
│    - Create sheet for rule       │
│    - Add rule metadata           │
│    - Write flagged rows          │
│    - Apply formatting            │
│    - Auto-size columns           │
└──────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────┐
│ 8. Create SUMMARY sheet          │
│    with overview of all rules    │
└──────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────┐
│ 9. Save workbook                 │
│    ./reports/flagged_rows_       │
│    20231115_143022.xlsx          │
└──────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────┐
│ 10. Print success message        │
│    "✓ Flagged rows exported to:  │
│     ./reports/flagged_rows_..."  │
└──────────────────────────────────┘
```

## Feature Comparison

```
┌─────────────────────┬──────────────────┬────────────────┐
│ Feature             │ Terminal Output  │ Excel Export   │
│                     │ (--no-excel)     │ (default)      │
├─────────────────────┼──────────────────┼────────────────┤
│ Shareable           │ ❌ No            │ ✅ Yes         │
│ Professional        │ ❌ Plain text    │ ✅ Formatted   │
│ Permanent Record    │ ❌ Loses on      │ ✅ File saved  │
│                     │    scroll        │                │
│ Multiple Runs       │ ❌ Overwrites    │ ✅ Timestamped │
│ Large Data          │ ❌ Hard to read  │ ✅ Navigable   │
│ Summary View        │ ❌ No            │ ✅ Summary     │
│                     │                  │    sheet       │
│ Color Coding        │ ❌ No            │ ✅ Yes         │
│ Borders/Formatting  │ ❌ No            │ ✅ Yes         │
│ Auto-sized Columns  │ ❌ No            │ ✅ Yes         │
│ Easy for Reports    │ ❌ No            │ ✅ Yes         │
└─────────────────────┴──────────────────┴────────────────┘
```
