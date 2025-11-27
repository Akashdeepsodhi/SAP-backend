# SAP Control Automation Backend (Python)

This backend parses a mapping Excel and validates uploaded table Excels to ensure all mandatory fields exist.

## Structure

- `src/automation/core/` — logging, errors, interfaces, utilities
- `src/automation/domain/` — domain models
- `src/automation/parsers/` — mapping and table Excel parsers
- `src/automation/validation/` — validators
- `src/automation/services/` — orchestration service(s)
- `src/automation/cli/` — CLI entry (`python -m src.automation.cli`)

## Install

```bash
pip install -r requirements.txt
```

## Usage

```python
from src.automation.services.control_automation import ControlAutomationService

service = ControlAutomationService()
# Build maps from YAML config
control_to_table, table_to_fields = service.build_maps("config/mappings.yaml")

# Validate a folder of table Excels named by table (e.g., KNA1.xlsx)
service.validate_tables("config/mappings.yaml", "./uploaded_tables")
```

CLI usage:

```bash
python -m src.automation.cli config/mappings.yaml ./Tables
```

- YAML is the source of truth to build maps (Control→Table and Table→MandatoryFields).
- Uploaded Table Excels must be named `<TABLE>.xlsx` and will be validated by:
  - Ensuring all mandatory fields exist as headers
  - Ensuring every cell in each mandatory column is non-empty (NaN/blank treated as empty)

On missing mandatory fields or empty cells in mandatory columns, the validator logs errors and raises precise exceptions.

### Generate YAML from the reference Excel (one-time/offline)

```bash
python -m src.automation.tools.excel_to_yaml "SAP Automation Controls 1.xlsx" config/mappings.yaml
```

### Evaluate user access operation rules

The workbook `Copy of User_Access_Review_SAP.xlsx` enumerates control logic in the `FI` sheet. Use the operation parser and executor to flag rows that violate the configured rules by supplying the relevant table extracts:

```bash
python -m src.automation.tools.run_operation_rules \
  --excel "Copy of User_Access_Review_SAP.xlsx" \
  --table "USR02=./data/usr02.csv" \
  --table "AGR_USERS=./data/agr_users.csv" \
  --table "AGR_1251=./data/agr_1251.xlsx" \
  --authorized-code 1000 --authorized-code 2000 \
  --sensitive-tcode FBRA --basis-admin BASIS_USER \
  --firefighter-id FF01 --allowed-duration-days 30 \
  --show-empty
```

Key flags:

- `--table TABLE=PATH` maps each rule table label to an extract (CSV/XLSX).
- Context switches such as `--authorized-code`, `--basis-admin`, `--firefighter-id`, and `--allowed-duration-days` feed the rule logic.
- Use `--today YYYY-MM-DD` to override the evaluation date for repeatable runs.
- Use `--output-dir PATH` to specify where the Excel report should be saved (default: `flagged_results`).
- Use `--no-excel` to print results to terminal instead of generating Excel files.

### Excel Export

By default, `run_operation_rules` exports all flagged rows to an Excel workbook with:
- **SUMMARY sheet**: Overview of all rules with flagged row counts and statuses
- **Individual sheets**: One sheet per rule containing detailed flagged row data with formatting and borders