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
