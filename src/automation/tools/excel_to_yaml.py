from __future__ import annotations

import argparse
from typing import Dict, List, Tuple

import pandas as pd
import yaml

from ..core.logging_config import get_logger
from ..core.utils import normalize_table_name, parse_field_list


def build_from_excel(mapping_excel_path: str) -> Dict:
    logger = get_logger("sap_control_automation.excel_to_yaml")
    # Read as strings and preserve empty cells as empty strings (not NaN)
    df = pd.read_excel(mapping_excel_path, dtype=str, keep_default_na=False)
    required_columns = {"Control Title", "Table", "Mandatory_Fields"}
    missing = required_columns.difference(set(df.columns))
    if missing:
        raise ValueError(f"Mapping Excel missing required columns: {sorted(missing)}")

    # Trim whitespace
    for col in ["Control Title", "Table", "Mandatory_Fields"]:
        df[col] = df[col].astype(str).str.strip()

    # Forward-fill Control Title and Table to handle merged/blank cells across rows
    df["Control Title"] = df["Control Title"].replace("", pd.NA).ffill().fillna("")
    df["Table"] = df["Table"].replace("", pd.NA).ffill().fillna("")

    control_to_tables: Dict[str, List[str]] = {}
    tables: Dict[str, Dict[str, List[str]]] = {}

    for _, row in df.iterrows():
        control_title_raw = row["Control Title"]
        table_raw = row["Table"]
        field_raw = row["Mandatory_Fields"]

        control_title = str(control_title_raw).strip()
        table_name = normalize_table_name(str(table_raw))

        # Skip if table or control still empty
        if not control_title or not table_name:
            continue

        # Extract a single field name from the row; the sheet lists one per row
        fields_in_row = parse_field_list(str(field_raw))
        if not fields_in_row:
            # some rows may be section headers, ignore
            continue

        table_list = control_to_tables.setdefault(control_title, [])
        if table_name not in table_list:
            table_list.append(table_name)

        entry = tables.setdefault(table_name, {"mandatory_fields": []})
        entry["mandatory_fields"].extend(fields_in_row)

    # dedupe preserving order
    for table, payload in tables.items():
        seen = set()
        normalized: List[str] = []
        for f in payload["mandatory_fields"]:
            if f and f not in seen:
                seen.add(f)
                normalized.append(f)
        payload["mandatory_fields"] = normalized

    # Build deduped controls list
    controls: List[Dict[str, List[str] | str]] = [
        {"control_title": title, "tables": tbls} for title, tbls in control_to_tables.items()
    ]

    return {
        "version": 1,
        "defaults": {"case_insensitive": True, "enforce_non_empty": True},
        "controls": controls,
        "tables": tables,
    }


def main() -> None:
	parser = argparse.ArgumentParser(description="Convert mapping Excel to YAML config")
	parser.add_argument("excel", help="Path to mapping Excel")
	parser.add_argument("output", help="Output YAML path")
	args = parser.parse_args()

	data = build_from_excel(args.excel)
	with open(args.output, "w", encoding="utf-8") as f:
		yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True)


if __name__ == "__main__":
	main()


