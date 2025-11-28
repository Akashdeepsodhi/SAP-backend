# 🚀 Workflow Commands Guide

## Quick Navigation
- [Basic Commands](#basic-commands)
- [Common Scenarios](#common-scenarios)
- [Advanced Options](#advanced-options)
- [Troubleshooting](#troubleshooting)

---

## Basic Commands

### 1. **Default Command (Recommended)**
Runs the workflow and exports results to Excel in the `flagged_results/` directory.

```powershell
cd "C:\Users\MB941VL\OneDrive - EY\Desktop\SAP back-end\SAP-Automation-Tool"

.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --excel "Copy of User_Access_Review_SAP.xlsx" `
  --table "USR02=./USR02.xlsx" `
  --table "AGR_USERS=./AGR_USERS.xlsx" `
  --table "AGR_1251=./AGR_1251.xlsx" `
  --table "AGR_DEFINE=./AGR_DEFINE.xlsx" `
  --table "AGR_1252=./AGR_1252.xlsx" `
  --table "STAD=./STAD.xlsx"
```

**Output:** `flagged_results/flagged_rows_YYYYMMDD_HHMMSS.xlsx`

---

## Common Scenarios

### 2. **With All Options (Full Control)**
```powershell
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --excel "Copy of User_Access_Review_SAP.xlsx" `
  --sheet "FI" `
  --table "USR02=./USR02.xlsx" `
  --table "AGR_USERS=./AGR_USERS.xlsx" `
  --table "AGR_1251=./AGR_1251.xlsx" `
  --table "AGR_DEFINE=./AGR_DEFINE.xlsx" `
  --table "AGR_1252=./AGR_1252.xlsx" `
  --table "STAD=./STAD.xlsx" `
  --authorized-code 1000 `
  --authorized-code 2000 `
  --sensitive-tcode FBRA `
  --sensitive-tcode FB01 `
  --basis-admin BASIS_USER `
  --firefighter-id FF01 `
  --allowed-duration-days 30 `
  --output-dir "./audit_reports" `
  --show-empty
```

**Key Arguments Explained:**
- `--authorized-code`: Company codes allowed for transactions
- `--sensitive-tcode`: Critical transaction codes to monitor
- `--basis-admin`: Users with basis admin privileges
- `--firefighter-id`: Emergency access user IDs
- `--allowed-duration-days`: Max days for temporary role assignments
- `--output-dir`: Where to save Excel file
- `--show-empty`: Include rules with no flagged rows

---

### 3. **Custom Output Directory**
```powershell
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --excel "Copy of User_Access_Review_SAP.xlsx" `
  --table "USR02=./USR02.xlsx" `
  --table "AGR_USERS=./AGR_USERS.xlsx" `
  --table "AGR_1251=./AGR_1251.xlsx" `
  --table "AGR_DEFINE=./AGR_DEFINE.xlsx" `
  --table "AGR_1252=./AGR_1252.xlsx" `
  --table "STAD=./STAD.xlsx" `
  --output-dir "./reports/2024"
```

**Output:** `./reports/2024/flagged_rows_YYYYMMDD_HHMMSS.xlsx`

---

### 4. **Print to Terminal (No Excel)**
```powershell
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --excel "Copy of User_Access_Review_SAP.xlsx" `
  --table "USR02=./USR02.xlsx" `
  --table "AGR_USERS=./AGR_USERS.xlsx" `
  --table "AGR_1251=./AGR_1251.xlsx" `
  --table "AGR_DEFINE=./AGR_DEFINE.xlsx" `
  --table "AGR_1252=./AGR_1252.xlsx" `
  --table "STAD=./STAD.xlsx" `
  --no-excel
```

**Output:** Terminal display only (no file created)

---

### 5. **Include Empty Results**
```powershell
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --excel "Copy of User_Access_Review_SAP.xlsx" `
  --table "USR02=./USR02.xlsx" `
  --table "AGR_USERS=./AGR_USERS.xlsx" `
  --table "AGR_1251=./AGR_1251.xlsx" `
  --table "AGR_DEFINE=./AGR_DEFINE.xlsx" `
  --table "AGR_1252=./AGR_1252.xlsx" `
  --table "STAD=./STAD.xlsx" `
  --show-empty
```

**Result:** Excel file includes rules with 0 flagged rows (passed rules)

---

### 6. **Override Today's Date**
```powershell
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --excel "Copy of User_Access_Review_SAP.xlsx" `
  --table "USR02=./USR02.xlsx" `
  --table "AGR_USERS=./AGR_USERS.xlsx" `
  --table "AGR_1251=./AGR_1251.xlsx" `
  --table "AGR_DEFINE=./AGR_DEFINE.xlsx" `
  --table "AGR_1252=./AGR_1252.xlsx" `
  --table "STAD=./STAD.xlsx" `
  --today "2024-01-01"
```

**Use Case:** Repeatable runs for testing different dates

---

## Advanced Options

### 7. **Minimal Command (Only Required Arguments)**
```powershell
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --table "USR02=./USR02.xlsx" `
  --table "AGR_USERS=./AGR_USERS.xlsx"
```

**Note:** Uses default values:
- Excel file: "Copy of User_Access_Review_SAP.xlsx"
- Sheet: "FI"
- Output dir: "flagged_results"

---

### 8. **Multiple Company Codes and Sensitive TCodes**
```powershell
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --excel "Copy of User_Access_Review_SAP.xlsx" `
  --table "USR02=./USR02.xlsx" `
  --table "AGR_USERS=./AGR_USERS.xlsx" `
  --table "AGR_1251=./AGR_1251.xlsx" `
  --table "AGR_DEFINE=./AGR_DEFINE.xlsx" `
  --table "AGR_1252=./AGR_1252.xlsx" `
  --table "STAD=./STAD.xlsx" `
  --authorized-code 1000 `
  --authorized-code 2000 `
  --authorized-code 3000 `
  --sensitive-tcode FBRA `
  --sensitive-tcode FB01 `
  --sensitive-tcode FB02 `
  --sensitive-tcode FB50 `
  --basis-admin BASIS_USER `
  --basis-admin ADMIN01 `
  --basis-admin ADMIN02
```

**Can repeat:**
- `--authorized-code`
- `--sensitive-tcode`
- `--basis-admin`
- `--firefighter-id`

---

### 9. **Test Mode (Print + Excel)**
```powershell
# First, print to see output
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --excel "Copy of User_Access_Review_SAP.xlsx" `
  --table "USR02=./USR02.xlsx" `
  --table "AGR_USERS=./AGR_USERS.xlsx" `
  --table "AGR_1251=./AGR_1251.xlsx" `
  --table "AGR_DEFINE=./AGR_DEFINE.xlsx" `
  --table "AGR_1252=./AGR_1252.xlsx" `
  --table "STAD=./STAD.xlsx" `
  --no-excel `
  --show-empty

# Then save to Excel
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --excel "Copy of User_Access_Review_SAP.xlsx" `
  --table "USR02=./USR02.xlsx" `
  --table "AGR_USERS=./AGR_USERS.xlsx" `
  --table "AGR_1251=./AGR_1251.xlsx" `
  --table "AGR_DEFINE=./AGR_DEFINE.xlsx" `
  --table "AGR_1252=./AGR_1252.xlsx" `
  --table "STAD=./STAD.xlsx"
```

---

### 10. **Using CSV Files Instead**
```powershell
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --excel "Copy of User_Access_Review_SAP.xlsx" `
  --table "USR02=./data/usr02.csv" `
  --table "AGR_USERS=./data/agr_users.csv" `
  --table "AGR_1251=./data/agr_1251.csv" `
  --table "AGR_DEFINE=./data/agr_define.csv" `
  --table "AGR_1252=./data/agr_1252.csv" `
  --table "STAD=./data/stad.csv"
```

**Supports:** .xlsx, .xls, .csv, .txt

---

## Troubleshooting

### Issue: "Python command not recognized"
**Solution:**
```powershell
# Navigate to project directory first
cd "C:\Users\MB941VL\OneDrive - EY\Desktop\SAP back-end\SAP-Automation-Tool"

# Then run command
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules --table "USR02=./USR02.xlsx"
```

---

### Issue: "File not found"
**Solutions:**

1. **Use relative paths** (must be in project directory):
```powershell
--table "USR02=./USR02.xlsx"
```

2. **Use absolute paths**:
```powershell
--table "USR02=C:\path\to\USR02.xlsx"
```

3. **Use full paths with spaces** (with backticks):
```powershell
--table "USR02=./data/User Master 02.xlsx"
```

---

### Issue: "Table not found in provider"
**Solution:**
The table name doesn't match what's in the operation rules file. Check:
```powershell
# Use exact table names
--table "USR02=./USR02.xlsx"
--table "AGR_USERS=./AGR_USERS.xlsx"
```

---

### Issue: "Permission denied when reading file"
**Solution:**
Close the Excel file if it's open, or the system will handle it automatically.

---

## Command Line Reference

### Required Arguments
```
--table TABLE=PATH    (Can be repeated)
```

### Optional Arguments
```
--excel PATH                  (Default: Copy of User_Access_Review_SAP.xlsx)
--sheet NAME                  (Default: FI)
--output-dir PATH             (Default: flagged_results)
--authorized-code CODE        (Can be repeated)
--sensitive-tcode TCODE       (Can be repeated)
--basis-admin USER            (Can be repeated)
--firefighter-id ID           (Can be repeated)
--allowed-duration-days DAYS  (Default: None)
--today YYYY-MM-DD           (Default: Today)
--show-empty                  (Flag, no value needed)
--no-excel                    (Flag, no value needed)
```

---

## Output Locations

### Default Output
```
flagged_results/flagged_rows_YYYYMMDD_HHMMSS.xlsx
```

### Custom Output
```powershell
--output-dir "./my_reports"
# Creates: ./my_reports/flagged_rows_YYYYMMDD_HHMMSS.xlsx
```

### Multiple Runs
```
flagged_results/flagged_rows_20251113_110000.xlsx
flagged_results/flagged_rows_20251113_111000.xlsx
flagged_results/flagged_rows_20251113_120000.xlsx
# Each run creates a new timestamped file
```

---

## Example Workflows

### Daily Audit Report
```powershell
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --excel "Copy of User_Access_Review_SAP.xlsx" `
  --table "USR02=./USR02.xlsx" `
  --table "AGR_USERS=./AGR_USERS.xlsx" `
  --table "AGR_1251=./AGR_1251.xlsx" `
  --table "AGR_DEFINE=./AGR_DEFINE.xlsx" `
  --table "AGR_1252=./AGR_1252.xlsx" `
  --table "STAD=./STAD.xlsx" `
  --authorized-code 1000 `
  --authorized-code 2000 `
  --output-dir "./daily_reports"
```

### Monthly Compliance Review
```powershell
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --excel "Copy of User_Access_Review_SAP.xlsx" `
  --table "USR02=./USR02.xlsx" `
  --table "AGR_USERS=./AGR_USERS.xlsx" `
  --table "AGR_1251=./AGR_1251.xlsx" `
  --table "AGR_DEFINE=./AGR_DEFINE.xlsx" `
  --table "AGR_1252=./AGR_1252.xlsx" `
  --table "STAD=./STAD.xlsx" `
  --authorized-code 1000 `
  --authorized-code 2000 `
  --sensitive-tcode FBRA `
  --sensitive-tcode FB01 `
  --basis-admin BASIS_USER `
  --firefighter-id FF01 `
  --allowed-duration-days 30 `
  --output-dir "./compliance/$(Get-Date -Format 'yyyy-MM')" `
  --show-empty
```

### Quick Test
```powershell
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --table "USR02=./USR02.xlsx" `
  --table "AGR_USERS=./AGR_USERS.xlsx" `
  --no-excel `
  --show-empty
```

---

## Tips & Tricks

### 1. **Save Command as Script**
Create `run_audit.ps1`:
```powershell
.venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
  --excel "Copy of User_Access_Review_SAP.xlsx" `
  --table "USR02=./USR02.xlsx" `
  --table "AGR_USERS=./AGR_USERS.xlsx" `
  --table "AGR_1251=./AGR_1251.xlsx" `
  --table "AGR_DEFINE=./AGR_DEFINE.xlsx" `
  --table "AGR_1252=./AGR_1252.xlsx" `
  --table "STAD=./STAD.xlsx" `
  --output-dir "./audit_reports"
```

Then run:
```powershell
./run_audit.ps1
```

### 2. **Chain Commands**
```powershell
# Run test first, then save if successful
if ($LASTEXITCODE -eq 0) {
    .venv\Scripts\python.exe -m src.automation.tools.run_operation_rules `
      --table "USR02=./USR02.xlsx" `
      --table "AGR_USERS=./AGR_USERS.xlsx"
}
```

### 3. **Email Results**
```powershell
# After running command
$latestFile = Get-ChildItem "flagged_results\" -Filter "*.xlsx" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
# Send $latestFile.FullName via email
```

---

## Quick Reference Card

```
╔════════════════════════════════════════════════════════════════╗
║                    QUICK REFERENCE                            ║
╠════════════════════════════════════════════════════════════════╣
║ Basic:    .venv\Scripts\python.exe -m src.automation.tools... ║
║ + Tables: --table "NAME=./FILE.xlsx"                          ║
║ + Output: --output-dir "./my_reports"                         ║
║ + No Excel: --no-excel (terminal only)                        ║
║ + Context: --authorized-code 1000 --basis-admin USER          ║
╠════════════════════════════════════════════════════════════════╣
║ Navigate: cd "C:\Users\MB941VL\OneDrive - EY\..."             ║
║ Check Output: flagged_results/ directory                      ║
║ Help: Add --help flag (when implemented)                      ║
╚════════════════════════════════════════════════════════════════╝
```

---

**Happy Auditing! 🎉**
