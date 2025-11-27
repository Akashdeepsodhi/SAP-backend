# Quick Start: Excel Export Feature

## 🚀 Get Started in 30 Seconds

### Installation
Your project already has everything needed! Just ensure dependencies are installed:
```bash
pip install -r requirements.txt
```

### Basic Usage (Export to Excel)
```bash
python -m src.automation.tools.run_operation_rules \
  --excel "Copy of User_Access_Review_SAP.xlsx" \
  --table "USR02=./data/usr02.csv" \
  --table "AGR_USERS=./data/agr_users.csv" \
  --authorized-code 1000 \
  --basis-admin BASIS_USER
```

✅ This automatically creates: `flagged_results/flagged_rows_YYYYMMDD_HHMMSS.xlsx`

---

## 📁 Output Files

When you run the tool, you get:

```
flagged_results/
└── flagged_rows_20231115_143022.xlsx
    ├── [SUMMARY] Sheet
    │   └─ Overview of all rules (flagged/passed status)
    ├── [Rule 1] Sheet
    │   └─ Detailed flagged rows with all data
    ├── [Rule 2] Sheet
    │   └─ Detailed flagged rows with all data
    └── [Rule 3] Sheet
        └─ Detailed flagged rows with all data
```

---

## ⚙️ Common Configurations

### 1️⃣ Save to Custom Location
```bash
python -m src.automation.tools.run_operation_rules \
  --excel "Copy of User_Access_Review_SAP.xlsx" \
  --table "USR02=./data/usr02.csv" \
  --output-dir "./audit_reports/2024"
```

### 2️⃣ Include Controls with No Flagged Rows
```bash
python -m src.automation.tools.run_operation_rules \
  --excel "Copy of User_Access_Review_SAP.xlsx" \
  --table "USR02=./data/usr02.csv" \
  --output-dir "./reports" \
  --show-empty
```

### 3️⃣ Print to Terminal (Old Behavior)
```bash
python -m src.automation.tools.run_operation_rules \
  --excel "Copy of User_Access_Review_SAP.xlsx" \
  --table "USR02=./data/usr02.csv" \
  --no-excel
```

### 4️⃣ Full Example with All Options
```bash
python -m src.automation.tools.run_operation_rules \
  --excel "Copy of User_Access_Review_SAP.xlsx" \
  --sheet "FI" \
  --table "USR02=./data/usr02.csv" \
  --table "AGR_USERS=./data/agr_users.csv" \
  --table "AGR_1251=./data/agr_1251.xlsx" \
  --authorized-code 1000 \
  --authorized-code 2000 \
  --sensitive-tcode FBRA \
  --basis-admin BASIS_USER \
  --firefighter-id FF01 \
  --allowed-duration-days 30 \
  --output-dir "./compliance_reports" \
  --show-empty
```

---

## 📊 What You Get in the Excel File

### SUMMARY Sheet
| Rule ID | Control Title | Table | Column | Flagged Rows | Status |
|---------|---------------|-------|--------|--------------|--------|
| FI__INACTIVE_USERS_1 | Inactive Users | USR02 | TRDAT | 5 | 🔴 FLAGGED |
| FI__PASSWORD_AGE_2 | Password Age | USR02 | PWDCHGDATE | 0 | 🟢 PASSED |

### Individual Rule Sheet (Example: FI__INACTIVE_USERS_1)
```
RULE INFORMATION
Rule ID: FI__INACTIVE_USERS_1
Control Title: Inactive Users
Table: USR02
Column: TRDAT
Operation: IF TRDAT < (TODAY - 90) → FLAG

FLAGGED ROWS
[Table with all columns from USR02 for flagged users]
```

---

## 🎨 Excel Features

✨ **Professional Formatting:**
- 🎯 Blue headers with white text
- 🎨 Color-coded status (red=flagged, green=passed)
- 📐 Borders around all data cells
- 📏 Auto-sized columns for readability
- 📝 Wrapped text for long values

---

## 📝 New Command-Line Arguments

```
--output-dir PATH
    Where to save the Excel file
    Default: flagged_results
    Example: ./reports

--no-excel
    Print to terminal instead of creating Excel file
    Default: OFF (Excel is created)
    Example: --no-excel --show-empty
```

---

## ✅ Verify Installation

Test that everything works:

```bash
# Quick test (use sample data)
python -m src.automation.tools.run_operation_rules \
  --excel "Copy of User_Access_Review_SAP.xlsx" \
  --table "USR02=./data/usr02.csv" \
  --output-dir "./test_output"
```

You should see:
```
✓ Flagged rows exported to: ./test_output/flagged_rows_YYYYMMDD_HHMMSS.xlsx
```

---

## 🔧 Troubleshooting

| Problem | Solution |
|---------|----------|
| Excel file not created | Check that openpyxl is installed: `pip install openpyxl` |
| "Output directory not found" | The tool creates it automatically; check write permissions |
| Sheet names have underscores | Valid Excel names are limited; long names are truncated at 31 chars |
| File takes time to open | Large datasets are normal; Excel needs time to load data |

---

## 📚 More Information

- **Full User Guide**: See `EXCEL_EXPORT_GUIDE.md`
- **Architecture Details**: See `ARCHITECTURE.md`
- **All Changes**: See `CHANGES_SUMMARY.md`
- **Main README**: See `README.md`

---

## 🎓 Example Workflow

```bash
# 1. Prepare your data
mkdir ./data
# Copy USR02.csv, AGR_USERS.csv, etc. to ./data/

# 2. Run the tool with Excel export
python -m src.automation.tools.run_operation_rules \
  --excel "Copy of User_Access_Review_SAP.xlsx" \
  --table "USR02=./data/USR02.csv" \
  --table "AGR_USERS=./data/AGR_USERS.csv" \
  --authorized-code 1000 \
  --output-dir "./2024_Audit_Results"

# 3. Open the generated Excel file
# flagged_results/flagged_rows_20231115_143022.xlsx

# 4. Review findings
# - Start with SUMMARY sheet for overview
# - Click on individual sheets for detailed rows

# 5. Share with stakeholders
# Email the Excel file directly!
```

---

Happy auditing! 🎉
